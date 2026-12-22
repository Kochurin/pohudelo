"""Собирает сайт в dist/ из data/ и static/"""
import csv
import datetime as dt
import io
import json
import shutil
from html import escape
from urllib.parse import quote

import cards
import lib
from lib import calc, human_date, money, num, qty

DIST = lib.ROOT / "dist"

# контуры упаковок в поле 100×150, дно всегда на y=150
PATHS = {
    "plitka": "M8 4h84v146H8zM36 4v146M64 4v146M8 41h84M8 77h84M8 113h84",
    "butylka": "M38 0h24v14h-4v20l20 22v88q0 6-6 6H28q-6 0-6-6V56l20-22V14h-4z",
    "pachka": "M10 18l12-14h68v132l-12 14H10zM10 18h68v132M78 18L90 4",
    "banka": "M18 14q32-18 64 0v122q-32 18-64 0zM18 14q32 16 64 0",
    "pauch": "M14 6h72l-4 12 10 126q0 6-8 6H16q-8 0-8-6L18 18zM18 18h64",
    "stakan": "M10 8h80v12h-4l-10 130H24L14 20h-4zM14 20h72",
    "rulon": "M6 30q0-16 14-16h60q14 0 14 16v90q0 16-14 16H20Q6 136 6 120zM34 14q-14 0-14 61t14 61",
    "korobka": "M18 24l16-20h32l16 20v126H18zM18 24h64M34 4v20",
}


def figure(p, labels=True):
    """Две упаковки: площадь нарисованного пропорциональна весу или длине"""
    c = calc(p)
    r = c["after"] / c["before"]
    path = PATHS[p["shape"]]
    u = p["unit"]
    style = 'fill="#e5dcc6" stroke="#171c26" stroke-width="2" stroke-linejoin="round" vector-effect="non-scaling-stroke"'
    title = escape(f"{p['name']}: было {qty(c['before'], u)}, стало {qty(c['after'], u)}")
    text = ""
    if labels:
        text = (
            f'<text x="80" y="188" text-anchor="middle" font-size="19" fill="#55596a">было {escape(qty(c["before"], u))}</text>'
            f'<text x="240" y="188" text-anchor="middle" font-size="19" font-weight="700" fill="#171c26">стало {escape(qty(c["after"], u))}</text>'
        )
    return (
        f'<svg viewBox="0 0 320 {196 if labels else 164}" role="img" aria-label="{title}">'
        f'<g transform="translate(30 8)"><path d="{path}" {style}/></g>'
        f'<g transform="translate(190 8)"><path d="{path}" fill="#a11c1c" fill-opacity=".13" stroke="#a11c1c" stroke-width="1.5" stroke-dasharray="5 4"/>'
        f'<g transform="translate(0 {150 * (1 - r):.2f}) scale(1 {r:.4f})"><path d="{path}" {style}/></g></g>'
        f'<path d="M6 159h308" stroke="#171c26" stroke-width="2"/>{text}</svg>'
    )


class Site:
    def __init__(self, products, sources, cfg):
        lib.check(products, sources)
        self.products = sorted(products, key=lambda p: (str(p["steps"][-1]["date"]), p["id"]), reverse=True)
        self.sources = sources
        self.cfg = cfg
        self.urls = []

    # ---------- общие куски ----------
    def ad(self, root, kind):
        if not self.cfg["reklama"]:
            return ""
        return (
            f'<a class="ad {kind}" href="{escape(self.cfg["reklama_url"])}" rel="sponsored noopener" target="_blank">'
            f'<img src="{root}static/skyrimvpn.png" width="44" height="44" alt="Эмблема SkyrimVPN">'
            '<span class="t"><span class="m">Реклама</span><strong>SkyrimVPN</strong><span>3 дня бесплатно в Telegram</span></span>'
            '<span class="go">Попробовать</span></a>'
        )

    def issue(self, template, **params):
        tail = "".join(f"&{k}={quote(v)}" for k, v in params.items())
        return escape(f"{self.cfg['repo']}/issues/new?template={template}.yml{tail}")

    def page(self, path, title, description, body, image="og.png", ld=None, script=False, index=True):
        depth = path.count("/")
        root = "../" * depth or "./"
        if path == "404.html":
            root = self.cfg["url"]
        url = self.cfg["url"] + path.removesuffix("index.html")
        if index:
            self.urls.append(url)
        report = self.issue("oshibka", title=f"Ошибка: {title}", page=url)
        ld_tag = ""
        if ld:
            blob = json.dumps(ld, ensure_ascii=False).replace("<", "\\u003c")
            ld_tag = f'<script type="application/ld+json">{blob}</script>'
        scripts = f'<script src="{root}static/calc.js"></script><script src="{root}static/app.js"></script>' if script else ""
        html = f"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}</title>
