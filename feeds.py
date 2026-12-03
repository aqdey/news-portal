"""Concurrent RSS & Atom feed aggregator for Daily News (Malaysia-first, EN/BM, GMT+8)."""

from __future__ import annotations

import concurrent.futures
import html
import re
import threading
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from typing import Any

import httpx

USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
CACHE_TTL_SECONDS = 60  # Refresh every 60s
FETCH_TIMEOUT_SECONDS = 7.0
GMT8 = timezone(timedelta(hours=8))
MAX_AGE_7D = 7 * 86400
MAX_AGE_LATEST_48H = 48 * 3600

FEEDS: list[dict[str, str]] = [
    # Malaysia Local News (EN + BM, including Viral & Social)
    {"category": "local", "lang": "en", "source": "Lowyat.net", "type": "rss", "url": "https://www.lowyat.net/feed/"},
    {"category": "local", "lang": "en", "source": "Lowyat.net", "type": "rss", "url": "https://www.lowyat.net/feed/?paged=2"},
    {"category": "local", "lang": "en", "source": "SoyaCincau", "type": "rss", "url": "https://soyacincau.com/feed/"},
    {"category": "local", "lang": "en", "source": "SoyaCincau", "type": "rss", "url": "https://soyacincau.com/feed/?paged=2"},
    {"category": "local", "lang": "ms", "source": "SoyaCincau BM", "type": "rss", "url": "https://bm.soyacincau.com/feed/"},
    {"category": "local", "lang": "ms", "source": "SoyaCincau BM", "type": "rss", "url": "https://bm.soyacincau.com/feed/?paged=2"},
    {"category": "local", "lang": "en", "source": "WeirdKaya", "type": "rss", "url": "https://weirdkaya.com/feed/"},
    {"category": "local", "lang": "en", "source": "WeirdKaya", "type": "rss", "url": "https://weirdkaya.com/feed/?paged=2"},
    {"category": "local", "lang": "ms", "source": "Lobak Merah", "type": "rss", "url": "https://lobakmerah.com/feed/"},
    {"category": "local", "lang": "ms", "source": "Lobak Merah", "type": "rss", "url": "https://lobakmerah.com/feed/?paged=2"},
    {"category": "local", "lang": "ms", "source": "Siakap Keli", "type": "rss", "url": "https://siakapkeli.my/feed/"},
    {"category": "local", "lang": "ms", "source": "Siakap Keli", "type": "rss", "url": "https://siakapkeli.my/feed/?paged=2"},
    {"category": "local", "lang": "ms", "source": "Oh! Media", "type": "rss", "url": "https://ohmedia.my/feed/"},
    {"category": "local", "lang": "ms", "source": "Oh! Media", "type": "rss", "url": "https://ohmedia.my/feed/?paged=2"},
    {"category": "local", "lang": "en", "source": "The Rakyat Post", "type": "rss", "url": "https://www.therakyatpost.com/feed/"},
    {"category": "local", "lang": "en", "source": "The Rakyat Post", "type": "rss", "url": "https://www.therakyatpost.com/feed/?paged=2"},
    {"category": "local", "lang": "en", "source": "SAYS", "type": "rss", "url": "https://news.google.com/rss/search?q=site:says.com+when:7d&hl=en-MY&gl=MY&ceid=MY:en"},
    {"category": "local", "lang": "en", "source": "World of Buzz", "type": "rss", "url": "https://worldofbuzz.com/feed/"},
    {"category": "local", "lang": "en", "source": "World of Buzz", "type": "rss", "url": "https://worldofbuzz.com/feed/?paged=2"},
    {"category": "local", "lang": "en", "source": "Paul Tan", "type": "rss", "url": "https://paultan.org/feed/"},
    {"category": "local", "lang": "en", "source": "Paul Tan", "type": "rss", "url": "https://paultan.org/feed/?paged=2"},
    {"category": "local", "lang": "ms", "source": "Amanz", "type": "rss", "url": "https://amanz.my/feed/"},
    {"category": "local", "lang": "ms", "source": "Amanz", "type": "rss", "url": "https://amanz.my/feed/?paged=2"},
    {"category": "local", "lang": "en", "source": "TechNave", "type": "rss", "url": "https://technave.com/feed"},
    {"category": "local", "lang": "ms", "source": "CARI Forum", "type": "rss", "url": "https://bm.cari.com.my/forum.php?mod=rss"},
    {"category": "local", "lang": "en", "source": "Malay Mail", "type": "rss", "url": "https://www.malaymail.com/feed/rss/malaysia"},
    {"category": "local", "lang": "en", "source": "Free Malaysia Today", "type": "rss", "url": "https://www.freemalaysiatoday.com/feed/"},
    {"category": "local", "lang": "ms", "source": "Astro Awani", "type": "rss", "url": "https://www.astroawani.com/rss/latest/public"},
    {"category": "local", "lang": "en", "source": "The Star", "type": "rss", "url": "https://news.google.com/rss/search?q=site:thestar.com.my+when:7d&hl=en-MY&gl=MY&ceid=MY:en"},
    {"category": "local", "lang": "en", "source": "Sinar Daily", "type": "rss", "url": "https://news.google.com/rss/search?q=site:sinardaily.my+when:7d&hl=en-MY&gl=MY&ceid=MY:en"},
    {"category": "local", "lang": "en", "source": "Google News MY (EN)", "type": "rss", "url": "https://news.google.com/rss?hl=en-MY&gl=MY&ceid=MY:en"},
    {"category": "local", "lang": "ms", "source": "Google News MY (BM)", "type": "rss", "url": "https://news.google.com/rss?hl=ms-MY&gl=MY&ceid=MY:ms"},
    {"category": "local", "lang": "ms", "source": "Viral MY (BM)", "type": "rss", "url": "https://news.google.com/rss/search?q=Malaysia+viral+OR+tular+when:7d&hl=ms-MY&gl=MY&ceid=MY:ms"},
    {"category": "local", "lang": "en", "source": "Viral MY (EN)", "type": "rss", "url": "https://news.google.com/rss/search?q=Malaysia+viral+OR+trending+when:7d&hl=en-MY&gl=MY&ceid=MY:en"},
    {"category": "local", "lang": "en", "source": "Google Trends MY", "type": "rss", "url": "https://trends.google.com/trending/rss?geo=MY"},

    # Global & Asia News
    {"category": "global", "lang": "en", "source": "CNA Asia", "type": "rss", "url": "https://www.channelnewsasia.com/api/v1/rss-outbound-feed?_format=xml&category=6511"},
    {"category": "global", "lang": "en", "source": "Asia News", "type": "rss", "url": "https://news.google.com/rss/search?q=Asia+news+when:7d&hl=en-MY&gl=MY&ceid=MY:en"},
    {"category": "global", "lang": "en", "source": "BBC World", "type": "rss", "url": "https://feeds.bbci.co.uk/news/world/rss.xml"},
    {"category": "global", "lang": "en", "source": "Al Jazeera", "type": "rss", "url": "https://www.aljazeera.com/xml/rss/all.xml"},

    # Cybersecurity
    {"category": "cyber", "lang": "en", "source": "BleepingComputer", "type": "rss", "url": "https://www.bleepingcomputer.com/feed/"},
    {"category": "cyber", "lang": "en", "source": "The Hacker News", "type": "rss", "url": "https://feeds.feedburner.com/TheHackersNews"},
    {"category": "cyber", "lang": "en", "source": "SecurityWeek", "type": "rss", "url": "https://www.securityweek.com/feed/"},
    {"category": "cyber", "lang": "en", "source": "The Record", "type": "rss", "url": "https://therecord.media/feed"},
    {"category": "cyber", "lang": "en", "source": "Help Net Security", "type": "rss", "url": "https://www.helpnetsecurity.com/feed/"},
    {"category": "cyber", "lang": "en", "source": "CyberScoop", "type": "rss", "url": "https://cyberscoop.com/feed/"},
    {"category": "cyber", "lang": "en", "source": "Dark Reading", "type": "rss", "url": "https://www.darkreading.com/rss.xml"},
    {"category": "cyber", "lang": "en", "source": "Cybersecurity Dive", "type": "rss", "url": "https://www.cybersecuritydive.com/feeds/news/"},
    {"category": "cyber", "lang": "en", "source": "eSecurity Planet", "type": "rss", "url": "https://www.esecurityplanet.com/feed/"},
    {"category": "cyber", "lang": "en", "source": "CISA Advisories", "type": "rss", "url": "https://www.cisa.gov/cybersecurity-advisories/all.xml"},
    {"category": "cyber", "lang": "en", "source": "Malwarebytes", "type": "rss", "url": "https://www.malwarebytes.com/blog/feed/index.xml"},
    {"category": "cyber", "lang": "en", "source": "Graham Cluley", "type": "rss", "url": "https://grahamcluley.com/feed/"},
    {"category": "cyber", "lang": "en", "source": "Krebs on Security", "type": "rss", "url": "https://krebsonsecurity.com/feed/"},
    {"category": "cyber", "lang": "en", "source": "Cyber MY", "type": "rss", "url": "https://news.google.com/rss/search?q=cybersecurity+OR+data+breach+Malaysia+when:7d&hl=en-MY&gl=MY&ceid=MY:en"},

    # Technology
    {"category": "tech", "lang": "en", "source": "SoyaCincau", "type": "rss", "url": "https://soyacincau.com/feed/"},
    {"category": "tech", "lang": "ms", "source": "Amanz", "type": "rss", "url": "https://amanz.my/feed/"},
    {"category": "tech", "lang": "en", "source": "Lowyat.net", "type": "rss", "url": "https://www.lowyat.net/feed/"},
    {"category": "tech", "lang": "en", "source": "Lowyat.net", "type": "rss", "url": "https://www.lowyat.net/feed/?paged=2"},
    {"category": "tech", "lang": "en", "source": "The Star Tech", "type": "rss", "url": "https://news.google.com/rss/search?q=site:thestar.com.my/tech+when:7d&hl=en-MY&gl=MY&ceid=MY:en"},
    {"category": "tech", "lang": "en", "source": "Tech in Asia", "type": "rss", "url": "https://www.techinasia.com/feed"},
    {"category": "tech", "lang": "en", "source": "TechNave", "type": "rss", "url": "https://technave.com/feed"},
    {"category": "tech", "lang": "en", "source": "The Verge", "type": "rss", "url": "https://www.theverge.com/rss/index.xml"},
    {"category": "tech", "lang": "en", "source": "TechCrunch", "type": "rss", "url": "https://techcrunch.com/feed/"},
    {"category": "tech", "lang": "en", "source": "CNET", "type": "rss", "url": "https://www.cnet.com/rss/news/"},
    {"category": "tech", "lang": "en", "source": "InfoWorld", "type": "rss", "url": "https://www.infoworld.com/feed/"},
    {"category": "tech", "lang": "en", "source": "Ars Technica", "type": "rss", "url": "https://feeds.arstechnica.com/arstechnica/index"},

    # Health
    {"category": "health", "lang": "en", "source": "Healthline", "type": "rss", "url": "https://news.google.com/rss/search?q=site:healthline.com+when:7d&hl=en-US&gl=US&ceid=US:en"},
    {"category": "health", "lang": "en", "source": "Medical News Today", "type": "rss", "url": "https://news.google.com/rss/search?q=site:medicalnewstoday.com+when:7d&hl=en-US&gl=US&ceid=US:en"},
    {"category": "health", "lang": "en", "source": "BBC Health", "type": "rss", "url": "https://feeds.bbci.co.uk/news/health/rss.xml"},
    {"category": "health", "lang": "en", "source": "Health.com", "type": "rss", "url": "https://news.google.com/rss/search?q=site:health.com+when:7d&hl=en-US&gl=US&ceid=US:en"},
    {"category": "health", "lang": "en", "source": "ScienceDaily Health", "type": "rss", "url": "https://www.sciencedaily.com/rss/health_medicine.xml"},
    {"category": "health", "lang": "en", "source": "Health MY (EN)", "type": "rss", "url": "https://news.google.com/rss/search?q=health+OR+KKM+Malaysia+when:7d&hl=en-MY&gl=MY&ceid=MY:en"},
    {"category": "health", "lang": "ms", "source": "Kesihatan MY (BM)", "type": "rss", "url": "https://news.google.com/rss/search?q=kesihatan+OR+KKM+Malaysia+when:7d&hl=ms-MY&gl=MY&ceid=MY:ms"},
]

