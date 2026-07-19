# Telegram Freelance Monitor

Агрегатор заказов и вакансий из публичных Telegram-каналов с веб-дашбордом и генерацией ИИ-откликов (Google Gemini).

Парсер ходит по `t.me/s/<channel>` (веб-превью, без MTProto / Bot API лимитов), фильтрует шум по keyword white/black list, сохраняет в SQLite и может слать алерты в личный Telegram-бот.

---

## Возможности

- **30+ каналов** — список в `config.py`, легко правится
- **Умный фильтр** — keywords + exclude (офисы, курсы, вакансии HH, спам)
- **Deep-link crawl** — если в посте есть внешняя ссылка на описание, парсер подтягивает текст
- **Веб-дашборд** — inbox / просмотренные / избранное / отклики / скрытые
- **ИИ-отклики** — Gemini 2.5 Flash по вашему профилю из `.env`
- **Отдельный parser app** — `parser_app.py` (loop / once) + systemd unit
- **Адаптивный UI** — desktop + mobile

---

## Структура

```text
app.py              # Flask dashboard + REST API
parser_app.py       # Standalone scraper loop
scraper.py          # Channel scrape + Telegram alerts
database.py         # SQLite (WAL)
config.py           # Channels, keywords, exclude list
ai_generator.py     # Gemini pitch generation
templates/          # HTML
static/             # CSS + JS
run.sh              # Helper: web | parser | both
.env.example        # Secrets template
requirements.txt
```

---

## Установка

```bash
git clone https://github.com/<you>/tg-freelance-monitor.git
cd tg-freelance-monitor

python3 -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# отредактируйте .env — GEMINI_API_KEY, TELEGRAM_*, USER_PROFILE
```

---

## Запуск

### Веб-дашборд

```bash
./run.sh web
# или: python app.py
```

Откройте [http://127.0.0.1:5000](http://127.0.0.1:5000)

### Парсер

```bash
./run.sh parser          # каждые 10 минут
./run.sh parser 5        # каждые 5 минут
./run.sh parser-once     # один проход
```

### Всё сразу (dev)

```bash
./run.sh both
```

---

## Systemd (Linux, user units)

1. Скопируйте репозиторий в `~/tg-freelance-monitor` (или поправьте пути в `.service`).
2. Установите venv и `.env` как выше.
3. Установите units:

```bash
mkdir -p ~/.config/systemd/user/
cp tg-freelance-monitor.service tg-freelance-parser.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now tg-freelance-monitor.service
systemctl --user enable --now tg-freelance-parser.service
```

Логи:

```bash
journalctl --user -u tg-freelance-parser.service -f
journalctl --user -u tg-freelance-monitor.service -f
```

---

## API (кратко)

| Method | Path | Описание |
|--------|------|----------|
| GET | `/api/jobs` | Список (`status`, `relevant_only`, `search`, `limit`, `offset`) |
| GET | `/api/jobs/unread_count` | Счётчик новых релевантных |
| GET | `/api/stats` | Статистика |
| POST | `/api/scrape` | Ручной проход по каналам |
| POST | `/api/job/<id>/status` | `new` / `reviewed` / `interested` / `replied` / `ignored` |
| POST | `/api/job/<id>/pitch` | Сгенерировать ИИ-отклик |
| GET/POST | `/api/profile` | Профиль и API key |
| GET | `/api/health` | Healthcheck |

---

## Настройка фильтров

Правите `config.py`:

- `DEFAULT_CHANNELS` — username + отображаемое имя
- `DEFAULT_KEYWORDS` — что считать релевантным
- `EXCLUDE_KEYWORDS` — что отбрасывать

После правок перезапустите parser (и web, если он запущен).

---

## Безопасность

- `.env` и `*.db` в `.gitignore` — **не коммитьте** ключи и базу
- По умолчанию Flask слушает `127.0.0.1` (см. `HOST` / `PORT` в `.env`)
- Для LAN: `HOST=0.0.0.0` (лучше за reverse proxy / VPN)

---

## Лицензия

MIT — используйте свободно.
