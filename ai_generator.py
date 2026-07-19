"""Gemini-powered cover letter / pitch generator."""

from __future__ import annotations

import config
from database import update_job_pitch, get_job_by_id


def generate_pitch(job_description: str) -> str:
    """Generate a tailored freelance application pitch using Gemini API."""
    if not config.GEMINI_API_KEY:
        raise ValueError(
            "GEMINI_API_KEY is not set. Add it in Settings or in the .env file."
        )

    try:
        import google.generativeai as genai
    except ImportError as e:
        raise RuntimeError(
            "Package google-generativeai is not installed. "
            "Run: pip install google-generativeai"
        ) from e

    genai.configure(api_key=config.GEMINI_API_KEY)
    model = genai.GenerativeModel("gemini-2.5-flash")

    description = (job_description or "").strip()
    if not description:
        raise ValueError("Job description is empty")

    # Cap prompt size
    if len(description) > 6000:
        description = description[:6000] + "…"

    profile = (config.USER_PROFILE or "").strip() or "Фрилансер-разработчик."

    prompt = f"""
Ты — профессиональный ИИ-ассистент фрилансера. Составь короткий, точный отклик
на заказ (pitch) в Telegram для клиента, опираясь только на профиль ниже.

Профиль фрилансера:
\"\"\"
{profile}
\"\"\"

Описание заказа:
\"\"\"
{description}
\"\"\"

Правила:
1. Язык: русский.
2. Формат: сообщение для Telegram. Без «Уважаемый клиент». Дружелюбно, по делу.
3. Структура:
   - короткое приветствие;
   - покажи, что понял задачу, и упомяни релевантный опыт из профиля;
   - не предлагай созвоны (только переписка / ЛС / Telegram);
   - не упоминай ИИ, нейросети и агентов;
   - CTA: предложи обсудить детали в переписке.
4. Краткость: 2–3 коротких абзаца, без заголовков и кавычек вокруг всего текста.
5. Не выдумывай опыт, которого нет в профиле.

Напиши только текст отклика, готовый к отправке.
"""

    response = model.generate_content(prompt)
    text = getattr(response, "text", None)
    if not text:
        raise RuntimeError("Gemini returned an empty response")
    return text.strip()


def create_and_save_pitch(job_id):
    """Fetch job, generate pitch and update in the database."""
    job = get_job_by_id(job_id)
    if not job:
        return False, "Job not found"

    # Prefer combined text for better pitches
    parts = [job.get("clean_text") or ""]
    if job.get("crawled_description"):
        parts.append(job["crawled_description"])
    description = "\n\n".join(p for p in parts if p).strip()

    try:
        pitch = generate_pitch(description)
        update_job_pitch(job_id, pitch)
        return True, pitch
    except Exception as e:
        error_msg = str(e)
        print(f"Error generating pitch: {error_msg}")
        return False, error_msg


if __name__ == "__main__":
    print("AI Generator module ready.")