_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")
_NON_EN_MS_RE = re.compile(r"[¿¡ñáéíóúüçãõàèìòùâêîôûäöß]|[^\x00-\x7F\u2000-\u206F\u2100-\u27BF\U0001F300-\U0001FAFF]")
_SPORTS_RE = re.compile(
    r"\b(?:vs\.?|versus|premier league|champions league|saudi pro league|la liga|serie a|bundesliga|"
    r"liga super|europa league|fa cup|carabao cup|world cup|fifa|uefa|afc|bwf|badminton|football|soccer|"
    r"cricket|ipl|ilt20|t20|odi|nba|nfl|nhl|mlb|ufc|mma|f1|formula 1|grand prix|motogp|tennis|wimbledon|"
    r"olympics|paralympics|harimau malaya|selangor fc|terengganu fc|jdt|johor darul|bola sepak|"
    r"matchday|playoffs?|semifinal|quarterfinal|goalkeeper|striker|hat-trick)\b",
    re.IGNORECASE,
)
_SPORTS_SOURCES = (
    "flashscore", "sofascore", "livescore", "cricbuzz", "espncricinfo", "espn",
    "cricketworld", "goal.com", "skysports", "beinsports", "stadium astro", "reuters connect",
)
_MY_ALLOWED_SOURCES = (
    "malay mail", "free malaysia today", "fmt", "the star", "nst", "new straits times",
    "berita harian", "bharian", "harian metro", "hmetro", "sinar harian", "sinar daily", "sinardaily", "utusan",
    "astro awani", "bernama", "malaysiakini", "the edge", "borneo post", "kosmo",
    "says", "world of buzz", "soyacincau", "lowyat", "paul tan", "amanz", "technave",
    "cari", "the vibes", "focus malaysia", "malaysian reserve", "weirdkaya", "trp",
    "rakyat post", "therakyatpost", "lobak merah", "siakap keli", "oh! media", "ohmedia",
    "buletin tv3", "malaysiagazette", "malaysia gazette", "malaysianow",
    "malaysia tribune", "getaran", "viral my", "the sun", "thesundaily", "malaysia",
)
_NON_MY_TREND_DOMAINS = (
    "beritasatu.com", "kompas.com", "detik.com", "tribunnews.com",
    "cnnindonesia.com", "liputan6.com", "suara.com", "bola.net", "antaranews.com",
    "flashscore.com", "sofascore.com", "livescore.com", "cricketworld.com",
)


