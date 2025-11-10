# KinoBot - Yagona Faylga Birlashtirilgan Versiya

Ushbu loyiha dastlabki KinoBot loyihasining tozalangan, optimallashtirilgan va bitta faylga (`bot_combined.py`) birlashtirilgan versiyasidir.

## 🚀 O'rnatish va Ishga Tushirish

### 1. Talablarni O'rnatish

Loyihani ishga tushirish uchun Python 3.10+ va kerakli kutubxonalar talab qilinadi.

```bash
# Kerakli kutubxonalarni o'rnatish
pip install -r requirements.txt
```

### 2. Konfiguratsiya (.env fayli)

Botning to'g'ri ishlashi uchun maxfiy ma'lumotlarni `.env` faylida saqlash kerak. Loyiha kodida maxfiy ma'lumotlar **qat'iyan o'chirib tashlangan** va atrof-muhit o'zgaruvchilari orqali yuklanadi.

Loyihaning asosiy katalogida (ya'ni, `bot_combined.py` bilan bir joyda) `.env` nomli fayl yarating va quyidagi ma'lumotlarni kiriting:

```dotenv
# Bot tokeni. Telegramdan olingan token.
BOT_TOKEN=YOUR_BOT_TOKEN_HERE

# Admin ID. Botni boshqarish huquqiga ega foydalanuvchi IDsi.
ADMIN_ID=YOUR_TELEGRAM_USER_ID

# Bot egasining IDsi (eng yuqori huquq). Agar ADMIN_ID bilan bir xil bo'lsa, shart emas.
OWNER_ID=YOUR_TELEGRAM_USER_ID

# Majburiy obuna postlari uchun kanal username'i (masalan, @mychannel).
CHANNEL_USERNAME=@your_channel_username

# Ma'lumotlar bazasi ulanish manzili. SQLite tavsiya etiladi.
# SQLite uchun:
DATABASE_URL=sqlite+aiosqlite:///kinobot.db

# PostgreSQL uchun (agar kerak bo'lsa):
# DATABASE_URL=postgresql+asyncpg://user:password@host:port/dbname
```

### 3. Botni Ishga Tushirish

Barcha talablar o'rnatilgandan va `.env` fayli to'ldirilgandan so'ng, botni ishga tushirish mumkin:

```bash
python3 bot_combined.py
```

## 🧪 Testlarni Ishga Tushirish

Loyihaga asosiy util funksiyalar va buyruqlar uchun unit testlar qo'shilgan. Testlarni ishga tushirish uchun `pytest` ishlatiladi.

```bash
# Testlar papkasiga o'ting
cd tests

# Testlarni ishga tushirish
pytest
```

## 📝 Kod Sifati

Kod PEP 8 standartlariga mos kelishi uchun `black` va `flake8` bilan formatlangan va tekshirilgan.

```bash
# Kodni formatlash
black bot_combined.py

# Kodni linting qilish
flake8 bot_combined.py
```
