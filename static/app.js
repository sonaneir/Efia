const $ = s => document.querySelector(s);
const api = async (url, opts = {}) => {
  const r = await fetch(url, { headers: { "Content-Type": "application/json" }, ...opts });
  if (!r.ok) throw new Error(errorText(await r.text()) || r.statusText);
  return r.json();
};
// the server answers {"detail": "…"}: show only the text
const errorText = raw => { try { const d = JSON.parse(raw).detail; return typeof d === "string" ? d : raw; } catch { return raw; } };
const escapeHtml = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

let settings = {}, currentId = null, streaming = false, pending = [], pickedSkills = [], skillList = [];
const TOOL_LABELS = {
  web_search: "Поиск в интернете", fetch_url: "Чтение веб-страниц", list_dir: "Просмотр папок",
  read_file: "Чтение файлов", write_file: "Запись файлов", run_command: "Команды оболочки ⚠",
  generate_image: "Создание картинок", generate_video: "Создание видео", generate_speech: "Озвучка и диалоги", generate_sound: "Создание звуков",
};

// ------------------------------------------------------------------ chats list
const PIN_ICON = '<svg class="pin" viewBox="0 0 16 16" width="12" height="12"><path d="M9.5 2.5l4 4-2 1-2.5 2.5.5 3-1.5 1.5-3-3L2.5 14 2 13.5l2.5-2.5-3-3L3 6.5l3 .5L8.5 4.5z" fill="currentColor"/></svg>';
let chatCache = [];
async function loadChats() {
  const q = $("#chatSearch").value.trim();
  chatCache = await api("/api/chats" + (q ? "?q=" + encodeURIComponent(q) : ""));
  const row = c => `
    <div class="chat-item ${c.id === currentId ? "active" : ""} ${c.snippet ? "has-snip" : ""}" data-id="${c.id}">
      ${c.pinned ? PIN_ICON : ""}<span class="ct">${escapeHtml(c.title || "Без названия")}${c.snippet ? `<small>${escapeHtml(c.snippet)}</small>` : ""}</span>
      <button class="more" title="Ещё">⋯</button>
    </div>`;
  if (q) {
    $("#chatList").innerHTML = `<div class="side-label">Найдено: ${chatCache.length}</div>` + (chatCache.map(row).join("") || `<div class="side-empty">Ничего не нашлось</div>`);
    return;
  }
  const pinned = chatCache.filter(c => c.pinned), rest = chatCache.filter(c => !c.pinned);
  $("#chatList").innerHTML = (pinned.length ? `<div class="side-label">Закреплённые</div>${pinned.map(row).join("")}` : "") +
    `<div class="side-label">Чаты</div>${rest.map(row).join("")}`;
}
let menuChat = null;
function closeChatMenu() { $("#chatMenu").hidden = true; document.querySelector(".chat-item.menu-open")?.classList.remove("menu-open"); menuChat = null; }
$("#chatList").addEventListener("click", e => {
  const item = e.target.closest(".chat-item"); if (!item || item.classList.contains("editing")) return;
  if (e.target.closest(".more")) {
    e.stopPropagation();
    if (menuChat === item.dataset.id) return closeChatMenu();
    closeChatMenu(); menuChat = item.dataset.id; item.classList.add("menu-open");
    const c = chatCache.find(x => x.id === menuChat), m = $("#chatMenu"), r = e.target.getBoundingClientRect();
    m.querySelector('[data-cm=pin]').textContent = c?.pinned ? "Открепить" : "Закрепить";
    m.style.top = r.bottom + 4 + "px"; m.style.left = Math.max(8, r.right - 170) + "px"; m.hidden = false;
    return;
  }
  openChat(item.dataset.id);
});
let searchTimer = null;
$("#chatSearch").addEventListener("input", () => { clearTimeout(searchTimer); searchTimer = setTimeout(loadChats, 200); });
$("#chatSearch").addEventListener("keydown", e => {
  if (e.key === "Escape") { e.preventDefault(); e.target.value = ""; loadChats(); $("#input").focus(); }
  if (e.key === "Enter") { const first = document.querySelector(".chat-item"); if (first) openChat(first.dataset.id); }
});
// shortcuts: Ctrl+N new chat, Ctrl+K search chats
document.addEventListener("keydown", e => {
  if (!(e.ctrlKey || e.metaKey) || e.shiftKey || e.altKey || document.querySelector("dialog[open]")) return;
  const k = e.key.toLowerCase();
  if (k === "n" || k === "т") { e.preventDefault(); $("#newChat").click(); }
  if (k === "b" || k === "и") { e.preventDefault(); $("#sideBtn").click(); }
  if ((k === "k" || k === "л") && document.body.classList.contains("no-side")) $("#sideBtn").click();
  if (k === "k" || k === "л") { e.preventDefault(); $("#chatSearch").focus(); $("#chatSearch").select(); }
});
$("#chatList").addEventListener("dblclick", e => { const item = e.target.closest(".chat-item"); if (item) renameChat(item.dataset.id); });
document.addEventListener("click", e => { if (!e.target.closest("#chatMenu")) closeChatMenu(); });
$("#chatMenu").onclick = async e => {
  const b = e.target.closest("[data-cm]"); if (!b || !menuChat) return;
  const id = menuChat, c = chatCache.find(x => x.id === id); closeChatMenu();
  if (b.dataset.cm === "pin") { await api(`/api/chats/${id}`, { method: "PATCH", body: JSON.stringify({ pinned: !c?.pinned }) }); loadChats(); }
  if (b.dataset.cm === "rename") renameChat(id);
  if (b.dataset.cm === "export") {
    const r = await api(`/api/chats/${id}/export`, { method: "POST" });
    toast("Сохранено в «Загрузки»: " + r.path.split(/[\\/]/).pop());
    api("/api/open-folder", { method: "POST", body: JSON.stringify({ path: r.path }) });
  }
  if (b.dataset.cm === "delete") {
    if (!(await uiConfirm("Удалить чат?", "История этого чата исчезнет навсегда.", "Удалить"))) return;
    await api(`/api/chats/${id}`, { method: "DELETE" });
    if (id === currentId) {
      queue = []; renderQueue(); renderCtx(null); currentId = null; renderChat({ messages: [] }); }
    loadChats();
  }
};
function renameChat(id) {
  const item = document.querySelector(`.chat-item[data-id="${id}"]`); if (!item) return;
  const span = item.querySelector(".ct"), old = chatCache.find(x => x.id === id)?.title ?? span.textContent;
  item.classList.add("editing");
  const inp = document.createElement("input"); inp.className = "chat-rename"; inp.value = old; span.replaceWith(inp);
  inp.focus(); inp.select();
  let done = false;
  const finish = async save => {
    if (done) return; done = true;
    const v = inp.value.trim();
    if (save && v && v !== old) await api(`/api/chats/${id}`, { method: "PATCH", body: JSON.stringify({ title: v }) });
    loadChats();
  };
  inp.onkeydown = ev => { if (ev.key === "Enter") finish(true); if (ev.key === "Escape") { ev.preventDefault(); finish(false); } };
  inp.onblur = () => finish(true);
}
$("#newChat").onclick = () => { if (streaming) return toast("Дождитесь конца ответа"); currentId = null; renderCtx(null); renderChat({ messages: [] }); selectDefaultModel(); loadChats(); $("#input").focus(); };

// switching chats/models: the previous model leaves RAM/VRAM, the new one warms up (after a short pause,
// so flicking through chats doesn't reload anything)
let activateTimer = null, lastActivated = null;
function activateModel(name) {
  clearTimeout(activateTimer);
  if (!name || name === lastActivated) return;
  activateTimer = setTimeout(() => {
    if (streaming) return;
    lastActivated = name;
    api("/api/models/activate", { method: "POST", body: JSON.stringify({ model: name }) }).catch(() => {});
  }, 1500);
}
async function openChat(id) {
  if (id === currentId && document.querySelector("#messages .msg")) return;
  if (streaming) return toast("Дождитесь конца ответа");
  currentId = id;
  let chat;
  try { chat = await api(`/api/chats/${id}`); } catch (e) { toast(e.message, "err"); return loadChats(); }
  if (currentId !== id) return;  // another chat was clicked meanwhile
  renderChat(chat); renderCtx(chat.usage);
  if (chat.model && [...$("#modelSelect").options].some(o => o.value === chat.model)) $("#modelSelect").value = chat.model;
  activateModel($("#modelSelect").value);
  loadChats();
}

// ------------------------------------------------------------------ rendering
function renderChat(chat) {
  const box = $("#messages");
  box.innerHTML = "";
  if (!chat.messages.length) { box.append(emptyEl()); return; }
  let block = null;
  const cards = {};
  for (const m of chat.messages) {
    if (m.role === "user") { box.append(userEl(m)); block = null; }
    else if (m.role === "assistant") {
      block = block || newAssistantBlock();
      for (const tc of m.tool_calls || []) {
        let args = {}; try { args = JSON.parse(tc.function.arguments || "{}"); } catch {}
        cards[tc.id] = addToolCard(block, tc.function.name, args);
      }
      if (m.error) addError(block, m.error);
      if (m.content) { const t = textEl(block); t.dataset.raw = m.content; t.innerHTML = renderMarkdown(m.content); }
      if (m.meta) addActions(block, m.meta);
    } else if (m.role === "tool" && cards[m.tool_call_id]) { finishToolCard(cards[m.tool_call_id], m.content); addNote(block, m, m.tool_call_id, cards[m.tool_call_id]); addMedia(block, m, cards[m.tool_call_id].call); }
  }
  scrollDown(true);
}
const SUGGESTIONS = [
  { cls: "blue", icon: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/></svg>', title: "Интернет", texts: [
    "Найди свежие новости про локальные LLM и кратко перескажи с источниками",
    "Найди три лучших ноутбука до 1000 долларов и сравни их в таблице",
    "Что нового в науке за эту неделю? Пять пунктов с ссылками",
    "Составь план поездки в Лиссабон на три дня с адресами",
    "Найди простой рецепт рамена и перечисли, что купить",
    "Какие фильмы этого года хвалят критики? Коротко, о чём каждый",
    "Сравни два города для поездки на выходные: что посмотреть, как добраться и сколько стоит день",
    "Найди три необычных музея рядом с крупным городом и объясни, чем каждый интересен",
    "Собери плейлист из пяти альбомов для спокойного вечера и кратко опиши настроение каждого",
    "Найди простое научное объяснение недавнего открытия и приложи надёжные источники",
    "Составь маршрут прогулки на два часа с парками, интересными зданиями и остановками на кофе",
    "Проверь популярное утверждение о космосе по нескольким источникам и покажи, что известно"] },
  { cls: "green", icon: '<svg viewBox="0 0 24 24"><path d="M4 6a2 2 0 0 1 2-2h4l2 2h6a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2z"/></svg>', title: "Файлы", texts: [
    "Создай в рабочей папке файл notes.md с планом изучения Python на месяц",
    "Посмотри файлы в рабочей папке и коротко расскажи, что в них",
    "Создай файл budget.csv с таблицей расходов на месяц",
    "Напиши страницу-визитку и сохрани её в файл index.html",
    "Сохрани в файл workout.md план тренировок дома на две недели",
    "Напиши скрипт на Python, который переименует фото по дате, и сохрани его",
    "Создай checklist.md с коротким чек-листом подготовки к поездке на выходные",
    "Посмотри текстовые файлы в рабочей папке и найди повторяющиеся темы",
    "Создай таблицу CSV с вымышленными книгами: название, жанр, страницы и оценка",
    "Напиши короткую HTML-страницу с интерактивным списком дел и сохрани её",
    "Сделай в Markdown карточки для изучения десяти английских слов",
    "Создай маленький Python-скрипт, который подсчитывает слова в текстовом файле"] },
  { cls: "pink", icon: '<svg viewBox="0 0 24 24"><rect x="3.5" y="4.5" width="17" height="15" rx="2"/><circle cx="9" cy="10" r="1.6"/><path d="M4 17l5-4 3.5 3 3-2.5 4.5 4"/></svg>', title: "Картинка", texts: [
    "Нарисуй уютную кофейню дождливым вечером, тёплый свет из окон",
    "Нарисуй маяк на скале во время заката, масляная живопись",
    "Нарисуй кота-космонавта, который смотрит на Землю",
    "Нарисуй минималистичный постер с горами и туманом",
    "Нарисуй улицу Токио ночью, неон отражается в лужах",
    "Нарисуй дом на дереве в осеннем лесу, акварель",
    "Нарисуй обложку вымышленной книги о городе на облаках, яркая бумажная аппликация",
    "Создай иллюстрацию подводной библиотеки с маленькими рыбами и мягким светом",
    "Нарисуй постер фестиваля фонариков у моря в стиле ретро-печати",
    "Изобрази уютную мастерскую изобретателя с чертежами и забавными механизмами",
    "Нарисуй карту сказочного острова с вулканом, лесом и маяком",
    "Создай минималистичную иллюстрацию растения, которое светится ночью"] },
  { cls: "purple", icon: '<svg viewBox="0 0 24 24"><path d="M12 3l2.2 5.6L20 11l-5.8 2.4L12 19l-2.2-5.6L4 11l5.8-2.4z"/></svg>', title: "Скиллы", texts: [
    "Используя скилл web-research, сравни Ollama и LM Studio",
    "Используя скилл web-research, сравни электромобили и гибриды",
    "Используя скилл web-research, узнай, полезен ли кофе для здоровья",
    "Используя скилл web-research, сравни Python и Go для новичка",
    "Используя скилл web-research, проверь, правда ли, что у золотой рыбки короткая память",
    "Используя скилл web-research, сравни Obsidian и Notion для заметок",
    "Используя скилл web-research, подбери три открытых курса по основам фотографии",
    "Используя скилл web-research, сравни два приложения для планирования личных задач",
    "Используя скилл web-research, найди несколько способов экономить энергию дома и добавь источники",
    "Используя скилл web-research, собери обзор новых возможностей последней версии Python",
    "Используя скилл web-research, найди идеи доступных однодневных поездок на поезде",
    "Используя скилл web-research, сравни плюсы и минусы электронных книг и бумажных"] },
];
// every new screen takes the next text of each subject: a shuffled deck, no repeats until it runs out
const decks = SUGGESTIONS.map(() => []), lastShown = [];
function nextText(i) {
  const all = SUGGESTIONS[i].texts;
  if (!decks[i].length) {
    decks[i] = all.map(x => [Math.random(), x]).sort((a, b) => a[0] - b[0]).map(x => x[1]);
    if (decks[i].at(-1) === lastShown[i]) decks[i].reverse();
  }
  return lastShown[i] = decks[i].pop();
}
// errors that a newer Ollama may cure, also as they were written in older chats and by Ollama itself
const OLD_OLLAMA = /unknown (?:model architecture|pre-tokenizer)|requires a newer version of Ollama|Установленная Ollama не знает формат/;
const archIn = text => (text.match(/unknown model architecture: '([^']+)'/) || text.match(/не знает формат этой модели \(([^)?]+)\)/) || [])[1] || "";
function addError(block, text) {
  const e = document.createElement("div"); e.className = "error";
  const old = OLD_OLLAMA.test(text), arch = archIn(text);
  e.textContent = old && arch ? `Установленная Ollama не знает формат этой модели (${arch}).` : text;
  block.append(e);
  if (old) block.append(ollamaFix(arch));
}
const copyCommand = cmd => ["Копировать команду", "primary", async () => toast(await copyText(cmd) ? "Скопировано ✓" : "Не удалось скопировать")];
// says what to do about a model the installed Ollama cannot run: update it, or pick another model
function ollamaFix(arch, onDone) {
  const box = document.createElement("div"); box.className = "ofix"; box.hidden = true;
  const show = (text, buttons = [], bar = null) => {
    box.innerHTML = `<span class="ofix-t">${escapeHtml(text)}</span>` + (bar != null ? `<span class="tor-bar"><i style="width:${bar}%"></i></span>` : "");
    for (const [label, kind, fn] of buttons) {
      const b = document.createElement("button"); b.type = "button"; b.className = kind + " small"; b.textContent = label; b.onclick = fn; box.append(b);
    }
    box.hidden = false;
  };
  const later = ["Позже", "ghost", () => box.remove()];
  async function ask() {
    let d; try { d = await api("/api/ollama/engine?arch=" + encodeURIComponent(arch)); } catch { return; }
    if (d.job && d.job.status !== "error") return watch();
    if (d.there === false) return show(`Эту модель пока не запускает ни одна версия Ollama, даже новейшая ${d.latest}. Выберите другую модель.`, [["Выбрать модель", "primary", openModelsTab], later]);
    if (!d.newer && (d.here || d.latest)) return show(d.here ? "Ollama уже обновлена. Отправьте запрос ещё раз." : `У вас новейшая Ollama ${d.installed}, и эту модель она пока не запускает. Выберите другую модель.`, d.here ? [] : [["Выбрать модель", "primary", openModelsTab], later]);
    if (d.command && d.ollama !== "remote") return show(`Обновите Ollama командой в терминале: ${d.command}`, [copyCommand(d.command), later]);
    if (d.ollama === "remote" || !d.can_install) return show("Обновите Ollama на том компьютере, где она работает", [later]);
    show(d.latest ? `Нужна более новая Ollama: установлена ${d.installed}, доступна ${d.latest}.` : "Нужна более новая Ollama.", [["Обновить Ollama", "primary", start], later]);
  }
  async function start() {
    try { await api("/api/ollama/update", { method: "POST" }); } catch (e) { return toast(String(e.message || e), "err"); }
    show("Скачиваю Ollama…", [], 0); setTimeout(watch, 700);
  }
  async function watch() {
    let j = { status: "starting" }; try { j = (await api("/api/setup")).job; } catch {}
    if (j?.status === "error") return show(j.error, [["Повторить", "primary", start], later]);
    if (!j) { show("Ollama обновлена. Отправьте запрос ещё раз."); loadModels(); return onDone?.(); }
    const pct = j.total ? Math.floor(100 * j.completed / j.total) : 0;
    show(j.status === "downloading" ? `Скачиваю Ollama: ${pct}%` : j.status === "installing" ? "Устанавливаю Ollama…" : "Запускаю Ollama…", [], j.status === "downloading" ? pct : null);
    setTimeout(watch, 1000);
  }
  ask();
  return box;
}
const emptyEl = () => {
  const d = document.createElement("div"); d.className = "empty"; d.id = "empty";
  const texts = SUGGESTIONS.map((_, i) => nextText(i));
  d.innerHTML = `<h1>Чем помочь?</h1>
    <p>Локальная модель с доступом в интернет, MCP-серверами и скиллами.</p>
    <div id="setup" hidden></div>
    <div class="cards">${SUGGESTIONS.map((x, i) => `
      <button class="card ${x.cls}" data-i="${i}"><span class="card-icon">${x.icon}</span>
        <span class="card-title">${x.title}</span><span class="card-text">${escapeHtml(texts[i])}</span></button>`).join("")}</div>`;
  d.querySelectorAll(".card").forEach(b => b.onclick = () => {
    $("#input").value = t(texts[+b.dataset.i]); autosize(); $("#input").focus();
  });
  setTimeout(checkSetup, 0);
  return d;
};

