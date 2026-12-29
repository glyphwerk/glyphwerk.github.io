"""Builds index.html (English) and de/index.html (German) from hacks.json and texts.json.

python bauen.py          write all pages, robots.txt and sitemap.xml
python bauen.py --check  exit 1 if the pages in the repository are out of date
"""
import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HACKS = json.loads((ROOT / "hacks.json").read_text(encoding="utf-8"))
TEXTS = json.loads((ROOT / "texts.json").read_text(encoding="utf-8"))
PATCHER = json.loads((ROOT / "patcher.json").read_text(encoding="utf-8"))
SITE = "https://glyphwerk.github.io/"
e = html.escape


def live(text):
    """{v1}/{v2}: version numbers, refreshed in the browser from the patch page. The number here is only the fallback."""
    for key, number in (("v1", "v1.1.5"), ("v2", "v2.1.5")):
        text = text.replace("{" + key + "}", '<a class="live" data-live="{}" href="https://patch.pokemonunboundde.studio/aktuell/{}x/">{}</a>'.format(key, key[1], number))
    return text


def way(t, up):
    """The sentence on its way through the pipeline."""
    out = ""
    for i, (name, text, quote) in enumerate(t["steps"]):
        extra = ""
        if quote:
            extra = '<blockquote lang="{}"{}>{}</blockquote>'.format("en" if i == 0 else "de", ' class="old"' if i == 1 else "", e(quote))
        elif i == 3:
            extra = '<div class="ruler" role="img" aria-label="{0}"><i></i><span>{0}</span></div>'.format(e(t["unit"]))
        elif i == 5:
            extra = '<img src="{}assets/example_game.png" width="240" height="160" loading="lazy" alt="{}">'.format(up, e(t["shot_alt"]))
        out += "<li><h3>{}</h3><p>{}</p>{}</li>".format(e(name), e(text), extra)
    return out


def roadmap(t):
    return "".join("<div><h3>{}</h3><ul>{}</ul></div>".format(e(a), "".join("<li>{}</li>".format(e(x)) for x in b)) for a, b in t["map"])


SCRIPT = """<script>
fetch('https://patch.pokemonunboundde.studio/patcher/release.json').then(r=>r.json()).then(d=>{
 const v={v1:d.version,v2:'v'+d.port.version};
 document.querySelectorAll('[data-live]').forEach(a=>{if(/^v[0-9.]+$/.test(v[a.dataset.live]))a.textContent=v[a.dataset.live]});
}).catch(()=>{});
</script>"""


def hack(h, t, lang, up):
    d = h[lang]
    links = "".join('<a class="{}" href="{}">{}</a>'.format("btn" if i == 0 and h["status"] != "work" else "link", e(patch_link(l["url"], lang)), e(l[lang]))
                    for i, l in enumerate(h["links"]))
    pic = '<img src="{}assets/{}" width="240" height="160" alt="{}">'.format(up, h["image"], e(d["alt"])) if h["image"] else '<div class="nopic" aria-hidden="true">{}</div>'.format(e(h["short"]))
    facts = "".join("<div><dt>{}</dt><dd>{}</dd></div>".format(e(a), e(b)) for a, b in (
        (t["base"], h["base"]), (t["by"], h["by"]), (t["language"], t["lang_de"])))
    return """
<article class="hack {status}" id="{id}">
 <figure>{pic}</figure>
 <div class="body">
  <p class="state">{state}</p>
  <h3><a href="{id}/">{name}</a></h3>
  <p>{text}</p>
  <dl>{facts}</dl>
  <p class="links">{links}</p>
 </div>
</article>""".format(status=h["status"], id=h["id"], pic=pic, state=e(d["state"]),
                     name=e(h["name"]), text=live(e(d["text"])), facts=facts, links=links)


