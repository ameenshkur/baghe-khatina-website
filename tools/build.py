"""Render localized static pages using only the Python standard library."""
import json
import re
import shutil
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
OUT = ROOT / "dist"
LANGUAGES = json.loads((ROOT / "config/languages.json").read_text("utf8"))
BASE = "https://" + (ROOT / "public/CNAME").read_text("utf8").strip()
TOKEN = re.compile(r"{{([\w.-]+)}}")


def language_links(current, flags):
    links = []
    for code, info in LANGUAGES.items():
        active = ' aria-current="page"' if code == current else ""
        icon = f'<img alt="" height="16" src="{info["flag"]}" width="24"/>' if flags else ""
        links.append(
            f'<a href="{info["file"]}" lang="{code}" dir="{info["dir"]}"{active}>'
            f'{icon}{escape(info["name"])}</a>'
        )
    return "\n".join(links)


def render(template, code, info):
    messages = json.loads((SRC / f"locales/{code}.json").read_text("utf8"))
    required = {key[2:] for key in TOKEN.findall(template) if key.startswith("t.")}
    if required != messages.keys():
        raise ValueError(f"{code} missing or unused keys: {required ^ messages.keys()}")

    fonts = ["alexandria-variable"]
    if info["dir"] == "ltr":
        fonts.append("onest-variable")
    values = {
        **info, "lang": code, "base": BASE,
        "menuLinks": language_links(code, True),
        "footerLinks": language_links(code, False),
        "alternates": "\n".join(
            f'<link href="{BASE}/{item["file"]}" hreflang="{lang}" rel="alternate"/>'
            for lang, item in LANGUAGES.items()
        ),
        "preloads": "\n".join(
            f'<link as="font" crossorigin href="assets/fonts/{font}.woff2" rel="preload" type="font/woff2"/>'
            for font in fonts
        ),
    }
    for key, text in messages.items():
        if not text.strip() or text.count("**") % 2:
            raise ValueError(f"{code}: empty or invalid translation for {key}")
        values["t." + key] = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escape(text))
    return TOKEN.sub(lambda token: values[token[1]], template)


def build():
    template = (SRC / "index.html").read_text("utf8")
    pages = {info["file"]: render(template, code, info) for code, info in LANGUAGES.items()}
    if len(pages) != len(LANGUAGES):
        raise ValueError("Each language needs a unique filename")
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT / "public", OUT)
    for folder in ("styles", "scripts"):
        shutil.copytree(SRC / folder, OUT / folder)
    for filename, html in pages.items():
        (OUT / filename).write_text(html, encoding="utf8")
        print(f"Built {filename}")


if __name__ == "__main__":
    build()
