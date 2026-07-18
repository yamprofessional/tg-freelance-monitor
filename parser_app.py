#!/usr/bin/env python3
"""
Telegram Freelance Monitor — Parser Application

Отдельное приложение-парсер: обходит Telegram-каналы, фильтрует
заказы/вакансии, пишет в SQLite и шлёт уведомления в Telegram-бот.

Запуск:
  python3 parser_app.py              # непрерывный режим (каждые 10 мин)
  python3 parser_app.py --once       # один проход и выход
  python3 parser_app.py --interval 5 # интервал в минутах
"""

from __future__ import annotations

import argparse
import logging
import os
import signal
import sys
import time
from datetime import datetime

from dotenv import load_dotenv

# Корень проекта = директория этого файла
APP_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(APP_DIR)
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)

load_dotenv(os.path.join(APP_DIR, ".env"), override=True)

from database import init_db  # noqa: E402
from scraper import scrape_all  # noqa: E402

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
LOG_FORMAT = "%(asctime)s [%(levelname)s] %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def setup_logging(verbose: bool = False) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format=LOG_FORMAT,
        datefmt=DATE_FORMAT,
        handlers=[logging.StreamHandler(sys.stdout)],
    )
    # Чуть тише сторонние библиотеки
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("requests").setLevel(logging.WARNING)


log = logging.getLogger("parser")

# ---------------------------------------------------------------------------
# Graceful shutdown
# ---------------------------------------------------------------------------
_shutdown = False


def _handle_signal(signum, _frame):
    global _shutdown
    name = signal.Signals(signum).name
    log.info("Получен сигнал %s — завершаю после текущего цикла...", name)
    _shutdown = True


# ---------------------------------------------------------------------------
# Core loop
# ---------------------------------------------------------------------------
def run_once() -> int:
    """Один полный проход по всем каналам. Возвращает число новых релевантных."""
    log.info("=== Старт цикла парсинга ===")
    started = time.monotonic()
    try:
        added = scrape_all()
    except Exception:
        log.exception("Критическая ошибка во время scrape_all()")
        return 0
    elapsed = time.monotonic() - started
    log.info(
        "=== Цикл завершён: +%s новых релевантных за %.1f с ===",
        added,
        elapsed,
    )
    return added


def run_loop(interval_minutes: float) -> None:
    """Бесконечный цикл с паузой interval_minutes между проходами."""
    interval_sec = max(30.0, interval_minutes * 60.0)
    log.info(
        "Парсер-приложение запущено. Интервал: %.1f мин (%.0f с). Ctrl+C для выхода.",
        interval_minutes,
        interval_sec,
    )

    cycle = 0
    while not _shutdown:
        cycle += 1
        log.info("Цикл #%s · %s", cycle, datetime.now().strftime("%H:%M:%S"))
        run_once()

        if _shutdown:
            break

        log.info("Следующий проход через %.1f мин...", interval_minutes)
        # Спим короткими шагами, чтобы быстрее реагировать на SIGTERM
        deadline = time.monotonic() + interval_sec
        while time.monotonic() < deadline and not _shutdown:
            time.sleep(min(1.0, deadline - time.monotonic()))

    log.info("Парсер-приложение остановлено.")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="parser_app",
        description="Telegram Freelance Monitor — standalone parser application",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Выполнить один проход по каналам и выйти",
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=10.0,
        metavar="MIN",
        help="Интервал между циклами в минутах (по умолчанию: 10)",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Подробный (DEBUG) лог",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    setup_logging(verbose=args.verbose)

    signal.signal(signal.SIGINT, _handle_signal)
    signal.signal(signal.SIGTERM, _handle_signal)

    log.info("Инициализация БД...")
    init_db()

    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if token and chat_id:
        log.info("Telegram-уведомления: включены (chat_id=%s)", chat_id)
    else:
        log.warning(
            "Telegram-уведомления: выключены "
            "(задайте TELEGRAM_BOT_TOKEN и TELEGRAM_CHAT_ID в .env)"
        )

    if args.once:
        run_once()
        return 0

    run_loop(interval_minutes=args.interval)
    return 0


if __name__ == "__main__":
    sys.exit(main())
