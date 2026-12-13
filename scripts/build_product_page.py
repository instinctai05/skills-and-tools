#!/usr/bin/env python3
"""Build a Salla/Zid-ready product page from a JSON file, and refuse bad ones.

Usage:
    python3 build_product_page.py product.json            # print the page
    python3 build_product_page.py product.json --check    # checks only
    python3 build_product_page.py product.json --json     # fields as JSON

The script is the gate, not the writer. It checks what a human forgets:
character limits, missing specs, invented claims, unanswered objections,
and policy promises the store has not declared.
Exit code 1 means do not publish.

Stdlib only. Python 3.8+.
"""
import argparse
import json
import re
import sys
from datetime import date, datetime

# --- limits (practical editor limits, see references/platform-specs.md) ---
LIMITS = {
    "name": (70, "اسم المنتج"),
    "short_description": (250, "الوصف المختصر"),
    "seo_title": (60, "عنوان SEO"),
    "meta_description": (160, "وصف ميتا"),
    "alt": (100, "نص ALT"),
    "bullet": (120, "النقطة"),
}

# claims that need a source in the profile, or must go
BANNED = [
    "مضمون", "نتائج مضمونة", "أفضل سعر", "أرخص سعر", "رقم واحد", "الأفضل في",
    "يشفي", "علاج", "بدون أعراض", "ينحّف", "تنحيف مضمون", "أرباح", "دخل مضمون",
    "طبيعي 100%", "معتمد", "فوري", "سحري", "ثوري",
    "guaranteed results", "cure", "risk-free", "no side effects", "best price",
]

# promises about the store itself: allowed only when the plan declares them
POLICY_TOPICS = {
    "الشحن": ["شحن", "توصيل", "يوصل"],
    "الاسترجاع": ["استرجاع", "إرجاع", "استبدال"],
    "الضمان": ["ضمان"],
    "الدفع عند الاستلام": ["الدفع عند الاستلام", "دفع عند الاستلام"],
}
FREE_CLAIMS = ["شحن مجاني", "توصيل مجاني", "مجاناً", "ضمان سنة", "ضمان مدى الحياة"]

MARK = "[أكمل"

# promises of "free" or "on us" shipping/returns: allowed only when the store
# profile declares the same words, because it is the store's money
FREE_PATTERNS = [
    r"شحن\s*مجان", r"توصيل\s*مجان", r"استرجاع\s*مجان", r"إرجاع\s*مجان",
    r"ضمان\s*مجان", r"شحن\s*ببلاش", r"توصيل\s*ببلاش", r"ببلاش",
    r"مجان(?:ي|ى|ًا|اً|ا)", r"الشحن\s*علينا", r"التوصيل\s*علينا",
    r"على\s*حساب(?:نا|ه|ها|المتجر)", r"free\s+shipping",
    r"ما\s*عليك\s*(?:أي\s*)?(?:تكلفة|مبلغ|شي)", r"بدون\s*تكلفة", r"بلا\s*تكلفة",
    r"تكلفة\s*الشحن\s*علينا", r"الشحن\s*مجاناً",
    r"ضمان\s*(?:سنة|سنوات|سنتين|مدى\s*الحياة|كامل|شامل)",
    r"ضمان\s*\d+\s*(?:سنة|سنوات|شهر|شهور|أشهر|يوم|أيام)",
    r"ضمان\s*(?:سنتين|سنتان|ثلاث|أربع|خمس|ست|سبع|ثمان|تسع|عشر)\s*"
    r"(?:سنوات|سنة|أشهر|شهور|شهر|أيام|يوم)",
]

# a same-hour or same-day delivery promise is a shipping policy, not copy
FAST_RE = re.compile(
    r"(?:توصيل|شحن|يوصل|التوصيل)[^،.]{0,14}?"
    r"(?:نفس\s*اليوم|ساعة|ساعتين|يوم\s*واحد|يومين|24\s*ساعة|٢٤\s*ساعة)"
)
# the same speed written in the store policy is what makes the promise true
TIME_TOKENS = ("نفس اليوم", "ساعة", "ساعتين", "يوم واحد", "يومين", "24 ساعة")

# an authenticity claim is a content claim, not a free promise: it needs the
# store to declare where the goods come from
AUTH_RE = re.compile(
    r"أصلي\s*(?:100|١٠٠)"
    r"|(?:100|١٠٠)\s*%\s*أصلي"
    r"|(?:أصلي|أصلية)[^.،]{0,15}(?:مئة|مية|١٠٠)\s*(?:بالمئة|بالميه|في\s*المية|%)"
)
FREE_RE = re.compile("|".join(FREE_PATTERNS))

# medical and superiority claims, matched on word stems so a paraphrase
# ("يعالج", "الشفاء", "معالجة") cannot slip past an exact-phrase list
CLAIM_RE = re.compile(
    r"يعالج|عالج|علاج|يشفي|شفاء|الشفاء|مضمون|الأفضل\s+(?:في|بال)|أفضل\s+(?:عطر|منتج|متجر|في|بال)"
    r"|أرخص\s*سعر|أفضل\s*سعر|رقم\s*واحد|حب\s*الشباب|تخسيس|إنقاص\s*الوزن|ينقص\s*وزن"
    r"|يخفض\s*(?:السكر|الضغط)|السكري"
    r"|ما\s*في\s*مثله|ما\s*له\s*مثيل|لا\s*مثيل|بلا\s*منافس"
)
# words that look like "لا" but invite the reader instead of denying a claim
INVITATIONS = ("تفوت", "يفوتك", "يفوت", "تنسى", "تنساش", "تضيع")
# a superiority phrase is a claim, never a negation ("ما في مثله يشفي" is a promise)
SUPERIORITY = ("ما في مثله", "ما له مثيل", "لا مثيل", "بلا منافس")
# legitimate uses of a banned stem, where the word is not a health claim
EXEMPT = ("العلاج الطبيعي", "علاج طبيعي", "العلاج الفيزيائي", "جلسات علاج")

