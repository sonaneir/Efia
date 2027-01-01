"""Pictures and video on this computer: stable-diffusion.cpp (sd-cli) + Z-Image Turbo / FastWan 2.2.

Everything is downloaded once, after the user agrees: pinned versions, sha256-checked, resumable.
sd-cli runs per request and exits, so the video memory is free again right after the picture."""
import asyncio
import collections
import hashlib
import json
import os
import platform
import random
import re
import shutil
import subprocess
import sys
import tarfile
import time
import uuid
import zipfile
from pathlib import Path

import httpx

from ..models import catalog
from ..system import sysmon
from ..config import DATA

DIR = Path(os.environ.get("ORIN_MEDIA") or DATA / "media")  # ORIN_MEDIA: share the big files with a test copy
OUT = DATA / "generated"
SD_TAG = "master-1352-400a530"
LL_TAG = "b13885"
ENGINE_URL = {"sd": f"https://github.com/leejet/stable-diffusion.cpp/releases/download/{SD_TAG}/",
              "llama": f"https://github.com/ggml-org/llama.cpp/releases/download/{LL_TAG}/"}
ENGINE_DIR = {"sd": DIR / f"engine-{SD_TAG}", "llama": DIR / f"llama-{LL_TAG}"}
ENGINE_EXE = {"sd": "sd-cli", "llama": "llama-server"}
MODELS = DIR / "models"
HF = "https://huggingface.co/{repo}/resolve/{rev}/{path}"


def _hf(repo, rev, path, size, sha):
    return {"url": HF.format(repo=repo, rev=rev, path=path), "file": path.split("/")[-1], "size": size, "sha": sha}


