from flask import Flask, jsonify, request, render_template, send_from_directory
import os
from dotenv import load_dotenv, set_key

# Ensure local imports work
import config
from database import init_db, get_jobs, update_job_status, update_job_pitch, get_job_by_id
from scraper import scrape_all
from ai_generator import create_and_save_pitch

app = Flask(__name__, template_folder='templates', static_folder='static')

# Ensure DB is initialized
init_db()

# Парсер вынесен в отдельное приложение: parser_app.py (+ systemd tg-freelance-parser).
# Здесь остаётся только ручной запуск через POST /api/scrape.

ENV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")

def reload_config():
    """Reload config variables from .env."""
    load_dotenv(ENV_PATH, override=True)
    import importlib
    importlib.reload(config)
    # Also configure the api key in config module
    config.GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/jobs', methods=['GET'])
def api_get_jobs():
    status = request.args.get('status')
    relevant_only = request.args.get('relevant_only', '1') == '1'
    search_query = request.args.get('search')
    limit = int(request.args.get('limit', 50))
    offset = int(request.args.get('offset', 0))
    
    jobs = get_jobs(
        status=status,
        relevant_only=relevant_only,
        limit=limit,
        offset=offset,
        search_query=search_query
    )
    return jsonify(jobs)

@app.route('/api/jobs/unread_count', methods=['GET'])
def api_unread_count():
    from database import get_db_connection
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM jobs WHERE is_relevant = 1 AND status = 'new'")
    count = cursor.fetchone()[0]
    conn.close()
    return jsonify({"count": count})

@app.route('/api/scrape', methods=['POST'])
def api_scrape():
    try:
        added = scrape_all()
        return jsonify({"success": True, "added": added})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/job/<int:job_id>/status', methods=['POST'])
def api_update_status(job_id):
    data = request.json or {}
    status = data.get('status')
    if not status or status not in ['new', 'interested', 'ignored', 'replied', 'reviewed']:
        return jsonify({"success": False, "error": "Invalid status"}), 400
        
    update_job_status(job_id, status)
    return jsonify({"success": True})

@app.route('/api/job/<int:job_id>/pitch', methods=['POST'])
def api_generate_pitch(job_id):
    # Ensure configs are fresh
    reload_config()
    
    if not config.GEMINI_API_KEY:
        return jsonify({
            "success": False, 
            "error": "API key not configured", 
            "needs_key": True
        }), 400
        
    success, result = create_and_save_pitch(job_id)
    if success:
        return jsonify({"success": True, "pitch": result})
    else:
        return jsonify({"success": False, "error": result}), 500

@app.route('/api/profile', methods=['GET', 'POST'])
def api_profile():
    if request.method == 'GET':
        # Ensure fresh config reload
        reload_config()
        return jsonify({
            "gemini_api_key": config.GEMINI_API_KEY,
            "user_profile": config.USER_PROFILE,
            "channels": config.DEFAULT_CHANNELS,
            "keywords": config.DEFAULT_KEYWORDS
        })
    else:
        data = request.json or {}
        gemini_api_key = data.get('gemini_api_key', '').strip()
        user_profile = data.get('user_profile', '').strip()
        
        # Save to .env
        try:
            # Create .env if not exists
            if not os.path.exists(ENV_PATH):
                with open(ENV_PATH, 'w') as f:
                    f.write("")
                    
            set_key(ENV_PATH, "GEMINI_API_KEY", gemini_api_key)
            
            # Write profile back to config file or store in env? 
            # To keep things simple, we can write USER_PROFILE to config.py dynamically, or read it from .env too.
            # Let's save both in .env
            set_key(ENV_PATH, "USER_PROFILE", user_profile.replace('\n', '\\n'))
            
            reload_config()
            return jsonify({"success": True})
        except Exception as e:
            return jsonify({"success": False, "error": str(e)}), 500

if __name__ == '__main__':
    # Try creating .env if it doesn't exist
    if not os.path.exists(ENV_PATH):
        with open(ENV_PATH, 'w') as f:
            f.write("GEMINI_API_KEY=\n")
    
    app.run(host='0.0.0.0', port=5000, debug=False)
