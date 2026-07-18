import google.generativeai as genai
import config
from database import update_job_pitch, get_job_by_id

def generate_pitch(job_description):
    """Generate a tailored freelance application pitch using Gemini API."""
    if not config.GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY is not set in the environment or .env file.")
        
    genai.configure(api_key=config.GEMINI_API_KEY)
    
    # Use gemini-2.5-flash as the default fast model
    model = genai.GenerativeModel('gemini-2.5-flash')
    
    prompt = f"""
Ты — профессиональный ИИ-ассистент фрилансера по имени Ярослав. Твоя задача — составить идеальный, короткий и бьющий точно в цель отклик на заказ (pitch/cover letter) в Telegram для клиента.

Вот профиль фрилансера:
\"\"\"
{config.USER_PROFILE}
\"\"\"

Вот описание заказа от клиента:
\"\"\"
{job_description}
\"\"\"

Правила составления отклика:
1. Язык: Русский.
2. Формат: Сообщение для Telegram. Никаких формальных "Уважаемый клиент". Пиши дружелюбно, профессионально и по делу.
3. Структура:
   - Приветствие (короткое).
   - Суть: Сразу покажи, что ты понял задачу и у тебя есть опыт решения подобных задач. Не перечисляй весь свой стек, если он не относится к делу. Упомяни конкретно то, что нужно для этого проекта.
   - Правило о созвонах: Никогда не предлагай созваниваться по телефону, аудио или видео. Общение только в чате/переписке. Предлагай обсудить детали в ЛС / Telegram.
   - Правило о ИИ: Никогда не упоминай, что используешь ИИ-инструменты, нейросети или ИИ-агентов. Клиенты должны думать, что ты всё пишешь и делаешь сам.
   - Призыв к действию (CTA): Предложи обсудить детали или ТЗ в переписке (ЛС).
4. Краткость: Отклик должен быть емким, максимум 2-3 коротких абзаца. Клиенты в Telegram не читают длинные простыни текста. Не пиши тему письма или заголовки. Только текст сообщения.
5. Не выдумывай опыт, которого нет в профиле. Если задача требует стек, которого нет в профиле, сфокусируйся на быстром изучении и готовности разобраться.

Напиши только текст отклика, готовый к отправке. Без кавычек в начале и конце.
"""
    
    response = model.generate_content(prompt)
    
    return response.text.strip()

def create_and_save_pitch(job_id):
    """Fetch job, generate pitch and update in the database."""
    job = get_job_by_id(job_id)
    if not job:
        return False, "Job not found"
        
    try:
        pitch = generate_pitch(job['clean_text'])
        update_job_pitch(job_id, pitch)
        return True, pitch
    except Exception as e:
        error_msg = str(e)
        print(f"Error generating pitch: {error_msg}")
        return False, error_msg

if __name__ == "__main__":
    # Test file execution
    print("AI Generator module ready.")