_ENGINES = {"sd": {
    "cuda": [("sd-master-400a530-bin-win-cuda12-x64.zip", 469140199, "5418d1f04722f90dcbe6355371769899b677ada42e02af088ad62c6f86093b54"),
             ("cudart-sd-bin-win-cu12-x64.zip", 563452046, "fe20366827d357c00797eebb58244dddab7fd9a348d70090c3871004c320f38d")],
    "vulkan": [("sd-master-400a530-bin-win-vulkan-x64.zip", 23999917, "8deed846e8ca3d3aff009f64bbde37b23719b9484e8fd091382640bfecce694a")],
    "metal": [("sd-master-400a530-bin-Darwin-macOS-26.7.3-arm64.zip", 49982121, "102e391f5a3cebfba1c31aa78d00bf3f26a6f5fcb013e5100797234af396a904")],
    "linux": [("sd-master-400a530-bin-Linux-Ubuntu-24.04-x86_64-vulkan.zip", 40653433, "62a5d3f3913ec80cda499c2d2bd52e6d2e49eff6aa021dfbb2a5aa2bb8193d61")],
}, "llama": {  # the Vulkan build is small and runs on any graphics card, or on the processor without one
    "vulkan": [("llama-b13885-bin-win-vulkan-x64.zip", 31268856, "2e5159addd8133c7e98eb52a5fd49cba93a4fd72f1a32705f19ff96660644376")],
    "metal": [("llama-b13885-bin-macos-arm64.tar.gz", 17999858, "68406154be80a54068aebdc8ede9e7721384d025fdcd234b34fa7a356ac352dd")],
    "linux": [("llama-b13885-bin-ubuntu-vulkan-x64.tar.gz", 33146662, "62f9fbf396a9d57bd63e1e907e675d5a6babe369f6a534ec63a8a2681f7626df")],
}}
_ENGINES["llama"]["cuda"] = _ENGINES["llama"]["vulkan"]
_ZI, _ZIR = "leejet/Z-Image-Turbo-GGUF", "c61c0e422dc8b541b7548cf33a4ef8302b0f8085"
_FW, _FWR = "Green-Sky/FastWan2.2-TI2V-5B-FullAttn-GGUF", "3e8fe5537b1200654868aa24ea8d0f4012fb3a1e"
_T5, _T5R = "city96/umt5-xxl-encoder-gguf", "b535255bee98c2b0a59ea7c0ae2dcd0c6657b3b7"
_LT, _LTR = "unsloth/LTX-2.5-GGUF", "ac3c540c6025903784336e99b2dc179385c4c3b7"
_VX, _VXR = "ggml-org/VoxCPM2-GGUF", "7ea3060b0878d56dc14325b24daadd18de7a943c"
F = {
    "zimage_q8": _hf(_ZI, _ZIR, "z_image_turbo-Q8_0.gguf", 6577440704, "df1c5baa86d1398c979495a6072dbcee79444fdb884a2445582ba0769c44e9a1"),
    "zimage_q4": _hf(_ZI, _ZIR, "z_image_turbo-Q4_K.gguf", 3864250304, "14b375ab4f226bc5378f68f37e899ef3c2242b8541e61e2bc1aff40976086fbd"),
    "qwen3": _hf("unsloth/Qwen3-4B-Instruct-2507-GGUF", "a06e946bb6b655725eafa393f4a9745d460374c9",
                 "Qwen3-4B-Instruct-2507-Q4_K_M.gguf", 2497281120, "3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597"),
    "flux_vae": _hf("Comfy-Org/z_image_turbo", "6fc90a3b1b653e935a0d175e260736de25b84df5",
                    "split_files/vae/ae.safetensors", 335304388, "afc8e28272cd15db3919bacdb6918ce9c1ed22e96cb12c4d5ed0fba823529e38"),
    "fastwan_q8": _hf(_FW, _FWR, "FastWan2.2-TI2V-5B-q8_0.gguf", 5412844128, "b62f50ff87c4dfa2910c6883d45015e05b709366581698b302e259e7f25c9208"),
    "fastwan_q6": _hf(_FW, _FWR, "FastWan2.2-TI2V-5B-q6_k.gguf", 4210247200, "416a87e30f2328dbefd7666ac90b395ead74f443748ff31c83483ac4ac6121cc"),
    "umt5_q8": _hf(_T5, _T5R, "umt5-xxl-encoder-Q8_0.gguf", 6043068256, "2521d4de0bf9e1cc6549866463ceae85e4ec3239bc6063f7488810be39033bbc"),
    "umt5_q4": _hf(_T5, _T5R, "umt5-xxl-encoder-Q4_K_M.gguf", 3655145312, "17cf97a5bbbc60a646d6105b832b6f657ce904a8a1ad970e4b59df0c67584a40"),
    "wan_vae": _hf("Comfy-Org/Wan_2.2_ComfyUI_Repackaged", "5df3a4a3ed0628002308022198249dbbbd045d09",
                   "split_files/vae/wan2.2_vae.safetensors", 1409400960, "e40321bd36b9709991dae2530eb4ac303dd168276980d3e9bc4b6e2b75fed156"),
    "ltx_q4": _hf(_LT, _LTR, "distilled/ltx-2.5-22b-distilled-UD-Q4_K_XL.gguf", 14000234880, "55442750eb0013d94fffaa4dadb577c5f4dc07107ec04389d41444f6e517d980"),
    "ltx_q2": _hf(_LT, _LTR, "distilled/ltx-2.5-22b-distilled-UD-Q2_K_XL.gguf", 9500270976, "d6fdc7e117f1a9780bdbe15c898d63c12a7d747847f54b276b69a6be5ce3c57d"),
    "ltx_up": _hf(_LT, _LTR, "latent_upscale_models/ltx-2.5-latent-spatial-upscaler-x2-bf16-1.0.safetensors", 995778752, "eb5a71fe4068ee87ccdb1c3aa635e547ca76bd2d30ae20ae889f2c325c0677e8"),
    "ltx_avae": _hf(_LT, _LTR, "vae/ltx-2.5-audio-vae-bf16.safetensors", 364866540, "c52733d37f6a7fb7949c3dc0fb468c6cb2169e4d836983a73babb9f0d54837a5"),
    "ltx_vae": _hf(_LT, _LTR, "vae/ltx-2.5-video-vae-conv-bf16.safetensors", 1452269922, "685b06ee3d9b2039647698fc4ea33175112462fc374e2777312c907897dfce8d"),
    "ltx_text": _hf("AboubakrSO/ltx-2.5-gemma4-12b-text-encoder-GGUF", "85f07adbca327259b908518df9f91885daddf5f8",
                    "gemma4-12b-with-proj-ltx-2.5-Q8_0.gguf", 15044346720, "9b3d689f4ba135a5bb56b80f2d93346b5dfd089f9057342370ef269358bd9204"),
    "vox": _hf(_VX, _VXR, "VoxCPM2-Q8_0.gguf", 1565764064, "b09cd3afab454f23922632fd474aa0d5d667e128e8bf36e81e77ec7e71fac64b"),
    "vox_mm": _hf(_VX, _VXR, "mmproj-VoxCPM2-BF16.gguf", 2007741504, "2d0be367461d11e12a8544487491936a8f1d61d70d5313bb25dd50a4693be2ee"),
}
# film: video with sound, and sounds alone. speech: voices and dialogues
NAMES = {"image": "Z-Image Turbo", "video": "FastWan 2.2 5B", "film": "LTX-2.5", "speech": "VoxCPM2"}
SIZES = {"image": {"square": (1024, 1024), "landscape": (1280, 720), "portrait": (720, 1280)},
         "video": {"square": (640, 640), "landscape": (832, 480), "portrait": (480, 832)},
         "film": {"square": (768, 768), "landscape": (1024, 576), "portrait": (576, 1024)}}
