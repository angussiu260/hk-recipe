#!/usr/bin/env python3
"""Search the 香港食譜 index (myTV SUPER hkrecipes). Standard library only.

Examples
  search.py --have "雞翼,薯仔" --max-min 40
  search.py --q 蒸水蛋
  search.py --tag steam --tag kid_friendly --avoid beef --n 5
  search.py --weather cold --max-min 45 --seed 2026-12-16
  search.py --artist 李家鼎 --lang id
  search.py --plan 5 --max-min 45 --avoid seafood --seed week51
  search.py --list-tags

Output is JSON: {"count": matches, "results": [...]}.
Each result has the recipe page URL in the requested language. Amounts, steps
and tips are NOT in the index: read them from that page (or use recipe.py).
"""
import argparse
import json
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
SITE = "https://www.mytvsuper.com"
UTM = "?utm_source=muse-skill&utm_medium=agent"
# output language -> (site URL prefix, index field for the dish name)
LANG = {"tc": ("tc", "zh"), "sc": ("sc", "sc"), "en": ("en", "en"),
        "th": ("th", "th"), "ph": ("ph", "fil"), "id": ("id", "ind")}
# How to spot a food in a dish name or ingredient list.
# zh: substrings; en: whole words; skip: look-alikes removed before checking.
AVOID_WORDS = {
    "beef": {"zh": ["牛"], "en": ["beef", "ox", "oxtail", "wagyu", "steak", "brisket", "veal"],
             "skip": ["牛油果", "牛油", "牛奶", "蝸牛", "牛肝菌", "牛蒡", "牛角包", "牛角"]},
    "pork": {"zh": ["豬", "猪", "排骨", "肉碎", "免治", "叉燒", "火腿", "煙肉", "臘腸", "臘肉", "五花", "腩肉", "肉眼筋", "午餐肉"],
             "en": ["pork", "ham", "bacon", "sausage", "lard", "char siu", "spare ribs", "spareribs", "luncheon meat"],
             "skip": []},
    "chicken": {"zh": ["雞", "鸡"], "en": ["chicken", "capon"], "skip": ["雞蛋", "鸡蛋", "田雞", "chicken egg"]},
    "seafood": {"zh": ["魚", "鱼", "蝦", "虾", "蟹", "蜆", "蠔", "蚝", "帶子", "瑤柱", "魷", "墨魚", "鮑", "海參", "海鮮",
                       "花膠", "蟶", "螺", "龍蝦", "海膽", "魚露"],
                "en": ["fish", "shrimp", "shrimps", "prawn", "prawns", "crab", "clam", "clams", "oyster", "oysters",
                       "scallop", "scallops", "squid", "cuttlefish", "abalone", "seafood", "lobster", "mussel",
                       "mussels", "anchovy", "anchovies", "conpoy", "fish maw"],
                "skip": ["杏鮑菇", "鮑魚菇", "魚香", "螺絲粉", "螺旋粉", "king oyster mushroom", "oyster mushroom"]},
    "egg": {"zh": ["蛋"], "en": ["egg", "eggs", "mayonnaise"], "skip": []},
    "dairy": {"zh": ["奶", "芝士", "牛油", "忌廉", "乳酪"], "en": ["milk", "cheese", "butter", "cream", "yogurt", "yoghurt"],
              "skip": ["椰奶", "奶白菜", "豆奶", "牛油果", "coconut milk", "coconut cream", "soy milk", "peanut butter"]},
    "peanut": {"zh": ["花生"], "en": ["peanut", "peanuts"], "skip": []},
    "honey": {"zh": ["蜜糖", "蜂蜜"], "en": ["honey"], "skip": []},
    "other_meat": {"zh": ["肉", "羊", "鴨", "鵝", "鴿", "鵪鶉", "田雞", "臘味", "潤腸", "金華", "燒味"],
                   "en": ["meat", "lamb", "mutton", "duck", "goose", "pigeon", "squab", "quail", "frog", "gelatin", "gelatine"],
                   "skip": ["肉桂", "果肉", "椰子肉", "椰肉", "肉荳蔻", "肉豆蔻", "龍眼肉", "桂圓肉", "圓肉", "素肉", "植物肉",
                            "核桃肉", "合桃肉", "栗子肉", "羊肚菌", "鵪鶉蛋", "quail egg", "quail eggs", "coconut meat",
                            "plant-based meat", "crab meat"]},
    "spicy": {"zh": ["辣", "指天椒", "花椒"], "en": ["chili", "chilli", "chilies", "spicy", "sichuan pepper"], "skip": []},
}