<meta name="description" content="{escape(description)}">
<link rel="canonical" href="{escape(url)}">
{'' if index else '<meta name="robots" content="noindex">'}
<meta property="og:type" content="website">
<meta property="og:locale" content="ru_RU">
<meta property="og:title" content="{escape(title)}">
<meta property="og:description" content="{escape(description)}">
<meta property="og:url" content="{escape(url)}">
<meta property="og:image" content="{escape(self.cfg['url'] + image)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#171c26">
<link rel="icon" href="{root}static/favicon.svg" type="image/svg+xml">
<link rel="alternate" type="application/rss+xml" title="Похудело: новые находки" href="{root}feed.xml">
<link rel="stylesheet" href="{root}static/style.css">
{ld_tag}
</head>
<body>
{self.ad(root, 'top')}
<div class="tape"></div>
<header><div class="wrap">
<a class="logo" href="{root}">Похудело</a>
<nav><a href="{root}kalkulyator/">Калькулятор</a><a href="{root}nedelya/">За неделю</a><a href="{root}prislat/">Прислать находку</a></nav>
</div></header>
<main class="wrap">
{body}
</main>
<footer><div class="wrap">
{self.ad(root, 'foot')}
<p><a href="{report}">Сообщить об ошибке на этой странице</a></p>
<p><a href="{root}o-muzee/">Как мы проверяем</a> · <a href="{root}dannye/tovary.csv">CSV</a> · <a href="{root}dannye/tovary.json">JSON</a> · <a href="{root}feed.xml">RSS</a> · <a href="{escape(self.cfg['repo'])}">Код и данные на GitHub</a></p>
<p class="note">Данные под лицензией CC BY 4.0. Рисунки упаковок условные, названия и товарные знаки принадлежат их владельцам</p>
</div></footer>
{scripts}
</body>
</html>
"""
        out = DIST / path
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html, encoding="utf-8", newline="\n")

    def exhibit(self, p, root):
        c = calc(p)
        u = p["unit"]
        search = " ".join([p["name"], p["brand"], p.get("maker", ""), p["category"]])
        return (
            f'<li data-search="{escape(search)}" data-cat="{lib.CATEGORIES[p["category"]]}">'
            f'<a class="exhibit" href="{root}tovar/{p["id"]}/"><h3>{escape(p["name"])}</h3>{figure(p, labels=False)}'
            f'<span class="was num">было {escape(qty(c["before"], u))}, стало <b>{escape(qty(c["after"], u))}</b></span>'
            f'<p>меньше на {num(c["less_pct"])}% · замечено: {escape(human_date(c["noticed"]))}</p></a></li>'
        )

    def grid(self, items, root):
        return '<ul class="grid">' + "".join(self.exhibit(p, root) for p in items) + "</ul>"

    # ---------- страницы ----------
    def home(self):
        cats = [c for c in lib.CATEGORIES if any(p["category"] == c for p in self.products)]
        chips = '<button type="button" data-cat-button="" aria-pressed="true">Все</button>' + "".join(
            f'<button type="button" data-cat-button="{lib.CATEGORIES[c]}" aria-pressed="false">{escape(c)}</button>' for c in cats
        )
        links = " · ".join(f'<a href="kategoriya/{lib.CATEGORIES[c]}/">{escape(c)}</a>' for c in cats)
        body = f"""<section class="hero">
