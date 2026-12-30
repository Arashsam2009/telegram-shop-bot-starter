# ربات فروشگاهی تلگرام (Telegram Shop Bot Starter)

یک استارتر ساده و متن‌باز برای ساخت ربات فروشگاه در تلگرام با پایتون؛
بدون هیچ کتابخانهٔ خارجی — فقط کتابخانهٔ استاندارد پایتون
(`urllib` برای Bot API، `sqlite3` برای سفارش‌ها و `unittest` برای تست‌ها).
برای یادگیری و شروع یک فروشگاه کوچک طراحی شده و رابط کاربری آن فارسی است.

## امکانات

- 📦 کاتالوگ محصولات از فایل JSON (`data/products.json`) — بدون تغییر کد، محصولات را ویرایش کنید
- 🛒 سبد خرید جدا برای هر کاربر: افزودن، حذف، نمایش و خالی‌کردن، همراه با جمع کل
- 🧾 ثبت سفارش با خلاصهٔ خرید و ذخیره در دیتابیس SQLite (`data/orders.db`)
- 🔔 اطلاع‌رسانی سفارش جدید به مدیر فروشگاه (در صورت تنظیم `ADMIN_CHAT_ID`)
- 🧪 تست‌های آفلاین با `unittest` — بدون توکن و بدون اینترنت
- 🐳 `Dockerfile` و `docker-compose.yml` آماده برای اجرا روی سرور

## دستورهای ربات

| دستور | کاربرد |
|---|---|
| `/start` یا `/help` | خوش‌آمد و راهنما |
| `/catalog` | نمایش محصولات و قیمت‌ها |
| `/add <کد محصول> [تعداد]` | افزودن محصول به سبد خرید (مثال: `/add notebook 2`) |
| `/remove <کد محصول> [تعداد]` | حذف محصول از سبد خرید |
| `/cart` | نمایش سبد خرید و جمع کل |
| `/clear` | خالی‌کردن سبد خرید |
| `/checkout` | ثبت سفارش |

## راه‌اندازی

پیش‌نیاز: پایتون ۳٫۱۰ یا جدیدتر. هیچ پکیجی لازم نیست نصب شود.

### ۱. ساخت ربات در BotFather

