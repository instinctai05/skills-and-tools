#!/usr/bin/env python3
"""Batch build for a whole catalogue: pages, an import CSV, a review doc, a preview.

Usage:
    python3 build_catalog.py catalog.json --out build
    python3 build_catalog.py catalog.json --out build --check

catalog.json:
{
  "store": {"name": "...", "market": "...", "dialect": "...", "currency": "SAR",
            "shipping": "...", "payment": "...", "returns": "..."},
  "products": [ { ...same fields as examples/perfume-product.json...,
                  "sku": "OUD-50", "price": "199", "stock": "24" } ]
}

Writes into --out:
    pages/<slug>.md          one product page per file
    products_for_import.csv  one row per product, ready to map to Salla/Zid
    listings.md              review doc: character counts, facts used, facts missing
    preview.html             store-style RTL preview you can open in a browser

Exit code 1 means do not publish: something is broken, not merely thin.

Stdlib only. Python 3.8+.
"""
import argparse
import csv
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_product_page import (  # noqa: E402
    load_json, validate_shape,
    MARK,
    check_markers,
    bidi,
    check_claims,
    check_faq,
    check_limits,
    check_policies,
    check_reach,
    check_prices,
    check_specs,
    render,
    text,
    as_text,
    check_quality,
    _money,
    _price_line,
)

CURRENCY = {
    "SAR": "ر.س", "AED": "د.إ", "EGP": "ج.م", "KWD": "د.ك",
    "QAR": "ر.ق", "BHD": "د.ب", "OMR": "ر.ع", "USD": "$",
}

IMPORT_COLUMNS = [
    "sku", "name", "short_description", "description", "price", "stock",
    "seo_title", "meta_description", "keywords", "image_alt",
]


def slugify(product, index):
    raw = (as_text(product.get("sku")) or f"product-{index}").lower()
    raw = re.sub(r"[^a-z0-9\u0600-\u06FF]+", "-", raw).strip("-")
    return raw or f"product-{index}"


def facts_used(product):
    used = []
    for key in ("name", "short_description", "result_line", "price"):
        if product.get(key):
            used.append((key, str(product[key])[:60]))
    for k, v in (product.get("specs") or {}).items():
        used.append((f"spec:{k}", str(v)[:40]))
    return used


def missing_facts(product):
    blob = json.dumps(product, ensure_ascii=False)
    out = re.findall(r"\[أكمل[^\]]*\]", blob)
    for key, label in (
        ("price", "السعر"), ("sku", "SKU"), ("stock", "المخزون"),
    ):
        if not product.get(key):
            out.append(f"{label} غير موجود")
    if not (product.get("seo") or {}).get("alt"):
        out.append("نص ALT للصورة")
    return out


