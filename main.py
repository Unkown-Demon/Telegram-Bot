import asyncio
import logging
import os
import re
from datetime import datetime, timedelta
from typing import Optional, Sequence, Tuple, Dict, Any, List

from aiogram import Bot, Dispatcher, F, Router
from aiogram.types import (
    Message,
    CallbackQuery,
    BotCommand,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineQuery,
    InlineQueryResultArticle,
    InputTextMessageContent,
)
from aiogram.filters import CommandStart, Command, BaseFilter, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder
from asyncio import sleep
from dataclasses import dataclass
from dotenv import load_dotenv
from sqlalchemy import (
    BigInteger,
    String,
    select,
    delete,
    func,
    Integer,
    Float,
    DateTime,
    Text,
    Index,
    ForeignKey,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession



from sqlalchemy.exc import IntegrityError, SQLAlchemyError

# --- 1. Configuration and Logging ---

# Load environment variables from .env file
load_dotenv()

# Setup Logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@dataclass
class Config:
    """Bot konfiguratsiya sozlamalari"""

    # Bot
    BOT_TOKEN: str = os.getenv("8348132831:AAG01xmP3ynNvnhw8HO5X6U_OUeJauzPlpk", "<REMOVED_FROM_REPO>")
    ADMIN_ID: int = int(os.getenv("6449062807", 0))
    OWNER_ID: int = int(
        os.getenv("6449062807", ADMIN_ID)
    )  # New: Owner ID for ultimate control

    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///kinobot.db")

    # Channel
    CHANNEL_USERNAME: str = os.getenv("ccblka07", "@ccblka07")
    MAX_CHANNELS: int = 5

    # Features
    ENABLE_STATISTICS: bool = True
    ENABLE_RATINGS: bool = True
    ENABLE_SEARCH: bool = True
    CACHE_TTL: int = 3600

    # Limits
    MAX_BROADCAST_RATE: float = 0.03

    # Localization (New: Default to Uzbek, English added)
    DEFAULT_LANG: str = "uz"

    # Owner handle for documentation (as requested by user)
    OWNER_HANDLE: str = "@lxgxvg"


config = Config()

# --- 2. Localization (New Feature) ---

# Simple in-memory localization dictionary
# Key: (language_code, message_key)
# Value: message_text
LOCALE: Dict[Tuple[str, str], str] = {
    # Uzbek (uz)
    (
        "uz",
        "welcome",
    ): "👋 Xush kelibsiz, {name}!\n\n🎬 Bu bot orqali siz minglab kinolarni tomosha qilishingiz mumkin.\n\n📝 Quyidagi tugmalardan foydalaning yoki kino kodini kiriting.",
    (
        "uz",
        "force_sub_welcome",
    ): "👋 Xush kelibsiz!\n\nBotdan foydalanish uchun quyidagi kanallarga obuna bo'ling:",
    (
        "uz",
        "force_sub_check",
    ): "✅ Ajoyib! Barcha kanallarga obuna bo'lgansiz.\n\nEndi kino kodini kiriting yoki quyidagi tugmalardan foydalaning.",
    ("uz", "force_sub_not_ok"): "❌ Hali barcha kanallarga obuna bo'lmadingiz!",
    (
        "uz",
        "movie_not_found",
    ): "❌ <code>{code}</code> kodli kino topilmadi.\n\n🔍 Qidirish tugmasidan foydalaning yoki to'g'ri kodni kiriting.",
    ("uz", "invalid_code_format"): "❌ Noto'g'ri kod formati!",
    (
        "uz",
        "error_sending_movie",
    ): "❌ Kino yuborishda xatolik yuz berdi. Iltimos qayta urinib ko'ring.",
    ("uz", "search_prompt"): "🔍 Qidiruv\n\nKino nomini yoki janrini kiriting:",
    ("uz", "search_too_short"): "❌ Kamida 2 ta belgi kiriting!",
    (
        "uz",
        "search_no_results",
    ): "❌ '{query}' bo'yicha hech narsa topilmadi.\n\n💡 Maslahat: Boshqa so'z yoki janr bilan qidiring.",
    ("uz", "top_movies_title"): "🏆 Top 10 kinolar",
    ("uz", "new_movies_title"): "🆕 Yangi qo'shilgan kinolar",
    ("uz", "user_stats_title"): "📊 Sizning statistikangiz",
    ("uz", "global_stats_title"): "🌍 Umumiy statistika",
    (
        "uz",
        "help_message",
    ): "ℹ️ <b>Bot haqida ma'lumot</b>\n\nBu bot orqali siz minglab kinolarni bepul tomosha qilishingiz mumkin.\n\n<b>Qanday foydalanish:</b>\n1️⃣ Kino kodini kiriting\n2️⃣ Yoki qidirish tugmasidan foydalaning\n3️⃣ Top va yangi kinolarni ko'ring\n\n<b>Buyruqlar:</b>\n/start - Botni ishga tushirish\n/search - Kino qidirish\n/top - Top kinolar\n/new - Yangi kinolar\n/stats - Statistika\n/help - Yordam\n\n❓ Savollar bo'lsa admin bilan bog'laning.",
    (
        "uz",
        "rate_prompt",
    ): "⭐️ Kinoga baho bering:\n\n1 ⭐️ - Juda yomon\n2 ⭐️ - Yomon\n3 ⭐️ - O'rtacha\n4 ⭐️ - Yaxshi\n5 ⭐️ - A'lo!",
    (
        "uz",
        "rate_saved",
    ): "✅ Rahmat! Sizning bahongiz qabul qilindi.\n\n🎬 {title}\n⭐️ Sizning bahoyingiz: {user_rating_stars}\n📊 O'rtacha baho: {avg_rating_stars} ({avg_rating}/5)\n👥 Jami {count} ta baho",
    ("uz", "rate_cancelled"): "Bekor qilindi",
    ("uz", "movie_stats_title"): "📊 {title} statistikasi",
    ("uz", "movie_stats_views"): "👁 Ko'rishlar: {views}",
    (
        "uz",
        "movie_stats_rating",
    ): "⭐️ Baho: {stars} ({avg_rating}/5)\n👥 Baholar soni: {count}",
    ("uz", "movie_stats_no_rating"): "⭐️ Hali baholanmagan",
    ("uz", "admin_panel_title"): "🛠 <b>Admin Panel</b>",
    (
        "uz",
        "admin_movie_added",
    ): "✅ Kino muvaffaqiyatli qo'shildi va kanalga joylandi!\n\n🎬 Nomi: {title}\n🔢 Kod: <code>{code}</code>",
    (
        "uz",
        "admin_movie_added_error",
    ): "✅ Kino bazaga qo'shildi, lekin kanalga joylashda xatolik!\n\n🔢 Kod: <code>{code}</code>\n\n❌ Xatolik: {error}",
    ("uz", "admin_broadcast_start"): "📤 Rassilka boshlandi...",
    ("uz", "admin_broadcast_progress"): "📤 Rassilka davom etmoqda...",
    (
        "uz",
        "admin_broadcast_finish",
    ): "✅ <b>Rassilka yakunlandi!</b>\n\n📊 Natijalar:\n✅ Yuborildi: {sent}\n🚫 Bloklangan: {blocked}\n❌ Xatolik: {failed}\n📊 Jami: {total}",
    ("uz", "admin_broadcast_cancel"): "❌ Rassilka bekor qilindi",
    # English (en) - Basic translations for dual-language support
    (
        "en",
        "welcome",
    ): "👋 Welcome, {name}!\n\n🎬 Through this bot, you can watch thousands of movies.\n\n📝 Use the buttons below or enter a movie code.",
    (
        "en",
        "force_sub_welcome",
    ): "👋 Welcome!\n\nPlease subscribe to the following channels to use the bot:",
    (
        "en",
        "force_sub_check",
    ): "✅ Great! You have subscribed to all channels.\n\nNow enter a movie code or use the buttons below.",
    ("en", "force_sub_not_ok"): "❌ You have not subscribed to all channels yet!",
    (
        "en",
        "movie_not_found",
    ): "❌ Movie with code <code>{code}</code> not found.\n\n🔍 Use the search button or enter the correct code.",
    ("en", "invalid_code_format"): "❌ Invalid code format!",
    (
        "en",
        "error_sending_movie",
    ): "❌ An error occurred while sending the movie. Please try again.",
    ("en", "search_prompt"): "🔍 Search\n\nEnter the movie title or genre:",
    ("en", "search_too_short"): "❌ Enter at least 2 characters!",
    (
        "en",
        "search_no_results",
    ): "❌ No results found for '{query}'.\n\n💡 Tip: Search with a different word or genre.",
    ("en", "top_movies_title"): "🏆 Top 10 Movies",
    ("en", "new_movies_title"): "🆕 Newly Added Movies",
    ("en", "user_stats_title"): "📊 Your Statistics",
    ("en", "global_stats_title"): "🌍 Global Statistics",
    (
        "en",
        "help_message",
    ): "ℹ️ <b>About the Bot</b>\n\nThis bot allows you to watch thousands of movies for free.\n\n<b>How to use:</b>\n1️⃣ Enter the movie code\n2️⃣ Or use the search button\n3️⃣ View top and new movies\n\n<b>Commands:</b>\n/start - Start the bot\n/search - Search for a movie\n/top - Top movies\n/new - New movies\n/stats - Statistics\n/help - Help\n\n❓ Contact the admin for questions.",
    (
        "en",
        "rate_prompt",
    ): "⭐️ Rate the movie:\n\n1 ⭐️ - Very bad\n2 ⭐️ - Bad\n3 ⭐️ - Average\n4 ⭐️ - Good\n5 ⭐️ - Excellent!",
    (
        "en",
        "rate_saved",
    ): "✅ Thank you! Your rating has been accepted.\n\n🎬 {title}\n⭐️ Your rating: {user_rating_stars}\n📊 Average rating: {avg_rating_stars} ({avg_rating}/5)\n👥 Total {count} ratings",
    ("en", "rate_cancelled"): "Cancelled",
    ("en", "movie_stats_title"): "📊 {title} Statistics",
    ("en", "movie_stats_views"): "👁 Views: {views}",
    (
        "en",
        "movie_stats_rating",
    ): "⭐️ Rating: {stars} ({avg_rating}/5)\n👥 Number of ratings: {count}",
    ("en", "movie_stats_no_rating"): "⭐️ Not rated yet",
    ("en", "admin_panel_title"): "🛠 <b>Admin Panel</b>",
    (
        "en",
        "admin_movie_added",
    ): "✅ Movie successfully added and posted to channel!\n\n🎬 Title: {title}\n🔢 Code: <code>{code}</code>",
    (
        "en",
        "admin_movie_added_error",
    ): "✅ Movie added to database, but error posting to channel!\n\n🔢 Code: <code>{code}</code>\n\n❌ Error: {error}",
    ("en", "admin_broadcast_start"): "📤 Broadcast started...",
    ("en", "admin_broadcast_progress"): "📤 Broadcast in progress...",
    (
        "en",
        "admin_broadcast_finish",
    ): "✅ <b>Broadcast finished!</b>\n\n📊 Results:\n✅ Sent: {sent}\n🚫 Blocked: {blocked}\n❌ Failed: {failed}\n📊 Total: {total}",
    ("en", "admin_broadcast_cancel"): "❌ Broadcast cancelled",
}


def _(key: str, lang: str = config.DEFAULT_LANG, **kwargs) -> str:
    """Localization function with fallback to default language"""
    message = LOCALE.get((lang, key))
    if not message:
        message = LOCALE.get(
            (config.DEFAULT_LANG, key), f"!!! Missing translation for {key} !!!"
        )
    return message.format(**kwargs)


# --- 3. Database Models and Manager (SQLite compatibility ensured) ---


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    username: Mapped[Optional[str]] = mapped_column(String)
    first_name: Mapped[Optional[str]] = mapped_column(String)
    language: Mapped[str] = mapped_column(String, default=config.DEFAULT_LANG)
    is_premium: Mapped[bool] = mapped_column(default=False)
    joined_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_active: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    views = relationship(
        "MovieView", back_populates="user", cascade="all, delete-orphan"
    )
    ratings = relationship(
        "MovieRating", back_populates="user", cascade="all, delete-orphan"
    )


class Movie(Base):
    __tablename__ = "movies"
    __table_args__ = (
        Index("idx_movie_code", "code"),
        Index("idx_movie_title", "title"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[int] = mapped_column(BigInteger, unique=True)
    file_id: Mapped[str] = mapped_column(String)
    title: Mapped[str] = mapped_column(String)
    genre: Mapped[str] = mapped_column(String)
    description: Mapped[Optional[str]] = mapped_column(Text)
    year: Mapped[Optional[int]] = mapped_column(Integer)
    country: Mapped[Optional[str]] = mapped_column(String)
    duration: Mapped[Optional[int]] = mapped_column(Integer)  # minutes
    language: Mapped[str] = mapped_column(String, default=config.DEFAULT_LANG)
    quality: Mapped[str] = mapped_column(String, default="HD")
    imdb_rating: Mapped[Optional[float]] = mapped_column(Float)
    thumbnail_file_id: Mapped[Optional[str]] = mapped_column(String)
    views_count: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(default=True)
    added_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    views = relationship(
        "MovieView", back_populates="movie", cascade="all, delete-orphan"
    )
    ratings = relationship(
        "MovieRating", back_populates="movie", cascade="all, delete-orphan"
    )


class RequiredChannel(Base):
    __tablename__ = "required_channels"
    id: Mapped[int] = mapped_column(primary_key=True)
    channel_id: Mapped[int] = mapped_column(BigInteger, unique=True)
    title: Mapped[str] = mapped_column(String)
    priority: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(default=True)


class MovieView(Base):
    __tablename__ = "movie_views"
    __table_args__ = (
        Index("idx_views_user_movie", "user_id", "movie_id"),
        Index("idx_views_date", "viewed_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE")
    )
    movie_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("movies.id", ondelete="CASCADE")
    )
    viewed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="views")
    movie = relationship("Movie", back_populates="views")


class MovieRating(Base):
    __tablename__ = "movie_ratings"
    __table_args__ = (
        Index("idx_rating_user_movie", "user_id", "movie_id", unique=True),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE")
    )
    movie_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("movies.id", ondelete="CASCADE")
    )
    rating: Mapped[int] = mapped_column(Integer)  # 1-5
    review: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="ratings")
    movie = relationship("Movie", back_populates="ratings")


