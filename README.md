# 🕵️‍♂️ Telegram Freelance Monitor (tg-freelance-monitor)

A smart, automated monitor that aggregates, filters, and alerts freelance job listings and tech vacancies from 34+ curated Telegram channels. Features a clean Flask dashboard and an integrated AI Cover Letter Generator powered by Gemini 2.5 Flash.

Designed to help developers find and apply to micro-gigs and full-time vacancies faster than anyone else.

---

## 🚀 Key Features

*   **Multi-Channel Aggregation**: Automatically scrapes 34 verified freelance and tech vacancy channels every 10 minutes via Telegram Web previews (no Telegram API limit issues).
*   **Deep Link Scraping**: Follows external job board links found in posts (e.g., YoungJunior, CareerSpace) to parse the full description.
*   **Smart Filter Engine**: Uses keyword white-lists and blacklist configurations in `config.py` to filter out spam, offices, and irrelevant listings.
*   **Telegram Alert Bot**: Instantly forwards highly relevant vacancies matching your profile to your private Telegram bot.
*   **Three-State Workflow Dashboard**:
    *   **Inbox (Unreviewed)**: Newly scraped leads.
    *   **Reviewed**: Vacancies you have looked at.
    *   **Replied**: Vacancies you have applied to.
*   **Gemini-Powered Cover Letter Generator**: Generates customized, context-aware application messages/cover letters based on the job description and your developer resume in one click.
*   **Systemd Integration**: Configured as a Linux user service to start automatically in the background on boot.
*   **Responsive Web UI**: Built with a modern dark-theme dashboard accessible from both desktop and mobile devices.

---

## 🛠️ Tech Stack

*   **Backend**: Python, Flask, SQLite3
*   **Scraper Engine**: BeautifulSoup4, Requests
*   **AI Integration**: Google Gemini API (`gemini-2.5-flash`)
*   **UI/UX**: HTML5, Vanilla CSS (Modern dark mode, responsive layout), JavaScript (AJAX state updates)
*   **Automation**: Systemd (Linux user service), Python schedulers

---

## 📂 Project Structure

```text
├── app.py            # Flask Web server & API endpoints
├── config.py         # 34 channel list, filter keywords, blacklists
├── database.py       # SQLite schema, migrations, and CRUD operations
├── scraper.py        # Web parser, link resolver, and TG bot alerts
├── ai_generator.py   # Gemini API cover letter generation logic
├── templates/        # HTML templates for the dashboard
├── static/           # CSS, client-side JS logic
├── .env.example      # Example environment config (secrets template)
└── README.md         # Project documentation
```

---

## ⚙️ Installation & Setup

### 1. Clone & Navigate
```bash
git clone https://github.com/yamprofessional/tg-freelance-monitor.git
cd tg-freelance-monitor
```

### 2. Set Up Virtual Environment
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Configure Environment Variables
Create a `.env` file in the root directory:
```env
GEMINI_API_KEY=your_gemini_api_key_here
TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here
TELEGRAM_CHAT_ID=your_telegram_chat_id_here
USER_PROFILE="Your professional summary, skills, GitHub link, and contact info here for the AI cover letter generator."
```

### 4. Database Setup & Initialization
The database will automatically initialize on the first startup.

### 5. Running the Application
To run the server and background scraper locally:
```bash
python app.py
```
Open `http://localhost:5000` in your browser.

---

## 🤖 Systemd Autostart Configuration (Linux)

To run the monitor continuously in the background on your machine:

1. Copy the systemd service file to your user config folder:
   ```bash
   mkdir -p ~/.config/systemd/user/
   cp tg-freelance-monitor.service ~/.config/systemd/user/
   ```
2. Reload daemon, enable and start the service:
   ```bash
   systemctl --user daemon-reload
   systemctl --user enable tg-freelance-monitor.service
   systemctl --user start tg-freelance-monitor.service
   ```
3. Check service status:
   ```bash
   systemctl --user status tg-freelance-monitor.service
   ```