<h1>Упаковка та же, а внутри меньше</h1>
<p class="lead">Музей товаров из российских магазинов, у которых уменьшился вес или объём. Сейчас в нём экспонатов: {len(self.products)}, у каждого есть источник</p>
<form class="search" role="search"><input id="q" type="search" placeholder="Алёнка, Milka, сок…" aria-label="Найти товар или бренд" autocomplete="off"><button>Найти</button></form>
</section>
<div class="chips" role="group" aria-label="Категории" id="vitrina">{chips}</div>
<p class="note">Показано: <span id="count">{len(self.products)}</span>. Пунктир на рисунке показывает прежний размер, площадь упаковки пропорциональна весу</p>
{self.grid(self.products, './')}
<p id="empty" hidden>Такого в музее пока нет. <a href="prislat/">Пришлите находку</a></p>
<p>Разделы: {links}</p>"""
        ld = {
            "@context": "https://schema.org",
            "@graph": [
                {"@type": "WebSite", "name": "Похудело", "url": self.cfg["url"], "inLanguage": "ru"},
                {"@type": "Dataset", "name": "Товары, у которых уменьшилась упаковка", "description": "Вес и объём товаров в российских магазинах до и после уменьшения упаковки, с источниками",
                 "url": self.cfg["url"], "license": "https://creativecommons.org/licenses/by/4.0/", "inLanguage": "ru",
                 "creator": {"@type": "Organization", "name": "Похудело", "url": self.cfg["url"]},
                 "distribution": [{"@type": "DataDownload", "encodingFormat": f, "contentUrl": self.cfg["url"] + "dannye/tovary." + e} for f, e in (("text/csv", "csv"), ("application/json", "json"))]},
            ],
        }
        self.page("index.html", "Похудело: у каких товаров уменьшилась упаковка", f"Было и стало: {len(self.products)} товаров из российских магазинов с уменьшенным весом или объёмом. Даты, источники и калькулятор цены за 100 г", body, ld=ld, script=True)

    def product(self, p):
        c = calc(p)
        u = p["unit"]
        pid = p["id"]
        was, now = qty(c["before"], u), qty(c["after"], u)
        per = c["per_label"]
        facts = [f'<div class="fact"><b class="num">−{num(c["less_pct"])}%</b>стало меньше на {escape(qty(c["before"] - c["after"], u))}</div>']
        if c["price"]:
            pr, m = p["price"], c["price"]
            verb = "выросла" if m["change_pct"] >= 0 else "снизилась"
            facts.append(
                f'<div class="fact"><b class="num">{"+" if m["change_pct"] >= 0 else "−"}{num(abs(m["change_pct"]))}%</b>цена за {per} {verb}: '
                f'{money(m["per_before"])} → {money(m["per_after"])} ₽</div>'
                f'<div class="fact"><b class="num">{money(pr["before"])} → {money(pr["after"])} ₽</b>цена на полке, {escape(pr["shop"])}: '
                f'{escape(human_date(pr["before_date"]))} и {escape(human_date(pr["after_date"]))}</div>'
            )
        else:
            facts.append(f'<div class="fact"><b class="num">+{num(c["same_price_pct"])}%</b>на столько выросла бы цена за {per} при той же цене на полке. Настоящих цен «до» и «после» у нас нет</div>')

        used = []
        for step in p["steps"]:
            used += [k for k in step["sources"] if k not in used]
        if p.get("price") and p["price"]["source"] not in used:
            used.append(p["price"]["source"])
        rows = "".join(
            f'<tr><td class="num">{escape(qty(s["amount"], u))}</td><td>{escape(human_date(s.get("date", ""))) or "дата не названа"}</td>'
            f'<td>{" ".join(f"<a href=#s{used.index(k) + 1}>[{used.index(k) + 1}]</a>" for k in s["sources"])}</td></tr>'
            for s in p["steps"]
        )
        srcs = ""
        for i, key in enumerate(used, 1):
            s = self.sources[key]
            when = f'опубликовано {s["date"]}, ' if s["date"] else ""
            srcs += f'<li id="s{i}"><a href="{escape(s["url"])}" rel="nofollow noopener" target="_blank">{escape(s["publisher"])}: {escape(s["title"])}</a> <span class="note">({escape(when)}прочитано {escape(s["checked"])})</span></li>'
        extra = ""
        if p.get("scope"):
            extra += f"<p><b>Где замечено:</b> {escape(p['scope'])}</p>"
        if p.get("note"):
            extra += f"<p>{escape(p['note'])}</p>"
        meta = [f"бренд: {p['brand']}"] + ([f"производитель: {p['maker']}"] if p.get("maker") else []) + ([f"штрихкод: {p['barcode']}"] if p.get("barcode") else [])
        related = [x for x in self.products if x["category"] == p["category"] and x["id"] != pid][:3]
        url = f"{self.cfg['url']}tovar/{pid}/"
        body = f"""<p class="note"><a href="../../">Все экспонаты</a> / <a href="../../kategoriya/{lib.CATEGORIES[p['category']]}/">{escape(p['category'])}</a></p>
