import re
import unittest
from html.parser import HTMLParser
from urllib.parse import urlsplit

from tools.build import BASE, LANGUAGES, OUT


class Page(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.tags = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


class WebsiteTests(unittest.TestCase):
    def test_localized_pages(self):
        for code, info in LANGUAGES.items():
            with self.subTest(language=code):
                html = (OUT / info["file"]).read_text("utf8")
                self.assertNotIn("{{", html)
                tags = Page(html).tags
                self.assertIn(("html", {"lang": code, "dir": info["dir"]}), tags)
                self.assertEqual(
                    {a["hreflang"]: a["href"] for tag, a in tags if "hreflang" in a},
                    {k: BASE + "/" + v["file"] for k, v in LANGUAGES.items()},
                )
                current = [a["href"] for tag, a in tags if a.get("aria-current") == "page"]
                self.assertEqual(current, [info["file"]] * 2)
                ids = {a["id"] for tag, a in tags if "id" in a}
                for tag, attrs in tags:
                    urls = [attrs[k] for k in ("href", "src") if k in attrs]
                    if "srcset" in attrs:
                        urls.extend(item.split()[0] for item in attrs["srcset"].split(","))
                    for url in urls:
                        if url.startswith("#"):
                            self.assertIn(url[1:], ids)
                        elif not urlsplit(url).scheme:
                            self.assertTrue((OUT / url).is_file(), url)

    def test_stylesheet_assets(self):
        for css in (OUT / "styles").glob("*.css"):
            for path in re.findall(r"url\(([^)]+)\)", css.read_text("utf8")):
                path = path.strip(" '\"")
                if not urlsplit(path).scheme:
                    self.assertTrue((css.parent / path).is_file(), path)