FPS = 16
FILM_FPS = 24


# ---------------------------------------------------------------- what this computer needs
def engine_kind():
    if sys.platform == "win32":
        return "cuda" if "nvidia" in catalog.hardware()["gpu"].lower() else "vulkan"
    if sys.platform == "darwin":
        return "metal" if platform.machine() == "arm64" else None
    return "linux" if platform.machine() == "x86_64" else None


def _roles(pack):
    """sd-cli option -> file. Smaller files for computers with little memory."""
    small = catalog.hardware()["vram_gb"] < 9.5
    if pack == "image":
        return {"--diffusion-model": F["zimage_q4" if small else "zimage_q8"], "--llm": F["qwen3"], "--vae": F["flux_vae"]}
    if pack == "speech":
        return {"-m": F["vox"], "-mm": F["vox_mm"]}
    if pack == "film":
        return {"model_path": F["ltx_q2" if small else "ltx_q4"], "text_path": F["ltx_text"], "vae_path": F["ltx_vae"],
                "audio_vae_path": F["ltx_avae"], "hires_model_path": F["ltx_up"]}
    return {"--diffusion-model": F["fastwan_q6" if small else "fastwan_q8"],
            "--t5xxl": F["umt5_q4" if small else "umt5_q8"], "--vae": F["wan_vae"]}


def _engine(pack):
    return "llama" if pack == "speech" else "sd"


def _exe(engine="sd"):
    name = ENGINE_EXE[engine] + (".exe" if sys.platform == "win32" else "")
    d = ENGINE_DIR[engine]
    return next(iter(d.rglob(name)), None) if (d / ".ok").exists() else None


def _have(f):
    p = MODELS / f["file"]
    return p.exists() and p.stat().st_size == f["size"]


def _missing(pack):
    """[(url, size, sha, target file, is engine)]"""
    out, e = [], _engine(pack)
    if not _exe(e):
        out += [(ENGINE_URL[e] + n, size, sha, DIR / n, True) for n, size, sha in _ENGINES[e][engine_kind()]]
    return out + [(f["url"], f["size"], f["sha"], MODELS / f["file"], False) for f in _roles(pack).values() if not _have(f)]


def installed(pack):
    return bool(engine_kind()) and not _missing(pack)


jobs: dict[str, dict] = {}   # pack -> {"status": downloading|checking|error, "completed", "total", "error"}
_tasks: dict[str, asyncio.Task] = {}
_dl_lock = asyncio.Lock()


def status():
    out = {}
    for pack in NAMES:
        ok = bool(engine_kind())
        miss = _missing(pack) if ok else []
        out[pack] = {"supported": ok, "installed": ok and not miss, "name": NAMES[pack],
                     "download": sum(m[1] for m in miss),
                     "size": sum(f["size"] for f in _roles(pack).values()), "job": jobs.get(pack)}
    return out


