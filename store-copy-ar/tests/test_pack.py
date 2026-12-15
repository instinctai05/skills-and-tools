#!/usr/bin/env python3
"""Regression tests for the store copy engine.

Run from the pack root:

    python3 tests/test_pack.py

Every case is a claim this pack makes about itself. The suite is deliberately
plain: no packages, no network, no fixtures outside this file. Exit code 1 means
the pack no longer behaves the way its documentation says it does.

Two bands are tested separately, because they mean different things:

    error    stops publication (exit code 1)
    warning  the owner reads it and decides (exit code 0)
"""
import copy
import csv
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
from datetime import date, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "scripts", "build_product_page.py")
CATALOG = os.path.join(ROOT, "scripts", "build_catalog.py")
BASE = json.load(open(os.path.join(ROOT, "examples", "perfume-product.json"), encoding="utf-8"))
CAT = json.load(open(os.path.join(ROOT, "examples", "catalog.json"), encoding="utf-8"))

WORK = tempfile.mkdtemp(prefix="store-copy-tests-")
results = []


def case(name, ok, detail=""):
    results.append((name, bool(ok), detail))


def write(data, name):
    path = os.path.join(WORK, name + ".json")
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False)
    return path


def run(args):
    done = subprocess.run([sys.executable] + args, capture_output=True, text=True)
    return done.returncode, done.stdout, done.stderr


def page(data, name, bullet=None):
    """Run the single-product checker, optionally replacing the bullets."""
    product = copy.deepcopy(data)
    if bullet is not None:
        product["bullets"] = [bullet]
    return run([PAGE, "--check", write(product, name)])


def expect(name, bullet, want):
    """want: 'error', 'warning' or 'clean'."""
    code, _, err = page(BASE, name, bullet)
    errors = [line for line in err.splitlines() if line.startswith("خطأ")]
    warnings = [line for line in err.splitlines() if line.startswith("تنبيه")]
    if want == "error":
        ok = code == 1 and bool(errors)
    elif want == "warning":
        ok = code == 0 and bool(warnings)
    else:
        ok = code == 0 and not errors and not warnings
    case("%-8s %s" % (want, bullet[:44]), ok, (code, errors[:1], warnings[:1]))


# 1. the shipped examples build clean, with nothing to review
code, out, err = run([PAGE, "--check", os.path.join(ROOT, "examples", "perfume-product.json")])
case("example product is clean", code == 0 and "تنبيه" not in err.replace("التنبيهات", ""), err[-80:])
code, out, err = run([CATALOG, os.path.join(ROOT, "examples", "catalog.json"),
                      "--out", os.path.join(WORK, "example-catalog")])
case("example catalogue is clean", code == 0 and "تنبيهات: 0" in out, out[-90:])

# 2. claims that must stop a page
for index, phrase in enumerate([
    "يعالج الصداع", "الشفاء من الأمراض", "نتائج مضمونة", "الأفضل بالسوق",
    "رقم واحد في السوق", "شحن مجاني لكل الطلبات", "ببلاش", "التوصيل على حسابنا",
    "حب الشباب", "تخسيس", "ما في مثله",
]):
    expect("claim-%02d" % index, phrase, "error")

# 3. strong words with an ordinary meaning are a warning, not a block
for index, phrase in enumerate([
    "يقضي على ريحة العرق", "خالي من الكحول نهائياً", "للتلميع قبل وبعد الاستخدام",
]):
    expect("soft-%02d" % index, phrase, "warning")

# 4. the same words on a health condition stay an error
for index, phrase in enumerate([
    "يقضي على حب الشباب", "يخلص من التجاعيد نهائياً", "نتائج قبل وبعد واضحة",
]):
    expect("health-%02d" % index, phrase, "error")

# 5. claims that used to pass and must not
for index, phrase in enumerate([
    "التوصيل خلال يوم واحد", "ضمان خمس سنوات", "أصلي مئة بالمئة", "يزيل التجاعيد",
]):
    expect("caught-%02d" % index, phrase, "error")

# 6. superlatives and customer counts are warnings: the owner has to back them
for index, phrase in enumerate([
    "نتيجة أكيدة", "ربحك مؤكد", "الأول في السعودية", "أكثر من 5000 عميل",
]):
    expect("proof-%02d" % index, phrase, "warning")

# 7. an offer is a promise with numbers in it: fields, dates, expiry, sale
#    price below the original, and the sale price is the price the page shows.
#    The example product costs 199, so a valid offer runs 249 -> 199 (20%).
today = date.today()
future = (today + timedelta(days=30)).isoformat()
tomorrow = (today + timedelta(days=1)).isoformat()
yesterday = (today - timedelta(days=1)).isoformat()
stamp = today.isoformat()
dmy = "%s/%s/%s" % (future[8:10], future[5:7], future[0:4])

