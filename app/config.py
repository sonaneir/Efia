"""Paths and persistent settings."""
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("LOCALMIND_DATA", ROOT / "data"))
CHATS = DATA / "chats"
SKILLS = DATA / "skills"
WORKSPACE = DATA / "workspace"
SETTINGS_FILE = DATA / "settings.json"
MCP_FILE = DATA / "mcp.json"

for d in (DATA, CHATS, SKILLS, WORKSPACE):
    d.mkdir(parents=True, exist_ok=True)

DEFAULT_SYSTEM = (
    "You are a helpful assistant running locally on the user's computer. "
    "Always answer in the language the user writes in. If fresh information from the internet is needed, "
    "use web_search and fetch_url, and name the sources in the answer. "
    "If a suitable skill is in the list, load it with use_skill first."
)

DEFAULTS = {
    "base_url": "http://localhost:11434",   # local models: Ollama
    "providers": [],                 # more model sources, OpenAI-compatible: [{"id", "name", "url", "key"}]
    "disabled_skills": [],
    "suggest_models": True,          # remind about fresh uncensored models
    "model": "",
    "system_prompt": DEFAULT_SYSTEM,
    "temperature": 0.7,
    "num_ctx": 32768,                # Ollama only: context window
    "language": "",                  # interface language; "" = not chosen yet: English + a question on the first start; "auto" = follow the system
    "think": False,                  # Ollama: reasoning off -> faster answers, nothing hidden to wait for
    "auto_update_models": True,      # Ollama: re-pull models once a day
    "auto_delete_days": 30,          # Ollama: delete models unused this many days (0 = never); default model is kept
    "max_tool_rounds": 20,
    "tool_result_max_chars": 15000,
    "proxy": "",                     # web search / pages / catalog go through it: socks5://127.0.0.1:9150 (Tor), http://user:pass@host:port
    "searxng_url": "",               # optional: use your SearXNG instead of DuckDuckGo
    "workspace": str(WORKSPACE),
    "allow_outside_workspace": False,
    "tools": {
        "web_search": True,
        "fetch_url": True,
        "list_dir": True,
        "read_file": True,
        "write_file": True,
        "generate_image": True,
        "generate_video": True,
        "generate_speech": True,
        "generate_sound": True,
        "run_command": False,
    },
}


def load_settings() -> dict:
    s = json.loads(json.dumps(DEFAULTS))
    if SETTINGS_FILE.exists():
        try:
            saved = json.loads(SETTINGS_FILE.read_text("utf-8"))
            tools = {**s["tools"], **saved.get("tools", {})}
            s.update(saved)
            s["tools"] = tools
            if not Path(s["workspace"]).exists():  # project folder was moved: use the new default
                s["workspace"] = str(WORKSPACE)
            if saved.get("provider") == "openai" and not saved.get("api_url"):
                # old single-provider setup: that server becomes the API source
                saved["api_url"], s["base_url"] = saved.get("base_url", ""), DEFAULTS["base_url"]
            if saved.get("api_url") and "providers" not in saved:  # before several providers there was one address
                s["providers"] = [{"id": "api", "name": "API", "url": saved["api_url"], "key": saved.get("api_key", "")}]
        except Exception:
            pass
    return s


def save_settings(s: dict) -> dict:
    merged = load_settings()
    tools = {**merged["tools"], **s.get("tools", {})}
    merged.update({k: v for k, v in s.items() if k in DEFAULTS})
    merged["tools"] = tools
    SETTINGS_FILE.write_text(json.dumps(merged, ensure_ascii=False, indent=2), "utf-8")
    return merged


def load_mcp_config() -> dict:
    if not MCP_FILE.exists():
        MCP_FILE.write_text(json.dumps({"mcpServers": {}}, indent=2), "utf-8")
    return json.loads(MCP_FILE.read_text("utf-8"))


def save_mcp_config(cfg: dict):
    if not isinstance(cfg.get("mcpServers"), dict):
        raise ValueError('В конфиге должен быть объект "mcpServers"')
    MCP_FILE.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), "utf-8")