def contains(text, rule):
    """True if the lower-cased text mentions the food in rule."""
    for phrase in rule["skip"]:
        text = text.replace(phrase.lower(), " ")
    if any(w in text for w in rule["zh"]):
        return True
    return any(re.search(r"(?<![a-z])" + re.escape(w) + r"(?![a-z])", text) for w in rule["en"])


# restriction tags that the site itself assigns
AVOID_TAG = {"beef": "restriction_no_beef", "pork": "restriction_no_pork",
             "chicken": "restriction_no_chicken", "seafood": "restriction_no_seafood",
             "egg": "restriction_egg_allergy", "dairy": "restriction_dairy_allergy",
             "spicy": "restriction_spice_sensitive"}
DIET_TAG = {"vegetarian": "restriction_vegetarian", "vegan": "restriction_vegan"}
# The site's diet tags are not always right (some "vegetarian" dishes list shrimp or pork),
# so a diet also has to pass an ingredient-name check.
DIET_AVOID = {"vegetarian": ["beef", "pork", "chicken", "seafood", "other_meat"],
              "vegan": ["beef", "pork", "chicken", "seafood", "other_meat", "egg", "dairy", "honey"]}
USER_AVOID = ["beef", "pork", "chicken", "seafood", "egg", "dairy", "peanut", "spicy"]
WEATHER = {"cold": ["weather_cold_wave", "season_cold_weather", "occasion_winter_warming_meal"],
           "rain": ["weather_rainy_day"], "hot": ["weather_hot_day", "season_hot_summer"],
           "humid": ["weather_humid_day", "season_humid_weather"], "dry": ["weather_dry_day"]}
PROTEIN = [("beef", ["牛"]), ("pork", ["豬", "排骨", "肉碎", "腩"]), ("chicken", ["雞"]),
           ("fish", ["魚"]), ("seafood", ["蝦", "蟹", "蜆", "帶子", "魷", "蠔", "海鮮"]),
           ("egg", ["蛋"]), ("tofu", ["豆腐", "腐竹", "豆卜"])]


def load():
    rows = [json.loads(line) for line in open(os.path.join(DATA, "recipes.jsonl"), encoding="utf-8")]
    tags = json.load(open(os.path.join(DATA, "tags.json"), encoding="utf-8"))
    return rows, tags


def mentions(text, word):
    """Chinese: substring. English: whole word, plural allowed (egg is not eggplant)."""
    if not word.isascii():
        return word in text
    return re.search(r"(?<![a-z])" + re.escape(word) + r"(?:e?s)?(?![a-z])", text) is not None


def resolve_tag(word, tags):
    """A tag id, its short key, or its Chinese / English label -> tag ids."""
    w = word.strip().lower()
    exact = [t["id"] for t in tags if w in (t["id"].lower(), t["zh"].lower(), t["en"].lower())
             or t["id"].lower().endswith("_" + w.replace(" ", "_").replace("-", "_"))]
    if exact:
        return exact
    return [t["id"] for t in tags if w in t["zh"].lower() or w in t["en"].lower()]


def text_of(row):
    return " ".join([row["zh"], row["sc"], row["en"], row["th"], row["fil"], row["ind"],
                     " ".join(row["main"]), " ".join(row["main_en"]),
                     " ".join(row["artists"]), row["prog"], row["prog_en"]]).lower()


# look-alikes that hold a meat or fish character but are plants, fungi or mock meat
PLANT_WORDS = ["雞髀菇", "雞脾菇", "雞腿菇", "雞樅菌", "雞油菌", "雞頭米", "雞心棗", "雞骨草", "雞蛋花", "海鮮菇", "蟹味菇",
               "鮑魚菇", "杏鮑菇", "魚腥草", "紅肉", "黃肉", "白肉", "肉番茄", "羊角豆", "羊肚菌", "鴨梨", "鴨腳木",
               "蝦夷蔥", "牛蒡", "牛油果", "牛肝菌", "牛角椒", "豬肚菇", "豬籠草", "龍蝦片"]
PLANT_EN = ["king oyster mushroom", "oyster mushroom", "chicken leg mushroom", "chicken of the woods",
            "seafood mushroom", "crab mushroom", "beefsteak tomato", "beef tomato", "duck pear",
            "fish mint", "fishwort", "mock chicken", "mock duck", "mock goose", "mock meat", "mock fish",
            "vegetarian chicken", "vegetarian duck", "vegetarian goose", "vegetarian meat", "vegetarian fish",
            "vegetarian shrimp", "vegetarian oyster sauce", "vegetarian beef", "vegetarian fish sauce",
            "vegan oyster sauce", "plant-based beef", "plant-based meat", "plant-based mince", "vegetarian salted fish",
            "red-fleshed", "yellow-fleshed", "white-fleshed", "flesh"]
MOCK = re.compile(r"(?:素|植物|純素|齋)[^\s,，、()（）/]{0,5}")


