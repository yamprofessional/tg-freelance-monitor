import os
from dotenv import load_dotenv

load_dotenv()

# Gemini API configuration
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# Default channels to scrape (public usernames)
DEFAULT_CHANNELS = [
    {"username": "careerspace", "name": "Careerspace"},
    {"username": "dev_connectablejobs", "name": "Dev & ML Connectable Jobs"},
    {"username": "devops_rabota", "name": "DevOps Вакансии"},
    {"username": "freelance_for_beginners", "name": "Фриланс для новичков (без опыта)"},
    {"username": "freelance_orders", "name": "Фриланс-проекты для работы"},
    {"username": "freelance_work_ru", "name": "Freelance Work RU"},
    {"username": "freelance_zakaz", "name": "Фриланс | Удаленная работа | Заказы"},
    {"username": "freelancebazar", "name": "Freelance Bazar"},
    {"username": "freelancepro", "name": "Freelance Pro"},
    {"username": "frontend_rabota", "name": "FrontEnd Jobs"},
    {"username": "geekjobs", "name": "Job in IT & Digital"},
    {"username": "habr_career", "name": "Хабр Карьера"},
    {"username": "it_freelance_ru", "name": "IT Freelance RU"},
    {"username": "it_jobs_remote", "name": "IT вакансии (удалёнка)"},
    {"username": "it_juniors", "name": "IT Juniors"},
    {"username": "it_vaca", "name": "IT Vacancies"},
    {"username": "junior_python_developer", "name": "Junior Python Developer"},
    {"username": "juniors_jobs", "name": "Junior вакансии"},
    {"username": "junojobs", "name": "JunoJobs"},
    {"username": "kwork_orders", "name": "Кворк - Биржа программирования"},
    {"username": "podrabotka_podrostki", "name": "Подработка для подростков (14-18 лет)"},
    {"username": "pro_it_jobs", "name": "IT Вакансии Pro"},
    {"username": "python_freelance_ru", "name": "Python freelance заказы"},
    {"username": "qa_rabota", "name": "QA Jobs"},
    {"username": "rabota_it_remote", "name": "IT Работа Удаленно"},
    {"username": "rabota_studenty", "name": "Работа для студентов"},
    {"username": "sber_jobs", "name": "Сбер Вакансии"},
    {"username": "stazhirovki_it", "name": "Стажировки в IT"},
    {"username": "udalennaya_rabota_bez_opyta", "name": "Удаленная работа без опыта"},
    {"username": "vacancies_it", "name": "HR Вакансии IT"},
    {"username": "webdev_jobs", "name": "Webdevelopment Jobs"},
    {"username": "young_intern", "name": "Young Стажёр - стажировки IT"},
    {"username": "young_june", "name": "Young & Junior - вакансии IT"},
    {"username": "zakazy_freelance", "name": "Заказы для фрилансеров"}
]

# Keywords to match relevant freelance jobs
DEFAULT_KEYWORDS = [
    # Python / Backend
    "python", "питон", "django", "flask", "fastapi", "aiogram", "telethon",
    # Bots & Telegram
    "бот", "bot", "telegram bot", "тг бот", "мини-апп", "mini app", "mini-app",
    # Parsing / Automation
    "парсер", "parser", "парсинг", "parsing", "скрипт", "script",
    "автоматизац", "автоматизация", "selenium", "playwright",
    # Web / Frontend
    "сайт", "лендинг", "landing", "верстка", "верстку", "html", "css",
    "javascript", "js", "react", "vue", "веб", "web",
    # Integrations
    "api", "апи", "интеграц", "webhook", "вебхук",
    # Google / Excel
    "excel", "гугл таблиц", "google sheets", "google script", "apps script",
    # Generic freelance request phrases
    "нужен программист", "нужен разработчик", "нужен фрилансер",
    "ищу программиста", "ищу разработчика", "ищу фрилансера",
    "ищу исполнителя", "нужен исполнитель", "нужен специалист",
    "написать бот", "сделать бот", "разработать бот",
    "написать скрипт", "сделать скрипт", "написать парсер",
    "помогите сделать", "помогите написать", "нужна помощь с",
    # Other IT
    "разработчик", "программист", "backend", "бэкенд"
]