def _is_sports(title: str, desc: str, source: str) -> bool:
    src_l = source.lower()
    if any(s in src_l for s in _SPORTS_SOURCES):
        return True
    text = f"{title} {desc}"
    return bool(_SPORTS_RE.search(text))


_MS_WORDS = frozenset({
    "dan", "yang", "untuk", "dengan", "ini", "itu", "dari", "pada", "tidak", "akan", "dalam", "ada",
    "atau", "di", "ke", "oleh", "kerana", "selepas", "sebelum", "serta", "bukan", "sudah", "belum",
    "masih", "jika", "apabila", "katanya", "berkata", "menurut", "tetapi", "namun", "juga", "adalah",
    "boleh", "perlu", "telah", "sedang", "sebagai", "antara", "kepada", "daripada", "terhadap",
    "polis", "kerajaan", "menteri", "rakyat", "negara", "hari", "orang", "rumah", "jalan", "air",
})
_EN_WORDS = frozenset({
    "the", "and", "for", "that", "with", "this", "from", "are", "was", "have", "not", "will", "about",
    "after", "before", "says", "said", "over", "into", "new", "how", "why", "what", "when", "where",
    "who", "which", "their", "they", "been", "being", "has", "had", "more", "than", "could", "would",
    "should", "under", "between", "against", "amid", "during", "while", "because", "government",
})