# Words that mean a cure in one sentence and something ordinary in the next:
# "يقضي على ريحة العرق" is copy, "يقضي على حب الشباب" is a medical claim. The
# word list cannot tell them apart, so the sentence around it decides: a health
# condition nearby keeps it an error, anything else is a warning for the owner.
HEALTH_WORDS = (
    "حب الشباب", "الصداع", "صداع", "التهاب", "التهابات", "قشرة", "تجاعيد", "ألم",
    "آلام", "بكتيريا", "فطريات", "جراثيم", "حبوب", "أمراض", "مرض", "أعراض",
    "السكري", "سكر", "ضغط", "دهون", "وزن", "تساقط", "هالات", "تصبغات", "كلف",
    "نمش", "إسهال", "إمساك", "قولون", "أنيميا", "كوليسترول", "خصوبة", "بروستاتا",
)
CURE_VERB_RE = re.compile(r"يقضي\s*على|القضاء\s*على|تخلص|التخلص|يخلص|يزيل|إزالة|تزيل")
LASTING_RE = re.compile(r"نهائي(?:ا|اً|ًا)?")
BEFORE_AFTER_RE = re.compile(r"قبل\s*وبعد")
EVIDENCE_WORDS = ("صور", "نتائج", "نتيجة", "الفرق", "التحول", "تغيير", "بشكل واضح")

# A superlative, a customer count or a "confirmed result" is a claim the owner
# has to back with something. It is a warning, not a block: the words are too
# common to refuse a page over.
SOFT_RE = re.compile(
    r"(?:نتيجة|نتائج|ربح|ربحك|دخل)\s*(?:أكيد|أكيدة|مؤكد|مؤكدة)"
    r"|الأول\s*(?:في|بال|بـ)\s*\S+"
    r"|الأولى\s*(?:في|بال|بـ)\s*\S+"
    r"|الأكثر\s*مبيع(?:اً|ا)?"
    r"|أكثر\s*من\s*\d+\s*(?:عميل|عميلة|مشتري|طلب|تقييم)"
)
NEGATIONS = ["لا ", "لا‌", "ليس", "ليست", "غير ", "بدون", "ما ", "مش ", "لم ", "لن ", "دون "]
LRM = "\u200e"
RANGE = re.compile(r"(?<!\d)(\d{1,3})\s*[–—-]\s*(\d{1,3})(?!\d)")


def bidi(value):
    """Rewrite digit ranges as 'من 8 إلى 10'.

    In right-to-left Arabic, a Western-digit range like 8–10 renders as one
    left-to-right run, so the reader meets the 10 first and reads the range
    backwards. LRM marks do not fix reading order. Words do, on every platform,
    including a Salla field that strips formatting. Dates and IDs are left alone.
    """
    if not isinstance(value, str):
        return value
    value = re.sub("[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]", "", value)
    out = []
    i = 0
    for m in RANGE.finditer(value):
        start, end = m.span()
        before = value[start - 1] if start else ""
        after = value[end] if end < len(value) else ""
        if (before and before in "-/.") or (after and after in "-/."):
            continue
        out.append(value[i:start])
        out.append(f"من {m.group(1)} إلى {m.group(2)}")
        i = end
    out.append(value[i:])
    return "".join(out)


def text(value):
    return (value or "").strip() if isinstance(value, str) else ""


def as_text(value):
    """Copy fields are strings, but a price or a stock count is often a number.

    "price": 199 is valid JSON and a perfectly clear price. Dropping it because
    it is not a string made the price disappear from the page.
    """
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, bool) or value is None:
        return ""
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return ("%g" % value)
    return ""


def all_text(data):
    parts = []
    for key in ("name", "short_description", "result_line", "price_note"):
        parts.append(text(data.get(key)))
    parts += [text(b) for b in (data.get("bullets") or [])]
    parts += [text(b) for b in (data.get("before_you_order") or [])]
    for q in data.get("faq") or []:
        if isinstance(q, dict):
            parts.append(text(q.get("q")))
            parts.append(text(q.get("a")))
    for v in (data.get("specs") or {}).values():
        parts.append(text(str(v)))
    seo = data.get("seo") or {}
    if isinstance(seo, dict):
        parts.append(text(seo.get("title")))
        parts.append(text(seo.get("meta")))
        parts.append(text(seo.get("alt")))
        parts.append(" ".join(str(w) for w in (seo.get("keywords") or [])))
    return " ".join(parts)


def check_limits(data):
    errors, warnings = [], []
    for key, (limit, label) in LIMITS.items():
        if key == "bullet":
            for i, b in enumerate(data.get("bullets") or [], 1):
                if len(text(b)) > limit:
                    warnings.append(f"{label} {i} أطول من {limit} حرفاً ({len(text(b))})")
            continue
        value = text(data.get(key))
        if not value:
            errors.append(f"{label} فاضي ({key})")
        elif len(value) > limit:
            errors.append(f"{label} أطول من {limit} حرفاً ({len(value)})")
    short = text(data.get("short_description"))
    if short and len(short) < 40:
        errors.append(f"الوصف المختصر {len(short)} حرفاً فقط — لا يقول شيئاً. الأفضل 150–250")
    elif short and len(short) < 120:
        warnings.append(f"الوصف المختصر قصير ({len(short)} حرفاً) — الأفضل 150–250")
    meta = text(data.get("meta_description"))
    if meta and not (140 <= len(meta) <= 160):
        warnings.append(
            f"وصف ميتا {len(meta)} حرفاً — الأفضل من 150 إلى 160، والفحص بيقبل من 140"
        )
    return errors, warnings


def check_specs(data):
    errors, warnings = [], []
    specs = data.get("specs") or {}
    if not isinstance(specs, dict) or len(specs) < 3:
        errors.append("جدول المواصفات أقل من 3 صفوف")
    else:
        for k, v in specs.items():
            if not text(str(v)) or text(str(v)) in {"-", "—", "لا يوجد"}:
                errors.append(f"مواصفة بلا قيمة: {k}")
    if not data.get("price") and not text(data.get("price_note")):
        warnings.append("لا سعر ولا ملاحظة سعر — اترك [أكمل] ظاهراً في الصفحة")
    return errors, warnings