<h1>{escape(p['name'])}: было {escape(was)}, стало {escape(now)}</h1>
<p class="lead">{escape(' · '.join(meta))}</p>
<div class="figure">{figure(p)}</div>
<div class="facts">{''.join(facts)}</div>
<p><b>{escape(lib.CONFIDENCE[p['confidence']])}.</b> Замечено: {escape(human_date(c['noticed']))}</p>
{extra}
{self.ad('../../', 'big')}
<h2>Как менялось</h2>
<table><tr><th>Сколько</th><th>Когда</th><th>Источник</th></tr>{rows}</table>
<h2>Источники</h2>
<ol class="sources">{srcs}</ol>
<h2>Карточка, чтобы переслать</h2>
<img class="share" src="../../cards/{pid}.png" width="1200" height="630" loading="lazy" alt="{escape(p['name'])}: было {escape(was)}, стало {escape(now)}">
<div class="actions"><button type="button" data-share="{escape(p['name'])}: было {escape(was)}, стало {escape(now)}">Поделиться</button><a class="btn light" href="../../cards/{pid}.png" download="pohudelo-{pid}.png">Скачать картинку</a><a class="btn light" href="{self.issue('oshibka', title='Ошибка: ' + p['name'], page=url)}">Нашли неточность?</a></div>
<h2>Ещё из раздела</h2>
{self.grid(related, '../../')}"""
        ld = {
            "@context": "https://schema.org",
            "@graph": [
                {"@type": "BreadcrumbList", "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Похудело", "item": self.cfg["url"]},
                    {"@type": "ListItem", "position": 2, "name": p["category"], "item": f"{self.cfg['url']}kategoriya/{lib.CATEGORIES[p['category']]}/"},
                    {"@type": "ListItem", "position": 3, "name": p["name"], "item": url},
                ]},
                {"@type": "WebPage", "name": p["name"], "url": url, "inLanguage": "ru", "dateModified": p["added"], "citation": [self.sources[k]["url"] for k in used]},
            ],
        }
        desc = f"{p['name']}: было {was}, стало {now}, меньше на {num(c['less_pct'])}%. Замечено: {human_date(c['noticed'])}. Источники и расчёт цены за {per}"
        self.page(f"tovar/{pid}/index.html", f"{p['name']}: было {was}, стало {now}", desc, body, image=f"cards/{pid}.png", ld=ld, script=True)

    def category(self, name):
        items = [p for p in self.products if p["category"] == name]
        slug = lib.CATEGORIES[name]
        body = f'<p class="note"><a href="../../">Все экспонаты</a></p><h1>{escape(name)}: что уменьшилось</h1><p class="lead">Экспонатов в разделе: {len(items)}</p>{self.grid(items, "../../")}'
        self.page(f"kategoriya/{slug}/index.html", f"{name}: у каких товаров уменьшилась упаковка | Похудело", f"{name}: было и стало, даты и источники. Товары из российских магазинов с уменьшенной упаковкой: {', '.join(p['brand'] for p in items[:5])}", body)

    def week(self, today):
        since = (today - dt.timedelta(days=7)).isoformat()
        # берём только точные даты: по одному месяцу нельзя сказать, что это было на этой неделе
        fresh = [p for p in self.products if any(len(str(self.sources[k]["date"])) == 10 and str(self.sources[k]["date"]) >= since for k in p["steps"][-1]["sources"])]
        if fresh:
            inner = f'<p class="lead">Свежие сообщения за последние 7 дней</p>{self.grid(fresh, "../")}'
        else:
            inner = f'<p class="lead">За последние 7 дней новых подтверждённых находок нет. Вот самые свежие из музея</p>{self.grid(self.products[:6], "../")}'
        body = f'<h1>Похудело на этой неделе</h1>{inner}<p>Новые экспонаты можно получать по <a href="../feed.xml">RSS</a></p>'
        self.page("nedelya/index.html", "Похудело на этой неделе: свежие находки", "Свежие случаи уменьшения упаковки в российских магазинах, с источниками. Страница обновляется каждую неделю", body)

    def calculator(self):
        body = f"""<h1>Калькулятор: сколько вы теряете на 100 г</h1>