def table(t, lang):
    head = "".join('<th scope="col">{}</th>'.format(e(x)) for x in t["languages"])
    rows = ""
    for h in HACKS:
        cells = '<td class="{}">{}</td>'.format(h["status"], e(t[h["status"]]))
        cells += "".join('<td class="open">{}</td>'.format(e(t["open"])) for _ in t["languages"][1:])
        rows += '<tr><th scope="row">{}</th>{}</tr>'.format(e(h["short"]), cells)
    return '<div class="scroll" tabindex="0" role="region" aria-label="{}"><table><thead><tr><td></td>{}</tr></thead><tbody>{}</tbody></table></div>'.format(
        e(t["table_title"]), head, rows)


def page(lang):
    t, up = TEXTS[lang], "" if lang == "en" else "../"
    ready = [h for h in HACKS if h["status"] != "work"]
    work = [h for h in HACKS if h["status"] == "work"]
    return """<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{site}{path}">
<link rel="alternate" hreflang="en" href="{site}"><link rel="alternate" hreflang="de" href="{site}de/">
<meta property="og:type" content="website"><meta property="og:title" content="{title}"><meta property="og:description" content="{desc}">
<meta property="og:url" content="{site}{path}"><meta property="og:image" content="{site}assets/preview.png"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{up}assets/logo.svg" type="image/svg+xml">
<link rel="stylesheet" href="{up}style.css">
<script defer src="{up}count.js"></script>
</head>
<body>
<a class="skip" href="#hacks">{skip}</a>
<header><div class="wrap bar">
 <a class="brand" href="{home}"><img src="{up}assets/logo.svg" width="40" height="40" alt="">Glyphwerk</a>
 <nav><a href="#hacks">{nav_hacks}</a><a href="patcher/">Patcher</a><a href="#way">{nav_how}</a><a href="#roadmap">{nav_map}</a><a href="#languages">{nav_lang}</a><a href="https://github.com/glyphwerk/glyphwerk">GitHub</a><a href="{other}" lang="{olang}" hreflang="{olang}">{oname}</a></nav>
</div></header>
<main>
<section class="hero"><div class="wrap">
 <div><h1>{h1}</h1><p>{lead}</p>
 <p class="links"><a class="btn" href="#hacks">{cta}</a><a class="link" href="https://discord.gg/f57UWx5xPc">{discord}</a></p></div>
 <figure class="pair"><div><img src="{up}assets/before.png" width="240" height="160" alt="{before_alt}"><figcaption>{before}</figcaption></div><div><img src="{up}assets/after.png" width="240" height="160" alt="{after_alt}"><figcaption>{after}</figcaption></div></figure>
</div></section>
<section id="hacks" class="wrap"><h2>{ready_h}</h2>{ready}
<h2 class="next">{work_h}</h2><p class="note">{work_p}</p>{work}</section>
<section id="way" class="way"><div class="wrap"><h2>{how}</h2><p class="note">{how_p}</p><ol>{steps}</ol></div></section>
<section id="roadmap" class="wrap road"><h2>{map_h}</h2><p class="note">{map_p}</p><div class="cols">{roadmap}</div></section>
<section id="languages" class="cream"><div class="wrap"><h2>{table_title}</h2><p>{table_p}</p>{table}
<p class="links"><a class="btn" href="https://discord.gg/f57UWx5xPc">{join}</a></p></div></section>
<section class="wrap tool"><img src="{up}assets/logo.svg" width="120" height="120" alt=""><div><h2>{tool_h}</h2><p class="note">{tool_p}</p>
<p class="links"><a class="btn" href="https://github.com/glyphwerk/glyphwerk">{tool}</a><a class="link" href="https://discord.gg/f57UWx5xPc">{tool2}</a></p></div></section>
</main>
<footer><div class="wrap"><p>{legal}</p><p>{ai} {counting}</p></div></footer>
{script}
</body>
</html>
""".format(lang=lang, site=SITE, path="" if lang == "en" else "de/", up=up, home="./", other="de/" if lang == "en" else "../",
           olang="de" if lang == "en" else "en", oname="Deutsch" if lang == "en" else "English",
           ready="".join(hack(h, t, lang, up) for h in ready), work="".join(hack(h, t, lang, up) for h in work),
           table=table(t, lang), steps=way(t, up), roadmap=roadmap(t), script=SCRIPT, **{k: e(v) for k, v in t.items() if isinstance(v, str) and k not in ("ready", "work", "planned")})


