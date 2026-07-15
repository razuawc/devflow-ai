import uuid

import pytest

from app.utils.helpers import (
    format_bytes,
    generate_uuid,
    parse_user_agent,
    sanitize_filename,
    slugify,
    truncate_text,
)


class TestSlugify:
    def test_basic(self):
        assert slugify("Hello World") == "hello-world"

    def test_with_special_chars(self):
        assert slugify("Hello, World! How are you?") == "hello-world-how-are-you"

    def test_multiple_spaces_and_dashes(self):
        assert slugify("  Hello   World  ") == "hello-world"

    def test_max_length(self):
        result = slugify("a" * 200, max_length=10)
        assert len(result) <= 10

    def test_max_length_no_trailing_dash(self):
        result = slugify("hello-world-test", max_length=12)
        assert not result.endswith("-")

    def test_empty_string(self):
        assert slugify("") == ""

    def test_only_special_chars(self):
        assert slugify("!!! @@@ ###") == ""


class TestTruncateText:
    def test_short_text(self):
        assert truncate_text("Hello", max_length=10) == "Hello"

    def test_exact_length(self):
        text = "A" * 200
        assert truncate_text(text, max_length=200) == text

    def test_truncation(self):
        text = "Hello World This Is A Long Sentence"
        result = truncate_text(text, max_length=20)
        assert len(result) <= 23
        assert result.endswith("...")

    def test_custom_suffix(self):
        text = "Hello World This Is Long"
        result = truncate_text(text, max_length=15, suffix=" [..]")
        assert result.endswith(" [..]")

    def test_word_boundary(self):
        text = "Hello World Testing"
        result = truncate_text(text, max_length=10)
        assert result == "Hello..."

    def test_empty_string(self):
        assert truncate_text("") == ""


class TestFormatBytes:
    def test_zero(self):
        assert format_bytes(0) == "0 B"

    def test_bytes(self):
        assert format_bytes(500) == "500.00 B"

    def test_kilobytes(self):
        assert format_bytes(2048) == "2.00 KB"
        assert format_bytes(1500) == "1.46 KB"

    def test_megabytes(self):
        result = format_bytes(5 * 1024 * 1024)
        assert "MB" in result
        assert "5.00" in result

    def test_gigabytes(self):
        result = format_bytes(3 * 1024 ** 3)
        assert "GB" in result
        assert "3.00" in result

    def test_terabytes(self):
        result = format_bytes(2 * 1024 ** 4)
        assert "TB" in result

    def test_petabytes(self):
        result = format_bytes(1024 ** 5)
        assert "PB" in result

    def test_large_number(self):
        result = format_bytes(10 ** 15)
        assert isinstance(result, str)


class TestParseUserAgent:
    def test_none(self):
        result = parse_user_agent(None)
        assert result == {"browser": "unknown", "os": "unknown", "device": "unknown"}

    def test_empty(self):
        result = parse_user_agent("")
        assert result == {"browser": "unknown", "os": "unknown", "device": "unknown"}

    def test_chrome_windows(self):
        ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0"
        result = parse_user_agent(ua)
        assert result["browser"] == "chrome"
        assert result["os"] == "windows"
        assert result["device"] == "desktop"

    def test_firefox_macos(self):
        ua = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) Gecko/20100101 Firefox/121.0"
        result = parse_user_agent(ua)
        assert result["browser"] == "firefox"
        assert result["os"] == "macos"
        assert result["device"] == "desktop"

    def test_safari_mobile(self):
        ua = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0) AppleWebKit/605.1.15 Mobile/15E148 Safari/604.1"
        result = parse_user_agent(ua)
        assert result["browser"] == "safari"
        assert result["os"] == "ios"
        assert result["device"] == "mobile"

    def test_edge_desktop(self):
        ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Edge/120.0.0.0"
        result = parse_user_agent(ua)
        assert result["browser"] == "edge"

    def test_android_chrome(self):
        ua = "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/120.0.0.0 Mobile Safari/537.36"
        result = parse_user_agent(ua)
        assert result["os"] == "android"
        assert result["device"] == "mobile"

    def test_ipad_tablet(self):
        ua = "Mozilla/5.0 (iPad; CPU OS 17_0) AppleWebKit/605.1.15 Mobile/15E148 Safari/604.1"
        result = parse_user_agent(ua)
        assert result["device"] == "tablet"

    def test_opera(self):
        ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 OPR/100.0.0.0"
        result = parse_user_agent(ua)
        assert result["browser"] == "opera"

    def test_internet_explorer(self):
        ua = "Mozilla/5.0 (Windows NT 10.0; Trident/7.0; rv:11.0)"
        result = parse_user_agent(ua)
        assert result["browser"] == "internet explorer"

    def test_linux_unknown_browser(self):
        ua = "SomeRandomBrowser/1.0 (Linux)"
        result = parse_user_agent(ua)
        assert result["browser"] == "other"
        assert result["os"] == "linux"


class TestSanitizeFilename:
    def test_basic(self):
        result = sanitize_filename("my document.pdf")
        assert result.endswith(".pdf")
        assert "my-document" in result

    def test_no_extension(self):
        result = sanitize_filename("mydoc")
        assert "mydoc" in result

    def test_special_chars_removed(self):
        result = sanitize_filename("hello!!! @world?.txt")
        assert result.count(".") == 1
        assert "hello-world" in result.lower()

    def test_spaces_replaced(self):
        result = sanitize_filename("file name with spaces.docx")
        assert "-" in result
        assert " " not in result


class TestGenerateUuid:
    def test_returns_uuid_object(self):
        result = generate_uuid()
        assert isinstance(result, uuid.UUID)

    def test_unique_values(self):
        results = {generate_uuid() for _ in range(100)}
        assert len(results) == 100

    def test_version_4(self):
        result = generate_uuid()
        assert result.version == 4
