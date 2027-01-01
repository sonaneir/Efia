// Interface languages. Russian is the source: the UI is written in Russian and every
// Russian string found in the page (text, title, placeholder) is replaced on the fly.
// Keys with {x} are patterns for dynamic text ("Удалить {name}?").
const LANGS = { auto: "Как в системе", en: "English", ru: "Русский", uk: "Українська", es: "Español",
  de: "Deutsch", fr: "Français", pt: "Português", zh: "中文" };
const LORDER = ["en", "uk", "es", "de", "fr", "pt", "zh"];
const D = {
  // ---- sidebar, header, composer
  "Новый чат": ["New chat", "Новий чат", "Nuevo chat", "Neuer Chat", "Nouvelle discussion", "Nova conversa", "新对话"],
  "Чаты": ["Chats", "Чати", "Chats", "Chats", "Discussions", "Conversas", "对话"],
  "Закреплённые": ["Pinned", "Закріплені", "Fijados", "Angeheftet", "Épinglées", "Fixadas", "已置顶"],
  "Без названия": ["Untitled", "Без назви", "Sin título", "Ohne Titel", "Sans titre", "Sem título", "无标题"],
  "Ещё": ["More", "Ще", "Más", "Mehr", "Plus", "Mais", "更多"],
  "Закрепить": ["Pin", "Закріпити", "Fijar", "Anheften", "Épingler", "Fixar", "置顶"],
  "Открепить": ["Unpin", "Відкріпити", "Desfijar", "Lösen", "Désépingler", "Desafixar", "取消置顶"],
  "Переименовать": ["Rename", "Перейменувати", "Renombrar", "Umbenennen", "Renommer", "Renomear", "重命名"],
  "Удалить": ["Delete", "Видалити", "Eliminar", "Löschen", "Supprimer", "Excluir", "删除"],
  "Удалить чат?": ["Delete chat?", "Видалити чат?", "¿Eliminar el chat?", "Chat löschen?", "Supprimer la discussion ?", "Excluir a conversa?", "删除此对话？"],
  "История этого чата исчезнет навсегда.": ["This chat's history will be gone for good.", "Історія цього чату зникне назавжди.", "El historial de este chat se borrará para siempre.", "Der Verlauf dieses Chats wird endgültig gelöscht.", "L'historique de cette discussion sera définitivement supprimé.", "O histórico desta conversa será apagado para sempre.", "此对话的记录将被永久删除。"],
  "Настройки": ["Settings", "Налаштування", "Ajustes", "Einstellungen", "Paramètres", "Configurações", "设置"],
  "Модель для этого чата": ["Model for this chat", "Модель для цього чату", "Modelo para este chat", "Modell für diesen Chat", "Modèle pour cette discussion", "Modelo para esta conversa", "此对话使用的模型"],
  "Свернуть": ["Minimize", "Згорнути", "Minimizar", "Minimieren", "Réduire", "Minimizar", "最小化"],
  "Развернуть": ["Maximize", "Розгорнути", "Maximizar", "Maximieren", "Agrandir", "Maximizar", "最大化"],
  "Закрыть": ["Close", "Закрити", "Cerrar", "Schließen", "Fermer", "Fechar", "关闭"],
  "Прикрепить изображение": ["Attach image", "Прикріпити зображення", "Adjuntar imagen", "Bild anhängen", "Joindre une image", "Anexar imagem", "附加图片"],
  "Скиллы ( / )": ["Skills ( / )", "Скіли ( / )", "Skills ( / )", "Skills ( / )", "Skills ( / )", "Skills ( / )", "技能（/）"],
  "Спросите что-нибудь…  / — скиллы": ["Ask anything…  / for skills", "Запитайте що-небудь…  / — скіли", "Pregunta lo que quieras…  / para skills", "Frag etwas…  / für Skills", "Posez une question…  / pour les skills", "Pergunte qualquer coisa…  / para skills", "随便问点什么…  输入 / 使用技能"],
  "Напишите следующее — отправится, когда модель закончит": ["Type your next message — it goes out when the model finishes", "Напишіть наступне — надішлеться, коли модель закінчить", "Escribe lo siguiente: se enviará cuando el modelo termine", "Schreib die nächste Nachricht – sie geht raus, sobald das Modell fertig ist", "Écrivez la suite : elle partira quand le modèle aura fini", "Escreva a próxima: será enviada quando o modelo terminar", "输入下一条消息——模型完成后自动发送"],
  "Отправить": ["Send", "Надіслати", "Enviar", "Senden", "Envoyer", "Enviar", "发送"],
  "Поставить в очередь": ["Add to queue", "Додати в чергу", "Añadir a la cola", "In die Warteschlange", "Mettre en file d'attente", "Adicionar à fila", "加入队列"],
  "Стоп": ["Stop", "Стоп", "Detener", "Stopp", "Arrêter", "Parar", "停止"],
  "В очереди": ["Queued", "У черзі", "En cola", "Wartet", "En attente", "Na fila", "排队中"],
  "(картинка)": ["(image)", "(зображення)", "(imagen)", "(Bild)", "(image)", "(imagem)", "（图片）"],
  "Отправить сейчас": ["Send now", "Надіслати зараз", "Enviar ahora", "Jetzt senden", "Envoyer maintenant", "Enviar agora", "立即发送"],
  "Остановить текущий ответ и отправить это": ["Stop the current answer and send this", "Зупинити поточну відповідь і надіслати це", "Detener la respuesta actual y enviar esto", "Aktuelle Antwort stoppen und das hier senden", "Arrêter la réponse en cours et envoyer ceci", "Parar a resposta atual e enviar isto", "停止当前回答并发送这条"],
  "Убрать из очереди": ["Remove from queue", "Прибрати з черги", "Quitar de la cola", "Aus der Warteschlange entfernen", "Retirer de la file", "Remover da fila", "从队列移除"],
  "Убрать": ["Remove", "Прибрати", "Quitar", "Entfernen", "Retirer", "Remover", "移除"],
  "Выберите модель или проверьте адрес сервера в настройках": ["Pick a model or check the server address in Settings", "Виберіть модель або перевірте адресу сервера в налаштуваннях", "Elige un modelo o revisa la dirección del servidor en Ajustes", "Wähle ein Modell oder prüfe die Serveradresse in den Einstellungen", "Choisissez un modèle ou vérifiez l'adresse du serveur dans les paramètres", "Escolha um modelo ou verifique o endereço do servidor nas configurações", "请选择模型，或在设置中检查服务器地址"],
  // ---- empty chat
  "Чем помочь?": ["How can I help?", "Чим допомогти?", "¿En qué te ayudo?", "Wobei kann ich helfen?", "Comment puis-je aider ?", "Como posso ajudar?", "需要什么帮助？"],
  "Локальная модель с доступом в интернет, MCP-серверами и скиллами.": ["A local model with web access, MCP servers and skills.", "Локальна модель з доступом до інтернету, MCP-серверами та скілами.", "Un modelo local con acceso a internet, servidores MCP y skills.", "Ein lokales Modell mit Internetzugang, MCP-Servern und Skills.", "Un modèle local avec accès à Internet, serveurs MCP et skills.", "Um modelo local com acesso à internet, servidores MCP e skills.", "可联网、支持 MCP 服务器和技能的本地模型。"],
  "Интернет": ["Web", "Інтернет", "Internet", "Internet", "Web", "Internet", "网络"],
  "Файлы": ["Files", "Файли", "Archivos", "Dateien", "Fichiers", "Arquivos", "文件"],
  "Найди свежие новости про локальные LLM и кратко перескажи с источниками": ["Find the latest news about local LLMs and sum it up with sources", "Знайди свіжі новини про локальні LLM і коротко перекажи з джерелами", "Busca las últimas noticias sobre LLM locales y resúmelas con fuentes", "Finde aktuelle News zu lokalen LLMs und fasse sie mit Quellen zusammen", "Trouve les dernières actus sur les LLM locaux et résume-les avec les sources", "Encontre as últimas notícias sobre LLMs locais e resuma com fontes", "查找本地大模型的最新消息，并附来源简要总结"],
  "Создай в рабочей папке файл notes.md с планом изучения Python на месяц": ["Create notes.md in the workspace with a one-month Python study plan", "Створи в робочій папці файл notes.md з планом вивчення Python на місяць", "Crea en la carpeta de trabajo notes.md con un plan de un mes para aprender Python", "Lege im Arbeitsordner notes.md mit einem Monatsplan zum Python-Lernen an", "Crée notes.md dans le dossier de travail avec un plan d'un mois pour apprendre Python", "Crie notes.md na pasta de trabalho com um plano de um mês para aprender Python", "在工作文件夹创建 notes.md，写一份一个月的 Python 学习计划"],
  "Используя скилл web-research, сравни Ollama и LM Studio": ["Using the web-research skill, compare Ollama and LM Studio", "Використовуючи скіл web-research, порівняй Ollama і LM Studio", "Usando el skill web-research, compara Ollama y LM Studio", "Vergleiche mit dem Skill web-research Ollama und LM Studio", "Avec le skill web-research, compare Ollama et LM Studio", "Usando o skill web-research, compare Ollama e LM Studio", "使用 web-research 技能，比较 Ollama 和 LM Studio"],
  // ---- steps and live status
  "Инструменты": ["Tools", "Інструменти", "Herramientas", "Werkzeuge", "Outils", "Ferramentas", "工具"],
  "{n} шаг": ["{n} step", "{n} крок", "{n} paso", "{n} Schritt", "{n} étape", "{n} passo", "{n} 步"],
  "{n} шага": ["{n} steps", "{n} кроки", "{n} pasos", "{n} Schritte", "{n} étapes", "{n} passos", "{n} 步"],
  "{n} шагов": ["{n} steps", "{n} кроків", "{n} pasos", "{n} Schritte", "{n} étapes", "{n} passos", "{n} 步"],
  "скилл {name}": ["skill {name}", "скіл {name}", "skill {name}", "Skill {name}", "skill {name}", "skill {name}", "技能 {name}"],
  "Поиск в интернете": ["Web search", "Пошук в інтернеті", "Búsqueda web", "Websuche", "Recherche web", "Pesquisa na web", "网络搜索"],
  "Открыта страница": ["Page opened", "Відкрито сторінку", "Página abierta", "Seite geöffnet", "Page ouverte", "Página aberta", "已打开网页"],
  "Просмотр папки": ["Folder listed", "Перегляд теки", "Carpeta revisada", "Ordner angesehen", "Dossier parcouru", "Pasta listada", "查看文件夹"],
  "Прочитан файл": ["File read", "Прочитано файл", "Archivo leído", "Datei gelesen", "Fichier lu", "Arquivo lido", "已读取文件"],
  "Записан файл": ["File written", "Записано файл", "Archivo guardado", "Datei geschrieben", "Fichier écrit", "Arquivo salvo", "已写入文件"],
  "Команда": ["Command", "Команда", "Comando", "Befehl", "Commande", "Comando", "命令"],
  "Скилл": ["Skill", "Скіл", "Skill", "Skill", "Skill", "Skill", "技能"],
  "Аргументы": ["Arguments", "Аргументи", "Argumentos", "Argumente", "Arguments", "Argumentos", "参数"],
  "Результат": ["Result", "Результат", "Resultado", "Ergebnis", "Résultat", "Resultado", "结果"],
  "копировать": ["copy", "копіювати", "copiar", "kopieren", "copier", "copiar", "复制"],
  "скопировано": ["copied", "скопійовано", "copiado", "kopiert", "copié", "copiado", "已复制"],
  "Думает": ["Thinking", "Думає", "Pensando", "Denkt nach", "Réfléchit", "Pensando", "思考中"],
  "Загружает модель в память": ["Loading the model into memory", "Завантажує модель у пам'ять", "Cargando el modelo en memoria", "Lädt das Modell in den Speicher", "Charge le modèle en mémoire", "Carregando o modelo na memória", "正在将模型载入内存"],
  "Пишет": ["Writing", "Пише", "Escribiendo", "Schreibt", "Écrit", "Escrevendo", "正在输出"],
  "Ищет в интернете": ["Searching the web", "Шукає в інтернеті", "Buscando en internet", "Sucht im Web", "Cherche sur le web", "Pesquisando na web", "正在搜索网络"],
  "Читает страницу": ["Reading a page", "Читає сторінку", "Leyendo una página", "Liest eine Seite", "Lit une page", "Lendo uma página", "正在阅读网页"],
  "Читает скилл": ["Reading a skill", "Читає скіл", "Leyendo un skill", "Liest einen Skill", "Lit un skill", "Lendo um skill", "正在读取技能"],
  "Читает файл": ["Reading a file", "Читає файл", "Leyendo un archivo", "Liest eine Datei", "Lit un fichier", "Lendo um arquivo", "正在读取文件"],
  "Смотрит папку": ["Looking at a folder", "Переглядає теку", "Revisando una carpeta", "Sieht einen Ordner an", "Parcourt un dossier", "Vendo uma pasta", "正在查看文件夹"],
  "Сохраняет файл": ["Saving a file", "Зберігає файл", "Guardando un archivo", "Speichert eine Datei", "Enregistre un fichier", "Salvando um arquivo", "正在保存文件"],
  "Выполняет команду": ["Running a command", "Виконує команду", "Ejecutando un comando", "Führt einen Befehl aus", "Exécute une commande", "Executando um comando", "正在执行命令"],
  "Работает": ["Working", "Працює", "Trabajando", "Arbeitet", "Travaille", "Trabalhando", "处理中"],
  "{s} с": ["{s} s", "{s} с", "{s} s", "{s} s", "{s} s", "{s} s", "{s} 秒"],
  "{m} мин {s} с": ["{m} min {s} s", "{m} хв {s} с", "{m} min {s} s", "{m} min {s} s", "{m} min {s} s", "{m} min {s} s", "{m} 分 {s} 秒"],
  "Копировать": ["Copy", "Копіювати", "Copiar", "Kopieren", "Copier", "Copiar", "复制"],
  "↻ Заново": ["↻ Retry", "↻ Заново", "↻ Repetir", "↻ Neu", "↻ Relancer", "↻ Refazer", "↻ 重新生成"],
  // ---- context meter
  "{n} ток.": ["{n} tok.", "{n} ток.", "{n} tok.", "{n} Tok.", "{n} jet.", "{n} tok.", "{n} 词元"],
  "{p}% · начните новый чат": ["{p}% · start a new chat", "{p}% · почніть новий чат", "{p}% · empieza un chat nuevo", "{p}% · neuen Chat beginnen", "{p}% · commencez une nouvelle discussion", "{p}% · comece uma nova conversa", "{p}% · 建议新建对话"],
  "Контекст: {n} токенов": ["Context: {n} tokens", "Контекст: {n} токенів", "Contexto: {n} tokens", "Kontext: {n} Tokens", "Contexte : {n} jetons", "Contexto: {n} tokens", "上下文：{n} 个词元"],
  "Контекст: {n} из {c} токенов ({p}%).": ["Context: {n} of {c} tokens ({p}%).", "Контекст: {n} з {c} токенів ({p}%).", "Contexto: {n} de {c} tokens ({p}%).", "Kontext: {n} von {c} Tokens ({p}%).", "Contexte : {n} sur {c} jetons ({p} %).", "Contexto: {n} de {c} tokens ({p}%).", "上下文：{n} / {c} 个词元（{p}%）。"],
  "Окно почти заполнено: модель начнёт забывать начало разговора. Лучше начать новый чат.": ["The window is almost full: the model will start forgetting the start of the conversation. Better start a new chat.", "Вікно майже заповнене: модель почне забувати початок розмови. Краще почати новий чат.", "La ventana está casi llena: el modelo empezará a olvidar el inicio de la conversación. Mejor empieza un chat nuevo.", "Das Fenster ist fast voll: Das Modell vergisst bald den Anfang des Gesprächs. Starte besser einen neuen Chat.", "La fenêtre est presque pleine : le modèle va oublier le début de la conversation. Mieux vaut commencer une nouvelle discussion.", "A janela está quase cheia: o modelo vai esquecer o início da conversa. Melhor começar uma nova conversa.", "上下文窗口即将用满：模型会开始遗忘对话开头。建议新建对话。"],
  "Когда шкала заполнится, модель начнёт забывать начало разговора.": ["When the ring fills up, the model starts forgetting the start of the conversation.", "Коли шкала заповниться, модель почне забувати початок розмови.", "Cuando el círculo se llene, el modelo empezará a olvidar el inicio de la conversación.", "Wenn der Ring voll ist, vergisst das Modell den Anfang des Gesprächs.", "Quand l'anneau sera plein, le modèle oubliera le début de la conversation.", "Quando o círculo encher, o modelo começa a esquecer o início da conversa.", "圆环填满后，模型会开始遗忘对话开头。"],
  // ---- model menu
  "— нет моделей —": ["— no models —", "— немає моделей —", "— sin modelos —", "— keine Modelle —", "— aucun modèle —", "— sem modelos —", "— 没有模型 —"],
  "⚠ сервер моделей недоступен": ["⚠ model server unavailable", "⚠ сервер моделей недоступний", "⚠ servidor de modelos no disponible", "⚠ Modellserver nicht erreichbar", "⚠ serveur de modèles indisponible", "⚠ servidor de modelos indisponível", "⚠ 模型服务器不可用"],
  "Нет моделей": ["No models", "Немає моделей", "Sin modelos", "Keine Modelle", "Aucun modèle", "Sem modelos", "没有模型"],
  "Моделей нет": ["No models", "Моделей немає", "No hay modelos", "Keine Modelle", "Aucun modèle", "Nenhum modelo", "没有模型"],
  "локальная": ["local", "локальна", "local", "lokal", "local", "local", "本地"],
  "по умолчанию": ["default", "за замовчуванням", "predeterminado", "Standard", "par défaut", "padrão", "默认"],
  "Локальные": ["Local", "Локальні", "Locales", "Lokal", "Locaux", "Locais", "本地"],
  "на этом компьютере, без интернета": ["on this computer, offline", "на цьому комп'ютері, без інтернету", "en este equipo, sin internet", "auf diesem Computer, offline", "sur cet ordinateur, hors ligne", "neste computador, offline", "在本机运行，无需联网"],
  "По API": ["Via API", "Через API", "Por API", "Per API", "Par API", "Via API", "通过 API"],
  "на сервере провайдера": ["on the provider's server", "на сервері провайдера", "en el servidor del proveedor", "auf dem Server des Anbieters", "sur le serveur du fournisseur", "no servidor do provedor", "在服务商的服务器上"],
  "Управление моделями…": ["Manage models…", "Керування моделями…", "Gestionar modelos…", "Modelle verwalten…", "Gérer les modèles…", "Gerenciar modelos…", "管理模型…"],
  "без цензуры": ["uncensored", "без цензури", "sin censura", "unzensiert", "non censuré", "sem censura", "无审查"],
  "видит картинки": ["sees images", "бачить зображення", "ve imágenes", "sieht Bilder", "voit les images", "vê imagens", "可识图"],
  "код": ["code", "код", "código", "Code", "code", "código", "代码"],
  "рассуждения": ["reasoning", "міркування", "razonamiento", "Reasoning", "raisonnement", "raciocínio", "推理"],
  "без инструментов": ["no tools", "без інструментів", "sin herramientas", "ohne Werkzeuge", "sans outils", "sem ferramentas", "不支持工具"],
  "Для программирования": ["For coding", "Для програмування", "Para programar", "Zum Programmieren", "Pour le code", "Para programação", "适合编程"],
  "Универсальная": ["General purpose", "Універсальна", "Uso general", "Allrounder", "Polyvalent", "Uso geral", "通用"],
  "Очень быстрая, для простых задач": ["Very fast, for simple tasks", "Дуже швидка, для простих завдань", "Muy rápido, para tareas simples", "Sehr schnell, für einfache Aufgaben", "Très rapide, pour les tâches simples", "Muito rápido, para tarefas simples", "非常快，适合简单任务"],
  "Быстрая, для повседневных задач": ["Fast, for everyday tasks", "Швидка, для повсякденних завдань", "Rápido, para el día a día", "Schnell, für den Alltag", "Rapide, pour le quotidien", "Rápido, para o dia a dia", "快速，适合日常任务"],
  "Умная, для сложных задач": ["Smart, for hard tasks", "Розумна, для складних завдань", "Inteligente, para tareas complejas", "Klug, für schwierige Aufgaben", "Intelligent, pour les tâches complexes", "Inteligente, para tarefas complexas", "聪明，适合复杂任务"],
  "Самая мощная, но медленная": ["Most capable, but slow", "Найпотужніша, але повільна", "La más potente, pero lenta", "Am stärksten, aber langsam", "Le plus puissant, mais lent", "O mais potente, mas lento", "最强，但较慢"],
  "быстрая за счёт MoE": ["fast thanks to MoE", "швидка завдяки MoE", "rápido gracias a MoE", "schnell dank MoE", "rapide grâce au MoE", "rápido graças ao MoE", "MoE 架构，速度快"],
  // ---- quick tool toggles
  "Чтение сайтов": ["Read sites", "Читання сайтів", "Leer sitios", "Seiten lesen", "Lecture de sites", "Ler sites", "读取网页"],
  "Команды": ["Commands", "Команди", "Comandos", "Befehle", "Commandes", "Comandos", "命令"],
  "Запись файлов": ["Write files", "Запис файлів", "Escribir archivos", "Dateien schreiben", "Écriture de fichiers", "Gravar arquivos", "写入文件"],
  "Чтение веб-страниц": ["Read web pages", "Читання веб-сторінок", "Leer páginas web", "Webseiten lesen", "Lecture de pages web", "Ler páginas web", "读取网页"],
  "Просмотр папок": ["List folders", "Перегляд тек", "Ver carpetas", "Ordner ansehen", "Parcourir les dossiers", "Listar pastas", "浏览文件夹"],
  "Чтение файлов": ["Read files", "Читання файлів", "Leer archivos", "Dateien lesen", "Lecture de fichiers", "Ler arquivos", "读取文件"],
  "Команды оболочки ⚠": ["Shell commands ⚠", "Команди оболонки ⚠", "Comandos de shell ⚠", "Shell-Befehle ⚠", "Commandes shell ⚠", "Comandos de shell ⚠", "Shell 命令 ⚠"],
  "Модель использует сама, когда нужно. Нажмите, чтобы выключить": ["The model uses it when needed. Click to turn off", "Модель використовує сама, коли треба. Натисніть, щоб вимкнути", "El modelo lo usa cuando hace falta. Pulsa para desactivar", "Das Modell nutzt es bei Bedarf. Klicken zum Ausschalten", "Le modèle l'utilise au besoin. Cliquez pour désactiver", "O modelo usa quando precisa. Clique para desativar", "模型会在需要时自动使用。点击关闭"],
  "Выключено. Нажмите, чтобы включить": ["Off. Click to turn on", "Вимкнено. Натисніть, щоб увімкнути", "Desactivado. Pulsa para activar", "Aus. Klicken zum Einschalten", "Désactivé. Cliquez pour activer", "Desativado. Clique para ativar", "已关闭。点击开启"],
  "Разрешить команды?": ["Allow commands?", "Дозволити команди?", "¿Permitir comandos?", "Befehle erlauben?", "Autoriser les commandes ?", "Permitir comandos?", "允许执行命令？"],
  "Модель сможет сама запускать команды терминала на этом компьютере.": ["The model will be able to run terminal commands on this computer by itself.", "Модель зможе сама запускати команди термінала на цьому комп'ютері.", "El modelo podrá ejecutar comandos de terminal en este equipo por su cuenta.", "Das Modell kann selbstständig Terminalbefehle auf diesem Computer ausführen.", "Le modèle pourra exécuter lui-même des commandes de terminal sur cet ordinateur.", "O modelo poderá executar comandos de terminal neste computador por conta própria.", "模型将能够自行在此电脑上运行终端命令。"],
  "Разрешить": ["Allow", "Дозволити", "Permitir", "Erlauben", "Autoriser", "Permitir", "允许"],
  // ---- settings: connection
  "Подключение": ["Connection", "Підключення", "Conexión", "Verbindung", "Connexion", "Conexão", "连接"],
  "Модели": ["Models", "Моделі", "Modelos", "Modelle", "Modèles", "Modelos", "模型"],
  "Скиллы": ["Skills", "Скіли", "Skills", "Skills", "Skills", "Skills", "技能"],
  "Язык интерфейса": ["Interface language", "Мова інтерфейсу", "Idioma de la interfaz", "Sprache der Oberfläche", "Langue de l'interface", "Idioma da interface", "界面语言"],
  "Как в системе": ["System default", "Як у системі", "Como el sistema", "Wie im System", "Comme le système", "Como no sistema", "跟随系统"],
  "Локальные модели": ["Local models", "Локальні моделі", "Modelos locales", "Lokale Modelle", "Modèles locaux", "Modelos locais", "本地模型"],
  "на этом компьютере": ["on this computer", "на цьому комп'ютері", "en este equipo", "auf diesem Computer", "sur cet ordinateur", "neste computador", "在本机"],
  "Адрес Ollama": ["Ollama address", "Адреса Ollama", "Dirección de Ollama", "Ollama-Adresse", "Adresse d'Ollama", "Endereço do Ollama", "Ollama 地址"],
  "Модели по API": ["API models", "Моделі через API", "Modelos por API", "Modelle per API", "Modèles par API", "Modelos via API", "API 模型"],
  "необязательно": ["optional", "необов'язково", "opcional", "optional", "facultatif", "opcional", "可选"],
  "Любой OpenAI-совместимый сервер: OpenRouter, Together, LM Studio, vLLM… Его модели появятся в меню с пометкой «API». Запросы уходят на этот сервер.": ["Any OpenAI-compatible server: OpenRouter, Together, LM Studio, vLLM… Its models appear in the menu marked “API”. Requests go to that server.", "Будь-який OpenAI-сумісний сервер: OpenRouter, Together, LM Studio, vLLM… Його моделі з'являться в меню з позначкою «API». Запити йдуть на цей сервер.", "Cualquier servidor compatible con OpenAI: OpenRouter, Together, LM Studio, vLLM… Sus modelos aparecen en el menú con la marca «API». Las peticiones van a ese servidor.", "Jeder OpenAI-kompatible Server: OpenRouter, Together, LM Studio, vLLM… Seine Modelle erscheinen im Menü mit „API“. Anfragen gehen an diesen Server.", "Tout serveur compatible OpenAI : OpenRouter, Together, LM Studio, vLLM… Ses modèles apparaissent dans le menu avec la mention « API ». Les requêtes partent vers ce serveur.", "Qualquer servidor compatível com OpenAI: OpenRouter, Together, LM Studio, vLLM… Os modelos aparecem no menu marcados como “API”. As solicitações vão para esse servidor.", "任何兼容 OpenAI 的服务器：OpenRouter、Together、LM Studio、vLLM… 其模型会以“API”标记出现在菜单中。请求会发送到该服务器。"],
  "Адрес API": ["API address", "Адреса API", "Dirección de la API", "API-Adresse", "Adresse de l'API", "Endereço da API", "API 地址"],
  "Ключ API": ["API key", "Ключ API", "Clave de API", "API-Schlüssel", "Clé API", "Chave de API", "API 密钥"],
  "Температура": ["Temperature", "Температура", "Temperatura", "Temperatur", "Température", "Temperatura", "温度"],
  "Контекст, токенов (Ollama)": ["Context, tokens (Ollama)", "Контекст, токенів (Ollama)", "Contexto, tokens (Ollama)", "Kontext, Tokens (Ollama)", "Contexte, jetons (Ollama)", "Contexto, tokens (Ollama)", "上下文词元数（Ollama）"],
  "Макс. шагов с инструментами": ["Max tool steps", "Макс. кроків з інструментами", "Máx. pasos con herramientas", "Max. Werkzeugschritte", "Étapes d'outils max.", "Máx. de passos com ferramentas", "最多工具步骤"],
  "Макс. символов результата": ["Max result characters", "Макс. символів результату", "Máx. caracteres del resultado", "Max. Zeichen im Ergebnis", "Caractères max. du résultat", "Máx. de caracteres do resultado", "结果最大字符数"],
  "Системный промпт": ["System prompt", "Системний промпт", "Prompt del sistema", "Systemprompt", "Prompt système", "Prompt do sistema", "系统提示词"],
  "Отмена": ["Cancel", "Скасувати", "Cancelar", "Abbrechen", "Annuler", "Cancelar", "取消"],
  "Сохранить": ["Save", "Зберегти", "Guardar", "Speichern", "Enregistrer", "Salvar", "保存"],
  "Настройки сохранены": ["Settings saved", "Налаштування збережено", "Ajustes guardados", "Einstellungen gespeichert", "Paramètres enregistrés", "Configurações salvas", "设置已保存"],
  // ---- settings: models
  "Свежие модели без цензуры": ["Fresh uncensored models", "Свіжі моделі без цензури", "Modelos nuevos sin censura", "Neue unzensierte Modelle", "Nouveaux modèles non censurés", "Modelos novos sem censura", "最新无审查模型"],
  "Подборка с Hugging Face: популярные за последние полгода, квантизация подобрана под вашу видеокарту.": ["Picked from Hugging Face: popular over the last six months, quantization chosen for your GPU.", "Добірка з Hugging Face: популярні за останні пів року, квантизацію підібрано під вашу відеокарту.", "Selección de Hugging Face: populares en los últimos seis meses, cuantización elegida para tu GPU.", "Auswahl von Hugging Face: beliebt im letzten halben Jahr, Quantisierung passend zu deiner Grafikkarte.", "Sélection Hugging Face : populaires ces six derniers mois, quantification adaptée à votre carte graphique.", "Seleção do Hugging Face: populares nos últimos seis meses, quantização escolhida para sua GPU.", "来自 Hugging Face 的精选：近半年热门，按你的显卡选择量化版本。"],
  "Подборка с Hugging Face: популярные за полгода, квантизация под {gpu} ({vram} ГБ).": ["Picked from Hugging Face: popular over six months, quantization for {gpu} ({vram} GB).", "Добірка з Hugging Face: популярні за пів року, квантизація під {gpu} ({vram} ГБ).", "Selección de Hugging Face: populares en seis meses, cuantización para {gpu} ({vram} GB).", "Auswahl von Hugging Face: beliebt im letzten halben Jahr, Quantisierung für {gpu} ({vram} GB).", "Sélection Hugging Face : populaires sur six mois, quantification pour {gpu} ({vram} Go).", "Seleção do Hugging Face: populares em seis meses, quantização para {gpu} ({vram} GB).", "来自 Hugging Face 的精选：近半年热门，按 {gpu}（{vram} GB）选择量化。"],
  "Подборка с Hugging Face: популярные за полгода, квантизация под {gpu} ({vram} ГБ). Обновлено {date}.": ["Picked from Hugging Face: popular over six months, quantization for {gpu} ({vram} GB). Updated {date}.", "Добірка з Hugging Face: популярні за пів року, квантизація під {gpu} ({vram} ГБ). Оновлено {date}.", "Selección de Hugging Face: populares en seis meses, cuantización para {gpu} ({vram} GB). Actualizado {date}.", "Auswahl von Hugging Face: beliebt im letzten halben Jahr, Quantisierung für {gpu} ({vram} GB). Aktualisiert {date}.", "Sélection Hugging Face : populaires sur six mois, quantification pour {gpu} ({vram} Go). Mis à jour le {date}.", "Seleção do Hugging Face: populares em seis meses, quantização para {gpu} ({vram} GB). Atualizado em {date}.", "来自 Hugging Face 的精选：近半年热门，按 {gpu}（{vram} GB）选择量化。更新于 {date}。"],
  "Обновить": ["Refresh", "Оновити", "Actualizar", "Aktualisieren", "Actualiser", "Atualizar", "刷新"],
  "Установленные": ["Installed", "Встановлені", "Instalados", "Installiert", "Installés", "Instalados", "已安装"],
  "Скачать модель, например qwen3:8b или hf.co/user/repo:Q4_K_M": ["Download a model, e.g. qwen3:8b or hf.co/user/repo:Q4_K_M", "Завантажити модель, наприклад qwen3:8b або hf.co/user/repo:Q4_K_M", "Descargar un modelo, p. ej. qwen3:8b o hf.co/user/repo:Q4_K_M", "Modell laden, z. B. qwen3:8b oder hf.co/user/repo:Q4_K_M", "Télécharger un modèle, ex. qwen3:8b ou hf.co/user/repo:Q4_K_M", "Baixar um modelo, ex.: qwen3:8b ou hf.co/user/repo:Q4_K_M", "下载模型，例如 qwen3:8b 或 hf.co/user/repo:Q4_K_M"],
  "Скачать": ["Download", "Завантажити", "Descargar", "Herunterladen", "Télécharger", "Baixar", "下载"],
  "Обновлять модели автоматически (раз в сутки)": ["Update models automatically (once a day)", "Оновлювати моделі автоматично (раз на добу)", "Actualizar modelos automáticamente (una vez al día)", "Modelle automatisch aktualisieren (einmal täglich)", "Mettre à jour les modèles automatiquement (une fois par jour)", "Atualizar modelos automaticamente (uma vez por dia)", "自动更新模型（每天一次）"],
  "Напоминать о новых моделях без цензуры": ["Remind me about new uncensored models", "Нагадувати про нові моделі без цензури", "Avisarme de nuevos modelos sin censura", "An neue unzensierte Modelle erinnern", "Me signaler les nouveaux modèles non censurés", "Avisar sobre novos modelos sem censura", "提醒我有新的无审查模型"],
  "Удалять модели, которыми не пользовались, дней (0 — никогда)": ["Delete models unused for this many days (0 = never)", "Видаляти моделі, якими не користувалися, днів (0 — ніколи)", "Eliminar modelos sin usar tras estos días (0 = nunca)", "Unbenutzte Modelle löschen nach Tagen (0 = nie)", "Supprimer les modèles inutilisés depuis (jours, 0 = jamais)", "Excluir modelos sem uso após dias (0 = nunca)", "删除闲置超过此天数的模型（0 = 从不）"],
  "Модель по умолчанию никогда не удаляется автоматически. Модели, созданные локально (из своего GGUF), обновлять неоткуда — их Efia пропускает.": ["The default model is never deleted automatically. Models created locally (from your own GGUF) have nowhere to update from, so Efia skips them.", "Модель за замовчуванням ніколи не видаляється автоматично. Моделі, створені локально (зі свого GGUF), нема звідки оновлювати — Efia їх пропускає.", "El modelo predeterminado nunca se elimina automáticamente. Los modelos creados localmente (desde tu propio GGUF) no tienen de dónde actualizarse, así que Efia los omite.", "Das Standardmodell wird nie automatisch gelöscht. Lokal erstellte Modelle (aus eigenem GGUF) haben keine Update-Quelle – Efia überspringt sie.", "Le modèle par défaut n'est jamais supprimé automatiquement. Les modèles créés localement (depuis votre GGUF) n'ont pas de source de mise à jour : Efia les ignore.", "O modelo padrão nunca é excluído automaticamente. Modelos criados localmente (do seu próprio GGUF) não têm de onde atualizar, então o Efia os ignora.", "默认模型永远不会被自动删除。本地创建的模型（来自你自己的 GGUF）无处更新，Efia 会跳过它们。"],
  "Проверить обновления сейчас": ["Check for updates now", "Перевірити оновлення зараз", "Buscar actualizaciones ahora", "Jetzt nach Updates suchen", "Vérifier les mises à jour", "Verificar atualizações agora", "立即检查更新"],
  "Сделать основной": ["Make default", "Зробити основною", "Hacer predeterminado", "Als Standard", "Définir par défaut", "Tornar padrão", "设为默认"],
  "Скачать свежую версию": ["Download the latest version", "Завантажити свіжу версію", "Descargar la última versión", "Neueste Version laden", "Télécharger la dernière version", "Baixar a versão mais recente", "下载最新版本"],
  "Моделей нет — скачайте первую выше.": ["No models yet — download your first one above.", "Моделей немає — завантажте першу вище.", "No hay modelos: descarga el primero arriba.", "Noch keine Modelle – lade oben dein erstes.", "Aucun modèle — téléchargez-en un ci-dessus.", "Nenhum modelo — baixe o primeiro acima.", "还没有模型——请在上方下载第一个。"],
  "Журнал": ["Log", "Журнал", "Registro", "Protokoll", "Journal", "Registro", "日志"],
  "использовалась {ago}": ["used {ago}", "використовувалась {ago}", "usado {ago}", "genutzt {ago}", "utilisé {ago}", "usado {ago}", "上次使用：{ago}"],
  "сегодня": ["today", "сьогодні", "hoy", "heute", "aujourd'hui", "hoje", "今天"],
  "вчера": ["yesterday", "вчора", "ayer", "gestern", "hier", "ontem", "昨天"],
  "{d} дн. назад": ["{d} days ago", "{d} дн. тому", "hace {d} días", "vor {d} Tagen", "il y a {d} jours", "há {d} dias", "{d} 天前"],
  "{x} ГБ": ["{x} GB", "{x} ГБ", "{x} GB", "{x} GB", "{x} Go", "{x} GB", "{x} GB"],
  "{x} МБ": ["{x} MB", "{x} МБ", "{x} MB", "{x} MB", "{x} Mo", "{x} MB", "{x} MB"],
  "в очереди": ["queued", "у черзі", "en cola", "wartet", "en attente", "na fila", "排队中"],
  "загрузка": ["downloading", "завантаження", "descargando", "lädt", "téléchargement", "baixando", "下载中"],
  "загрузка {p}%": ["downloading {p}%", "завантаження {p}%", "descargando {p}%", "lädt {p}%", "téléchargement {p} %", "baixando {p}%", "下载中 {p}%"],
  "обновлена": ["updated", "оновлено", "actualizado", "aktualisiert", "mis à jour", "atualizado", "已更新"],
  "скачана": ["downloaded", "завантажено", "descargado", "geladen", "téléchargé", "baixado", "已下载"],
  "актуальна": ["up to date", "актуальна", "al día", "aktuell", "à jour", "atualizado", "已是最新"],
  "локальная, не обновляется": ["local, not updated", "локальна, не оновлюється", "local, sin actualizaciones", "lokal, kein Update", "local, pas de mise à jour", "local, sem atualização", "本地模型，不更新"],
  "ошибка": ["error", "помилка", "error", "Fehler", "erreur", "erro", "错误"],
  "Ollama недоступна: {e}": ["Ollama is unavailable: {e}", "Ollama недоступна: {e}", "Ollama no disponible: {e}", "Ollama nicht erreichbar: {e}", "Ollama indisponible : {e}", "Ollama indisponível: {e}", "Ollama 不可用：{e}"],
  "Та же модель, что и {name}: второе имя, места на диске не занимает": ["Same model as {name}: a second name, takes no extra disk space", "Та сама модель, що й {name}: друге ім'я, місця на диску не займає", "El mismo modelo que {name}: otro nombre, no ocupa espacio extra", "Dasselbe Modell wie {name}: zweiter Name, kein zusätzlicher Speicher", "Même modèle que {name} : un second nom, sans espace disque en plus", "O mesmo modelo que {name}: outro nome, não ocupa espaço extra", "与 {name} 是同一个模型：只是另一个名字，不占额外磁盘空间"],
  "Основная модель: {name}": ["Default model: {name}", "Основна модель: {name}", "Modelo predeterminado: {name}", "Standardmodell: {name}", "Modèle par défaut : {name}", "Modelo padrão: {name}", "默认模型：{name}"],
  "Удалить {name}?": ["Delete {name}?", "Видалити {name}?", "¿Eliminar {name}?", "{name} löschen?", "Supprimer {name} ?", "Excluir {name}?", "删除 {name}？"],
  "Удалится только это имя — сама модель останется под другим.": ["Only this name goes away — the model stays under its other name.", "Видалиться лише це ім'я — сама модель залишиться під іншим.", "Solo se borra este nombre: el modelo sigue con el otro.", "Nur dieser Name wird entfernt – das Modell bleibt unter dem anderen.", "Seul ce nom disparaît : le modèle reste sous l'autre.", "Só este nome é removido — o modelo continua com o outro.", "只删除这个名字——模型仍以另一个名字保留。"],
  "Файлы модели будут удалены с диска. Скачать её можно будет заново.": ["The model files will be deleted from disk. You can download it again later.", "Файли моделі буде видалено з диска. Завантажити її можна буде знову.", "Los archivos del modelo se borrarán del disco. Podrás volver a descargarlo.", "Die Modelldateien werden von der Festplatte gelöscht. Du kannst es später neu laden.", "Les fichiers du modèle seront supprimés du disque. Vous pourrez le retélécharger.", "Os arquivos do modelo serão apagados do disco. Você pode baixá-lo de novo.", "模型文件将从磁盘删除，之后可以重新下载。"],
  "Модель удалена": ["Model deleted", "Модель видалено", "Modelo eliminado", "Modell gelöscht", "Modèle supprimé", "Modelo excluído", "模型已删除"],
  "Скачиваю {name}…": ["Downloading {name}…", "Завантажую {name}…", "Descargando {name}…", "Lade {name}…", "Téléchargement de {name}…", "Baixando {name}…", "正在下载 {name}…"],
  "Проверяю обновления…": ["Checking for updates…", "Перевіряю оновлення…", "Buscando actualizaciones…", "Suche nach Updates…", "Recherche de mises à jour…", "Verificando atualizações…", "正在检查更新…"],
  "Скачиваю — это может занять время": ["Downloading — this may take a while", "Завантажую — це може зайняти час", "Descargando: puede tardar un rato", "Lade herunter – das kann dauern", "Téléchargement — cela peut prendre du temps", "Baixando — pode demorar", "正在下载——可能需要一些时间"],
  "влезет в видеокарту": ["fits in your GPU", "влізе у відеокарту", "cabe en tu GPU", "passt in die Grafikkarte", "tient dans la carte graphique", "cabe na GPU", "可完全放入显卡"],
  "часть на процессоре, но быстро (MoE)": ["partly on CPU, but fast (MoE)", "частина на процесорі, але швидко (MoE)", "en parte en CPU, pero rápido (MoE)", "teils auf der CPU, aber schnell (MoE)", "en partie sur le CPU, mais rapide (MoE)", "parte na CPU, mas rápido (MoE)", "部分在 CPU 上运行，但很快（MoE）"],
  "частично на процессоре — медленнее": ["partly on CPU — slower", "частково на процесорі — повільніше", "en parte en CPU: más lento", "teils auf der CPU – langsamer", "en partie sur le CPU — plus lent", "parte na CPU — mais lento", "部分在 CPU 上运行——较慢"],
  "Ищу свежие модели…": ["Looking for fresh models…", "Шукаю свіжі моделі…", "Buscando modelos nuevos…", "Suche neue Modelle…", "Recherche de nouveaux modèles…", "Procurando modelos novos…", "正在查找新模型…"],
  "Загружаю подборку…": ["Loading the picks…", "Завантажую добірку…", "Cargando la selección…", "Lade die Auswahl…", "Chargement de la sélection…", "Carregando a seleção…", "正在加载精选…"],
  "установлена": ["installed", "встановлена", "instalado", "installiert", "installé", "instalado", "已安装"],
  "новая": ["new", "нова", "nuevo", "neu", "nouveau", "novo", "新"],
  "Не удалось связаться с Hugging Face: {e}": ["Couldn't reach Hugging Face: {e}", "Не вдалося зв'язатися з Hugging Face: {e}", "No se pudo conectar con Hugging Face: {e}", "Hugging Face nicht erreichbar: {e}", "Impossible de joindre Hugging Face : {e}", "Não foi possível acessar o Hugging Face: {e}", "无法连接 Hugging Face：{e}"],
  "Подходящих моделей не нашлось.": ["No suitable models found.", "Відповідних моделей не знайшлося.", "No se encontraron modelos adecuados.", "Keine passenden Modelle gefunden.", "Aucun modèle adapté trouvé.", "Nenhum modelo adequado encontrado.", "没有找到合适的模型。"],
  "Новые модели без цензуры": ["New uncensored models", "Нові моделі без цензури", "Nuevos modelos sin censura", "Neue unzensierte Modelle", "Nouveaux modèles non censurés", "Novos modelos sem censura", "新的无审查模型"],
  "Посмотреть": ["View", "Переглянути", "Ver", "Ansehen", "Voir", "Ver", "查看"],
  "Скрыть": ["Hide", "Сховати", "Ocultar", "Ausblenden", "Masquer", "Ocultar", "隐藏"],
  // ---- settings: tools, MCP
  "Рабочая папка для файлов и команд": ["Working folder for files and commands", "Робоча тека для файлів і команд", "Carpeta de trabajo para archivos y comandos", "Arbeitsordner für Dateien und Befehle", "Dossier de travail pour fichiers et commandes", "Pasta de trabalho para arquivos e comandos", "文件和命令的工作文件夹"],
  "Разрешить файлы вне рабочей папки": ["Allow files outside the working folder", "Дозволити файли поза робочою текою", "Permitir archivos fuera de la carpeta de trabajo", "Dateien außerhalb des Arbeitsordners erlauben", "Autoriser les fichiers hors du dossier de travail", "Permitir arquivos fora da pasta de trabalho", "允许访问工作文件夹之外的文件"],
  "SearXNG URL (необязательно, вместо DuckDuckGo)": ["SearXNG URL (optional, instead of DuckDuckGo)", "SearXNG URL (необов'язково, замість DuckDuckGo)", "URL de SearXNG (opcional, en lugar de DuckDuckGo)", "SearXNG-URL (optional, statt DuckDuckGo)", "URL SearXNG (facultatif, à la place de DuckDuckGo)", "URL do SearXNG (opcional, em vez do DuckDuckGo)", "SearXNG 地址（可选，替代 DuckDuckGo）"],
  "⚠ run_command даёт модели выполнять любые команды на компьютере. Включайте осознанно.": ["⚠ run_command lets the model run any command on your computer. Turn it on deliberately.", "⚠ run_command дає моделі виконувати будь-які команди на комп'ютері. Вмикайте свідомо.", "⚠ run_command permite al modelo ejecutar cualquier comando en tu equipo. Actívalo con cuidado.", "⚠ run_command erlaubt dem Modell, beliebige Befehle auf dem Computer auszuführen. Bewusst einschalten.", "⚠ run_command permet au modèle d'exécuter n'importe quelle commande sur l'ordinateur. À activer en connaissance de cause.", "⚠ run_command permite que o modelo execute qualquer comando no computador. Ative com cuidado.", "⚠ run_command 允许模型在电脑上执行任意命令，请谨慎开启。"],
  "Формат как у Claude Desktop. Файл:": ["Same format as Claude Desktop. File:", "Формат як у Claude Desktop. Файл:", "Mismo formato que Claude Desktop. Archivo:", "Gleiches Format wie Claude Desktop. Datei:", "Même format que Claude Desktop. Fichier :", "Mesmo formato do Claude Desktop. Arquivo:", "格式与 Claude Desktop 相同。文件："],
  "Сохранить и перезапустить": ["Save and restart", "Зберегти й перезапустити", "Guardar y reiniciar", "Speichern und neu starten", "Enregistrer et redémarrer", "Salvar e reiniciar", "保存并重启"],
  "Серверов нет. Пример:": ["No servers. Example:", "Серверів немає. Приклад:", "No hay servidores. Ejemplo:", "Keine Server. Beispiel:", "Aucun serveur. Exemple :", "Nenhum servidor. Exemplo:", "没有服务器。示例："],
  "Невалидный JSON: {e}": ["Invalid JSON: {e}", "Невалідний JSON: {e}", "JSON no válido: {e}", "Ungültiges JSON: {e}", "JSON invalide : {e}", "JSON inválido: {e}", "无效的 JSON：{e}"],
  "Подключаюсь…": ["Connecting…", "Підключаюся…", "Conectando…", "Verbinde…", "Connexion…", "Conectando…", "正在连接…"],
  // ---- settings: skills
  "Инструкции для типовых задач, как в Claude. Модель сама подключает подходящий скилл, а вы можете вызвать любой через": ["Instructions for common tasks, like in Claude. The model picks a fitting skill itself, and you can call any of them with", "Інструкції для типових завдань, як у Claude. Модель сама підключає потрібний скіл, а ви можете викликати будь-який через", "Instrucciones para tareas habituales, como en Claude. El modelo elige el skill adecuado, y tú puedes llamar cualquiera con", "Anleitungen für typische Aufgaben, wie in Claude. Das Modell wählt den passenden Skill selbst, und du kannst jeden aufrufen mit", "Des instructions pour les tâches courantes, comme dans Claude. Le modèle choisit le bon skill, et vous pouvez en appeler un avec", "Instruções para tarefas comuns, como no Claude. O modelo escolhe o skill certo, e você pode chamar qualquer um com", "常见任务的说明，和 Claude 一样。模型会自动选用合适的技能，你也可以用"],
  "в поле ввода. Формат совместим со скиллами Claude (папка с": ["in the message box. The format is compatible with Claude skills (a folder with", "у полі введення. Формат сумісний зі скілами Claude (тека з", "en el cuadro de texto. El formato es compatible con los skills de Claude (una carpeta con", "im Eingabefeld. Das Format ist mit Claude-Skills kompatibel (ein Ordner mit", "dans la zone de saisie. Le format est compatible avec les skills de Claude (un dossier avec", "na caixa de mensagem. O formato é compatível com os skills do Claude (uma pasta com", "在输入框中调用。格式与 Claude 技能兼容（包含"],
  "Импорт…": ["Import…", "Імпорт…", "Importar…", "Importieren…", "Importer…", "Importar…", "导入…"],
  "Создать": ["Create", "Створити", "Crear", "Erstellen", "Créer", "Criar", "新建"],
  "Имя": ["Name", "Ім'я", "Nombre", "Name", "Nom", "Nome", "名称"],
  "например, code-review": ["e.g. code-review", "наприклад, code-review", "p. ej., code-review", "z. B. code-review", "ex. code-review", "ex.: code-review", "例如 code-review"],
  "Когда использовать": ["When to use", "Коли використовувати", "Cuándo usarlo", "Wann verwenden", "Quand l'utiliser", "Quando usar", "何时使用"],
  "Описание: модель по нему решает, подключать ли скилл": ["Description: the model uses it to decide whether to load the skill", "Опис: модель за ним вирішує, чи підключати скіл", "Descripción: el modelo la usa para decidir si carga el skill", "Beschreibung: Daran entscheidet das Modell, ob es den Skill lädt", "Description : le modèle s'en sert pour décider de charger le skill", "Descrição: o modelo usa para decidir se carrega o skill", "描述：模型据此决定是否加载该技能"],
  "Инструкции (Markdown)": ["Instructions (Markdown)", "Інструкції (Markdown)", "Instrucciones (Markdown)", "Anleitung (Markdown)", "Instructions (Markdown)", "Instruções (Markdown)", "说明（Markdown）"],
  "Сохранить скилл": ["Save skill", "Зберегти скіл", "Guardar skill", "Skill speichern", "Enregistrer le skill", "Salvar skill", "保存技能"],
  "Папка скиллов:": ["Skills folder:", "Тека скілів:", "Carpeta de skills:", "Skill-Ordner:", "Dossier des skills :", "Pasta de skills:", "技能文件夹："],
  "без описания": ["no description", "без опису", "sin descripción", "ohne Beschreibung", "sans description", "sem descrição", "无描述"],
  "файлов: {n}": ["files: {n}", "файлів: {n}", "archivos: {n}", "Dateien: {n}", "fichiers : {n}", "arquivos: {n}", "文件：{n}"],
  "Изменить": ["Edit", "Змінити", "Editar", "Bearbeiten", "Modifier", "Editar", "编辑"],
  "Включён": ["On", "Увімкнено", "Activado", "An", "Activé", "Ativado", "已启用"],
  "Выключен": ["Off", "Вимкнено", "Desactivado", "Aus", "Désactivé", "Desativado", "已停用"],
  "Скиллов пока нет — создайте или импортируйте .zip со скиллом Claude.": ["No skills yet — create one or import a .zip with a Claude skill.", "Скілів поки немає — створіть або імпортуйте .zip зі скілом Claude.", "Aún no hay skills: crea uno o importa un .zip con un skill de Claude.", "Noch keine Skills – erstelle einen oder importiere ein .zip mit einem Claude-Skill.", "Pas encore de skills — créez-en un ou importez un .zip de skill Claude.", "Ainda não há skills — crie um ou importe um .zip com um skill do Claude.", "还没有技能——新建一个，或导入包含 Claude 技能的 .zip。"],
  "Скилл сохранён": ["Skill saved", "Скіл збережено", "Skill guardado", "Skill gespeichert", "Skill enregistré", "Skill salvo", "技能已保存"],
  "Удалить скилл {name}?": ["Delete skill {name}?", "Видалити скіл {name}?", "¿Eliminar el skill {name}?", "Skill {name} löschen?", "Supprimer le skill {name} ?", "Excluir o skill {name}?", "删除技能 {name}？"],
  "Папка скилла будет удалена с диска.": ["The skill folder will be deleted from disk.", "Теку скіла буде видалено з диска.", "La carpeta del skill se borrará del disco.", "Der Skill-Ordner wird von der Festplatte gelöscht.", "Le dossier du skill sera supprimé du disque.", "A pasta do skill será apagada do disco.", "技能文件夹将从磁盘删除。"],
  "Скилл удалён": ["Skill deleted", "Скіл видалено", "Skill eliminado", "Skill gelöscht", "Skill supprimé", "Skill excluído", "技能已删除"],
  "Импортировано: {names}": ["Imported: {names}", "Імпортовано: {names}", "Importado: {names}", "Importiert: {names}", "Importé : {names}", "Importado: {names}", "已导入：{names}"],
  "Ничего не найдено": ["Nothing found", "Нічого не знайдено", "No se encontró nada", "Nichts gefunden", "Aucun résultat", "Nada encontrado", "未找到"],
  "Скиллов нет — добавьте в Настройки → Скиллы": ["No skills — add some in Settings → Skills", "Скілів немає — додайте в Налаштування → Скіли", "No hay skills: añádelos en Ajustes → Skills", "Keine Skills – füge welche in Einstellungen → Skills hinzu", "Aucun skill — ajoutez-en dans Paramètres → Skills", "Nenhum skill — adicione em Configurações → Skills", "没有技能——请在 设置 → 技能 中添加"],
  // ---- proxy
  "Анонимность": ["Anonymity", "Анонімність", "Anonimato", "Anonymität", "Anonymat", "Anonimato", "匿名"],
  "прокси": ["proxy", "проксі", "proxy", "Proxy", "proxy", "proxy", "代理"],
  "Прокси": ["Proxy", "Проксі", "Proxy", "Proxy", "Proxy", "Proxy", "代理"],
  "Поиск, открытие сайтов и подборка моделей пойдут через прокси: сайты и поисковики увидят его IP, а не ваш. Если прокси не отвечает, запрос не уйдёт напрямую. Самый анонимный вариант — Tor: запустите Tor Browser и нажмите «Tor Browser».": ["Search, opening sites and the model picks go through the proxy: sites and search engines see its IP, not yours. If the proxy is down, nothing is sent directly. The most anonymous option is Tor: start Tor Browser and click “Tor Browser”.", "Пошук, відкриття сайтів і добірка моделей підуть через проксі: сайти й пошуковики побачать його IP, а не ваш. Якщо проксі не відповідає, запит не піде напряму. Найанонімніший варіант — Tor: запустіть Tor Browser і натисніть «Tor Browser».", "La búsqueda, la apertura de sitios y la selección de modelos irán por el proxy: los sitios verán su IP, no la tuya. Si el proxy no responde, nada se envía directamente. Lo más anónimo es Tor: abre Tor Browser y pulsa «Tor Browser».", "Suche, Seitenaufrufe und Modellauswahl laufen über den Proxy: Seiten sehen seine IP, nicht deine. Ist der Proxy aus, wird nichts direkt gesendet. Am anonymsten ist Tor: Tor Browser starten und „Tor Browser“ klicken.", "La recherche, l'ouverture des sites et la sélection de modèles passent par le proxy : les sites voient son IP, pas la vôtre. Si le proxy ne répond pas, rien n'est envoyé directement. Le plus anonyme : Tor — lancez Tor Browser et cliquez sur « Tor Browser ».", "A pesquisa, a abertura de sites e a seleção de modelos passam pelo proxy: os sites veem o IP dele, não o seu. Se o proxy cair, nada é enviado diretamente. O mais anônimo é o Tor: abra o Tor Browser e clique em “Tor Browser”.", "搜索、打开网页和模型精选都将通过代理：网站和搜索引擎看到的是代理的 IP，而不是你的。代理不可用时，请求不会直接发出。最匿名的方式是 Tor：启动 Tor Browser 并点击“Tor Browser”。"],
  "Проверить": ["Check", "Перевірити", "Comprobar", "Prüfen", "Vérifier", "Verificar", "检查"],
  "Проверяю…": ["Checking…", "Перевіряю…", "Comprobando…", "Prüfe…", "Vérification…", "Verificando…", "检查中…"],
  "Прокси не отвечает: {e}": ["Proxy not responding: {e}", "Проксі не відповідає: {e}", "El proxy no responde: {e}", "Proxy antwortet nicht: {e}", "Le proxy ne répond pas : {e}", "O proxy não responde: {e}", "代理无响应：{e}"],
  "Сайты видят IP: {ip}": ["Sites see IP: {ip}", "Сайти бачать IP: {ip}", "Los sitios ven la IP: {ip}", "Seiten sehen IP: {ip}", "Les sites voient l'IP : {ip}", "Os sites veem o IP: {ip}", "网站看到的 IP：{ip}"],
  "Без прокси сайты видят ваш IP: {ip}": ["Without a proxy, sites see your IP: {ip}", "Без проксі сайти бачать ваш IP: {ip}", "Sin proxy, los sitios ven tu IP: {ip}", "Ohne Proxy sehen Seiten deine IP: {ip}", "Sans proxy, les sites voient votre IP : {ip}", "Sem proxy, os sites veem seu IP: {ip}", "未使用代理，网站看到你的 IP：{ip}"],
  "через Tor ✓": ["via Tor ✓", "через Tor ✓", "vía Tor ✓", "über Tor ✓", "via Tor ✓", "via Tor ✓", "经由 Tor ✓"],
  "Остановить (Esc)": ["Stop (Esc)", "Зупинити (Esc)", "Detener (Esc)", "Stoppen (Esc)", "Arrêter (Échap)", "Parar (Esc)", "停止 (Esc)"],
  "Скопировано ✓": ["Copied ✓", "Скопійовано ✓", "Copiado ✓", "Kopiert ✓", "Copié ✓", "Copiado ✓", "已复制 ✓"],
  "Не удалось скопировать": ["Couldn't copy", "Не вдалося скопіювати", "No se pudo copiar", "Kopieren fehlgeschlagen", "Copie impossible", "Não foi possível copiar", "复制失败"],
  "скопировано": ["copied", "скопійовано", "copiado", "kopiert", "copié", "copiado", "已复制"],
  "Поиск, открытие сайтов и подборка моделей пойдут через прокси: сайты и поисковики увидят его IP, а не ваш. Если прокси не отвечает, запрос не уйдёт напрямую. Самый простой анонимный вариант — «Встроенный Tor»: Efia один раз скачает официальный Tor с torproject.org и будет запускать его сам, а если Tor заблокирован провайдером — подключится через мосты.": ["Search, opening sites and model suggestions will go through the proxy: sites and search engines see its IP, not yours. If the proxy is down, nothing is sent directly. The easiest anonymous option is “Built-in Tor”: Efia downloads the official Tor from torproject.org once and runs it itself; if your provider blocks Tor, it connects through bridges.", "Пошук, відкриття сайтів і добірка моделей йтимуть через проксі: сайти й пошуковики бачать його IP, а не ваш. Якщо проксі не відповідає, запит не піде напряму. Найпростіший анонімний варіант — «Вбудований Tor»: Efia один раз завантажить офіційний Tor з torproject.org і запускатиме його сам, а якщо Tor заблоковано провайдером — підключиться через мости.", "La búsqueda, la apertura de sitios y las sugerencias de modelos irán por el proxy: los sitios ven su IP, no la tuya. Si el proxy no responde, nada se envía directamente. La opción anónima más sencilla es «Tor integrado»: Efia descarga una vez el Tor oficial de torproject.org y lo ejecuta; si tu proveedor bloquea Tor, se conecta mediante puentes.", "Suche, Seitenaufrufe und Modellvorschläge laufen über den Proxy: Websites sehen seine IP, nicht deine. Ist der Proxy nicht erreichbar, wird nichts direkt gesendet. Am einfachsten anonym: „Integriertes Tor“ – Efia lädt einmalig das offizielle Tor von torproject.org und startet es selbst; blockiert dein Anbieter Tor, verbindet es sich über Bridges.", "La recherche, l’ouverture de sites et les suggestions de modèles passeront par le proxy : les sites voient son IP, pas la vôtre. Si le proxy ne répond pas, rien n’est envoyé directement. L’option anonyme la plus simple : « Tor intégré » — Efia télécharge une fois le Tor officiel depuis torproject.org et le lance lui-même ; si votre FAI bloque Tor, il passe par des ponts.", "Pesquisa, abertura de sites e sugestões de modelos passarão pelo proxy: os sites veem o IP dele, não o seu. Se o proxy não responder, nada é enviado diretamente. A opção anônima mais simples é «Tor integrado»: o Efia baixa uma vez o Tor oficial de torproject.org e o executa; se o provedor bloquear o Tor, conecta por pontes.", "搜索、打开网站和模型推荐将通过代理：网站看到的是代理的 IP，而不是你的。代理不可用时不会直接发送请求。最简单的匿名方式是“内置 Tor”：Efia 会从 torproject.org 下载一次官方 Tor 并自行运行；如果运营商封锁 Tor，则通过网桥连接。"],
  "Встроенный Tor": ["Built-in Tor", "Вбудований Tor", "Tor integrado", "Integriertes Tor", "Tor intégré", "Tor integrado", "内置 Tor"],
  "Без прокси": ["No proxy", "Без проксі", "Sin proxy", "Kein Proxy", "Sans proxy", "Sem proxy", "不使用代理"],
  "Tor выключен — сохраните настройки, чтобы запустить": ["Tor is off — save settings to start it", "Tor вимкнено — збережіть налаштування, щоб запустити", "Tor está apagado: guarda la configuración para iniciarlo", "Tor ist aus – Einstellungen speichern, um es zu starten", "Tor est arrêté — enregistrez les réglages pour le lancer", "Tor desligado — salve as configurações para iniciar", "Tor 未运行——保存设置以启动"],
  "Скачиваю Tor… {p}%": ["Downloading Tor… {p}%", "Завантажую Tor… {p}%", "Descargando Tor… {p}%", "Lade Tor herunter… {p}%", "Téléchargement de Tor… {p} %", "Baixando Tor… {p}%", "正在下载 Tor… {p}%"],
  "Скачиваю Tor с torproject.org… {p}%": ["Downloading Tor from torproject.org… {p}%", "Завантажую Tor з torproject.org… {p}%", "Descargando Tor de torproject.org… {p}%", "Lade Tor von torproject.org… {p}%", "Téléchargement de Tor depuis torproject.org… {p} %", "Baixando Tor de torproject.org… {p}%", "正在从 torproject.org 下载 Tor… {p}%"],
  "Подключаюсь к Tor… {p}%": ["Connecting to Tor… {p}%", "Підключаюся до Tor… {p}%", "Conectando a Tor… {p}%", "Verbinde mit Tor… {p}%", "Connexion à Tor… {p} %", "Conectando ao Tor… {p}%", "正在连接 Tor… {p}%"],
  "Tor заблокирован, пробую мосты obfs4… {p}%": ["Tor is blocked, trying obfs4 bridges… {p}%", "Tor заблоковано, пробую мости obfs4… {p}%", "Tor bloqueado, probando puentes obfs4… {p}%", "Tor blockiert, versuche obfs4-Bridges… {p}%", "Tor bloqué, essai des ponts obfs4… {p} %", "Tor bloqueado, tentando pontes obfs4… {p}%", "Tor 被封锁，正在尝试 obfs4 网桥… {p}%"],
  "Пробую мосты snowflake… {p}%": ["Trying snowflake bridges… {p}%", "Пробую мости snowflake… {p}%", "Probando puentes snowflake… {p}%", "Versuche Snowflake-Bridges… {p}%", "Essai des ponts snowflake… {p} %", "Tentando pontes snowflake… {p}%", "正在尝试 snowflake 网桥… {p}%"],
  "Tor подключён ✓": ["Tor connected ✓", "Tor підключено ✓", "Tor conectado ✓", "Tor verbunden ✓", "Tor connecté ✓", "Tor conectado ✓", "Tor 已连接 ✓"],
  "Tor подключён (мосты {b}) ✓": ["Tor connected ({b} bridges) ✓", "Tor підключено (мости {b}) ✓", "Tor conectado (puentes {b}) ✓", "Tor verbunden ({b}-Bridges) ✓", "Tor connecté (ponts {b}) ✓", "Tor conectado (pontes {b}) ✓", "Tor 已连接（{b} 网桥）✓"],
  "Не удалось подключиться к Tor ни напрямую, ни через мосты.": ["Couldn't connect to Tor, neither directly nor through bridges.", "Не вдалося підключитися до Tor ні напряму, ні через мости.", "No se pudo conectar a Tor ni directamente ni por puentes.", "Keine Verbindung zu Tor – weder direkt noch über Bridges.", "Connexion à Tor impossible, ni directe ni par ponts.", "Não foi possível conectar ao Tor, nem diretamente nem por pontes.", "无法连接 Tor（直连和网桥均失败）。"],
  "{u}/{t} ГБ": ["{u}/{t} GB", "{u}/{t} ГБ", "{u}/{t} GB", "{u}/{t} GB", "{u}/{t} Go", "{u}/{t} GB", "{u}/{t} GB"],
  "Оперативная память: {u} из {t} ГБ": ["RAM: {u} of {t} GB", "Оперативна пам’ять: {u} з {t} ГБ", "RAM: {u} de {t} GB", "Arbeitsspeicher: {u} von {t} GB", "Mémoire vive : {u} sur {t} Go", "RAM: {u} de {t} GB", "内存：{u} / {t} GB"],
  "Видеопамять: {u} из {t} ГБ": ["VRAM: {u} of {t} GB", "Відеопам’ять: {u} з {t} ГБ", "VRAM: {u} de {t} GB", "Grafikspeicher: {u} von {t} GB", "Mémoire vidéo : {u} sur {t} Go", "VRAM: {u} de {t} GB", "显存：{u} / {t} GB"],
  "загрузка GPU {p}%": ["GPU load {p}%", "завантаження GPU {p}%", "uso de GPU {p}%", "GPU-Last {p}%", "charge GPU {p} %", "uso da GPU {p}%", "GPU 负载 {p}%"],
  "Загружено:": ["Loaded:", "Завантажено:", "Cargado:", "Geladen:", "Chargé :", "Carregado:", "已加载："],
  "Модели сейчас не загружены": ["No models loaded right now", "Моделі зараз не завантажені", "No hay modelos cargados ahora", "Gerade sind keine Modelle geladen", "Aucun modèle chargé pour l’instant", "Nenhum modelo carregado agora", "当前未加载模型"],
  "{m}: {s} ГБ, в видеопамяти {v} ГБ — часть в RAM, медленнее": ["{m}: {s} GB, {v} GB in VRAM — part in RAM, slower", "{m}: {s} ГБ, у відеопам’яті {v} ГБ — частина в RAM, повільніше", "{m}: {s} GB, {v} GB en VRAM: parte en RAM, más lento", "{m}: {s} GB, {v} GB im VRAM – Teil im RAM, langsamer", "{m} : {s} Go, {v} Go en VRAM — une partie en RAM, plus lent", "{m}: {s} GB, {v} GB na VRAM — parte na RAM, mais lento", "{m}：{s} GB，显存中 {v} GB——部分在内存中，较慢"],
  "{m}: {s} ГБ, целиком в видеопамяти": ["{m}: {s} GB, fully in VRAM", "{m}: {s} ГБ, повністю у відеопам’яті", "{m}: {s} GB, todo en VRAM", "{m}: {s} GB, komplett im VRAM", "{m} : {s} Go, entièrement en VRAM", "{m}: {s} GB, totalmente na VRAM", "{m}：{s} GB，全部在显存中"],
  "Ollama: {x} ГБ": ["Ollama: {x} GB", "Ollama: {x} ГБ", "Ollama: {x} GB", "Ollama: {x} GB", "Ollama : {x} Go", "Ollama: {x} GB", "Ollama：{x} GB"],
  "Другие программы и Windows: {x} ГБ": ["Other apps and Windows: {x} GB", "Інші програми та Windows: {x} ГБ", "Otras apps y Windows: {x} GB", "Andere Programme und Windows: {x} GB", "Autres programmes et Windows : {x} Go", "Outros programas e Windows: {x} GB", "其他程序和 Windows：{x} GB"],
  "Поиск по чатам": ["Search chats", "Пошук у чатах", "Buscar en chats", "Chats durchsuchen", "Rechercher dans les chats", "Pesquisar chats", "搜索聊天"],
  "Поиск по чатам (Ctrl+K)": ["Search chats (Ctrl+K)", "Пошук у чатах (Ctrl+K)", "Buscar en chats (Ctrl+K)", "Chats durchsuchen (Strg+K)", "Rechercher dans les chats (Ctrl+K)", "Pesquisar chats (Ctrl+K)", "搜索聊天 (Ctrl+K)"],
  "Новый чат (Ctrl+N)": ["New chat (Ctrl+N)", "Новий чат (Ctrl+N)", "Nuevo chat (Ctrl+N)", "Neuer Chat (Strg+N)", "Nouveau chat (Ctrl+N)", "Novo chat (Ctrl+N)", "新建聊天 (Ctrl+N)"],
  "Экспорт в Markdown": ["Export to Markdown", "Експорт у Markdown", "Exportar a Markdown", "Als Markdown exportieren", "Exporter en Markdown", "Exportar para Markdown", "导出为 Markdown"],
  "Найдено: {n}": ["Found: {n}", "Знайдено: {n}", "Encontrados: {n}", "Gefunden: {n}", "Trouvés : {n}", "Encontrados: {n}", "找到：{n}"],
  "Ничего не нашлось": ["Nothing found", "Нічого не знайдено", "No se encontró nada", "Nichts gefunden", "Aucun résultat", "Nada encontrado", "未找到"],
  "Сохранено в «Загрузки»: {f}": ["Saved to Downloads: {f}", "Збережено в «Завантаження»: {f}", "Guardado en Descargas: {f}", "In „Downloads“ gespeichert: {f}", "Enregistré dans Téléchargements : {f}", "Salvo em Downloads: {f}", "已保存到“下载”：{f}"],
  "{n} ток/с": ["{n} tok/s", "{n} ток/с", "{n} tok/s", "{n} Tok/s", "{n} jet/s", "{n} tok/s", "{n} 词元/秒"],
  "Не удалось обновить: {e}": ["Couldn't refresh: {e}", "Не вдалося оновити: {e}", "No se pudo actualizar: {e}", "Aktualisierung fehlgeschlagen: {e}", "Échec de l’actualisation : {e}", "Não foi possível atualizar: {e}", "刷新失败：{e}"],
  "Вниз": ["Scroll down", "Вниз", "Abajo", "Nach unten", "En bas", "Para baixo", "到底部"],
  "Картинки": ["Images", "Картинки", "Imágenes", "Bilder", "Images", "Imagens", "图片"],
  "Картинка": ["Image", "Картинка", "Imagen", "Bild", "Image", "Imagem", "图片"],
  "Видео": ["Video", "Відео", "Vídeo", "Video", "Vidéo", "Vídeo", "视频"],
  "Картинки и видео": ["Images and video", "Картинки та відео", "Imágenes y vídeo", "Bilder und Video", "Images et vidéo", "Imagens e vídeo", "图片和视频"],
  "Создание картинок": ["Creating images", "Створення картинок", "Crear imágenes", "Bilder erstellen", "Création d'images", "Criar imagens", "生成图片"],
  "Создание видео": ["Creating video", "Створення відео", "Crear vídeo", "Videos erstellen", "Création de vidéos", "Criar vídeo", "生成视频"],
  "Нарисуй уютную кофейню дождливым вечером, тёплый свет из окон": ["Draw a cozy coffee shop on a rainy evening, warm light in the windows", "Намалюй затишну кав'ярню дощового вечора, тепле світло з вікон", "Dibuja una cafetería acogedora en una tarde lluviosa, luz cálida en las ventanas", "Zeichne ein gemütliches Café an einem Regenabend, warmes Licht in den Fenstern", "Dessine un café chaleureux un soir de pluie, lumière chaude aux fenêtres", "Desenhe um café aconchegante em uma noite chuvosa, luz quente nas janelas", "画一家雨夜里温馨的咖啡馆，窗户透出暖光"],
  "Рисует": ["Drawing", "Малює", "Dibujando", "Zeichnet", "Dessine", "Desenhando", "正在绘制"],
  "Создаёт видео": ["Making a video", "Створює відео", "Creando vídeo", "Erstellt Video", "Crée une vidéo", "Criando vídeo", "正在生成视频"],
  "освобождает память": ["freeing memory", "звільняє пам'ять", "liberando memoria", "gibt Speicher frei", "libère la mémoire", "liberando memória", "正在释放内存"],
  "готовит модель": ["preparing the model", "готує модель", "preparando el modelo", "bereitet das Modell vor", "prépare le modèle", "preparando o modelo", "正在准备模型"],
  "сохраняет результат": ["saving the result", "зберігає результат", "guardando el resultado", "speichert das Ergebnis", "enregistre le résultat", "salvando o resultado", "正在保存结果"],
  "Открыть крупно": ["View larger", "Відкрити великим", "Ver en grande", "Groß anzeigen", "Agrandir l'image", "Ver maior", "查看大图"],
  "Ещё вариант": ["Another one", "Ще варіант", "Otra versión", "Noch eine Variante", "Une autre", "Outra versão", "再来一张"],
  "Оживить": ["Animate", "Оживити", "Animar", "Animieren", "Animer", "Animar", "让它动起来"],
  "Файл удалён": ["File deleted", "Файл видалено", "Archivo eliminado", "Datei gelöscht", "Fichier supprimé", "Arquivo excluído", "文件已删除"],
  "Дождитесь конца ответа": ["Wait for the answer to finish", "Дочекайтеся кінця відповіді", "Espera a que termine la respuesta", "Warten Sie, bis die Antwort fertig ist", "Attendez la fin de la réponse", "Aguarde o fim da resposta", "请等待回答结束"],
  "рисует по описанию": ["draws from a description", "малює за описом", "dibuja a partir de una descripción", "zeichnet nach Beschreibung", "dessine d'après une description", "desenha a partir de uma descrição", "根据描述绘制"],
  "короткие ролики до 5 секунд без звука, оживляет картинки": ["short clips up to 5 seconds without sound, animates images", "короткі ролики до 5 секунд без звуку, оживляє картинки", "clips de hasta 5 segundos sin sonido, anima imágenes", "kurze Clips bis 5 Sekunden ohne Ton, animiert Bilder", "clips de 5 secondes maximum sans son, anime les images", "clipes de até 5 segundos sem som, anima imagens", "最长 5 秒的无声短片，可让图片动起来"],
  "на этом компьютере не поддерживается": ["not supported on this computer", "на цьому комп'ютері не підтримується", "no compatible con este equipo", "auf diesem Computer nicht unterstützt", "non pris en charge sur cet ordinateur", "não suportado neste computador", "此电脑不支持"],
  "установлено": ["installed", "встановлено", "instalado", "installiert", "installé", "instalado", "已安装"],
  "проверяю файлы": ["checking files", "перевіряю файли", "comprobando archivos", "prüfe Dateien", "vérification des fichiers", "verificando arquivos", "正在检查文件"],
  "модель {n}, скачивается один раз": ["model {n}, downloaded once", "модель {n}, завантажується один раз", "modelo {n}, se descarga una sola vez", "Modell {n}, wird nur einmal geladen", "modèle {n}, téléchargé une seule fois", "modelo {n}, baixado uma única vez", "模型 {n}，只需下载一次"],
  "Повторить запрос": ["Repeat the request", "Повторити запит", "Repetir la petición", "Anfrage wiederholen", "Relancer la demande", "Repetir o pedido", "重新发送请求"],
  "{p}: готово, можно пользоваться": ["{p}: ready to use", "{p}: готово, можна користуватися", "{p}: listo para usar", "{p}: einsatzbereit", "{p} : prêt à l'emploi", "{p}: pronto para usar", "{p}：已可使用"],
  "Удалить: {p}?": ["Delete: {p}?", "Видалити: {p}?", "¿Eliminar: {p}?", "Löschen: {p}?", "Supprimer : {p} ?", "Excluir: {p}?", "删除：{p}？"],
  "Осталось подготовить": ["Almost ready", "Залишилося підготувати", "Falta preparar", "Noch einzurichten", "Il reste à préparer", "Falta preparar", "还需准备"],
  "Модель для чата": ["Chat model", "Модель для чату", "Modelo para el chat", "Chat-Modell", "Modèle de discussion", "Modelo de chat", "聊天模型"],
  "установлена и работает": ["installed and running", "встановлена й працює", "instalado y en marcha", "installiert und läuft", "installé et lancé", "instalado e em execução", "已安装并正在运行"],
  "устанавливаю": ["installing", "встановлюю", "instalando", "wird installiert", "installation", "instalando", "正在安装"],
  "запускаю": ["starting", "запускаю", "iniciando", "wird gestartet", "démarrage", "iniciando", "正在启动"],
  "установлена, но не запущена": ["installed but not running", "встановлена, але не запущена", "instalado, pero no iniciado", "installiert, läuft aber nicht", "installé mais pas lancé", "instalado, mas não iniciado", "已安装但未运行"],
  "бесплатная программа, которая запускает модели на вашем компьютере": ["a free program that runs models on your computer", "безкоштовна програма, яка запускає моделі на вашому комп'ютері", "un programa gratuito que ejecuta los modelos en tu equipo", "ein kostenloses Programm, das Modelle auf Ihrem Computer ausführt", "un programme gratuit qui exécute les modèles sur votre ordinateur", "um programa gratuito que executa os modelos no seu computador", "在您的电脑上运行模型的免费程序"],
  "Запустить": ["Start", "Запустити", "Iniciar", "Starten", "Lancer", "Iniciar", "启动"],
  "Установить": ["Install", "Встановити", "Instalar", "Installieren", "Installer", "Instalar", "安装"],
  "Другая": ["Another", "Інша", "Otro", "Anderes", "Un autre", "Outro", "其他"],
  "выберите в настройках": ["choose in settings", "виберіть у налаштуваннях", "elígelo en los ajustes", "in den Einstellungen wählen", "à choisir dans les paramètres", "escolha nas configurações", "请在设置中选择"],
  "после установки Ollama": ["after Ollama is installed", "після встановлення Ollama", "después de instalar Ollama", "nach der Installation von Ollama", "après l'installation d'Ollama", "depois de instalar o Ollama", "安装 Ollama 之后"],
  "Всё готово, можно писать": ["All set, you can start chatting", "Усе готово, можна писати", "Todo listo, ya puedes escribir", "Alles bereit, Sie können loslegen", "Tout est prêt, vous pouvez écrire", "Tudo pronto, pode escrever", "一切就绪，可以开始聊天"],
  "Не хватает места на диске: нужно {a} ГБ, свободно {b} ГБ": ["Not enough disk space: {a} GB needed, {b} GB free", "Бракує місця на диску: потрібно {a} ГБ, вільно {b} ГБ", "Falta espacio en disco: se necesitan {a} GB, hay {b} GB libres", "Zu wenig Speicherplatz: {a} GB nötig, {b} GB frei", "Espace disque insuffisant : {a} Go requis, {b} Go libres", "Espaço em disco insuficiente: necessários {a} GB, livres {b} GB", "磁盘空间不足：需要 {a} GB，可用 {b} GB"],
  "Загрузка прервалась: {e}. Нажмите «Скачать» ещё раз, она продолжится.": ["The download broke off: {e}. Press Download again to continue it.", "Завантаження перервалося: {e}. Натисніть «Завантажити» ще раз, воно продовжиться.", "La descarga se interrumpió: {e}. Pulsa Descargar otra vez para continuar.", "Download abgebrochen: {e}. Erneut auf Herunterladen klicken, um fortzufahren.", "Téléchargement interrompu : {e}. Cliquez de nouveau sur Télécharger pour continuer.", "O download foi interrompido: {e}. Clique em Baixar de novo para continuar.", "下载中断：{e}。再次点击下载即可继续。"],
  "Контрольная сумма {f} не совпала, файл удалён. Попробуйте ещё раз.": ["The checksum of {f} did not match, the file was deleted. Try again.", "Контрольна сума {f} не збіглася, файл видалено. Спробуйте ще раз.", "La suma de control de {f} no coincide, el archivo se eliminó. Inténtalo de nuevo.", "Prüfsumme von {f} stimmt nicht, Datei gelöscht. Bitte erneut versuchen.", "La somme de contrôle de {f} ne correspond pas, fichier supprimé. Réessayez.", "A soma de verificação de {f} não confere, o arquivo foi excluído. Tente de novo.", "{f} 校验不一致，文件已删除。请重试。"],
  "Ollama не запустилась за минуту. Запустите её вручную.": ["Ollama did not start within a minute. Start it manually.", "Ollama не запустилася за хвилину. Запустіть її вручну.", "Ollama no se inició en un minuto. Inícialo manualmente.", "Ollama startete nicht innerhalb einer Minute. Bitte manuell starten.", "Ollama n'a pas démarré en une minute. Lancez-le manuellement.", "O Ollama não iniciou em um minuto. Inicie-o manualmente.", "Ollama 未能在一分钟内启动，请手动启动。"],
  "Установка Ollama не завершилась.": ["The Ollama installation did not finish.", "Встановлення Ollama не завершилося.", "La instalación de Ollama no terminó.", "Die Ollama-Installation wurde nicht abgeschlossen.", "L'installation d'Ollama n'a pas abouti.", "A instalação do Ollama não foi concluída.", "Ollama 安装未完成。"],
  "Подпись установщика Ollama не подтвердилась, он удалён.": ["The Ollama installer's signature could not be verified, it was deleted.", "Підпис інсталятора Ollama не підтвердився, його видалено.", "No se pudo verificar la firma del instalador de Ollama; se eliminó.", "Die Signatur des Ollama-Installers ließ sich nicht bestätigen, er wurde gelöscht.", "La signature de l'installateur d'Ollama n'a pas pu être vérifiée, il a été supprimé.", "A assinatura do instalador do Ollama não foi confirmada; ele foi excluído.", "无法验证 Ollama 安装程序的签名，已删除。"],
  "Не через прокси: скачивание моделей и программ, модели по API и MCP-серверы.": ["Not through the proxy: downloading models and programs, API models and MCP servers.", "Не через проксі: завантаження моделей і програм, моделі за API та MCP-сервери.", "Sin proxy: descarga de modelos y programas, modelos por API y servidores MCP.", "Nicht über den Proxy: Downloads von Modellen und Programmen, API-Modelle und MCP-Server.", "Hors proxy : téléchargement des modèles et programmes, modèles par API et serveurs MCP.", "Fora do proxy: download de modelos e programas, modelos por API e servidores MCP.", "不经过代理：模型和程序下载、API 模型以及 MCP 服务器。"],
  "Выберите язык": ["Choose your language", "Виберіть мову", "Elige el idioma", "Sprache wählen", "Choisissez la langue", "Escolha o idioma", "选择语言"],
  "Сменить его можно в любой момент кнопкой внизу слева.": ["You can change it any time with the button at the bottom left.", "Змінити її можна будь-коли кнопкою внизу ліворуч.", "Puedes cambiarlo cuando quieras con el botón de abajo a la izquierda.", "Sie können sie jederzeit über die Schaltfläche unten links ändern.", "Vous pouvez la changer à tout moment avec le bouton en bas à gauche.", "Você pode mudar quando quiser pelo botão no canto inferior esquerdo.", "您可以随时通过左下角的按钮更改。"],
  "Картинки, видео и звук": ["Images, video and sound", "Картинки, відео і звук", "Imágenes, vídeo y sonido", "Bilder, Video und Ton", "Images, vidéo et son", "Imagens, vídeo e som", "图片、视频和声音"],
  "Озвучка и диалоги": ["Speech and dialogues", "Озвучення та діалоги", "Voz y diálogos", "Sprache und Dialoge", "Voix et dialogues", "Voz e diálogos", "语音和对话"],
  "Создание звуков": ["Creating sounds", "Створення звуків", "Crear sonidos", "Klänge erstellen", "Création de sons", "Criar sons", "生成声音"],
  "Озвучка": ["Speech", "Озвучення", "Voz", "Sprache", "Voix", "Voz", "语音"],
  "Звук": ["Sound", "Звук", "Sonido", "Ton", "Son", "Som", "声音"],
  "Звуки": ["Sounds", "Звуки", "Sonidos", "Klänge", "Sons", "Sons", "声音"],
  "Озвучивает": ["Speaking", "Озвучує", "Poniendo voz", "Vertont", "Enregistre la voix", "Gravando a voz", "正在配音"],
  "Создаёт звук": ["Making a sound", "Створює звук", "Creando sonido", "Erstellt Ton", "Crée un son", "Criando som", "正在生成声音"],
  "Видео со звуком": ["Video with sound", "Відео зі звуком", "Vídeo con sonido", "Video mit Ton", "Vidéo avec son", "Vídeo com som", "有声视频"],
  "ролики до 10 секунд с речью и музыкой, отдельные звуки": ["clips up to 10 seconds with speech and music, standalone sounds", "ролики до 10 секунд з мовленням і музикою, окремі звуки", "clips de hasta 10 segundos con voz y música, sonidos sueltos", "Clips bis 10 Sekunden mit Sprache und Musik, einzelne Klänge", "clips de 10 secondes maximum avec voix et musique, sons seuls", "clipes de até 10 segundos com voz e música, sons avulsos", "最长 10 秒的短片，带语音和音乐，也可单独生成声音"],
  "читает текст разными голосами на 30 языках": ["reads text in different voices in 30 languages", "читає текст різними голосами 30 мовами", "lee texto con distintas voces en 30 idiomas", "liest Text mit verschiedenen Stimmen in 30 Sprachen", "lit le texte avec différentes voix en 30 langues", "lê texto com vozes diferentes em 30 idiomas", "用不同的声音朗读文本，支持 30 种语言"],
  "Текст": ["Text", "Текст", "Texto", "Text", "Texte", "Texto", "文本"],
  "Другие провайдеры": ["Other providers", "Інші провайдери", "Otros proveedores", "Weitere Anbieter", "Autres fournisseurs", "Outros provedores", "其他提供方"],
  "Программы на этом компьютере (LM Studio, llama.cpp, vLLM) или сервисы в интернете (OpenRouter, OpenAI, Gemini). Их модели появятся в меню рядом с остальными. Сервис в интернете получает вашу переписку.": ["Programs on this computer (LM Studio, llama.cpp, vLLM) or online services (OpenRouter, OpenAI, Gemini). Their models appear in the menu next to the others. An online service receives your conversation.", "Програми на цьому комп'ютері (LM Studio, llama.cpp, vLLM) або сервіси в інтернеті (OpenRouter, OpenAI, Gemini). Їхні моделі з'являться в меню поруч з іншими. Сервіс в інтернеті отримує ваше листування.", "Programas en este equipo (LM Studio, llama.cpp, vLLM) o servicios en línea (OpenRouter, OpenAI, Gemini). Sus modelos aparecerán en el menú junto a los demás. Un servicio en línea recibe tu conversación.", "Programme auf diesem Computer (LM Studio, llama.cpp, vLLM) oder Onlinedienste (OpenRouter, OpenAI, Gemini). Ihre Modelle erscheinen im Menü neben den anderen. Ein Onlinedienst erhält deine Unterhaltung.", "Programmes sur cet ordinateur (LM Studio, llama.cpp, vLLM) ou services en ligne (OpenRouter, OpenAI, Gemini). Leurs modèles apparaîtront dans le menu avec les autres. Un service en ligne reçoit votre conversation.", "Programas neste computador (LM Studio, llama.cpp, vLLM) ou serviços online (OpenRouter, OpenAI, Gemini). Os modelos aparecem no menu junto com os outros. Um serviço online recebe a sua conversa.", "本机程序（LM Studio、llama.cpp、vLLM）或在线服务（OpenRouter、OpenAI、Gemini）。它们的模型会与其他模型一起出现在菜单中。在线服务会收到你的对话内容。"],
  "запущен": ["running", "запущено", "en marcha", "läuft", "en marche", "em execução", "运行中"],
  "+ Другой адрес": ["+ Another address", "+ Інша адреса", "+ Otra dirección", "+ Andere Adresse", "+ Autre adresse", "+ Outro endereço", "+ 其他地址"],
  "работает, моделей: {n}": ["works, models: {n}", "працює, моделей: {n}", "funciona, modelos: {n}", "funktioniert, Modelle: {n}", "fonctionne, modèles : {n}", "funciona, modelos: {n}", "可用，模型数：{n}"],
  "локальный сервер": ["local server", "локальний сервер", "servidor local", "lokaler Server", "serveur local", "servidor local", "本地服务器"],
  "по API, на сервере провайдера": ["via API, on the provider's server", "через API, на сервері провайдера", "por API, en el servidor del proveedor", "per API, auf dem Server des Anbieters", "par API, sur le serveur du fournisseur", "via API, no servidor do provedor", "通过 API，在提供方服务器上"],
  "Найти модель": ["Find a model", "Знайти модель", "Buscar modelo", "Modell suchen", "Chercher un modèle", "Buscar modelo", "查找模型"],
  "Название": ["Name", "Назва", "Nombre", "Name", "Nom", "Nome", "名称"],
  "{p} не отвечает. Проверьте адрес и что сервер запущен.": ["{p} is not responding. Check the address and that the server is running.", "{p} не відповідає. Перевірте адресу і що сервер запущено.", "{p} no responde. Comprueba la dirección y que el servidor esté en marcha.", "{p} antwortet nicht. Prüfe die Adresse und ob der Server läuft.", "{p} ne répond pas. Vérifiez l'adresse et que le serveur est lancé.", "{p} não responde. Verifique o endereço e se o servidor está em execução.", "{p} 没有响应。请检查地址并确认服务器已启动。"],
  "Провайдер этой модели удалён из настроек. Выберите другую модель.": ["This model's provider was removed from the settings. Choose another model.", "Провайдера цієї моделі видалено з налаштувань. Виберіть іншу модель.", "El proveedor de este modelo se eliminó de los ajustes. Elige otro modelo.", "Der Anbieter dieses Modells wurde aus den Einstellungen entfernt. Wähle ein anderes Modell.", "Le fournisseur de ce modèle a été retiré des réglages. Choisissez un autre modèle.", "O provedor deste modelo foi removido dos ajustes. Escolha outro modelo.", "该模型的提供方已从设置中删除。请选择其他模型。"],
  "Модели не хватило памяти: её занимает другая программа или модель слишком большая. Закройте игры и тяжёлые программы или выберите модель поменьше.": ["The model ran out of memory: another program is using it or the model is too large. Close games and heavy programs or choose a smaller model.", "Моделі не вистачило пам'яті: її займає інша програма або модель завелика. Закрийте ігри та важкі програми або виберіть меншу модель.", "El modelo se quedó sin memoria: la usa otro programa o el modelo es demasiado grande. Cierra juegos y programas pesados o elige un modelo más pequeño.", "Dem Modell fehlte Speicher: Ein anderes Programm belegt ihn oder das Modell ist zu groß. Schließe Spiele und große Programme oder wähle ein kleineres Modell.", "Le modèle a manqué de mémoire : un autre programme l'utilise ou le modèle est trop grand. Fermez les jeux et les programmes lourds ou choisissez un modèle plus petit.", "O modelo ficou sem memória: outro programa a está usando ou o modelo é grande demais. Feche jogos e programas pesados ou escolha um modelo menor.", "模型内存不足：内存被其他程序占用，或模型太大。请关闭游戏和大型程序，或选择更小的模型。"],
  "Через прокси": ["Via proxy", "Через проксі", "Por proxy", "Über Proxy", "Via proxy", "Via proxy", "经由代理"],
  "Интернет-запросы идут через прокси: {p}": ["Web requests go through the proxy: {p}", "Інтернет-запити йдуть через проксі: {p}", "Las peticiones web van por el proxy: {p}", "Webanfragen laufen über den Proxy: {p}", "Les requêtes web passent par le proxy : {p}", "As solicitações web passam pelo proxy: {p}", "网络请求经由代理：{p}"],
  "Загрузка моделей…": ["Loading models…", "Завантаження моделей…", "Cargando modelos…", "Modelle werden geladen…", "Chargement des modèles…", "Carregando modelos…", "正在加载模型…"],
  "Прикрепить картинку или видео": ["Attach a picture or video", "Прикріпити картинку або відео", "Adjuntar imagen o vídeo", "Bild oder Video anhängen", "Joindre une image ou une vidéo", "Anexar imagem ou vídeo", "附加图片或视频"],
  "Можно прикрепить картинки и видео": ["You can attach pictures and videos", "Можна прикріпити картинки та відео", "Puedes adjuntar imágenes y vídeos", "Bilder und Videos können angehängt werden", "Vous pouvez joindre des images et des vidéos", "Você pode anexar imagens e vídeos", "可以附加图片和视频"],
  "Не удалось открыть файл {f}: этот формат не поддерживается": ["Couldn't open {f}: this format is not supported", "Не вдалося відкрити файл {f}: цей формат не підтримується", "No se pudo abrir {f}: formato no compatible", "{f} konnte nicht geöffnet werden: Format nicht unterstützt", "Impossible d'ouvrir {f} : format non pris en charge", "Não foi possível abrir {f}: formato não suportado", "无法打开 {f}：不支持此格式"],
  "Подождите, файл ещё готовится": ["Wait, the file is still being prepared", "Зачекайте, файл ще готується", "Espera, el archivo aún se está preparando", "Moment, die Datei wird noch vorbereitet", "Patientez, le fichier est en préparation", "Aguarde, o arquivo ainda está sendo preparado", "请稍候，文件仍在处理中"],
  "Отпустите, чтобы прикрепить": ["Drop to attach", "Відпустіть, щоб прикріпити", "Suelta para adjuntar", "Loslassen zum Anhängen", "Déposez pour joindre", "Solte para anexar", "松开即可附加"],
  "(видео)": ["(video)", "(відео)", "(vídeo)", "(Video)", "(vidéo)", "(vídeo)", "（视频）"],
  "Эта модель не видит картинки": ["This model can't see pictures", "Ця модель не бачить картинки", "Este modelo no ve imágenes", "Dieses Modell sieht keine Bilder", "Ce modèle ne voit pas les images", "Este modelo não vê imagens", "此模型无法查看图片"],
  "Переключить на {name}": ["Switch to {name}", "Перемкнути на {name}", "Cambiar a {name}", "Zu {name} wechseln", "Passer à {name}", "Mudar para {name}", "切换到 {name}"],
  "Выбрать модель, которая видит": ["Choose a model that can", "Вибрати модель, яка бачить", "Elegir un modelo que sí pueda", "Ein Modell wählen, das sehen kann", "Choisir un modèle qui voit", "Escolher um modelo que veja", "选择能看图的模型"],
  "Страница устарела: обновите её": ["This page is out of date: reload it", "Сторінка застаріла: оновіть її", "La página está desactualizada: recárgala", "Die Seite ist veraltet: bitte neu laden", "Cette page est périmée : rechargez-la", "A página está desatualizada: recarregue-a", "页面已过期：请刷新"],
  "В чате нет вопроса": ["There is no question in this chat", "У чаті немає запитання", "No hay ninguna pregunta en este chat", "In diesem Chat gibt es keine Frage", "Il n'y a pas de question dans cette discussion", "Não há pergunta nesta conversa", "此对话中没有问题"],
  "MCP-серверы": ["MCP servers", "MCP-сервери", "Servidores MCP", "MCP-Server", "Serveurs MCP", "Servidores MCP", "MCP 服务器"],
  "Дают модели новые инструменты: файлы, календарь, GitHub и другое. Подходят те же серверы, что и для Claude.": ["They give the model new tools: files, calendar, GitHub and more. The same servers work as for Claude.", "Дають моделі нові інструменти: файли, календар, GitHub та інше. Підходять ті самі сервери, що й для Claude.", "Dan al modelo nuevas herramientas: archivos, calendario, GitHub y más. Sirven los mismos servidores que para Claude.", "Sie geben dem Modell neue Werkzeuge: Dateien, Kalender, GitHub und mehr. Es funktionieren dieselben Server wie bei Claude.", "Ils donnent au modèle de nouveaux outils : fichiers, agenda, GitHub, etc. Les mêmes serveurs que pour Claude conviennent.", "Dão ao modelo novas ferramentas: arquivos, calendário, GitHub e mais. Servem os mesmos servidores do Claude.", "为模型提供新工具：文件、日历、GitHub 等。适用于 Claude 的服务器都可以使用。"],
  "Создать свой": ["Create your own", "Створити свій", "Crear el tuyo", "Eigenen erstellen", "Créer le vôtre", "Criar o seu", "自己创建"],
  "Подключить": ["Connect", "Підключити", "Conectar", "Verbinden", "Connecter", "Conectar", "连接"],
  "Настройки файлом (JSON)": ["Settings as a file (JSON)", "Налаштування файлом (JSON)", "Ajustes como archivo (JSON)", "Einstellungen als Datei (JSON)", "Réglages en fichier (JSON)", "Configurações em arquivo (JSON)", "以文件形式设置（JSON）"],
  "Команда или адрес": ["Command or address", "Команда або адреса", "Comando o dirección", "Befehl oder Adresse", "Commande ou adresse", "Comando ou endereço", "命令或地址"],
  "Ключи и переменные, по одной на строке (необязательно)": ["Keys and variables, one per line (optional)", "Ключі та змінні, по одній на рядок (необов'язково)", "Claves y variables, una por línea (opcional)", "Schlüssel und Variablen, je Zeile eine (optional)", "Clés et variables, une par ligne (facultatif)", "Chaves e variáveis, uma por linha (opcional)", "密钥和变量，每行一个（可选）"],
  "Сервер работает как обычная программа на вашем компьютере. Подключайте только те, которым доверяете.": ["A server runs as an ordinary program on your computer. Connect only the ones you trust.", "Сервер працює як звичайна програма на вашому комп'ютері. Підключайте лише ті, яким довіряєте.", "Un servidor funciona como un programa normal en tu equipo. Conecta solo los que sean de confianza.", "Ein Server läuft als normales Programm auf deinem Computer. Verbinde nur solche, denen du vertraust.", "Un serveur s'exécute comme un programme ordinaire sur votre ordinateur. Ne connectez que ceux en qui vous avez confiance.", "Um servidor roda como um programa comum no seu computador. Conecte apenas os confiáveis.", "服务器会作为普通程序在你的电脑上运行。请只连接你信任的服务器。"],
  "Свой сервер": ["Your own server", "Свій сервер", "Tu propio servidor", "Eigener Server", "Votre propre serveur", "Seu próprio servidor", "自己的服务器"],
  "Новый сервер": ["New server", "Новий сервер", "Nuevo servidor", "Neuer Server", "Nouveau serveur", "Novo servidor", "新服务器"],
  "Efia создаст готовый пример на Python. Каждая функция в нём становится инструментом модели. Ставить ничего не нужно.": ["Efia creates a working example in Python. Every function in it becomes a tool for the model. Nothing has to be installed.", "Efia створить готовий приклад на Python. Кожна функція в ньому стає інструментом моделі. Встановлювати нічого не треба.", "Efia crea un ejemplo listo en Python. Cada función se convierte en una herramienta del modelo. No hay que instalar nada.", "Efia erstellt ein fertiges Python-Beispiel. Jede Funktion darin wird zu einem Werkzeug des Modells. Es muss nichts installiert werden.", "Efia crée un exemple prêt à l'emploi en Python. Chaque fonction devient un outil du modèle. Rien à installer.", "O Efia cria um exemplo pronto em Python. Cada função vira uma ferramenta do modelo. Não é preciso instalar nada.", "Efia 会创建一个可直接运行的 Python 示例。其中每个函数都会成为模型的工具。无需安装任何东西。"],
  "Файл:": ["File:", "Файл:", "Archivo:", "Datei:", "Fichier :", "Arquivo:", "文件："],
  "подключён": ["connected", "підключено", "conectado", "verbunden", "connecté", "conectado", "已连接"],
  "выключен": ["off", "вимкнено", "desactivado", "aus", "désactivé", "desligado", "已关闭"],
  "подключается": ["connecting", "підключається", "conectando", "verbindet", "connexion", "conectando", "正在连接"],
  "остановлен": ["stopped", "зупинено", "detenido", "gestoppt", "arrêté", "parado", "已停止"],
  "Инструментов: {n}": ["Tools: {n}", "Інструментів: {n}", "Herramientas: {n}", "Werkzeuge: {n}", "Outils : {n}", "Ferramentas: {n}", "工具：{n}"],
  "Код": ["Code", "Код", "Código", "Code", "Code", "Código", "代码"],
  "Серверов пока нет. Подключите готовый или создайте свой.": ["No servers yet. Connect an existing one or create your own.", "Серверів поки немає. Підключіть готовий або створіть свій.", "Aún no hay servidores. Conecta uno existente o crea el tuyo.", "Noch keine Server. Verbinde einen vorhandenen oder erstelle einen eigenen.", "Aucun serveur pour l'instant. Connectez-en un existant ou créez le vôtre.", "Ainda não há servidores. Conecte um existente ou crie o seu.", "暂无服务器。连接现有的或自己创建一个。"],
  "Заполните имя и команду или адрес": ["Fill in the name and the command or address", "Заповніть ім'я та команду або адресу", "Rellena el nombre y el comando o la dirección", "Gib Namen und Befehl oder Adresse ein", "Renseignez le nom et la commande ou l'adresse", "Preencha o nome e o comando ou endereço", "请填写名称以及命令或地址"],
  "Сервер «{name}» уже есть": ["Server “{name}” already exists", "Сервер «{name}» вже є", "El servidor «{name}» ya existe", "Server „{name}“ existiert bereits", "Le serveur « {name} » existe déjà", "O servidor “{name}” já existe", "服务器“{name}”已存在"],
  "Сервер «{name}»: нужна команда или адрес": ["Server “{name}”: a command or an address is needed", "Сервер «{name}»: потрібна команда або адреса", "Servidor «{name}»: falta el comando o la dirección", "Server „{name}“: Befehl oder Adresse fehlt", "Serveur « {name} » : commande ou adresse requise", "Servidor “{name}”: falta o comando ou endereço", "服务器“{name}”：需要命令或地址"],
  "Имя: латинские буквы, цифры и дефис": ["Name: Latin letters, digits and hyphens", "Ім'я: латинські літери, цифри та дефіс", "Nombre: letras latinas, cifras y guiones", "Name: lateinische Buchstaben, Ziffern und Bindestrich", "Nom : lettres latines, chiffres et tirets", "Nome: letras latinas, números e hífen", "名称：拉丁字母、数字和连字符"],
  "Сервер не найден": ["Server not found", "Сервер не знайдено", "Servidor no encontrado", "Server nicht gefunden", "Serveur introuvable", "Servidor não encontrado", "未找到服务器"],
  "Сервер сохранён и перезапущен": ["Server saved and restarted", "Сервер збережено й перезапущено", "Servidor guardado y reiniciado", "Server gespeichert und neu gestartet", "Serveur enregistré et redémarré", "Servidor salvo e reiniciado", "服务器已保存并重启"],
  "Удалить сервер {name}?": ["Delete server {name}?", "Видалити сервер {name}?", "¿Eliminar el servidor {name}?", "Server {name} löschen?", "Supprimer le serveur {name} ?", "Excluir o servidor {name}?", "删除服务器 {name}？"],
  "Он пропадёт из списка. Файл с кодом останется на диске.": ["It disappears from the list. The code file stays on disk.", "Він зникне зі списку. Файл з кодом залишиться на диску.", "Desaparecerá de la lista. El archivo de código quedará en el disco.", "Er verschwindet aus der Liste. Die Codedatei bleibt auf der Festplatte.", "Il disparaîtra de la liste. Le fichier de code reste sur le disque.", "Ele some da lista. O arquivo de código fica no disco.", "它将从列表中消失。代码文件会保留在磁盘上。"],
  "Ошибка в коде, строка {n}: {e}": ["Error in the code, line {n}: {e}", "Помилка в коді, рядок {n}: {e}", "Error en el código, línea {n}: {e}", "Fehler im Code, Zeile {n}: {e}", "Erreur dans le code, ligne {n} : {e}", "Erro no código, linha {n}: {e}", "代码错误，第 {n} 行：{e}"],
  "программа сразу закрылась: проверьте команду или код сервера": ["the program closed at once: check the command or the server's code", "програма одразу закрилася: перевірте команду або код сервера", "el programa se cerró enseguida: revisa el comando o el código", "das Programm wurde sofort beendet: prüfe Befehl oder Servercode", "le programme s'est fermé aussitôt : vérifiez la commande ou le code", "o programa fechou na hora: verifique o comando ou o código", "程序立即退出：请检查命令或服务器代码"],
  "программа не найдена: проверьте команду": ["program not found: check the command", "програму не знайдено: перевірте команду", "programa no encontrado: revisa el comando", "Programm nicht gefunden: prüfe den Befehl", "programme introuvable : vérifiez la commande", "programa não encontrado: verifique o comando", "找不到程序：请检查命令"],
  "Открыть крупно": ["View larger", "Відкрити великим", "Ver en grande", "Groß anzeigen", "Agrandir", "Ver ampliado", "放大查看"],
  "Сменить тему": ["Change theme", "Змінити тему", "Cambiar tema", "Design wechseln", "Changer de thème", "Mudar tema", "切换主题"],
  "Тема": ["Theme", "Тема", "Tema", "Design", "Thème", "Tema", "主题"],
  "Светлая": ["Light", "Світла", "Claro", "Hell", "Clair", "Claro", "浅色"],
  "Тёмная": ["Dark", "Темна", "Oscuro", "Dunkel", "Sombre", "Escuro", "深色"],
  "Боковая панель (Ctrl+B)": ["Sidebar (Ctrl+B)", "Бічна панель (Ctrl+B)", "Barra lateral (Ctrl+B)", "Seitenleiste (Strg+B)", "Panneau latéral (Ctrl+B)", "Barra lateral (Ctrl+B)", "侧边栏 (Ctrl+B)"],
  "Проверить обновления": ["Check for updates", "Перевірити оновлення", "Buscar actualizaciones", "Nach Updates suchen", "Rechercher des mises à jour", "Verificar atualizações", "检查更新"],
  "Проверять обновления Efia раз в день": ["Check for Efia updates once a day", "Перевіряти оновлення Efia раз на день", "Buscar actualizaciones de Efia una vez al día", "Einmal täglich nach Efia-Updates suchen", "Rechercher les mises à jour d'Efia une fois par jour", "Verificar atualizações do Efia uma vez por dia", "每天检查一次 Efia 更新"],
  "Скачиваю обновление…": ["Downloading the update…", "Завантажую оновлення…", "Descargando la actualización…", "Update wird geladen…", "Téléchargement de la mise à jour…", "Baixando a atualização…", "正在下载更新…"],
  "Перезапускаюсь…": ["Restarting…", "Перезапускаюся…", "Reiniciando…", "Neustart…", "Redémarrage…", "Reiniciando…", "正在重启…"],
  "Обновить до {v}": ["Update to {v}", "Оновити до {v}", "Actualizar a {v}", "Auf {v} aktualisieren", "Mettre à jour vers {v}", "Atualizar para {v}", "更新到 {v}"],
  "Обновить до {v}?": ["Update to {v}?", "Оновити до {v}?", "¿Actualizar a {v}?", "Auf {v} aktualisieren?", "Mettre à jour vers {v} ?", "Atualizar para {v}?", "更新到 {v}？"],
  "Efia скачает новую версию и перезапустится. Чаты, настройки и модели останутся.": ["Efia will download the new version and restart. Chats, settings and models stay.", "Efia завантажить нову версію й перезапуститься. Чати, налаштування та моделі залишаться.", "Efia descargará la nueva versión y se reiniciará. Los chats, ajustes y modelos se conservan.", "Efia lädt die neue Version und startet neu. Chats, Einstellungen und Modelle bleiben erhalten.", "Efia téléchargera la nouvelle version et redémarrera. Discussions, réglages et modèles sont conservés.", "O Efia vai baixar a nova versão e reiniciar. Conversas, configurações e modelos continuam.", "Efia 将下载新版本并重启。对话、设置和模型都会保留。"],
  "У вас последняя версия": ["You have the latest version", "У вас остання версія", "Tienes la última versión", "Du hast die neueste Version", "Vous avez la dernière version", "Você tem a versão mais recente", "已是最新版本"],
  "Не удалось проверить обновления: нет связи": ["Couldn't check for updates: no connection", "Не вдалося перевірити оновлення: немає зв'язку", "No se pudo buscar actualizaciones: sin conexión", "Updatesuche fehlgeschlagen: keine Verbindung", "Recherche impossible : pas de connexion", "Não foi possível verificar: sem conexão", "无法检查更新：没有连接"],
  "Не удалось скачать обновление: нет связи": ["Couldn't download the update: no connection", "Не вдалося завантажити оновлення: немає зв'язку", "No se pudo descargar la actualización: sin conexión", "Update konnte nicht geladen werden: keine Verbindung", "Téléchargement impossible : pas de connexion", "Não foi possível baixar: sem conexão", "无法下载更新：没有连接"],
  "В папке Efia изменены файлы программы. Обновите её через git": ["Program files in the Efia folder were changed. Update it with git", "У папці Efia змінено файли програми. Оновіть її через git", "Se han modificado archivos del programa en la carpeta de Efia. Actualízala con git", "Programmdateien im Efia-Ordner wurden geändert. Bitte mit git aktualisieren", "Des fichiers du programme ont été modifiés. Mettez à jour avec git", "Arquivos do programa foram alterados. Atualize com o git", "Efia 文件夹中的程序文件已被修改。请用 git 更新"],
  "Эта копия Efia разошлась с опубликованной. Скачайте её заново": ["This copy of Efia differs from the published one. Download it again", "Ця копія Efia відрізняється від опублікованої. Завантажте її знову", "Esta copia de Efia difiere de la publicada. Descárgala de nuevo", "Diese Efia-Kopie weicht von der veröffentlichten ab. Bitte neu herunterladen", "Cette copie d'Efia diffère de la version publiée. Téléchargez-la à nouveau", "Esta cópia do Efia difere da publicada. Baixe-a novamente", "此 Efia 副本与发布版本不一致。请重新下载"],
  "Для обновления нужен Git": ["Git is needed to update", "Для оновлення потрібен Git", "Se necesita Git para actualizar", "Für das Update wird Git benötigt", "Git est nécessaire pour la mise à jour", "É preciso ter o Git para atualizar", "更新需要 Git"],
  "Скачанный архив повреждён": ["The downloaded archive is damaged", "Завантажений архів пошкоджено", "El archivo descargado está dañado", "Das geladene Archiv ist beschädigt", "L'archive téléchargée est endommagée", "O arquivo baixado está danificado", "下载的压缩包已损坏"],
  "Обновить не удалось: {e}": ["The update failed: {e}", "Не вдалося оновити: {e}", "La actualización falló: {e}", "Update fehlgeschlagen: {e}", "Échec de la mise à jour : {e}", "A atualização falhou: {e}", "更新失败：{e}"],
  // ---- server messages
  "Нужно имя модели": ["Model name required", "Потрібна назва моделі", "Falta el nombre del modelo", "Modellname fehlt", "Nom du modèle requis", "Nome do modelo obrigatório", "需要模型名称"],
  "Это модель по умолчанию — сначала выберите другую": ["This is the default model — pick another one first", "Це модель за замовчуванням — спершу виберіть іншу", "Es el modelo predeterminado: elige otro primero", "Das ist das Standardmodell – wähle zuerst ein anderes", "C'est le modèle par défaut — choisissez-en d'abord un autre", "Este é o modelo padrão — escolha outro primeiro", "这是默认模型——请先选择其他模型"],
  "Скилл не найден": ["Skill not found", "Скіл не знайдено", "Skill no encontrado", "Skill nicht gefunden", "Skill introuvable", "Skill não encontrado", "未找到技能"],
  "Не удалось импортировать: {e}": ["Import failed: {e}", "Не вдалося імпортувати: {e}", "No se pudo importar: {e}", "Import fehlgeschlagen: {e}", "Échec de l'import : {e}", "Falha ao importar: {e}", "导入失败：{e}"],
  "Пустое название": ["Empty name", "Порожня назва", "Nombre vacío", "Leerer Name", "Nom vide", "Nome vazio", "名称为空"],
  "Не выбрана модель": ["No model selected", "Модель не вибрано", "No hay modelo seleccionado", "Kein Modell gewählt", "Aucun modèle choisi", "Nenhum modelo selecionado", "未选择模型"],
  "локальная модель — обновлять неоткуда": ["local model — nothing to update from", "локальна модель — нема звідки оновлювати", "modelo local: no hay de dónde actualizar", "lokales Modell – keine Update-Quelle", "modèle local — aucune source de mise à jour", "modelo local — sem fonte de atualização", "本地模型——无处更新"],
  "Обновлена {name}": ["Updated {name}", "Оновлено {name}", "Actualizado {name}", "{name} aktualisiert", "{name} mis à jour", "{name} atualizado", "已更新 {name}"],
  "Удалена {name}: не использовалась {d} дн.": ["Deleted {name}: unused for {d} days", "Видалено {name}: не використовувалась {d} дн.", "Eliminado {name}: sin usar {d} días", "{name} gelöscht: {d} Tage ungenutzt", "{name} supprimé : inutilisé depuis {d} jours", "{name} excluído: sem uso há {d} dias", "已删除 {name}：{d} 天未使用"],
  "Не удалось удалить {name}: {e}": ["Couldn't delete {name}: {e}", "Не вдалося видалити {name}: {e}", "No se pudo eliminar {name}: {e}", "{name} konnte nicht gelöscht werden: {e}", "Impossible de supprimer {name} : {e}", "Não foi possível excluir {name}: {e}", "无法删除 {name}：{e}"],
};