class Database:
    """Asinxron ma'lumotlar bazasi bilan ishlash uchun sinf"""

    def __init__(self, db_url: str):
        self.engine = create_async_engine(
            db_url, pool_recycle=3600, pool_pre_ping=True, echo=False
        )
        self.session_maker = async_sessionmaker(
            self.engine, expire_on_commit=False, class_=AsyncSession
        )

    async def init_db(self) -> None:
        """Ma'lumotlar bazasini yaratish (agar mavjud bo'lmasa)"""
        try:
            async with self.engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
            logger.info("Database initialized successfully")
        except SQLAlchemyError as e:
            logger.error(f"Database initialization error: {e}")
            raise

    # --- User Methods ---
    async def add_user(
        self,
        user_id: int,
        username: str,
        first_name: str = None,
        language: str = config.DEFAULT_LANG,
    ) -> None:
        """Foydalanuvchini qo'shish yoki yangilash"""
        async with self.session_maker() as session:
            # Use generic insert/update logic for broader compatibility
            try:
                user = await session.get(User, user_id)
                if user:
                    user.last_active = datetime.utcnow()
                    user.username = username
                else:
                    user = User(
                        id=user_id,
                        username=username,
                        first_name=first_name,
                        language=language,
                        last_active=datetime.utcnow(),
                    )
                    session.add(user)
                await session.commit()
            except IntegrityError:
                await session.rollback()
                logger.warning(f"User {user_id} already exists, updating...")
                # Fallback update logic for non-PostgreSQL dialects
                await session.execute(select(User).where(User.id == user_id))
                await session.commit()
            except Exception as e:
                logger.error(f"Error adding/updating user {user_id}: {e}")
                await session.rollback()

    async def get_user(self, user_id: int) -> Optional[User]:
        """Foydalanuvchini ID bo'yicha olish"""
        async with self.session_maker() as session:
            return await session.get(User, user_id)

    async def get_all_user_ids(self) -> Sequence[int]:
        """Barcha foydalanuvchilar ID'larini olish"""
        async with self.session_maker() as session:
            result = await session.execute(select(User.id))
            return result.scalars().all()

    async def get_users_count(self) -> int:
        """Jami foydalanuvchilar sonini olish"""
        async with self.session_maker() as session:
            result = await session.execute(select(func.count(User.id)))
            return result.scalar_one()

    async def get_active_users_count(self, days: int = 7) -> int:
        """So'nggi N kun ichida aktiv foydalanuvchilar soni"""
        async with self.session_maker() as session:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            result = await session.execute(
                select(func.count(User.id)).where(User.last_active >= cutoff_date)
            )
            return result.scalar_one()

    # --- Movie Methods (Simplified search for SQLite compatibility) ---
    async def add_movie(
        self,
        code: int,
        file_id: str,
        title: str,
        genre: str,
        description: str = None,
        year: int = None,
        country: str = None,
        duration: int = None,
        quality: str = "HD",
        imdb_rating: float = None,
        thumbnail_file_id: str = None,
    ) -> Movie:
        """Yangi kino qo'shish"""
        async with self.session_maker() as session:
            movie = Movie(
                code=code,
                file_id=file_id,
                title=title,
                genre=genre,
                description=description,
                year=year,
                country=country,
                duration=duration,
                quality=quality,
                imdb_rating=imdb_rating,
                thumbnail_file_id=thumbnail_file_id,
            )
            session.add(movie)
            await session.commit()
            await session.refresh(movie)
            return movie

    async def get_movie_by_code(self, code: int) -> Optional[Movie]:
        """Kino kod bo'yicha olish"""
        async with self.session_maker() as session:
            result = await session.execute(
                select(Movie).where(Movie.code == code, Movie.is_active == True)
            )
            return result.scalars().first()

    async def get_movie_by_id(self, movie_id: int) -> Optional[Movie]:
        """Kino ID bo'yicha olish"""
        async with self.session_maker() as session:
            result = await session.execute(select(Movie).where(Movie.id == movie_id))
            return result.scalars().first()

    async def search_movies(self, query: str, limit: int = 10) -> Sequence[Movie]:
        """Kino qidirish (case-insensitive LIKE)"""
        async with self.session_maker() as session:
            # Using lower() and like() for case-insensitive search across dialects
            search_pattern = f"%{query.lower()}%"
            result = await session.execute(
                select(Movie)
                .where(
                    Movie.is_active == True,
                    (
                        func.lower(Movie.title).like(search_pattern)
                        | func.lower(Movie.genre).like(search_pattern)
                    ),
                )
                .order_by(Movie.views_count.desc())
                .limit(limit)
            )
            return result.scalars().all()

    async def get_top_movies(self, limit: int = 10) -> Sequence[Movie]:
        """Eng ko'p ko'rilgan kinolar"""
        async with self.session_maker() as session:
            result = await session.execute(
                select(Movie)
                .where(Movie.is_active == True)
                .order_by(Movie.views_count.desc())
                .limit(limit)
            )
            return result.scalars().all()

    async def get_recent_movies(self, limit: int = 10) -> Sequence[Movie]:
        """Yangi qo'shilgan kinolar"""
        async with self.session_maker() as session:
            result = await session.execute(
                select(Movie)
                .where(Movie.is_active == True)
                .order_by(Movie.added_at.desc())
                .limit(limit)
            )
            return result.scalars().all()

    async def get_movies_count(self) -> int:
        """Jami kinolar soni"""
        async with self.session_maker() as session:
            result = await session.execute(
                select(func.count(Movie.id)).where(Movie.is_active == True)
            )
            return result.scalar_one()

    # --- Channel Methods ---
    async def get_required_channels(self) -> Sequence[RequiredChannel]:
        """Majburiy obuna kanallarini olish"""
        async with self.session_maker() as session:
            result = await session.execute(
                select(RequiredChannel)
                .where(RequiredChannel.is_active == True)
                .order_by(RequiredChannel.priority.desc())
            )
            return result.scalars().all()

    async def count_required_channels(self) -> int:
        """Aktiv majburiy obuna kanallari soni"""
        async with self.session_maker() as session:
            result = await session.execute(
                select(func.count())
                .select_from(RequiredChannel)
                .where(RequiredChannel.is_active == True)
            )
            return result.scalar_one()

    async def add_required_channel(
        self, channel_id: int, title: str, priority: int = 0
    ) -> None:
        """Majburiy obuna kanalini qo'shish"""
        async with self.session_maker() as session:
            channel = RequiredChannel(
                channel_id=channel_id, title=title, priority=priority
            )
            session.add(channel)
            await session.commit()

    # --- Views & Ratings ---
    async def add_movie_view(self, user_id: int, movie_id: int) -> None:
        """Kino ko'rilganini qayd etish va ko'rishlar sonini oshirish"""
        async with self.session_maker() as session:
            # Ko'rishni qayd qilish
            view = MovieView(user_id=user_id, movie_id=movie_id)
            session.add(view)

            # Ko'rishlar sonini oshirish
            movie = await session.get(Movie, movie_id)
            if movie:
                movie.views_count += 1

            await session.commit()

    async def add_rating(
        self, user_id: int, movie_id: int, rating: int, review: str = None
    ) -> None:
        """Kinoga baho berish yoki bahoni yangilash"""
        async with self.session_maker() as session:
            # Check if rating exists
            existing_rating = await session.execute(
                select(MovieRating).where(
                    MovieRating.user_id == user_id, MovieRating.movie_id == movie_id
                )
            )
            rating_obj = existing_rating.scalars().first()

            if rating_obj:
                rating_obj.rating = rating
                rating_obj.review = review
                rating_obj.created_at = datetime.utcnow()
            else:
                rating_obj = MovieRating(
                    user_id=user_id, movie_id=movie_id, rating=rating, review=review
                )
                session.add(rating_obj)

            await session.commit()

    async def get_movie_rating(self, movie_id: int) -> Tuple[float, int]:
        """Kino reytingini olish (o'rtacha baho, baholar soni)"""
        async with self.session_maker() as session:
            result = await session.execute(
                select(func.avg(MovieRating.rating), func.count(MovieRating.id)).where(
                    MovieRating.movie_id == movie_id
                )
            )
            avg_rating, count = result.first()
            return (round(avg_rating, 1) if avg_rating else 0.0, count or 0)

    async def get_user_movie_rating(
        self, user_id: int, movie_id: int
    ) -> Optional[MovieRating]:
        """Foydalanuvchining kinoga bergan bahoini olish"""
        async with self.session_maker() as session:
            result = await session.execute(
                select(MovieRating).where(
                    MovieRating.user_id == user_id, MovieRating.movie_id == movie_id
                )
            )
            return result.scalars().first()

    # --- Statistics ---
    async def get_user_stats(self, user_id: int) -> Dict[str, int]:
        """Foydalanuvchi statistikasi"""
        async with self.session_maker() as session:
            views_result = await session.execute(
                select(func.count(MovieView.id)).where(MovieView.user_id == user_id)
            )
            views_count = views_result.scalar_one()

            ratings_result = await session.execute(
                select(func.count(MovieRating.id)).where(MovieRating.user_id == user_id)
            )
            ratings_count = ratings_result.scalar_one()

            return {"views_count": views_count, "ratings_count": ratings_count}

    async def get_global_stats(self) -> Dict[str, int]:
        """Umumiy statistika"""
        async with self.session_maker() as session:
            users_count = await self.get_users_count()
            movies_count = await self.get_movies_count()

            views_result = await session.execute(select(func.count(MovieView.id)))
            total_views = views_result.scalar_one()

            return {
                "users_count": users_count,
                "movies_count": movies_count,
                "total_views": total_views,
            }