// ------------------------------------------------------------------ styled dialogs (instead of browser confirm/alert)
function uiConfirm(title, text = "", okLabel = "OK") {
  return new Promise(resolve => {
    const d = $("#confirmDlg");
    d.querySelector(".c-title").textContent = title;
    d.querySelector(".c-text").textContent = text;
    d.querySelector(".c-ok").textContent = okLabel;
    const done = v => { d.close(); resolve(v); };
    d.querySelector(".c-ok").onclick = () => done(true);
    d.querySelector(".c-cancel").onclick = () => done(false);
    d.oncancel = e => { e.preventDefault(); done(false); };
    d.onclick = e => { if (e.target === d) done(false); };
    d.showModal(); d.querySelector(".c-ok").focus();
  });
}
function toast(text, kind = "") {
  const t = document.createElement("div"); t.className = `toast ${kind}`; t.textContent = text;
  const box = $("#toasts");
  box.append(t);
  // the top layer: above an open settings/confirm dialog (re-shown so it lands above the newest dialog)
  try { if (box.matches(":popover-open")) box.hidePopover(); box.showPopover(); } catch {}
  setTimeout(() => { if (!box.children.length) try { box.hidePopover(); } catch {} }, 3700);
  setTimeout(() => t.classList.add("out"), 3200); setTimeout(() => t.remove(), 3600);
}
function userEl(m) {
  const d = document.createElement("div"); d.className = "msg user"; d.msg = m;
  d.dataset.raw = m.content || "";
  const videos = m.videos || [], docs = m.documents || [];
  const frame = i => videos.some(v => i >= v.start && i < v.start + v.times.length) || docs.some(x => i >= x.start && i < x.start + x.shown.length);
  d.innerHTML = (m.images || []).map((src, i) => frame(i) ? "" : `<img class="thumb" src="${src}" title="Открыть крупно">`).join("") +
    videos.map(v => `<span class="thumb-video" title="${escapeHtml(v.name)}"><img src="${m.images[v.start]}"><i>▶ ${fmtClock(v.duration)}</i></span>`).join("") +
    `<div class="docs" ${docs.length ? "" : "hidden"}>${docs.map(docEl).join("")}</div>` +
    `<div class="bubble" ${m.content ? "" : "hidden"}>${escapeHtml(m.content || "")}</div>` +
    `<div class="u-actions"><button class="ghost small" data-u="copy">Копировать</button><button class="ghost small" data-u="edit">Изменить</button></div>`;
  return d;
}
// a document: its name and how much of it the model got with the question
const DOC_ICON = '<svg viewBox="0 0 24 24" width="18" height="18"><path d="M6 3h8.5L19 7.5V21H6z M14.5 3v4.5H19 M9 12h7M9 15.5h7" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round" stroke-linecap="round"/></svg>';
const docBytes = b => b >= 1e6 ? `${(b / 1e6).toFixed(1)} МБ` : `${Math.max(1, Math.round(b / 1e3))} КБ`;
const docSize = d => d.kind === "pdf" ? `страниц: ${d.count}` : docBytes(d.size);
function docRead(d) {
  if (!(d.given < d.count)) return docSize(d);
  if (d.given == null) return docSize(d);
  if (!d.given) return "Читает по частям";
  return d.kind === "pdf" ? `прочитаны страницы 1–${d.given} из ${d.count}` : `прочитано ${Math.max(1, Math.round(100 * d.given / d.count))}% текста`;
}
const docEl = d => `<span class="doc" title="${escapeHtml(d.name)}">${DOC_ICON}<span><b>${escapeHtml(d.name)}</b><small>${docRead(d)}</small></span></span>`;
const fmtClock = s => `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, "0")}`;
$("#messages").addEventListener("click", e => { if (e.target.matches("img.thumb")) { $("#viewer img").src = e.target.src; $("#viewer").showModal(); } });
// edit a sent message, like in Claude: the chat continues from the edited message
$("#messages").addEventListener("click", e => {
  const b = e.target.closest("[data-u]"); if (!b) return;
  const msg = b.closest(".msg.user");
  if (b.dataset.u === "copy") { copyText(msg.dataset.raw).then(ok => copiedFeedback(b, ok, "Копировать")); return; }
  if (streaming || msg.classList.contains("editing")) return;
  msg.classList.add("editing");
  const bubble = msg.querySelector(".bubble"), acts = msg.querySelector(".u-actions");
  bubble.hidden = acts.hidden = true;
  const box = document.createElement("div"); box.className = "u-edit";
  box.innerHTML = `<textarea rows="3"></textarea><div class="row-btns"><button class="ghost small" data-e="cancel">Отмена</button><button class="primary small" data-e="save">Отправить</button></div>`;
  const ta = box.querySelector("textarea"); ta.value = msg.dataset.raw;
  msg.append(box); ta.focus(); ta.setSelectionRange(ta.value.length, ta.value.length);
  ta.style.height = Math.min(320, ta.scrollHeight + 4) + "px";
  const close = () => { box.remove(); bubble.hidden = !msg.dataset.raw; acts.hidden = false; msg.classList.remove("editing"); };
  const save = () => {
    const text = ta.value.trim(); if (!text) return;
    const k = [...document.querySelectorAll("#messages .msg.user")].indexOf(msg);
    let n = msg; while (n) { const next = n.nextElementSibling; n.remove(); n = next; }  // this message and everything after it
    send(text, false, { editUser: k, images: msg.msg.images, videos: msg.msg.videos, documents: msg.msg.documents });  // what was attached stays
  };
  box.onclick = ev => { const a = ev.target.dataset.e; if (a === "cancel") close(); if (a === "save") save(); };
  ta.onkeydown = ev => {
    if (ev.key === "Escape") { ev.preventDefault(); ev.stopPropagation(); close(); }
    if (ev.key === "Enter" && !ev.shiftKey) { ev.preventDefault(); save(); }
  };
});
function newAssistantBlock() {
  $("#empty")?.remove();
  const d = document.createElement("div"); d.className = "msg assistant";
  $("#messages").append(d); return d;
}
// thinking + tool calls between two chunks of text are grouped into one collapsible "steps" box
// last real content in an answer (the live status line doesn't count)
const lastContent = block => [...block.children].reverse().find(c => !c.classList.contains("live"));
function stepsEl(block, open) {
  let g = lastContent(block);
  if (!g || !g.classList.contains("steps")) {
    g = document.createElement("details"); g.className = "steps"; g.open = !!open;
    g.innerHTML = `<summary><span class="steps-title">Инструменты</span></summary><div class="steps-body"></div>`;
    block.append(g);
  }
  return g;
}
function updateSteps(g) {
  const n = g.querySelectorAll(".tool").length;
  const names = [...new Set([...g.querySelectorAll(".tool")].map(t => t.classList.contains("skill-step")
    ? "скилл " + t.querySelector(".brief").textContent : (LANG === "de" ? t.querySelector("b").textContent : t.querySelector("b").textContent.toLowerCase())))];
  g.querySelector(".steps-title").textContent = n
    ? `${n} ${n === 1 ? "шаг" : n < 5 ? "шага" : "шагов"} · ${names.slice(0, 3).join(", ")}${names.length > 3 ? "…" : ""}`
    : "Инструменты";
  g.classList.toggle("running", !!g.querySelector(".tool.running"));
}
function addThinking(block, text, open) {
  const g = stepsEl(block, open);
  const d = document.createElement("div"); d.className = "think";
  d.innerHTML = `<div class="body"></div>`;
  d.querySelector(".body").textContent = text;
  g.querySelector(".steps-body").append(d); updateSteps(g); return d;
}
const STEP_LABELS = {
  web_search: "Поиск в интернете", fetch_url: "Открыта страница", list_dir: "Просмотр папки", read_file: "Прочитан файл",
  read_document: "Прочитан документ", search_document: "Поиск в документе",
  write_file: "Записан файл", run_command: "Команда", use_skill: "Скилл",
  remember: "Память", forget: "Память", propose_skill: "Черновик скилла",
  generate_image: "Картинка", generate_video: "Видео", generate_speech: "Озвучка", generate_sound: "Звук",
};
const stepLabel = name => STEP_LABELS[name] || (name.includes("__") ? name.split("__").join(" · ") : name);
const SKILL_ICON = '<svg class="skill-ico" viewBox="0 0 16 16" width="14" height="14"><path d="M3 2.5h7.5L13 5v8.5H3z M10.5 2.5V5H13 M5.5 8h5M5.5 10.5h3.5" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linejoin="round"/></svg>';
function addToolCard(block, name, args) {
  const d = document.createElement("details"); d.className = "tool running" + (name === "use_skill" ? " skill-step" : "");
  d.call = { name, args };
  const brief = args.query || args.url || args.path || args.command || args.name || args.prompt || (args.page ? `${args.page}` : "");
  d.innerHTML = `<summary>${name === "use_skill" ? SKILL_ICON : '<span class="dot"></span>'}<b>${escapeHtml(stepLabel(name))}</b> <span class="brief">${escapeHtml(String(brief).slice(0, 90))}</span></summary>
    <div class="label">Аргументы</div><pre>${escapeHtml(JSON.stringify(args, null, 2))}</pre>
    <div class="label">Результат</div><pre class="result">…</pre>`;
  const g = stepsEl(block, streaming); g.querySelector(".steps-body").append(d); updateSteps(g); return d;
}
// Tor is not connected and the model wants to go online: the person decides, nothing goes directly by itself
function askTor(block, ev, card) {
  if (ev.state === "over") { card?.remove(); return null; }
  if (!card) {
    card = document.createElement("div"); card.className = "ask-tor";
    card.innerHTML = `<b></b><p></p><div><button type="button" class="small" data-t="direct">Искать без Tor</button><button type="button" class="small" data-t="wait"></button></div><small>Без Tor сайты увидят ваш адрес. Это только для этого ответа.</small>`;
    const id = currentId;
    card.onclick = async e => {
      const t = e.target.dataset.t; if (!t) return;
      if (t === "direct") { card.querySelectorAll("button").forEach(b => b.disabled = true); return api(`/api/chats/${id}/without-tor`, { method: "POST" }).catch(() => {}); }
      if (card.dataset.state === "error") { card.dataset.state = ""; await api("/api/tor", { method: "POST" }); anon = { state: "starting" }; pollAnon(); }
      else card.classList.add("waiting");  // the line below shows how far it is
    };
    block.append(card);
  }
  const bad = ev.state === "error";
  if (bad) card.classList.remove("waiting");
  if (card.dataset.state !== ev.state) {
    card.dataset.state = ev.state;
    card.querySelector("b").textContent = bad ? "Tor не работает" : "Tor ещё не готов";
    card.querySelector("p").textContent = bad ? "Поиск остановлен." : "Поиск начнётся сам, когда Tor подключится.";
    card.querySelector("[data-t=wait]").textContent = bad ? "Повторить" : "Подождать Tor";
  }
  return card;
}
function finishToolCard(card, result) {
  card.classList.remove("running");
  if (/^(Error|Refused|Tool .* is not available|Ошибка|ОШИБКА|Отказано|Инструмент .* недоступен)/.test(result)) card.classList.add("failed");
  card.querySelector(".result").textContent = result;
  updateSteps(card.closest(".steps"));
}
// what the model changed for good: a note in the memory (can be taken back) or a drafted skill (saved only by the person)
const NOTE_STATE = { undone: "Отменено", saved: "Скилл сохранён", dropped: "Не сохранено" };
function addNote(block, m, id, step) {
  const notes = m.memory || (m.draft ? [m.draft] : []); if (!notes.length) return;
  const g = step.closest(".steps"); step.remove();  // the note says it all: no step beside it
  if (g.querySelector(".tool")) updateSteps(g); else g.remove();
  notes.forEach((n, i) => block.append(noteEl(n, !!m.memory, id, i)));
}
function noteEl(n, memory, id, i) {
  const chat = currentId, d = document.createElement("div");
  if (memory) {
    d.className = "note-line";
    d.innerHTML = `<b>${{ added: "Запомнил", changed: "Исправил в памяти", removed: "Забыл" }[n.did]}</b><span class="note-text">${escapeHtml(n.text)}</span><button type="button" class="ghost small" data-n="undo">Отменить</button>`;
  } else {
    d.className = "draft";
    const rows = [...n.diff], same = rows.map((r, i) => n.update && !rows.slice(Math.max(0, i - 2), i + 3).some(x => x[0] !== " "));
    const body = rows.map(([k, line], i) => same[i] ? (same[i - 1] ? "" : `<i class="gap">⋯</i>`) : `<i class="${n.update ? { "+": "add", "-": "del" }[k] || "" : ""}">${escapeHtml(line) || " "}</i>`).join("");
    d.innerHTML = `<div class="draft-head">${SKILL_ICON}<span class="sk-name">${escapeHtml(n.name)}</span><span class="mtag">${n.update ? "изменения" : "новый скилл"}</span></div>
      <pre>${body}</pre><div class="row-btns"><button type="button" class="ghost small" data-n="drop">Не сохранять</button><button type="button" class="primary small" data-n="save">Сохранить</button></div>`;
  }
  const over = state => {
    d.querySelectorAll("button").forEach(b => b.remove());
    (d.querySelector(".row-btns") || d).insertAdjacentHTML("beforeend", `<span class="took">${NOTE_STATE[state]}</span>`);
    d.classList.toggle("undone", state !== "saved");
  };
  d.onclick = async e => {
    const a = e.target.dataset.n; if (!a) return;
    const all = d.querySelectorAll("button"); all.forEach(b => b.disabled = true);
    try { over((await api(`/api/chats/${chat}/note`, { method: "POST", body: JSON.stringify({ id, n: i, save: a === "save" }) })).state); if (a === "save") refreshSkillList(); }
    catch (err) { toast(err.message, "err"); all.forEach(b => b.disabled = false); }
  };
  if (n.state) over(n.state);
  return d;
}
function textEl(block) {
  let t = lastContent(block);
  if (!t || !t.classList.contains("text")) { t = document.createElement("div"); t.className = "text md"; t.dataset.raw = ""; block.append(t); }
  return t;
}
// auto-scroll follows the answer only while the user is at the bottom; scrolling up stops it
// until they come back down (or press the ↓ button)
let stickBottom = true;
const atBottom = b => b.scrollHeight - b.scrollTop - b.clientHeight < 40;
function scrollDown(force) {
  const b = $("#messages");
  if (force) stickBottom = true;
  if (stickBottom) b.scrollTop = b.scrollHeight;
  updateJump();
}
function updateJump() {
  const b = $("#messages");
  $("#jumpDown").hidden = atBottom(b) || b.scrollHeight <= b.clientHeight;
}
(() => {
  const b = $("#messages");
  const up = () => { if (!atBottom(b)) stickBottom = false; };
  b.addEventListener("wheel", e => { if (e.deltaY < 0) stickBottom = false; }, { passive: true });
  b.addEventListener("touchmove", up, { passive: true });
  b.addEventListener("mousedown", e => { if (e.offsetX > b.clientWidth) setTimeout(up, 0); });  // scrollbar drag
  b.addEventListener("keydown", e => { if (["ArrowUp", "PageUp", "Home"].includes(e.key)) stickBottom = false; });
  b.addEventListener("scroll", () => { if (atBottom(b)) stickBottom = true; else if (!streaming) stickBottom = false; updateJump(); }, { passive: true });
  $("#jumpDown").onclick = () => { stickBottom = true; b.scrollTo({ top: b.scrollHeight, behavior: "smooth" }); };
})();
async function copyText(text) {
  try { if (window.pywebview?.api?.copy && await window.pywebview.api.copy(text)) return true; } catch {}
  try { await navigator.clipboard.writeText(text); return true; } catch {}
  const ta = document.createElement("textarea");  // last resort
  ta.value = text; ta.style.cssText = "position:fixed;opacity:0"; document.body.append(ta); ta.select();
  const ok = document.execCommand("copy"); ta.remove(); return ok;
}
function copiedFeedback(btn, ok, label) {
  btn.textContent = ok ? "Скопировано ✓" : "Не удалось скопировать";
  btn.classList.toggle("done", ok);
  setTimeout(() => { btn.textContent = label; btn.classList.remove("done"); }, 1400);
}
$("#messages").addEventListener("click", async e => {
  if (e.target.classList.contains("copy")) {
    const ok = await copyText(e.target.nextElementSibling.textContent);
    copiedFeedback(e.target, ok, "копировать");
  }
});

