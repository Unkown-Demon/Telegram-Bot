# Telegram Botni Bepul Hostingga Joylash Bo'yicha Qo'llanma

Sizning botingiz kodi Render yoki Railway kabi bepul hosting xizmatlariga joylash uchun tayyorlandi. Ma'lumotlar bazasi (Database) PostgreSQL o'rniga bepul tariflarga mos keladigan **SQLite** (faylga asoslangan) ga o'tkazildi.

**Muhim Eslatma:** SQLite faylga asoslangan bo'lgani uchun, bepul hosting xizmatlarida (masalan, Render Free Tier) bot har qayta ishga tushirilganda (odatda kuniga bir necha marta sodir bo'ladi) ma'lumotlar bazasi (kinobot.db fayli) **o'chib ketishi** mumkin. Bu bepul hostingning cheklovi. Agar ma'lumotlarning saqlanishi muhim bo'lsa, pullik hosting yoki bepul PostgreSQL/MySQL xizmatlaridan foydalanish tavsiya etiladi.

## 1-Qadam: Loyihani Yuklash (Upload)

1.  **kinobot_project.zip** faylini kompyuteringizga yuklab oling.
2.  GitHub, GitLab yoki Bitbucket kabi biror kod omboriga (repository) yangi loyiha yarating va yuklab olgan fayl ichidagi barcha narsani (papka emas, ichidagi fayllarni) o'sha omborga yuklang.

## 2-Qadam: Hostingni Sozlash (Render misolida)

Render bepul hosting uchun yaxshi tanlovdir.

1.  Render veb-saytiga kiring va hisobingizga kiring.
2.  "New" tugmasini bosing va "Web Service" ni tanlang.
3.  **1-Qadam**da yuklagan GitHub/GitLab omboringizni bog'lang.
4.  Quyidagi sozlamalarni kiriting:
    *   **Name:** Botingiz uchun nom tanlang (masalan, `kinobot-uz`).
    *   **Region:** Sizga yaqin bo'lgan regionni tanlang.
    *   **Branch:** `main` yoki siz foydalangan branch.
    *   **Root Directory:** Bo'sh qoldiring.
    *   **Runtime:** `Python 3`
    *   **Build Command:** `pip install -r requirements.txt`
    *   **Start Command:** `python3 main.py`
    *   **Instance Type:** **Free** ni tanlang.

## 3-Qadam: Atrof-muhit O'zgaruvchilari (Environment Variables)

Render sozlamalarida "Environment" bo'limiga o'ting va quyidagi o'zgaruvchilarni qo'shing:

| Kalit (Key) | Qiymat (Value) | Izoh |
| :--- | :--- | :--- |
| `BOT_TOKEN` | `8348132831:AAG01xmP3ynNvnhw8HO5X6U_OUeJauzPlpk` | Sizning bot tokeningiz. |
| `OWNER_ID` | `6449062807` | **@lxgxvg** username'ingizga tegishli raqamli ID. Uni @userinfobot orqali bilib olishingiz mumkin. **Bu juda muhim!** |
| `DATABASE_URL` | `sqlite+aiosqlite:///kinobot.db` | SQLite ulanish satri. |
| `CHANNEL_USERNAME` | `@test_channel` | Majburiy obuna kanali (agar ishlatilsa). |

## 4-Qadam: Ishga Tushirish

1.  Barcha sozlamalarni kiritgandan so'ng, "Create Web Service" tugmasini bosing.
2.  Render loyihani yuklab oladi, kerakli paketlarni o'rnatadi va botni ishga tushiradi.
3.  Loglarni kuzatib boring. Agar "Bot started" kabi xabarni ko'rsangiz, bot ishga tushgan bo'ladi.

Endi siz botingizni Telegramda sinab ko'rishingiz mumkin. Agar muammo yuzaga kelsa, Render loglarini tekshiring.

**Eslatma:** Loyiha ichidagi `.env` fayli faqat mahalliy (local) sinov uchun mo'ljallangan. Hostingda esa **Environment Variables** dan foydalanish kerak. Men sizga taqdim etayotgan zip fayl ichida `.env` fayli ham mavjud, lekin u faqat namuna sifatida qoldirildi. Hostingda **Environment Variables** ustunlik qiladi.