# --- 4. Utility Functions (Refactored and Enhanced) ---


def format_number(num: int) -> str:
    """Raqamni formatlash (1000 -> 1K, 1000000 -> 1M)"""
    if num < 1000:
        return str(num)
    elif num < 1000000:
        return f"{num/1000:.1f}K".replace(".0", "")
    else:
        return f"{num/1000000:.1f}M".replace(".0", "")


def create_progress_bar(current: int, total: int, length: int = 10) -> str:
    """Progress bar yaratish"""
    if total == 0:
        return "░" * length + " 0%"
    filled = int((current / total) * length)
    bar = "█" * filled + "░" * (length - filled)
    percentage = int((current / total) * 100)
    return f"{bar} {percentage}%"


def validate_rating(rating: int) -> bool:
    """Baho validatsiyasi"""
    return 1 <= rating <= 5


def validate_movie_code(code: str) -> Optional[int]:
    """Kino kodi validatsiyasi"""
    try:
        code_int = int(code)
        if code_int > 0:
            return code_int
    except ValueError:
        pass
    return None


def format_movie_info(
    movie: Movie,
    rating: Tuple[float, int] = None,
    include_stats: bool = False,
    lang: str = config.DEFAULT_LANG,
) -> str:
    """Kino ma'lumotlarini formatlash"""
    text = f"🎬 <b>{movie.title}</b>\n\n"

    if movie.description:
        text += f"📝 {movie.description}\n\n"

    text += f"🎭 Janr: {movie.genre}\n"

    if movie.year:
        text += f"📅 Yil: {movie.year}\n"

    if movie.country:
        text += f"🌍 Mamlakat: {movie.country}\n"

    if movie.duration:
        hours = movie.duration // 60
        minutes = movie.duration % 60
        duration_str = ""
        if hours > 0:
            duration_str += f"{hours} soat " if lang == "uz" else f"{hours}h "
        if minutes > 0:
            duration_str += f"{minutes} daqiqa" if lang == "uz" else f"{minutes}m"
        text += f"⏱ Davomiyligi: {duration_str.strip()}\n"

    text += f"🎥 Sifat: {movie.quality}\n"

    if movie.imdb_rating:
        text += f"⭐️ IMDb: {movie.imdb_rating}/10\n"

    if rating and config.ENABLE_RATINGS:
        avg_rating, count = rating
        if count > 0:
            stars = "⭐️" * int(avg_rating)
            text += f"📊 Baho: {stars} ({avg_rating}/5) - {count} ta ovoz\n"

    if include_stats:
        text += f"👁 Ko'rishlar: {format_number(movie.views_count)}\n"

    text += f"\n🔢 Kod: <code>{movie.code}</code>"

    return text


async def get_channel_invite_link(bot: Bot, channel_id: int) -> str:
    """Kanal linkini olish"""
    try:
        chat_info = await bot.get_chat(channel_id)
        if chat_info.username:
            return f"https://t.me/{chat_info.username}"
        # Private channel link logic (requires bot to be admin)
        invite_link = chat_info.invite_link
        if invite_link:
            return invite_link
        # Fallback for private channels where bot is admin but no primary link is set
        elif channel_id < 0:
            return f"https://t.me/c/{str(channel_id)[4:]}"
    except Exception as e:
        logger.warning(f"Error getting channel link for {channel_id}: {e}")
        pass
    return "https://t.me/"


