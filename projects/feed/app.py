import html
import re
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import requests
from flask import Blueprint, jsonify

bp = Blueprint("feed", __name__)

FEEDS = {
    'NBER papers': 'https://back.nber.org/rss/new.xml',
    'Journal of Labor Economics': 'https://www.journals.uchicago.edu/action/showFeed?type=etoc&feed=rss&jc=jole',
    'Journal of Political Economy': 'https://www.journals.uchicago.edu/action/showFeed?type=etoc&feed=rss&jc=jpe',
    'Liberty Street Economics': 'https://libertystreeteconomics.newyorkfed.org/feed/',
    'FEDS Notes': 'https://www.federalreserve.gov/feeds/feds_notes.xml',
    'BEA releases': 'https://apps.bea.gov/rss/rss.xml',
    'Census indicators': 'https://www.census.gov/economic-indicators/indicator.xml',
    # arXiv's RSS is empty at weekends; its API always has the latest papers
    'arXiv CS': 'https://export.arxiv.org/api/query?search_query=cat:cs.*&sortBy=submittedDate&sortOrder=descending&max_results=15',
    'arXiv Quant Finance': 'https://export.arxiv.org/api/query?search_query=cat:q-fin.*&sortBy=submittedDate&sortOrder=descending&max_results=15',
    'Netflix': 'https://netflixtechblog.com/feed',
    'Lyft': 'https://eng.lyft.com/feed',
    'Spotify': 'https://engineering.atspotify.com/feed',
    'Meta': 'https://engineering.fb.com/rss',
    'Airbnb': 'https://medium.com/feed/airbnb-engineering',
    'GitHub': 'https://github.blog/feed',
    'Stack Overflow': 'https://stackoverflow.blog/feed',
    'Slack': 'https://slack.engineering/feed',
    'DraftKings': 'https://medium.com/feed/draftkings-engineering',
    'FanDuel': 'https://medium.com/feed/fanduel-life/tagged/engineering',
    'Hacker News': 'https://news.ycombinator.com/rss',
    'NPR': 'https://feeds.npr.org/1019/rss.xml',
    'Bloomberg Markets': 'https://feeds.bloomberg.com/markets/news.rss',
    'Bloomberg Politics': 'https://feeds.bloomberg.com/politics/news.rss',
    'Bloomberg Technology': 'https://feeds.bloomberg.com/technology/news.rss',
    'Bloomberg Economics': 'https://feeds.bloomberg.com/economics/news.rss',
    'CNBC Wealth': 'https://www.cnbc.com/id/10001054/device/rss/rss.html',
    # Thomson Reuters' own feed refuses requests from Vercel
    'Thomson Reuters': 'https://news.google.com/rss/search?q=site:thomsonreuters.com/en/press-releases+when:1y&hl=en-US&gl=US&ceid=US:en',
    'JMLR': 'https://www.jmlr.org/jmlr.xml',
    'NASA JPL': 'https://www.jpl.nasa.gov/feeds/news/',
    'NASA Image of the Day': 'https://www.nasa.gov/feeds/iotd-feed/',
    'NASA Technology': 'https://www.nasa.gov/technology/feed/',
    'Fed commercial paper rates': 'http://www.federalreserve.gov/feeds/Data/CP_RATES.xml',
    'Nate Silver': 'https://www.natesilver.net/feed',
}

MAX_ITEMS = 15
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; IrisFeedReader/1.0)"}


@bp.route("/items")
def items():
    response = jsonify(get_feeds(FEEDS))
    # Let Vercel's CDN answer repeat visits, refreshing every 15 minutes
    response.headers["Cache-Control"] = "public, s-maxage=900, stale-while-revalidate=3600"
    return response


def get_feeds(sources):
    """Fetch every {name: url} feed at once. A feed that fails gets an error, not an exception."""
    with ThreadPoolExecutor(max_workers=len(sources)) as pool:
        return list(pool.map(lambda source: get_feed(*source), sources.items()))


def get_feed(name, url):
    feed = {"source": name, "items": [], "error": None}
    try:
        response = requests.get(url, timeout=5, headers=HEADERS)
        response.raise_for_status()
        # Some feeds, such as NBER's, have no dates, so fall back to when the file last changed.
        modified = to_iso(response.headers.get("Last-Modified", ""))
        feed["items"] = parse(response.content, modified)
        if not feed["items"]:
            feed["error"] = "empty"
    except requests.exceptions.Timeout:
        feed["error"] = "timed out"
    except requests.exceptions.HTTPError as e:
        feed["error"] = f"HTTP {e.response.status_code}"
    except requests.exceptions.RequestException:
        feed["error"] = "could not connect"
    except ET.ParseError:
        feed["error"] = "not a valid feed"
    return feed


def parse(content, modified=None):
    """Read RSS 2.0, RSS 1.0 (RDF) or Atom."""
    root = ET.fromstring(content.strip())
    entries = [e for e in root.iter() if tag(e) in ("item", "entry")]
    head = next((e for e in root if tag(e) == "channel"), root)
    feed_date = date_of(head) or modified
    items = []
    for entry in entries[:MAX_ITEMS]:
        title, link = text_of(entry, "title"), link_of(entry)
        if source := text_of(entry, "source"):  # Google News titles end in "- Source"
            title = title.removesuffix(f"- {source}").strip()
        if title and link:
            date = date_of(entry)
            items.append({"title": title, "link": link, "date": date, "sort": date or feed_date})
    return items


def tag(element):
    return element.tag.rsplit("}", 1)[-1] if isinstance(element.tag, str) else ""


def text_of(parent, name):
    for child in parent:
        if tag(child) == name:
            text = re.sub(r"</?[a-zA-Z][^>]*>", "", html.unescape("".join(child.itertext())))
            return " ".join(text.split())
    return ""


def link_of(entry):
    for child in entry:
        if tag(child) == "link" and child.get("rel", "alternate") == "alternate":
            link = (child.text or "").strip() or child.get("href", "")
            if link.startswith(("http://", "https://")):
                return link
    return None


def date_of(parent):
    """The first readable date, as ISO 8601 in UTC."""
    for name in ("pubDate", "published", "date", "updated", "lastBuildDate"):
        if date := to_iso(text_of(parent, name)):
            return date
    return None


def to_iso(value):
    for read in (parsedate_to_datetime, datetime.fromisoformat):
        try:
            date = read(value)
        except ValueError:
            continue
        if date.tzinfo is None:
            date = date.replace(tzinfo=timezone.utc)
        return date.astimezone(timezone.utc).isoformat()
    return None