<p class="lead">Введите старый и новый вес. С ценами посчитаем, как изменилась цена за 100 г. Подходит и для миллилитров</p>
<form id="calc" class="calc" autocomplete="off">
<label>Было, г или мл<input name="before" inputmode="decimal" placeholder="100"></label>
<label>Стало, г или мл<input name="after" inputmode="decimal" placeholder="75"></label>
<label>Цена была, ₽<input name="priceBefore" inputmode="decimal" placeholder="не обязательно"></label>
<label>Цена стала, ₽<input name="priceAfter" inputmode="decimal" placeholder="не обязательно"></label>
</form>
<div id="result" aria-live="polite"><noscript>Для расчёта нужен JavaScript</noscript></div>
{self.ad('../', 'big')}
<p>Нашли похудевший товар? <a href="../prislat/">Пришлите в музей</a></p>"""
        self.page("kalkulyator/index.html", "Калькулятор шринкфляции: цена за 100 г, когда вес уменьшился", "Введите старый и новый вес и цену: калькулятор покажет, на сколько меньше стало товара и как изменилась цена за 100 г", body, script=True)

    def submit(self):
        body = f"""<h1>Прислать находку</h1>
<p class="lead">Увидели, что знакомый товар стал легче? Пришлите два снимка, мы проверим и добавим в музей</p>
<h2>Что нужно</h2>
<ol>
<li>Снимок прежней упаковки, на котором читается вес или объём</li>
<li>Снимок новой упаковки того же товара: тот же вкус, та же жирность, вес читается</li>
<li>Где и когда вы увидели новую упаковку: магазин, город, месяц</li>
<li>Штрихкод и цены, если они у вас есть</li>
</ol>
<p><a class="btn" href="{self.issue('nahodka')}">Заполнить форму на GitHub</a></p>
<p class="note">Форма открывается на GitHub, для неё нужен бесплатный аккаунт. Всё присланное видно всем: закройте на чеках и фото фамилии, номера карт и лица</p>
<h2>Что мы не принимаем за уменьшение</h2>
<ul>
<li>две фасовки, которые продаются одновременно</li>
<li>новый вкус или новую линейку с меньшим весом</li>
<li>недовес, когда на упаковке написано больше, чем внутри: с этим обращаются в магазин и Роспотребнадзор</li>
</ul>
<p>Публикуем после проверки, обычно сверяя снимки с открытыми источниками</p>"""
        self.page("prislat/index.html", "Прислать находку: товар, у которого уменьшилась упаковка", "Как добавить в музей товар, который стал легче: два снимка, место и дата. Публикуем после проверки", body)

    def about(self):
        body = f"""<h1>Как мы проверяем</h1>