async def check_subscription(
    user_id: int, db: Database, bot: Bot
) -> Tuple[bool, Optional[InlineKeyboardMarkup]]:
    """Majburiy obuna kanallarini tekshiradi"""
    channels = await db.get_required_channels()
    if not channels:
        return True, None

    not_subscribed_channels = []

    for ch in channels:
        try:
            member = await bot.get_chat_member(chat_id=ch.channel_id, user_id=user_id)
            if member.status in ["left", "kicked"]:
                not_subscribed_channels.append(ch)
        except Exception as e:
            logger.warning(f"Kanal tekshirishda xatolik {ch.channel_id}: {e}")
            # Agar xatolik bo'lsa, uni obuna bo'lmagan deb hisoblaymiz
            not_subscribed_channels.append(ch)

    if not not_subscribed_channels:
        return True, None

    kb = InlineKeyboardBuilder()
    for ch in not_subscribed_channels:
        url_link = await get_channel_invite_link(bot, ch.channel_id)
        kb.button(text=f"➕ {ch.title}", url=url_link)

    kb.button(text=_("check_fsub", lang="uz"), callback_data="check_fsub")
    kb.adjust(1)

    return False, kb.as_markup()


async def send_movie_with_caption(
    bot: Bot, chat_id: int, movie: Movie, caption: str, reply_markup=None
):
    """Kinoni caption bilan yuborish (video/document)"""
    try:
        # Try sending as video first
        await bot.send_video(
            chat_id=chat_id,
            video=movie.file_id,
            thumbnail=movie.thumbnail_file_id,
            caption=caption,
            reply_markup=reply_markup,
            parse_mode="HTML",
        )
    except TelegramBadRequest as e:
        # If it fails (e.g., file size limit, wrong type), try as document
        logger.warning(
            f"Video yuborishda xatolik ({e}), document sifatida yuborishga harakat..."
        )
        try:
            await bot.send_document(
                chat_id=chat_id,
                document=movie.file_id,
                caption=caption,
                reply_markup=reply_markup,
                parse_mode="HTML",
            )
        except Exception as doc_error:
            logger.error(f"Document yuborishda xatolik: {doc_error}")
            raise
    except Exception as e:
        logger.error(f"Kino yuborishda umumiy xatolik: {e}")
        raise


# --- 5. Keyboards ---


def get_main_menu_kb(lang: str = config.DEFAULT_LANG) -> ReplyKeyboardMarkup:
    """Asosiy menu klaviaturasi"""
    kb = ReplyKeyboardBuilder()
    kb.button(
        text=_("search_prompt", lang=lang).split("\n")[0].strip()
    )  # "🔍 Qidirish"
    kb.button(
        text=_("top_movies_title", lang=lang).split("\n")[0].strip()
    )  # "🎬 Top kinolar"
    kb.button(
        text=_("new_movies_title", lang=lang).split("\n")[0].strip()
    )  # "🆕 Yangi kinolar"
    kb.button(
        text=_("user_stats_title", lang=lang).split("\n")[0].strip()
    )  # "📊 Statistika"
    kb.button(text=_("help_message", lang=lang).split("\n")[0].strip())  # "ℹ️ Ma'lumot"
    kb.adjust(2, 2, 1)
    return kb.as_markup(resize_keyboard=True)


def get_admin_panel_kb() -> InlineKeyboardMarkup:
    """Admin panel klaviaturasi"""
    kb = InlineKeyboardBuilder()
    kb.button(text="➕ Kino qo'shish", callback_data="admin_add_movie")
    kb.button(text="📝 Kino tahrirlash", callback_data="admin_edit_movie")
    kb.button(text="🗑 Kino o'chirish", callback_data="admin_delete_movie")
    kb.button(text="📢 Rassilka", callback_data="admin_broadcast")
    kb.button(text="📊 Statistika", callback_data="admin_stats")
    kb.button(text="🔐 Majburiy obuna", callback_data="admin_fsub")
    kb.adjust(2)
    return kb.as_markup()


def get_back_to_admin_kb() -> InlineKeyboardMarkup:
    """Admin panelga qaytish tugmasi"""
    kb = InlineKeyboardBuilder()
    kb.button(text="⬅️ Ortga", callback_data="admin_panel_back")
    return kb.as_markup()


def get_cancel_kb() -> InlineKeyboardMarkup:
    """Bekor qilish tugmasi"""
    kb = InlineKeyboardBuilder()
    kb.button(text="❌ Bekor qilish", callback_data="cancel")
    return kb.as_markup()


def get_movie_actions_kb(
    movie_code: int, user_rated: bool = False
) -> InlineKeyboardMarkup:
    """Kino uchun amallar klaviaturasi"""
    kb = InlineKeyboardBuilder()
    if config.ENABLE_RATINGS:
        kb.button(text="⭐️ Baho berish", callback_data=f"rate_{movie_code}")
        if user_rated:
            kb.button(
                text="📝 Bahoni o'zgartirish", callback_data=f"edit_rate_{movie_code}"
            )
    kb.button(text="📊 Statistika", callback_data=f"movie_stats_{movie_code}")
    kb.button(text="↗️ Ulashish", switch_inline_query=f"code_{movie_code}")
    kb.adjust(2)
    return kb.as_markup()


def get_rating_kb(movie_code: int) -> InlineKeyboardMarkup:
    """Baho berish klaviaturasi"""
    kb = InlineKeyboardBuilder()
    for i in range(1, 6):
        kb.button(text=f"{'⭐️' * i}", callback_data=f"rating_{movie_code}_{i}")
    kb.button(text="❌ Bekor qilish", callback_data="cancel_rating")
    kb.adjust(5, 1)
    return kb.as_markup()


def get_confirmation_kb(action: str) -> InlineKeyboardMarkup:
    """Tasdiqlash klaviaturasi"""
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Ha", callback_data=f"confirm_{action}")
    kb.button(text="❌ Yo'q", callback_data=f"cancel_{action}")
    kb.adjust(2)
    return kb.as_markup()


def get_quality_kb() -> InlineKeyboardMarkup:
    """Sifat tanlash klaviaturasi"""
    qualities = ["CAM", "HD", "Full HD", "4K"]
    kb = InlineKeyboardBuilder()
    for quality in qualities:
        kb.button(text=quality, callback_data=f"quality_{quality}")
    kb.adjust(2)
    return kb.as_markup()


# --- 6. Filters (Enhanced with Owner Check) ---


class IsAdmin(BaseFilter):
    """Admin tekshirish filteri"""

    async def __call__(self, message: Message) -> bool:
        return (
            message.from_user.id == config.ADMIN_ID
            or message.from_user.id == config.OWNER_ID
        )


class IsAdminCallback(BaseFilter):
    """Callback uchun admin filteri"""

    async def __call__(self, callback: CallbackQuery) -> bool:
        return (
            callback.from_user.id == config.ADMIN_ID
            or callback.from_user.id == config.OWNER_ID
        )


class IsOwner(BaseFilter):
    """Owner tekshirish filteri (eng yuqori daraja)"""

    async def __call__(self, message: Message) -> bool:
        return message.from_user.id == config.OWNER_ID


# --- 7. Handlers (User and Admin Combined) ---

# Global objects
db = Database(config.DATABASE_URL)
bot = Bot(token=config.BOT_TOKEN)
dp = Dispatcher()

# Routers
user_router = Router()
admin_router = Router()


# FSM States
class UserStates(StatesGroup):
    SearchMovie = State()


class AdminStates(StatesGroup):
    # Kino qo'shish
    AddMovieFile = State()
    AddMovieCode = State()
    AddMovieTitle = State()
    AddMovieGenre = State()
    AddMovieDescription = State()
    AddMovieYear = State()
    AddMovieCountry = State()
    AddMovieDuration = State()
    AddMovieQuality = State()
    AddMovieIMDB = State()
    AddMovieThumbnail = State()

    # Rassilka
    BroadcastMessage = State()
    BroadcastConfirm = State()

    # Kanal qo'shish
    AddChannelUsername = State()
    AddChannelTitle = State()


# --- User Handlers ---


async def get_user_lang(user_id: int) -> str:
    """Foydalanuvchi tilini bazadan olish (yoki default)"""
    user = await db.get_user(user_id)
    return user.language if user else config.DEFAULT_LANG


