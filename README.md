# rubika-data-agent

یک agent واحد با Mistral Agents SDK که از طریق ربات روبیکا در گروه‌ها و چت‌های روبیکا پیام و فایل می‌فرستد.
توکن بات در فایل `.env` محلی نگه داشته می‌شود و هرگز در کد یا چت ثبت نمی‌شود.

## امکان‌ها

- دریافت پیام از روبیکا با Long Polling (`getUpdates`) و پاسخ با `sendMessage`
- یک session جدا برای هر چت/گروه؛ حافظه در طول گفت‌وگو حفظ می‌شود و در `sessions.json` ذخیره می‌شود
- ابزارهای agent: `send_message` و `send_file` — ارسال به چت جاری یا یک `chat_id` مشخص
- `/new` برای پاک کردن حافظه یک چت
- بدون sandbox و code interpreter: فقط همین دو ابزار قطعی در اختیار مدل است

## راه‌اندازی

### پیش‌نیازها

- Python 3.12 و [uv](https://docs.astral.sh/uv/)
- [Mistral CLI](https://docs.mistral.ai/studio/mistral-cli)
- یک بات ساخته‌شده با **BotFather@** در روبیکا و توکن آن. در تنظیمات بات، گزینه «دریافت همه پیام‌های کانال و گروه» را فعال کنید تا پیام‌های گروه‌ها را دریافت کند.

### نصب

```bash
cp .env.example .env
# سپس MISTRAL_API_KEY و RUBIKA_BOT_TOKEN را در .env پر کنید
uv sync
```

### اجرا (دو ترمینال)

```bash
# ترمینال ۱: agent
mistral agents serve

# ترمینال ۲: relay روبیکا
uv run --env-file .env python relay.py
```

### استفاده

پیام `/start` یا هر پیام دیگری به بات در روبیکا بفرستید. برای ارسال به گروه دیگر، `chat_id` آن گروه را در درخواست بنویسید. برای شروع گفت‌وگوی تازه در یک چت، `/new` بفرستید.

برای سنجش توکن به‌تنهایی:

```bash
uv run --env-file .env python -c "import asyncio; from agent.rubika_api import get_me; print(asyncio.run(get_me()))"
```

## ساخت exe ویندوز (اختیاری)

در حالت عادی agent با `mistral agents serve` اجرا می‌شود. فایل exe همه‌چیز را در یک فرآیند اجرا می‌کند (agent در-process + relay) و به `mistral agents serve` نیاز ندارد. در حالت exe، حافظه sessionها با restart پاک می‌شود.

```bash
uv sync --extra exe
uv run python build_exe.py
```

خروجی: `dist/rubika-relay.exe`. سپس فایل `.env` (با `MISTRAL_API_KEY` و `RUBIKA_BOT_TOKEN`) را کنار exe بگذارید و exe را اجرا کنید.

برای اجرا بدون exe ولی در-process، متغیر `AGENT_IN_PROCESS=1` را در `.env` بگذارید.

اگر در build خطا گرفتید، پیغام خطا را بفرستید تا کانفیگ را اصلاح کنم.

## تست‌های واحد

```bash
uv run pytest
```

HTTP در تست‌ها mock شده است؛ برای اجرا به توکن واقعی نیاز نیست.

## ساختار

- `agent/main.py`: تعریف agent و ابزارها
- `agent/rubika_api.py`: کلاینت Rubika Bot API (`https://botapi.rubika.ir/v3/{token}/{method}`)
- `relay.py`: Long Polling و route کردن sessionها
- `tests/`: تست‌ها با HTTP mocked

## امنیت

- `.env` و `sessions.json` در `.gitignore` هستند؛ توکن را commit نکنید.
- ارسال فایل از مسیر `requestSendFile` → آپلود → `sendFile` انجام می‌شود و مسیر فایل روی سرور بات است.