pct_copy = ["خصم 20% لفترة محدودة"]
no_pct = ["عرض لفترة محدودة"]
offers = [
    # name, bullets, offer, expected exit code
    ("offer-missing", pct_copy, None, 1),
    ("offer-one-key", pct_copy, {"x": ""}, 1),
    ("offer-no-now", pct_copy, {"original_price": "249", "ends": future}, 1),
    ("offer-no-original", pct_copy, {"now_price": "199", "ends": future}, 1),
    ("offer-no-end", pct_copy, {"original_price": "249", "now_price": "199"}, 1),
    ("offer-bad-date", pct_copy, {"original_price": "249", "now_price": "199", "ends": "قريب"}, 1),
    ("offer-expired", pct_copy, {"original_price": "249", "now_price": "199", "ends": "2020-01-01"}, 1),
    ("offer-ends-yesterday", pct_copy, {"original_price": "249", "now_price": "199", "ends": yesterday}, 1),
    ("offer-ends-today", pct_copy, {"original_price": "249", "now_price": "199", "ends": stamp}, 0),
    ("offer-ends-tomorrow", pct_copy, {"original_price": "249", "now_price": "199", "ends": tomorrow}, 0),
    ("offer-complete", pct_copy, {"original_price": "249", "now_price": "199", "ends": future}, 0),
    ("offer-date-dmy", pct_copy, {"original_price": "249", "now_price": "199", "ends": dmy}, 0),
    ("offer-pct-mismatch", pct_copy, {"original_price": "249", "now_price": "100", "ends": future}, 1),
    ("offer-now-above-original", no_pct, {"original_price": "100", "now_price": "199", "ends": future}, 1),
    ("offer-now-equals-original", no_pct, {"original_price": "199", "now_price": "199", "ends": future}, 1),
    # the percentage agrees with 249 -> 75 (about 70%), so the only thing wrong
    # is that the page still shows 199: a discount the buyer never gets
    ("offer-not-shown-price", ["خصم 70% لفترة محدودة"],
     {"original_price": "249", "now_price": "75", "ends": future}, 1),
    ("offer-with-currency", pct_copy,
     {"original_price": "249 ر.س", "now_price": "199 ر.س", "ends": future}, 0),
]
for name, bullets, offer, want in offers:
    product = copy.deepcopy(BASE)
    product["bullets"] = bullets
    if offer is not None:
        product["offer"] = offer
    code, _, err = run([PAGE, "--check", write(product, name)])
    case("%-24s rc=%d" % (name, want), code == want, err.strip().splitlines()[-1][:80] if err else "")

# 7b. the same rules hold on the catalogue path, where a whole store is built
def catalog_offer(name, offer, want, bullets=None):
    data = copy.deepcopy(CAT)
    data["products"][0]["price"] = "199"
    data["products"][0]["bullets"] = bullets or pct_copy
    data["products"][0]["offer"] = offer
    code, out, err = run([CATALOG, write(data, name), "--out", os.path.join(WORK, name)])
    case("catalog %-16s rc=%d" % (name, want), code == want,
         (err.strip().splitlines() or [""])[-1][:80])


catalog_offer("cat-offer-valid", {"original_price": "249", "now_price": "199", "ends": future}, 0)
catalog_offer("cat-offer-expired", {"original_price": "249", "now_price": "199", "ends": "2020-01-01"}, 1)
catalog_offer("cat-offer-not-shown", {"original_price": "249", "now_price": "75", "ends": future}, 1,
              bullets=["خصم 70% لفترة محدودة"])
catalog_offer("cat-offer-inverted", {"original_price": "100", "now_price": "199", "ends": future}, 1)