async def send_movie_to_user(user_id: int, movie_code: int, db: Database, lang: str):
    """Foydalanuvchiga kino yuborish logikasi"""
    # Obuna tekshirish
    is_subscribed, kb = await check_subscription(user_id, db, bot)
    if not is_subscribed:
        await bot.send_message(
            user_id, _("force_sub_welcome", lang=lang), reply_markup=kb
        )
        return

    # Kinoni topish
    movie = await db.get_movie_by_code(movie_code)
    if not movie:
        await bot.send_message(
            user_id,
            _("movie_not_found", lang=lang, code=movie_code),
            parse_mode="HTML",
            reply_markup=get_main_menu_kb(lang),
        )
        return

    # Ko'rishni qayd qilish
    await db.add_movie_view(user_id, movie.id)

    # Reytingni olish
    rating = await db.get_movie_rating(movie.id)
    user_rating = await db.get_user_movie_rating(user_id, movie.id)

    # Ma'lumotlarni formatlash
    caption = format_movie_info(movie, rating, include_stats=True, lang=lang)

    # Kinoni yuborish
    try:
        await send_movie_with_caption(
            bot,
            user_id,
            movie,
            caption,
            reply_markup=get_movie_actions_kb(movie_code, bool(user_rating)),
        )
        logger.info(f"User {user_id} kinoni ko'rdi: {movie.title} (kod: {movie_code})")
    except Exception as e:
        logger.error(f"Kino yuborishda xatolik: {e}")
        await bot.send_message(user_id, _("error_sending_movie", lang=lang))


@user_router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    """Start buyrug'i"""
    await state.clear()
    user_id = message.from_user.id

    # Foydalanuvchini bazaga qo'shish va tilni olish
    lang = config.DEFAULT_LANG  # Default language for first interaction
    await db.add_user(
        user_id,
        message.from_user.username or "",
        message.from_user.first_name or "",
        lang,
    )

    # Obuna tekshirish
    is_subscribed, kb = await check_subscription(user_id, db, bot)

    if not is_subscribed:
        await message.answer(_("force_sub_welcome", lang=lang), reply_markup=kb)
        return

    # Deep-linking orqali kino kodi
    if message.text and message.text.startswith("/start code_"):
        try:
            movie_code = validate_movie_code(message.text.split("_")[1])
            if movie_code:
                await send_movie_to_user(user_id, movie_code, db, lang)
                return
        except (IndexError, ValueError):
            pass

    # Asosiy xush kelibsiz xabari
    greeting = _(
        "welcome", lang=lang, name=message.from_user.first_name or "Foydalanuvchi"
    )
    await message.answer(greeting, reply_markup=get_main_menu_kb(lang))


@user_router.callback_query(F.data == "check_fsub")
async def check_subscription_callback(call: CallbackQuery):
    """Obuna tekshirish callback"""
    user_id = call.from_user.id
    lang = await get_user_lang(user_id)
    is_subscribed, kb = await check_subscription(user_id, db, bot)

    if is_subscribed:
        await call.message.edit_text(_("force_sub_check", lang=lang), reply_markup=None)
        await call.message.answer(
            _("welcome", lang=lang, name=call.from_user.first_name or "Foydalanuvchi"),
            reply_markup=get_main_menu_kb(lang),
        )
        await call.answer("✅ Obuna tasdiqlandi!")
    else:
        await call.answer(_("force_sub_not_ok", lang=lang), show_alert=True)
        await call.message.edit_reply_markup(reply_markup=kb)


@user_router.message(F.text.isdigit())
async def handle_movie_code(message: Message, state: FSMContext):
    """Kino kodini qayta ishlash"""
    # FSM holati tekshiruvi (admin konfliktini oldini olish)
    current_state = await state.get_state()
    if current_state is not None and current_state.startswith("AdminStates"):
        return

    user_id = message.from_user.id
    lang = await get_user_lang(user_id)

    movie_code = validate_movie_code(message.text)
    if not movie_code:
        await message.answer(_("invalid_code_format", lang=lang))
        return

    await send_movie_to_user(user_id, movie_code, db, lang)


@user_router.message(F.text == "🔍 Qidirish")
@user_router.message(Command("search"))
async def search_movies_button(message: Message, state: FSMContext):
    """Qidirish tugmasi"""
    lang = await get_user_lang(message.from_user.id)
    await message.answer(
        _("search_prompt", lang=lang), reply_markup=get_main_menu_kb(lang)
    )
    await state.set_state(UserStates.SearchMovie)


@user_router.message(UserStates.SearchMovie)
async def search_movies_handler(message: Message, state: FSMContext):
    """Qidiruv natijalarini ko'rsatish"""
    user_id = message.from_user.id
    lang = await get_user_lang(user_id)
    query = message.text.strip()

    if len(query) < 2:
        await message.answer(_("search_too_short", lang=lang))
        return

    movies = await db.search_movies(query, limit=10)

    if not movies:
        await message.answer(
            _("search_no_results", lang=lang, query=query),
            reply_markup=get_main_menu_kb(lang),
        )
        await state.clear()
        return

    text = f"🔍 <b>'{query}'</b> bo'yicha {len(movies)} ta natija:\n\n"

    for i, movie in enumerate(movies, 1):
        rating = await db.get_movie_rating(movie.id)
        stars = "⭐️" * int(rating[0]) if rating[1] > 0 else "—"

        text += (
            f"{i}. <b>{movie.title}</b>\n"
            f"   {movie.genre} | {movie.quality} | {stars}\n"
            f"   Kod: <code>{movie.code}</code>\n\n"
        )

    text += "💡 Kino olish uchun kodini kiriting."

    await message.answer(text, parse_mode="HTML", reply_markup=get_main_menu_kb(lang))
    await state.clear()


@user_router.message(F.text == "🎬 Top kinolar")
@user_router.message(Command("top"))
async def top_movies_handler(message: Message):
    """Top kinolar"""
    user_id = message.from_user.id
    lang = await get_user_lang(user_id)
    movies = await db.get_top_movies(limit=10)

    if not movies:
        await message.answer(
            _("search_no_results", lang=lang, query=""),
            reply_markup=get_main_menu_kb(lang),
        )
        return

    text = f"🏆 <b>{_('top_movies_title', lang=lang)}</b>\n\n"

    for i, movie in enumerate(movies, 1):
        rating = await db.get_movie_rating(movie.id)
        stars = "⭐️" * int(rating[0]) if rating[1] > 0 else "—"
        views = format_number(movie.views_count)

        medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else f"{i}."

        text += (
            f"{medal} <b>{movie.title}</b>\n"
            f"   {stars} | 👁 {views} | {movie.genre}\n"
            f"   Kod: <code>{movie.code}</code>\n\n"
        )

    await message.answer(text, parse_mode="HTML", reply_markup=get_main_menu_kb(lang))


@user_router.message(F.text == "🆕 Yangi kinolar")
@user_router.message(Command("new"))
async def new_movies_handler(message: Message):
    """Yangi kinolar"""
    user_id = message.from_user.id
    lang = await get_user_lang(user_id)
    movies = await db.get_recent_movies(limit=10)

    if not movies:
        await message.answer(
            _("search_no_results", lang=lang, query=""),
            reply_markup=get_main_menu_kb(lang),
        )
        return

    text = f"🆕 <b>{_('new_movies_title', lang=lang)}</b>\n\n"

    for i, movie in enumerate(movies, 1):
        rating = await db.get_movie_rating(movie.id)
        stars = "⭐️" * int(rating[0]) if rating[1] > 0 else "—"

        text += (
            f"{i}. <b>{movie.title}</b>\n"
            f"   {stars} | {movie.genre} | {movie.quality}\n"
            f"   Kod: <code>{movie.code}</code>\n\n"
        )

    await message.answer(text, parse_mode="HTML", reply_markup=get_main_menu_kb(lang))


@user_router.message(F.text == "📊 Statistika")
@user_router.message(Command("stats"))
async def user_stats_handler(message: Message):
    """Foydalanuvchi statistikasi"""
    user_id = message.from_user.id
    lang = await get_user_lang(user_id)
    user_stats = await db.get_user_stats(user_id)
    global_stats = await db.get_global_stats()

    text = f"📊 <b>{_('user_stats_title', lang=lang)}</b>\n\n"
    text += f"👁 Ko'rilgan kinolar: {user_stats['views_count']}\n"
    text += f"⭐️ Berilgan baholar: {user_stats['ratings_count']}\n\n"

    text += f"🌍 <b>{_('global_stats_title', lang=lang)}</b>\n\n"
    text += f"👥 Foydalanuvchilar: {format_number(global_stats['users_count'])}\n"
    text += f"🎬 Kinolar: {format_number(global_stats['movies_count'])}\n"
    text += f"👁 Jami ko'rishlar: {format_number(global_stats['total_views'])}\n"

    await message.answer(text, parse_mode="HTML", reply_markup=get_main_menu_kb(lang))


@user_router.message(F.text == "ℹ️ Ma'lumot")
@user_router.message(Command("help"))
async def help_handler(message: Message):
    """Yordam"""
    user_id = message.from_user.id
    lang = await get_user_lang(user_id)
    text = _("help_message", lang=lang)
    await message.answer(text, parse_mode="HTML", reply_markup=get_main_menu_kb(lang))


@user_router.callback_query(
    F.data.startswith("rate_") | F.data.startswith("edit_rate_")
)
async def rate_movie_callback(call: CallbackQuery):
    """Kinoga baho berishni boshlash"""
    user_id = call.from_user.id
    lang = await get_user_lang(user_id)
    movie_code = int(call.data.split("_")[-1])

    await call.message.answer(
        _("rate_prompt", lang=lang), reply_markup=get_rating_kb(movie_code)
    )
    await call.answer()


