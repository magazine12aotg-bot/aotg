"""Builds nasa.html from NASA's news feed. Uses only the Python standard library."""
import datetime, html, json, os, re, subprocess, sys, urllib.parse, urllib.request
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

def fetch_json(url, params):
    request = urllib.request.Request(url + "?" + urllib.parse.urlencode(params),
                                     headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=30) as r:
        return json.load(r)

def arabic(text):
    # 1) Google's free translation address (unofficial, so it can change)
    try:
        data = fetch_json("https://translate.googleapis.com/translate_a/single",
                          {"client": "gtx", "sl": "en", "tl": "ar", "dt": "t", "q": text})
        result = "".join(part[0] for part in data[0] if part[0])
        if result:
            return result
    except Exception as error:
        print("Google translation failed:", error)
    # 2) MyMemory as a backup
    try:
        data = fetch_json("https://api.mymemory.translated.net/get",
                          {"q": text, "langpair": "en|ar"})
        result = data["responseData"]["translatedText"]
        if str(data["responseStatus"]) == "200" and "MYMEMORY WARNING" not in result:
            return html.unescape(result)
    except Exception as error:
        print("MyMemory translation failed:", error)
    sys.exit("Translation failed, so yesterday's Arabic news is kept.")

def arabic_news(xml_bytes):
    items = []
    found = ET.fromstring(xml_bytes).findall("./channel/item")
    # real news first, "picture of the day" items only if fewer than five
    found.sort(key=lambda i: i.findtext("title", "").startswith("APOD"))
    for item in found[:5]:
        raw = item.findtext("title", "").strip()
        title = re.sub(r"^APOD:[^–:]*[–:]\s*", "", raw)
        full = item.findtext("{http://purl.org/rss/1.0/modules/content/}encoded") or item.findtext("description", "")
        text = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", full)).split())
        if raw.startswith("APOD"):  # its page menu is in the feed: keep only the explanation
            text = text.partition("Explanation:")[2].strip()
        text = text.split("The post ")[0].split("[…]")[0]
        summary = ""
        for sentence in re.split(r"(?<=[.!?]) ", text):
            if len((summary + sentence).encode()) > 450:
                break
            summary += sentence + " "
        name = arabic(title)
        body = arabic(summary.strip()) if summary.strip() else "اضغط على المصدر لقراءة التفاصيل بالإنجليزية."
        items.append({"t": name, "x": name, "b": body + "\n\n(ترجمة آلية)",
                      "s": "NASA", "u": item.findtext("link", "").strip()})
    today = (datetime.datetime.utcnow() + datetime.timedelta(hours=2)).date().isoformat()
    return {"date": today, "items": items}

if __name__ == "__main__":
    request = urllib.request.Request(FEED, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        xml = response.read()
    page = build(xml)
    news = arabic_news(xml)
    with open("nasa.html", "w", encoding="utf-8") as f:
        f.write(page)
    with open("news.json", "w", encoding="utf-8") as f:
        json.dump(news, f, ensure_ascii=False, indent=1)
    if os.environ.get("GITHUB_ACTIONS"):  # so the workflow commits it too
        subprocess.run(["git", "add", "news.json"], check=True)
