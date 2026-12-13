# Store Copy Engine — Arabic / محرّك محتوى المتجر

A drop-in skill pack for Arabic e-commerce stores on Salla, Zid and Shopify. It writes and checks
the four pieces of content a store pays someone for every week: product pages, ad copy, WhatsApp
replies, and the seasonal campaign calendar.

It is not a prompt list. It is a working folder: one skill file, four workflows, three reference
files, one worked example, and a script that validates a product page against the field limits
before you publish it.

---

## The problem it solves

An Arabic store owner writes the same four things over and over, badly, at 1 a.m.:

- A product page that says "جودة عالية وسعر مناسب" and nothing a buyer can decide on.
- Ad copy that gets rejected by Meta, or that promises a result the store cannot back.
- WhatsApp replies written in a different tone every time, with the return policy guessed.
- A Ramadan or White Friday plan that starts two weeks late.

The cost is not the writing. The cost is the page that does not convert, the ad account that gets
restricted, and the customer who leaves because nobody answered the "كم يوم الشحن؟" question
straight.

This pack turns that into a repeatable job: fill a store profile once, then ask for the piece you
need. Every output is structured for the platform's actual fields, in the store's own dialect, with
the claims limited to what the store can prove.

---

## What is inside

| File | What it does |
| --- | --- |
| `SKILL.md` | The skill itself. Reads the task, picks the workflow, enforces the voice and the quality gates. |
| `references/store-profile.md` | One page the owner fills once: store, market, dialect, policies, proof. Every output is built from it. |
| `references/gulf-arabic.md` | Voice rules: Gulf vs Egyptian vs neutral, banned phrases, numbers, currency, how to write a claim without inventing one. |
| `references/platform-specs.md` | Field-by-field limits and structures for Salla, Zid, Shopify, Meta, Snap, TikTok and WhatsApp, plus the policy checks that get ads rejected. |
| `workflows/product-page.md` | Builds a full product page: title, subtitle, bullets, specs table, FAQ that answers objections, SEO fields, image alt text. |
| `workflows/ad-copy.md` | Builds a test set of ads per platform: hooks, primary text, headline, CTA, plus a compliance pass. |
| `workflows/whatsapp-replies.md` | Builds a reply library for the eight messages stores actually get, with escalation rules. |
| `workflows/campaign-calendar.md` | Builds a four-week campaign plan for Ramadan, Eid, White Friday, National Day, with a daily content slot per channel. |
| `examples/before-after.md` | One real worked example, start to finish, with the before text and the after text side by side. |
| `examples/catalog.json` | A two-product catalogue file to run the batch builder on. |
| `references/headline-formulas.md` | Twelve headline shapes for store copy, with a store example for each, and the rule that kills any title the page cannot back up. |
| `references/review-rubric.md` | The eight-axis review: audience, idea, promise, proof, headline, structure, CTA, ethics, with a severity ladder and an edit rule. |
| `scripts/build_product_page.py` | Takes a product JSON and outputs the Salla/Zid-ready fields, refusing to emit a page with missing specs, broken limits, or banned claims. |
| `scripts/build_catalog.py` | Builds a whole catalogue in one run: a page per product, a CSV data sheet to paste into the Salla or Zid import template, a review document with character counts and missing facts, and a right-to-left preview page. |
| `tests/test_pack.py` | The pack's own regression suite: the claim bands, the offer rules, the CSV export, the examples and 60 damaged input files. No packages, no network. |
| `INSTALL.md` | How to load it in Claude Code, on claude.ai, and what breaks on the API. |
| `LICENSE.md` | Plain-language terms: use it in your store and in client work, do not resell the pack itself. |

---

## What is different from the free skills and the $7 listings

Most Arabic product-copy skills in the market today do one of two things: a writing framework with
no platform fields, or a single-page generator that stops at the description. The paid ones on the
marketplaces sit between $7 and $12 and mostly give you a page plus SEO tags.

This pack is built for the work a store actually has every week:

- **Fields, not prose.** The output lands in the fields Salla and Zid ask for, with their limits, not
  in one long paragraph.
- **A whole catalogue, not one product.** One command builds every page, an import sheet, a review
  document and a preview you can look at before publishing.
