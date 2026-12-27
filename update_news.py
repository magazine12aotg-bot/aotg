"""Builds nasa.html from NASA's news feed. Uses only the Python standard library."""
import html, sys, urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

FEED = "https://www.nasa.gov/news-release/feed/"

def build(xml_bytes):
    cards = []
    for item in ET.fromstring(xml_bytes).findall("./channel/item")[:5]:
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        if not title or not link.startswith("https://"):
            continue
        date = item.findtext("pubDate")
        day = parsedate_to_datetime(date).strftime("%Y-%m-%d") if date else ""
        cards.append(f'<article><a href="{html.escape(link)}" lang="en" dir="ltr">'
                     f'{html.escape(title)}</a><time>{day}</time></article>')
    if not cards:
        sys.exit("No headlines found, so the old page is kept.")
    return f"""<!doctype html>
<html lang="ar" dir="rtl">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>أخبار ناسا | فلك كل يوم</title>
<style>
body{{margin:0 auto;max-width:640px;padding:20px;font-family:system-ui,sans-serif;background:#071029;color:#eef2ff;line-height:1.7}}
article{{border-bottom:1px solid #2b3a66;padding:14px 0}}
article a{{display:block;color:#ffd76a;font-size:1.1rem;text-align:left}}
time{{color:#a9b4d6;font-size:.85rem}}
nav a{{color:#eef2ff}}
</style>
<nav><a href="index.html">الرجوع للصفحة الرئيسية</a></nav>
<h1>أحدث أخبار ناسا</h1>
<p>العناوين بالإنجليزية من موقع ناسا، وبتتحدث تلقائيًا.</p>
{''.join(cards)}
</html>
"""

if __name__ == "__main__":
    request = urllib.request.Request(FEED, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        page = build(response.read())
    with open("nasa.html", "w", encoding="utf-8") as f:
        f.write(page)