@user_router.callback_query(F.data.startswith("rating_"))
async def save_rating_callback(call: CallbackQuery, state: FSMContext):
    """Bahoni saqlash"""
    user_id = call.from_user.id
    lang = await get_user_lang(user_id)
    parts = call.data.split("_")
    movie_code = int(parts[1])
    rating = int(parts[2])

    if not validate_rating(rating):
        await call.answer("❌ Noto'g'ri baho!", show_alert=True)
        return

    movie = await db.get_movie_by_code(movie_code)
    if not movie:
        await call.answer("❌ Kino topilmadi!", show_alert=True)
        return

    # Bahoni saqlash
    await db.add_rating(user_id, movie.id, rating)

    # Yangilangan reytingni olish
    avg_rating, count = await db.get_movie_rating(movie.id)

    await call.message.edit_text(
        _(
            "rate_saved",
            lang=lang,
            title=movie.title,
            user_rating_stars="⭐️" * rating,
            avg_rating=avg_rating,
            avg_rating_stars="⭐️" * int(avg_rating),
            count=count,
        )
    )
    await call.answer("✅ Baho saqlandi!")


@user_router.callback_query(F.data == "cancel_rating")
async def cancel_rating(call: CallbackQuery):
    """Bahoni bekor qilish"""
    user_id = call.from_user.id
    lang = await get_user_lang(user_id)
    await call.message.edit_text(_("rate_cancelled", lang=lang))
    await call.answer()


@user_router.callback_query(F.data.startswith("movie_stats_"))
async def movie_stats_callback(call: CallbackQuery):
    """Kino statistikasi"""
    user_id = call.from_user.id
    lang = await get_user_lang(user_id)
    movie_code = int(call.data.split("_")[2])
    movie = await db.get_movie_by_code(movie_code)

    if not movie:
        await call.answer("❌ Kino topilmadi!", show_alert=True)
        return

    rating = await db.get_movie_rating(movie.id)

    text = f"📊 <b>{movie.title}</b>\n\n"
    text += (
        _("movie_stats_views", lang=lang, views=format_number(movie.views_count)) + "\n"
    )

    if rating[1] > 0:
        stars = "⭐️" * int(rating[0])
        text += (
            _(
                "movie_stats_rating",
                lang=lang,
                stars=stars,
                avg_rating=rating[0],
                count=rating[1],
            )
            + "\n"
        )
    else:
        text += _("movie_stats_no_rating", lang=lang) + "\n"

    text += f"\n🔢 Kod: <code>{movie.code}</code>"

    await call.message.answer(text, parse_mode="HTML")
    await call.answer()


@user_router.inline_query()
async def inline_query_handler(inline_query: InlineQuery):
    """Inline rejim"""
    query = inline_query.query.strip()

    if not query:
        await inline_query.answer([])
        return

    # Qidiruv
    movies = await db.search_movies(query, limit=20)

    if not movies:
        await inline_query.answer([])
        return

    bot_info = await inline_query.bot.get_me()
    results = []

    for movie in movies:
        rating = await db.get_movie_rating(movie.id)
        stars = "⭐️" * int(rating[0]) if rating[1] > 0 else ""

        results.append(
            InlineQueryResultArticle(
                id=str(movie.id),
                title=movie.title,
                description=f"{movie.genre} | {movie.quality} {stars}",
                input_message_content=InputTextMessageContent(
                    message_text=f"🎬 <b>{movie.title}</b>\n\n"
                    f"{movie.genre} | {movie.quality}\n"
                    f"Kod: <code>{movie.code}</code>\n\n"
                    f"👉 @{bot_info.username}",
                    parse_mode="HTML",
                ),
            )
        )

    await inline_query.answer(results, cache_time=300)


# --- Admin Handlers ---


@admin_router.message(Command("admin"), IsAdmin())
async def admin_panel(message: Message, state: FSMContext):
    """Admin panel"""
    await state.clear()
    lang = await get_user_lang(message.from_user.id)

    stats = await db.get_global_stats()
    active_users = await db.get_active_users_count(7)

    text = (
        _("admin_panel_title", lang=lang) + "\n\n"
        f"👥 Jami foydalanuvchilar: {format_number(stats['users_count'])}\n"
        f"🟢 Aktiv (7 kun): {format_number(active_users)}\n"
        f"🎬 Jami kinolar: {format_number(stats['movies_count'])}\n"
        f"👁 Jami ko'rishlar: {format_number(stats['total_views'])}\n\n"
        f"Quyidagi amallardan birini tanlang:"
    )

    await message.answer(text, reply_markup=get_admin_panel_kb(), parse_mode="HTML")


@admin_router.callback_query(F.data == "admin_panel_back", IsAdminCallback())
async def admin_panel_back(call: CallbackQuery, state: FSMContext):
    """Admin panelga qaytish"""
    await state.clear()
    # Call admin_panel with a dummy message object for consistency
    dummy_message = Message(
        message_id=call.message.message_id,
        chat=call.message.chat,
        from_user=call.from_user,
    )
    await admin_panel(dummy_message, state)
    await call.answer()


# --- Kino Qo'shish (Add Movie) ---


@admin_router.callback_query(F.data == "admin_add_movie", IsAdminCallback())
async def add_movie_start(call: CallbackQuery, state: FSMContext):
    """Kino qo'shishni boshlash"""
    await state.clear()
    await call.message.edit_text(
        "📝 <b>Yangi kino qo'shish</b>\n\n"
        "1️⃣/11 Kino faylini (video yoki document) yuboring:\n\n"
        "💡 Maslahat: Video sifati HD yoki undan yuqori bo'lsin.",
        reply_markup=get_cancel_kb(),
        parse_mode="HTML",
    )
    await state.set_state(AdminStates.AddMovieFile)
    await call.answer()


@admin_router.message(AdminStates.AddMovieFile, IsAdmin())
async def get_movie_file(message: Message, state: FSMContext):
    """Kino faylini qabul qilish"""
    if message.video:
        file_id = message.video.file_id
    elif message.document:
        file_id = message.document.file_id
    else:
        await message.answer("❌ Iltimos, faqat video yoki document yuboring!")
        return

    await state.update_data(file_id=file_id)
    await message.answer(
        "2️⃣/11 Kino uchun noyob kodni kiriting:\n\n"
        "Masalan: <code>/code 1234</code>\n\n"
        "💡 Kod faqat raqamlardan iborat bo'lishi kerak.",
        reply_markup=get_cancel_kb(),
        parse_mode="HTML",
    )
    await state.set_state(AdminStates.AddMovieCode)


@admin_router.message(AdminStates.AddMovieCode, Command("code"), IsAdmin())
async def get_movie_code(message: Message, state: FSMContext, command: CommandObject):
    """Kino kodini qabul qilish"""
    if not command.args or not command.args.isdigit():
        await message.answer(
            "❌ Kod faqat raqamlardan iborat bo'lishi kerak!\n\nMasalan: <code>/code 1234</code>",
            parse_mode="HTML",
        )
        return

    movie_code = int(command.args)

    if await db.get_movie_by_code(movie_code):
        await message.answer(
            f"❌ <code>{movie_code}</code> kodi allaqachon mavjud. Boshqa kod kiriting.",
            parse_mode="HTML",
        )
        return

    await state.update_data(code=movie_code)
    await message.answer(
        "3️⃣/11 Kino nomini kiriting:\n\n" "Masalan: <code>Avatar 2</code>",
        reply_markup=get_cancel_kb(),
        parse_mode="HTML",
    )
    await state.set_state(AdminStates.AddMovieTitle)


@admin_router.message(AdminStates.AddMovieCode, IsAdmin())
async def get_movie_code_invalid(message: Message):
    """Noto'g'ri kod formati"""
    await message.answer(
        "❌ Noto'g'ri format!\n\n"
        "Kodni quyidagi formatda kiriting:\n"
        "<code>/code 1234</code>",
        parse_mode="HTML",
    )


@admin_router.message(AdminStates.AddMovieTitle, IsAdmin())
async def get_movie_title(message: Message, state: FSMContext):
    """Kino nomini qabul qilish"""
    if not message.text or len(message.text) < 2:
        await message.answer("❌ Kino nomi juda qisqa!")
        return

    await state.update_data(title=message.text)
    await message.answer(
        "4️⃣/11 Kino janrini kiriting:\n\n"
        "Masalan: <code>Fantastika, Jangari</code>\n\n"
        "💡 Bir nechta janrni vergul bilan ajratib yozishingiz mumkin.",
        reply_markup=get_cancel_kb(),
        parse_mode="HTML",
    )
    await state.set_state(AdminStates.AddMovieGenre)


@admin_router.message(AdminStates.AddMovieGenre, IsAdmin())
async def get_movie_genre(message: Message, state: FSMContext):
    """Janrni qabul qilish"""
    if not message.text or len(message.text) < 2:
        await message.answer("❌ Janr noto'g'ri!")
        return

    await state.update_data(genre=message.text)
    await message.answer(
        "5️⃣/11 Kino tavsifini kiriting:\n\n"
        "Yoki o'tkazib yuborish uchun: <code>/skip</code>",
        reply_markup=get_cancel_kb(),
        parse_mode="HTML",
    )
    await state.set_state(AdminStates.AddMovieDescription)