- **It refuses.** The script fails on a missing spec, a broken character limit, a duplicate title,
  an undeclared policy promise, a discount with no declared offer, or a claim from its checked list.
  It is a checklist, not a proofreader: a claim worded outside the list can still pass, so the writer
  still reviews every claim against the store profile before publishing.
- **Ads, WhatsApp and the season plan** are in the same pack, from the same store profile. In the
  examples we compared while building it, none of them covered all four.
- **Dialect is a rule, not a setting.** Gulf, Egyptian or plain MSA, one per deliverable, with the
  phrases that make Arabic read like machine translation listed and banned.

## Before / after

**Before** (a real pattern, not a straw man):

> عطر رجالي فاخر بثبات عالي ورائحة مميزة تدوم طويلاً. مناسب لجميع المناسبات. متوفر الآن بخصم
> خاص لفترة محدودة. اطلب الآن!

Nothing here answers a buyer's question. Which notes? How long does it last on skin? Is it original?
Does it ship to Jeddah and in how many days? Can I pay cash on delivery? The only urgency is
"لفترة محدودة", which every store writes, so it reads as noise.

**After** (generated by `workflows/product-page.md`, then checked by the script):

> **عطر عود كمبودي — 50 مل**
>
> عود كمبودي بلمسة عنبر، ثبات 8–10 ساعات على البشرة، ويومين على الثوب. تركيز Extrait، مناسب
> للمساء والمناسبات.
>
> - عائلة العطر: خشبي شرقي (عود، عنبر، مسك أبيض)
> - الثبات: 8–10 ساعات على البشرة، ويومين على الثوب
> - التركيز: Extrait de Parfum، 50 مل
> - الأنسب لـ: المساء، المناسبات، الشتاء
> - البخّاخ: 0.1 مل لكل بخّة، نحو 600 بخّة في العبوة
>
> **قبل ما تطلب:**
> - أصلي 100% ومعه ضمان استرجاع 14 يوم حسب سياسة المتجر.
> - الشحن داخل السعودية 2–4 أيام عمل، والخليج 5–8 أيام.
> - الدفع عند الاستلام متاح، والدفع الإلكتروني مدى وتابي وتمارا.
>
> **أسئلة يسألها العملاء:**
> **هل هو أصلي؟** نعم، ويصلك معه فاتورة ضريبية وضمان استرجاع.
> **كم يجلس على الثوب؟** يومين، وقد يزيد في الجو البارد.
> **هل يناسب النهار؟** العود ثقيل للنهار في الصيف، والأفضل للمساء.
>
> حقول SEO: عنوان 58 حرفاً، وصف ميتا 152 حرفاً، وكلمات البحث كما يكتبها العميل لا كما تكتبها
> الشركة.

Same product, same store. The second version answers the four questions that decide the sale, and
every claim in it came from the store profile, not from imagination.

---

## How to use it

1. Open `references/store-profile.md`, fill it once, save it next to the pack. Ten minutes.
2. Install the folder (see `INSTALL.md`).
3. Ask for the piece you need in your own words: "صفحة منتج للعطر الجديد" or "نصوص إعلانات سناب
   لحملة العطور".
4. The skill asks only for what the profile does not already hold, then writes the piece.
5. Run the QC block at the end of every output before you publish. For product pages, also run
   `scripts/build_product_page.py` to catch field-length and missing-spec problems.

```bash
python3 scripts/build_product_page.py examples/perfume-product.json
```

6. For a catalogue, run the batch builder and open the preview before publishing anything:

```bash
python3 scripts/build_catalog.py examples/catalog.json --out build
open build/preview.html
```

7. Before you trust an edited script, run the pack's own tests. They are the claims this page makes,
   checked:

```bash
python3 tests/test_pack.py
```

It prints `N/N cases passed` and exits 0 when the pack still behaves as documented. A failure names
the case, so you know whether it is the claim bands, the offer rules, the CSV export or the examples
that changed.

---

## What it will not do

- It will not invent a price, a discount, a warranty, a delivery time, a certification or a
  "معتمد من وزارة الصحة" line. If the profile does not hold it, the output leaves a visible
  `[أكمل]` marker instead.
- It will not write an ad that promises income, a medical outcome, or a result the store cannot
  prove. Those are the lines that get accounts restricted.