# 7c. a price is one amount plus a currency, and an offer needs a real price.
#     The currency dot used to swallow the decimal point: "199.50 ر.س" came out
#     unreadable, and an unreadable price silently skipped the comparison.
price_cases = [
    # name, price, price_note, offer, bullets, expected
    ("price-decimal-currency", "199.50 ر.س", None,
     {"original_price": "249.50 ر.س", "now_price": "199.50 ر.س", "ends": future}, pct_copy, 0),
    ("price-decimal-plain", "199.50", None,
     {"original_price": "249.50", "now_price": "199.50", "ends": future}, pct_copy, 0),
    ("price-arabic-decimal", "١٩٩٫٥٠ ر.س", None,
     {"original_price": "٢٤٩٫٥٠ ر.س", "now_price": "١٩٩٫٥٠ ر.س", "ends": future}, pct_copy, 0),
    ("price-thousands", "1,299", None,
     {"original_price": "1,599", "now_price": "1,299", "ends": future},
     ["خصم 19% لفترة محدودة"], 0),
    ("price-decimal-mismatch", "199.50", None,
     {"original_price": "249.50", "now_price": "75.00", "ends": future},
     ["خصم 70% لفترة محدودة"], 1),
    # a price that lives only in price_note cannot be checked, so it is refused
    # with its own message instead of falling through to "not readable"
    ("price-missing-note-only", None, "199",
     {"original_price": "249", "now_price": "199", "ends": future}, pct_copy, 1, "مطلوب"),
    ("price-empty-note-only", "", "199",
     {"original_price": "249", "now_price": "199", "ends": future}, pct_copy, 1, "مطلوب"),
    ("price-prose", "حوالي 199", None,
     {"original_price": "249", "now_price": "199", "ends": future}, pct_copy, 1),
    ("price-two-amounts", "199 أو 249", None,
     {"original_price": "249", "now_price": "199", "ends": future}, pct_copy, 1),
]
for row in price_cases:
    name, price, note, offer, bullets, want = row[:6]
    must = row[6] if len(row) > 6 else None
    product = copy.deepcopy(BASE)
    if price is None:
        product.pop("price", None)
    else:
        product["price"] = price
    if note is not None:
        product["price_note"] = note
    product["bullets"] = bullets
    product["offer"] = offer
    code, _, err = run([PAGE, "--check", write(product, name)])
    ok = code == want and (must is None or must in err)
    case("%-26s rc=%d" % (name, want), ok, err.strip().splitlines()[-1][:80] if err else "")


# 7d. and the same price rules on the catalogue path
def catalog_price(name, price, offer, want, bullets=None):
    data = copy.deepcopy(CAT)
    if price is None:
        data["products"][0].pop("price", None)
    else:
        data["products"][0]["price"] = price
    data["products"][0]["bullets"] = bullets or pct_copy
    data["products"][0]["offer"] = offer
    code, out, err = run([CATALOG, write(data, name), "--out", os.path.join(WORK, name)])
    case("catalog %-16s rc=%d" % (name, want), code == want,
         (err.strip().splitlines() or [""])[-1][:80])


catalog_price("cat-price-decimal", "199.50 ر.س",
              {"original_price": "249.50 ر.س", "now_price": "199.50 ر.س", "ends": future}, 0)
catalog_price("cat-price-mismatch", "199.50",
              {"original_price": "249.50", "now_price": "75.00", "ends": future}, 1,
              bullets=["خصم 70% لفترة محدودة"])
catalog_price("cat-price-missing", None,
              {"original_price": "249", "now_price": "199", "ends": future}, 1)
catalog_price("cat-price-prose", "حوالي 199",
              {"original_price": "249", "now_price": "199", "ends": future}, 1)

# 7e. the five defects the store owner found, plus structured store policies
product = copy.deepcopy(BASE)
product["price"] = 199
code, out, err = run([PAGE, write(product, "price-as-number")])
case("numeric price reaches the page", code == 0 and "199" in out and "السعر" in out, "")

for name, phrase in (
    ("discount-invite", "لا تفوت خصم 50%"),
    ("discount-up-to", "خصم يصل إلى 70%"),
    ("discount-plural", "تخفيضات 50%"),
):
    expect(name, phrase, "error")

d = copy.deepcopy(BASE)
d["policy_facts"] = {"shipping_days": {"min": 2, "max": 4}, "return_days": 14,
                     "warranty_months": 6, "cod": True}
d["bullets"] = ["ضمان 6 أشهر"]
code, _, err = run([PAGE, "--check", write(d, "warranty-months")])
case("6 أشهر matches a 6-month policy", code == 0, err.strip().splitlines()[-1][:80] if err else "")

d = copy.deepcopy(BASE)
d["policy_facts"] = {"shipping_days": {"min": 2, "max": 4}, "return_days": 14,
                     "warranty_months": 6, "cod": True}
d["bullets"] = ["ضمان سنة"]
code, _, err = run([PAGE, "--check", write(d, "warranty-year")])
case("سنة against a 6-month policy", code == 1, "")