// ------------------------------------------------------------------ sending
async function send(content, regenerate = false, opts = {}) {
  if (streaming) return;
  const model = $("#modelSelect").value;
  if (!model) { toast("Выберите модель или проверьте адрес сервера в настройках", "err"); return; }
  setStreaming(true);  // before the first await: a second message sent right away must go to the queue, not to one more chat
  if (!currentId) {
    try { currentId = (await api("/api/chats", { method: "POST" })).id; }
    catch (e) { setStreaming(false); toast(String(e.message || e), "err"); return; }
  }
  const images = opts.images || [], videos = opts.videos || [], documents = opts.documents || [];
  if (!regenerate && !opts.direct) { $("#empty")?.remove(); $("#messages").append(userEl({ content, images, videos, documents })); scrollDown(true); }

  let seconds = null, tps = null, by = model;
  let block = newAssistantBlock(), thinking = null, text = null, cards = {}, renderTimer = null, torCard = null;
  block.classList.add("pending");
  const live = liveStatus(block);
  const flush = () => { if (text) text.innerHTML = renderMarkdown(text.dataset.raw); renderTimer = null; scrollDown(); };

  try {
    const r = await fetch(`/api/chats/${currentId}/send`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ content, images, videos, documents, model, regenerate, regenerate_user: opts.regenUser, skills: opts.skills || [], edit_user: opts.editUser, direct: opts.direct }),
    });
    if (!r.ok) throw new Error(errorText(await r.text()));
    loadChats();  // the chat is saved by now: show it in the list at once, not after the answer
    const reader = r.body.getReader(), dec = new TextDecoder();
    let buf = "";
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buf += dec.decode(value, { stream: true });
      let idx;
      while ((idx = buf.indexOf("\n\n")) >= 0) {
        const line = buf.slice(0, idx); buf = buf.slice(idx + 2);
        if (!line.startsWith("data:")) continue;
        const ev = JSON.parse(line.slice(5));
        if (ev.type !== "status") block.classList.remove("pending");
        live.on(ev);
        switch (ev.type) {
          case "assistant_start": thinking = null; text = null; break;
          case "thinking":
            if (!thinking) thinking = addThinking(block, "", true);
            thinking.querySelector(".body").textContent += ev.text; scrollDown(); break;
          case "text":
            if (thinking) thinking.closest(".steps").open = false;
            if (!text) text = textEl(block);
            text.dataset.raw += ev.text;
            if (!renderTimer) renderTimer = setTimeout(flush, 60);
            break;
          case "tool_start":
            if (text) { flush(); text = null; }
            cards[ev.id] = addToolCard(block, ev.name, ev.args); scrollDown(); break;
          case "tool_end": finishToolCard(cards[ev.id], ev.result); addNote(block, ev, ev.id, cards[ev.id]); addMedia(block, ev, cards[ev.id].call); scrollDown(); break;
          case "documents": {
            const u = [...document.querySelectorAll("#messages .msg.user")].pop();
            if (u) { u.msg.documents = ev.documents; u.querySelector(".docs").innerHTML = ev.documents.map(docEl).join(""); }
            break;
          }
          case "tor": torCard = askTor(block, ev, torCard); scrollDown(); break;
          case "error": addError(block, ev.text); break;
          case "done": seconds = ev.seconds; tps = ev.tps; by = ev.model || model; if (ev.title_pending) waitTitle(currentId, ev.title); break;
          case "usage": renderCtx(ev); break;
        }
        live.last();  // after the new step is on the page, not before
      }
    }
  } catch (err) {
    addError(block, String(err.message || err));
  } finally {
    live.stop(); torCard?.remove();
    if (renderTimer) clearTimeout(renderTimer);
    flush(); block.classList.remove("pending");
    block.querySelectorAll(".tool.running").forEach(c => c.classList.remove("running"));
    block.querySelectorAll(".steps").forEach(g => { updateSteps(g); g.open = false; });
    addActions(block, { seconds: seconds ?? live.elapsed(), model: by, tps });
    setStreaming(false);
    setTimeout(nextFromQueue, 300);
    loadChats();
  }
}
// Claude-style live line while the model works: what it's doing + a running timer
const fmtSecs = s => s < 60 ? `${Math.round(s)} с` : `${Math.floor(s / 60)} мин ${Math.round(s % 60)} с`;
const PHASE = {
  thinking: "Думает", loading: "Загружает модель в память", writing: "Пишет",
  tor: "Ждёт Tor", web_search: "Ищет в интернете", fetch_url: "Читает страницу", use_skill: "Читает скилл",
  read_document: "Читает документ", search_document: "Ищет в документе",
  read_file: "Читает файл", list_dir: "Смотрит папку", write_file: "Сохраняет файл", run_command: "Выполняет команду",
  remember: "Запоминает", forget: "Забывает", propose_skill: "Готовит скилл",
  generate_image: "Рисует", generate_video: "Создаёт видео", generate_speech: "Озвучивает", generate_sound: "Создаёт звук",
};
// animations run on one shared clock: if an element is re-created or moved, it continues
// from the same point instead of jumping back to the start
function syncAnim(el) {
  for (const a of el.getAnimations({ subtree: true })) a.startTime = 0;
}
function liveStatus(block) {
  const el = document.createElement("div"); el.className = "live";
  el.innerHTML = `<span class="live-spin"></span><span class="live-text"></span><span class="live-time">0 с</span>`;
  block.append(el);
  const t0 = performance.now();
  let phase = "thinking", detail = "", before = null;
  const paint = () => {
    el.querySelector(".live-text").textContent = (PHASE[phase] || "Работает") + (detail ? ` · ${detail}` : "") + "…";
    el.querySelector(".live-time").textContent = fmtSecs((performance.now() - t0) / 1000);
  };
  const timer = setInterval(paint, 250); paint(); syncAnim(el);
  return {
    on(ev) {
      if (ev.type === "status") phase = ev.phase;
      else if (ev.type === "tor") {
        if (ev.state === "over") { if (before) [phase, detail] = before; before = null; }
        else { before ||= [phase, detail]; phase = "tor"; detail = ev.state === "error" ? "" : `${ev.progress || 0}%`; }
      }
      else if (ev.type === "progress") { phase = ev.tool; detail = ev.stage === "sampling" ? `${ev.pct}%` : ev.stage === "decoding" && ev.pct ? `сохраняет результат · ${ev.pct}%` : { free: "освобождает память", loading: "готовит модель", decoding: "сохраняет результат" }[ev.stage] || ""; }
      else if (ev.type === "tool_start") {
        phase = PHASE[ev.name] ? ev.name : "thinking";
        detail = String(ev.args?.query || ev.args?.name || (ev.args?.url || "").replace(/^https?:\/\/(www\.)?/, "").split("/")[0] || "").slice(0, 40);
        if (!PHASE[ev.name]) detail = stepLabel(ev.name);
      } else if (ev.type === "tool_end") { phase = "thinking"; detail = ""; }
      else if (ev.type === "assistant_start" && phase !== "loading") { phase = "thinking"; detail = ""; }
      else if (ev.type === "text") { phase = "writing"; detail = ""; }
      if (ev.type !== "text") paint();
    },
    // keep it under the latest content; moving a node restarts its CSS animations, so only when needed
    last() { if (block.lastElementChild !== el) { block.append(el); syncAnim(el); } },
    elapsed: () => (performance.now() - t0) / 1000,
    stop() { clearInterval(timer); el.remove(); },
  };
}

function addActions(block, meta = {}) {
  const bar = document.createElement("div"); bar.className = "actions";
  bar.innerHTML = `<button class="ghost small" data-a="copy">Копировать</button><button class="ghost small" data-a="regen">↻ Заново</button>` +
    (meta.seconds != null ? `<span class="took" title="${escapeHtml(meta.model || "")}">${fmtSecs(meta.seconds)}${meta.tps ? ` · ${Math.round(meta.tps)} ток/с` : ""}${meta.model ? " · " + escapeHtml(prettyModel(meta.model).title) : ""}</span>` : "");
  bar.onclick = e => {
    const a = e.target.dataset.a;
    if (a === "copy") copyText([...block.querySelectorAll(".text")].map(t => t.dataset.raw).join("\n\n")).then(ok => copiedFeedback(e.target, ok, "Копировать"));
    if (a === "regen") {
      if (streaming) return toast("Дождитесь конца ответа");
      // the question above this answer is asked again; whatever came after it goes away, as with editing
      const all = [...document.querySelectorAll("#messages .msg")], before = all.slice(0, all.indexOf(block)).filter(x => x.matches(".user"));
      const k = before.length - 1, from = before[k];
      while (from?.nextElementSibling) from.nextElementSibling.remove();
      send("", true, { regenUser: k });
    }
  };
  block.append(bar);
}
function setStreaming(on) {
  streaming = on;
  $("#stopBtn").hidden = !on;
  $("#stopBtn").classList.remove("stopping");
  $("#sendBtn").classList.toggle("queue-mode", on);
  $("#sendBtn").title = on ? "Поставить в очередь" : "Отправить";
  $("#input").placeholder = on ? "Напишите следующее — отправится, когда модель закончит" : "Спросите что-нибудь…  / — скиллы";
  $("#status").textContent = "";
}

// ------------------------------------------------------------------ context window meter
const fmtK = n => n >= 1000 ? (n / 1000).toFixed(n >= 10000 ? 0 : 1) + "k" : String(n);
function renderCtx(u) {
  const m = $("#ctxMeter");
  if (!u || !u.tokens) { m.hidden = true; return; }
  m.hidden = false;
  const pct = u.ctx ? Math.min(100, Math.round(100 * u.tokens / u.ctx)) : null;
  m.className = pct == null ? "" : pct >= 85 ? "full" : pct >= 60 ? "warn" : "";
  m.querySelector(".ring").style.strokeDasharray = `${pct ?? 0} 100`;
  m.querySelector(".ctx-text").textContent = pct == null ? `${fmtK(u.tokens)} ток.` : pct >= 85 ? `${pct}% · начните новый чат` : `${pct}%`;
  m.title = pct == null
    ? `Контекст: ${u.tokens.toLocaleString()} токенов`
    : `Контекст: ${u.tokens.toLocaleString()} из ${u.ctx.toLocaleString()} токенов (${pct}%).\n` +
      (pct >= 85 ? "Окно почти заполнено: модель начнёт забывать начало разговора. Лучше начать новый чат."
                 : "Когда шкала заполнится, модель начнёт забывать начало разговора.");
}
function stopAnswer() {
  if (!streaming || !currentId) return;
  $("#stopBtn").classList.add("stopping");
  api(`/api/chats/${currentId}/stop`, { method: "POST" });
}
$("#stopBtn").onclick = stopAnswer;
// Esc stops the answer, like in Claude (unless a menu, dialog or rename field is open)
document.addEventListener("keydown", e => {
  if (e.key !== "Escape" || !streaming || e.defaultPrevented) return;
  if (document.querySelector("dialog[open]") || document.querySelector("#chatMenu:not([hidden]), #modelMenu:not([hidden]), #slashMenu:not([hidden])")) return;
  if (e.target.closest?.(".chat-rename, .u-edit")) return;
  stopAnswer();
});

$("#composer").addEventListener("submit", e => {
  e.preventDefault();
  const v = $("#input").value.trim();
  if (attaching) return toast("Подождите, файл ещё готовится");
  if (!v && !pending.length) return;
  const item = { content: v, images: [], videos: [], documents: [], skills: pickedSkills.splice(0) };
  for (const p of pending) {
    if (p.doc) item.documents.push({ ...p.doc, start: item.images.length, shown: p.doc.scans });
    if (p.times) item.videos.push({ name: p.name, duration: p.duration, start: item.images.length, times: p.times });
    item.images.push(...(p.frames || [p.src]));
  }
  if (item.images.length > MAX_PICTURES) return toast("Слишком много картинок и сканов для одного вопроса: отправьте их по частям", "err");
  pending = []; renderAttachments(); renderSkillChips();
  $("#input").value = ""; autosize();
  if (streaming) { queue.push(item); renderQueue(); return; }  // like Claude: it waits its turn
  send(item.content, false, item);
});

