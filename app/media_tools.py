"""generate_image / generate_video / generate_speech / generate_sound for the chat model and for the buttons under a picture."""
import asyncio
import base64
import re
import time
import uuid

from . import media, models_manager, speech
from .builtin_tools import _fn

_FORMAT = {"type": "string", "enum": ["square", "landscape", "portrait"],
           "description": "square — по умолчанию, landscape — горизонтальный, portrait — вертикальный"}
_PROMPT = {"type": "string", "description": "Подробное описание НА АНГЛИЙСКОМ: что в кадре, стиль, свет, ракурс, фон"}
SCHEMAS = {
    "generate_image": _fn("generate_image", "Нарисовать картинку по описанию и показать её пользователю в чате.",
                          {"prompt": _PROMPT, "format": _FORMAT}, ["prompt"]),
    "generate_video": _fn("generate_video", "Создать короткое видео (2–10 секунд), можно со звуком и речью персонажей, и показать его в чате.",
                          {"prompt": {**_PROMPT, "description": _PROMPT["description"] + ", и что происходит: движение, камера. Если нужен звук, опиши "
                                      "и его: шумы, музыку. Реплики пиши в кавычках на языке, на котором их произносят, и укажи язык, например: "
                                      "A man says in Russian: \"Привет, как дела?\""},
                           "sound": {"type": "boolean", "description": "true — со звуком (просят звук, речь, диалог, музыку); false — просили без звука"},
                           "format": {**_FORMAT, "description": "landscape — по умолчанию, portrait — вертикальный, square — квадрат"},
                           "seconds": {"type": "integer", "description": "2–10 со звуком, 2–5 без звука, по умолчанию 5"},
                           "animate_last_image": {"type": "boolean", "description": "true — оживить последнюю картинку из чата"}},
                          ["prompt"]),
    "generate_speech": _fn("generate_speech", "Озвучить текст или разыграть диалог разными голосами и показать запись в чате. "
                           "Сам сочини реплики, если пользователь дал только тему.",
                           {"lines": {"type": "array", "description": "Реплики по порядку. Для простой озвучки — один элемент.",
                                      "items": {"type": "object", "properties": {
                                          "voice": {"type": "string", "description": "Голос НА АНГЛИЙСКОМ: пол, возраст, тембр, манера, например "
                                                    "\"elderly man, deep raspy voice\". У одного персонажа описание всегда одинаковое, слово в слово"},
                                          "text": {"type": "string", "description": "Что сказать, только произносимые слова. Числа и сокращения — словами"},
                                          "tone": {"type": "string", "description": "Необязательно, на английском: настроение этой реплики, например \"angry, fast\""}},
                                          "required": ["text"]}}}, ["lines"]),
    "generate_sound": _fn("generate_sound", "Создать звук без речи: шум, эффект, атмосферу, короткую музыку (2–15 секунд), и показать в чате.",
                          {"prompt": {"type": "string", "description": "Подробное описание звука НА АНГЛИЙСКОМ: источник, характер, громкость, фон"},
                           "seconds": {"type": "integer", "description": "2–15, по умолчанию 5"}}, ["prompt"]),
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
    what = {"image": "картинок", "video": "видео", "film": "видео со звуком и звуков", "speech": "озвучки"}[pack]
    st = media.status()[pack]
    if not st["supported"]:
        return {"text": f"Ошибка: создание {what} на этом компьютере не поддерживается."}
    if not st["installed"]:
        return {"text": f"Модель для {what} ещё не скачана. Пользователю показана кнопка «Скачать»; после загрузки он повторит просьбу.",
                "need": pack}
    lines = speech.clean_lines(args.get("lines") or args.get("text") or "") if pack == "speech" else None
    prompt = " ".join(x["text"] for x in lines) if lines is not None else str(args.get("prompt") or "").strip()[:3000]
    if not prompt:
        return {"text": "Ошибка: пустое описание."}
    if media.blocked(prompt):
        return {"text": "Отказано: сексуализированные изображения детей и подростков не создаются."}
    image, temp = None, False
    fmt = args.get("format") or ("square" if pack == "image" else "landscape")
    if name == "generate_video":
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
    done = {"generate_image": "Картинка создана и уже показана", "generate_video": "Видео создано и уже показано",
            "generate_speech": "Запись создана и уже показана", "generate_sound": "Звук создан и уже показан"}[name]
    return {"text": f"{done} пользователю.", "media": res}