@admin_router.message(AdminStates.AddMovieDescription, IsAdmin())
async def get_movie_description(message: Message, state: FSMContext):
    """Tavsifni qabul qilish"""
    description = None if message.text == "/skip" else message.text

    await state.update_data(description=description)
    await message.answer(
        "6️⃣/11 Kino yilini kiriting:\n\n"
        "Masalan: <code>2024</code>\n"
        "O'tkazish: <code>/skip</code>",
        reply_markup=get_cancel_kb(),
        parse_mode="HTML",
    )
    await state.set_state(AdminStates.AddMovieYear)


@admin_router.message(AdminStates.AddMovieYear, IsAdmin())
async def get_movie_year(message: Message, state: FSMContext):
    """Yilni qabul qilish"""
    year = None
    if message.text != "/skip":
        try:
            year = int(message.text)
            if year < 1900 or year > datetime.now().year + 5:
                await message.answer("❌ Noto'g'ri yil!")
                return
        except ValueError:
            await message.answer("❌ Yil raqamlardan iborat bo'lishi kerak!")
            return

    await state.update_data(year=year)
    await message.answer(
        "7️⃣/11 Mamlakatni kiriting:\n\n"
        "Masalan: <code>AQSH, Angliya</code>\n"
        "O'tkazish: <code>/skip</code>",
        reply_markup=get_cancel_kb(),
        parse_mode="HTML",
    )
    await state.set_state(AdminStates.AddMovieCountry)


@admin_router.message(AdminStates.AddMovieCountry, IsAdmin())
async def get_movie_country(message: Message, state: FSMContext):
    """Mamlakatni qabul qilish"""
    country = None if message.text == "/skip" else message.text

    await state.update_data(country=country)
    await message.answer(
        "8️⃣/11 Kino davomiyligini kiriting (daqiqalarda):\n\n"
        "Masalan: <code>120</code>\n"
        "O'tkazish: <code>/skip</code>",
        reply_markup=get_cancel_kb(),
        parse_mode="HTML",
    )
    await state.set_state(AdminStates.AddMovieDuration)


@admin_router.message(AdminStates.AddMovieDuration, IsAdmin())
async def get_movie_duration(message: Message, state: FSMContext):
    """Davomiylikni qabul qilish"""
    duration = None
    if message.text != "/skip":
        try:
            duration = int(message.text)
            if duration < 1 or duration > 500:
                await message.answer("❌ Noto'g'ri davomiylik!")
                return
        except ValueError:
            await message.answer("❌ Davomiylik raqamlardan iborat bo'lishi kerak!")
            return

    await state.update_data(duration=duration)
    await message.answer(
        "9️⃣/11 Sifatni tanlang:", reply_markup=get_quality_kb(), parse_mode="HTML"
    )
    await state.set_state(AdminStates.AddMovieQuality)


@admin_router.callback_query(
    AdminStates.AddMovieQuality, F.data.startswith("quality_"), IsAdminCallback()
)
async def get_movie_quality(call: CallbackQuery, state: FSMContext):
    """Sifatni qabul qilish"""
    quality = call.data.split("_")[1]

    await state.update_data(quality=quality)
    await call.message.edit_text(
        "🔟/11 IMDb reytingini kiriting:\n\n"
        "Masalan: <code>8.5</code>\n"
        "O'tkazish: <code>/skip</code>",
        parse_mode="HTML",
    )
    await state.set_state(AdminStates.AddMovieIMDB)
    await call.answer()


@admin_router.message(AdminStates.AddMovieIMDB, IsAdmin())
async def get_movie_imdb(message: Message, state: FSMContext):
    """IMDb reytingini qabul qilish"""
    imdb_rating = None
    if message.text != "/skip":
        try:
            imdb_rating = float(message.text)
            if imdb_rating < 0 or imdb_rating > 10:
                await message.answer("❌ Reyting 0 dan 10 gacha bo'lishi kerak!")
                return
        except ValueError:
            await message.answer("❌ Reyting raqam bo'lishi kerak!")
            return

    await state.update_data(imdb_rating=imdb_rating)
    await message.answer(
        "1️⃣1️⃣/11 Thumbnail (rasm) yuboring:\n\n" "O'tkazish: <code>/skip</code>",
        reply_markup=get_cancel_kb(),
        parse_mode="HTML",
    )
    await state.set_state(AdminStates.AddMovieThumbnail)


@admin_router.message(AdminStates.AddMovieThumbnail, IsAdmin())
async def finalize_movie(message: Message, state: FSMContext):
    """Kinoni yakunlash va saqlash"""
    thumbnail_file_id = None
    lang = await get_user_lang(message.from_user.id)

    if message.text != "/skip":
        if message.photo:
            thumbnail_file_id = message.photo[-1].file_id
        else:
            await message.answer("❌ Rasm yuboring yoki /skip kiriting!")
            return

    data = await state.get_data()

    # Kinoni bazaga qo'shish
    try:
        movie: Movie = await db.add_movie(
            code=data["code"],
            file_id=data["file_id"],
            title=data["title"],
            genre=data["genre"],
            description=data.get("description"),
            year=data.get("year"),
            country=data.get("country"),
            duration=data.get("duration"),
            quality=data.get("quality", "HD"),
            imdb_rating=data.get("imdb_rating"),
            thumbnail_file_id=thumbnail_file_id,
        )

        logger.info(f"Yangi kino qo'shildi: {movie.title} (kod: {movie.code})")

    except Exception as e:
        logger.error(f"Kino qo'shishda xatolik: {e}")
        await message.answer(f"❌ Xatolik: {e}")
        await state.clear()
        return

    # Kanalga post yuborish
    bot_info = await bot.get_me()
    rating = await db.get_movie_rating(movie.id)

    post_text = format_movie_info(movie, rating, lang=lang)
    post_text += "\n\n👇 Kinoni olish uchun botga o'ting:"

    kb = InlineKeyboardBuilder()
    kb.button(
        text="🎬 Kinoni olish",
        url=f"https://t.me/{bot_info.username}?start=code_{movie.code}",
    )

    try:
        if thumbnail_file_id:
            await bot.send_photo(
                chat_id=config.CHANNEL_USERNAME,
                photo=thumbnail_file_id,
                caption=post_text,
                reply_markup=kb.as_markup(),
                parse_mode="HTML",
            )
        else:
            await bot.send_message(
                chat_id=config.CHANNEL_USERNAME,
                text=post_text,
                reply_markup=kb.as_markup(),
                parse_mode="HTML",
            )
        await message.answer(
            _("admin_movie_added", lang=lang, title=movie.title, code=movie.code),
            parse_mode="HTML",
        )
    except Exception as e:
        logger.error(f"Kanalga yuborishda xatolik: {e}")
        await message.answer(
            _("admin_movie_added_error", lang=lang, code=movie.code, error=e),
            parse_mode="HTML",
        )

    await state.clear()
    # Call admin_panel with a dummy message object for consistency
    dummy_message = Message(
        message_id=message.message_id, chat=message.chat, from_user=message.from_user
    )
    await admin_panel(dummy_message, state)


# --- Rassilka (Broadcast) ---


@admin_router.callback_query(F.data == "admin_broadcast", IsAdminCallback())
async def broadcast_start(call: CallbackQuery, state: FSMContext):
    """Rassilkani boshlash"""
    await state.clear()
    await call.message.edit_text(
        "📢 <b>Rassilka</b>\n\n"
        "Yubormoqchi bo'lgan xabaringizni yuboring (matn, rasm, video, va h.k.):",
        reply_markup=get_cancel_kb(),
        parse_mode="HTML",
    )
    await state.set_state(AdminStates.BroadcastMessage)
    await call.answer()


@admin_router.message(AdminStates.BroadcastMessage, IsAdmin())
async def broadcast_confirm(message: Message, state: FSMContext):
    """Rassilkani tasdiqlash"""
    await state.update_data(message_id=message.message_id, chat_id=message.chat.id)
    await message.answer(
        "✅ Xabar qabul qilindi!\n\n"
        "Rostdan ham barcha foydalanuvchilarga yuborilsinmi?",
        reply_markup=get_confirmation_kb("broadcast"),
    )
    await state.set_state(AdminStates.BroadcastConfirm)