// ------------------------------------------------------------------ queue (messages typed while the model answers)
let queue = [];
function renderQueue() {
  $("#queue").innerHTML = queue.map((q, i) => `
    <div class="q-item"><span class="q-label">В очереди</span><span class="q-text">${escapeHtml(q.content || (q.documents?.length ? q.documents[0].name : q.videos?.length ? "(видео)" : "(картинка)"))}</span>
      <button type="button" class="ghost small" data-q="now" data-i="${i}" title="Остановить текущий ответ и отправить это">Отправить сейчас</button>
      <button type="button" class="q-x" data-q="del" data-i="${i}" title="Убрать из очереди">×</button></div>`).join("");
}
$("#queue").onclick = e => {
  const b = e.target.closest("[data-q]"); if (!b) return;
  const [item] = queue.splice(+b.dataset.i, 1);
  if (b.dataset.q === "del") item.documents?.forEach(dropDocument);
  if (b.dataset.q === "now") { queue.unshift(item); if (currentId) api(`/api/chats/${currentId}/stop`, { method: "POST" }); }
  renderQueue();
};
function nextFromQueue() {
  if (!queue.length || streaming) return;
  const item = queue.shift(); renderQueue();
  send(item.content, false, item);
}
$("#input").addEventListener("keydown", e => {
  if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); $("#composer").requestSubmit(); }
});
const autosize = () => { const t = $("#input"); t.style.height = "auto"; t.style.height = Math.min(t.scrollHeight, 260) + "px"; };
$("#input").addEventListener("input", autosize);

// ------------------------------------------------------------------ attachments: button, paste, drag and drop
const MAX_SIDE = 1568, FRAME_SIDE = 640, MAX_FRAMES = 16, MAX_PICTURES = 48;  // larger pictures only cost time and context
let attaching = 0;
function shrink(el, w, h, side, type = "image/jpeg") {
  const k = Math.min(1, side / Math.max(w, h)), c = document.createElement("canvas");
  c.width = Math.max(1, Math.round(w * k)); c.height = Math.max(1, Math.round(h * k));
  const g = c.getContext("2d");
  if (type === "image/jpeg") { g.fillStyle = "#fff"; g.fillRect(0, 0, c.width, c.height); }
  g.drawImage(el, 0, 0, c.width, c.height);
  return c.toDataURL(type, .9);
}
const once = (el, ok, ms = 15000) => new Promise((res, rej) => {
  const t = setTimeout(() => rej(new Error("timeout")), ms);
  el.addEventListener(ok, () => { clearTimeout(t); res(); }, { once: true });
  el.addEventListener("error", () => { clearTimeout(t); rej(new Error("format")); }, { once: true });
});
async function readImage(url, f) {
  const img = new Image(), ready = once(img, "load"); img.src = url; await ready;
  const w = img.naturalWidth || 1024, h = img.naturalHeight || 1024;
  return { src: shrink(img, w, h, MAX_SIDE, f.type === "image/png" && f.size < 3e6 ? "image/png" : "image/jpeg") };
}
// models look at pictures, not at video files: take frames evenly over the whole clip
async function readVideo(url, f) {
  const v = document.createElement("video"); v.muted = true; v.preload = "auto"; v.playsInline = true;
  const ready = once(v, "loadeddata"); v.src = url; await ready;
  if (!isFinite(v.duration)) {  // clips recorded in a browser don't know their length until seeked to the end
    const end = once(v, "seeked"); v.currentTime = 1e7; await end;
  }
  const duration = isFinite(v.duration) ? v.duration : v.currentTime, n = Math.max(2, Math.min(MAX_FRAMES, Math.ceil(duration)));
  if (!v.videoWidth) throw new Error("format");
  const frames = [], times = [];
  for (let i = 0; i < n; i++) {
    const at = duration * (i + .5) / n, seeked = once(v, "seeked");
    v.currentTime = at; await seeked;
    frames.push(shrink(v, v.videoWidth, v.videoHeight, FRAME_SIDE)); times.push(+at.toFixed(1));
  }
  v.removeAttribute("src"); v.load();
  return { name: f.name, duration: +duration.toFixed(1), frames, times, src: frames[0] };
}
// PDF, Word, text: Efia takes the text out on this computer; scanned pages come back as pictures
async function readDocument(f, ctl) {
  const r = await fetch("/api/documents?name=" + encodeURIComponent(f.name), { method: "POST", body: f, signal: ctl.signal });
  if (!r.ok) throw new Error(errorText(await r.text()));
  const doc = await r.json(), frames = [];
  for (const n of doc.scans) {
    const img = new Image(), ready = once(img, "load"); img.src = `/api/documents/${doc.id}/${n}.png`; await ready;
    if (ctl.signal.aborted) { dropDocument(doc); throw new Error("aborted"); }
    frames.push(shrink(img, img.naturalWidth, img.naturalHeight, MAX_SIDE));
  }
  return { name: f.name, doc, frames };
}
const dropDocument = d => api(`/api/documents/${d.id}`, { method: "DELETE" }).catch(() => {});
async function attachDocument(f) {
  if (f.size > 100 * 2 ** 20) return toast(`${f.name}: ${tr("Файл больше 100 МБ")}`, "err");
  const wait = { name: f.name, reading: true, ctl: new AbortController() };
  pending.push(wait); attaching++; renderAttachments();
  try {
    const got = await readDocument(f, wait.ctl), i = pending.indexOf(wait);
    if (i < 0) dropDocument(got.doc); else pending[i] = got;
  } catch (e) {
    const i = pending.indexOf(wait);
    if (i >= 0) { pending.splice(i, 1); toast(`${f.name}: ${tr(e.message)}`, "err"); }  // not when the person took it away
  } finally { attaching--; renderAttachments(); }
}
async function attachFiles(files) {
  for (const f of files) {
    const video = f.type.startsWith("video/") || /\.(mkv|mov|avi|m4v)$/i.test(f.name);
    if (!video && !f.type.startsWith("image/")) { attachDocument(f); continue; }  // several are read at once
    const url = URL.createObjectURL(f);
    attaching++; renderAttachments();
    try { pending.push(await (video ? readVideo : readImage)(url, f)); }
    catch { toast(`Не удалось открыть файл ${f.name}: этот формат не поддерживается`, "err"); }
    finally { URL.revokeObjectURL(url); attaching--; renderAttachments(); }
  }
}
$("#fileInput").onchange = e => { const files = [...e.target.files]; e.target.value = ""; attachFiles(files); };
$("#input").addEventListener("paste", e => { const files = [...e.clipboardData.files]; if (files.length) { e.preventDefault(); attachFiles(files); } });
const hasFiles = e => [...(e.dataTransfer?.types || [])].includes("Files");
window.addEventListener("dragover", e => { if (hasFiles(e)) { e.preventDefault(); document.body.classList.toggle("dropping", !document.querySelector("dialog[open]")); } });
window.addEventListener("dragleave", e => { if (!e.relatedTarget) document.body.classList.remove("dropping"); });
window.addEventListener("drop", e => {
  if (!hasFiles(e)) return;
  e.preventDefault(); document.body.classList.remove("dropping");
  const files = [...e.dataTransfer.files];
  if (!document.querySelector("dialog[open]")) { attachFiles(files); $("#input").focus(); }
  else if (!$("[data-pane=skills]").hidden) files.forEach(importSkill);
});
function renderAttachments() {
  $("#attachments").innerHTML = pending.map((p, i) => p.doc || p.reading
    ? `<span class="att doc" title="${escapeHtml(p.name)}">${p.reading ? '<span class="live-spin"></span>' : DOC_ICON}<span><b>${escapeHtml(p.name)}</b><small>${p.reading ? "Читает файл" : docSize(p.doc)}</small></span><button type="button" data-i="${i}" title="Убрать">×</button></span>`
    : `<span class="att" title="${escapeHtml(p.name || "")}"><img src="${p.src}">${p.times ? `<i>▶ ${fmtClock(p.duration)}</i>` : ""}<button type="button" data-i="${i}" title="Убрать">×</button></span>`).join("") +
    (attaching > pending.filter(p => p.reading).length ? '<span class="att busy"><span class="live-spin"></span></span>' : "");
  renderVisionHint();
}
// the chosen model is blind: say so before the question is sent, not after
function renderVisionHint() {
  const box = $("#visionHint"), cur = $("#modelSelect").value, blind = pending.some(p => p.src || p.frames?.length) && modelInfo[cur]?.vision === false;
  box.hidden = !blind; if (!blind) return;
  const other = Object.values(modelInfo).filter(m => m.vision && !m.same_as).sort((a, b) => b.size - a.size)[0];
  box.innerHTML = `<span>${pending.some(p => p.src) ? "Эта модель не видит картинки" : "В документе сканы, а эта модель не видит картинки"}</span>` + (other
    ? `<button type="button" class="small" data-see="${escapeHtml(other.id)}">Переключить на ${escapeHtml(prettyModel(other.id).title)}</button>`
    : `<button type="button" class="small" data-see="">Выбрать модель, которая видит</button>`);
}
$("#visionHint").onclick = e => {
  const b = e.target.closest("[data-see]"); if (!b) return;
  if (!b.dataset.see) return openModelsTab();
  $("#modelSelect").value = b.dataset.see; activateModel(b.dataset.see);
};
$("#attachments").onclick = e => { if (e.target.dataset.i) { const [p] = pending.splice(+e.target.dataset.i, 1); p.ctl?.abort(); if (p.doc) dropDocument(p.doc); renderAttachments(); } };

// ------------------------------------------------------------------ models
let modelRetry = 0;
async function loadModels() {
  let models = [], error = "";
  try { ({ models, error } = await api("/api/models")); } catch (e) { error = e.message; }
  // Ollama often starts a few seconds after Windows/Efia: keep trying for a minute instead of showing "no models"
  if ((error || !models.length) && modelRetry < 20) {
    modelRetry++;
    $("#modelBtn").classList.add("loading"); $("#modelBtnName").textContent = "Загрузка моделей…";
    setTimeout(loadModels, 3000);
    return;
  }
  modelRetry = models.length ? 0 : modelRetry;
  $("#modelBtn").classList.remove("loading");
  const sel = $("#modelSelect"), prev = sel.value, ids = models.map(m => m.id);
  for (const k in modelInfo) delete modelInfo[k];
  for (const m of models) modelInfo[m.id] = m;
  sel.innerHTML = models.map(m => `<option value="${escapeHtml(m.id)}">${escapeHtml(m.id)}</option>`).join("") || `<option value="">— нет моделей —</option>`;
  if (currentId && ids.includes(prev)) sel.value = prev;  // keep this chat's choice
  else if (settings.model && ids.includes(settings.model)) sel.value = settings.model;
  $("#status").textContent = error ? "⚠ сервер моделей недоступен" : "";
  $("#status").title = error || "";
}
// ------------------------------------------------------------------ header model menu
// The hidden <select> stays the source of truth (other code reads/sets it); this draws a nicer menu over it.
const modelInfo = {};  // id -> {source, summary, tags, params, size}
function prettyModel(name) {
  let n = name.replace(/^api:(.*?::)?/, "").replace(/^hf\.co\//, ""), tag = "";
  const i = n.lastIndexOf(":"); if (i > 0) { tag = n.slice(i + 1); n = n.slice(0, i); }
  const parts = n.split("/"), title = parts.pop().replace(/[-_.]gguf$/i, "");
  const sub = [parts.join("/"), tag && tag !== "latest" ? tag : ""].filter(Boolean);
  return { title, sub };
}
function syncModelBtn() {
  const sel = $("#modelSelect"), v = sel.value;
  $("#modelBtnName").textContent = v ? prettyModel(v).title : "Нет моделей";
  $("#modelBtnSrc").textContent = !v ? "" : modelInfo[v]?.source === "api" ? "API" : modelInfo[v]?.source === "server" ? modelInfo[v].provider : "локальная";
  $("#modelBtn").title = v || "";
  $("#modelBtn .model-dot").classList.toggle("off", !v);
  renderVisionHint();
}
{
  const sel = $("#modelSelect"), d = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, "value");
  Object.defineProperty(sel, "value", { get() { return d.get.call(this); }, set(v) { d.set.call(this, v); syncModelBtn(); } });
  new MutationObserver(syncModelBtn).observe(sel, { childList: true });
}
const CHECK = '<svg class="mm-check" viewBox="0 0 16 16" width="16" height="16"><path d="M3.5 8.5l3 3 6-7" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>';
const modelTags = tags => (tags || []).map(t => `<span class="mtag ${t === "без цензуры" ? "free" : ""}">${escapeHtml(t)}</span>`).join("");
function renderModelMenu() {
  const sel = $("#modelSelect");
  // a copy of another model (same file, other name) is listed once, unless this chat uses it
  const names = [...sel.options].map(o => o.value).filter(n => n && (!modelInfo[n]?.same_as || n === sel.value));
  const item = n => {
    const p = prettyModel(n), info = modelInfo[n] || {};
    const sub = [...p.sub, info.params, info.size ? fmtSize(info.size) : ""].filter(Boolean).join(" · ");
    return `<button type="button" class="mm-item ${n === sel.value ? "sel" : ""}" data-model="${escapeHtml(n)}" title="${escapeHtml(n)}">
      <div class="mm-text"><div class="mm-name">${escapeHtml(p.title)}${n === settings.model ? '<span class="tag">по умолчанию</span>' : ""}</div>
      ${info.summary ? `<div class="mm-desc">${escapeHtml(info.summary)}</div>` : ""}
      ${info.tags?.length ? `<div class="mm-tags">${modelTags(info.tags)}</div>` : ""}
      ${sub ? `<div class="mm-sub">${escapeHtml(sub)}</div>` : ""}</div>${CHECK}</button>`;
  };
  const local = names.filter(n => (modelInfo[n]?.source || "local") === "local"), others = new Map();  // provider -> its models
  for (const n of names) if (modelInfo[n]?.provider) { const k = modelInfo[n].provider; others.has(k) ? others.get(k).push(n) : others.set(k, [n]); }
  const group = (label, hint, list) => list.length ? `<div class="mm-label">${label}<span>${hint}</span></div>${list.map(item).join("")}` : "";
  const items = [group("Локальные", "на этом компьютере, без интернета", local), ...[...others].map(([p, list]) =>
    group(escapeHtml(p), modelInfo[list[0]].source === "server" ? "локальный сервер" : "по API, на сервере провайдера", list))].filter(Boolean).join('<div class="mm-sep"></div>');
  $("#modelMenu").innerHTML = `${names.length > 12 ? '<input class="mm-search" placeholder="Найти модель">' : ""}<div class="mm-scroll">${items || '<div class="mm-sub" style="padding:6px 9px">Моделей нет</div>'}</div>
    <div class="mm-sep"></div>
    <button type="button" class="mm-item mm-foot" data-manage><svg viewBox="0 0 16 16" width="16" height="16"><path d="M8 3v10M3 8h10" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>Управление моделями…</button>`;
}
function closeModelMenu() { $("#modelMenu").hidden = true; $("#modelBtn").classList.remove("open"); }
$("#modelBtn").onclick = async e => {
  e.stopPropagation();
  if (!$("#modelMenu").hidden) return closeModelMenu();
  renderModelMenu(); $("#modelMenu").hidden = false; $("#modelBtn").classList.add("open");
  $("#modelMenu .sel")?.scrollIntoView({ block: "nearest" });
  $("#modelMenu .mm-search")?.focus();
};
$("#modelMenu").addEventListener("input", e => {
  const q = e.target.value.trim().toLowerCase();
  for (const b of document.querySelectorAll("#modelMenu .mm-item[data-model]")) b.hidden = !!q && !b.dataset.model.toLowerCase().includes(q);
  let label = null;  // a provider with no matches hides its heading too
  for (const el of $("#modelMenu .mm-scroll").children) {
    if (el.matches(".mm-sep")) el.hidden = !!q;
    else if (el.matches(".mm-label")) { label = el; el.hidden = !!q; }
    else if (label && !el.hidden) label.hidden = false;
  }
});
$("#modelMenu").onclick = e => {
  const it = e.target.closest(".mm-item"); if (!it) return;
  if (it.dataset.manage !== undefined) {
    closeModelMenu(); openModelsTab(); return;
  }
  $("#modelSelect").value = it.dataset.model; closeModelMenu(); activateModel(it.dataset.model);
};
document.addEventListener("click", e => { if (!e.target.closest(".model-pill")) closeModelMenu(); });
document.addEventListener("keydown", e => { if (e.key === "Escape") { closeModelMenu(); closeChatMenu(); } });

