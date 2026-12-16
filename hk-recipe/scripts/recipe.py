#!/usr/bin/env python3
"""Read one 香港食譜 recipe from its page on mytvsuper.com. Standard library only.

Usage
  recipe.py <id> [--lang tc|sc|en|th|ph|id]
  recipe.py <id> <id> <id> --shopping        merged ingredient list for several dishes

It makes one web request per recipe and reads the schema.org Recipe data that
the page publishes, so amounts and steps are exactly what the site shows.
"image" is the dish photo to show at the top of the answer; "video_player" and
"url" are the two links that go under it.
"""
import argparse
import json
import re
import sys
import urllib.request

SITE = "https://www.mytvsuper.com"
UTM = "?utm_source=muse-skill&utm_medium=agent"
UA = "Mozilla/5.0 (compatible; hk-recipe-skill/0.2)"
LD = re.compile(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', re.S)
LANGS = ["tc", "sc", "en", "th", "ph", "id"]
# the finished-dish photo is a real JPEG, which every chat app shows as a picture
DISH_JPG = re.compile(r'https://mystyle-api\.mytvsuper\.com/images/cookbook_recipes/[^"\\\s]+?final_finished_dish[^"\\\s]*?\.jpe?g')


def minutes(iso):
    """PT1H20M -> 80; None when the page gives no time."""
    m = re.fullmatch(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:\d+S)?", iso or "")
    if not m or not (m.group(1) or m.group(2)):
        return None
    return int(m.group(1) or 0) * 60 + int(m.group(2) or 0)


def minutes_seconds(iso):
    """PT6M54S -> 414 seconds."""
    m = re.fullmatch(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return None
    return int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60 + int(m.group(3) or 0)


def fetch(rid, lang):
    url = f"{SITE}/{lang}/hkrecipes/recipe/{rid}"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as resp:
        html = resp.read().decode("utf-8", "replace")
    for block in LD.findall(html):
        try:
            data = json.loads(block)
        except ValueError:
            continue
        nodes = data.get("@graph", [data]) if isinstance(data, dict) else data
        for node in nodes:
            if isinstance(node, dict) and node.get("@type") == "Recipe":
                video = node.get("video") or {}
                steps, tips = [], []
                # the page lists the steps, then one section holding the tips
                for item in node.get("recipeInstructions") or []:
                    if not isinstance(item, dict):
                        continue
                    if item.get("@type") == "HowToSection":
                        for tip in item.get("itemListElement") or []:
                            if isinstance(tip, dict) and tip.get("text"):
                                tips.append({"title": tip.get("name") or "", "text": tip["text"]})
                    else:
                        steps.append(item.get("text") or "")
                gaps = [i + 1 for i, text in enumerate(steps) if not text]
                photo = DISH_JPG.search(html)
                image = photo.group(0) if photo else None
                if not image:  # fall back to the page's main picture (WebP)
                    first = (node.get("image") or [None])[0]
                    image = first.get("url") if isinstance(first, dict) else first
                return {
                    "id": rid,
                    "name": node.get("name"),
                    "image": image,
                    "language": node.get("inLanguage"),
                    "serves": node.get("recipeYield"),
                    "minutes": minutes(node.get("totalTime")),
                    "ingredients": node.get("recipeIngredient") or [],
                    "steps": steps,
                    "tips": tips,
                    "warning": f"no text for step(s) {gaps} on the site: open the page" if gaps else None,
                    "url": url + UTM,
                    "video_player": video.get("embedUrl") or (url + UTM + "#video"),
                    "clip_minutes": round((minutes_seconds(video.get("duration")) or 0) / 60, 1) or None,
                    "source_note": "myTV SUPER 香港食譜. The site says part of its content is AI-assisted and for reference only.",
                }
    raise RuntimeError("no Recipe data found on " + url)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="+", help="recipe id(s) from search.py")
    ap.add_argument("--lang", choices=LANGS, default="tc")
    ap.add_argument("--shopping", action="store_true", help="one ingredient list grouped by dish")
    a = ap.parse_args()
    out, errors = [], []
    for rid in a.ids:
        try:
            out.append(fetch(rid, a.lang))
        except Exception as exc:
            errors.append({"id": rid, "error": str(exc),
                           "fallback": f"open {SITE}/{a.lang}/hkrecipes/recipe/{rid} in the browser"})
    if a.shopping:
        result = {"dishes": [{"name": r["name"], "serves": r["serves"], "ingredients": r["ingredients"],
                              "url": r["url"]} for r in out],
                  "note": "Amounts are per dish as printed on the site. Merge duplicates for the user, "
                          "keep each amount exactly, and say which dish each item is for."}
    else:
        result = out[0] if len(out) == 1 and not errors else {"recipes": out}
    if errors:
        result = dict(result, errors=errors)
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return 0 if out else 1


if __name__ == "__main__":
    sys.exit(main())