def check_faq(data):
    errors, warnings = [], []
    faq = data.get("faq") or []
    if len(faq) < 4:
        errors.append(f"الأسئلة الشائعة {len(faq)} فقط — المطلوب 4 تجيب الاعتراضات")
    joined = " ".join(
        (text(q.get("q")) + " " + text(q.get("a"))) for q in faq if isinstance(q, dict)
    )
    joined += " " + " ".join(text(b) for b in (data.get("before_you_order") or []))
    joined += " " + " ".join(text(b) for b in (data.get("bullets") or []))
    objections = {
        "الأصلي": ["أصلي", "أصالة", "original"],
        "الشحن": ["شحن", "توصيل", "يوصل", "shipping"],
        "الاسترجاع": ["استرجاع", "إرجاع", "استبدال", "return"],
        "الدفع": ["دفع", "الدفع عند الاستلام", "تابي", "تمارا", "payment"],
    }
    for label, words in objections.items():
        if not any(w in joined for w in words):
            warnings.append(f"ما فيه سؤال يعالج اعتراض: {label}")
    return errors, warnings


def _negated(value, start, window=14):
    """True only when a negation cue sits immediately before the claim.

    A wide window used to swallow real promises ("ما في مثله يشفي"), so the cue
    must be the closest thing before the claim, and superiority phrases are
    excluded from counting as negation.
    """
    head = value[max(0, start - window):start]
    if any(phrase in head for phrase in SUPERIORITY):
        return False
    found = re.search(r"(?:^|\s)(?:لا|ليس|ليست|غير|بدون|دون|لم|لن|ما)\s+(\S{0,8})\s*$", head)
    if not found:
        return False
    # "لا تفوت خصم 50%" invites the reader to the discount; it negates nothing
    if any(invite in found.group(1) for invite in INVITATIONS):
        return False
    return True


def _exempt(value, start, span):
    """A banned stem used in a legitimate phrase (physiotherapy, not a cure claim)."""
    around = value[max(0, start - 25):start + span + 25]
    return any(phrase in around for phrase in EXEMPT)


def _in_question(value, start):
    """A claim inside a question is an objection the page is answering, not a promise.

    "هل يعالج الأمراض؟" followed by a refusal is the correct way to handle a bad
    request, so it must not be blocked as if the page claimed a cure.
    """
    seg_start = max(
        value.rfind("\n", 0, start), value.rfind(".", 0, start),
        value.rfind("؟", 0, start), value.rfind("!", 0, start),
        value.rfind("،", 0, start),
    ) + 1
    ends = [i for i in (value.find("؟", start), value.find(".", start),
                        value.find("\n", start), value.find("!", start)) if i != -1]
    seg_end = min(ends) if ends else len(value)
    seg = value[seg_start:seg_end + 1].strip()
    if seg.endswith("؟"):
        return True
    return bool(re.match(r"^(هل|كيف|متى|ليش|ليه|وش|إيش|أي)\b", seg))


def validate_shape(data):
    """Wrong JSON shapes are an input error, not a copy problem. Catch them clearly."""
    problems = []
    for key, typ in (("bullets", list), ("faq", list), ("before_you_order", list),
                     ("specs", dict), ("policies", dict), ("seo", dict)):
        if key in data and data[key] is not None and not isinstance(data[key], typ):
            problems.append(
                f"«{key}» لازم يكون {typ.__name__} — الموجود {type(data[key]).__name__}"
            )
    # copy fields are text; a price or a stock count is often a number, and a
    # number there is clear, not a mistake
    for key in ("name", "short_description", "result_line", "price_note"):
        if key not in data or data[key] is None:
            continue
        if not isinstance(data[key], str):
            problems.append(f"«{key}» لازم يكون نص — الموجود {type(data[key]).__name__}")
    for key in ("sku", "price", "stock", "currency"):
        if key not in data or data[key] is None:
            continue
        value = data[key]
        if isinstance(value, str):
            continue
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            continue
        problems.append(
            f"«{key}» لازم يكون نص أو رقم — الموجود {type(value).__name__}"
        )
    bullets = data.get("bullets")
    if isinstance(bullets, list):
        for i, b in enumerate(bullets, 1):
            if not isinstance(b, str):
                problems.append(f"النقطة {i} لازم تكون نص")
    faq = data.get("faq")
    if isinstance(faq, list):
        for i, q in enumerate(faq, 1):
            if not isinstance(q, dict):
                problems.append(f"السؤال {i} لازم يكون كائن فيه q و a")
    before = data.get("before_you_order")
    if isinstance(before, list):
        for i, item in enumerate(before, 1):
            if not isinstance(item, str):
                problems.append(f"سطر «قبل ما تطلب» {i} لازم يكون نص")
    specs = data.get("specs")
    if isinstance(specs, dict):
        for key, value in specs.items():
            if not isinstance(key, str):
                problems.append(f"اسم المواصفة «{key}» لازم يكون نص")
            if not isinstance(value, (str, int, float)) or isinstance(value, bool):
                problems.append(f"قيمة المواصفة «{key}» لازم تكون نص أو رقم")
    faq = data.get("faq")
    if isinstance(faq, list):
        for i, item in enumerate(faq, 1):
            if isinstance(item, dict):
                for part in ("q", "a"):
                    if not isinstance(item.get(part, ""), str):
                        problems.append(f"السؤال {i}: «{part}» لازم يكون نص")
    policies = data.get("policies")
    if isinstance(policies, dict):
        for key, value in policies.items():
            if not isinstance(value, (str, int, float)) or isinstance(value, bool):
                problems.append(f"سياسة «{key}» لازم تكون نص أو رقم")
    offer = data.get("offer")
    if offer is not None and not isinstance(offer, dict):
        problems.append("«offer» لازم يكون كائن فيه original_price و now_price و ends")
    seo = data.get("seo")
    if isinstance(seo, dict):
        for key in ("title", "meta", "alt"):
            value = seo.get(key)
            if value is not None and not isinstance(value, str):
                problems.append(f"«seo.{key}» لازم يكون نص — الموجود {type(value).__name__}")
        keywords = seo.get("keywords")
        if keywords is not None:
            if not isinstance(keywords, list):
                problems.append("«seo.keywords» لازم تكون لستة نصوص، زي [\"عطر عود\", \"عود كمبودي\"]")
            else:
                for i, word in enumerate(keywords, 1):
                    if not isinstance(word, str):
                        problems.append(f"كلمة البحث {i} لازم تكون نص، والموجود {type(word).__name__}")
    return problems


