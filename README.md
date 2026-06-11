# World Cup 2026 Match Reminder Bot

Bot Telegram thông báo lịch thi đấu World Cup 2026 từ file dữ liệu `worldcup.txt`.

## Chức năng

- `/today`: xem lịch hôm nay
- `/tomorrow`: xem lịch ngày mai
- `/date 18/06/2026`: xem lịch theo ngày
- `/team Brazil`: xem lịch của một đội
- `/subscribe Brazil`: theo dõi một đội
- `/notify 60`: nhắc trước trận 60 phút
- `/stop`: tắt thông báo

## Dữ liệu đã xử lý

- Tổng số trận: 72
- Vòng bảng: A đến L
- File dữ liệu chuẩn hóa:
  - `data/matches.json`
  - `data/matches.csv`

## Cách chạy

### 1. Cài Python

Nên dùng Python 3.10 trở lên.

### 2. Cài thư viện

```bash
pip install -r requirements.txt
```

### 3. Tạo Telegram Bot

Vào Telegram, tìm `@BotFather`, tạo bot mới và lấy token.

### 4. Tạo file `.env`

Copy file `.env.example` thành `.env`:

```bash
cp .env.example .env
```

Điền token:

```env
BOT_TOKEN=YOUR_TELEGRAM_BOT_TOKEN
TIMEZONE=Asia/Ho_Chi_Minh
```

### 5. Chạy bot

```bash
python bot.py
```

## Ghi chú

- Bot chạy theo múi giờ Việt Nam.
- Dữ liệu hiện tại là dữ liệu tĩnh từ file bạn cung cấp.
- Nếu muốn cập nhật tỷ số tự động, cần nối thêm API bóng đá.