for name, cod, phrase, want in (
    ("cod-false-page-yes", False, "الدفع عند الاستلام متاح", 1),
    ("cod-false-page-no", False, "الدفع عند الاستلام غير متاح", 0),
    ("cod-true-page-yes", True, "الدفع عند الاستلام متاح", 0),
    ("cod-true-page-no", True, "الدفع عند الاستلام غير متاح", 1),
):
    d = copy.deepcopy(BASE)
    d["policy_facts"] = {"shipping_days": {"min": 2, "max": 4}, "return_days": 14, "cod": cod}
    d["bullets"] = [phrase]
    if not cod:
        d["before_you_order"] = []
    code, _, err = run([PAGE, "--check", write(d, name)])
    case("%-22s rc=%d" % (name, want), code == want, err.strip().splitlines()[-1][:80] if err else "")

d = copy.deepcopy(BASE)
d["policy_facts"] = {"shipping_days": {"min": 2, "max": 4}}
d["bullets"] = ["التوصيل خلال يوم واحد"]
code, _, err = run([PAGE, "--check", write(d, "speed-vs-facts")])
case("faster delivery than the fact", code == 1, "")

d = copy.deepcopy(BASE)
d["policy_facts"] = {"shipping_days": {"min": 2, "max": 4}, "free_shipping_over": 200}
d["bullets"] = ["شحن مجاني فوق 200 ريال"]
code, _, err = run([PAGE, "--check", write(d, "free-over-facts")])
case("free shipping declared as a fact", code == 0, "")

d = copy.deepcopy(BASE)
d["policy_facts"] = {"return_days": 14}
d["bullets"] = ["استرجاع 7 أيام"]
code, _, err = run([PAGE, "--check", write(d, "return-vs-facts")])
case("return window against the fact", code == 1, "")

d = copy.deepcopy(BASE)
d.pop("policy_facts", None)
d["policies"] = {"الاسترجاع": "14 يوم", "الضمان": "ضمان كامل على العبوة",
                 "الشحن": "2–4 أيام", "الدفع عند الاستلام": "متاح"}
d["bullets"] = ["ضمان 6 أشهر"]
code, _, err = run([PAGE, "--check", write(d, "legacy-no-number")])
case("legacy policy with no number is refused", code == 1 and "مفيهاش رقم" in err, "")

d = copy.deepcopy(BASE)
d.pop("policy_facts", None)
d["policies"] = {"الاسترجاع": "14 يوم", "الضمان": "6 أشهر",
                 "الشحن": "2–4 أيام", "الدفع عند الاستلام": "غير متاح"}
d["bullets"] = ["الدفع عند الاستلام متاح"]
code, _, err = run([PAGE, "--check", write(d, "legacy-cod")])
case("legacy cod contradiction", code == 1 and "غير متاح" in err, "")

d = copy.deepcopy(BASE)
d.pop("policy_facts", None)
d["policies"] = {"الاسترجاع": "14 يوم", "الضمان": "6 أشهر",
                 "الشحن": "2–4 أيام", "الدفع عند الاستلام": "حسب المدينة"}
d["bullets"] = ["الدفع عند الاستلام متاح"]
code, _, err = run([PAGE, "--check", write(d, "legacy-ambiguous")])
case("legacy ambiguous cod is refused", code == 1 and "مش واضح" in err, "")

data = copy.deepcopy(CAT)
data["products"][0]["sku"] = 12345
code, out, err = run([CATALOG, write(data, "catalog-sku-number"),
                      "--out", os.path.join(WORK, "catalog-sku-number")])
rows = list(csv.DictReader(open(
    os.path.join(WORK, "catalog-sku-number", "products_for_import.csv"), encoding="utf-8-sig")))
case("numeric sku builds and exports", code == 0 and rows[0]["sku"] == "12345", "")

for name, mutate in (
    ("catalog-name-number", lambda data: data["products"][0].__setitem__("name", 123)),
    ("catalog-price-dict", lambda data: data["products"][0].__setitem__("price", {})),
    ("catalog-bullets-ints", lambda data: data["products"][0].__setitem__("bullets", [1, 2])),
    ("catalog-specs-list", lambda data: data["products"][0].__setitem__("specs", [1])),
    ("catalog-faq-int", lambda data: data["products"][0].__setitem__("faq", [{"q": 1, "a": 2}])),
    ("catalog-store-name-int", lambda data: data["store"].__setitem__("name", 5)),
):
    data = copy.deepcopy(CAT)
    mutate(data)
    code, out, err = run([CATALOG, write(data, name), "--out", os.path.join(WORK, name)])
    case("%-24s no crash" % name, "Traceback" not in err and code in (1, 2),
         err.strip().splitlines()[-1][:80] if err else "")

