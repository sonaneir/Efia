# Orin

Десктопный чат в духе Claude Desktop для **локальных** моделей (Ollama, LM Studio, llama.cpp, vLLM, KoboldCpp — всё, что говорит на OpenAI-совместимом API) с доступом в интернет, MCP-серверами и скиллами.

## Запуск

Двойной клик по `run.bat` — при первом запуске он сам создаст окружение в `%LOCALAPPDATA%\LocalMind\venv` и поставит зависимости.

```powershell
.\run.bat            # отдельное окно
.\run.bat --browser  # в браузере
```

Нужен Python 3.11+. Ollama должна быть запущена (`http://localhost:11434`).

## Что умеет

| | |
|---|---|
| **Модели** | Ollama (родной API: thinking, `num_ctx`, vision) или любой OpenAI-совместимый сервер. Модель выбирается сверху. |
| **Интернет** | `web_search` (DuckDuckGo → Bing как запасной, или свой SearXNG) и `fetch_url` (вытаскивает текст страницы). |
| **Файлы** | `list_dir`, `read_file`, `write_file` — по умолчанию только в `data/workspace`. |
| **Команды** | `run_command` (PowerShell) — выключен по умолчанию, включается в Настройки → Инструменты. |
| **MCP** | Настройки → MCP, формат как у Claude Desktop (`mcpServers`: `command`/`args`/`env` или `url`/`headers`). Пример: `examples/demo_mcp_server.py`. |
| **Скиллы** | Папки в `data/skills/<имя>/SKILL.md` с frontmatter `name` и `description`. Модель видит список и подгружает нужный через `use_skill`. |
| **Картинки** | 📎 или Ctrl+V в поле ввода (для vision-моделей). |

Всё хранится в `data/`: `settings.json`, `mcp.json`, `chats/`, `skills/`, `workspace/`.

## Структура

```
main.py              окно (pywebview) + сервер
app/agent.py         цикл: модель → вызовы инструментов → снова модель
app/providers.py     стриминг из Ollama / OpenAI-совместимых серверов
app/builtin_tools.py поиск, загрузка страниц, файлы, shell
app/mcp_manager.py   подключение MCP-серверов
app/skills.py        скиллы
static/              интерфейс
```