# Keywords to filter out full-time employment, office jobs, and 18+ requirements
EXCLUDE_KEYWORDS = [
    "18+", "18 лет", "18л", "совершеннолет", "строго от 18", "18лет", 
    "паспорт", "в штат", "оклад", "фултайм", "full-time", 
    "полный день", "работа в офисе", "работа в нашем офисе", "официальн", "самозанятост", 
    "самозанят", "договор гпх", "удаленная работа (вакансия)",
    "на постоянную работу", "fulltime",
    # Experience requirements (varied phrasings)
    "опыт от", "опыт работы от", "коммерческий опыт", "senior", "middle", 
    "мидл", "сеньор", "опыт разработки от", "требуется опыт", "опыт в коммерческой",
    "опыт коммерческой", "лет опыта", "лет коммерческого",
    "+ лет", "2+ год", "3+ год", "4+ год", "5+ год",
    "ci/cd", "облачной инфраструктур", "cloud infrastructure",
    "kaspersky", "яндекс", "мтс", "сбер", "тинькофф", "газпром",
    # Design roles (not IT dev)
    "дизайнер", "ui/ux", "ux/ui", "веб-дизайн", "веб дизайн", "figma",
    "дизайн-студ", "графич", "иллюстратор", "3d-дизайн",
    # Informational, ads, courses, webinars, and newsletters
    "вебинар", "вебинары", "курс ", "курсы ", "статья", "статьи", "подкаст", 
    "интенсив", "запись встречи", "запись эфира", "запись вебинара", "пройти обучение",
    "реклама", "партнерский", "подписывайтесь на", "наш канал",
    "нашем канале", "эфир ", "книга", "книги", "подпишись",
    "попробуйте бота", "перейти к боту", "переходи к боту", "ссылка здесь",
    "наш бот", "нашего бота", "нашем боте", "бот, который", "бота, который",
    "канал, который", "подборка каналов", "подборку каналов", "подборка полезных",
    "взаимопиар", "папка с", "папку с", "добавить в папку",
    # Software sales, license promotions, discount offers
    "скидка", "скидки", "лицензия", "лицензии", "лицензию", "лицензий", 
    "купить", "продам", "продажа", "промокод", "промокоды", "xrumer", 
    "xevil", "акция", "акции", "скидкой", "дисконт", "купоны", "купон",
    # Corporate vacancies & enterprise requirements (Senior tech stack)
    "kubernetes", "k8s", "kafka", "ddd ", "ddd,", "ddd.", "микросервис", 
    "микросервисы", "microservices", "дмс", "тк рф", "оформление по тк", 
    "собеседование", "собеседования", "релокация", "relocate", "годовой бонус",
    # Corporate job board links (to exclude full-time vacancies completely)
    "hh.ru", "getmatch.ru", "career.habr.com", "careerspace.app", "superjob.ru", "rabota.ru",
    # Resumes / CVs (where workers look for jobs, not employers)
    "#cv", "#resume", "резюме", "ищу работу", "ищу проект", "о себе:", "обо мне:",
    # Clickbait ads, money schemes, and free marathons
    "заработал", "к доходу", "доходу в", "выгорания", "бесплатный марафон", 
    "бесплатный вебинар", "зарабатывать от", "подробнее по ссылке", "переходи по ссылке",
    # Specific corporate remote job boards (Jobstash / Cryptojobs)
    "jobstash", "cryptojobslist",
    # Non-IT marketing, video, Avito, WB/Ozon roles (not development/code)
    "монтажёр", "монтажер", "рилс", "reels", "авитолог",
    "закупщик рекламы", "закупка рекламы", "размещение рекламы",
    "блогер", "блогеров", "менеджер по привлечению", "продюсер",
    "копирайтер", "таргетолог", "smm", "smm-специалист",
    "контент-менеджер", "контент менеджер",
    # Crypto/Web3 non-developer roles
    "kol ", "community growth", "growth manager", "community manager", 
    "marketing lead", "product marketing", "business development", "biz dev",
    "head of product", "product manager", "forward deployed"
]


# User Freelance Profile used to tailor the pitch
DEFAULT_PROFILE = """
Привет! Меня зовут Ярослав. Я начинающий фулстек-разработчик на Python и JavaScript. 

Мой стек и возможности:
1. Python: разработка Telegram-ботов любой сложности (aiogram, telethon), парсинг данных (BeautifulSoup, Selenium, Requests), автоматизация задач и работы с таблицами (Excel, Google Sheets).
2. Frontend: адаптивная верстка (HTML5, CSS3, JS), создание современных лендингов и одностраничных сайтов.
3. Интеграции: настройка API, интеграция CRM и платежных систем.

Всегда на связи в Telegram, оперативно отвечаю на сообщения, строго соблюдаю дедлайны и предоставляю чистый, задокументированный код. Готов обсудить детали вашего проекта в переписке!
""".strip()

raw_profile = os.getenv("USER_PROFILE", "")
if raw_profile:
    USER_PROFILE = raw_profile.replace('\\n', '\n')
else:
    USER_PROFILE = DEFAULT_PROFILE

# Database path
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tg_jobs.db")