# 8. the Arabic percent sign reads like the Latin one, in both orders
for index, phrase in enumerate(["خصم ٧٠٪", "٧٠٪ خصم", "70% خصم"]):
    expect("percent-%02d" % index, phrase, "error")

# 9. a malformed keyword is a readable input error, never a traceback
product = copy.deepcopy(BASE)
product["seo"]["keywords"] = ["عطر عود", 123]
code, _, err = run([PAGE, "--check", write(product, "kw-number")])
case("keywords with a number", code == 2 and "Traceback" not in err and "كلمة البحث" in err,
     err.strip().splitlines()[-1][:90] if err else "")
product = copy.deepcopy(BASE)
product["seo"]["keywords"] = "عطر عود"
code, _, err = run([PAGE, "--check", write(product, "kw-string")])
case("keywords as one string", code == 2 and "Traceback" not in err, "")

# 10. the CSV is safe to open and clean to paste
def catalog_with(mutate, name, out):
    data = copy.deepcopy(CAT)
    mutate(data)
    return run([CATALOG, write(data, name), "--out", out])


def formula(data):
    data["products"][0]["name"] = "=1+1"


out = os.path.join(WORK, "csv-formula")
code, stdout, err = catalog_with(formula, "csv-formula", out)
case("csv refuses a formula cell", code == 1 and not os.path.exists(
    os.path.join(out, "products_for_import.csv")), "")

out = os.path.join(WORK, "csv-clean")
code, stdout, err = catalog_with(lambda data: None, "csv-clean", out)
rows = list(csv.DictReader(open(os.path.join(out, "products_for_import.csv"), encoding="utf-8")))
dirty = [(key, value[:30]) for row in rows for key, value in row.items()
         if value and ("<br>" in value or "**" in value or "#" in value or "|" in value)]
case("csv description has no markdown", not dirty, dirty[:2])
case("csv keeps one row per product", len(rows) == len(CAT["products"]), len(rows))
case("csv price column is a number", all(row["price"].strip().isdigit() for row in rows), "")

# 11. a failed build never leaves yesterday's export behind
out = os.path.join(WORK, "csv-stale")
catalog_with(lambda data: None, "stale-ok", out)
fresh = os.path.exists(os.path.join(out, "products_for_import.csv"))
catalog_with(formula, "stale-bad", out)
left = os.path.exists(os.path.join(out, "products_for_import.csv"))
case("stale csv is removed", fresh and not left, (fresh, left))

# 12. the same input builds the same bytes
first = run([CATALOG, os.path.join(ROOT, "examples", "catalog.json"), "--out", os.path.join(WORK, "det1")])
second = run([CATALOG, os.path.join(ROOT, "examples", "catalog.json"), "--out", os.path.join(WORK, "det2")])
same = True
for name in ("products_for_import.csv", "listings.md", "preview.html"):
    a = open(os.path.join(WORK, "det1", name), "rb").read()
    b = open(os.path.join(WORK, "det2", name), "rb").read()
    same = same and a == b
case("builds are deterministic", same, "")

# 13. the price reaches the page with its currency
code, out, err = run([PAGE, os.path.join(ROOT, "examples", "perfume-product.json")])
case("price carries a currency", "**السعر:**" in out and "ر.س" in out, "")

# 14. random damage never crashes the script
random.seed(11)
values = [None, 0, "", [], {}, ["x"], {"a": 1}, True, 1.5, "نص طويل " * 40, 7]
bad = []
for index in range(60):
    product = copy.deepcopy(BASE)
    key = random.choice(list(product.keys()))
    product[key] = random.choice(values)
    code, _, err = run([PAGE, "--check", write(product, "fuzz-%02d" % index)])
    if code not in (0, 1, 2) or "Traceback" in err:
        bad.append((index, key, code))
case("fuzz: 60 damaged files, no crash", not bad, bad[:3])


# 15. regressions found in review of v0.12
def variant(name, want, bullet=None, facts=None, edit=None, only_facts=False):
    product = copy.deepcopy(BASE)
    if facts is not None:
        product["policy_facts"] = facts if only_facts else dict(product["policy_facts"], **facts)
    if bullet is not None:
        product["bullets"] = [bullet]
    if edit:
        edit(product)
    code, _, err = run([PAGE, "--check", write(product, name)])
    bad = [line for line in err.splitlines() if line.startswith(("خطأ", "Trace"))]
    case("v12 %-28s rc=%d" % (name, want), code == want, bad[:1])