UI = {"de": ("Alle Hacks", "{} auf Deutsch | Glyphwerk", "Stand", "Basis", "Original von", "Weitere Hacks auf Deutsch"),
      "en": ("All hacks", "{} in German | Glyphwerk", "Status", "Based on", "Original by", "More hacks in German")}


def gallery(h, lang, up):
    """Pictures from our own play sessions, see shots.json."""
    shots = json.loads((ROOT / "shots.json").read_text(encoding="utf-8")).get(h["id"])
    if not shots:
        return ""
    title = {"de": ("Aus unserem Teststand", "Bilder aus dem Spiel"), "en": ("From our test build", "Pictures from the game")}[lang][h["status"] != "work"]
    return '<section class="shots"><h2>{}</h2><div>{}</div></section>'.format(title, "".join(
        '<figure><img src="{}assets/shots/{}" width="240" height="160" loading="lazy" alt="{}"><figcaption>{}</figcaption></figure>'.format(
            up, s["image"], e(s[lang]), e(s[lang])) for s in shots))


def hack_page(h, lang):
    """One page per hack, so that people who search for "<hack> German" find an honest answer."""
    d, t, ui, up = h[lang], TEXTS[lang], UI[lang], "../" if lang == "en" else "../../"
    path = "{}{}/".format("" if lang == "en" else "de/", h["id"])
    title, desc = ui[1].format(h["name"]), " ".join((d["state"] + ".", d["more"][0]))[:300]
    links = "".join('<a class="{}" href="{}">{}</a>'.format("btn" if i == 0 and h["status"] != "work" else "link", e(patch_link(l["url"], lang)), e(l[lang])) for i, l in enumerate(h["links"]))
    data = {"@context": "https://schema.org", "@type": "FAQPage", "inLanguage": lang, "mainEntity": [
        {"@type": "Question", "name": d["q"], "acceptedAnswer": {"@type": "Answer", "text": " ".join(d["more"])}}]}
    return """<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{site}{path}">
<link rel="alternate" hreflang="en" href="{site}{id}/"><link rel="alternate" hreflang="de" href="{site}de/{id}/">
<meta property="og:type" content="website"><meta property="og:title" content="{title}"><meta property="og:description" content="{desc}">
<meta property="og:url" content="{site}{path}"><meta property="og:image" content="{site}assets/{image}"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{up}assets/logo.svg" type="image/svg+xml">
<link rel="stylesheet" href="{up}style.css">
<script defer src="{up}count.js"></script>
<script type="application/ld+json">{data}</script>
</head>
<body>
<header><div class="wrap bar">
 <a class="brand" href="../"><img src="{up}assets/logo.svg" width="40" height="40" alt="">Glyphwerk</a>
 <nav><a href="../#hacks">{all}</a><a href="../patcher/">Patcher</a><a href="https://github.com/glyphwerk/glyphwerk">GitHub</a><a href="{other}" lang="{olang}" hreflang="{olang}">{oname}</a></nav>
</div></header>
<main class="wrap single">
<article class="hack {status}">
 <figure><img src="{up}assets/{image}" width="960" height="640" alt="{alt}"></figure>
 <div class="body">
  <p class="state">{state}</p>
  <h1>{name}</h1>
  <p>{text}</p>
  <dl><div><dt>{l_base}</dt><dd>{base}</dd></div><div><dt>{l_by}</dt><dd>{by}</dd></div></dl>
  <p class="links">{links}</p>
 </div>
</article>
<section class="answer"><h2>{q}</h2>{more}</section>
{shots}
<nav class="others" aria-label="{l_more}"><h2>{l_more}</h2><ul>{others}</ul></nav>
</main>
<footer><div class="wrap"><p>{legal}</p><p>{ai} {counting}</p></div></footer>
{script}
</body>
</html>
""".format(lang=lang, title=e(title), desc=e(desc), site=SITE, path=path, id=h["id"], up=up, image=h["image"], alt=e(d["alt"]),
           data=json.dumps(data, ensure_ascii=False).replace("<", "\\u003c"), all=e(ui[0]), other="{}{}{}/".format(up, "de/" if lang == "en" else "", h["id"]),
           olang="de" if lang == "en" else "en", oname="Deutsch" if lang == "en" else "English", status=h["status"], state=e(d["state"]),
           name=e(h["name"]), text=live(e(d["text"])), l_base=e(ui[3]), base=e(h["base"]), l_by=e(ui[4]), by=e(h["by"]), links=links,
           q=e(d["q"]), shots=gallery(h, lang, up), more="".join("<p>{}</p>".format(e(x)) for x in d["more"]), l_more=e(ui[5]),
           others="".join('<li><a href="../{}/">{}</a> <span>{}</span></li>'.format(o["id"], e(o["short"]), e(o[lang]["state"])) for o in HACKS if o is not h),
           legal=e(t["legal"]), ai=e(t["ai"]), counting=e(t["counting"]), script=SCRIPT if h["status"] == "ready" else "")