// ------------------------------------------------------------------ engine
function detectLang(pref) {
  if (!pref) return "en";  // not chosen yet: English
  if (pref !== "auto" && LANGS[pref]) return pref;
  const n = (navigator.language || "en").toLowerCase().slice(0, 2);
  return LANGS[n] && n !== "au" ? n : "en";
}
let LANG = detectLang(localStorage.getItem("orin.lang"));
const LIDX = () => LORDER.indexOf(LANG);
const CYR = /[А-Яа-яЁё]/;
const fill = (s, v) => v ? s.replace(/\{(\w+)\}/g, (m, k) => (k in v ? v[k] : m)) : s;
function t(key, vars) {
  if (LANG === "ru") return fill(key, vars);
  const row = D[key];
  return fill(row ? row[LIDX()] : key, vars);
}
// pattern keys -> regexes; longer literal text first, so "{m} мин {s} с" wins over "{s} с"
const PATTERNS = Object.keys(D).filter(k => k.includes("{"))
  .sort((a, b) => b.replace(/\{\w+\}/g, "").length - a.replace(/\{\w+\}/g, "").length)
  .map(k => {
    const names = [...k.matchAll(/\{(\w+)\}/g)].map(m => m[1]);
    const re = new RegExp("^" + k.split(/\{\w+\}/).map(p => p.replace(/[.*+?^$()|[\]\\]/g, "\\$&")).join("(.+?)") + "$");
    return { k, re, names };
  });