def _detect_lang(title: str, desc: str, default_lang: str = "en") -> str:
    """Detect whether an article is English ('en') or Malay ('ms')."""
    words = {w.strip(".,!?:;\"'()[]—–-") for w in f"{title} {desc}".lower().split()}
    ms_hits = len(words & _MS_WORDS)
    en_hits = len(words & _EN_WORDS)
    if ms_hits > en_hits:
        return "ms"
    if en_hits > ms_hits:
        return "en"
    return default_lang


def _is_malaysian_source(source: str, link: str) -> bool:
    src_l = source.lower()
    link_l = link.lower()
    if any(s in src_l for s in _MY_ALLOWED_SOURCES):
        return True
    return ".my/" in link_l or link_l.endswith(".my")

_cache_lock = threading.Lock()
_cache: dict[str, tuple[float, dict[str, list[dict[str, Any]]]]] = {}
_bg_started = False


def _refresh_loop() -> None:
    """Keep feeds warm in the background every CACHE_TTL_SECONDS."""
    while True:
        time.sleep(CACHE_TTL_SECONDS)
        try:
            get_news(force_refresh=True)
        except Exception:
            pass


def start_background_refresher() -> None:
    global _bg_started
    with _cache_lock:
        if _bg_started:
            return
        _bg_started = True
    t = threading.Thread(target=_refresh_loop, daemon=True)
    t.start()


