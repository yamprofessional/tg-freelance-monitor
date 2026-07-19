#!/usr/bin/env python3
"""Telegram Freelance Monitor — Flask web dashboard & API."""

from __future__ import annotations

import os
import importlib

from dotenv import load_dotenv, set_key
from flask import Flask, jsonify, request, render_template

import config
from database import (
    init_db,
    get_jobs,
    update_job_status,
    get_job_by_id,
    count_unread,
    get_stats,
    VALID_STATUSES,
)
from scraper import scrape_all
from ai_generator import create_and_save_pitch

APP_DIR = os.path.dirname(os.path.abspath(__file__))
ENV_PATH = os.path.join(APP_DIR, ".env")

app = Flask(__name__, template_folder="templates", static_folder="static")
init_db()


def reload_config():
    """Reload config module from .env."""
    load_dotenv(ENV_PATH, override=True)
    importlib.reload(config)
    config.GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    raw_profile = os.getenv("USER_PROFILE", "")
    if raw_profile:
        config.USER_PROFILE = raw_profile.replace("\\n", "\n")


def _parse_int(value, default, min_v=None, max_v=None):
    try:
        n = int(value)
    except (TypeError, ValueError):
        return default
    if min_v is not None:
        n = max(min_v, n)
    if max_v is not None:
        n = min(max_v, n)
    return n


def _mask_api_key(key: str) -> str:
    if not key:
        return ""
    if len(key) <= 8:
        return "•" * len(key)
    return key[:4] + "•" * (len(key) - 8) + key[-4:]


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/jobs", methods=["GET"])
def api_get_jobs():
    status = request.args.get("status") or None
    if status and status not in VALID_STATUSES:
        return jsonify({"error": "Invalid status"}), 400

    relevant_only = request.args.get("relevant_only", "1") == "1"
    search_query = (request.args.get("search") or "").strip() or None
    limit = _parse_int(request.args.get("limit", 50), 50, 1, 200)
    offset = _parse_int(request.args.get("offset", 0), 0, 0)

    jobs = get_jobs(
        status=status,
        relevant_only=relevant_only,
        limit=limit,
        offset=offset,
        search_query=search_query,
    )
    return jsonify(jobs)


@app.route("/api/jobs/unread_count", methods=["GET"])
def api_unread_count():
    return jsonify({"count": count_unread()})


@app.route("/api/stats", methods=["GET"])
def api_stats():
    return jsonify(get_stats())


@app.route("/api/job/<int:job_id>", methods=["GET"])
def api_get_job(job_id):
    job = get_job_by_id(job_id)
    if not job:
        return jsonify({"error": "Not found"}), 404
    return jsonify(job)


@app.route("/api/scrape", methods=["POST"])
def api_scrape():
    try:
        added = scrape_all()
        return jsonify({"success": True, "added": added})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/job/<int:job_id>/status", methods=["POST"])
def api_update_status(job_id):
    data = request.get_json(silent=True) or {}
    status = data.get("status")
    if not status or status not in VALID_STATUSES:
        return jsonify({"success": False, "error": "Invalid status"}), 400

    if not get_job_by_id(job_id):
        return jsonify({"success": False, "error": "Job not found"}), 404

    update_job_status(job_id, status)
    return jsonify({"success": True})


@app.route("/api/job/<int:job_id>/pitch", methods=["POST"])
def api_generate_pitch(job_id):
    reload_config()

    if not config.GEMINI_API_KEY:
        return (
            jsonify(
                {
                    "success": False,
                    "error": "API key not configured",
                    "needs_key": True,
                }
            ),
            400,
        )

    success, result = create_and_save_pitch(job_id)
    if success:
        return jsonify({"success": True, "pitch": result})
    return jsonify({"success": False, "error": result}), 500


@app.route("/api/profile", methods=["GET", "POST"])
def api_profile():
    if request.method == "GET":
        reload_config()
        full_key = config.GEMINI_API_KEY or ""
        # Return full key for local editing; also provide masked form
        return jsonify(
            {
                "gemini_api_key": full_key,
                "gemini_api_key_masked": _mask_api_key(full_key),
                "has_api_key": bool(full_key),
                "user_profile": config.USER_PROFILE,
                "channels": config.DEFAULT_CHANNELS,
                "keywords": config.DEFAULT_KEYWORDS,
                "has_telegram": bool(
                    os.getenv("TELEGRAM_BOT_TOKEN") and os.getenv("TELEGRAM_CHAT_ID")
                ),
            }
        )

    data = request.get_json(silent=True) or {}
    gemini_api_key = (data.get("gemini_api_key") or "").strip()
    user_profile = (data.get("user_profile") or "").strip()

    try:
        if not os.path.exists(ENV_PATH):
            with open(ENV_PATH, "w", encoding="utf-8") as f:
                f.write("")

        # Don't wipe key if client sent empty (user left field blank after mask)
        if gemini_api_key and not set(gemini_api_key) <= {"•", "*"}:
            set_key(ENV_PATH, "GEMINI_API_KEY", gemini_api_key)

        # Preserve real newlines as \n for .env
        profile_env = user_profile.replace("\r\n", "\n").replace("\n", "\\n")
        set_key(ENV_PATH, "USER_PROFILE", profile_env)

        reload_config()
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/health", methods=["GET"])
def api_health():
    return jsonify({"ok": True, "service": "tg-freelance-monitor"})


if __name__ == "__main__":
    if not os.path.exists(ENV_PATH):
        with open(ENV_PATH, "w", encoding="utf-8") as f:
            f.write("GEMINI_API_KEY=\nTELEGRAM_BOT_TOKEN=\nTELEGRAM_CHAT_ID=\n")

    host = os.getenv("HOST", "127.0.0.1")
    port = _parse_int(os.getenv("PORT", 5000), 5000, 1, 65535)
    # Default bind to localhost for safety when publishing; override via HOST=0.0.0.0
    app.run(host=host, port=port, debug=False)