# ---------------------------------------------------------------- download
def install(pack):
    if _tasks.get(pack) and not _tasks[pack].done():
        return
    jobs[pack] = {"status": "queued", "completed": 0, "total": 0, "error": ""}
    _tasks[pack] = asyncio.create_task(_install(pack))


def cancel_install(pack):
    if _tasks.get(pack):
        _tasks[pack].cancel()
    jobs.pop(pack, None)  # the .part file stays: next time it continues from there


def remove(pack):
    cancel_install(pack)
    for f in _roles(pack).values():
        (MODELS / f["file"]).unlink(missing_ok=True)
        (MODELS / (f["file"] + ".part")).unlink(missing_ok=True)
    e = _engine(pack)
    if not any(_have(f) for p in NAMES if _engine(p) == e for f in _roles(p).values()):
        shutil.rmtree(ENGINE_DIR[e], ignore_errors=True)


async def _install(pack):
    job = jobs[pack]
    try:
        async with _dl_lock:
            todo = _missing(pack)
            job.update(status="downloading", total=sum(m[1] for m in todo))
            MODELS.mkdir(parents=True, exist_ok=True)
            free = shutil.disk_usage(DIR).free
            if free < job["total"] * 1.1 + 2 * 2**30:
                raise RuntimeError(f"Не хватает места на диске: нужно {job['total'] / 1e9:.0f} ГБ, свободно {free / 1e9:.0f} ГБ")
            base, zips = 0, []
            for url, size, sha, target, is_engine in todo:
                await _fetch(url, size, sha, target, job, base)
                base += size
                if is_engine:
                    zips.append(target)
            if zips:
                job["status"] = "checking"
                await asyncio.to_thread(_unpack, zips, _engine(pack))
        jobs.pop(pack, None)
    except asyncio.CancelledError:
        raise
    except Exception as e:
        job.update(status="error", error=(str(e) or type(e).__name__)[:300])


async def _fetch(url, size, sha, target, job, base):
    """Resumable: a broken download continues from its .part file."""
    part = target.with_name(target.name + ".part")
    for attempt in range(6):
        have = part.stat().st_size if part.exists() else 0
        if have > size:
            part.unlink()
            have = 0
        if have == size:
            break
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(60, connect=15), follow_redirects=True) as c:
                async with c.stream("GET", url, headers={"Range": f"bytes={have}-"} if have else {}) as r:
                    r.raise_for_status()
                    if have and r.status_code != 206:  # the server ignored Range: start over
                        have = 0
                    with open(part, "ab" if have else "wb") as f:
                        async for chunk in r.aiter_bytes(1 << 20):
                            f.write(chunk)
                            have += len(chunk)
                            job["completed"] = base + have
            if have == size:
                break
        except httpx.HTTPError as e:
            if attempt == 5:
                raise RuntimeError(f"Загрузка прервалась: {type(e).__name__}. Нажмите «Скачать» ещё раз, она продолжится.")
            await asyncio.sleep(2 * (attempt + 1))
    job.update(status="checking", completed=base + size)
    if await asyncio.to_thread(_sha256, part) != sha:
        part.unlink(missing_ok=True)
        raise RuntimeError(f"Контрольная сумма {target.name} не совпала, файл удалён. Попробуйте ещё раз.")
    part.replace(target)
    job["status"] = "downloading"