def load_json(path):
    """Return (data, error). A broken file gets a readable Arabic message, never a traceback."""
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh), None
    except FileNotFoundError:
        return None, f"الملف غير موجود: {path}"
    except UnicodeDecodeError:
        return None, "الملف مش بترميز UTF-8. احفظه UTF-8 وجرب تاني."
    except json.JSONDecodeError as exc:
        return None, f"الملف مش JSON صحيح: سطر {exc.lineno}، عمود {exc.colno} — {exc.msg}"


# a discount or a countdown needs a declared offer; a plain percentage
# ("أصلي 100%") is a product claim, not a price
OFFER_RE = re.compile(
    r"خصم\s*\d+|تخفيض(?:ات|ات)?\s*\d+|وفر\s*\d+\s*%|\d+\s*%\s*(?:خصم|تخفيض|off)"
    r"|(?:خصم|تخفيض|توفير|وفر|عرض)[^.،]{0,18}?\d+\s*%"
    r"|باقي\s*\d+\s*(?:قطع|حبة|قطعة)|آخر\s*\d+\s*(?:قطع|حبة|قطعة)"
    r"|لفترة\s*محدودة|عرض\s*محدود|الكمية\s*محدودة", re.I)


def _fields(obj, skip=("policies",)):
    """Every string the buyer will read, one field at a time.

    Checking the whole JSON in one blob made a question mark in the FAQ turn a
    claim in the bullet list into a question. Each field is its own context.
    """
    out = []
    if isinstance(obj, dict):
        for key, value in obj.items():
            if key in skip:
                continue
            out.extend(_fields(value, skip))
    elif isinstance(obj, list):
        for value in obj:
            out.extend(_fields(value, skip))
    elif isinstance(obj, str):
        out.append(obj)
    return out


OFFER_FIELDS = ("original_price", "now_price", "ends")
DATE_FORMATS = ("%Y-%m-%d", "%Y/%m/%d", "%d-%m-%Y", "%d/%m/%Y")


# currency words that may sit before or after an amount
CURRENCY_WORDS = (
    "ر.س", "ريال", "رس", "﷼", "SAR", "AED", "درهم", "د.إ", "EGP", "ج.م",
    "KWD", "د.ك", "QAR", "ر.ق", "USD", "$",
)


def _money(value):
    """One amount, or None. A price field holds a number and a currency, not prose.

    "199.50 ر.س" is a price: the currency token is removed first, so its dot
    cannot swallow the decimal point. "199 أو 249" and "حوالي 199" are not a
    price, and this returns None for them instead of guessing which number was
    meant. Guessing here is how a discount gets checked against the wrong figure.
    """
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    raw = str(value or "").strip()
    if not raw:
        return None
    raw = raw.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
    raw = raw.replace("٫", ".").replace("٬", "").replace(",", "")
    for token in CURRENCY_WORDS:
        raw = raw.replace(token, " ")
    raw = raw.strip()
    if not re.fullmatch(r"\d+(?:\.\d+)?", raw):
        return None
    return float(raw)


def _parse_date(value):
    """One date helper: a real calendar date, or None."""
    text_value = str(value or "").strip()[:10]
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text_value, fmt).date()
        except ValueError:
            continue
    return None


def _offer_problems(offer, shown_price=None):
    """An offer is a promise with numbers in it, so every number is checked.

    Five things have to hold, and each one is a way a buyer gets misled: the
    three fields exist, the dates are real, the offer has not expired, the sale
    price is below the original, and the sale price is the price the page
    actually shows. The last two are the ones a copywriter never notices: the
    page says "خصم 70%" and the customer pays full price.
    """
    problems = []
    for key in OFFER_FIELDS:
        value = offer.get(key)
        if value is None or not str(value).strip():
            problems.append(f"«{key}» ناقص")
    for key in ("original_price", "now_price"):
        value = offer.get(key)
        if value is not None and str(value).strip() and _money(value) is None:
            problems.append(f"«{key}» مش رقم")
    ends = offer.get("ends")
    if ends:
        parsed = _parse_date(ends)
        if parsed is None:
            problems.append("تاريخ النهاية مش تاريخ مقروء (2026-12-31)")
        elif parsed < date.today():
            problems.append(f"تاريخ نهاية العرض فات ({parsed.isoformat()}) — العرض مش قائم")
    original = _money(offer.get("original_price"))
    now = _money(offer.get("now_price"))
    if original is not None and now is not None and now >= original:
        problems.append("«now_price» لازم يكون أقل من «original_price»")
    elif now is not None:
        # an offer needs the price the buyer will actually pay, written as a
        # number. A price that lives only in price_note cannot be checked, and
        # an unreadable price would silently skip the comparison.
        shown = _money(shown_price)
        if not str(shown_price or "").strip():
            problems.append(
                "«price» مطلوب مع أي عرض — السعر في price_note مش سعر يمكن فحصه"
            )
        elif shown is None:
            problems.append(
                f"«price» مش رقم مقروء ({str(shown_price).strip()[:20]}) — "
                f"اكتب رقم واحد، زي 199 أو 199.50، من غير كلام حواليه"
            )
        elif abs(shown - now) > 0.009:
            problems.append(
                f"«now_price» ({now:g}) مش مطابق لسعر المنتج المعروض ({shown:g}) — "
                f"العميل هيشوف خصم ويدفع السعر الكامل"
            )
    return problems


def _discount_matches(offer, pct):
    original = _money(offer.get("original_price"))
    now = _money(offer.get("now_price"))
    if not original or now is None or original <= 0:
        return True
    expected = (original - now) / original * 100
    return abs(expected - pct) <= 1.0


def _near(value, match, words, span=30):
    window = value[max(0, match.start() - span):match.end() + span]
    return any(word in window for word in words)


def _pct(value, match):
    """The percentage that goes with this discount, read from the words around it.

    "خصم 70%" and "70% خصم" are the same offer, and the match stops at the number,
    so the sign is looked up in a small window instead of the match alone.
    """
    window = value[max(0, match.start() - 6):match.end() + 6]
    found = re.search(r"(\d+)\s*%", window)
    return int(found.group(1)) if found else None


