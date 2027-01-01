"""generate_image / generate_video for the chat model and for the buttons under a picture."""
import asyncio
import base64
import re
import time
import uuid

from . import media, models_manager
from .builtin_tools import _fn

_FORMAT = {"type": "string", "enum": ["square", "landscape", "portrait"],
           "description": "square — по умолчанию, landscape — горизонтальный, portrait — вертикальный"}
_PROMPT = {"type": "string", "description": "Подробное описание НА АНГЛИЙСКОМ: что в кадре, стиль, свет, ракурс, фон"}
SCHEMAS = {
    "generate_image": _fn("generate_image", "Нарисовать картинку по описанию и показать её пользователю в чате.",
                          {"prompt": _PROMPT, "format": _FORMAT}, ["prompt"]),
    "generate_video": _fn("generate_video", "Создать короткое видео без звука (2–5 секунд) и показать его в чате.",
                          {"prompt": {**_PROMPT, "description": _PROMPT["description"] + ", и что происходит: движение, камера"},
                           "format": {**_FORMAT, "description": "landscape — по умолчанию, portrait — вертикальный, square — квадрат"},
                           "seconds": {"type": "integer", "description": "2–5, по умолчанию 5"},
                           "animate_last_image": {"type": "boolean", "description": "true — оживить последнюю картинку из чата"}},
                          ["prompt"]),
}


def path_of(name):
    """A generated file by name; nothing outside the folder."""
    p = media.OUT / str(name)
    return p if re.fullmatch(r"[\w-]+\.(png|webm|jpg|webp)", str(name)) and p.is_file() else None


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
    pack = "image" if name == "generate_image" else "video"
    what = "картинок" if pack == "image" else "видео"
    st = media.status()[pack]
    if not st["supported"]:
        return {"text": f"Ошибка: создание {what} на этом компьютере не поддерживается."}
    if not st["installed"]:
        return {"text": f"Модель для {what} ещё не скачана. Пользователю показана кнопка «Скачать»; после загрузки он повторит просьбу.",
                "need": pack}
    prompt = str(args.get("prompt") or "").strip()[:2000]
    if not prompt:
        return {"text": "Ошибка: пустое описание."}
    if media.blocked(prompt):
        return {"text": "Отказано: сексуализированные изображения детей и подростков не создаются."}
    image, temp = None, False
    fmt = args.get("format") or ("square" if pack == "image" else "landscape")
    if pack == "video":
        if args.get("image"):  # the "animate" button
            image = path_of(args["image"])
        elif args.get("animate_last_image"):
            image, temp = _last_image(chat)
        if (args.get("image") or args.get("animate_last_image")) and not image:
            return {"text": "Ошибка: в чате нет картинки, которую можно оживить."}
        if image:
            fmt = _format_of(image)
    try:
        if before_media:
            try:
                await asyncio.wait_for(before_media(), 30)
            except Exception:
                pass
        t0 = time.time()
        res = await media.generate(pack, prompt, fmt, args.get("seconds") or 5, image,
                                   progress=lambda p: emit({"type": "progress", "tool": name, **p}),
                                   free_memory=lambda: _free_memory(s))
        res["seconds"] = round(time.time() - t0, 1)
        if image and not temp:
            res["source"] = image.name  # "another one" animates the same picture
    finally:
        if temp and image:
            image.unlink(missing_ok=True)
    return {"text": f"{'Картинка создана и уже показана' if pack == 'image' else 'Видео создано и уже показано'} пользователю.", "media": res}