def bare(product):
    """A page whose only policy mentions are the ones the case adds."""
    product.pop("policies", None)
    product["before_you_order"] = []
    product["short_description"] = "عود كمبودي بلمسة عنبر، تركيز Extrait، حجم 50 مل، مناسب للمساء والمناسبات."
    product["faq"] = [{"q": "هل هو أصلي؟", "a": "نعم ومعه فاتورة."}] * 4
    product["specs"] = {"الحجم": "50 مل", "التركيز": "Extrait", "العائلة": "خشبي"}
    product["seo"].update(meta="عطر عود كمبودي بتركيز Extrait", title="عطر عود كمبودي")


def cod_unavailable(product):
    product["before_you_order"] = []
    product["policies"].pop("الدفع عند الاستلام")


variant("empty-facts-warranty", 1, "عليه ضمان من المتجر", {}, bare, True)
variant("empty-facts-shipping", 1, "الشحن لكل المدن", {}, bare, True)
variant("delivery-hour", 1, "التوصيل خلال ساعة")
variant("delivery-same-day", 1, "التوصيل في نفس اليوم")
variant("delivery-1-day-digit", 1, "التوصيل خلال 1 يوم")
variant("delivery-range-too-fast", 1, "التوصيل من 1 إلى 3 أيام")
variant("delivery-range-ok", 0, "التوصيل من 2 إلى 4 أيام")
variant("warranty-year-12", 0, "ضمان سنة", {"warranty_months": 12})
variant("warranty-two-years-24", 0, "ضمان سنتين", {"warranty_months": 24})
variant("warranty-lifetime", 1, "ضمان مدى الحياة", {"warranty_months": 6})
variant("warranty-none", 1, "عليه ضمان من المتجر", {"warranty_months": 0})
variant("yufar-not-discount", 0, "الغطاء يوفر إغلاق 100%")
variant("cod-false-example", 1, None, {"cod": False})
variant("cod-false-bare-mention", 1, "الدفع: مدى والدفع عند الاستلام", {"cod": False})
variant("cod-false-not-available", 0, "الدفع عند الاستلام غير متوفر", {"cod": False}, cod_unavailable)
variant("free-over-unstated", 1, "شحن مجاني لكل الطلبات", {"free_shipping_over": 300})
variant("free-over-stated", 0, "شحن مجاني للطلبات فوق 300 ريال", {"free_shipping_over": 300})
variant("free-none", 1, "شحن مجاني لكل الطلبات", {"free_shipping_over": None})
variant("free-negated-in-text", 1, "شحن مجاني لكل الطلبات", None,
        lambda p: p["policies"].update({"الشحن": "من 2 إلى 4 أيام، لا يوجد شحن مجاني"}))
for label, phrase in [("discount-upto", "خصومات حتى 60%"), ("discount-half", "بنص السعر"),
                      ("discount-save", "وفر 100 ريال"), ("unrivalled", "بدون منازع الأفضل في السعودية"),
                      ("physio-shield", "علاج طبيعي يشفي الصداع")]:
    variant(label, 1, phrase)
variant("authentic-by-accident", 1, "أصلي 100%", None,
        lambda p: p["policies"].update({"الاسترجاع": "14 يوم بحالته الأصلية"}))
variant("comma-decimal-price", 0, None, None, lambda p: p.update(price="199,50"))

# 16. catalogue outputs
data = copy.deepcopy(CAT)
data["products"][0]["price"] = "١٩٩ ر.س"
out = os.path.join(WORK, "v12-price")
run([CATALOG, write(data, "v12-price"), "--out", out])
preview = open(os.path.join(out, "preview.html"), encoding="utf-8").read()
rows = list(csv.DictReader(open(os.path.join(out, "products_for_import.csv"), encoding="utf-8-sig")))
case("preview shows one currency", "ر.س ر.س" not in preview, "")
case("csv price is a plain number", rows[0]["price"] == "199", rows[0]["price"])

data = copy.deepcopy(CAT)
data["products"][0]["bullets"] = ["عايز عطر؟ تبي عود؟"]
code, stdout, err = run([CATALOG, write(data, "v12-dialect"), "--out", os.path.join(WORK, "v12-dialect")])
case("catalogue warns on mixed dialect", "لهجة مختلطة" in err, err[-80:])

data = copy.deepcopy(CAT)
data["products"][0]["bullets"] = ["يعالج الصداع"]
out = os.path.join(WORK, "v12-draft")
run([CATALOG, write(data, "v12-draft"), "--out", out])
case("draft preview says so", "مسودة" in open(os.path.join(out, "preview.html"), encoding="utf-8").read(), "")