def build_preview(store, items, path):
    rows = []
    for p, page in items:
        name = html.escape(bidi(as_text(p.get("name"))))
        short = html.escape(bidi(as_text(p.get("short_description"))))
        cur_code = as_text(store.get("currency"))
        cur = CURRENCY.get(cur_code.upper(), cur_code)
        price = html.escape(bidi(_price_line(dict(p, currency=cur))))
        result = html.escape(bidi(as_text(p.get("result_line"))))
        bullets = "".join(f"<li>{html.escape(bidi(b))}</li>" for b in (p.get("bullets") or []))
        specs = "".join(
            f"<tr><th>{html.escape(k)}</th><td>{html.escape(bidi(str(v)))}</td></tr>"
            for k, v in (p.get("specs") or {}).items()
        )
        before = "".join(
            f"<li>{html.escape(bidi(b))}</li>" for b in (p.get("before_you_order") or [])
        )
        before_html = f'<section class="before"><h3>قبل ما تطلب</h3><ul>{before}</ul></section>' if before else ""
        faq = "".join(
            f"<h3>{html.escape(bidi(q.get('q','')))}</h3><p>{html.escape(bidi(q.get('a','')))}</p>"
            for q in (p.get("faq") or []) if isinstance(q, dict)
        )
        draft = ('<p class="draft">مسودة — لا تنشر</p>'
                 if page.startswith("> **مسودة") else "")
        rows.append(f"""
<article>
  {draft}<h2>{name}</h2>
  <p class="price">{price}</p>
  <p class="short">{short}</p>
  <p class="short">{result}</p>
  <ul>{bullets}</ul>
  <table>{specs}</table>
  {before_html}
  <section class="faq">{faq}</section>
</article>""")
    doc = f"""<!doctype html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8">
<title>{html.escape(as_text(store.get('name')))}</title>
<style>
 body{{font-family:system-ui,"Segoe UI",Tahoma,sans-serif;margin:0;background:#f7f7f8;color:#16181d}}
 header{{padding:24px;background:#fff;border-bottom:1px solid #e6e6ea}}
 main{{max-width:760px;margin:0 auto;padding:24px}}
 article{{background:#fff;border:1px solid #e6e6ea;border-radius:12px;padding:20px;margin:18px 0}}
 h2{{margin:0 0 6px;font-size:20px}} .price{{color:#0a7f45;font-weight:600;margin:0 0 10px}}
 .draft{{color:#b42318;font-weight:700;margin:0 0 8px}}
 .short{{color:#3c4048}} ul{{padding-inline-start:20px}} li{{margin:6px 0}}
 table{{border-collapse:collapse;width:100%;margin:12px 0;font-size:14px}}
 th,td{{border:1px solid #e6e6ea;padding:8px;text-align:start}} th{{background:#fafafa;width:40%}}
 .faq h3{{font-size:15px;margin:14px 0 4px}} .faq p{{margin:0;color:#3c4048}}
</style></head><body>
<header><strong>{html.escape(as_text(store.get('name')))}</strong>
<span> · {html.escape(as_text(store.get('market')))} · {html.escape(as_text(store.get('dialect')))}</span></header>
<main>{''.join(rows)}</main></body></html>
"""
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(doc)


def _description_cell(product):
    """The description column is pasted into a store editor: plain lines, no
    markdown, no spec table header, and no SEO block. Bullets use a real bullet
    character so the cell never starts with a dash a spreadsheet reads as a formula."""
    lines = []
    if text(product.get("short_description")):
        lines.append(text(product["short_description"]))
    if text(product.get("result_line")):
        lines.append(text(product["result_line"]))
    bullets = [text(b) for b in (product.get("bullets") or []) if text(b)]
    if bullets:
        lines.extend("• " + b for b in bullets)
    specs = product.get("specs") or {}
    if isinstance(specs, dict) and specs:
        lines.append("")
        lines.extend(f"{k}: {v}" for k, v in specs.items())
    before = [text(b) for b in (product.get("before_you_order") or []) if text(b)]
    if before:
        lines.append("")
        lines.append("قبل ما تطلب:")
        lines.extend("• " + b for b in before)
    faq = product.get("faq") or []
    if isinstance(faq, list) and faq:
        lines.append("")
        for item in faq:
            if isinstance(item, dict) and text(item.get("q")):
                lines.append(f"س: {text(item.get('q'))} — ج: {text(item.get('a'))}")
    return "\n".join(lines)


NUMERIC_COLUMNS = ("price", "stock")


def _csv_price(value):
    """A plain number for the import template; anything unreadable stays as written."""
    raw = as_text(value)
    amount = _money(raw)
    if amount is None:
        return raw
    return str(int(amount)) if amount == int(amount) else f"{amount:.2f}"


def _formula_lead(value):
    """Return the leading character when a spreadsheet would read the cell as a formula.

    Spreadsheet software evaluates a cell that begins with =, + or @ (and a leading - that is
    not a plain number) after skipping spaces, control characters and zero-width marks. Such a
    cell must not reach a CSV that a store owner will open, so the export is refused instead.
    """
    if not isinstance(value, str):
        return None
    stripped = value.lstrip(" \t\r\n\u00a0\u200b\u200c\u200d\u2060\ufeff")
    if not stripped:
        return None
    first = stripped[0]
    if first in ("=", "+", "@"):
        return first
    if first == "-":
        if re.fullmatch(r"\s*\d+(?:[.,]\d+)?\s*", stripped[1:] or ""):
            return None
        return first
    return None