function lookup(s) {
  if (D[s]) return t(s);
  const cap = s[0].toUpperCase() + s.slice(1);  // step names are shown lowercased
  if (cap !== s && D[cap]) { const r = t(cap); return LANG === "de" ? r : r[0].toLowerCase() + r.slice(1); }
  for (const p of PATTERNS) {
    const m = s.match(p.re);
    if (m) { const v = {}; p.names.forEach((n, i) => (v[n] = tr(m[i + 1]))); return t(p.k, v); }
  }
  return null;
}
// translate any string that may be composed of known pieces: "4,2 ГБ · 27B · использовалась вчера"
function tr(s) {
  if (LANG === "ru" || !s || !CYR.test(s)) return s;
  if (s.includes("\n")) return s.split("\n").map(tr).join("\n");
  const m = s.match(/^(\s*)([\s\S]*?)(\s*)$/), core = m[2];
  let r = lookup(core);
  if (r == null && core.endsWith("…") && !D[core]) { const x = lookup(core.slice(0, -1)); if (x != null) r = x + "…"; }
  if (r == null && /^[—·] /.test(core)) { const x = tr(core.slice(2)); if (x !== core.slice(2)) r = core.slice(0, 2) + x; }
  if (r == null && /\s·\s|·\s|\s—\s/.test(core)) r = core.split(/(\s*·\s*|\s+—\s+)/).map(p => /^\s*[·—]\s*$/.test(p) || !p ? p : tr(p)).join("");
  if (r == null && core.includes(", ")) { const parts = core.split(", "), out = parts.map(p => CYR.test(p) ? lookup(p) : p); if (out.every(x => x != null)) r = out.join(", "); }
  return r == null ? s : m[1] + r + m[3];
}
// never touch what the user or the model wrote
const SKIP = ".msg .text, .msg.user .bubble, .thumb-video, pre, code, .tool .body, .tool .brief, script, style";
const ATTRS = ["title", "placeholder", "aria-label"];
function trNode(n) {
  if (n.nodeType === 3) {
    if (!CYR.test(n.data) || n.parentElement?.closest(SKIP)) return;
    const r = tr(n.data); if (r !== n.data) n.data = r;
  } else if (n.nodeType === 1) {
    if (n.closest(SKIP)) return;
    for (const a of ATTRS) { const v = n.getAttribute(a); if (v && CYR.test(v)) { const r = tr(v); if (r !== v) n.setAttribute(a, r); } }
    const w = document.createTreeWalker(n, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT, {
      acceptNode: x => x.nodeType === 1 && x.matches(SKIP) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT });
    for (let x = w.nextNode(); x; x = w.nextNode()) {
      if (x.nodeType === 3) { if (CYR.test(x.data)) { const r = tr(x.data); if (r !== x.data) x.data = r; } }
      else for (const a of ATTRS) { const v = x.getAttribute(a); if (v && CYR.test(v)) { const r = tr(v); if (r !== v) x.setAttribute(a, r); } }
    }
  }
}
function startI18n() {
  document.documentElement.lang = LANG;
  if (LANG === "ru") return;
  trNode(document.body);
  new MutationObserver(list => {
    for (const m of list) {
      if (m.type === "characterData") trNode(m.target);
      else if (m.type === "attributes") trNode(m.target);
      else m.addedNodes.forEach(trNode);
    }
  }).observe(document.body, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ATTRS });
}
// called after settings load / save: switching language reloads the page once
function applyLangSetting(pref) {
  const want = pref || "";
  if ((localStorage.getItem("orin.lang") || "") === want) return;
  localStorage.setItem("orin.lang", want);
  if (detectLang(want) !== LANG) location.reload();
}
startI18n();