product = copy.deepcopy(BASE)
product["bullets"] = ["الثبات من 8-10 ساعات"]
code, out_text, err = run([PAGE, write(product, "v12-range")])
case("range keeps one 'من'", "من من" not in out_text, "")

# 17. found by writing real Egyptian copy
for label, phrase in [("eg-return-tergao", "ترجعه خلال 60 يوم"), ("eg-return-negaao", "نرجعهولك لو طلبت خلال 30 يوم"),
                      ("eg-return-badel", "بدّله خلال 30 يوم")]:
    variant(label, 1, phrase)
variant("eg-return-right-window", 0, "ترجعه خلال 14 يوم")
variant("eg-melts-back-is-not-return", 0, "العسل الجامد يرجع سايل في المية الدافية")
variant("eg-free-over-in-answer", 0, "مجاني للطلبات فوق 1000 جنيه", {"free_shipping_over": 1000})

variant("eg-return-imperative", 1, "رجّعه خلال 60 يوم")

# 18. found by reading the built pages
data = copy.deepcopy(CAT)
data["products"][0].update(result_line="جملة النتيجة التجريبية", price="850", offer={
    "original_price": "1000", "now_price": "850", "ends": "2027-01-15"})
out = os.path.join(WORK, "v12-visible")
run([CATALOG, write(data, "v12-visible"), "--out", out])
for output in ("preview.html", "products_for_import.DRAFT.csv", "products_for_import.csv",
               os.path.join("pages", data["products"][0]["sku"] + ".md")):
    path = os.path.join(out, output)
    if not os.path.exists(path):
        continue
    body = open(path, encoding="utf-8-sig").read()
    case("result line reaches %s" % output[:24], "جملة النتيجة التجريبية" in body, "")
preview = open(os.path.join(out, "preview.html"), encoding="utf-8").read()
case("offer shows the old price", "بدل 1000" in preview, "")
case("offer shows its end date", "15/1/2027" in preview, "")

# 19. the authenticity question depends on the product
def asks_for_authenticity(label, want, name, flag=None):
    product = copy.deepcopy(BASE)
    bare(product)
    product["name"] = name
    if flag is not None:
        product["authenticity_question"] = flag
    product["faq"] = [{"q": "الشحن بياخد قد إيه؟", "a": "حسب المدينة."}] * 4
    _, _, err = run([PAGE, "--check", write(product, label)])
    case("authenticity %s" % label, ("اعتراض: الأصلي" in err) == want, "")


asks_for_authenticity("perfume", True, "عطر عود 50 مل")
asks_for_authenticity("speaker", True, "سماعة بلوتوث 20 وات")
asks_for_authenticity("bedsheet", False, "طقم ملاية سرير قطن 160 سم")
asks_for_authenticity("kids-clothes", False, "ترينج أطفال من 3 لـ8 سنين")
asks_for_authenticity("flag-on", True, "طقم ملاية سرير", True)
asks_for_authenticity("flag-off", False, "عطر عود 50 مل", False)

# 20. Egyptian words that are not Gulf words
for label, phrase, mixed in [("tban", "مش هتلف، وأوضتك تبان مترتبة", False),
                             ("byewsal", "مش محتاج تنزل، بيوصلك لحد البيت", False),
                             ("real-mix", "عايز عطر؟ تبي عود؟", True),
                             ("gulf-yewsal", "عايز عطر؟ يوصلك الحين", True)]:
    product = copy.deepcopy(BASE)
    product["bullets"] = [phrase]
    _, _, err = run([PAGE, "--check", write(product, "dialect-" + label)])
    case("dialect %s" % label, ("لهجة مختلطة" in err) == mixed, "")

# 21. a number written inside the copy is checked against the store file.
#     A page that says "السعر 99 ريال" while the price field says 199 passes the
#     cart 199, so the sentence is promising a price the customer never pays.
def price_in_copy(label, bullet, want, price=None, facts=None, offer=None):
    product = copy.deepcopy(BASE)
    product["bullets"] = [bullet]
    if price is not None:
        product["price"] = price
    if facts:
        product["policy_facts"] = dict(product.get("policy_facts") or {}, **facts)
    if offer:
        product["offer"] = offer
    code, _, err = run([PAGE, "--check", write(product, "copy-" + label)])
    case("copy price %-18s rc=%d" % (label, want), code == want,
         (err.strip().splitlines() or [""])[-1][:80])
    return err