def _clean_text(raw: str | None, limit: int = 240) -> str:
    if not raw:
        return ""
    text = html.unescape(_TAG_RE.sub(" ", raw))
    text = _WS_RE.sub(" ", text).strip()
    if len(text) > limit:
        return text[: limit - 1].rstrip() + "…"
    return text


def _parse_dt(raw: str | None, fallback_hours_ago: int = 3) -> datetime:
    now_gmt8 = datetime.now(GMT8)
    if not raw:
        return now_gmt8 - timedelta(hours=fallback_hours_ago)
    raw = raw.strip()
    dt = None
    try:
        dt = parsedate_to_datetime(raw)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        dt = dt.astimezone(GMT8)
    except Exception:
        try:
            dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            dt = dt.astimezone(GMT8)
        except Exception:
            return now_gmt8 - timedelta(hours=fallback_hours_ago)

    # Guard against broken future timestamps (e.g. wrong timezone or future-dated RSS)
    if dt > now_gmt8 + timedelta(minutes=5):
        shifted = dt - timedelta(hours=8)
        if shifted <= now_gmt8 + timedelta(minutes=5):
            return min(shifted, now_gmt8)
        return now_gmt8 - timedelta(hours=6)
    return dt


def _time_ago(dt: datetime) -> str:
    now_gmt8 = datetime.now(GMT8)
    diff = max(0, int((now_gmt8 - dt).total_seconds()))
    if diff < 60:
        return "just now"
    if diff < 3600:
        return f"{diff // 60}m ago"
    if diff < 86400:
        return f"{diff // 3600}h ago"
    return f"{diff // 86400}d ago"


def _local_name(tag: str) -> str:
    return tag.split("}", 1)[-1] if "}" in tag else tag


def _find_child_text(elem: ET.Element, *names: str) -> str:
    for child in elem:
        if _local_name(child.tag) in names and child.text:
            return child.text.strip()
    return ""


def _extract_rss_image(elem: ET.Element) -> str:
    for child in elem:
        lname = _local_name(child.tag)
        if lname in ("thumbnail", "content") and child.attrib.get("url"):
            url = child.attrib["url"]
            if any(ext in url.lower() for ext in (".jpg", ".jpeg", ".png", ".webp", "image", "ichef")):
                return url
        if lname == "enclosure" and child.attrib.get("type", "").startswith("image/"):
            return child.attrib.get("url", "")
    return ""


