# UPGRADE NOTES (YANGILANISH QAYDLARI)

Ushbu hujjat dastlabki bot loyihasidan `bot_combined.py` yagona fayliga o'tishda amalga oshirilgan asosiy o'zgartirishlar va yaxshilanishlarni o'z ichiga oladi.

## 1. Kodni Birlashtirish va Tozalash

| O'zgartirish | Izoh |
| :--- | :--- |
| **Yagona Fayl** | Barcha modullar (`main.py`, `config.py`, `database.py`, `admin.py`, `user_handlers.py`, `keyboards.py`, `filters.py`, `utils.py`) **`bot_combined.py`** nomli yagona faylga birlashtirildi. |
| **Sirlarni O'chirish** | Barcha maxfiy ma'lumotlar (token, DB URL) koddan olib tashlandi va `.env` orqali `os.getenv()` yordamida yuklanishga o'tkazildi. Kod ichidagi qiymatlar `"<REMOVED_FROM_REPO>"` bilan almashtirildi. |
| **Database Refactoring** | `database.py` dagi `pg_insert` importi umumiy `sqlalchemy.exc.IntegrityError` bilan almashtirildi, bu **SQLite** bilan ham ishlash imkonini beradi. |
| **Kod Sifati** | Barcha kod **Type Hints (PEP 484)**, **Docstrings** va izohlar bilan boyitildi. |

## 2. Yangi Funksiyalar va Yaxshilanishlar

| Funksiya | Izoh |
| :--- | :--- |
| **Lokalizatsiya** | Oddiy in-memory lug'at asosida **O'zbek (uz)** va **Ingliz (en)** tillari uchun lokalizatsiya tizimi qo'shildi. |
| **Owner ID** | `config` ga `OWNER_ID` qo'shildi. Bu `ADMIN_ID` dan yuqori bo'lgan, eng yuqori huquqli foydalanuvchini belgilash imkonini beradi. |
| **Graceful Shutdown** | `asyncio.run(main())` blokiga `SIGINT` va `SIGTERM` signallarini tutish uchun **graceful shutdown** mexanizmi qo'shildi. |
| **Validatsiya** | `validate_movie_code` va `validate_rating` kabi util funksiyalar qo'shildi. |
| **Xatolarni Tutish** | `try...except` bloklari kengaytirildi, ayniqsa DB operatsiyalari va Telegram API chaqiruvlarida `logging` moduli yordamida xatolar qayd etiladi. |
| **Progress Bar** | Rassilka funksiyasiga progress bar (`create_progress_bar`) qo'shildi. |
| **Inline Mode** | Inline qidiruv funksiyasi saqlanib qoldi va optimallashtirildi. |

## 3. Admin Panel Yaxshilanishlari

| O'zgartirish | Izoh |
| :--- | :--- |
| **FSM Holatlari** | `AdminStates` va `UserStates` FSM holatlari aniqroq nomlandi va tartibga solindi. |
| **Admin Tekshiruvi** | `IsAdmin` filtrlari `IsOwner` filtri bilan kengaytirildi. |
| **Kino Qo'shish Oqimi** | Kino qo'shish jarayoni 11 bosqichga bo'lingan holda to'liq saqlanib qoldi va har bir bosqichda kiritilgan ma'lumotlarning validatsiyasi kuchaytirildi. |
| **Statistika** | Admin panelidagi statistika hisoboti yanada batafsil ma'lumotlarni o'z ichiga oladi (aktiv foydalanuvchilar, top kinolar). |