def check_claims(data):
    """Errors stop publication. Warnings are the owner's call.

    A word list cannot tell "يقضي على ريحة العرق" from "يقضي على حب الشباب".
    The sentence decides: a health condition nearby keeps it an error, anything
    else becomes a warning the owner reads before publishing. Blocking every
    strong phrase taught the writer to rewrite honest copy, which is worse than
    a warning nobody had to obey.
    """
    errors, warnings, seen = [], [], set()

    def add(message, band=None):
        if message in seen:
            return
        seen.add(message)
        (band if band is not None else errors).append(message)

    offer = data.get("offer") if isinstance(data.get("offer"), dict) else {}
    offer_problems = _offer_problems(offer, data.get("price")) if offer else []
    if offer_problems:
        add("مشكلة في العرض المعلن: " + "، ".join(offer_problems) + " — صحّحه أو احذف offer")

    for field in _fields(data):
        norm = _norm(field)
        if not norm:
            continue
        for phrase in BANNED:
            start = norm.find(phrase)
            while start != -1:
                if not (_negated(norm, start) or _in_question(norm, start)
                        or _exempt(norm, start, len(phrase))):
                    add(f"ادعاء يحتاج مصدراً أو حذفاً: «{phrase}»")
                    break
                start = norm.find(phrase, start + 1)
        for m in CLAIM_RE.finditer(norm):
            if _negated(norm, m.start()) or _in_question(norm, m.start()) \
                    or _exempt(norm, m.start(), len(m.group(0))):
                continue
            phrase = m.group(0)
            if any(phrase in b for b in BANNED):
                continue
            add(f"ادعاء طبي أو تمييز بلا دليل: «{phrase}» — احذفه أو حوّله لوصف للمنتج")
        for m in CURE_VERB_RE.finditer(norm):
            if _negated(norm, m.start()) or _in_question(norm, m.start()):
                continue
            if _near(norm, m, HEALTH_WORDS):
                add(f"ادعاء طبي بلا دليل: «{m.group(0)}» على حالة صحية — احذفه أو حوّله لوصف")
            else:
                add(f"صيغة قوية «{m.group(0)}» — لو المقصود مرض أو عرض فهي ادعاء طبي، ولو ريحة أو أثر عادي فسيبة وصف",
                    warnings)
        for m in LASTING_RE.finditer(norm):
            if _near(norm, m, HEALTH_WORDS + ("شفاء", "علاج", "أعراض")):
                add("ادعاء طبي بلا دليل: «نهائي» — احذفه أو حوّله لوصف")
            else:
                add("«نهائياً» كلمة قوية — لو على مرض أو عرض فهي ادعاء طبي، غير كده سيبة وصف", warnings)
        for m in BEFORE_AFTER_RE.finditer(norm):
            if _near(norm, m, EVIDENCE_WORDS):
                add("«قبل وبعد» كدليل نتيجة ادعاء بلا مصدر — احذفه أو حوّله لخطوات استخدام")
            else:
                add("«قبل وبعد» — لو المقصود صور أو نتائج فهي ادعاء، ولو خطوات استخدام فمفيش مشكلة", warnings)
        for m in SOFT_RE.finditer(norm):
            add(f"ادعاء تفوق أو أرقام «{m.group(0).strip()}» — محتاج مصدر، أو سيبه كتحذير لمراجعتك", warnings)
        for m in OFFER_RE.finditer(norm):
            if _negated(norm, m.start()) or _in_question(norm, m.start()):
                continue
            if not offer:
                add(f"خصم أو استعجال «{m.group(0).strip()}» من غير عرض معلن — "
                    f"أضف سعر قبل وسعر بعد وتاريخ نهاية في offer أو احذفه")
                break
            if offer_problems:
                break
            pct = _pct(norm, m)
            if pct is not None and not _discount_matches(offer, pct):
                add(f"النسبة «{pct}%» مش مطابقة للسعرين في offer — صحّح الرقم أو السعرين")
                break
            break
    return errors, warnings


UNIT_DAYS = {
    "يوم": 1, "أيام": 1, "أسبوع": 7, "أسابيع": 7, "شهر": 30, "أشهر": 30,
    "شهور": 30, "سنة": 365, "سنوات": 365, "عام": 365, "أعوام": 365,
}
WORD_NUMBERS = {
    "واحد": 1, "واحدة": 1, "اثنين": 2, "اثنتين": 2, "ثلاث": 3, "ثلاثة": 3,
    "أربع": 4, "أربعة": 4, "خمس": 5, "خمسة": 5, "ست": 6, "ستة": 6,
    "سبع": 7, "سبعة": 7, "ثمان": 8, "ثمانية": 8, "تسع": 9, "تسعة": 9,
    "عشر": 10, "عشرة": 10,
}
DUAL_DAYS = {"أسبوعين": 14, "شهرين": 60, "سنتين": 730, "عامين": 730}


def _durations(sentence):
    """Read a window in days, with its multiplier.

    "6 أشهر" is 180 days, not 30: reading the unit and dropping the number made a
    page that matched its own policy look like a contradiction.
    """
    text_value = sentence or ""
    days = set()
    for m in re.finditer(
        r"(\d+)\s*(يوم|أيام|أسبوع|أسابيع|شهر|أشهر|شهور|سنة|سنوات|عام|أعوام)", text_value
    ):
        days.add(int(m.group(1)) * UNIT_DAYS[m.group(2)])
    for m in re.finditer(
        r"(واحد|واحدة|اثنين|اثنتين|ثلاث|ثلاثة|أربع|أربعة|خمس|خمسة|ست|ستة|"
        r"سبع|سبعة|ثمان|ثمانية|تسع|تسعة|عشر|عشرة)\s*"
        r"(يوم|أيام|أسبوع|أسابيع|شهر|أشهر|شهور|سنة|سنوات|عام|أعوام)", text_value
    ):
        days.add(WORD_NUMBERS[m.group(1)] * UNIT_DAYS[m.group(2)])
    for word, value in DUAL_DAYS.items():
        if word in text_value:
            days.add(value)
    # a bare unit ("ضمان سنة") counts as one unit, but only when no number is
    # already in front of it: "14 يوم" is 14 days, not 14 and 1
    for m in re.finditer(
        r"(?<![\u0600-\u06FF])(يوم|أسبوع|شهر|سنة|عام)(?=$|[\s،.])", text_value
    ):
        before = text_value[max(0, m.start() - 4):m.start()]
        if re.search(r"\d\s*$", before) or re.search(
            r"(واحد|واحدة|اثنين|اثنتين|ثلاث|ثلاثة|أربع|أربعة|خمس|خمسة|ست|ستة|"
            r"سبع|سبعة|ثمان|ثمانية|تسع|تسعة|عشر|عشرة)\s*$", before
        ):
            continue
        days.add(UNIT_DAYS[m.group(1)])
    return days


