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
    r"ضمان\s*(?:سنة|سنتين|مدى\s*الحياة|كامل|شامل)", r"ضمان\s*\d+\s*(?:سنة|شهر|يوم)",
    r"أصلي\s*(?:100|١٠٠)|(?:100|١٠٠)\s*%\s*أصلي",
]
FREE_RE = re.compile("|".join(FREE_PATTERNS))

# medical and superiority claims, matched on word stems so a paraphrase
# ("يعالج", "الشفاء", "معالجة") cannot slip past an exact-phrase list
CLAIM_RE = re.compile(
    r"يعالج|عالج|علاج|يشفي|شفاء|الشفاء|مضمون|الأفضل\s+(?:في|بال)|أرخص\s*سعر|أفضل\s*سعر|رقم\s*واحد"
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
    if meta and not (120 <= len(meta) <= 160):
        warnings.append(f"وصف ميتا {len(meta)} حرفاً — الأفضل 150–160")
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


def _negated(value, start, window=22):
    """True when the claim is negated just before it ("لا يعالج", "الشحن غير مجاني")."""
    head = value[max(0, start - window):start]
    return any(n in head for n in NEGATIONS)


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
    if "name" in data and data["name"] is not None and not isinstance(data["name"], str):
        problems.append("«name» لازم يكون نص")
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


def check_claims(data):
    errors = []
    blob = json.dumps(data, ensure_ascii=False)
    for phrase in BANNED:
        start = blob.find(phrase)
        while start != -1:
            if not (_negated(blob, start) or _in_question(blob, start)):
                errors.append(f"ادعاء يحتاج مصدراً أو حذفاً: «{phrase}»")
                break
            start = blob.find(phrase, start + 1)
    for m in CLAIM_RE.finditer(blob):
        if _negated(blob, m.start()) or _in_question(blob, m.start()):
            continue
        phrase = m.group(0)
        if any(phrase in b for b in BANNED):
            continue
        errors.append(f"ادعاء طبي أو تمييز بلا دليل: «{phrase}» — احذفه أو حوّله لوصف للمنتج")
    return errors, []


def check_policies(data):
    """A shipping, return, warranty or cash-on-delivery promise is a store fact.

    It is allowed only when the product file declares it under "policies", which
    is copied from the store profile. Otherwise the page is promising something
    nobody wrote down.
    """
    errors, warnings = [], []
    blob = all_text(data)
    declared = data.get("policies") or {}
    if not isinstance(declared, dict):
        declared = {}
    for topic, words in POLICY_TOPICS.items():
        mentioned = any(w in blob for w in words)
        if mentioned and topic not in declared:
            errors.append(
                f"الصفحة توعد بسياسة «{topic}» وهي غير معلنة في policies — "
                f"أضفها من ملف المتجر أو احذف الوعد"
            )
    norm = _norm(blob if isinstance(blob, str) else " ".join(str(v) for v in blob))
    declared_norm = _norm(" ".join(f"{k} {v}" for k, v in declared.items()))
    for phrase in FREE_CLAIMS:
        if phrase in norm and phrase not in declared_norm:
            warnings.append(f"«{phrase}» وعد مجاني — لازم يكون مكتوباً في سياسة المتجر حرفياً")
    sentences = re.split(r"[.!؟\n•\-–]", blob if isinstance(blob, str) else " ".join(map(str, blob)))
    for topic in ("الاسترجاع", "الضمان"):
        if topic not in declared:
            continue
        declared_days = {int(n) for n in re.findall(r"\d+", str(declared[topic]))}
        if not declared_days:
            continue
        for sent in sentences:
            if not re.search(r"استرجاع|إرجاع|استبدال|ضمان", sent):
                continue
            for n in sorted({int(x) for x in re.findall(r"(\d+)\s*(?:يوم|أيام)", sent)}):
                if n not in declared_days:
                    errors.append(
                        f"مدة «{topic}» في الصفحة ({n} يوم) مش زي المعلن في policies "
                        f"({'، '.join(str(d) for d in sorted(declared_days))} يوم)"
                    )
    for m in FREE_RE.finditer(norm):
        if _negated(norm, m.start()):
            continue
        phrase = m.group(0).strip()
        if phrase and phrase in declared_norm:
            continue
        errors.append(
            f"وعد مجاني أو «على حساب المتجر»: «{phrase}» — مش معلن حرفياً في policies. "
            f"اكتبه من ملف المتجر أو احذف الوعد"
        )
    return errors, warnings


EGYPT = ["عايز", "عاوز", "خد ", "هيوصلك", "بتاع", "كمان", "خليك", "إيه", "ازاي", "مش "]
GULF = ["تبي", "تبا", "وش ", "الحين", "يوصلك", "خله", "خلّه", "ابيه", "شنو", "تقدر"]


def _norm(value):
    v = re.sub(r"[\u064B-\u065F\u0670]", "", value or "")
    v = re.sub(r"[^\w\s\u0600-\u06FF]", " ", v)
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
            if len(t) < 2:
                continue
            for other_label, other_item, other_t in seen:
                if not other_t:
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

    for sentence in re.split(r"[.!؟\n]+", all_text(data)):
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
        out.append(f"- كلمات البحث: {', '.join(seo.get('keywords') or [])}")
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