// the header picker chooses the model for this chat; the default is set in Settings → Models
function selectDefaultModel() {
  const sel = $("#modelSelect");
  if (settings.model && [...sel.options].some(o => o.value === settings.model)) sel.value = settings.model;
}

// quick switches under the composer: the model uses enabled tools on its own, a click turns one off
const QUICK_TOOLS = [
  ["web_search", "Поиск в интернете", '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/>'],
  ["fetch_url", "Чтение сайтов", '<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>'],
  ["read_file", "Файлы", '<path d="M4 6a2 2 0 0 1 2-2h4l2 2h6a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2z"/>', ["list_dir", "read_file"]],
  ["write_file", "Запись файлов", '<path d="M12 20h9M16.5 3.5a2.1 2.1 0 1 1 3 3L7 19l-4 1 1-4z"/>'],
  ["generate_image", "Картинки", '<rect x="3.5" y="4.5" width="17" height="15" rx="2"/><circle cx="9" cy="10" r="1.6"/><path d="M4 17l5-4 3.5 3 3-2.5 4.5 4"/>'],
  ["generate_video", "Видео", '<rect x="3" y="6" width="12.5" height="12" rx="2"/><path d="M15.5 10.5l5-3v9l-5-3"/>'],
  ["generate_speech", "Звук", '<path d="M4 10v4M8 7v10M12 4v16M16 8v8M20 10.5v3"/>', ["generate_speech", "generate_sound"]],
  ["run_command", "Команды", '<path d="M4 17l6-6-6-6M12 19h8"/>'],
];
function renderToolBadges() {
  const t = settings.tools || {};
  window.noRemoteImages = !!settings.proxy;
  $("#toolBadges").innerHTML = QUICK_TOOLS.map(([k, label, icon, group]) => {
    const on = (group || [k]).some(x => t[x]);
    return `<button type="button" class="qtool ${on ? "on" : ""}" data-k="${k}" title="${on ? "Модель использует сама, когда нужно. Нажмите, чтобы выключить" : "Выключено. Нажмите, чтобы включить"}">
      <svg viewBox="0 0 24 24">${icon}</svg>${label}</button>`;
  }).join("") + (settings.proxy ? `<button type="button" class="qtool anon" id="anon"><svg viewBox="0 0 24 24"><path d="M12 3l7 3v5c0 4.5-3 8.3-7 10-4-1.7-7-5.5-7-10V6z"/></svg><span></span></button>` : "");
  paintAnon(); pollAnon();
}
// says what is true now, not what is chosen in the settings
let anon = { state: "starting" }, anonTimer = null;
function paintAnon() {
  const b = $("#anon"); if (!b) return;
  const isTor = settings.proxy.trim().toLowerCase() === "tor", ok = anon.state === "ready", bad = anon.state === "error";
  b.classList.toggle("ok", ok); b.classList.toggle("bad", bad);
  const text = ok ? (isTor ? "Tor" : "Прокси") : bad ? (isTor ? "Tor не работает" : "Прокси не отвечает")
    : !isTor ? "Проверяю прокси…" : `Tor ${anon.progress || 0}%`;
  const el = b.querySelector("span"); if (b.dataset.t !== text) { b.dataset.t = text; el.textContent = text; }
  b.title = ok ? (isTor ? "Через Tor" : "Через прокси") + "\nСайты видят чужой адрес, а не ваш" : "Запросы в интернет не отправляются: напрямую Efia их не пустит" + (bad ? "\nНажмите, чтобы узнать причину" : "");
}
async function pollAnon() {
  clearTimeout(anonTimer);
  if (!settings.proxy) return;
  if (document.visibilityState === "visible") { try { anon = await api("/api/proxy"); } catch {} paintAnon(); }
  anonTimer = setTimeout(pollAnon, anon.state === "ready" || anon.state === "error" ? 10000 : 1000);
}
$("#toolBadges").onclick = async e => {
  const b = e.target.closest(".qtool"); if (!b) return;
  if (b.id === "anon") { $("#openSettings").click(); document.querySelector("[data-tab=tools]").click(); $("#proxyInput").scrollIntoView({ block: "center" }); return; }
  const spec = QUICK_TOOLS.find(x => x[0] === b.dataset.k), keys = spec[3] || [spec[0]];
  const on = !b.classList.contains("on");
  if (on && spec[0] === "run_command" && !(await uiConfirm("Разрешить команды?", "Модель сможет сама запускать команды терминала на этом компьютере.", "Разрешить"))) return;
  const tools = Object.fromEntries(keys.map(k => [k, on]));
  settings = await api("/api/settings", { method: "POST", body: JSON.stringify({ tools }) });
  renderToolBadges();
};
document.querySelectorAll("[data-proxy]").forEach(b => b.onclick = () => {
  $("#proxyInput").value = b.dataset.proxy; $("#proxyResult").textContent = "";
  if (b.dataset.proxy === "tor") { anon = { state: "starting" }; api("/api/settings", { method: "POST", body: JSON.stringify({ proxy: "tor" }) }).then(s => { settings = s; renderToolBadges(); pollTor(); }); }
  else pollTor();  // another way is chosen: what happened to Tor no longer matters
});
let torTimer = null;
async function pollTor() {
  clearTimeout(torTimer);
  const box = $("#torStatus");
  if ($("#proxyInput").value.trim().toLowerCase() !== "tor" || !dlg.open) { box.hidden = true; return; }
  let st; try { st = await api("/api/tor"); } catch { return; }
  box.hidden = false;
  box.className = "hint tor-" + st.state;
  box.querySelector("i").style.width = (st.state === "ready" ? 100 : st.progress || 0) + "%";
  const label = { off: "Tor выключен — сохраните настройки, чтобы запустить", downloading: `Скачиваю Tor… ${st.progress}%`,
    starting: `${st.message} ${st.progress}%`, ready: st.message + " ✓", error: "!" + st.message + st.detail }[st.state] || st.message;
  if (box.dataset.t !== label) {  // separate pieces: each is translated by itself
    box.dataset.t = label; const t = box.querySelector(".tor-text");
    t.textContent = st.state === "error" ? st.message || "Tor не запустился." : label;
    if (st.state === "error") {
      const why = document.createElement("code"), again = document.createElement("button");
      why.textContent = st.detail || ""; again.type = "button"; again.className = "small"; again.textContent = "Повторить";
      again.onclick = async () => { await api("/api/tor", { method: "POST" }); anon = { state: "starting" }; pollTor(); pollAnon(); };
      t.append(why, again);
    }
  }
  if (st.state === "downloading" || st.state === "starting" || st.state === "off") torTimer = setTimeout(pollTor, 700);
}
$("#proxyInput").addEventListener("input", pollTor);
$("#proxyCheck").onclick = async () => {
  const out = $("#proxyResult"); out.className = "hint"; out.textContent = "Проверяю…";
  if ($("#proxyInput").value.trim().toLowerCase() === "tor") pollTor();
  const d = await api("/api/proxy/check", { method: "POST", body: JSON.stringify({ proxy: $("#proxyInput").value }) });
  if (!d.ok) { out.className = "err"; out.textContent = d.raw || d.proxied === false ? d.error : "Прокси не отвечает: " + d.error; return; }
  out.className = d.proxied ? "ok" : "hint";
  out.textContent = (d.proxied ? "Сайты видят IP: " : "Без прокси сайты видят ваш IP: ") + d.ip + (d.tor ? " · через Tor ✓" : "");
};
// ------------------------------------------------------------------ settings dialog
const dlg = $("#settings");
document.querySelectorAll(".tabs button").forEach(b => b.onclick = () => {
  document.querySelectorAll(".tabs button").forEach(x => x.classList.toggle("active", x === b));
  document.querySelectorAll("[data-pane]").forEach(p => p.hidden = p.dataset.pane !== b.dataset.tab);
  if (b.dataset.tab === "mcp") loadMcp();
  if (b.dataset.tab === "skills") loadSkills();
  if (b.dataset.tab === "memory") loadMemory();
  if (b.dataset.tab === "models") { loadOllamaModels(); loadCatalog(); pollMedia(); }
  if (b.dataset.tab !== "skills") closeSkillEditor();
});
// ------------------------------------------------------------------ theme, sidebar, updates
let themeNext = null;  // the browser paints the new theme a moment after the click
// the button says what it does, also when the theme follows the system
const themeTitle = () => { $("#themeBtn").title = document.documentElement.dataset.theme === "dark" ? "Включить светлую тему" : "Включить тёмную тему"; };
new MutationObserver(themeTitle).observe(document.documentElement, { attributeFilter: ["data-theme"] }); themeTitle();
$("#themeBtn").onclick = async () => {
  const root = document.documentElement, next = (themeNext || root.dataset.theme) === "dark" ? "light" : "dark";
  if (!document.startViewTransition || matchMedia("(prefers-reduced-motion: reduce)").matches) paintTheme(next);
  else {
    themeNext = next;
    const r = $("#themeBtn").getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2;
    const far = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));
    const view = document.startViewTransition(() => { paintTheme(next); if (themeNext === next) themeNext = null; });
    view.ready.then(() => root.animate({ clipPath: [`circle(0 at ${x}px ${y}px)`, `circle(${far}px at ${x}px ${y}px)`] },
      { duration: 480, easing: "cubic-bezier(.4, 0, .2, 1)", pseudoElement: "::view-transition-new(root)" })).catch(() => {});  // a quick second click skips the first
    view.finished.catch(() => {});
  }
  settings = await api("/api/settings", { method: "POST", body: JSON.stringify({ theme: next }) });
};
$("#sideBtn").onclick = async () => {
  const hidden = document.body.classList.toggle("no-side"); closeChatMenu();
  settings = await api("/api/settings", { method: "POST", body: JSON.stringify({ sidebar: !hidden }) });
};
$("#showNew").onclick = () => $("#newChat").click();
$("#newChat kbd").textContent = /Mac/.test(navigator.platform) ? "⌘N" : "Ctrl+N";
let upd = {}, updTimer;
function showUpdate(u) {
  upd = u;
  const b = $("#version");
  b.textContent = u.status === "downloading" ? "Скачиваю обновление…" : u.status === "restarting" ? "Перезапускаюсь…" : u.available ? `Обновить до ${u.latest}` : `Efia ${u.version}`;
  b.classList.toggle("new", !!(u.available || u.status));
  b.disabled = !!u.status;
}
async function pollUpdate() {
  clearTimeout(updTimer);
  try { const was = upd.status, u = await api("/api/update"); showUpdate(u); if (was && !u.status && u.error) toast(u.error, "err"); } catch {}
  updTimer = setTimeout(pollUpdate, upd.status ? 700 : 600000);
}
$("#version").onclick = async () => {
  try {
    if (!upd.available) {
      $("#version").textContent = "Проверяю обновления…";
      const u = await api("/api/update/check", { method: "POST" }); showUpdate(u);
      if (!u.available) return toast("У вас последняя версия");
    }
    if (!(await uiConfirm(`Обновить до ${upd.latest}?`, "Efia скачает новую версию и перезапустится. Чаты, настройки и модели останутся.", "Обновить"))) return;
    showUpdate(await api("/api/update/install", { method: "POST" })); pollUpdate();
  } catch (e) { showUpdate(upd); toast(e.message, "err"); }
};

// ------------------------------------------------------------------ language: asked on the first start, then one click away
$("#langBtn span").textContent = LANG.toUpperCase();
async function setLanguage(language) {
  $("#langDlg").close();
  settings = await api("/api/settings", { method: "POST", body: JSON.stringify({ language }) });
  applyLangSetting(language);
}
function chooseLanguage() {
  const d = $("#langDlg"), first = !settings.language;
  d.querySelector(".lang-list").innerHTML = Object.entries(LANGS).filter(([k]) => k !== "auto")
    .map(([k, name]) => `<button type="button" lang="${k}" data-lang="${k}" class="${k === LANG ? "on" : ""}">${name}</button>`).join("");
  d.onclick = e => {
    const b = e.target.closest("[data-lang]");
    if (b) setLanguage(b.dataset.lang); else if (e.target === d && !first) d.close();
  };
  d.oncancel = e => { if (first) { e.preventDefault(); setLanguage("en"); } };
  d.showModal(); d.querySelector(".on")?.focus();
}
$("#langBtn").onclick = chooseLanguage;
// A new language needs a new page. In the middle of an answer that would cut it off, so the page waits
// until nothing can be lost: the answer, the queue, attached files and skills, an open window or field.
let reloadTimer = null;
function reloadPage(needed) {
  clearInterval(reloadTimer);
  if (!needed) return;
  const go = () => {
    sessionStorage.setItem("efia.keep", JSON.stringify({ chat: currentId, text: $("#input").value, model: $("#modelSelect").value, naming }));
    location.reload();
  };
  if (!streaming) return go();
  toast("Язык сменится, когда модель закончит");
  reloadTimer = setInterval(() => {
    if (streaming || queue.length || pending.length || attaching || pickedSkills.length
      || document.querySelector("dialog[open], .u-edit, .chat-rename")) return;
    clearInterval(reloadTimer); go();
  }, 300);
}

$("#openSettings").onclick = () => {
  for (const el of dlg.querySelectorAll("[name]")) {
    if (el.type === "checkbox") el.checked = !!settings[el.name]; else el.value = settings[el.name] ?? "";
  }
  $("#toolToggles").innerHTML = Object.entries(settings.tools).map(([k, v]) =>
    `<label class="check"><input type="checkbox" data-tool="${k}" ${v ? "checked" : ""}> <b>${k}</b> — ${TOOL_LABELS[k] || ""}</label>`).join("");
  provs = structuredClone(settings.providers || []); drawProviders(); findServers();
  dlg.showModal();
  pollTor();
};
// ------------------------------------------------------------------ Settings → other model providers
const PROVIDERS = [["openrouter", "OpenRouter", "https://openrouter.ai/api/v1"], ["openai", "OpenAI", "https://api.openai.com/v1"],
  ["gemini", "Google Gemini", "https://generativelanguage.googleapis.com/v1beta/openai"], ["mistral", "Mistral", "https://api.mistral.ai/v1"],
  ["deepseek", "DeepSeek", "https://api.deepseek.com/v1"], ["groq", "Groq", "https://api.groq.com/openai/v1"], ["xai", "xAI", "https://api.x.ai/v1"]];
let provs = [], foundServers = [];
function readProviders() {
  document.querySelectorAll("#provList .prov").forEach((el, i) => {
    for (const k of ["name", "url", "key"]) provs[i][k] = el.querySelector(`[data-p=${k}]`).value.trim();
    provs[i].name ||= "API";
  });
}
function drawProviders() {
  $("#provList").innerHTML = provs.map((p, i) => `<div class="prov" data-i="${i}">
    <input data-p="name" value="${escapeHtml(p.name)}" placeholder="Название"><input data-p="url" value="${escapeHtml(p.url)}" placeholder="http://localhost:1234/v1">
    <input data-p="key" type="password" autocomplete="off" value="${escapeHtml(p.key || "")}" placeholder="Ключ API">
    <button type="button" class="small" data-pa="check">Проверить</button><button type="button" class="ghost small danger-text" data-pa="remove">Удалить</button>
    ${p.note ? `<p class="hint ${p.bad ? "err" : ""}">${escapeHtml(p.note)}</p>` : ""}</div>`).join("");
  const used = new Set(provs.map(p => p.id)), list = [...foundServers.filter(f => !provs.some(p => p.url.includes(":" + new URL(f.url).port))).map(f => [f.id, f.name, f.url, true]), ...PROVIDERS].filter(x => !used.has(x[0]));
  $("#provAdd").innerHTML = list.map(([id, name, url, here]) => `<button type="button" class="small" data-add="${id}" data-url="${url}" data-name="${name}">+ ${name}${here ? '<span class="tag new">запущен</span>' : ""}</button>`).join("") +
    `<button type="button" class="ghost small" data-add="">+ Другой адрес</button>`;
}
async function findServers() {
  try { foundServers = await api("/api/providers/detect"); } catch { return; }
  if (foundServers.length && dlg.open) { readProviders(); drawProviders(); }
}
$("#provAdd").onclick = e => {
  const b = e.target.closest("[data-add]"); if (!b) return;
  readProviders();
  provs.push({ id: b.dataset.add || "p" + Date.now().toString(36), name: b.dataset.name || "API", url: b.dataset.url || "", key: "" });
  drawProviders();
  document.querySelector(`#provList .prov:last-child [data-p=${b.dataset.add ? "key" : "url"}]`).focus();
};
$("#provList").onclick = async e => {
  const b = e.target.closest("[data-pa]"); if (!b) return;
  const p = provs[+b.closest(".prov").dataset.i]; readProviders();
  if (b.dataset.pa === "remove") { provs.splice(provs.indexOf(p), 1); return drawProviders(); }
  b.disabled = true;
  const r = await api("/api/providers/check", { method: "POST", body: JSON.stringify({ name: p.name, url: p.url, key: p.key }) }).catch(x => ({ error: x.message }));
  readProviders(); p.bad = !r.ok; p.note = r.ok ? `работает, моделей: ${r.models}` : r.error;
  drawProviders();
};
$("#closeSettings").onclick = () => dlg.close();
dlg.addEventListener("close", () => clearTimeout(modelPoll));

