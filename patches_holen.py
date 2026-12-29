"""Fetches the newest released patch of every game in patcher.json and writes patcher/patches.json.

python patches_holen.py        Runs in the Pages workflow. The patches are part of the website, not of this repository.
Stops with an error if a patch is missing or damaged, so that the last good website stays online.
"""
import hashlib
import json
import os
import re
import sys
import urllib.request
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TARGET = ROOT / "patcher" / "patches"
LIVE = "https://glyphwerk.github.io/patcher/patches/"


def get(url, api=False):
    head = {"User-Agent": "glyphwerk-website"}
    if api and os.environ.get("GITHUB_TOKEN"):
        head["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with urllib.request.urlopen(urllib.request.Request(url, headers=head), timeout=120) as r:
        return r.read()


def patch(asset):
    """The copy on our own website if it is still the released file, so that we do not count as downloads on GitHub."""
    digest = asset.get("digest") or ""
    try:
        data = get(LIVE + asset["name"])
        if digest == "sha256:" + hashlib.sha256(data).hexdigest():
            return data, "website"
    except OSError:
        pass
    return get(asset["browser_download_url"]), "GitHub"


def number(tag):
    return tuple(int(x) for x in re.findall(r"\d+", tag))


def newest(releases, prefix):
    fits = [r for r in releases if re.fullmatch(re.escape(prefix) + r"\d+(\.\d+)*", r["tag_name"]) and not r["draft"] and not r["prerelease"]]
    if not fits:
        raise SystemExit("no release with tag " + prefix)
    return max(fits, key=lambda r: number(r["tag_name"]))


def bps(data):
    """Checksums at the end of a BPS file: source and target. The patch itself must be intact."""
    if data[:4] != b"BPS1" or zlib.crc32(data[:-4]) != int.from_bytes(data[-4:], "little"):
        raise SystemExit("damaged patch")
    return ["{:08x}".format(int.from_bytes(data[a:a + 4], "little")) for a in (-12, -8)]


def main():
    plan = json.loads((ROOT / "patcher.json").read_text(encoding="utf-8"))
    TARGET.mkdir(parents=True, exist_ok=True)
    repos = {v["repo"] for g in plan["games"] for vs in g["languages"].values() for v in vs}
    releases = {r: json.loads(get("https://api.github.com/repos/{}/releases?per_page=100".format(r), True)) for r in repos}
    out, jobs = [], []
    for g in plan["games"]:
        langs = {}
        for lang, versions in g["languages"].items():
            langs[lang] = []
            for v in versions:
                rel = newest(releases[v["repo"]], v["tag"])
                entry = {"version": "v" + rel["tag_name"][len(v["tag"]):], "of": v["of"], "current": v["current"],
                         "date": rel["published_at"][:10], "notes": rel["html_url"], "patches": []}
                for a in v["assets"]:
                    hits = [x for x in rel["assets"] if re.search(a["pattern"], x["name"])]
                    if len(hits) != 1:
                        raise SystemExit("{}: {} files fit {}".format(rel["tag_name"], len(hits), a["pattern"]))
                    p = {"file": hits[0]["name"], "en": a["en"], "de": a["de"]}
                    entry["patches"].append(p)
                    jobs.append((p, hits[0]))
                langs[lang].append(entry)
        out.append({"id": g["id"], "languages": langs})

    def load(job):
        p, asset = job
        data, origin = patch(asset)
        p["source"], p["target"] = bps(data)
        p["size"] = len(data)
        (TARGET / p["file"]).write_bytes(data)
        return len(data), p["file"], origin

    with ThreadPoolExecutor(5) as pool:
        for size, name, origin in pool.map(load, jobs):
            print(size, name, "from", origin)
    (ROOT / "patcher" / "patches.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
