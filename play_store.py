"""Play Store review fetching and local request caching."""

import hashlib
import json
import re
from pathlib import Path
from urllib.parse import parse_qs, urlparse


COUNTRIES = {
    "United States": "us",
    "United Kingdom": "gb",
    "Canada": "ca",
    "Australia": "au",
    "India": "in",
    "Germany": "de",
    "France": "fr",
    "Spain": "es",
    "Italy": "it",
    "Japan": "jp",
    "Brazil": "br",
    "Mexico": "mx",
    "Netherlands": "nl",
    "New Zealand": "nz",
    "Singapore": "sg",
    "South Africa": "za",
}
CACHE_DIR = Path(__file__).with_name(".review_cache")
APP_ID_PATTERN = re.compile(r"[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)+")


class PlayStoreFetchError(Exception):
    """Raised when the scraper cannot fetch or parse a review response."""


def parse_app_identifier(value: str) -> str | None:
    """Extract and validate an Android package ID or Play Store details URL."""
    value = value.strip()
    parsed = urlparse(value)
    if parsed.scheme or parsed.netloc:
        if (
            parsed.scheme not in {"http", "https"}
            or parsed.hostname != "play.google.com"
            or parsed.path.rstrip("/") != "/store/apps/details"
        ):
            return None
        value = parse_qs(parsed.query).get("id", [""])[0]

    if not APP_ID_PATTERN.fullmatch(value):
        return None
    return value


def fetch_play_store_reviews(
    app_id: str, country: str, count: int, refresh: bool = False
) -> list[dict[str, object]]:
    """Return cached or newly fetched English reviews, keeping only app fields."""
    if not 1 <= count <= 1000:
        raise ValueError("Review count must be between 1 and 1,000.")

    request = json.dumps(
        {"app_id": app_id, "country": country, "count": count, "lang": "en", "sort": "newest"},
        sort_keys=True,
    )
    cache_key = hashlib.sha256(request.encode("utf-8")).hexdigest()
    cache_path = CACHE_DIR / f"{cache_key}.json"

    if not refresh:
        try:
            cached = json.loads(cache_path.read_text(encoding="utf-8"))
            if isinstance(cached, list):
                return cached
        except (OSError, ValueError):
            pass

    try:
        from google_play_scraper import Sort, reviews
        from google_play_scraper.exceptions import GooglePlayScraperException
    except ImportError as error:
        raise PlayStoreFetchError("The Play Store scraper is not installed.") from error

    try:
        scraped_reviews, _ = reviews(
            app_id,
            lang="en",
            country=country,
            sort=Sort.NEWEST,
            count=count,
        )
    except (
        GooglePlayScraperException,
        OSError,
        ValueError,
        IndexError,
        KeyError,
        TypeError,
    ) as error:
        raise PlayStoreFetchError("The Play Store review request failed.") from error

    records = []
    for review in scraped_reviews:
        review_date = review.get("at")
        version = review.get("reviewCreatedVersion")
        records.append(
            {
                "review_text": review.get("content") or "",
                "rating": review.get("score"),
                "date": review_date.isoformat()
                if hasattr(review_date, "isoformat")
                else review_date,
                "app_version": version.strip()
                if isinstance(version, str) and version.strip()
                else "unknown",
            }
        )

    try:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(records), encoding="utf-8")
    except OSError:
        pass
    return records