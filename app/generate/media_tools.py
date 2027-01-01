"""generate_image / generate_video / generate_speech / generate_sound for the chat model and for the buttons under a picture."""
import asyncio
import base64
import re
import time
import uuid

from . import media, speech
from ..models import models_manager
from ..chat.builtin_tools import _fn

_FORMAT = {"type": "string", "enum": ["square", "landscape", "portrait"], "description": "default square"}
_PROMPT = {"type": "string", "description": "Detailed description IN ENGLISH: what is in the frame, style, light, angle, background"}
SCHEMAS = {
    "generate_image": _fn("generate_image", "Draw a picture from a description and show it to the user in the chat.",
                          {"prompt": _PROMPT, "format": _FORMAT}, ["prompt"]),
    "generate_video": _fn("generate_video", "Create a short video (2-10 seconds), optionally with sound and spoken lines, and show it in the chat.",
                          {"prompt": {**_PROMPT, "description": _PROMPT["description"] + ", and what happens: motion, camera. If sound is wanted, describe "
                                      "it too: noises, music. Put spoken lines in quotes in the language they are spoken in and name that language, "
                                      "for example: A man says in Spanish: \"Hola, ¿qué tal?\""},
                           "sound": {"type": "boolean", "description": "true: with sound (sound, speech, dialogue or music is asked for); false: asked for no sound"},
                           "format": {**_FORMAT, "description": "default landscape"},
                           "seconds": {"type": "integer", "description": "2-10 with sound, 2-5 without, default 5"},
                           "animate_last_image": {"type": "boolean", "description": "true: animate the last picture in the chat"}},
                          ["prompt"]),
    "generate_speech": _fn("generate_speech", "Read a text aloud or act out a dialogue in different voices and show the recording in the chat. "
                           "Write the lines yourself if the user gave only a topic, in the language of their message.",
                           {"lines": {"type": "array", "description": "Lines in order. One item for plain reading.",
                                      "items": {"type": "object", "properties": {
                                          "voice": {"type": "string", "description": "The voice IN ENGLISH: sex, age, timbre, manner, for example "
                                                    "\"elderly man, deep raspy voice\". Always word for word the same for the same character"},
                                          "text": {"type": "string", "description": "What to say, only the spoken words. Numbers and abbreviations as words"},
                                          "tone": {"type": "string", "description": "Optional, in English: the mood of this line, for example \"angry, fast\""}},
                                          "required": ["text"]}}}, ["lines"]),
    "generate_sound": _fn("generate_sound", "Create a sound without speech: noise, effect, ambience, short music (2-15 seconds), and show it in the chat.",
                          {"prompt": {"type": "string", "description": "Detailed description of the sound IN ENGLISH: source, character, loudness, background"},
                           "seconds": {"type": "integer", "description": "2-15, default 5"}}, ["prompt"]),
}
PACKS = {"generate_image": "image", "generate_video": "video", "generate_speech": "speech", "generate_sound": "film"}


def pack_for(name, args):
    """Which model does it. Video: with sound when asked for, otherwise with whatever is downloaded."""
    if name != "generate_video":
        return PACKS[name]
    sound = args.get("sound")
    if sound is None:
        st = media.status()
        return "film" if st["film"]["installed"] and not args.get("quiet") else "video"
    return "film" if sound else "video" if media.installed("video") or not media.installed("film") else "film"


def path_of(name):
    """A generated file by name; nothing outside the folder."""
    p = media.OUT / str(name)
    return p if re.fullmatch(r"[\w-]+\.(png|webm|jpg|webp|wav)", str(name)) and p.is_file() else None


def delete_files(messages):
    for m in messages:
        p = path_of((m.get("media") or {}).get("file", ""))
        if p:
            p.unlink(missing_ok=True)


def _last_image(chat):
    """The newest picture in the chat: generated, or attached by the user. Returns (path, temporary)."""
    for m in reversed(chat["messages"]):
        md = m.get("media") or {}
        if md.get("type") == "image" and (p := path_of(md["file"])):
            return p, False
        if m["role"] == "user" and m.get("images"):
            head, _, data = m["images"][-1].partition(",")
            ext = "png" if "png" in head else "webp" if "webp" in head else "jpg"
            media.OUT.mkdir(parents=True, exist_ok=True)
            p = media.OUT / f"tmp-{uuid.uuid4().hex[:8]}.{ext}"
            p.write_bytes(base64.b64decode(data))
            return p, True
    return None, False


def _format_of(path):
    """Video format closest to the picture's shape (png header; otherwise landscape)."""
    b = path.read_bytes()[:32]
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        w, h = int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big")
        return "landscape" if w > h * 1.2 else "portrait" if h > w * 1.2 else "square"
    return "landscape"


async def _free_memory(s):
    """The chat model and the generator don't fit in video memory together."""
    try:
        names = [n for n in await models_manager.loaded(s) if n in models_manager.session_models]
        await models_manager.unload(names, s)
        for _ in range(40):
            if not set(names) & set(await models_manager.loaded(s)):
                break
            await asyncio.sleep(0.25)
        models_manager.session_models.difference_update(names)
    except Exception:
        pass  # Ollama is not running: nothing to free


async def run(name, args, chat, s, emit, before_media=None):
    pack = pack_for(name, args)
    what = {"image": "images", "video": "video", "film": "video with sound", "speech": "speech"}[pack]
    st = media.status()[pack]
    if not st["supported"]:
        return {"text": f"Error: creating {what} is not supported on this computer."}
    if not st["installed"]:
        return {"text": f"The model for {what} is not downloaded yet. The user sees a Download button and will repeat the request afterwards.",
                "need": pack}
    lines = speech.clean_lines(args.get("lines") or args.get("text") or "") if pack == "speech" else None
    prompt = " ".join(x["text"] for x in lines) if lines is not None else str(args.get("prompt") or "").strip()[:3000]
    if not prompt:
        return {"text": "Error: empty description."}
    if media.blocked(prompt):
        return {"text": "Refused: sexualized images of children and teenagers are not created."}
    image, temp = None, False
    fmt = args.get("format") or ("square" if pack == "image" else "landscape")
    if name == "generate_video":
        if args.get("image"):  # the "animate" button
            image = path_of(args["image"])
        elif args.get("animate_last_image"):
            image, temp = _last_image(chat)
        if (args.get("image") or args.get("animate_last_image")) and not image:
            return {"text": "Error: there is no picture in the chat to animate."}
        if image:
            fmt = _format_of(image)
    try:
        if before_media:
            try:
                await asyncio.wait_for(before_media(), 30)
            except Exception:
                pass
        t0 = time.time()
        def progress(p):
            emit({"type": "progress", "tool": name, **p})
        if lines is not None:
            res = await speech.generate(lines, progress, lambda: _free_memory(s))
        else:
            res = await media.generate(pack, prompt, fmt, args.get("seconds") or 5, image, progress,
                                       lambda: _free_memory(s), sound_only=name == "generate_sound")
        res["seconds"] = round(time.time() - t0, 1)
        if image and not temp:
            res["source"] = image.name  # "another one" animates the same picture
    finally:
        if temp and image:
            image.unlink(missing_ok=True)
    done = {"generate_image": "The picture is ready and already shown", "generate_video": "The video is ready and already shown",
            "generate_speech": "The recording is ready and already shown", "generate_sound": "The sound is ready and already shown"}[name]
    return {"text": f"{done} to the user.", "media": res}