def scan_rows(rows):
    """Find cells that would be unsafe or misleading in a spreadsheet export."""
    problems = []
    for idx, row in enumerate(rows, 1):
        for column, value in row.items():
            lead = _formula_lead(value)
            if lead is None:
                continue
            if column in NUMERIC_COLUMNS and re.fullmatch(r"\s*-?\d+(?:[.,]\d+)?\s*", str(value)):
                continue
            problems.append((idx, column, lead))
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--out", default="build")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()

    data, load_error = load_json(args.path)
    if load_error:
        print(f"خطأ في الملف: {load_error}", file=sys.stderr)
        return 2
    if not isinstance(data, dict):
        print("الملف لازم يكون كائن JSON فيه store و products.", file=sys.stderr)
        return 2
    store = data.get("store") or {}
    if not isinstance(store, dict):
        print("«store» لازم يكون كائن JSON فيه name و currency.", file=sys.stderr)
        return 2
    for key in ("name", "currency", "market", "dialect"):
        value = store.get(key)
        if value is not None and not isinstance(value, str):
            print(
                f"«store.{key}» لازم يكون نص — الموجود {type(value).__name__}",
                file=sys.stderr,
            )
            return 2
    products = data.get("products") or []
    if not isinstance(products, list):
        print("«products» لازم تكون لستة منتجات.", file=sys.stderr)
        return 2
    if not products:
        print("لا يوجد منتجات في الملف", file=sys.stderr)
        return 1

    store_name = as_text(store.get("name"))
    if not store_name or store_name in ("Preview", "[أكمل]", "اسم المتجر"):
        print(
            "«store.name» ناقص أو لسه اسم مؤقت — اكتب اسم المتجر الحقيقي قبل البناء، "
            "لأن صفحة المعاينة بتطبع الاسم ده.",
            file=sys.stderr,
        )
        return 2

    os.makedirs(os.path.join(args.out, "pages"), exist_ok=True)
    errors, warnings, items, rows, seen_titles, seen_slugs = [], [], [], [], {}, {}

    for i, p in enumerate(products, 1):
        if not isinstance(p, dict):
            errors.append(f"#{i}: المنتج لازم يكون كائن JSON")
            continue
        if isinstance(p.get("seo"), dict):
            p.setdefault("seo_title", p["seo"].get("title"))
            p.setdefault("meta_description", p["seo"].get("meta"))
            p.setdefault("alt", p["seo"].get("alt"))
        product_errors = []
        shape = validate_shape(p)
        if shape:
            # a product whose fields are the wrong type cannot be checked at all:
            # report every problem and skip it instead of crashing halfway
            errors += [f"#{i}: {x}" for x in shape]
            continue
        for fn in (check_limits, check_specs, check_faq, check_claims, check_policies, check_reach,
               check_prices, check_quality):
            e, w = fn(p)
            product_errors += e
            errors += [f"#{i}: {x}" for x in e]
            warnings += [f"#{i}: {x}" for x in w]

        e = check_markers(p)
        product_errors += e
        errors += [f"#{i}: {x}" for x in e]

        title = as_text(p.get("name"))
        if title:
            seen_titles[title] = seen_titles.get(title, 0) + 1
        slug = slugify(p, i)
        seen_slugs[slug] = seen_slugs.get(slug, 0) + 1

        cur_code = as_text(store.get("currency"))
        currency = CURRENCY.get(cur_code.upper(), cur_code)
        page = render(dict(p, currency=currency), draft=bool(product_errors))
        if not args.check:
            with open(os.path.join(args.out, "pages", f"{slug}.md"), "w", encoding="utf-8") as fh:
                fh.write(page)
        items.append((p, page))
        seo = p.get("seo") or {}
        # ranges are rewritten in words here too: the store editor renders a
        # Western-digit range backwards, and the sheet is pasted into it
        rows.append({
            "sku": as_text(p.get("sku")),
            "name": bidi(title),
            "short_description": bidi(text(p.get("short_description"))),
            "description": bidi(_description_cell(p)),
            "price": _csv_price(p.get("price")),
            "stock": as_text(p.get("stock")),
            "seo_title": bidi(text(seo.get("title"))),
            "meta_description": bidi(text(seo.get("meta"))),
            "keywords": bidi(", ".join(str(w) for w in (seo.get("keywords") or []))),
            "image_alt": bidi(text(seo.get("alt"))),
        })

    for t, n in seen_titles.items():
        if n > 1:
            errors.append(f"عنوان مكرر بين {n} منتجات: {t}")
    for s, n in seen_slugs.items():
        if n > 1:
            errors.append(f"رابط (slug) مكرر: {s}")

    unsafe = scan_rows(rows)
    csv_blocked = bool(unsafe)
    if unsafe:
        for idx, column, _lead in unsafe[:10]:
            errors.append(
                f"#{idx}: خانة «{column}» تبدأ بحرف يخلي برنامج الجداول يقراها معادلة — "
                f"احذف الحرف الأول أو اكتب القيمة كنص عادي"
            )
        errors.append(
            "مفيش ملف CSV اتحفظ في التشغيل ده: التصدير اتوقف لأن فيه خانة ممكن تتنفذ كمعادلة. "
            "صلّح الخانات دي وشغّل تاني"
        )

    if not args.check:
        for stale in ("products_for_import.csv", "products_for_import.DRAFT.csv"):
            path = os.path.join(args.out, stale)
            if os.path.exists(path):
                os.remove(path)
        suffix = ".DRAFT" if errors else ""
        csv_path = os.path.join(args.out, f"products_for_import{suffix}.csv")
        if csv_blocked:
            print("مفيش ملف CSV اتحفظ: فيه خانة تبدأ بحرف يخلي إكسل يقراها معادلة.", file=sys.stderr)
        else:
            with open(csv_path, "w", encoding="utf-8-sig", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=IMPORT_COLUMNS)
                w.writeheader()
                for r in rows:
                    w.writerow(r)

        lines = ["# مراجعة القوائم — Listings review", ""]
        lines.append(f"المتجر: {store.get('name','[أكمل]')} · السوق: {store.get('market','[أكمل]')} · اللهجة: {store.get('dialect','[أكمل]')}")
        lines.append("")
        lines.append("| المنتج | العنوان | مختصر | ميتا | ALT | ناقص |")
        lines.append("| --- | --- | --- | --- | --- | --- |")
        for p, _ in items:
            seo = p.get("seo") or {}
            name = as_text(p.get("name"))
            short = as_text(p.get("short_description"))
            meta = as_text(seo.get("meta")) if isinstance(seo, dict) else ""
            alt = as_text(seo.get("alt")) if isinstance(seo, dict) else ""
            miss = len(missing_facts(p))
            lines.append(
                f"| {name[:40]} | {len(name)} | {len(short)} | {len(meta)} | "
                f"{len(alt)} | {miss} |"
            )
        lines.append("")
        for p, _ in items:
            lines.append(f"## {as_text(p.get('name'))}")
            lines.append("")
            lines.append("**الحقائق المستخدمة:**")
            for k, v in facts_used(p):
                lines.append(f"- `{k}`: {v}")
            lines.append("")
            missing = missing_facts(p)
            lines.append("**ناقص قبل النشر:**" if missing else "**ناقص قبل النشر:** لا شيء")
            for m in missing:
                lines.append(f"- {m}")
            lines.append("")
        if errors:
            lines.insert(1, "**هذا الملف مسودة: فيه أخطاء. لا تستورد CSV قبل ما تصفّر الأخطاء.**")
            lines.insert(2, "")
        lines.append("**ملاحظة الاستيراد:** أعمدة `products_for_import.csv` بأسماء الحقول الشائعة في سلة وزد. افتح قالب الاستيراد الحالي من لوحة المنصة وطابق الأعمدة قبل الرفع؛ لا ترفع ملفاً لم تطابقه.")
        with open(os.path.join(args.out, "listings.md"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines))

        build_preview(store, items, os.path.join(args.out, "preview.html"))

    print(f"منتجات: {len(products)} · أخطاء: {len(errors)} · تنبيهات: {len(warnings)}")
    for e in errors:
        print(f"خطأ: {e}", file=sys.stderr)
    for w in warnings:
        print(f"تنبيه: {w}", file=sys.stderr)
    if errors:
        print("\nممنوع النشر: أصلح الأخطاء ثم شغّل مرة أخرى.", file=sys.stderr)
        return 1
    if not args.check:
        name = "products_for_import.DRAFT.csv" if errors else "products_for_import.csv"
        print(f"جاهز في {args.out}/: pages/ , {name} , listings.md , preview.html")
    return 0


if __name__ == "__main__":
    sys.exit(main())
