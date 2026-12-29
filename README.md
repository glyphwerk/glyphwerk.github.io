# glyphwerk.github.io

The website of [Glyphwerk](https://github.com/glyphwerk/glyphwerk): which ROM hacks we translate, how far they are and which languages are still open.

Live at https://glyphwerk.github.io/ (English) and https://glyphwerk.github.io/de/ (German).

## Change something

1. Edit `hacks.json` (one entry per hack) or `texts.json` (everything else, English and German).
2. Run `python bauen.py`. It writes the overview, one page per hack, `robots.txt` and `sitemap.xml`.
3. Commit the JSON files together with the pages. `python bauen.py --check` tells you if a page is out of date.

## The patcher

`patcher/` patches every released translation in the browser. Games, languages and versions stand in `patcher.json`. When the website is published (on every push and every three hours), `patches_holen.py` fetches the newest patch of each entry from its release page, so nobody has to copy patches by hand. Right after a release, start the workflow "Website" once.

A new hack needs its title screen as a 960 x 640 PNG in `assets/`, taken from the running game.

No ROMs, saves or patches belong in this repository, the patches come from the release pages. The pictures show games by their respective authors and are not covered by a code license. Fonts: Outfit and DM Sans, both under the SIL Open Font License (see `assets/`).
