import pytest
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime
from bot_combined import (
    format_number, create_progress_bar, validate_rating, validate_movie_code,
    format_movie_info, Movie, Config, _
)

# Mock the database and config for isolated testing
@pytest.fixture
def mock_db():
    """Mock Database object for testing handlers"""
    mock = MagicMock()
    mock.get_movie_rating = AsyncMock(return_value=(4.5, 10))
    return mock

@pytest.fixture
def mock_movie():
    """Mock Movie object"""
    return Movie(
        id=1,
        code=1234,
        file_id="file_123",
        title="Avatar 2",
        genre="Fantastika, Jangari",
        description="Ajoyib film",
        year=2022,
        country="AQSH",
        duration=192,
        quality="Full HD",
        imdb_rating=7.6,
        thumbnail_file_id="thumb_123",
        views_count=1500,
        is_active=True,
        added_at=datetime.utcnow()
    )

# --- 1. Utility Function Tests ---

def test_format_number():
    """format_number funksiyasini test qilish"""
    assert format_number(999) == "999"
    assert format_number(1000) == "1.0K"
    assert format_number(1500) == "1.5K"
    assert format_number(1000000) == "1.0M"
    assert format_number(2500000) == "2.5M"

def test_create_progress_bar():
    """create_progress_bar funksiyasini test qilish"""
    assert create_progress_bar(0, 100) == "░░░░░░░░░░ 0%"
    assert create_progress_bar(50, 100) == "█████░░░░░ 50%"
    assert create_progress_bar(100, 100) == "██████████ 100%"
    assert create_progress_bar(33, 100) == "███░░░░░░░ 33%"
    assert create_progress_bar(0, 0) == "░░░░░░░░░░ 0%" # Edge case

def test_validate_rating():
    """validate_rating funksiyasini test qilish"""
    assert validate_rating(1) is True
    assert validate_rating(5) is True
    assert validate_rating(0) is False
    assert validate_rating(6) is False

def test_validate_movie_code():
    """validate_movie_code funksiyasini test qilish"""
    assert validate_movie_code("12345") == 12345
    assert validate_movie_code("0") is None
    assert validate_movie_code("-10") is None
    assert validate_movie_code("abc") is None

def test_format_movie_info(mock_movie):
    """format_movie_info funksiyasini test qilish"""
    # Test with rating and stats
    output = format_movie_info(mock_movie, rating=(4.5, 10), include_stats=True)
    assert "🎬 <b>Avatar 2</b>" in output
    assert "📝 Ajoyib film" in output
    assert "⏱ Davomiyligi: 3 soat 12 daqiqa" in output
    assert "⭐️ IMDb: 7.6/10" in output
    assert "📊 Baho: ⭐️⭐️⭐️⭐️ (4.5/5) - 10 ta ovoz" in output
    assert "👁 Ko'rishlar: 1.5K" in output
    assert "🔢 Kod: <code>1234</code>" in output
    
    # Test without rating and stats
    output_simple = format_movie_info(mock_movie, include_stats=False)
    assert "📊 Baho:" not in output_simple
    assert "👁 Ko'rishlar:" not in output_simple

# --- 2. Localization Test ---

def test_localization_uz():
    """O'zbekcha lokalizatsiyani test qilish"""
    # Oddiy kalit
    assert _("invalid_code_format", lang="uz") == "❌ Noto'g'ri kod formati!"
    
    # Argumentli kalit
    assert _("movie_not_found", lang="uz", code=999) == "❌ <code>999</code> kodli kino topilmadi.\n\n🔍 Qidirish tugmasidan foydalaning yoki to'g'ri kodni kiriting."

def test_localization_en():
    """Inglizcha lokalizatsiyani test qilish"""
    # Oddiy kalit
    assert _("invalid_code_format", lang="en") == "❌ Invalid code format!"
    
    # Argumentli kalit
    assert _("movie_not_found", lang="en", code=999) == "❌ Movie with code <code>999</code> not found.\n\n🔍 Use the search button or enter the correct code."

def test_localization_fallback():
    """Mavjud bo'lmagan til uchun fallbackni test qilish"""
    # Mavjud bo'lmagan til, lekin kalit mavjud (uz ga tushadi)
    assert _("invalid_code_format", lang="fr") == "❌ Noto'g'ri kod formati!"
    
    # Mavjud bo'lmagan kalit
    assert _("non_existent_key", lang="uz") == "!!! Missing translation for non_existent_key !!!"

# --- 3. Mock Handler Test (Example for future full handler testing) ---

@pytest.mark.asyncio
async def test_send_movie_to_user_not_subscribed():
    """Obuna bo'lmagan foydalanuvchiga kino yuborishni test qilish"""
    # Mock objects
    mock_bot = AsyncMock()
    mock_db = MagicMock()
    
    # Mock check_subscription to return False (not subscribed)
    mock_kb = MagicMock()
    mock_check_sub = AsyncMock(return_value=(False, mock_kb))
    
    # Temporarily replace the function in the module for testing
    from bot_combined import check_subscription
    original_check_sub = check_subscription
    check_subscription = mock_check_sub
    
    try:
        from bot_combined import send_movie_to_user
        await send_movie_to_user(123, 456, mock_db, "uz")
        
        # Tekshirish: bot.send_message chaqirilganmi?
        mock_bot.send_message.assert_called_once()
        args, kwargs = mock_bot.send_message.call_args
        
        # Tekshirish: obuna bo'lish xabari yuborilganmi?
        assert "Kinoni olishdan oldin kanallarga obuna bo'ling" in args[1]
        assert kwargs['reply_markup'] == mock_kb
        
    finally:
        # Restore the original function
        from bot_combined import check_subscription
        check_subscription = original_check_sub
