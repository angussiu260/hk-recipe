---
name: hk-recipe
description: Find and recommend Hong Kong home-cooking recipes from myTV SUPER 香港食譜 (about 1,470 dishes from TVB cooking programmes, each with a demo video clip, in Traditional and Simplified Chinese, English, Thai, Filipino and Indonesian). Use when the user asks how to cook a dish (點煮黃金蝦, 蒸水蛋點整, how to make …), what to cook (今晚煮乜, 今晚食咩餸, what's for dinner), has ingredients to use up (雪櫃有…), wants a Hong Kong or Cantonese recipe, a dish by a TVB chef or programme (鼎爺, 肥媽, 阿爺廚房, 流行都市), a weekly menu or shopping list, or a recipe to pass to a domestic helper in her own language.
---

# hk-recipe: 香港食譜 from myTV SUPER

Version 0.2 (16 Dec 2026). Unofficial development preview. The recipes, pictures and videos belong to myTV SUPER (TVB) and stay on mytvsuper.com. This skill holds an index for choosing a dish and reads the details from the recipe's own page.

## What is in this folder

- `data/recipes.jsonl`: one line per recipe, enough to choose a dish: names in six languages, total minutes, servings, tags, ingredient names, programme, episode, artists. No amounts, steps or tips.
- `data/tags.json`: the tag vocabulary. `data/meta.json`: when the index was built.
- `scripts/search.py`: picks recipes from the index. No network.
- `scripts/recipe.py`: reads one recipe's photo, amounts, steps, tips and video link from its page on mytvsuper.com (one request per recipe).

Both scripts need only Python 3. Run them from this skill's folder.

## How to answer

**"How do I cook X?"** (點煮黃金蝦)

1. `python3 scripts/search.py --q 黃金蝦`. Use the dish name as the user said it; names are indexed in six languages.
2. One clear match: run `recipe.py <id>` straight away. Several: list them in a line each (name, minutes, programme) and ask which, or give the closest and name the others.
3. Reply in the layout under "Layout of a recipe answer". Say which programme and artist it comes from.
4. No match: say 香港食譜 does not have it, offer the nearest dishes from a looser search (one key ingredient or word), and do not write a recipe of your own under this skill's name.

**"What should I cook?"** (今晚煮乜)

1. Work out what the user needs: time available, number of people, ingredients on hand, foods to avoid, weather, who cooks, which language. Ask at most one question, and only if the answer changes the pick. Otherwise choose sensible defaults and say so.
2. Run `search.py` with those filters. Pass `--seed` with today's date so the picks change from day to day. For a meal, add `--tag main_dish` (or `soup`, `dessert` … as asked), or the picks may all be side dishes.
3. Offer up to three dishes. For each: name, minutes, one line on why it fits (write it yourself from the main ingredients, the tags and `why`), the programme and artist, and the link from `url`.
4. When the user picks one, continue as in "How do I cook X?" from step 2.

Reply in the user's language. Use Cantonese wording for a Cantonese speaker.

## Layout of a recipe answer

Whenever you give a full recipe, use this order, top to bottom:

1. **The dish photo.** Send the picture at `image` as a picture, at the very top. Do not paste its address as text. Where a picture can carry a caption (WhatsApp), put the links line in the caption; otherwise put it on the next line, with no blank line between.
2. **One line with the two links**, video first, straight under the photo:
   `節目示範片段 | 食譜頁`
   where 節目示範片段 links to `video_player` (the demo clip from the programme, already cued to this dish) and 食譜頁 links to `url`. For an English speaker write `Demo clip | Recipe page`; for other languages translate the two labels.
3. **The recipe text**: dish name, minutes and servings, the programme and artist; ingredients with amounts; numbered steps; tips; then the short source and AI-assisted note.

Do not repeat the links at the bottom. If the chat cannot show a picture, start with the links line and say nothing about the missing photo. If the chat cannot make a word into a link, write the label followed by the address, one per line, in the same order.

When you only suggest dishes (up to three, before the user has picked), keep it short: no photo, one link per dish.

## Commands

```
python3 scripts/search.py --q 黃金蝦                                     # by dish name, any of the six languages
python3 scripts/search.py --seed 2026-12-16 --tag home_dinner --tag main_dish --max-min 40   # open dinner question
python3 scripts/search.py --have "雞翼,薯仔" --max-min 45                # use what is in the fridge
python3 scripts/search.py --weather cold --tag soup                      # weather: cold rain hot humid dry
python3 scripts/search.py --tag steam --tag kid_friendly --avoid beef,spicy
python3 scripts/search.py --diet vegetarian --max-min 30
python3 scripts/search.py --artist 鼎爺 --tag chinese_new_year          # 鼎爺 = 李家鼎
python3 scripts/search.py --plan 5 --max-min 45 --seed 2026-W51          # five varied dinners
python3 scripts/search.py --list-tags                                    # every tag
python3 scripts/recipe.py <id> --lang tc                                 # photo, amounts, steps, tips, video
python3 scripts/recipe.py <id> <id> <id> --shopping                      # ingredients for several dishes
```

`--tag` takes a tag id, its short key (`steam`, `quick_meal_user`, `home_dinner`) or its Chinese or English label (蒸, 湯品). Several `--tag` mean all must match. `--avoid` takes `beef pork chicken seafood egg dairy peanut spicy`. `--lang` takes `tc sc en th ph id` and sets the language of names and links.

If `count` is 0, drop the least important filter and search again, then tell the user which one you dropped.

## Recipe for a domestic helper

The site carries every recipe in Thai (`th`), Filipino (`ph`) and Indonesian (`id`).

1. Choose the dish with the employer in their own language: search with `--lang tc` (or `en`), so the names, programme and tags come back in a language they read. If they leave the choice to you, pick one dish that takes 45 minutes or less unless they asked for something special, and say why.
2. Run `recipe.py <id> --lang id` (or `ph`, `th`) and write a message the employer can forward, in the helper's language and in the layout above: the photo, the links line (labels in her language; `url` is the page in her language, `video_player` is the same clip whatever the language), then the dish name in both languages (`name_zh` from the search result, `name` from `recipe.py`), servings, ingredients with amounts, numbered steps and the tips. End it with one line naming myTV SUPER 香港食譜 as the source and saying part of the content is AI-assisted.
3. Outside the message, add a short line in the employer's language saying what it contains. Do not send it to anyone yourself.
4. Copy the translated text as the site has it, even where a word looks odd. If something looks wrong, tell the employer; do not rewrite it.

## Weekly menu and shopping list

Run `search.py --plan N` with the household's limits. Show the menu first and let the user swap dishes. Then run `recipe.py … --shopping` for the chosen dishes and merge the list by ingredient, keeping each amount as printed and naming the dish it is for. Scale amounts only when asked, and show the calculation.

## Rules

- Never invent or adjust amounts, steps or timings. They come from `recipe.py` or the page. If the script fails, give the link and say the details are on the page.
- Recommend only what fits the request. If nothing in the index fits, say so; do not push a dish because it is in this skill. Say the recipe comes from myTV SUPER 香港食譜 whenever you give or recommend one.
- The site states that part of its content is AI-assisted and for reference only. Pass that on once in a conversation when you give a full recipe. If a result carries a `note`, tell the user to double-check amounts on the page.
- `--avoid` and `--diet` read ingredient names (and, for `--diet`, the site's own tag, which is sometimes wrong). They are filters, not a safety check. For an allergy or a strict diet, tell the user to read the full ingredient list on the page before cooking, and never say a dish is safe.
- Videos on mytvsuper.com play in Hong Kong and Macau only and may ask the viewer to log in. Give the link; do not download, clip or re-host the video. Show the dish photo only with its recipe, as it is: do not edit it, add to it or use it for anything else.
- Keep `?utm_source=muse-skill&utm_medium=agent` on every recipe-page link you give.
- The index is a snapshot (see `data/meta.json`). A recipe may have changed or been removed since; the page is the truth.