1. در تلگرام به [@BotFather](https://t.me/BotFather) پیام دهید.
2. دستور `/newbot` را بفرستید و یک نام و نام کاربری برای ربات انتخاب کنید.
3. توکنی که BotFather می‌دهد را نگه دارید؛ این توکن مثل رمز عبور ربات است و نباید منتشر شود.

### ۲. تنظیم متغیرهای محیطی

```bash
cp .env.example .env
```

سپس فایل `.env` را ویرایش کنید:

| متغیر | توضیح |
|---|---|
| `BOT_TOKEN` | توکن ربات از BotFather (اجباری) |
| `ADMIN_CHAT_ID` | شناسهٔ چتی که اعلان سفارش جدید را می‌گیرد (اختیاری؛ خالی بماند فقط در لاگ ثبت می‌شود) |
| `PRODUCTS_PATH` | مسیر فایل محصولات (پیش‌فرض: `data/products.json`) |
| `DATABASE_PATH` | مسیر دیتابیس سفارش‌ها (پیش‌فرض: `data/orders.db`) |

برای پیدا کردن `ADMIN_CHAT_ID` خودتان: یک بار به رباتتان پیام دهید، سپس
آدرس `https://api.telegram.org/bot<توکن>/getUpdates` را در مرورگر باز کنید و
مقدار `chat.id` را بردارید.

> ⚠️ فایل `.env` در `.gitignore` قرار دارد؛ هرگز توکن واقعی را کامیت نکنید.

### ۳. اجرا

```bash
python3 main.py
```

ربات با روش long polling پیام‌ها را می‌گیرد؛ تا وقتی برنامه در حال اجراست
به پیام‌ها پاسخ می‌دهد. با `Ctrl+C` متوقفش کنید.

### اجرا با داکر (اختیاری)

```bash
docker compose up -d --build
```

دیتابیس سفارش‌ها در پوشهٔ `data/` روی میزبان ذخیره می‌شود و با ری‌استارت کانتینر از بین نمی‌رود.

## تست‌ها

تست‌ها کاملاً آفلاین اجرا می‌شوند و به توکن یا اینترنت نیاز ندارند:

```bash
python3 -m unittest discover -s tests -v
```

## شخصی‌سازی کاتالوگ

محصولات در `data/products.json` تعریف می‌شوند. هر محصول این فیلدها را دارد:

```json
{
  "id": "notebook",
  "name": "دفتر یادداشت",
  "price": 120000,
  "description": "دفتر ۱۰۰ برگ با جلد سخت",
  "stock": 20
}
```

- `id`: کد یکتای محصول که کاربر در دستور `/add` می‌نویسد (انگلیسی و بدون فاصله)
- `name`: نام نمایشی محصول
- `price`: قیمت به **تومان**، به‌صورت عدد صحیح
- `description`: توضیح کوتاه (اختیاری)
- `stock`: موجودی انبار (اختیاری؛ اگر باشد، سبد خرید از آن بیشتر نمی‌شود)

بعد از ویرایش فایل، ربات را ری‌استارت کنید تا کاتالوگ جدید خوانده شود.
سفارش‌های قبلی در دیتابیس با نام و قیمت زمان خرید ذخیره شده‌اند و با تغییر
کاتالوگ عوض نمی‌شوند.

## ساختار پروژه

```
.
├── main.py                  # نقطهٔ شروع: long polling تلگرام
├── app/
│   ├── catalog.py           # مدل محصول و خواندن کاتالوگ از JSON
│   ├── cart.py              # سبد خرید هر کاربر
│   ├── orders.py            # ذخیرهٔ سفارش‌ها در SQLite
│   ├── bot.py               # منطق گفت‌وگو و متن‌های فارسی
│   ├── telegram_client.py   # ارتباط با Bot API (urllib) و اعلان مدیر
│   └── config.py            # خواندن تنظیمات از محیط / فایل .env
├── data/
│   └── products.json        # کاتالوگ نمونهٔ فارسی
├── tests/                   # تست‌های unittest (آفلاین)
├── .env.example             # نمونهٔ متغیرهای محیطی (بدون مقدار واقعی)
├── Dockerfile
└── docker-compose.yml
```

منطق فروشگاه (`catalog`، `cart`، `orders` و `bot`) از لایهٔ ارتباطی تلگرام
جدا است؛ به همین دلیل بدون شبکه هم قابل تست است و می‌توانید بعداً آن را به
هر فریم‌ورک یا رابط دیگری وصل کنید.

## توسعه و درآمدزایی

این استارتر نقطهٔ شروع است. ایده‌هایی برای ادامهٔ مسیر:

- افزودن دکمه‌های شیشه‌ای (inline keyboard) برای انتخاب محصول
- اتصال درگاه پرداخت و تأیید خودکار پرداخت
- گرفتن آدرس و شمارهٔ تماس هنگام ثبت سفارش
- پنل مدیریت برای دیدن سفارش‌ها و تغییر وضعیت آن‌ها
- ارائهٔ نسخهٔ شخصی‌سازی‌شدهٔ ربات به فروشگاه‌های کوچک به‌عنوان خدمت

بخش قیمت‌گذاری و شرایط ارائهٔ خدمات شخصی‌سازی را می‌توانید اینجا، متناسب با
کسب‌وکار خودتان، اضافه کنید.

## مجوز

MIT — برای جزئیات فایل [LICENSE](LICENSE) را ببینید.

---

## English summary

A beginner-friendly, open-source Telegram shop bot starter in Python using
**only the standard library** (`urllib` for the Bot API long polling,
`sqlite3` for orders, `unittest` for tests). The bot UI is in Persian.

Features: product catalog loaded from `data/products.json`, per-user cart
(add / remove / list / clear with totals), checkout with an order summary
saved to SQLite, and an optional admin notification via `ADMIN_CHAT_ID`
(log-only when unset).

Quick start:

```bash
cp .env.example .env   # put your BotFather token in BOT_TOKEN
python3 main.py        # run the bot (long polling)
python3 -m unittest discover -s tests -v   # offline tests, no token needed
```

Commands: `/start`, `/catalog`, `/add <code> [qty]`, `/remove <code>`,
`/cart`, `/clear`, `/checkout`, `/help`. Prices in the sample catalog are
integer amounts in تومان (toman). Docker and docker-compose files are
included. Licensed under MIT.


---

## حمایت و سفارش نسخه Pro

این پروژه رایگان و متن‌باز است. برای نصب و راه‌اندازی برای فروشگاه شما، اتصال درگاه پرداخت، پنل مدیریت و شخصی‌سازی ربات، قیمت‌های شروع:

| خدمت | قیمت |
|---|---|
| نصب و راه‌اندازی ربات برای فروشگاه شما | ۳۹ USDT |
| راه‌اندازی + اتصال درگاه پرداخت | ۷۹ USDT |
| شخصی‌سازی کامل (قابلیت سفارشی) | از ۱۴۹ USDT |
| پشتیبانی ماهانه | ۱۹ USDT / ماه |

برای سفارش اول یک Issue باز کنید تا جزئیات را توافق کنیم؛ بعد پرداخت با USDT انجام می‌شود.

- **شبکه:** فقط BNB Chain (BEP20) — روی شبکه‌ی دیگری نفرستید، چون قابل بازیابی نیست.
- **آدرس USDT (BEP20):** `0x03F66F98A4f40FCCf3635dC67C055cf47Ec0153B`

حمایت مالی داوطلبانه هم به همین آدرس ممکن است. ممنون از حمایتتان! 🙏

## Support & Pro orders

This project is free and open source. For Pro/custom work, please open an Issue first so we can agree on scope and price before payment.

- **Network:** BNB Chain (BEP20) only — do not send on any other network.
- **USDT (BEP20) address:** `0x03F66F98A4f40FCCf3635dC67C055cf47Ec0153B`

Voluntary tips to the same address are welcome. Thank you!