// ------------------------------------------------------------------ Settings → Models (Ollama)
let modelPoll = null, lastOllama = [];
const fmtSize = b => b >= 1e9 ? (b / 1e9).toFixed(1) + " ГБ" : Math.round(b / 1e6) + " МБ";
const ago = t => {
  const d = Math.floor((Date.now() / 1000 - t) / 86400);
  return d <= 0 ? "сегодня" : d === 1 ? "вчера" : `${d} дн. назад`;
};
const JOB_TEXT = { queued: "в очереди", pulling: "загрузка", updated: "обновлена", downloaded: "скачана",
  up_to_date: "актуальна", local: "локальная, не обновляется", error: "ошибка" };
function jobText(j) {
  if (!j) return "";
  if (j.status === "pulling" && j.total) return `загрузка ${Math.round(100 * j.completed / j.total)}%`;
  if (j.status === "pulling") return j.phase || "загрузка";
  return JOB_TEXT[j.status] || j.status;
}
// changes only the rows that differ: the list stays in place while a percentage runs, and can be scrolled
function setRows(box, html) {
  const next = document.createElement("template"); next.innerHTML = html;
  const now = [...box.children].filter(x => !x.matches(".ofix")), want = [...next.content.children];
  want.forEach((el, i) => {
    const key = el.outerHTML, old = now[i];
    if (old && old.srcHtml === key) return;
    if (old) old.replaceWith(el); else box.append(el);
    el.srcHtml = key;
  });
  now.slice(want.length).forEach(el => el.remove());
}
async function loadOllamaModels() {
  clearTimeout(modelPoll);
  const d = await api("/api/ollama/models");
  if (d.error) { $("#modelList").innerHTML = `<p class="err">Ollama недоступна: ${escapeHtml(d.error)}</p>`; return; }
  lastOllama = d.models;
  const rows = d.models.map(m => `
    <div class="model-row ${m.default ? "is-default" : ""}" data-name="${escapeHtml(m.name)}">
      <div class="m-main">
        <div class="mm-name" title="${escapeHtml(m.name)}">${escapeHtml(prettyModel(m.name).title)}${m.default ? '<span class="tag">по умолчанию</span>' : ""}</div>
        <div class="mm-desc">${escapeHtml(m.summary || "")}</div>
        ${m.tags?.length ? `<div class="mm-tags">${modelTags(m.tags)}</div>` : ""}
        <div class="m-meta">${fmtSize(m.size)}${m.params ? " · " + escapeHtml(m.params) : ""}${m.quant ? " · " + escapeHtml(m.quant) : ""} · использовалась ${ago(m.last_used)}
          ${m.same_as ? `<div class="m-copy">Та же модель, что и ${escapeHtml(prettyModel(m.same_as).title)}: второе имя, места на диске не занимает</div>` : ""}
          ${m.job ? `<span class="m-job ${m.job.status}" title="${escapeHtml(m.job.error || "")}">· ${jobText(m.job)}</span>` : ""}</div>
      </div>
      ${m.default ? "" : '<button type="button" class="small" data-act="default">Сделать основной</button>'}
      <button type="button" class="ghost small" data-act="update" title="Скачать свежую версию">Обновить</button>
      <button type="button" class="ghost small danger-text" data-act="delete">Удалить</button>
    </div>`).join("");
  const pend = (d.pending || []).map(p => `<div class="model-row"><div class="m-main"><div class="m-name">${escapeHtml(p.name)}</div>
      <div class="m-meta"><span class="m-job ${p.job.status}" title="${escapeHtml(p.job.error || "")}">${jobText(p.job)}${p.job.error ? ": " + escapeHtml(p.job.error) : ""}</span></div></div></div>`).join("");
  setRows($("#modelList"), (rows + pend) || "<p class='hint'>Моделей нет — скачайте первую выше.</p>");
  $("#modelLog").innerHTML = (d.log || []).length
    ? "<div class='side-label'>Журнал</div>" + d.log.map(l => `<div class="hint">${new Date(l.t * 1000).toLocaleString()} — ${escapeHtml(l.text)}</div>`).join("") : "";
  const busy = [...d.models.map(m => m.job), ...(d.pending || []).map(p => p.job)].some(j => j && ["queued", "pulling"].includes(j.status));
  if (busy && dlg.open) modelPoll = setTimeout(loadOllamaModels, 1000);
  if (!busy && loadOllamaModels.wasBusy) loadModels();  // a download finished: show it in the picker
  loadOllamaModels.wasBusy = busy;
}
$("#modelList").onclick = async e => {
  const b = e.target.closest("button[data-act]"); if (!b) return;
  const name = b.closest(".model-row").dataset.name;
  if (b.dataset.act === "default") {
    settings = await api("/api/settings", { method: "POST", body: JSON.stringify({ model: name }) });
    if (!currentId) selectDefaultModel();
    toast(`Основная модель: ${name}`);
  } else if (b.dataset.act === "update") {
    await api("/api/ollama/pull", { method: "POST", body: JSON.stringify({ name }) });
  } else if (b.dataset.act === "delete") {
    const me = lastOllama.find(m => m.name === name), twin = lastOllama.some(m => m.name !== name && m.digest === me?.digest);
    const text = twin ? "Удалится только это имя — сама модель останется под другим." : "Файлы модели будут удалены с диска. Скачать её можно будет заново.";
    if (!(await uiConfirm(`Удалить ${prettyModel(name).title}?`, text, "Удалить"))) return;
    try { await api("/api/ollama/delete", { method: "POST", body: JSON.stringify({ name }) }); toast("Модель удалена"); settings = await api("/api/settings"); await loadModels(); loadCatalog(); }
    catch (err) { toast(err.message, "err"); }
  }
  loadOllamaModels();
};
$("#pullBtn").onclick = async () => {
  const name = $("#pullName").value.trim(); if (!name) return;
  await api("/api/ollama/pull", { method: "POST", body: JSON.stringify({ name }) });
  $("#pullName").value = ""; toast(`Скачиваю ${name}…`);
  setTimeout(loadOllamaModels, 400);
};
$("#runMaintenance").onclick = async () => {
  await api("/api/ollama/maintenance", { method: "POST" }); toast("Проверяю обновления…");
  setTimeout(loadOllamaModels, 1500);
};
$("#saveSettings").onclick = async () => {
  const s = { tools: {} };
  for (const el of dlg.querySelectorAll("[name]")) {
    s[el.name] = el.type === "checkbox" ? el.checked : el.type === "number" ? Number(el.value) : el.value;
  }
  readProviders(); s.providers = provs.filter(p => p.url).map(({ id, name, url, key }) => ({ id, name, url, key }));
  dlg.querySelectorAll("[data-tool]").forEach(el => (s.tools[el.dataset.tool] = el.checked));
  settings = await api("/api/settings", { method: "POST", body: JSON.stringify(s) });
  dlg.close(); renderToolBadges(); loadModels(); toast("Настройки сохранены");
  paintTheme(settings.theme);
  applyLangSetting(settings.language);
};

let mcp = { config: { mcpServers: {} }, servers: [] }, mcpEdit = null;
async function loadMcp() { showMcp(await api("/api/mcp")); mcpForm(null); }
function showMcp(d) {
  mcp = d;
  $("#mcpPath").textContent = d.path;
  $("#mcpConfig").value = JSON.stringify(d.config, null, 2);
  const label = { connected: "подключён", error: "ошибка", off: "выключен", starting: "подключается", stopped: "остановлен" };
  $("#mcpStatus").innerHTML = (d.error ? `<p class="err">${escapeHtml(d.error)}</p>` : "") + (d.servers.map(s => `
    <div class="mcp is-${s.status}" data-name="${escapeHtml(s.name)}">
      <div class="m-main"><b>${escapeHtml(s.name)}</b> <span class="m-state">${label[s.status] || s.status}</span>
        <div class="m-meta brief">${escapeHtml(s.where)}</div>
        ${s.error ? `<div class="err">${escapeHtml(s.error)}</div>` : ""}
        ${s.tools.length ? `<details><summary>Инструментов: ${s.tools.length}</summary>${s.tools.map(x => `<p><code>${escapeHtml(x.name)}</code> <span class="brief">${escapeHtml(x.description)}</span></p>`).join("")}</details>` : ""}</div>
      <button type="button" class="ghost small" data-mcp="${s.own ? "code" : "edit"}">${s.own ? "Код" : "Изменить"}</button>
      <button type="button" class="ghost small danger-text" data-mcp="delete">Удалить</button>
      <label class="switch" title="${s.disabled ? "Выключен" : "Включён"}"><input type="checkbox" data-mcp="toggle" ${s.disabled ? "" : "checked"}><span></span></label>
    </div>`).join("") || `<p class="hint">Серверов пока нет. Подключите готовый или создайте свой.</p>`);
}
// which form is open: null (the list), "server" (command or address), "new" (name of an own server), "code"
function mcpForm(kind, title = "") {
  $("#mcpList").hidden = !!kind;
  for (const k of ["server", "new", "code"]) $(`#mcp-${k}`).hidden = k !== kind;
  if (kind) { const f = $(`#mcp-${kind}`); if (title) f.querySelector(".src-title").textContent = title; f.querySelector("input, textarea").focus(); }
}
async function saveMcp(config) {
  const busy = $("#mcpBusy"); busy.hidden = false;
  try { showMcp(await api("/api/mcp", { method: "POST", body: JSON.stringify(config) })); return true; }
  catch (e) { toast(e.message, "err"); return false; }
  finally { busy.hidden = true; }
}
// "npx -y pkg \"C:/My files\"" -> ["npx", "-y", "pkg", "C:/My files"]; backslashes stay: Windows paths
const splitCommand = t => [...t.matchAll(/"([^"]*)"|'([^']*)'|(\S+)/g)].map(m => m[1] ?? m[2] ?? m[3]);
const joinCommand = c => [c.command, ...(c.args || [])].map(x => /\s/.test(x) || x === "" ? `"${x}"` : x).join(" ");
const pairs = (o, sep) => Object.entries(o || {}).map(([k, v]) => k + sep + v).join("\n");
$("#mcpAdd").onclick = () => { mcpEdit = null; for (const id of ["mcName", "mcWhere", "mcVars"]) $("#" + id).value = ""; mcpForm("server", "Новый сервер"); };
$("#mcpNew").onclick = () => { $("#mcNewName").value = ""; mcpForm("new"); };
document.querySelectorAll("[data-mcp-back]").forEach(b => b.onclick = () => mcpForm(null));
$("#mcSave").onclick = async () => {
  const name = $("#mcName").value.trim(), where = $("#mcWhere").value.trim();
  if (!name || !where) return toast("Заполните имя и команду или адрес", "err");
  const all = { ...mcp.config.mcpServers }, old = mcpEdit ? all[mcpEdit] : {};
  if (name !== mcpEdit && all[name]) return toast(`Сервер «${name}» уже есть`, "err");
  const url = /^https?:\/\//i.test(where), vars = {};
  for (const line of $("#mcVars").value.split("\n")) { const m = line.match(/^\s*([\w-]+)\s*[=:]\s*(.*)$/); if (m) vars[m[1]] = m[2].trim(); }
  const { command, args, env, url: _u, headers, ...rest } = old;  // other fields of a server stay as they were
  const c = url ? { ...rest, url: where } : { ...rest, command: splitCommand(where)[0], args: splitCommand(where).slice(1) };
  if (Object.keys(vars).length) c[url ? "headers" : "env"] = vars;
  const next = {}; for (const k in all) if (k !== mcpEdit) next[k] = all[k]; else next[name] = c;
  next[name] = c;
  if (await saveMcp({ ...mcp.config, mcpServers: next })) mcpForm(null);
};
$("#mcCreate").onclick = async () => {
  try { const d = await api("/api/mcp/new", { method: "POST", body: JSON.stringify({ name: $("#mcNewName").value }) }); showMcp(d); openMcpCode(d.name); }
  catch (e) { toast(e.message, "err"); }
};
async function openMcpCode(name) {
  const d = await api(`/api/mcp/code/${encodeURIComponent(name)}`);
  mcpEdit = name; $("#mcCode").value = d.code; $("#mcCodePath").textContent = d.path;
  mcpForm("code", name);
}
$("#mcCode").addEventListener("keydown", e => {  // Tab indents, as in any code editor
  if (e.key === "Tab" && !e.shiftKey) { e.preventDefault(); document.execCommand("insertText", false, "    "); }
});
$("#mcCodeSave").onclick = async () => {
  const busy = $("#mcpBusy"); busy.hidden = false;
  try {
    const d = await api(`/api/mcp/code/${encodeURIComponent(mcpEdit)}`, { method: "POST", body: JSON.stringify({ code: $("#mcCode").value }) });
    showMcp(d);
    const s = d.servers.find(x => x.name === mcpEdit);
    if (s?.error) toast(s.error, "err"); else { mcpForm(null); toast("Сервер сохранён и перезапущен"); }
  } catch (e) { toast(e.message, "err"); }
  finally { busy.hidden = true; }
};
$("#mcpStatus").onclick = async e => {
  const el = e.target.closest("[data-mcp]"); if (!el) return;
  const name = el.closest(".mcp").dataset.name, all = { ...mcp.config.mcpServers }, c = all[name];
  if (el.dataset.mcp === "code") return openMcpCode(name);
  if (el.dataset.mcp === "edit") {
    mcpEdit = name; $("#mcName").value = name; $("#mcWhere").value = c.url || joinCommand(c); $("#mcVars").value = c.url ? pairs(c.headers, ": ") : pairs(c.env, "=");
    return mcpForm("server", name);
  }
  if (el.dataset.mcp === "toggle") { const { disabled, ...on } = c; all[name] = el.checked ? on : { ...c, disabled: true }; return saveMcp({ ...mcp.config, mcpServers: all }); }
  if (el.dataset.mcp === "delete" && await uiConfirm(`Удалить сервер ${name}?`, "Он пропадёт из списка. Файл с кодом останется на диске.", "Удалить")) {
    delete all[name]; saveMcp({ ...mcp.config, mcpServers: all });
  }
};
$("#mcpSave").onclick = async () => {
  let cfg;
  try { cfg = JSON.parse($("#mcpConfig").value); } catch (e) { toast("Невалидный JSON: " + e.message, "err"); return; }
  if (await saveMcp(cfg)) toast("Настройки сохранены");
};
// ------------------------------------------------------------------ Settings → Skills
async function loadSkills() {
  const d = await api("/api/skills");
  skillList = d.skills;
  $("#skillsPath").textContent = d.path;
  $("#skillList").innerHTML = d.skills.map(s => `
    <div class="skill-card ${s.enabled ? "" : "off"}" data-name="${escapeHtml(s.name)}">
      ${SKILL_ICON}
      <div class="m-main"><div class="sk-name">${escapeHtml(s.name)}${s.official ? ` <span class="mtag">официальный</span>` : ""}</div>
        <div class="m-meta">${escapeHtml(s.description || "без описания")}${s.files > 0 ? ` · файлов: ${s.files}` : ""}</div></div>
      ${s.official ? `<button type="button" class="ghost small" data-act="view">Открыть</button><button type="button" class="ghost small" data-act="copy">Сделать копию</button>`
        : `<button type="button" class="ghost small" data-act="edit">Изменить</button>
      <button type="button" class="ghost small danger-text" data-act="delete">Удалить</button>`}
      <label class="switch" title="${s.enabled ? "Включён" : "Выключен"}"><input type="checkbox" data-act="toggle" ${s.enabled ? "checked" : ""}><span></span></label>
    </div>`).join("") || "<p class='hint'>Скиллов пока нет — создайте или импортируйте .zip со скиллом Claude.</p>";
}
let editingSkill = null;
function openSkillEditor(sk) {
  editingSkill = sk?.name || null;
  for (const f of ["#skName", "#skDesc", "#skBody"]) $(f).readOnly = !!sk?.official;
  $("#skSave").hidden = !!sk?.official; $("#skCancel").textContent = sk?.official ? "Закрыть" : "Отмена";
  $("#skName").value = sk?.name || ""; $("#skDesc").value = sk?.description || ""; $("#skBody").value = sk?.body || "";
  $("#skillEditor").hidden = false; $("#skillList").hidden = true; $("#skName").focus();
}
function closeSkillEditor() { $("#skillEditor").hidden = true; $("#skillList").hidden = false; }
$("#skillNew").onclick = () => openSkillEditor(null);
$("#skCancel").onclick = closeSkillEditor;
$("#skSave").onclick = async () => {
  try {
    await api("/api/skills", { method: "POST", body: JSON.stringify({ name: $("#skName").value, description: $("#skDesc").value, body: $("#skBody").value, old_name: editingSkill }) });
    closeSkillEditor(); loadSkills(); toast("Скилл сохранён");
  } catch (e) { toast(e.message, "err"); }
};
$("#skillList").onclick = async e => {
  const el = e.target.closest("[data-act]"); if (!el) return;
  const name = el.closest(".skill-card").dataset.name, enc = encodeURIComponent(name);
  if (el.dataset.act === "toggle") { await api(`/api/skills/${enc}/toggle`, { method: "POST", body: JSON.stringify({ enabled: el.checked }) }); return loadSkills(); }
  if (el.dataset.act === "copy") {
    try { const { name: made } = await api(`/api/skills/${enc}/copy`, { method: "POST" }); await loadSkills(); return openSkillEditor(await api(`/api/skills/${encodeURIComponent(made)}`)); }
    catch (err) { return toast(err.message, "err"); }
  }
  if (["edit", "view"].includes(el.dataset.act)) return openSkillEditor(await api(`/api/skills/${enc}`));
  if (el.dataset.act === "delete" && await uiConfirm(`Удалить скилл ${name}?`, "Папка скилла будет удалена с диска.", "Удалить")) {
    await api(`/api/skills/${enc}`, { method: "DELETE" }); loadSkills(); toast("Скилл удалён");
  }
};
$("#skillImport").onchange = e => { const f = e.target.files[0]; e.target.value = ""; if (f) importSkill(f); };
async function importSkill(f) {
  const data = await new Promise(r => { const fr = new FileReader(); fr.onload = () => r(fr.result); fr.readAsDataURL(f); });
  try {
    const put = replace => api("/api/skills/import", { method: "POST", body: JSON.stringify({ filename: f.name, data, replace }) });
    let r = await put(false);
    if (r.exists) {
      if (!await uiConfirm(`Обновить ${r.exists}?`, "Такой скилл у вас уже есть. Его файлы заменятся новыми.", "Обновить")) return;
      r = await put(true); toast(`Обновлено: ${r.names.join(", ")}`);
    } else toast(`Импортировано: ${r.names.join(", ")}`);
    loadSkills();
  } catch (err) { toast(err.message, "err"); }
}

