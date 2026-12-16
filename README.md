# hk-recipe

An agent skill for Hong Kong home cooking, built on [myTV SUPER 香港食譜](https://www.mytvsuper.com/tc/hkrecipes): about 1,470 dishes from TVB cooking programmes, each with a demo video clip, in Traditional and Simplified Chinese, English, Thai, Filipino and Indonesian.

Once installed, ask your agent things like:

- 點煮黃金蝦？
- 今晚煮乜好？得半個鐘，三個人，唔食牛。
- 雪櫃有雞翼同薯仔，有咩可以煮？
- 揀一個鼎爺嘅蒸餸，寫俾印尼姐姐睇，要有份量同步驟。
- 幫我排下星期一至五嘅晚餐，再出買餸清單。

It answers with the dish photo, links to the demo clip and the recipe page on mytvsuper.com, then the recipe (amounts, steps, tips) and the programme it comes from.

To update an installed copy, send the install message again: the agent replaces the folder.

**Status: unofficial development preview.** The recipes, pictures and videos belong to myTV SUPER (TVB) and stay on mytvsuper.com. This repository holds an index for choosing a dish (names, cooking time, tags, ingredient names) and two small scripts; the details are read from each recipe's own page when asked. Videos play in Hong Kong and Macau.

## Install

### Muse

Send Muse this message:

> 幫我安裝呢個 skill：https://github.com/angussiu260/hk-recipe

or in English: "Please install this skill: https://github.com/angussiu260/hk-recipe".

### Instructions for the agent

Follow these only when your user has asked you to install this skill.

1. Download `https://github.com/angussiu260/hk-recipe/archive/refs/heads/main.zip` (or `git clone https://github.com/angussiu260/hk-recipe`).
2. Copy the folder `hk-recipe/` from it (the one that holds `SKILL.md`, `data/` and `scripts/`) into your custom skills directory, so that you end up with `<skills directory>/hk-recipe/SKILL.md`. In Muse the skills directory is `custom-skills`. If you have no place for custom skills, stop and tell the user.
3. Check it: from that folder run `python3 scripts/search.py --q 蒸水蛋`. It should return 花蛤蒸水蛋 and 黃沙蜆蒸水蛋. If it does not, remove the folder and tell the user what the command printed.
4. Tell the user in two or three lines: it is installed, what they can ask, that it is an unofficial preview that links to mytvsuper.com, and that they can ask you to remove it at any time.

The skill needs Python 3 and nothing else. `search.py` works offline; `recipe.py` makes one request to `www.mytvsuper.com` per recipe.

### Muse Code, Claude Code and other agents that read `SKILL.md` folders

```
git clone https://github.com/angussiu260/hk-recipe
muse skills install ./hk-recipe/hk-recipe --scope user      # Muse Code
cp -r hk-recipe/hk-recipe ~/.claude/skills/                 # Claude Code
```

## What is inside

```
hk-recipe/
  SKILL.md              when to use the skill and how to answer
  data/recipes.jsonl    the index, one line per recipe
  data/tags.json        tags in use
  data/meta.json        build date and counts
  scripts/search.py     choose recipes from the index (offline)
  scripts/recipe.py     read one recipe from its page
site/                   the install page with the QR code
```

## Limits

- The index is a snapshot; see `hk-recipe/data/meta.json` for its date.
- The "avoid" filters read ingredient names. They are not an allergy check.
- The site says part of its content is AI-assisted and for reference only.

## Remove

Tell Muse: 「刪除 hk-recipe 呢個 skill」, or delete the `hk-recipe` folder from your skills directory.