price_in_copy("mismatch", "السعر 99 ريال بس", 1)
price_in_copy("match", "السعر 199 ريال بس", 0)
price_in_copy("keyword-only", "السعر: 99", 1)
price_in_copy("thousands-match", "السعر 1,299 ريال بس", 0, price="1,299")
price_in_copy("arabic-digits", "السعر ١٩٩ ريال بس", 0, price="١٩٩ ر.س")
price_in_copy("old-price-in-offer", "كان بـ249 ريال قبل العرض", 0,
              offer={"original_price": "249", "now_price": "199", "ends": future})
err = price_in_copy("free-ship-limit", "الشحن مجاني فوق 1000 ريال", 1,
                    facts={"free_shipping_over": 200})
case("copy price free-ship limit is not read as a price",
     "سعر مكتوب في النص" not in err, err.strip()[:80])

# 21b. the two policy windows the same rule covers: shipping speed and returns
def window_in_copy(label, bullet, want):
    product = copy.deepcopy(BASE)
    product["bullets"] = [bullet]
    code, _, err = run([PAGE, "--check", write(product, "win-" + label)])
    case("copy window %-16s rc=%d" % (label, want), code == want,
         (err.strip().splitlines() or [""])[-1][:80])


window_in_copy("ship-faster", "يوصل في 1 إلى 2 يوم", 1)
window_in_copy("ship-inside", "يوصل في 3 إلى 4 أيام", 0)
window_in_copy("return-longer", "ترجعه خلال 30 يوم", 1)
window_in_copy("return-same", "ترجعه خلال 14 يوم", 0)

# 21c. the catalogue path checks the same numbers
def catalog_copy(label, bullet, want):
    data = copy.deepcopy(CAT)
    data["products"][0]["price"] = "199"
    data["products"][0]["bullets"] = [bullet]
    code, _, err = run([CATALOG, write(data, "cat-" + label), "--out", os.path.join(WORK, "cat-" + label)])
    case("catalog copy %-13s rc=%d" % (label, want), code == want,
         (err.strip().splitlines() or [""])[-1][:80])


catalog_copy("price-mismatch", "السعر 99 ريال بس", 1)
catalog_copy("price-match", "السعر 199 ريال بس", 0)

# 21d. money that is not the product price warns; wrong prices still block
for label, phrase in [("from-price", "يبدأ من 99 ريال"), ("after-discount", "السعر بعد الخصم 99 ريال"),
                      ("riyal-sign", "99 \ufdfc فقط"), ("dollar-first", "فقط $99"),
                      ("after-free-ship", "الشحن مجاني والسعر 99 ريال")]:
    code, _, err = run([PAGE, "--check", write(dict(copy.deepcopy(BASE), bullets=[phrase]), "blk-" + label)])
    case("copy price blocks %s" % label, "سعر مكتوب في النص" in err, err.strip()[-80:])
for label, phrase in [("ship-fee", "الشحن 25 ريال لكل الطلبات"), ("gift", "هدية بقيمة 50 ريال"),
                      ("bundle", "اطلب حبتين بـ 350 ريال"), ("range", "الأسعار من 150 إلى 250 ريال"),
                      ("per-day", "أقل من 1 ريال لليوم")]:
    code, _, err = run([PAGE, "--check", write(dict(copy.deepcopy(BASE), bullets=[phrase]), "wrn-" + label)])
    case("copy money warns %s" % label,
         "مالوش حقل" in err and "سعر مكتوب في النص" not in err, err.strip()[-80:])

# 21e. promises found by a trial run: each one used to pass clean
for label, phrase, want in [
        ("tomorrow", "يوصلك بكرة", "أسرع من المعلن"),
        ("abroad", "نشحن لمصر والأردن", "مش مذكور في سياسة الشحن"),
        ("opened", "استرجاع خلال 14 يوم حتى لو فتحت العبوة", "بتلغي شرط الاسترجاع"),
        ("licence", "مرخص من هيئة الغذاء والدواء", "مرخص"),
        ("hours", "يثبت 72 ساعة على الثوب", "من غير مصدر"),
        ("comma-dialect", "تبي، عايز", "لهجة مختلطة")]:
    code, out, err = run([PAGE, "--check", write(dict(copy.deepcopy(BASE), bullets=[phrase]), "trial-" + label)])
    case("trial claim caught: %s" % label, want in out + err, (out + err).strip()[-90:])

# report
failed = [name for name, ok, _ in results if not ok]
for name, ok, detail in results:
    if not ok:
        print("FAIL %s :: %s" % (name, detail))
print("%d/%d cases passed" % (len(results) - len(failed), len(results)))
if failed:
    print("failing cases: " + ", ".join(failed))
shutil.rmtree(WORK, ignore_errors=True)
sys.exit(1 if failed else 0)