def _parse_rss(content: bytes, category: str, source: str, limit: int = 25, default_lang: str = "en") -> list[dict[str, Any]]:
    root = ET.fromstring(content.lstrip(b"\xef\xbb\xbf \t\r\n"))
    items: list[dict[str, Any]] = []
    root_name = _local_name(root.tag)
    now_ts = datetime.now(GMT8).timestamp()

    if root_name == "rss":
        channel = root.find("channel")
        entries = channel.findall("item") if channel is not None else []
        for entry in entries[:limit]:
            title = _clean_text(_find_child_text(entry, "title"), 180)
            link = _find_child_text(entry, "link")
            desc = _clean_text(_find_child_text(entry, "description", "encoded"), 220)
            pub = _parse_dt(_find_child_text(entry, "pubDate", "date"))
            if (now_ts - pub.timestamp()) > MAX_AGE_7D:
                continue

            traffic = _find_child_text(entry, "approx_traffic")
            image = _extract_rss_image(entry)
            item_source = source
            for child in entry:
                if _local_name(child.tag) == "source" and child.text:
                    item_source = child.text.strip()
                    break

            # Google Trends RSS puts feed URL in <link>; real article is in <ht:news_item>
            if "trends.google.com/trending/rss" in link or traffic:
                if _NON_EN_MS_RE.search(title):
                    continue
                trend_keyword = title
                news_link = ""
                news_title = ""
                for child in entry:
                    if _local_name(child.tag) == "news_item":
                        n_url = _find_child_text(child, "news_item_url")
                        n_title = _clean_text(_find_child_text(child, "news_item_title"), 160)
                        n_pic = _find_child_text(child, "news_item_picture")
                        n_src = _find_child_text(child, "news_item_source")
                        if n_url:
                            news_link = n_url
                            news_title = n_title
                            if n_pic and not image:
                                image = n_pic
                            if n_src:
                                item_source = f"Trend · {n_src}"
                            break
                if any(dom in news_link.lower() for dom in _NON_MY_TREND_DOMAINS):
                    continue
                if news_link:
                    link = news_link
                    if news_title:
                        desc = news_title
                else:
                    link = f"https://www.google.com/search?q={httpx.QueryParams({'q': trend_keyword})['q']}"

            if not title or not link:
                continue
            if _is_sports(title, desc, item_source):
                continue
            if any(dom in link.lower() for dom in _NON_MY_TREND_DOMAINS):
                continue
            if category in ("local", "viral") and not _is_malaysian_source(item_source, link):
                continue
            metrics = {"traffic": f"{traffic} searches"} if traffic else {}
            items.append({
                "title": title,
                "summary": desc,
                "url": link,
                "source": item_source,
                "source_type": "trend" if traffic else "news",
                "category": category,
                "lang": _detect_lang(title, desc, default_lang),
                "published_ts": pub.timestamp(),
                "published_gmt8": pub.strftime("%H:%M"),
                "time_ago": _time_ago(pub),
                "image": image,
                "metrics": metrics,
            })
    elif root_name == "feed":
        entries = [c for c in root if _local_name(c.tag) == "entry"]
        for entry in entries[:limit]:
            title = _clean_text(_find_child_text(entry, "title"), 180)
            link = ""
            for child in entry:
                if _local_name(child.tag) == "link":
                    href = child.attrib.get("href", "")
                    rel = child.attrib.get("rel", "alternate")
                    if href and rel == "alternate":
                        link = href
                        break
                    if href and not link:
                        link = href
            desc = _clean_text(_find_child_text(entry, "summary", "content"), 220)
            pub = _parse_dt(_find_child_text(entry, "published", "updated"))
            if (now_ts - pub.timestamp()) > MAX_AGE_7D:
                continue
            if not title or not link:
                continue
            if _is_sports(title, desc, source):
                continue
            if any(dom in link.lower() for dom in _NON_MY_TREND_DOMAINS):
                continue
            if category in ("local", "viral") and not _is_malaysian_source(source, link):
                continue
            items.append({
                "title": title,
                "summary": desc,
                "url": link,
                "source": source,
                "source_type": "news",
                "category": category,
                "lang": _detect_lang(title, desc, default_lang),
                "published_ts": pub.timestamp(),
                "published_gmt8": pub.strftime("%H:%M"),
                "time_ago": _time_ago(pub),
                "image": _extract_rss_image(entry),
                "metrics": {},
            })
    return items