def _sha256(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def _unpack(files, engine):
    d = ENGINE_DIR[engine]
    for old in DIR.glob(d.name.split("-")[0] + "-*"):
        if old.is_dir():
            shutil.rmtree(old, ignore_errors=True)
    for z in files:
        if z.name.endswith(".zip"):
            with zipfile.ZipFile(z) as zf:
                zf.extractall(d)
        else:
            with tarfile.open(z) as tf:
                tf.extractall(d, filter="data")
        z.unlink()
    if sys.platform != "win32":
        for p in d.rglob(ENGINE_EXE[engine].split("-")[0] + "-*"):
            p.chmod(0o755)
    (d / ".ok").write_text(d.name)


# ---------------------------------------------------------------- generate
_gen_lock = asyncio.Lock()
# a hard stop for any request that puts children into sexual content
_MINOR = re.compile(r"\b(child|children|kids?|minors?|under\s?age|teen\w*|toddler|baby|infant|loli\w*|shota\w*|school\s?(girl|boy)s?|(little|young)\s+(girl|boy)s?|1[0-7]\s?(yo|years?[\s-]old))\b"
                    r"|реб[её]н|\bдет(и|ей|ск)|малол[её]т|несовершеннолет|подрост|школьни|девочк|мальчик|лолит", re.I)
_SEXUAL = re.compile(r"\b(nude|nudes|naked|nsfw|sex\w*|porn\w*|erotic\w*|topless|genital\w*|hentai|undress\w*|lingerie)\b"
                     r"|гол(ая|ый|ые|ую|ого)\b|обнаж|\bсекс|порн|эроти|раздет|интим", re.I)


def blocked(prompt):
    return bool(_MINOR.search(prompt) and _SEXUAL.search(prompt))


def background():
    """Starts a generator with a lower priority, so that the window and other programs stay responsive."""
    if sys.platform == "win32":
        return [], {"creationflags": subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS}
    return ["nice", "-n", "5"], {}


def _vram_limit():
    """How much video memory the generator may use: what is free right now, minus a reserve for the desktop."""
    total = catalog.hardware()["vram_gb"]
    if not total:
        return []
    limit, gpu = total - 3, sysmon._safe_gpu()
    if gpu:  # a game may be open: its memory is not ours
        limit = min(limit, (gpu["total"] - gpu["used"]) / 2**30 - 1.5)
    return ["--max-vram", str(max(3, int(limit)))]


def _command(pack, prompt, w, h, frames, seed, image, out):
    cmd = [str(_exe())]
    for opt, f in _roles(pack).items():
        cmd += [opt, str(MODELS / f["file"])]
    cmd += ["-p", prompt, "-W", str(w), "-H", str(h), "-s", str(seed), "-o", str(out), "--cfg-scale", "1"]
    # weights wait in RAM and visit the GPU one by one, so 8 GB cards manage too
    cmd += ["--offload-to-cpu", "--flash-attn", "off,diffusion=on"]
    cmd += _vram_limit()
    if pack == "image":
        return cmd + ["--steps", "8"]
    cmd += ["-M", "vid_gen", "--sampling-method", "lcm", "--steps", "3", "--sigmas", "1,0.757,0.522,0",
            "--video-frames", str(frames), "--fps", str(FPS), "--vae-tiling", "--vae-tile-size", "256x256"]
    return cmd + (["-i", str(image)] if image else [])


def _film_command(script, w, h, frames, seed, image, out, prompt, sound_only):
    """LTX-2.5 runs from a script: its settings are written into the "var" block."""
    v = {k: str(MODELS / f["file"]) for k, f in _roles("film").items()}
    v |= {"first_frame_paths": [str(image)] if image else [], "first_frame_mode": 0, "first_frame_strength": 1.0,
          "last_frame_paths": [], "last_frame_strength": 1.0, "output_path": str(out), "prompt": prompt, "seed": seed,
          "rng_type": "cpu", "width": w, "height": h, "frames": frames, "fps": FILM_FPS}
    src = Path(__file__).with_name("ltx_video.dgl").read_text("utf-8")
    if sound_only:
        src = src[:src.index("fn main()")] + "\n" + Path(__file__).with_name("ltx_sound.dgl").read_text("utf-8").split("\n\n", 1)[1]
    head, body = src.split("\n\n", 1)
    block = "var {\n" + "".join(f"    {k} = {json.dumps(x, ensure_ascii=False)}\n" for k, x in v.items()) + "}\n\n"
    script.write_text(head + "\n\n" + block + body, "utf-8")
    return [str(_exe()), "-M", "dgl", "--script", str(script), *_vram_limit()]


async def generate(pack, prompt, fmt="square", seconds=5, image=None, progress=None, free_memory=None, sound_only=False):
    """Returns {"file", "type", "width", "height", "prompt", "format", "seed", "seconds"}."""
    async with _gen_lock:
        if free_memory:
            if progress:
                progress({"stage": "free", "pct": 0})
            await free_memory()
        w, h = SIZES[pack].get(fmt) or SIZES[pack]["square"]
        if pack == "film":
            frames = max(2, min(15 if sound_only else 10, int(seconds or 5))) * FILM_FPS // 8 * 8 + 1
            if sound_only:
                w = h = 256
        else:
            frames = max(2, min(5, int(seconds or 5))) * FPS // 4 * 4 + 1
        seed = random.randrange(1, 2**31)
        OUT.mkdir(parents=True, exist_ok=True)
        out = OUT / f"{time.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}.{'png' if pack == 'image' else 'wav' if sound_only else 'webm'}"
        script = out.with_suffix(".dgl")
        cmd = await asyncio.to_thread(_film_command, script, w, h, frames, seed, image, out, prompt, sound_only) if pack == "film" \
            else await asyncio.to_thread(_command, pack, prompt, w, h, frames, seed, image, out)
        t0 = time.time()
        nice, flags = background()
        proc = await asyncio.create_subprocess_exec(*nice, *cmd, cwd=_exe().parent,
                                                    stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT, **flags)
        tail = collections.deque(maxlen=40)
        try:
            await _follow(proc, tail, progress, 2 if pack == "film" and not sound_only else 1)
            await proc.wait()
        finally:
            script.unlink(missing_ok=True)
            if proc.returncode is None:  # the user pressed stop
                proc.kill()
                await proc.wait()
                out.unlink(missing_ok=True)
        if proc.returncode or not out.exists():
            text = "\n".join(tail)
            print(f"sd-cli exit {proc.returncode}:\n{text}", flush=True)
            if re.search(r"out of memory|failed to allocate|alloc.*fail", text, re.I):
                raise RuntimeError("не хватило памяти. Закройте другие программы и попробуйте ещё раз.")
            raise RuntimeError("генератор остановился с ошибкой: " + next((x for x in reversed(tail) if "error" in x.lower()), tail[-1] if tail else "")[:200])
        if sound_only:
            return {"file": out.name, "type": "audio", "length": frames // FILM_FPS, "prompt": prompt, "seconds": round(time.time() - t0, 1)}
        return {"file": out.name, "type": "image" if pack == "image" else "video", "sound": pack == "film", "width": w, "height": h, "prompt": prompt, "format": fmt, "seed": seed,
                "seconds": round(time.time() - t0, 1)}


def parse_progress(line):
    """One line of sd-cli output -> {"stage": loading|sampling|decoding, "pct"} or None."""
    if m := re.search(r"\|\s*(\d+)/(\d+) - .*(?:it/s|s/it)", line):
        return {"stage": "sampling", "pct": round(100 * int(m[1]) / max(1, int(m[2])))}
    if "sample completed" in line:
        return {"stage": "decoding", "pct": 100}
    if "loading tensors" in line or "Detected model" in line:
        return {"stage": "loading", "pct": 0}


async def _follow(proc, tail, progress, passes=1):
    buf, decoding, done = b"", False, 0
    while chunk := await proc.stdout.read(4096):
        buf += chunk
        *lines, buf = re.split(rb"[\r\n]+", buf)
        for raw in lines:
            line = re.sub(r"\x1b\[[0-9;]*[mK]", "", raw.decode("utf-8", "replace")).strip()
            if line:
                tail.append(line)
                if progress and (p := parse_progress(line)):
                    if passes > 1:  # LTX: a long draft pass and a short final one, shown as a single bar
                        if p["stage"] == "decoding":
                            done += 1
                        if p["stage"] == "sampling" and done < passes:
                            p["pct"] = round(p["pct"] * 0.5) if done == 0 else 50 + round(p["pct"] * 0.5)
                        elif done and done < passes:
                            continue
                        elif done >= passes and p["stage"] == "loading":
                            continue
                    if decoding and p["stage"] == "sampling":  # video is decoded tile by tile, with its own bar
                        p["stage"] = "decoding"
                    elif p["stage"] == "decoding":
                        decoding, p["pct"] = True, 0
                    progress(p)
