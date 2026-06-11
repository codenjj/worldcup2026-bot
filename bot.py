import json
import os
import sqlite3
from datetime import datetime, date, timedelta
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
)

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
TIMEZONE = os.getenv("TIMEZONE", "Asia/Ho_Chi_Minh")
TZ = ZoneInfo(TIMEZONE)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MATCHES_PATH = os.path.join(BASE_DIR, "data", "matches.json")
DB_PATH = os.path.join(BASE_DIR, "worldcup_bot.db")


def load_matches():
    with open(MATCHES_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


MATCHES = load_matches()


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            chat_id INTEGER PRIMARY KEY,
            favorite_team TEXT,
            notify_before_minutes INTEGER DEFAULT 60,
            subscribed INTEGER DEFAULT 1
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS sent_notifications (
            chat_id INTEGER,
            match_id INTEGER,
            notify_before_minutes INTEGER,
            PRIMARY KEY(chat_id, match_id, notify_before_minutes)
        )
    """)
    conn.commit()
    conn.close()


def upsert_user(chat_id: int, favorite_team=None, notify_before_minutes=None, subscribed=1):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT chat_id FROM users WHERE chat_id=?", (chat_id,))
    exists = cur.fetchone()

    if exists:
        if favorite_team is not None:
            cur.execute("UPDATE users SET favorite_team=? WHERE chat_id=?", (favorite_team, chat_id))
        if notify_before_minutes is not None:
            cur.execute("UPDATE users SET notify_before_minutes=? WHERE chat_id=?", (notify_before_minutes, chat_id))
        cur.execute("UPDATE users SET subscribed=? WHERE chat_id=?", (subscribed, chat_id))
    else:
        cur.execute(
            "INSERT INTO users(chat_id, favorite_team, notify_before_minutes, subscribed) VALUES (?, ?, ?, ?)",
            (chat_id, favorite_team, notify_before_minutes or 60, subscribed),
        )

    conn.commit()
    conn.close()


def get_users():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT chat_id, favorite_team, notify_before_minutes, subscribed FROM users WHERE subscribed=1")
    rows = cur.fetchall()
    conn.close()
    return rows


def already_sent(chat_id, match_id, minutes):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT 1 FROM sent_notifications WHERE chat_id=? AND match_id=? AND notify_before_minutes=?",
        (chat_id, match_id, minutes),
    )
    ok = cur.fetchone() is not None
    conn.close()
    return ok


def mark_sent(chat_id, match_id, minutes):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "INSERT OR IGNORE INTO sent_notifications(chat_id, match_id, notify_before_minutes) VALUES (?, ?, ?)",
        (chat_id, match_id, minutes),
    )
    conn.commit()
    conn.close()


def parse_match_datetime(match):
    if not match.get("datetime_vn"):
        return None
    return datetime.strptime(match["datetime_vn"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=TZ)


def match_team_text(match):
    return f"{match['home_team']} vs {match['away_team']}"


def format_match(match):
    status = match.get("status")
    line1 = f"🏆 {match['group']} | {match_team_text(match)}"

    if status == "finished":
        score = f"{match.get('home_score', '')}-{match.get('away_score', '')}"
        return (
            f"{line1}\n"
            f"📅 {match['day_of_week']}, {match['date']}\n"
            f"✅ Kết thúc: {score}"
        )

    return (
        f"{line1}\n"
        f"📅 {match['day_of_week']}, {match['date']} | ⏰ {match['time_vn']} VN\n"
        f"🔎 Mã đội: {match['home_code']} - {match['away_code']}"
    )


def format_matches(title, items):
    if not items:
        return f"{title}\n\nKhông có trận nào."
    body = "\n\n".join(format_match(m) for m in items)
    return f"{title}\n\n{body}"


def matches_by_date(date_iso):
    return [
        m for m in MATCHES
        if m["date_iso"] == date_iso
    ]


def search_by_team(keyword):
    kw = keyword.lower().strip()
    return [
        m for m in MATCHES
        if kw in m["home_team"].lower()
        or kw in m["away_team"].lower()
        or kw == m["home_code"].lower()
        or kw == m["away_code"].lower()
    ]


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    upsert_user(chat_id)

    text = (
        "Xin chào! Mình là World Cup 2026 Bot.\n\n"
        "Các lệnh dùng nhanh:\n"
        "/today - Lịch hôm nay\n"
        "/tomorrow - Lịch ngày mai\n"
        "/date 18/06/2026 - Xem lịch theo ngày\n"
        "/team Brazil - Xem lịch của một đội\n"
        "/subscribe Brazil - Theo dõi một đội\n"
        "/notify 60 - Nhắc trước trận 60 phút\n"
        "/stop - Tắt thông báo"
    )
    await update.message.reply_text(text)


async def today(update: Update, context: ContextTypes.DEFAULT_TYPE):
    now = datetime.now(TZ).date()
    items = matches_by_date(now.isoformat())
    await update.message.reply_text(format_matches("📌 Lịch thi đấu hôm nay", items))


async def tomorrow(update: Update, context: ContextTypes.DEFAULT_TYPE):
    d = datetime.now(TZ).date() + timedelta(days=1)
    items = matches_by_date(d.isoformat())
    await update.message.reply_text(format_matches("📌 Lịch thi đấu ngày mai", items))


async def date_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Dùng: /date 18/06/2026")
        return

    raw = context.args[0].strip()
    try:
        d = datetime.strptime(raw, "%d/%m/%Y").date()
    except ValueError:
        await update.message.reply_text("Sai định dạng. Dùng dạng: /date 18/06/2026")
        return

    items = matches_by_date(d.isoformat())
    await update.message.reply_text(format_matches(f"📌 Lịch ngày {raw}", items))


async def team(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Dùng: /team Brazil hoặc /team BRA")
        return

    keyword = " ".join(context.args)
    items = search_by_team(keyword)
    await update.message.reply_text(format_matches(f"🔎 Lịch của đội: {keyword}", items))


async def subscribe(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Dùng: /subscribe Brazil hoặc /subscribe BRA")
        return

    chat_id = update.effective_chat.id
    keyword = " ".join(context.args).strip()
    items = search_by_team(keyword)

    if not items:
        await update.message.reply_text("Không tìm thấy đội này trong dữ liệu.")
        return

    upsert_user(chat_id, favorite_team=keyword, subscribed=1)
    await update.message.reply_text(
        f"✅ Đã theo dõi đội: {keyword}\n"
        f"Bot sẽ nhắc trước trận theo thời gian bạn cài bằng /notify."
    )


async def notify(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Dùng: /notify 60, nghĩa là nhắc trước 60 phút.")
        return

    try:
        minutes = int(context.args[0])
        if minutes <= 0 or minutes > 1440:
            raise ValueError
    except ValueError:
        await update.message.reply_text("Số phút phải nằm trong khoảng 1 đến 1440.")
        return

    chat_id = update.effective_chat.id
    upsert_user(chat_id, notify_before_minutes=minutes, subscribed=1)
    await update.message.reply_text(f"✅ Đã cài nhắc trước trận {minutes} phút.")


async def stop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    upsert_user(chat_id, subscribed=0)
    await update.message.reply_text("Đã tắt thông báo. Dùng /start hoặc /subscribe để bật lại.")


async def check_notifications(context: ContextTypes.DEFAULT_TYPE):
    now = datetime.now(TZ)

    for chat_id, favorite_team, minutes, subscribed in get_users():
        if not subscribed:
            continue

        for match in MATCHES:
            if match.get("status") == "finished":
                continue

            match_dt = parse_match_datetime(match)
            if not match_dt:
                continue

            delta_minutes = (match_dt - now).total_seconds() / 60

            if 0 <= delta_minutes <= minutes:
                if already_sent(chat_id, match["id"], minutes):
                    continue

                if favorite_team:
                    team_matches = search_by_team(favorite_team)
                    team_match_ids = {m["id"] for m in team_matches}
                    if match["id"] not in team_match_ids:
                        continue

                message = (
                    f"⏰ Sắp có trận đấu sau khoảng {int(delta_minutes)} phút\n\n"
                    f"{format_match(match)}"
                )

                try:
                    await context.bot.send_message(chat_id=chat_id, text=message)
                    mark_sent(chat_id, match["id"], minutes)
                except Exception as exc:
                    print(f"Không gửi được thông báo cho {chat_id}: {exc}")


def main():
    if not BOT_TOKEN:
        raise RuntimeError("Thiếu BOT_TOKEN. Hãy tạo file .env từ .env.example rồi điền token.")

    init_db()

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("today", today))
    app.add_handler(CommandHandler("tomorrow", tomorrow))
    app.add_handler(CommandHandler("date", date_cmd))
    app.add_handler(CommandHandler("team", team))
    app.add_handler(CommandHandler("subscribe", subscribe))
    app.add_handler(CommandHandler("notify", notify))
    app.add_handler(CommandHandler("stop", stop))

    app.job_queue.run_repeating(check_notifications, interval=60, first=5)

    print("World Cup 2026 Bot đang chạy...")
    app.run_polling()


if __name__ == "__main__":
    main()