POLICY_FACT_KEYS = ("shipping_days", "return_days", "warranty_months", "cod",
                    "free_shipping_over")
COD_YES_RE = re.compile(r"الدفع\s*عند\s*الاستلام[^.،]{0,14}?(?:متاح|متوفر|موجود)")
COD_NO_RE = re.compile(
    r"الدفع\s*عند\s*الاستلام[^.،]{0,14}?(?:غير\s*متاح|مش\s*متاح|مش\s*موجود|موقوف)"
)


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _policy_facts(data):
    """Structured store facts: numbers instead of prose the checker has to guess."""
    raw = data.get("policy_facts")
    if raw is None:
        return None, []
    if not isinstance(raw, dict):
        return None, ["«policy_facts» لازم يكون كائن JSON فيه أرقام السياسات"]
    facts, problems = {}, []
    shipping = raw.get("shipping_days")
    if shipping is not None:
        if isinstance(shipping, dict):
            low = shipping.get("min")
            high = shipping.get("max", low)
            if not _is_number(low) or not _is_number(high):
                problems.append("«policy_facts.shipping_days» لازم يكون رقم أو {min, max}")
            elif low > high:
                problems.append("«policy_facts.shipping_days»: min أكبر من max")
            else:
                facts["shipping_min"] = int(low)
                facts["shipping_max"] = int(high)
        elif _is_number(shipping):
            facts["shipping_min"] = facts["shipping_max"] = int(shipping)
        else:
            problems.append("«policy_facts.shipping_days» لازم يكون رقم أو {min, max}")
    for key in ("return_days", "warranty_months"):
        value = raw.get(key)
        if value is None:
            continue
        if not _is_number(value) or value < 0:
            problems.append(f"«policy_facts.{key}» لازم يكون رقم موجب")
        else:
            facts[key] = int(value)
    cod = raw.get("cod")
    if cod is not None:
        if not isinstance(cod, bool):
            problems.append("«policy_facts.cod» لازم يكون true أو false")
        else:
            facts["cod"] = cod
    free_over = raw.get("free_shipping_over")
    if free_over is not None:
        if _money(free_over) is None:
            problems.append("«policy_facts.free_shipping_over» لازم يكون رقم")
        else:
            facts["free_shipping_over"] = _money(free_over)
    return facts, problems


def _fact_covers(phrase, facts):
    """True when policy_facts already declares what this phrase promises."""
    if not facts:
        return False
    if "ضمان" in phrase and "warranty_months" in facts:
        return True
    if ("شحن" in phrase or "توصيل" in phrase) and "free_shipping_over" in facts:
        return True
    return False


def _topic_days(norm, pattern, skip_after=()):
    """Durations written next to a topic word in the page copy.

    "ضمان استرجاع 14 يوم" is a return window, not a 14-day warranty: the word
    after the topic decides which fact it belongs to.
    """
    found = set()
    for hit in re.finditer(pattern, norm):
        tail = norm[hit.end():hit.end() + 25]
        if skip_after and re.match(r"\s*(?:%s)" % "|".join(skip_after), tail):
            continue
        found |= _durations(re.split(r"[،.؛!؟]", tail)[0])
    return found


