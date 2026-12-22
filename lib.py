"""Чтение, проверка и расчёты каталога"""
import datetime as dt
import re
from pathlib import Path
from urllib.parse import urlsplit

import yaml

ROOT = Path(__file__).resolve().parent
UNITS = {"g": "г", "ml": "мл", "m": "м", "sht": "шт"}
PER = {"g": (100, "100 г"), "ml": (100, "100 мл"), "m": (1, "метр"), "sht": (1, "штуку")}
SHAPES = {"plitka", "butylka", "pachka", "banka", "pauch", "stakan", "rulon", "korobka"}
CONFIDENCE = {
    "proizvoditel": "Подтвердил производитель или сеть",
    "upakovki": "Видно по датированным упаковкам",
    "smi": "По сообщениям СМИ",
}
CATEGORIES = {
    "Шоколад": "shokolad",
    "Молочное и сыр": "molochnoe",
    "Напитки": "napitki",
    "Бакалея и консервы": "bakaleya",
    "Корм для животных": "korm",
    "Дом и гигиена": "dom",
}
REQUIRED = {"id", "name", "brand", "category", "unit", "shape", "confidence", "added", "steps"}
OPTIONAL = {"maker", "note", "scope", "price", "barcode"}
DATE = re.compile(r"^20\d\d(-(0[1-9]|1[0-2])(-(0[1-9]|[12]\d|3[01]))?)?$")
# слова с оценкой в каталоге не используем
JUDGEMENT = re.compile(r"обман|мошенн|жулик|надува|обвес", re.I)


class DataError(ValueError):
    pass


def load():
    read = lambda name: yaml.safe_load((ROOT / name).read_text(encoding="utf-8"))
    return read("data/tovary.yaml"), read("data/istochniki.yaml"), read("config.yaml")


def _url_ok(url):
    p = urlsplit(str(url))
    return p.scheme in ("http", "https") and bool(p.netloc) and not re.search(r"[\s<>\"']", str(url))


def ean_ok(code):
    if not re.fullmatch(r"\d{8}|\d{13}", code):
        return False
    digits = [int(c) for c in code][::-1]
    return sum(d * (3 if i % 2 else 1) for i, d in enumerate(digits)) % 10 == 0


def _number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and x > 0


def errors(products, sources, today=None):
    """Список всех нарушений, пустой список значит всё в порядке"""
    today = today or dt.date.today()
    bad = []
    for key, src in sources.items():
        miss = {"publisher", "title", "url", "date", "checked"} - set(src)
        if miss:
            bad.append(f"источник {key}: нет полей {sorted(miss)}")
            continue
        if not _url_ok(src["url"]):
            bad.append(f"источник {key}: плохой адрес")
        if not src["title"] or not src["publisher"]:
            bad.append(f"источник {key}: пустое название")
        if not DATE.match(str(src["checked"])):
            bad.append(f"источник {key}: не указано, когда читали")
        if src["date"] and not DATE.match(str(src["date"])):
            bad.append(f"источник {key}: дата не в виде ГГГГ-ММ-ДД")

    seen = set()
    for p in products:
        pid = p.get("id", "?")
        err = lambda msg: bad.append(f"{pid}: {msg}")
        if miss := REQUIRED - set(p):
            err(f"нет полей {sorted(miss)}")
            continue
        if extra := set(p) - REQUIRED - OPTIONAL:
            err(f"неизвестные поля {sorted(extra)}")
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", pid):
            err("id только латиницей через дефис")
        if pid in seen:
            err("повтор id")
        seen.add(pid)
        for field, allowed in (("unit", UNITS), ("shape", SHAPES), ("confidence", CONFIDENCE), ("category", CATEGORIES)):
            if p[field] not in allowed:
                err(f"недопустимое значение {field}: {p[field]}")
        if not str(p["name"]).strip() or not str(p["brand"]).strip():
            err("пустое название или бренд")
        for field in ("name", "note", "scope"):
            if JUDGEMENT.search(str(p.get(field, ""))):
                err(f"оценочное слово в поле {field}")
        if not DATE.match(str(p["added"])):
            err("added не дата")
        if "barcode" in p and not ean_ok(str(p["barcode"])):
            err("штрихкод не проходит контрольную сумму")

        steps = p["steps"]
        if not isinstance(steps, list) or len(steps) < 2:
            err("нужны хотя бы две ступени: было и стало")
            continue
        last_date, last_amount = "", None
        for i, step in enumerate(steps):
            if extra := set(step) - {"amount", "date", "sources"}:
                err(f"ступень {i + 1}: неизвестные поля {sorted(extra)}")
            amount = step.get("amount")
            if not _number(amount):
                err(f"ступень {i + 1}: вес не число")
                continue
            if last_amount is not None and amount >= last_amount:
                err(f"ступень {i + 1}: вес не уменьшился ({last_amount} → {amount})")
            last_amount = amount
            refs = step.get("sources") or []
            if not refs:
                err(f"ступень {i + 1}: нет источника")
            for ref in refs:
                if ref not in sources:
                    err(f"ступень {i + 1}: нет источника {ref}")
            date = str(step.get("date", ""))
            if date:
                if not DATE.match(date):
                    err(f"ступень {i + 1}: дата не в виде ГГГГ-ММ")
                elif date[: len(last_date)] < last_date[: len(date)]:
                    err(f"ступень {i + 1}: дата раньше предыдущей")
                elif date > today.isoformat():
                    err(f"ступень {i + 1}: дата из будущего")
                last_date = date
        if not steps[-1].get("date"):
            err("у последней ступени нужна дата, когда замечено")

        if price := p.get("price"):
            need = {"shop", "before", "before_date", "after", "after_date", "source"}
            if set(price) != need:
                err(f"цены: нужны ровно поля {sorted(need)}")
            elif not (_number(price["before"]) and _number(price["after"])):
                err("цены: не числа")
            elif price["source"] not in sources:
                err("цены: неизвестный источник")
            elif not (DATE.match(str(price["before_date"])) and DATE.match(str(price["after_date"]))):
                err("цены: даты не в виде ГГГГ-ММ")
    return bad


def check(products, sources):
    if bad := errors(products, sources):
        raise DataError("\n".join(bad))


def calc(p):
    """Производные числа. Рост цены по настоящим ценам только когда обе известны"""
    before, after = p["steps"][0]["amount"], p["steps"][-1]["amount"]
    base, per = PER[p["unit"]]
    out = {
        "before": before,
        "after": after,
        "less_pct": (before - after) / before * 100,
        "same_price_pct": (before / after - 1) * 100,
        "per_label": per,
        "noticed": str(p["steps"][-1]["date"]),
        "price": None,
    }
    if pr := p.get("price"):
        a, b = pr["before"] / before * base, pr["after"] / after * base
        out["price"] = {"per_before": a, "per_after": b, "change_pct": (b / a - 1) * 100}
    return out


def num(x, digits=1):
    text = f"{x:.{digits}f}".rstrip("0").rstrip(".") if digits else f"{x:.0f}"
    return text.replace(".", ",")


def money(x):
    return (f"{x:.2f}".removesuffix(".00")).replace(".", ",")


def qty(amount, unit):
    return f"{num(amount)} {UNITS[unit]}"


MONTHS = "январь февраль март апрель май июнь июль август сентябрь октябрь ноябрь декабрь".split()


def human_date(date):
    if not date:
        return ""
    y, *rest = str(date).split("-")
    return f"{MONTHS[int(rest[0]) - 1]} {y}" if rest else y