<p>Здесь собраны только факты: каким был вес и каким стал. Почему производитель так решил и хорошо это или плохо, каждый судит сам. Если производитель объяснил изменение, объяснение есть на странице товара</p>
<h2>Три степени уверенности</h2>
<ul>
<li><b>{lib.CONFIDENCE['proizvoditel']}</b>: изменение признано в открытом комментарии</li>
<li><b>{lib.CONFIDENCE['upakovki']}</b>: есть упаковки или обёртки с датой выпуска и разным весом</li>
<li><b>{lib.CONFIDENCE['smi']}</b>: издание назвало бренд и оба значения</li>
</ul>
<h2>Правила</h2>
<ul>
<li>Каждый источник открыт и прочитан, дата чтения указана рядом со ссылкой</li>
<li>Параллельные фасовки и новые линейки не считаем уменьшением</li>
<li>Цены показываем только настоящие, из источника. Без них пишем, на сколько выросла бы цена за 100 г при той же цене на полке</li>
<li>Если точная дата неизвестна, так и пишем. «Замечено» означает дату сообщения или выпуска упаковки, а не день, когда производитель принял решение</li>
<li>Вес мог снова измениться: перед выводами посмотрите на упаковку в магазине</li>
</ul>
<h2>Если вы производитель или нашли ошибку</h2>
<p><a href="{self.issue('oshibka')}">Напишите нам на GitHub</a>. Приложите ссылку или снимок, исправим и отметим это в истории изменений</p>
<h2>Данные</h2>
<p>Каталог составлен вручную по открытым источникам и распространяется по лицензии <a href="https://creativecommons.org/licenses/by/4.0/deed.ru">CC BY 4.0</a>: берите, указав «Похудело» и ссылку на сайт. Тексты и снимки по ссылкам принадлежат их авторам. Скачать: <a href="../dannye/tovary.csv">CSV</a>, <a href="../dannye/tovary.json">JSON</a></p>"""
        self.page("o-muzee/index.html", "Как «Похудело» проверяет уменьшение упаковки", "Откуда берутся данные музея, что считается уменьшением упаковки, лицензия и как сообщить об ошибке", body)

    # ---------- выгрузки ----------
    def exports(self):
        (DIST / "dannye").mkdir(parents=True, exist_ok=True)
        rows = []
        for p in self.products:
            c = calc(p)
            keys = []
            for s in p["steps"]:
                keys += [k for k in s["sources"] if k not in keys]
            pr = p.get("price") or {}
            rows.append({
                "id": p["id"], "name": p["name"], "brand": p["brand"], "maker": p.get("maker", ""), "category": p["category"],
                "unit": p["unit"], "before": c["before"], "after": c["after"], "less_pct": round(c["less_pct"], 2),
                "same_price_pct": round(c["same_price_pct"], 2), "noticed": c["noticed"], "confidence": p["confidence"],
                "scope": p.get("scope", ""), "barcode": p.get("barcode", ""), "price_before": pr.get("before", ""), "price_after": pr.get("after", ""),
                "price_shop": pr.get("shop", ""), "steps": " > ".join(f"{s['amount']}" for s in p["steps"]),
                "note": p.get("note", ""), "sources": " ".join(self.sources[k]["url"] for k in keys), "page": f"{self.cfg['url']}tovar/{p['id']}/",
            })
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\r\n")
        w.writeheader()
        # ячейка, начинающаяся с =+-@, в таблицах читается как формула
        w.writerows({k: ("'" + v if isinstance(v, str) and v[:1] in "=+-@" else v) for k, v in r.items()} for r in rows)
        (DIST / "dannye/tovary.csv").write_text("\ufeff" + buf.getvalue(), encoding="utf-8", newline="")
        data = {"license": "CC BY 4.0", "site": self.cfg["url"], "count": len(self.products), "products": self.products, "sources": self.sources}
        (DIST / "dannye/tovary.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")

    def feeds(self, today):
        items = ""
        for p in sorted(self.products, key=lambda p: (str(p["added"]), str(p["steps"][-1]["date"])), reverse=True)[:30]:
            c = calc(p)
            url = f"{self.cfg['url']}tovar/{p['id']}/"
            when = dt.datetime.fromisoformat(str(p["added"])).strftime("%a, %d %b %Y 09:00:00 +0000")
            items += f"<item><title>{escape(p['name'])}: было {escape(qty(c['before'], p['unit']))}, стало {escape(qty(c['after'], p['unit']))}</title><link>{url}</link><guid>{url}</guid><pubDate>{when}</pubDate></item>"
        (DIST / "feed.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Похудело</title><link>{self.cfg["url"]}</link><description>Товары, у которых уменьшилась упаковка</description><language>ru</language>{items}</channel></rss>', encoding="utf-8")
        locs = "".join(f"<url><loc>{u}</loc><lastmod>{today.isoformat()}</lastmod></url>" for u in self.urls)
        (DIST / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{locs}</urlset>', encoding="utf-8")
        (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {self.cfg['url']}sitemap.xml\n", encoding="utf-8")


def build(today=None):
    today = today or dt.date.today()
    site = Site(*lib.load())
    # саму папку не удаляем: её может отдавать локальный просмотр
    DIST.mkdir(exist_ok=True)
    for child in DIST.iterdir():
        shutil.rmtree(child) if child.is_dir() else child.unlink()
    shutil.copytree(lib.ROOT / "static", DIST / "static")
    (DIST / ".nojekyll").write_text("")
    cards.make_all(site.products, DIST, site.cfg)
    site.home()
    for p in site.products:
        site.product(p)
    for name in lib.CATEGORIES:
        if any(p["category"] == name for p in site.products):
            site.category(name)
    site.week(today)
    site.calculator()
    site.submit()
    site.about()
    site.page("404.html", "Такой страницы нет | Похудело", "Страница не найдена", f'<h1>Этот экспонат не нашёлся</h1><p><a class="btn" href="{site.cfg["url"]}">На витрину</a></p>', index=False)
    site.exports()
    site.feeds(today)
    print(f"Готово: товаров {len(site.products)}, страниц {len(site.urls)}")


if __name__ == "__main__":
    build()