def patch_link(url, lang):
    """"patcher/#unbound" in hacks.json means the patcher page in the language of the visitor."""
    return SITE + ("" if lang == "en" else "de/") + url if url.startswith("patcher/") else url


def patcher_page(lang):
    """One patcher for every released translation. patches_holen.py fetches the newest patches when the site is published."""
    t, p, up = TEXTS[lang], PATCHER["text"][lang], "../" if lang == "en" else "../../"
    path = "patcher/" if lang == "en" else "de/patcher/"
    by_id = {h["id"]: h for h in HACKS}
    games = "".join("""<label class="game" style="--accent:{accent}"><input type="radio" name="game" value="{id}"{on}><img src="{up}assets/{image}" width="240" height="160" alt=""><span>{name}</span></label>""".format(
        accent=g["accent"], id=g["id"], on=" checked" if i == 0 else "", up=up, image=by_id[g["id"]]["image"], name=e(by_id[g["id"]]["name"]))
        for i, g in enumerate(PATCHER["games"]))
    config = {"lang": lang, "root": up, "home": "../", "languages": PATCHER["languages"],
              "games": {g["id"]: {"accent": g["accent"], "deep": g["deep"], "code": g.get("code", "BPR"), "name": by_id[g["id"]]["name"], "short": by_id[g["id"]]["short"],
                                  "status": by_id[g["id"]]["status"]} for g in PATCHER["games"]},
              "text": {k: p[k] for k in p if k not in ("title", "desc", "h1", "lead", "legal_h", "legal_p")}}
    return """<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{site}{path}">
<link rel="alternate" hreflang="en" href="{site}patcher/"><link rel="alternate" hreflang="de" href="{site}de/patcher/">
<meta property="og:type" content="website"><meta property="og:title" content="{title}"><meta property="og:description" content="{desc}">
<meta property="og:url" content="{site}{path}"><meta property="og:image" content="{site}assets/preview.png"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{up}assets/logo.svg" type="image/svg+xml">
<link rel="stylesheet" href="{up}style.css">
<script defer src="{up}count.js"></script>
<script id="config" type="application/json">{config}</script>
<script defer src="{up}patcher/patcher.js"></script>
</head>
<body class="patcher">
<header><div class="wrap bar">
 <a class="brand" href="../"><img src="{up}assets/logo.svg" width="40" height="40" alt="">Glyphwerk</a>
 <nav><a href="../#hacks">{all}</a><a href="https://discord.gg/f57UWx5xPc">Discord</a><a href="{other}" lang="{olang}" hreflang="{olang}">{oname}</a></nav>
</div></header>
<main class="stage"><div class="wrap">
<h1>{h1}</h1><p class="note">{lead}</p>
<form onsubmit="return false">
<fieldset id="games"><legend>{game}</legend><div class="games">{games}</div></fieldset>
<div class="pick">
 <fieldset><legend>{l_lang}</legend><div class="chips" id="langs"></div></fieldset>
 <fieldset><legend>{l_edition}</legend><div class="chips" id="versions"></div></fieldset>
</div>
<p class="beta" id="beta" hidden>{beta}</p>
<h2 class="step">{l_rom}</h2>
<label class="drop" id="drop"><input type="file" id="file" accept=".gba,.zip,.bin,application/octet-stream,application/zip"><strong>{pick}</strong><span id="name">{drop}</span></label>
<p class="needs" id="needs"></p>
<p class="status" id="status" role="status"></p>
<button class="btn" id="go" type="button" disabled>{go}</button>
</form>
<p class="links"><a class="link" id="about" href="../">{about}</a><a class="link" id="notes" href="https://github.com/glyphwerk">{notes}</a><a class="link" id="own" href="https://patch.pokemonunboundde.studio/patcher/" hidden>{own}</a></p>
<section class="answer"><h2>{legal_h}</h2><p>{legal_p}</p></section>
</div></main>
<footer><div class="wrap"><p>{legal}</p><p>{ai} {counting}</p></div></footer>
</body>
</html>
""".format(lang=lang, title=e(p["title"]), desc=e(p["desc"]), site=SITE, path=path, up=up,
           config=json.dumps(config, ensure_ascii=False).replace("<", "\\u003c"), all=e(UI[lang][0]),
           other="{}{}patcher/".format(up, "de/" if lang == "en" else ""), olang="de" if lang == "en" else "en",
           oname="Deutsch" if lang == "en" else "English", h1=e(p["h1"]), lead=e(p["lead"]), game=e(p["game"]), games=games,
           l_lang=e(p["lang"]), l_edition=e(p["edition"]), beta=e(p["beta"]), l_rom=e(p["rom"]), pick=e(p["pick"]), drop=e(p["drop"]),
           go=e(p["go"]), about=e(p["about"]), notes=e(p["notes"]), own=e(p["own"]), legal_h=e(p["legal_h"]), legal_p=e(p["legal_p"]),
           legal=e(t["legal"]), ai=e(t["ai"]), counting=e(t["counting"]))


