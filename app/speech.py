"""Speech and dialogues: VoxCPM2 in llama.cpp (llama-server, started for one request and stopped after it).

A voice is a description ("calm elderly man"). The model invents a new voice every time, so a character's longest line
is spoken from the description and the other lines continue with the voice of that recording: it stays the same person."""
import asyncio
import base64
import io
import random
import re
import socket
import subprocess
import sys
import time
import uuid
import wave

import httpx

from . import media

MAX_LINES, MAX_CHARS, MAX_PART = 40, 6000, 350
PAUSE = 0.35  # seconds between lines
DEFAULT_VOICE = "a calm adult narrator with a clear natural voice"


def clean_lines(raw):
    """What the model sent -> [{"voice", "text", "tone"}]; long lines are split between sentences."""
    out, total = [], 0
    for x in (raw if isinstance(raw, list) else [raw]):
        x = x if isinstance(x, dict) else {"text": x}
        text = " ".join(str(x.get("text") or "").split())
        voice = re.sub(r"[()]", "", " ".join(str(x.get("voice") or "").split()))[:200] or DEFAULT_VOICE
        tone = re.sub(r"[()]", "", " ".join(str(x.get("tone") or "").split()))[:80]
        for part in _split(text):
            total += len(part)
            if len(out) >= MAX_LINES or total > MAX_CHARS:
                return out
            out.append({"voice": voice, "text": part, "tone": tone})
    return out


def _split(text):
    parts, cur = [], ""
    for s in re.findall(r".+?(?:[.!?…。！？]+[\"»”]?(?=\s|$)|$)\s*", text):
        while len(s) > MAX_PART:  # one endless sentence: cut at a space
            cut = s.rfind(" ", 0, MAX_PART)
            cut = cut if cut > 0 else MAX_PART
            parts.append((cur + s[:cut]).strip())
            cur, s = "", s[cut:]
        if cur and len(cur) + len(s) > MAX_PART:
            parts.append(cur.strip())
            cur = ""
        cur += s
    return [p for p in parts + [cur.strip()] if p]


def _read(wav):
    with wave.open(io.BytesIO(wav)) as w:
        if w.getsampwidth() != 2:
            raise RuntimeError("неизвестный формат звука")
        return w.getframerate(), w.getnchannels(), w.readframes(w.getnframes())


def _join(wavs, path):
    parts = [_read(w) for w in wavs]
    rate, ch = parts[0][:2]
    gap = b"\0\0" * ch * int(rate * PAUSE)
    data = gap.join(p[2] for p in parts)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(ch)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(data)
    return len(data) / (2 * ch * rate)


async def generate(lines, progress=None, free_memory=None):
    """Returns {"file", "type": "audio", "length", "lines", "seconds"}."""
    async with media._gen_lock:
        if free_memory:
            if progress:
                progress({"stage": "free", "pct": 0})
            await free_memory()
        t0 = time.time()
        if progress:
            progress({"stage": "loading", "pct": 0})
        with socket.socket() as sk:
            sk.bind(("127.0.0.1", 0))
            port = sk.getsockname()[1]
        roles = media._roles("speech")
        cmd = [str(media._exe("llama")), "-m", str(media.MODELS / roles["-m"]["file"]), "-mm", str(media.MODELS / roles["-mm"]["file"]),
               "--host", "127.0.0.1", "--port", str(port), "-ngl", "99", "-np", "1"]
        flags = {"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform == "win32" else {}
        log = media.OUT / f"tmp-{uuid.uuid4().hex[:8]}.log"
        media.OUT.mkdir(parents=True, exist_ok=True)
        with open(log, "wb") as lf:
            proc = await asyncio.create_subprocess_exec(*cmd, stdout=lf, stderr=lf, cwd=media._exe("llama").parent, **flags)
        try:
            async with httpx.AsyncClient(base_url=f"http://127.0.0.1:{port}", timeout=300, trust_env=False) as c:
                await _ready(c, proc)
                wavs = await _speak_all(c, lines, progress)
            out = media.OUT / f"{time.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}.wav"
            length = await asyncio.to_thread(_join, wavs, out)
            return {"file": out.name, "type": "audio", "length": round(length, 1), "lines": lines, "seconds": round(time.time() - t0, 1)}
        except (httpx.HTTPError, RuntimeError) as e:
            print(f"speech: {e}\n" + log.read_text("utf-8", "replace")[-3000:], flush=True)
            raise RuntimeError(f"озвучка остановилась с ошибкой: {str(e)[:200] or type(e).__name__}")
        finally:
            if proc.returncode is None:
                proc.kill()
            await proc.wait()
            log.unlink(missing_ok=True)


async def _ready(c, proc):
    for _ in range(600):
        if proc.returncode is not None:
            raise RuntimeError(f"llama-server exit {proc.returncode}")
        try:
            if (await c.get("/health", timeout=2)).status_code == 200:
                return
        except httpx.HTTPError:
            pass
        await asyncio.sleep(0.2)
    raise RuntimeError("модель не загрузилась за две минуты")


async def _speak_all(c, lines, progress):
    first = {}  # voice -> index of the line that creates it: the longest one shows the voice best
    for i, x in enumerate(lines):
        if x["voice"] not in first or len(x["text"]) > len(lines[first[x["voice"]]]["text"]):
            first[x["voice"]] = i
    wavs = [None] * len(lines)
    order = list(first.values()) + [i for i in range(len(lines)) if i not in first.values()]
    for n, i in enumerate(order):
        x, base = lines[i], first[lines[i]["voice"]]
        if progress:
            progress({"stage": "sampling", "pct": round(100 * n / len(order))})
        if i == base:
            hint, ref = ", ".join(filter(None, (x["voice"], x["tone"]))), None
        else:
            hint, ref = x["tone"], wavs[base]
        wavs[i] = await _speak(c, x["text"], hint, ref)
    return wavs


async def _speak(c, text, hint, ref):
    body = {"input": f"({hint}){text}" if hint else text}
    if ref:
        body["speaker_ref_b64"] = base64.b64encode(ref).decode()
    best = None
    for _ in range(3):  # sometimes the model runs on and repeats itself: try another seed, keep the shortest
        r = await c.post("/tts", json={**body, "seed": random.randrange(1, 2**31)})
        if r.status_code >= 400:
            raise RuntimeError(r.text[:300])
        rate, ch, pcm = _read(r.content)
        length = len(pcm) / (2 * ch * rate)
        if best is None or length < best[0]:
            best = (length, r.content)
        if length <= 3 + len(text) * 0.14:
            break
    return best[1]
