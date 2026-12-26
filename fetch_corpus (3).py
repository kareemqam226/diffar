"""Fetch Arabic Wikipedia article revisions for the diff measurement.

Two revisions per article: one from 2024-06-01 and the current one, so the
pair carries real edits made by real editors. Text is not stored in the repo;
run this script to rebuild data/ locally. Source: Arabic Wikipedia, CC BY-SA.
"""
import json
import os
import time
import urllib.parse
import urllib.request

ARTICLES = [
    "قبرص", "علم الحاسوب", "اللغة العربية", "دمشق", "الرياضيات",
    "الذكاء الاصطناعي", "إسطنبول", "الفيزياء", "الشعر العربي",
    "البحر الأبيض المتوسط", "جامعة", "الخط العربي", "علم الفلك",
    "الاقتصاد", "الموسيقى", "القاهرة", "الأندلس", "الطب",
]
API = "https://ar.wikipedia.org/w/api.php"
UA = {"User-Agent": "diffar-measure/1.0 (Arabic diff measurement; contact: kareemqam226@gmail.com)"}
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


def get(params):
    url = API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def revision_text(title, at=None):
    params = {
        "action": "query", "prop": "revisions", "titles": title,
        "rvprop": "content|timestamp|ids", "rvslots": "main",
        "rvlimit": 1, "format": "json", "formatversion": 2, "redirects": 1,
    }
    if at:
        params["rvstart"] = at
        params["rvdir"] = "older"
    data = get(params)
    pages = data["query"]["pages"]
    if not pages or "revisions" not in pages[0]:
        return None
    rev = pages[0]["revisions"][0]
    return {"title": title, "revid": rev["revid"], "timestamp": rev["timestamp"],
            "text": rev["slots"]["main"]["content"]}


def main():
    os.makedirs(OUT, exist_ok=True)
    pairs = []
    for title in ARTICLES:
        try:
            old = revision_text(title, at="2024-06-01T00:00:00Z")
            new = revision_text(title)
        except Exception as e:  # network hiccup: skip, report honestly
            print("skip", title, type(e).__name__)
            continue
        if not old or not new or old["revid"] == new["revid"]:
            print("skip", title, "no usable pair")
            continue
        pairs.append({"title": title, "old": old, "new": new})
        print("ok", title, old["revid"], "->", new["revid"])
        time.sleep(0.5)
    path = os.path.join(OUT, "revisions.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(pairs, f, ensure_ascii=False)
    print("pairs:", len(pairs), "->", path)


if __name__ == "__main__":
    main()