def ingredient_text(row):
    """Ingredient names only, with plants, fungi and mock meats taken out."""
    text = " , ".join(row["main"] + row["other"] + row["main_en"] + row["other_en"]).lower()
    for word in PLANT_WORDS + PLANT_EN:
        text = text.replace(word, " ")
    return MOCK.sub(" ", text)


def protein(row):
    main = " ".join(row["main"][:3]) + row["zh"]
    for name, words in PROTEIN:
        if any(w in main for w in words):
            return name
    return "other"


def method(row):
    for t in row["tags"]:
        if t.startswith("method_"):
            return t[7:]
    return "other"


def episode(ep):
    """Series use an episode number; daily programmes use the air date."""
    text = str(ep or "")
    if len(text) == 8 and text.isdigit():
        return f"aired {text[:4]}-{text[4:6]}-{text[6:]}"
    return f"episode {text}" if text else ""


def result(row, lang, why, tags_by_id):
    prefix, field = LANG[lang]
    url = f"{SITE}/{prefix}/hkrecipes/recipe/{row['id']}"
    labels = [tags_by_id[t]["en" if lang != "tc" and lang != "sc" else "zh"]
              for t in row["tags"] if t in tags_by_id and tags_by_id[t]["group"]
              in ("cooking_method", "dish_type", "occasion", "weather")][:6]
    out = {
        "id": row["id"],
        "name": row[field] or row["zh"],
        "name_zh": row["zh"],
        "minutes": row["min"],
        "serves": row["serves"],
        "main_ingredients": row["main"] if lang in ("tc", "sc") else row["main_en"],
        "programme": row["prog"] if lang in ("tc", "sc") else row["prog_en"],
        "episode": episode(row["ep"]),
        "artists": row["artists"][:3],
        "tags": labels,
        "url": url + UTM,
        "video": url + UTM + "#video",
        "why": why,
    }
    if row["conf"] is not None and row["conf"] < 0.85:
        out["note"] = "lower data confidence: tell the user to double-check amounts on the page"
    if row["check"]:
        out["note"] = "site marks parts of this recipe as needing verification"
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--q", help="free text: dish name (any of 6 languages), ingredient, artist, programme")
    ap.add_argument("--have", help="ingredients on hand, comma separated (Chinese or English)")
    ap.add_argument("--max-min", type=int, help="longest total time in minutes")
    ap.add_argument("--tag", action="append", default=[], help="tag id, key or label; repeatable, all must match")
    ap.add_argument("--weather", choices=sorted(WEATHER), help="today's weather")
    ap.add_argument("--avoid", help="comma list: " + ",".join(USER_AVOID))
    ap.add_argument("--diet", choices=sorted(DIET_TAG), help="only recipes the site tags for this diet")
    ap.add_argument("--artist", help="artist name (Chinese), e.g. 李家鼎")
    ap.add_argument("--programme", help="programme name, Chinese or English")
    ap.add_argument("--lang", choices=sorted(LANG), default="tc", help="language of names and links")
    ap.add_argument("--n", type=int, default=3, help="how many results")
    ap.add_argument("--plan", type=int, help="pick this many varied dinners (different protein and method)")
    ap.add_argument("--seed", help="any text; same seed gives the same picks (use the date for a daily pick)")
    ap.add_argument("--min-conf", type=float, default=0.8, help="skip recipes below this data confidence")
    ap.add_argument("--list-tags", action="store_true", help="print the tag vocabulary and exit")
    a = ap.parse_args()

    rows, tags = load()
    tags_by_id = {t["id"]: t for t in tags}
    if a.list_tags:
        groups = {}
        for t in tags:
            groups.setdefault(t["group"], []).append(f"{t['id']} = {t['zh']} / {t['en']}")
        print(json.dumps(groups, ensure_ascii=False, indent=1))
        return 0

    need_tags = []
    for word in a.tag:
        ids = resolve_tag(word, tags)
        if not ids:
            print(json.dumps({"error": f"unknown tag: {word}", "hint": "run --list-tags"}, ensure_ascii=False))
            return 2
        need_tags.append(ids)
    if a.diet:
        need_tags.append([DIET_TAG[a.diet]])
    avoid = [w.strip().lower() for w in (a.avoid or "").split(",") if w.strip()]
    bad = [w for w in avoid if w not in USER_AVOID]
    if bad:
        print(json.dumps({"error": f"unknown --avoid value: {bad}", "allowed": USER_AVOID}))
        return 2
    diet_avoid = DIET_AVOID.get(a.diet, [])
    # nicknames viewers use for the artists
    alias = {"鼎爺": "李家鼎", "鼎爷": "李家鼎", "肥媽": "肥媽", "肥妈": "肥媽", "maria": "肥媽"}
    if a.artist:
        a.artist = alias.get(a.artist.strip().lower(), a.artist.strip())
    if a.q:
        for nick, real in alias.items():
            a.q = re.sub(re.escape(nick), real, a.q, flags=re.I)
    have = [w.strip().lower() for w in (a.have or "").replace("，", ",").replace("、", ",").split(",") if w.strip()]
    q_words = [w for w in (a.q or "").lower().split() if w]

    scored = []
    for row in rows:
        if row["conf"] is not None and row["conf"] < a.min_conf:
            continue
        if a.max_min and (not row["min"] or row["min"] > a.max_min):
            continue
        tagset = set(row["tags"])
        if any(not tagset.intersection(ids) for ids in need_tags):
            continue
        if a.artist and not any(a.artist in x for x in row["artists"]):
            continue
        if a.programme and a.programme.lower() not in (row["prog"] + " " + row["prog_en"]).lower():
            continue
        ing = ingredient_text(row)
        if any(contains(ing, AVOID_WORDS[x]) for x in avoid + diet_avoid):
            continue
        if avoid and not row["has_page"]:
            continue  # no ingredient list to check against
        why, score = [], 0.0
        if q_words:
            text = text_of(row)
            hits = [w for w in q_words if w in text]
            if not hits:
                continue
            full = len(hits) == len(q_words)
            score += 10 * len(hits) + (100 if full else 0)
            score += 15 if a.q.lower() in (row["zh"] + " " + row["en"]).lower() else 0
            score += 5 if a.q.strip().lower() in (row["zh"].lower(), row["en"].lower()) else 0
            why.append(("matches: " if full else "partly matches: ") + " ".join(hits))
        if have:
            main = " ".join(row["main"] + row["main_en"]).lower() + " " + row["zh"].lower()
            got = [w for w in have if mentions(main, w)]
            if not got:
                continue
            missing = max(len(row["main"]) - len(got), 0)
            score += 12 * len(got) - 1.5 * missing
            why.append(f"uses {', '.join(got)}; about {missing} other main ingredient(s) to buy")
        if a.weather:
            w_hits = tagset.intersection(WEATHER[a.weather])
            if not w_hits:
                continue
            score += 4 * len(w_hits)
            why.append(f"tagged for {a.weather} weather")
        confirmed = [x for x in avoid if AVOID_TAG.get(x) in tagset]
        if confirmed:
            score += 2 * len(confirmed)
            why.append("site tags it as suitable without " + ", ".join(confirmed))
        elif avoid:
            why.append("no " + ", ".join(avoid) + " found in its ingredient names (not confirmed by a site tag)")
        if a.max_min:
            why.append(f"{row['min']} min")
        score += min(row["saves"], 20) * 0.05 + (row["conf"] or 0.8)  # popularity only breaks ties
        scored.append((score, row, why))

    if q_words and any(w.startswith("matches") for _, _, why in scored for w in why):
        # at least one recipe matches every word: leave out the partial matches
        scored = [x for x in scored if any(w.startswith("matches") for w in x[2])]

    rng = random.Random(a.seed) if a.seed else None
    if rng:  # stable order first, then a small shuffle so a daily pick varies by seed
        scored.sort(key=lambda s: s[1]["id"])
        scored = [(s + rng.random() * 6, r, w) for s, r, w in scored]
    scored.sort(key=lambda s: (-s[0], s[1]["id"]))

    if a.plan:
        picks, seen_p, seen_m = [], {}, {}
        dinners = [s for s in scored if "dish_type_main_dish" in s[1]["tags"]
                   and not {"dish_type_dessert", "dish_type_snack"}.intersection(s[1]["tags"])]
        for _, row, why in dinners:
            p, m = protein(row), method(row)
            if seen_p.get(p, 0) >= 1 + a.plan // 5 or seen_m.get(m, 0) >= 1 + a.plan // 4:
                continue
            seen_p[p] = seen_p.get(p, 0) + 1
            seen_m[m] = seen_m.get(m, 0) + 1
            picks.append((row, why + [f"variety: {p}, {m}"]))
            if len(picks) == a.plan:
                break
        chosen = picks
    else:
        # spread the picks over different programmes when there is enough choice
        chosen, seen, rest = [], set(), []
        for _, row, why in scored:
            if len(chosen) == a.n:
                break
            if row["prog"] and row["prog"] in seen and not (q_words or have):
                rest.append((row, why))
                continue
            seen.add(row["prog"])
            chosen.append((row, why))
        chosen += rest[:a.n - len(chosen)]

    print(json.dumps({"count": len(scored),
                      "results": [result(row, a.lang, "; ".join(why), tags_by_id) for row, why in chosen]},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