- It will not translate English copy word for word. Arabic store copy is written, not translated.
- It will not let a page promise a policy the store has not declared. Free shipping, a return window
  or a warranty is a store fact: the product file has to carry it under `policy_facts` as numbers
  (shipping days, return days, warranty months, cash on delivery true or false), or under `policies`
  as text it can read a number from, or the build fails. A page that says «الدفع عند الاستلام متاح»
  when the store set `cod: false` does not build. A discount needs the same treatment: an `offer` with a before
  price, an after price and an end date, or the page does not build.
- It will not replace the owner's judgement on a claim. Strong words in an ordinary sentence are
  printed as warnings to read, not blocks to obey, and a claim worded outside the checked list can
  still pass. The list is a floor, not a ceiling.

---

## محرّك محتوى المتجر — بالعربي

حزمة سكيلز جاهزة لمتاجر سلة وزد وشوبيفاي. تكتب وتراجع أربعة أشياء يدفع المتجر مقابلها كل أسبوع:
صفحة المنتج، ونصوص الإعلانات، وردود الواتساب، وخطة المواسم.

**المشكلة:** صاحب المتجر يكتب نفس الأربعة أشياء كل أسبوع، متأخراً وعلى عجل: صفحة منتج ما فيها
معلومة واحدة تساعد العميل يقرر، وإعلان يترفض أو يوعد بشيء المتجر ما يقدر يثبته، وردود واتساب كل
مرة بنبرة مختلفة وسياسة الاسترجاع مخمّنة، وخطة رمضان تبدأ بعد ما يبدأ الموسم.

**الحل:** تعبّي ملف المتجر مرة واحدة، بعدها تطلب القطعة اللي تحتاجها. كل مخرج يطلع منظّم على حقول
المنصة نفسها، بلهجة المتجر، وبحدود ما يقدر المتجر يثبته فقط.

**اللي داخل الحزمة:**

- `SKILL.md` — السكيل نفسه: يقرأ الطلب، يختار مسار العمل، ويفرض النبرة وفحوص الجودة.
- `references/store-profile.md` — صفحة واحدة تعبّيها مرة: المتجر، السوق، اللهجة، السياسات، الأدلة.
- `references/gulf-arabic.md` — قواعد النبرة: خليجي أو مصري أو فصحى مبسّطة، والكلمات الممنوعة،
  والأرقام والعملة، وكيف تكتب ادعاء بدون ما تخترع رقم.
- `references/platform-specs.md` — حدود الحقول في سلة وزد وشوبيفاي وميتا وسناب وتيك توك وواتساب،
  وفحوص السياسات اللي تسبب رفض الإعلانات.
- `workflows/` — أربعة مسارات: صفحة منتج، إعلانات، ردود واتساب، تقويم حملة موسمية.
- `examples/before-after.md` — مثال كامل من الأول للآخر: النص قبل وبعد.
- `scripts/build_product_page.py` — يأخذ ملف المنتج ويطلع حقول سلة/زد جاهزة، ويرفض يطلع صفحة
  ناقصة المواصفات أو متجاوزة الحدود أو فيها ادعاء ممنوع.
- `scripts/build_catalog.py` — يبني كتالوج كامل بأمر واحد: صفحة لكل منتج، وملف CSV بيفضى في قالب الاستيراد بتاع سلة أو زد،
  وتقرير مراجعة بعدد الحروف والحقائق الناقصة، ومعاينة HTML بالعربي تشوفها قبل النشر.
- `references/headline-formulas.md` — اثنتا عشرة صيغة عنوان، ولكل واحدة مثال من متجر.
- `references/review-rubric.md` — تقرير التقييم بثمانية محاور وسلم خطورة وقاعدة تحرير.

**طريقة الاستخدام:** عبّي ملف المتجر، ثبّت المجلد، اطلب القطعة اللي تحتاجها بكلماتك، راجع فحص
الجودة في آخر كل مخرج قبل النشر.

**اللي ما تعمله الحزمة:** ما تخترع سعر ولا خصم ولا ضمان ولا مدة شحن، وما تكتب إعلان يوعد بدخل أو
نتيجة طبية، وما تترجم النص الإنجليزي حرفياً — النص العربي يُكتب ما يُترجم.