def check_policies(data):
    """A shipping, return, warranty or cash-on-delivery promise is a store fact.

    With `policy_facts` the facts are numbers and a page that disagrees is an
    error. Without it the script reads the free text, and when that text holds no
    number for a claim the page is making, the page is refused instead of quietly
    treated as verified.
    """
    errors, warnings = [], []
    blob = all_text(data)
    norm = _norm(blob if isinstance(blob, str) else " ".join(str(v) for v in blob))
    declared = data.get("policies") if isinstance(data.get("policies"), dict) else {}
    facts, fact_problems = _policy_facts(data)
    errors += fact_problems

    for key, value in declared.items():
        if not str(value).strip():
            errors.append(f"سياسة «{key}» فاضية — عبّئها من ملف المتجر أو احذفها")
    for topic, words in POLICY_TOPICS.items():
        if any(w in blob for w in words) and topic not in declared and facts is None:
            errors.append(
                f"الصفحة توعد بسياسة «{topic}» وهي غير معلنة في policies — "
                f"أضفها من ملف المتجر أو احذف الوعد"
            )
    declared_norm = _norm(" ".join(f"{k} {v}" for k, v in declared.items()))

    # cash on delivery: the page and the store have to agree
    # "غير متاح" contains "متاح": the negative form is read first, so a store
    # that does not offer cash on delivery is never read as offering it
    claims_no = COD_NO_RE.search(norm)
    claims_yes = None if claims_no else COD_YES_RE.search(norm)
    if claims_yes or claims_no:
        if facts is not None and "cod" in facts:
            if claims_yes and not facts["cod"]:
                errors.append(
                    "الصفحة بتقول الدفع عند الاستلام متاح، وpolicy_facts.cod = false — "
                    "الصفحة بتوعد بحاجة المتجر مانعها"
                )
            if claims_no and facts["cod"]:
                errors.append(
                    "الصفحة بتقول الدفع عند الاستلام غير متاح، وpolicy_facts.cod = true — "
                    "بتخسر عميل كان متاح له الدفع"
                )
        else:
            cod_policy = _norm(str(declared.get("الدفع عند الاستلام", "")))
            policy_says_no = bool(re.search(r"غير\s*متاح|مش\s*متاح|مش\s*موجود|موقوف", cod_policy))
            policy_says_yes = bool(re.search(r"متاح|متوفر|موجود", cod_policy))
            if not policy_says_no and not policy_says_yes:
                errors.append(
                    "الصفحة بتتكلم عن الدفع عند الاستلام والسياسة مكتوبة كلام مش واضح — "
                    "حدّدها في policy_facts.cod (true أو false)"
                )
            elif claims_yes and policy_says_no:
                errors.append(
                    "الصفحة بتقول الدفع عند الاستلام متاح، والسياسة بتقول غير متاح — "
                    "صحّح الصفحة أو الحقيقة"
                )
            elif claims_no and policy_says_yes and not policy_says_no:
                errors.append(
                    "الصفحة بتقول الدفع عند الاستلام غير متاح، والسياسة بتقول متاح — "
                    "صحّح الصفحة أو الحقيقة"
                )

    # return and warranty windows
    for topic, pattern, fact_key, label in (
        ("الاسترجاع", r"استرجاع|إرجاع|استبدال", "return_days", "الاسترجاع"),
        ("الضمان", r"ضمان", "warranty_months", "الضمان"),
    ):
        page_days = _topic_days(
            norm, pattern, skip_after=("استرجاع", "إرجاع", "استبدال") if label == "الضمان" else ()
        )
        if not page_days:
            continue
        if facts is not None and fact_key in facts:
            expected = facts[fact_key] * (30 if fact_key == "warranty_months" else 1)
            wrong = sorted(d for d in page_days if d != expected)
            if wrong:
                errors.append(
                    f"مدة «{label}» في الصفحة ({wrong[0]} يوم) مش زي policy_facts "
                    f"({expected} يوم)"
                )
            continue
        policy_days = _durations(str(declared.get(topic, "")))
        if not policy_days:
            errors.append(
                f"الصفحة بتذكر مدة «{label}» والسياسة مفيهاش رقم — "
                f"حدّدها في policy_facts.{fact_key} أو اكتب المدة في policies"
            )
            continue
        wrong = sorted(d for d in page_days if d not in policy_days)
        if wrong:
            errors.append(
                f"مدة «{label}» في الصفحة ({wrong[0]} يوم) مش زي المعلن في policies "
                f"({'، '.join(str(d) for d in sorted(policy_days))} يوم)"
            )

    # a delivery speed is a shipping fact
    for m in FAST_RE.finditer(norm):
        if _negated(norm, m.start()):
            continue
        promised = _durations(m.group(0))
        if facts is not None and "shipping_min" in facts:
            if promised and min(promised) < facts["shipping_min"]:
                errors.append(
                    f"وعد توصيل «{m.group(0).strip()}» أسرع من policy_facts.shipping_days "
                    f"(أقل مدة {facts['shipping_min']} يوم)"
                )
            break
        declared_ship = _durations(str(declared.get("الشحن", "")))
        if not declared_ship:
            errors.append(
                f"وعد بوقت توصيل «{m.group(0).strip()}» وسياسة الشحن مفيهاش أرقام — "
                f"حدّد shipping_days في policy_facts"
            )
            break
        if promised and min(promised) < min(declared_ship):
            errors.append(
                f"وعد توصيل «{m.group(0).strip()}» أسرع من المعلن في policies "
                f"(أقل مدة {min(declared_ship)} يوم)"
            )
        break

    # free shipping and free returns need a declared fact
    for phrase in FREE_CLAIMS:
        at = norm.find(phrase)
        if at == -1 or _negated(norm, at):
            continue
        if phrase in declared_norm:
            continue
        if _fact_covers(phrase, facts):
            continue
        errors.append(
            f"«{phrase}» وعد مجاني — لازم يكون مكتوباً في سياسة المتجر، "
            f"أو free_shipping_over في policy_facts لو الشحن مجاني فوق مبلغ"
        )
    for m in AUTH_RE.finditer(norm):
        if _negated(norm, m.start()) or "أصال" in declared_norm or "أصل" in declared_norm:
            continue
        errors.append(
            f"«{m.group(0).strip()}» ادعاء أصالة — أضف سطر «الأصالة» في policies "
            f"(المصدر والفاتورة) أو احذف الرقم"
        )
        break
    for m in FREE_RE.finditer(norm):
        if _negated(norm, m.start()):
            continue
        phrase = m.group(0).strip()
        if phrase and phrase in declared_norm:
            continue
        if _fact_covers(phrase, facts):
            continue
        errors.append(
            f"وعد مجاني أو «على حساب المتجر»: «{phrase}» — مش معلن حرفياً في policies. "
            f"اكتبه من ملف المتجر أو احذف الوعد"
        )
    return errors, warnings


EGYPT = ["عايز", "عاوز", "خد ", "هيوصلك", "بتاع", "كمان", "خليك", "إيه", "ازاي", "مش "]
GULF = ["تبي", "تبا", "وش ", "الحين", "يوصلك", "خله", "خلّه", "ابيه", "شنو"]


def _norm(value):
    """Normalize before any matching: tatweel and diacritics break a stem match,
    and Arabic-Indic digits must compare as digits."""
    v = value or ""
    v = re.sub("[\u0640]", "", v)
    v = re.sub("[\u064B-\u065F\u0670]", "", v)
    v = v.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
    v = v.translate(str.maketrans("٪", "%"))
    v = re.sub(r"[^\w\s\u0600-\u06FF%؟!.،]", " ", v)
    return " ".join(v.split()).lower()


def _tokens(value):
    return set(_norm(value).split())