// ------------------------------------------------------------------ Settings → Memory
async function loadMemory() {
  const { items } = await api("/api/memory");
  $("#memList").innerHTML = [...items].reverse().map(x => `<div class="mem" data-id="${x.id}"><span class="note-text">${escapeHtml(x.text)}</span>
    <button type="button" class="ghost small" data-m="edit">Изменить</button><button type="button" class="ghost small danger-text" data-m="delete">Удалить</button></div>`).join("")
    || "<p class='hint'>Пока пусто. Расскажите о себе в чате или добавьте запись здесь.</p>";
  $("#memClear").hidden = !items.length;
}
const memSay = async (path, method, text) => {
  try { await api("/api/memory" + path, { method, ...(text != null ? { body: JSON.stringify({ text }) } : {}) }); await loadMemory(); return true; }
  catch (e) { toast(e.message, "err"); return false; }
};
$("#memAdd").onsubmit = async e => { e.preventDefault(); e.stopPropagation(); if (await memSay("", "POST", $("#memText").value)) $("#memText").value = ""; };
$("#memClear").onclick = async () => { if (await uiConfirm("Забыть всё?", "Все записи памяти будут удалены. Чаты останутся.", "Забыть всё")) memSay("", "DELETE"); };
$("#memList").onclick = e => {
  const a = e.target.dataset.m; if (!a) return;
  const row = e.target.closest(".mem"), id = row.dataset.id;
  if (a === "delete") return memSay("/" + id, "DELETE");
  const was = row.querySelector(".note-text").textContent;
  row.innerHTML = `<input maxlength="300"><button type="button" class="ghost small">Отмена</button><button type="button" class="primary small">Сохранить</button>`;
  const [input, no, yes] = row.children;
  input.value = was; input.focus(); no.onclick = loadMemory; yes.onclick = () => memSay("/" + id, "PUT", input.value);
  input.onkeydown = ev => { if (ev.key === "Enter") { ev.preventDefault(); yes.onclick(); } if (ev.key === "Escape") { ev.preventDefault(); ev.stopPropagation(); loadMemory(); } };
};

// ------------------------------------------------------------------ composer: /skills
let slashIdx = 0, slashItems = [];
async function refreshSkillList() { try { skillList = (await api("/api/skills")).skills; } catch {} }
function slashQuery() {
  const t = $("#input"), before = t.value.slice(0, t.selectionStart), m = before.match(/(?:^|\s)\/([\w.-]*)$/);
  return m ? m[1] : null;
}
function renderSlash(q, force) {
  const menu = $("#slashMenu");
  if (q === null && !force) { menu.hidden = true; return; }
  q = (q || "").toLowerCase();
  slashItems = skillList.filter(s => s.enabled && !pickedSkills.includes(s.name) &&
    (s.name.toLowerCase().includes(q) || s.description.toLowerCase().includes(q)));
  slashIdx = Math.min(slashIdx, Math.max(slashItems.length - 1, 0));
  menu.innerHTML = `<div class="mm-label">Скиллы</div>` + (slashItems.map((s, i) => `
    <button type="button" class="mm-item ${i === slashIdx ? "kb" : ""}" data-i="${i}">${SKILL_ICON}
      <div class="mm-text"><div class="mm-name">/${escapeHtml(s.name)}</div><div class="mm-sub">${escapeHtml(s.description)}</div></div></button>`).join("")
    || `<div class="mm-sub" style="padding:6px 9px 8px">${skillList.length ? "Ничего не найдено" : "Скиллов нет — добавьте в Настройки → Скиллы"}</div>`);
  menu.hidden = false;
}
function pickSkill(i) {
  const s = slashItems[i]; if (!s) return;
  const t = $("#input"), pos = t.selectionStart, before = t.value.slice(0, pos).replace(/(^|\s)\/[\w.-]*$/, "$1");
  t.value = before + t.value.slice(pos); t.selectionStart = t.selectionEnd = before.length;
  pickedSkills.push(s.name); renderSkillChips(); $("#slashMenu").hidden = true; t.focus();
}
function renderSkillChips() {
  $("#skillChips").innerHTML = pickedSkills.map((n, i) => `<span class="skill-chip">${SKILL_ICON}${escapeHtml(n)}<button type="button" data-i="${i}" title="Убрать">×</button></span>`).join("");
}
$("#skillChips").onclick = e => { const b = e.target.closest("button"); if (b) { pickedSkills.splice(+b.dataset.i, 1); renderSkillChips(); } };
$("#slashMenu").addEventListener("mousedown", e => { const b = e.target.closest("[data-i]"); if (b) { e.preventDefault(); pickSkill(+b.dataset.i); } });
$("#input").addEventListener("input", () => { slashIdx = 0; renderSlash(slashQuery()); });
$("#input").addEventListener("keydown", e => {
  if ($("#slashMenu").hidden) return;
  if (e.key === "ArrowDown" || e.key === "ArrowUp") {
    e.preventDefault(); slashIdx = (slashIdx + (e.key === "ArrowDown" ? 1 : -1) + slashItems.length) % Math.max(slashItems.length, 1); renderSlash(slashQuery(), true);
  } else if ((e.key === "Enter" || e.key === "Tab") && slashItems.length) { e.preventDefault(); e.stopImmediatePropagation(); pickSkill(slashIdx); }
  else if (e.key === "Escape") { e.preventDefault(); $("#slashMenu").hidden = true; }
}, true);
$("#input").addEventListener("blur", () => setTimeout(() => ($("#slashMenu").hidden = true), 150));
$("#skillBtn").onclick = async () => {
  if (!$("#slashMenu").hidden) return ($("#slashMenu").hidden = true);
  await refreshSkillList(); slashIdx = 0; renderSlash("", true);
  $("#input").focus();
};

// ------------------------------------------------------------------ catalog of fresh uncensored models
const FIT = { gpu: "влезет в видеокарту", moe: "часть на процессоре, но быстро (MoE)", partial: "частично на процессоре — медленнее" };
let catTimer = null;
async function loadCatalog(force = false) {
  clearTimeout(catTimer);
  if (force || !$("#catalogList .cat-row")) setRows($("#catalogList"), `<p class="hint">${force ? "Ищу свежие модели…" : "Загружаю подборку…"}</p>`);
  let d;
  try { d = await api("/api/catalog" + (force ? "?force=true" : "")); }
  catch (e) { $("#catalogList").innerHTML = `<p class="err">${escapeHtml(e.message)}</p>`; return; }
  if (d.hw?.gpu) $("#catHint").textContent = `Подборка с Hugging Face: популярные за полгода, квантизация под ${d.hw.gpu} (${d.hw.vram_gb} ГБ).` +
    (d.fetched ? ` Обновлено ${new Date(d.fetched * 1000).toLocaleDateString()}.` : "");
  const mac = d.hw?.unified;
  $("#catMac").hidden = !mac;
  if (mac) $("#catMac").textContent = `Память Mac общая: моделям доступно до ${d.hw.vram_gb} ГБ из ${d.hw.ram_gb} ГБ. Если память выглядит занятой, это нормально: macOS освободит её для модели. Закройте лишние программы, если ответы медленные.`;
  const jobs = {}; try { for (const p of (await api("/api/ollama/models")).pending || []) jobs[p.name] = p.job; } catch {}
  const rows = (d.items || []).map(x => {
    const p = prettyModel(x.pull), j = jobs[x.pull];
    const btn = x.installed ? '<span class="tag">установлена</span>'
      : x.old_ollama ? `<button type="button" class="small" data-oldollama="${escapeHtml(x.arch)}">Нужна новая Ollama</button>`
      : j && ["queued", "pulling"].includes(j.status) ? `<span class="m-job pulling">${jobText(j)}</span>`
      : `<button type="button" class="small" data-pull="${escapeHtml(x.pull)}">Скачать · ${fmtSize(x.size)}</button>`;
    return `<div class="model-row cat-row">
      <div class="m-main"><div class="mm-name">${escapeHtml(p.title)}${x.new && !x.installed ? '<span class="tag new">новая</span>' : ""}</div>
        <div class="mm-desc">${escapeHtml(x.summary)}</div>
        <div class="mm-tags">${modelTags(x.tags)}</div>
        <div class="m-meta">${escapeHtml(p.sub.join(" · "))} · ${escapeHtml(mac && x.fit === "gpu" ? "поместится в память" : FIT[x.fit] || "")} · ${x.created} · ↓${(x.downloads / 1000).toFixed(0)}k</div></div>
      ${btn}</div>`;
  }).join("");
  setRows($("#catalogList"), rows ? (d.error ? `<p class="err">Не удалось обновить: ${escapeHtml(d.error)}</p>` : "") + rows
    : `<p class="hint">${d.error ? "Не удалось связаться с Hugging Face: " + escapeHtml(d.error) : "Подходящих моделей не нашлось."}</p>`);
  if ((d.items || []).some(x => x.new)) { api("/api/catalog/seen", { method: "POST" }); $("#modelNotice").hidden = true; }
  if (Object.values(jobs).some(j => ["queued", "pulling"].includes(j.status)) && dlg.open) catTimer = setTimeout(() => dlg.open && !$("[data-pane=models]").hidden && loadCatalog(), 2000);
}
$("#catRefresh").onclick = () => loadCatalog(true);
$("#catalogList").onclick = async e => {
  const o = e.target.closest("[data-oldollama]");
  if (o) { o.disabled = true; return o.closest(".model-row").after(ollamaFix(o.dataset.oldollama, () => setTimeout(loadCatalog, 1500))); }
  const b = e.target.closest("[data-pull]"); if (!b) return;
  await api("/api/ollama/pull", { method: "POST", body: JSON.stringify({ name: b.dataset.pull }) });
  toast("Скачиваю — это может занять время"); b.outerHTML = '<span class="m-job pulling">в очереди</span>';
  setTimeout(() => { loadOllamaModels(); loadCatalog(); }, 800);
};
function openModelsTab() { $("#openSettings").click(); document.querySelector("[data-tab=models]").click(); }
async function checkModelNotice() {
  try {
    const { items } = await api("/api/catalog/notice");
    if (!items.length) return;
    const n = $("#modelNotice");
    n.innerHTML = `<button class="x" title="Скрыть">×</button><div class="n-title">Новые модели без цензуры</div>
      <div class="n-text">${items.map(x => `<div class="n-model" title="${escapeHtml(x.repo)}">${escapeHtml(prettyModel(x.pull).title)}<span>${escapeHtml(x.summary)}</span></div>`).join("")}</div>
      <button class="n-open">Посмотреть</button>`;
    n.hidden = false;
    n.querySelector(".x").onclick = () => { n.hidden = true; api("/api/catalog/seen", { method: "POST" }); };
    n.querySelector(".n-open").onclick = openModelsTab;
  } catch {}
}

// ------------------------------------------------------------------ chat titles: the model names the chat right after the answer
let naming = null;  // [chat, its title so far] while a new title is expected
async function waitTitle(id, old) {
  const me = naming = [id, old];
  try { await lookForTitle(id, old); } finally { if (naming === me) naming = null; }
}
async function lookForTitle(id, old) {
  for (let i = 0; i < 20; i++) {
    await new Promise(r => setTimeout(r, 1000));
    if (streaming) return;
    const c = (await api("/api/chats").catch(() => [])).find(x => x.id === id);
    if (!c) return;
    if (c.title !== old) { if (!document.querySelector(".chat-item.editing")) loadChats(); return; }
  }
}

