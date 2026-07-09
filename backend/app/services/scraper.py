import httpx
from google_play_scraper import app as gp_app, reviews, Sort

def get_gplay_metadata(app_id: str) -> dict:
    """Fetch Google Play Store metadata."""
    meta = gp_app(app_id, lang="en", country="us")
    return meta

def get_gplay_reviews(app_id: str, count: int = 200) -> list[dict]:
    """Fetch Google Play Store reviews."""
    try:
        result, _ = reviews(
            app_id,
            lang="en",
            country="us",
            sort=Sort.NEWEST,
            count=count
        )
        return [{"content": str(r.get("content", "")), "score": int(r.get("score", 5))} for r in result]
    except Exception:
        return []

def get_apple_metadata(app_id: str) -> dict:
    """Fetch Apple App Store metadata via iTunes Search API."""
    url = f"https://itunes.apple.com/lookup?id={app_id}"
    resp = httpx.get(url, timeout=10)
    resp.raise_for_status()
    results = resp.json().get("results", [])
    if not results:
        raise ValueError("Apple App not found")
    data = results[0]
    
    return {
        "title":             data.get("trackName", ""),
        "size":              int(data.get("fileSizeBytes", 0)),
        "price":             data.get("price", 0),
        "contentRating":     data.get("contentAdvisoryRating", "4+"),
        "genre":             data.get("primaryGenreName", "Games"),
        "released":          data.get("releaseDate", ""),
        "updated":           data.get("currentVersionReleaseDate", ""),
        "requiredOsVersion": data.get("minimumOsVersion", "12"),
        "developerId":       str(data.get("artistId", "")),
        "developer":         data.get("artistName", ""),
    }

def get_apple_reviews(app_id: str) -> list[dict]:
    """Fetch Apple App Store reviews via customer reviews RSS feed."""
    # iTunes RSS feed returns up to 50 reviews
    url = f"https://itunes.apple.com/rss/customerreviews/id={app_id}/sortby=mostrecent/json"
    try:
        resp = httpx.get(url, timeout=10)
        if resp.status_code != 200:
            return []
        
        feed = resp.json().get("feed", {})
        entries = feed.get("entry", [])
        
        # If there is only 1 entry, entry could be a dict instead of a list
        if isinstance(entries, dict):
            entries = [entries]
            
        reviews = []
        for entry in entries:
            # First entry is sometimes general app info, skip it
            if "author" not in entry:
                continue
            content = entry.get("content", {}).get("label", "")
            rating = entry.get("im:rating", {}).get("label", "5")
            reviews.append({
                "content": content,
                "score": int(rating)
            })
        return reviews
    except Exception:
        return []