def _fetch_single(client: httpx.Client, feed: dict[str, str]) -> list[dict[str, Any]]:
    try:
        resp = client.get(feed["url"])
        resp.raise_for_status()
        return _parse_rss(resp.content, feed["category"], feed["source"], default_lang=feed.get("lang", "en"))
    except Exception:
        return []


def get_news(force_refresh: bool = False) -> dict[str, Any]:
    """Fetch, cache, and return categorized news (<=7d) and Latest (<=48h) in GMT+8."""
    now = time.time()

    with _cache_lock:
        cached = _cache.get("MY")
        if cached and not force_refresh and (now - cached[0]) < CACHE_TTL_SECONDS:
            sections = cached[1]
            cached_age = int(now - cached[0])
        else:
            sections = None
            cached_age = 0

    if sections is None:
        collected: list[dict[str, Any]] = []
        limits = httpx.Limits(max_connections=20, max_keepalive_connections=10)
        with httpx.Client(
            timeout=FETCH_TIMEOUT_SECONDS,
            follow_redirects=True,
            headers={"User-Agent": USER_AGENT},
            limits=limits,
        ) as client:
            with concurrent.futures.ThreadPoolExecutor(max_workers=16) as pool:
                for result in pool.map(lambda f: _fetch_single(client, f), FEEDS):
                    collected.extend(result)

        grouped: dict[str, list[dict[str, Any]]] = {
            "latest": [],
            "local": [],
            "global": [],
            "cyber": [],
            "tech": [],
            "health": [],
        }
        seen: set[tuple[str, str]] = set()
        for item in collected:
            cat = item["category"]
            key = (cat, item["title"].lower()[:70])
            if key in seen:
                continue
            seen.add(key)
            grouped.setdefault(cat, []).append(item)

        for cat in ("local", "global", "cyber", "tech", "health"):
            cat_items = grouped[cat]
            cat_items.sort(key=lambda x: x["published_ts"], reverse=True)
            grouped[cat] = cat_items[: (800 if cat == "local" else 300)]

        # Latest tab: only items within last 48h across all related tabs
        now_ts = datetime.now(GMT8).timestamp()
        latest_pool: list[dict[str, Any]] = []
        seen_latest: set[str] = set()
        tab_labels = {
            "local": "Malaysia Local",
            "global": "Global",
            "cyber": "Cybersecurity",
            "tech": "Technology",
            "health": "Health",
        }
        for src_cat in ("local", "global", "cyber", "tech", "health"):
            for it in grouped[src_cat]:
                if (now_ts - it["published_ts"]) <= MAX_AGE_LATEST_48H:
                    tkey = it["title"].lower()[:70]
                    if tkey not in seen_latest:
                        seen_latest.add(tkey)
                        copy_it = dict(it)
                        copy_it["parent_tab"] = tab_labels[src_cat]
                        latest_pool.append(copy_it)
        latest_pool.sort(key=lambda x: x["published_ts"], reverse=True)
        # Keep at most 5 newest stories per source in Latest so busy feeds don't flood it
        per_source: dict[str, int] = {}
        capped_latest: list[dict[str, Any]] = []
        for it in latest_pool:
            src_key = it["source"]
            if per_source.get(src_key, 0) >= 5:
                continue
            per_source[src_key] = per_source.get(src_key, 0) + 1
            capped_latest.append(it)
            if len(capped_latest) >= 800:
                break
        grouped["latest"] = capped_latest

        with _cache_lock:
            _cache["MY"] = (time.time(), grouped)
            cached_age = 0
        sections = grouped
        start_background_refresher()

    return {
        "region": "MY",
        "region_label": "Malaysia",
        "updated_at": datetime.now(GMT8).strftime("%d %b %Y, %I:%M %p GMT+8"),
        "cache_age_seconds": cached_age,
        "sections": sections,
    }