def outputs():
    yield ROOT / "index.html", page("en")
    yield ROOT / "de" / "index.html", page("de")
    yield ROOT / "patcher" / "index.html", patcher_page("en")
    yield ROOT / "de" / "patcher" / "index.html", patcher_page("de")
    urls = ["", "de/", "patcher/", "de/patcher/"]
    for h in HACKS:
        yield ROOT / h["id"] / "index.html", hack_page(h, "en")
        yield ROOT / "de" / h["id"] / "index.html", hack_page(h, "de")
        urls += [h["id"] + "/", "de/" + h["id"] + "/"]
    yield ROOT / "robots.txt", "User-agent: *\nAllow: /\nSitemap: {}sitemap.xml\n".format(SITE)
    yield ROOT / "sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{}</urlset>\n'.format(
        "".join("<url><loc>{}{}</loc></url>\n".format(SITE, u) for u in urls))


def main():
    old = 0
    for path, text in outputs():
        new = text.encode("utf-8")
        if "--check" in sys.argv:
            if not path.exists() or path.read_bytes().replace(b"\r\n", b"\n") != new:
                print("out of date:", path.relative_to(ROOT).as_posix())
                old = 1
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(new)
            print("written", path.relative_to(ROOT).as_posix(), len(new))
    return old


if __name__ == "__main__":
    sys.exit(main())