@admin_router.callback_query(
    F.data == "confirm_broadcast", AdminStates.BroadcastConfirm, IsAdminCallback()
)
async def broadcast_execute(call: CallbackQuery, state: FSMContext):
    """Rassilkani bajarish"""
    data = await state.get_data()
    await state.clear()
    lang = await get_user_lang(call.from_user.id)

    user_ids = await db.get_all_user_ids()
    total = len(user_ids)
    sent = 0
    failed = 0
    blocked = 0

    msg = await call.message.edit_text(
        _("admin_broadcast_start", lang=lang) + "\n\n"
        f"{create_progress_bar(0, total)}\n"
        f"0 / {total}"
    )

    for i, user_id in enumerate(user_ids, 1):
        try:
            await bot.copy_message(
                chat_id=user_id,
                from_chat_id=data["chat_id"],
                message_id=data["message_id"],
            )
            sent += 1
        except TelegramForbiddenError:
            blocked += 1
        except Exception:
            failed += 1

        # Progress yangilash (har 50 tadan)
        if i % 50 == 0 or i == total:
            try:
                await msg.edit_text(
                    _("admin_broadcast_progress", lang=lang) + "\n\n"
                    f"{create_progress_bar(i, total)}\n"
                    f"{i} / {total}"
                )
            except Exception:
                pass

        await sleep(config.MAX_BROADCAST_RATE)

    result_text = _(
        "admin_broadcast_finish",
        lang=lang,
        sent=sent,
        blocked=blocked,
        failed=failed,
        total=total,
    )

    await msg.edit_text(result_text, parse_mode="HTML")
    await call.answer()


@admin_router.callback_query(F.data == "cancel_broadcast", IsAdminCallback())
async def broadcast_cancel(call: CallbackQuery, state: FSMContext):
    """Rassilkani bekor qilish"""
    await state.clear()
    await call.message.edit_text("❌ Rassilka bekor qilindi")
    # Call admin_panel with a dummy message object for consistency
    dummy_message = Message(
        message_id=call.message.message_id,
        chat=call.message.chat,
        from_user=call.from_user,
    )
    await admin_panel(dummy_message, state)
    await call.answer()


# --- Majburiy Obuna (Force Subscription) ---


@admin_router.callback_query(F.data == "admin_fsub", IsAdminCallback())
async def fsub_menu(call: CallbackQuery):
    """Majburiy obuna menyusi"""
    channels = await db.get_required_channels()
    channel_count = len(channels)

    text = f"🔐 <b>Majburiy obuna kanallari ({channel_count}/{config.MAX_CHANNELS})</b>\n\n"

    kb = InlineKeyboardBuilder()

    if channels:
        for ch in channels:
            link = f"ID: {ch.channel_id}"
            try:
                chat_info = await call.bot.get_chat(ch.channel_id)
                link = (
                    f"@{chat_info.username}"
                    if chat_info.username
                    else f"ID: {ch.channel_id}"
                )
            except Exception:
                link = f"ID: {ch.channel_id} (Topilmadi)"

            text += f"• {ch.title} | {link}\n"
            kb.button(text=f"❌ {ch.title}", callback_data=f"fsub_del_{ch.channel_id}")
    else:
        text += "Hozircha majburiy obuna kanallari yo'q."

    if channel_count < config.MAX_CHANNELS:
        kb.button(text="➕ Kanal qo'shish", callback_data="fsub_add")
    else:
        text += f"\n\n🛑 Maksimal kanal soniga ({config.MAX_CHANNELS}) yetildi."

    kb.button(text="⬅️ Ortga", callback_data="admin_panel_back")
    kb.adjust(1)

    await call.message.edit_text(text, reply_markup=kb.as_markup(), parse_mode="HTML")
    await call.answer()


@admin_router.callback_query(F.data == "fsub_add", IsAdminCallback())
async def fsub_add_start(call: CallbackQuery, state: FSMContext):
    """Kanal qo'shishni boshlash"""
    if await db.count_required_channels() >= config.MAX_CHANNELS:
        await call.answer(
            f"Maksimal {config.MAX_CHANNELS} ta kanal qo'shish mumkin.", show_alert=True
        )
        return

    await call.message.edit_text(
        "Yangi kanal <b>Username</b>'ini kiriting:\n\n"
        "Masalan: <code>@mychannel</code>\n\n"
        "⚠️ Bot ushbu kanalga <b>Admin</b> qilingan bo'lishi kerak!",
        parse_mode="HTML",
    )
    await state.set_state(AdminStates.AddChannelUsername)
    await call.answer()


@admin_router.message(AdminStates.AddChannelUsername, IsAdmin())
async def fsub_add_username(message: Message, state: FSMContext):
    """Kanal username'ini qabul qilish"""
    channel_username = message.text.strip()
    if not channel_username.startswith("@"):
        channel_username = "@" + channel_username

    try:
        chat = await bot.get_chat(channel_username)
        channel_id = chat.id

        member = await bot.get_chat_member(chat_id=channel_id, user_id=bot.id)
        if member.status not in ["administrator", "creator"]:
            await message.answer("❌ Bot bu kanalning admini emas!")
            return

        await state.update_data(channel_id=channel_id)
        await message.answer("Kanal nomini kiriting (bu nom tugmada ko'rinadi):")
        await state.set_state(AdminStates.AddChannelTitle)

    except TelegramBadRequest:
        await message.answer("❌ Bunday kanal topilmadi! Username'ni to'g'ri kiriting.")
    except Exception as e:
        await message.answer(f"❌ Xatolik: {e}")


@admin_router.message(AdminStates.AddChannelTitle, IsAdmin())
async def fsub_add_finish(message: Message, state: FSMContext):
    """Kanalni qo'shishni yakunlash"""
    data = await state.get_data()
    channel_id = data["channel_id"]
    title = message.text

    try:
        await db.add_required_channel(channel_id, title)
        await message.answer(f"✅ Kanal qo'shildi:\n{title} (ID: {channel_id})")
    except IntegrityError:
        await message.answer("❌ Bu kanal allaqachon qo'shilgan!")
    except Exception as e:
        await message.answer(f"❌ Xatolik: {e}")

    await state.clear()
    # Call admin_panel with a dummy message object for consistency
    dummy_message = Message(
        message_id=message.message_id, chat=message.chat, from_user=message.from_user
    )
    await admin_panel(dummy_message, state)


@admin_router.callback_query(F.data.startswith("fsub_del_"), IsAdminCallback())
async def fsub_delete(call: CallbackQuery):
    """Kanalni o'chirish"""
    channel_id = int(call.data.split("_")[2])

    async with db.session_maker() as session:
        stmt = delete(RequiredChannel).where(RequiredChannel.channel_id == channel_id)
        await session.execute(stmt)
        await session.commit()

    await call.answer("✅ Kanal o'chirildi!")
    await fsub_menu(call)


# --- Bekor qilish (Cancel) ---


@admin_router.callback_query(F.data == "cancel", IsAdminCallback())
async def cancel_action(call: CallbackQuery, state: FSMContext):
    """Amalni bekor qilish"""
    await state.clear()
    await call.message.edit_text("❌ Bekor qilindi")
    # Call admin_panel with a dummy message object for consistency
    dummy_message = Message(
        message_id=call.message.message_id,
        chat=call.message.chat,
        from_user=call.from_user,
    )
    await admin_panel(dummy_message, state)
    await call.answer()


# --- 8. Main Execution Logic (with Graceful Shutdown) ---


async def set_bot_commands():
    """Bot buyruqlarini sozlash"""
    commands = [
        BotCommand(command="start", description="Botni ishga tushirish"),
        BotCommand(command="help", description="Yordam"),
        BotCommand(command="search", description="Kino qidirish"),
        BotCommand(command="top", description="Top kinolar"),
        BotCommand(command="new", description="Yangi kinolar"),
        BotCommand(command="stats", description="Statistika"),
        BotCommand(command="admin", description="Admin panel"),
    ]
    await bot.set_my_commands(commands)


async def on_startup():
    """Bot ishga tushganda"""
    logger.info("Bot ishga tushmoqda...")

    # Database
    await db.init_db()
    logger.info("Database tayyor")

    # Bot buyruqlari
    await set_bot_commands()
    logger.info("Bot buyruqlari o'rnatildi")

    # Admin xabarnoma
    try:
        if config.ADMIN_ID != 0:
            await bot.send_message(
                config.ADMIN_ID, "✅ Bot muvaffaqiyatli ishga tushdi!"
            )
    except Exception as e:
        logger.warning(f"Admin xabarnomasi yuborishda xatolik: {e}")

    logger.info("Bot ishga tushdi!")


async def on_shutdown():
    """Bot to'xtaganda"""
    logger.info("Bot to'xtatilmoqda...")

    # Admin xabarnoma
    try:
        if config.ADMIN_ID != 0:
            await bot.send_message(config.ADMIN_ID, "⚠️ Bot to'xtatildi!")
    except Exception:
        pass

    await bot.session.close()
    logger.info("Bot to'xtatildi")


async def main():
    """Asosiy funksiya"""
    # Routerlarni ulash
    dp.include_router(admin_router)
    dp.include_router(user_router)

    # Middleware data
    dp["db"] = db
    dp["config"] = config

    # Startup va shutdown
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    # Polling
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        # Graceful shutdown handler (basic signal handling)
        import signal

        def handle_sigint(signum, frame):
            logger.info("SIGINT received, initiating graceful shutdown...")
            raise KeyboardInterrupt

        signal.signal(signal.SIGINT, handle_sigint)
        signal.signal(signal.SIGTERM, handle_sigint)

        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot foydalanuvchi tomonidan to'xtatildi (Graceful Shutdown)")
    except Exception as e:
        logger.error(f"Botda xatolik: {e}", exc_info=True)