def check_quality(data):
    """Repetition, mixed dialect and runaway sentences.

    Repetition is the defect a store owner notices first: the same fact in the
    bullet list, the spec table and the FAQ. This flags the overlap instead of
    letting the buyer read the page three times.
    """
    errors, warnings = [], []
    bullets = [text(b) for b in (data.get("bullets") or []) if text(b)]
    specs = [text(str(v)) for v in (data.get("specs") or {}).values() if text(str(v))]
    answers = [text(q.get("a")) for q in (data.get("faq") or []) if isinstance(q, dict)]
    body = [text(data.get("short_description")), text(data.get("result_line"))]

    name_tokens = _tokens(text(data.get("name")))
    seen = []
    for label, items in (("الوصف", body), ("النقاط", bullets), ("المواصفات", specs), ("الأسئلة", answers)):
        for item in items:
            t = _tokens(item)
            if len(t) < 3:
                continue
            for other_label, other_item, other_t in seen:
                if not other_t or len(other_t) < 3:
                    continue
                if t <= name_tokens or other_t <= name_tokens:
                    continue
                overlap = len(t & other_t) / max(1, min(len(t), len(other_t)))
                if overlap >= 0.8 and other_label != label:
                    warnings.append(
                        f"تكرار بين {other_label} و{label}: «{other_item[:45]}» ≈ «{item[:45]}»"
                    )
                    break
            seen.append((label, item, t))

    blob = " " + all_text(data) + " "
    egypt = [w for w in EGYPT if w in blob]
    gulf = [w for w in GULF if w in blob]
    if egypt and gulf:
        warnings.append(f"لهجة مختلطة: مصري ({', '.join(egypt[:3])}) وخليجي ({', '.join(gulf[:3])}) في نفس الصفحة")

    prose = " ".join([
        text(data.get("short_description")), text(data.get("result_line")),
    ] + [text(q.get("a")) for q in (data.get("faq") or []) if isinstance(q, dict)])
    for sentence in re.split(r"[.!؟\n]+", prose):
        words = sentence.split()
        if len(words) > 25:
            warnings.append(f"جملة طويلة ({len(words)} كلمة): «{sentence.strip()[:50]}…» قسّمها")
    return errors, warnings


def check_markers(data):
    """A leftover [أكمل] is a missing fact, so it blocks publication, not a note."""
    blob = json.dumps(data, ensure_ascii=False)
    n = blob.count(MARK)
    if n:
        return [f"فيه {n} موضع [أكمل] — حقائق ناقصة. عبّئها أو احذف السطر قبل النشر"]
    return []


def _price_line(data):
    """A number with no currency is not a price the buyer can act on."""
    price = as_text(data.get("price"))
    note = as_text(data.get("price_note"))
    currency = as_text(data.get("currency"))
    if price and currency and currency not in price and _money(price) is not None:
        price = f"{price} {currency}"
    return " ".join(x for x in (price, note) if x)


def render(data, draft=False):
    out = []
    if draft:
        out.append("> **مسودة — لا تنشر.** الفحص طلع أخطاء، اقرأ آخر الملف وصلّحها أولاً.")
        out.append("")
    out.append(f"# {bidi(text(data.get('name')))}")
    out.append("")
    if text(data.get("short_description")):
        out.append(bidi(text(data["short_description"])))
        out.append("")
    price = _price_line(data)
    if price:
        out.append(f"**السعر:** {bidi(price)}")
        out.append("")
    if text(data.get("result_line")):
        out.append(bidi(text(data["result_line"])))
        out.append("")
    bullets = data.get("bullets") or []
    if bullets:
        for b in bullets:
            out.append(f"- {bidi(text(b))}")
        out.append("")
    specs = data.get("specs") or {}
    if specs:
        out.append("| المواصفة | القيمة |")
        out.append("| --- | --- |")
        for k, v in specs.items():
            out.append(f"| {k} | {bidi(str(v))} |")
        out.append("")
    before = data.get("before_you_order") or []
    if before:
        out.append("**قبل ما تطلب:**")
        for b in before:
            out.append(f"- {bidi(text(b))}")
        out.append("")
    faq = data.get("faq") or []
    if faq:
        out.append("**أسئلة شائعة:**")
        out.append("")
        for q in faq:
            if isinstance(q, dict):
                out.append(f"**{bidi(text(q.get('q')))}**")
                out.append(bidi(text(q.get("a"))))
                out.append("")
    seo = data.get("seo") or {}
    if seo:
        out.append("---")
        out.append("**حقول SEO**")
        out.append(f"- عنوان الصفحة: {bidi(text(seo.get('title')))}")
        out.append(f"- وصف ميتا: {bidi(text(seo.get('meta')))}")
        out.append(f"- كلمات البحث: {', '.join(str(w) for w in (seo.get('keywords') or []))}")
        out.append(f"- ALT الصورة الرئيسية: {bidi(text(seo.get('alt')))}")
    return "\n".join(out).rstrip() + "\n"


def main():
    ap = argparse.ArgumentParser(description="Build and check an Arabic product page.")
    ap.add_argument("path", help="path to product JSON")
    ap.add_argument("--check", action="store_true", help="run checks only")
    ap.add_argument("--json", action="store_true", help="print fields as JSON")
    args = ap.parse_args()

    data, load_error = load_json(args.path)
    if load_error:
        print(f"خطأ في الملف: {load_error}", file=sys.stderr)
        return 2
    if not isinstance(data, dict):
        print("الملف لازم يكون كائن JSON لمنتج واحد (مش لستة ولا رقم).", file=sys.stderr)
        return 2
    shape = validate_shape(data)
    if shape:
        print("الملف فيه حقول بشكل غلط:", file=sys.stderr)
        for problem in shape:
            print(f"خطأ: {problem}", file=sys.stderr)
        return 2

    if "seo" in data and isinstance(data["seo"], dict):
        data.setdefault("seo_title", data["seo"].get("title"))
        data.setdefault("meta_description", data["seo"].get("meta"))
        data.setdefault("alt", data["seo"].get("alt"))

    errors, warnings = [], []
    for fn in (check_limits, check_specs, check_faq, check_claims, check_policies, check_quality):
        e, w = fn(data)
        errors += e
        warnings += w
    markers = check_markers(data)
    errors += markers
    markers = []

    if not args.check:
        if args.json:
            print(json.dumps({"fields": data, "errors": errors, "warnings": warnings},
                             ensure_ascii=False, indent=2))
        else:
            print(render(data, draft=bool(errors)))

    if errors or warnings or markers:
        print("\n--- فحص الصفحة ---", file=sys.stderr)
        for e in errors:
            print(f"خطأ: {e}", file=sys.stderr)
        for w in warnings:
            print(f"تنبيه: {w}", file=sys.stderr)
        for m in markers:
            print(f"معلومة: {m}", file=sys.stderr)
    if errors:
        print(f"\nالنتيجة: ممنوع النشر — {len(errors)} خطأ.", file=sys.stderr)
        return 1
    print("\nالنتيجة: الصفحة جاهزة (راجع التنبيهات).", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