// ------------------------------------------------------------------ pictures and video
function addMedia(block, m, call) {
  if (m.need) {  // the model wants to draw, but the generator isn't downloaded yet
    const d = document.createElement("div"); d.className = "need-media"; d.call = call;
    d.innerHTML = `<div class="media-row" data-pack="${m.need}"></div>`;
    block.append(d); pollMedia(); return;
  }
  const g = m.media; if (!g) return;
  const src = `/api/generated/${encodeURIComponent(g.file)}`, f = document.createElement("figure");
  f.className = `gen ${g.type}`;
  const box = `style="aspect-ratio:${g.width}/${g.height}"`, audio = g.type === "audio";
  f.innerHTML = (audio ? `<audio src="${src}" controls preload="metadata"></audio>` : g.type === "video" ? `<video src="${src}" ${box} controls loop playsinline ${g.sound ? "" : "muted autoplay"}></video>` : `<img src="${src}" ${box} alt="" title="Открыть крупно">`) +
    `<div class="gen-bar"><button class="ghost small" data-g="save">Сохранить</button><button class="ghost small" data-g="again">Ещё вариант</button>` +
    (g.type === "image" ? `<button class="ghost small" data-g="animate">Оживить</button>` : "") +
    `<span class="took">${audio ? "" : `${g.width}×${g.height} · `}${fmtSecs(g.seconds)}</span></div>` +
    (g.lines?.length > 1 ? `<details class="script"><summary>Текст</summary>${g.lines.map(l => `<p><i>${escapeHtml(l.voice)}</i>${escapeHtml(l.text)}</p>`).join("")}</details>` : "");
  const el = f.firstElementChild;
  el.onerror = () => { f.innerHTML = `<p class="hint">Файл удалён</p>`; };
  if (g.type === "image") el.onclick = () => { $("#viewer img").src = src; $("#viewer").showModal(); };
  f.onclick = async e => {
    const a = e.target.dataset.g; if (!a) return;
    if (a === "save") {
      const r = await api(`/api/generated/${encodeURIComponent(g.file)}/save`, { method: "POST" });
      toast("Сохранено в «Загрузки»: " + r.path.split(/[\\/]/).pop());
      api("/api/open-folder", { method: "POST", body: JSON.stringify({ path: r.path }) });
      return;
    }
    if (streaming) { toast("Дождитесь конца ответа"); return; }
    if (audio) return send("", false, { direct: { name: call?.name || "generate_sound", args: call?.args || { prompt: g.prompt, seconds: g.length } } });
    const args = a === "animate" ? { prompt: g.prompt + " Gentle natural motion, slow camera movement.", image: g.file }
      : { prompt: g.prompt, format: g.format, ...(g.type === "video" ? { sound: !!g.sound, seconds: call?.args?.seconds } : {}), ...(g.source ? { image: g.source } : {}) };
    send("", false, { direct: { name: a === "animate" || g.type === "video" ? "generate_video" : "generate_image", args } });
  };
  block.append(f);
}
$("#viewer").onclick = () => $("#viewer").close();
const PACK = { image: ["Картинки", "рисует по описанию"], video: ["Видео", "короткие ролики до 5 секунд без звука, оживляет картинки"],
  film: ["Видео со звуком", "ролики до 10 секунд с речью и музыкой, отдельные звуки"], speech: ["Озвучка и диалоги", "читает текст разными голосами на 30 языках"] };
let mediaTimer = null, mediaReady = {};
async function pollMedia() {
  clearTimeout(mediaTimer);
  const rows = [...document.querySelectorAll(".media-row")].filter(r => r.isConnected);
  if (!rows.length) return;
  let st; try { st = await api("/api/media"); } catch { return; }
  for (const r of rows) {
    const p = r.dataset.pack, s = st[p], j = s.job, busy = j && j.status !== "error";
    const pct = j?.total ? Math.floor(100 * j.completed / j.total) : 0;
    const state = !s.supported ? "на этом компьютере не поддерживается"
      : s.installed ? `установлено · ${fmtSize(s.size)}`
      : busy ? ({ queued: "в очереди", checking: "проверяю файлы" }[j.status] || `загрузка ${pct}%`)
      : j?.error || `модель ${s.name}, скачивается один раз`;
    const html = `<div class="m-main"><div class="mm-name">${PACK[p][0]}</div><div class="mm-desc">${PACK[p][1]}</div>
        <div class="m-meta ${j?.error ? "err" : ""}">${escapeHtml(state)}</div>${busy ? `<span class="tor-bar"><i style="width:${pct}%"></i></span>` : ""}</div>` +
      (!s.supported ? "" : s.installed ? (r.closest(".need-media") ? `<button type="button" class="primary small" data-m="retry">Повторить запрос</button>` : `<button type="button" class="ghost small danger-text" data-m="remove">Удалить</button>`)
        : busy ? `<button type="button" class="ghost small" data-m="cancel">Отмена</button>`
        : `<button type="button" class="small" data-m="install">Скачать · ${fmtSize(s.download)}</button>`);
    if (r.dataset.html !== html) { r.dataset.html = html; r.innerHTML = html; }
    if (s.installed && mediaReady[p] === false) toast(`${PACK[p][0]}: готово, можно пользоваться`);
    if (s.supported) mediaReady[p] = s.installed;
  }
  if (Object.values(st).some(s => s.job && s.job.status !== "error")) mediaTimer = setTimeout(pollMedia, 1000);
}
document.addEventListener("click", async e => {
  const b = e.target.closest("[data-m]"); if (!b) return;
  const p = b.closest(".media-row").dataset.pack, act = b.dataset.m;
  if (act === "retry") { if (!streaming) { const n = b.closest(".need-media"), direct = n.call; n.remove(); send("", false, { direct }); } return; }
  if (act === "remove" && !(await uiConfirm(`Удалить: ${PACK[p][0]}?`, "Файлы модели будут удалены с диска. Скачать её можно будет заново.", "Удалить"))) return;
  try { await api(act === "remove" ? `/api/media/${p}` : `/api/media/${p}/${act}`, { method: act === "remove" ? "DELETE" : "POST" }); }
  catch (err) { toast(err.message, "err"); }
  pollMedia();
});

// ------------------------------------------------------------------ first start: what is missing and a button to install it
let setupTimer = null, setupWas = false, setupPick = null;
async function checkSetup() {
  clearTimeout(setupTimer);
  const box = $("#setup"); if (!box) return;
  let s; try { s = await api("/api/setup"); } catch { return; }
  const ready = s.models > 0 || (s.api && s.ollama !== "stopped");
  if (ready || s.ollama === "remote") {
    box.hidden = true;
    if (setupWas) { setupWas = false; modelRetry = 0; loadModels(); toast("Всё готово, можно писать"); }
    return;
  }
  setupWas = true;
  const j = s.job, busy = j && j.status !== "error", up = s.ollama === "running";
  const pct = j?.total ? Math.floor(100 * j.completed / j.total) : 0;
  if (up && !setupPick) {
    try { const c = await api("/api/catalog"); setupPick = (c.items || []).find(x => x.fit === "gpu" && !x.old_ollama) || (c.items || []).find(x => !x.old_ollama) || null; } catch {}
  }
  let job = null;
  if (up) try { job = ((await api("/api/ollama/models")).pending || [])[0]; } catch {}
  const step = (n, done, title, text, btn, bar) => `<div class="setup-step ${done ? "done" : ""}"><span class="setup-n">${done ? "✓" : n}</span>
    <div class="m-main"><div class="mm-name">${title}</div><div class="mm-desc">${escapeHtml(text)}</div>${bar != null ? `<span class="tor-bar"><i style="width:${bar}%"></i></span>` : ""}</div>${btn}</div>`;
  const oText = up ? "установлена и работает" : j?.error ? j.error
    : busy ? ({ installing: "устанавливаю", starting: "запускаю" }[j.status] || `загрузка ${pct}%`)
    : s.ollama === "stopped" ? "установлена, но не запущена" : s.command ? `Выполните в терминале: ${s.command}` : "бесплатная программа, которая запускает модели на вашем компьютере";
  const oBtn = up || busy ? "" : s.ollama === "stopped" ? `<button type="button" class="primary small" data-setup="ollama">Запустить</button>`
    : s.can_install ? `<button type="button" class="primary small" data-setup="ollama">Установить</button>`
    : s.command ? `<button type="button" class="primary small" data-copycmd="${escapeHtml(s.command)}">Копировать команду</button>`
    : `<a class="btn-like small" href="https://ollama.com/download" target="_blank" rel="noopener">ollama.com</a>`;
  const pulling = job && job.job.status !== "error";
  const mText = pulling ? `${prettyModel(job.name).title}: ${jobText(job.job)}` : job?.job.error ? job.job.error
    : setupPick ? `${prettyModel(setupPick.pull).title} · ${setupPick.summary}` : up ? "выберите в настройках" : "после установки Ollama";
  const mBtn = !up || pulling ? "" : (setupPick ? `<button type="button" class="primary small" data-setup="model">Скачать · ${fmtSize(setupPick.size)}</button>` : "") +
    `<button type="button" class="ghost small" data-setup="choose">Другая</button>`;
  const html = `<div class="setup-title">Осталось подготовить</div>` +
    step(1, up, "Ollama", oText, oBtn, busy && j.status === "downloading" ? pct : null) +
    step(2, false, "Модель для чата", mText, mBtn, pulling && job.job.total ? Math.floor(100 * job.job.completed / job.job.total) : null);
  if (box.dataset.html !== html) { box.dataset.html = html; box.innerHTML = html; }
  box.hidden = false;
  setupTimer = setTimeout(checkSetup, busy || pulling ? 1000 : 3000);
}
document.addEventListener("click", async e => {
  const k = e.target.closest("[data-copycmd]"); if (k) return copyCommand(k.dataset.copycmd)[2]();
  const b = e.target.closest("[data-setup]"); if (!b) return;
  if (b.dataset.setup === "choose") return openModelsTab();
  b.disabled = true;
  if (b.dataset.setup === "ollama") await api("/api/setup", { method: "POST" });
  else await api("/api/ollama/pull", { method: "POST", body: JSON.stringify({ name: setupPick.pull }) });
  setTimeout(checkSetup, 400);
});

// ------------------------------------------------------------------ focus outline only for those who walk with the keyboard
addEventListener("keydown", e => { if (e.key === "Tab") document.body.classList.add("kbd"); }, true);
addEventListener("pointerdown", () => document.body.classList.remove("kbd"), true);

// ------------------------------------------------------------------ window controls
document.querySelectorAll("[data-win]").forEach(b => b.onclick = () => window.pywebview?.api?.[b.dataset.win]?.());
const MAC = /Mac/.test(navigator.platform);  // there the system itself moves and zooms the window, see macwindow.py
document.querySelector(".brandbar").ondblclick = e => { if (!MAC && !e.target.closest("button")) window.pywebview?.api?.maximize?.(); };
$("header").ondblclick = e => { if (!MAC && e.target === e.currentTarget) window.pywebview?.api?.maximize?.(); };
// on a Mac and on Linux the window keeps its native buttons and edges, so ours stay hidden
const OWN_FRAME = /Win/.test(navigator.platform);
if (MAC) window.addEventListener("pywebviewready", () => {
  document.body.classList.add("mac");  // the page also fills the title bar: leave room for the system's buttons
  document.body.append($("#sideBtn"));  // it lies over the panel, and Safari's engine cuts it off at the edge of the header
  const bars = [...document.querySelectorAll(".pywebview-drag-region")];
  bars.forEach(b => b.classList.remove("pywebview-drag-region"));  // the system moves the window smoother than pywebview
  let sent = "";
  const tell = () => {
    const places = els => [...els].filter(e => e.getClientRects().length && getComputedStyle(e).visibility !== "hidden").map(e => { const r = e.getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; });
    const z = [places(bars).map(([x, y, w, h]) => [x - 8, 0, w + 16, y + h]), places(document.querySelectorAll("#sideBtn, header button, header input, .model-menu, .chat-menu, dialog[open]"))];
    if (JSON.stringify(z) !== sent) { sent = JSON.stringify(z); window.pywebview.api.zones(...z); }
  };
  tell();
  addEventListener("resize", tell); addEventListener("transitionend", tell);
  addEventListener("pointermove", e => { if (e.clientY < 64) tell(); }, { passive: true });
});
window.addEventListener("pywebviewready", async () => {
  if (!OWN_FRAME) return;
  document.body.classList.add("native");
  document.body.classList.toggle("maxed", !!await window.pywebview.api.is_maximized());  // also after a page reload
});
document.querySelectorAll(".grips i").forEach(g => g.onmousedown = e => {
  if (e.button === 0) {
    e.preventDefault();
    const k = window.devicePixelRatio || 1;  // CSS px -> physical screen px
    window.pywebview?.api?.resize?.(g.dataset.edge, Math.round(e.screenX * k), Math.round(e.screenY * k));
  }
});

// ------------------------------------------------------------------ boot
(async () => {
  renderChat({ messages: [] });
  settings = await api("/api/settings");
  applyLangSetting(settings.language);
  if (!settings.language) chooseLanguage();
  renderToolBadges();
  const keep = JSON.parse(sessionStorage.getItem("efia.keep") || "{}"); sessionStorage.removeItem("efia.keep");  // after a change of language
  if (keep.text) { $("#input").value = keep.text; autosize(); }  // first: the rest may take seconds, and the person may be typing
  await loadModels();
  await loadChats();
  if (keep.chat) await openChat(keep.chat);
  if (modelInfo[keep.model]) { $("#modelSelect").value = keep.model; activateModel(keep.model); }
  if (keep.naming) waitTitle(...keep.naming);
  $("#input").focus();
  refreshSkillList();
  setTimeout(checkModelNotice, 4000);
  showUpdate(await api("/api/update")); updTimer = setTimeout(pollUpdate, 30000);
})();

// ------------------------------------------------------------------ live RAM / VRAM
(() => {
  // binary GB with one decimal, the same numbers Task Manager shows (14,8 of 15,9 GB)
  const fmt = new Intl.NumberFormat(document.documentElement.lang || undefined, { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  const box = $("#sysmon"), gb = b => fmt.format(Math.round(b / 2 ** 30 * 10) / 10);
  function pct(k, v, tip) {
    const el = box.querySelector(`[data-k="${k}"]`);
    el.hidden = v == null;
    if (v != null) { el.querySelector(".sm-v").textContent = v + "%"; el.title = tip; }
  }
  function put(k, used, total, tip, level) {
    const el = box.querySelector(`[data-k="${k}"]`);
    if (!total) { el.hidden = true; return; }
    const pct = used / total * 100;
    el.hidden = false;
    el.querySelector("i").style.width = pct.toFixed(1) + "%";
    el.querySelector(".sm-v").textContent = `${gb(used)}/${gb(total)} ГБ`;
    el.classList.toggle("warn", level ? level === 2 : pct >= 80 && pct < 93); el.classList.toggle("full", level ? level > 2 : pct >= 93);
    el.title = tip;
  }
  async function tick() {
    if (document.visibilityState === "visible") {
      try {
        const d = await api("/api/system");
        const loaded = (d.models || []).map(m => m.size > m.vram + 2 ** 28
          ? `${prettyModel(m.name).title}: ${gb(m.size)} ГБ, в видеопамяти ${gb(m.vram)} ГБ — часть в RAM, медленнее`
          : `${prettyModel(m.name).title}: ${gb(m.size)} ГБ, целиком в видеопамяти`).join("\n");
        const tail = loaded ? "\n\nЗагружено:\n" + loaded : "\n\nМодели сейчас не загружены";
        const mac = d.apple;
        document.body.classList.toggle("apple", !!mac);
        const shared = mac ? `\nМоделям доступно до ${gb(mac.for_models)} ГБ. Память общая с видеоядром, занятую macOS освобождает сама` : "";
        if (d.ram) put("ram", d.ram.used, d.ram.total, `Оперативная память: ${gb(d.ram.used)} из ${gb(d.ram.total)} ГБ` + shared + tail, mac?.pressure);
        pct("cpu", d.cpu, `Загрузка процессора: ${d.cpu}%`);
        const load = mac ? mac.load : d.gpu?.util;
        pct("load", load, `Загрузка видеоядра: ${load}%`);
        const ov = (d.models || []).reduce((a, m) => a + (m.vram || 0), 0);
        const split = ov ? `\nOllama: ${gb(ov)} ГБ\nДругие программы и Windows: ${gb(Math.max(0, d.gpu?.used - ov))} ГБ` : "";
        if (d.gpu) put("gpu", d.gpu.used, d.gpu.total, `${d.gpu.name}\nВидеопамять: ${gb(d.gpu.used)} из ${gb(d.gpu.total)} ГБ · загрузка GPU ${d.gpu.util}%` + split + tail);
        else box.querySelector('[data-k="gpu"]').hidden = true;
        box.hidden = !d.ram && !d.gpu;
      } catch {}
    }
    clearTimeout(timer); timer = setTimeout(tick, streaming ? 1500 : 3000);
  }
  let timer;
  document.addEventListener("visibilitychange", () => document.visibilityState === "visible" && tick());
  tick();
})();
