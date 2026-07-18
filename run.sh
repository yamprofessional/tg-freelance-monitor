#!/bin/bash
# Telegram Freelance Monitor — helper launcher
# Web (Flask) and Parser are separate applications.
set -e
cd "$(dirname "$0")"

case "${1:-help}" in
  web)
    echo "============================================="
    echo "🌐 Web dashboard: http://127.0.0.1:5000"
    echo "============================================="
    exec python3 app.py
    ;;
  parser)
    echo "============================================="
    echo "🔍 Parser application (continuous mode)"
    echo "============================================="
    exec python3 parser_app.py --interval "${2:-10}"
    ;;
  parser-once)
    echo "🔍 One-shot scrape..."
    exec python3 parser_app.py --once
    ;;
  both)
    echo "Starting parser in background + web in foreground..."
    python3 parser_app.py --interval 10 &
    PARSER_PID=$!
    trap 'kill $PARSER_PID 2>/dev/null' EXIT INT TERM
    echo "Parser PID: $PARSER_PID"
    echo "👉 http://127.0.0.1:5000"
    exec python3 app.py
    ;;
  *)
    cat <<'EOF'
Usage: ./run.sh <command>

  web           Start Flask dashboard only (port 5000)
  parser [N]    Start parser app (loop every N minutes, default 10)
  parser-once   Run one scrape cycle and exit
  both          Parser in background + web in foreground

Production (systemd user units):
  systemctl --user start tg-freelance-monitor.service   # web
  systemctl --user start tg-freelance-parser.service    # parser
  systemctl --user enable --now tg-freelance-parser.service
EOF
    ;;
esac
