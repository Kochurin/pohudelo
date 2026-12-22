import copy
import datetime as dt
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build  # noqa: E402
import lib  # noqa: E402

PRODUCTS, SOURCES, CFG = lib.load()
TODAY = dt.date(2027, 1, 1)


def broken(change):
    """Испортить одну запись и вернуть найденные нарушения"""
    products = copy.deepcopy(PRODUCTS)
    change(next(p for p in products if p["id"] == "shokolad-osobyj"))
    return "\n".join(lib.errors(products, SOURCES, TODAY))


class Catalog(unittest.TestCase):
    def test_real_data_is_valid(self):
        self.assertEqual(lib.errors(PRODUCTS, SOURCES), [])

    def test_every_source_is_used(self):
        used = {k for p in PRODUCTS for s in p["steps"] for k in s["sources"]}
        self.assertEqual(set(SOURCES) - used, set())

    def test_rejects_bad_records(self):
        cases = {
            "вес не уменьшился": lambda p: p["steps"][1].update(amount=85),
            "нет источника": lambda p: p["steps"][0].update(sources=[]),
            "вес не число": lambda p: p["steps"][0].update(amount="85"),
            "неизвестные поля": lambda p: p.update(cena=1),
            "дата из будущего": lambda p: p["steps"][1].update(date="2030-01"),
            "дата раньше предыдущей": lambda p: p["steps"][1].update(date="2020-01"),
            "оценочное слово": lambda p: p.update(note="Обман покупателей"),
            "штрихкод": lambda p: p.update(barcode="4600000000001"),
            "цены": lambda p: p["price"].pop("after"),
            "две ступени": lambda p: p.update(steps=p["steps"][:1]),
        }
        for expected, change in cases.items():
            with self.subTest(expected):
                self.assertIn(expected, broken(change))

    def test_ean(self):
        self.assertTrue(lib.ean_ok("4006381333931"))
        self.assertFalse(lib.ean_ok("4006381333932"))


class Numbers(unittest.TestCase):
    def product(self, pid):
        return next(p for p in PRODUCTS if p["id"] == pid)

    def test_real_prices(self):
        c = lib.calc(self.product("shokolad-osobyj"))
        self.assertAlmostEqual(c["price"]["per_before"], 152.93, 2)
        self.assertAlmostEqual(c["price"]["per_after"], 157.32, 2)
        self.assertAlmostEqual(c["price"]["change_pct"], 2.87, 2)

    def test_without_prices(self):
        c = lib.calc(self.product("alenka-molochnyj"))
        self.assertIsNone(c["price"])
        self.assertEqual(c["less_pct"], 25)
        self.assertAlmostEqual(c["same_price_pct"], 33.333, 2)

    def test_format(self):
        self.assertEqual(lib.num(20.7), "20,7")
        self.assertEqual(lib.num(100), "100")
        self.assertEqual(lib.money(179.0), "179")
        self.assertEqual(lib.money(129.99), "129,99")
        self.assertEqual(lib.human_date("2026-11"), "ноябрь 2026")


class Built(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build.build(dt.date.today())

    def test_every_product_has_page_and_card(self):
        for p in PRODUCTS:
            self.assertTrue((build.DIST / "tovar" / p["id"] / "index.html").exists(), p["id"])
            self.assertTrue((build.DIST / "cards" / f"{p['id']}.png").exists(), p["id"])

    def test_links_inside_site_work(self):
        for page in build.DIST.rglob("*.html"):
            if page.name == "404.html":
                continue
            for link in re.findall(r'(?:href|src)="([^"#?]+)', page.read_text(encoding="utf-8")):
                if link.startswith(("http", "data:")):
                    continue
                target = (page.parent / link).resolve()
                if target.is_dir():
                    target /= "index.html"
                self.assertTrue(target.exists(), f"{page}: {link}")

    def test_ad_on_every_page_and_can_be_switched_off(self):
        for page in build.DIST.rglob("*.html"):
            html = page.read_text(encoding="utf-8")
            self.assertIn("Реклама", html, str(page))
            self.assertIn("start=pohudelo", html, str(page))
        off = build.Site(PRODUCTS, SOURCES, {**CFG, "reklama": False})
        self.assertEqual(off.ad("./", "top"), "")

    def test_text_is_escaped(self):
        products = copy.deepcopy(PRODUCTS[:1])
        products[0]["name"] = "<script>x</script>"
        site = build.Site(products, SOURCES, CFG)
        self.assertNotIn("<script>x", site.exhibit(products[0], "./"))


if __name__ == "__main__":
    unittest.main()
