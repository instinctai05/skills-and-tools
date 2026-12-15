 # محرّك محتوى المتاجر — عربي

سكيل جاهز لمتاجر سلة وزد وشوبيفاي: يكتب صفحة المنتج، ونصوص الإعلانات، وردود الواتساب، وخطة المواسم، بلهجة المتجر وعلى حقول المنصة نفسها. ومعه سكربت يرفض ينشر صفحة فيها وعد مخالف لسياسة الشحن أو الاسترجاع أو الدفع اللي المتجر معلنها.

مجاني. استخدمه في متجرك وفي شغل عملائك.

---

## اللي بيعمله في ثلاث سطور

1. تعبّي ملف المتجر مرة واحدة: السوق، اللهجة، مدة الشحن، سياسة الاسترجاع، طرق الدفع.
2. تطلب القطعة اللي محتاجها بكلامك: «صفحة منتج للعطر الجديد»، «إعلانات سناب للحملة»، «خطة رمضان».
3. يطلع المخرج على حقول سلة أو زد جاهزة، وكل رقم مكتوب في ملف المتجر بيوصل زي ما هو. الفحص بيقارن السعر المكتوب في النص بسعر المنتج، ونسبة الخصم بالعرض، ومدة الشحن والاسترجاع والضمان بالسياسة المعلنة. اللي مش بيتقارن: أرقام الأداء زي «ثبات 30 ساعة» أو «بطارية 2000 مللي»، دي بتعدي زي ما هي، فاقرا المخرج بعينك قبل النشر. ولو رقم ناقص يطلع مكانه `[أكمل]`، مش تخمين.

لمنتجات كتير: أمر واحد يبني كل الصفحات، وملف CSV بيدخل على قالب الاستيراد، وتقرير مراجعة بعدد الحروف، ومعاينة HTML تشوفها قبل النشر.

---

## ليه ده مختلف: بيرفض الصفحة اللي توعد بحاجة المتجر مش واعدها

أغلب أدوات الكتابة بتكتب وتخلّص. الوعد الغلط هو اللي بيكلّف المتجر: «شحن مجاني» والمتجر مش مجاني، «استرجاع 30 يوم» والسياسة 7، «الدفع عند الاستلام متاح» والمتجر قافله.

عشان كده السياسات في ملف المنتج بتتكتب أرقام، والسكربت بيقارن الصفحة بيها قبل النشر:

```json
"policy_facts": {
  "shipping_days": {"min": 2, "max": 4},
  "return_days": 14,
  "warranty_months": 6,
  "cod": true
}
```

لو الصفحة قالت إن الدفع عند الاستلام متاح والمتجر قال `cod: false`، السكربت مش بينشر، وبيقف بسطر واحد يقول المشكلة:

> **النتيجة: ممنوع النشر — خطأ واحد.**
> الصفحة بتذكر الدفع عند الاستلام كأنه متاح، والمتجر كاتب إنه غير متاح.

ونفس الحكاية مع:

| الوعد في الصفحة | اللي بيحصل |
| --- | --- |
| شحن مجاني أو التوصيل علينا من غير إعلان في سياسة المتجر | خطأ، والصفحة بتطلع ببانر مسودة، لا تنشر |
| استرجاع 30 يوم والسياسة المعلنة 7 | خطأ، والسكربت بيقول الفرق بالرقم |
| ضمان 6 شهور من غير `warranty_months` | خطأ |
| شحن خلال يوم واحد وأقل مدة معلنة يومين | خطأ |
| خصم 20% من غير `offer` فيه سعر قبل وسعر بعد وتاريخ نهاية | خطأ |
| يعالج أو نتائج مضمونة أو ادعاء طبي | خطأ |
| حقل أطول من حد المنصة | خطأ |

البانر اللي بيطلع في الحالة دي معناه: مسودة، لا تنشر. وهو مش زينة، لأن صفحة شكلها جاهز هي أسرع طريق لضمان مخترع يوصل لمتجر شغال.

---

## التركيب في دقيقة

### مع Claude Code

```bash
git clone https://github.com/instinctai05/skills-and-tools.git
mkdir -p ~/.claude/skills && cp -r skills-and-tools/store-copy-ar ~/.claude/skills/ar-store-copy
```

اسم المجلد لازم يبقى `ar-store-copy` عشان يطابق `name` اللي جوه `SKILL.md`. بعدها افتح جلسة جديدة واطلب «صفحة منتج للعطر الجديد» من غير ما تسمّي السكيل.

### على claude.ai

```bash
cp -r skills-and-tools/store-copy-ar ar-store-copy && zip -r ar-store-copy.zip ar-store-copy
```

بعدها: Customize → Skills → ارفع الملف. محتاج خطة فيها تنفيذ كود.

### مع أي وكيل تاني

الحزمة نص عادي: وجّه الوكيل على `SKILL.md` وهو يقرأ الباقي من المسارات اللي جواه. لو الأداة مش بتقرأ ملفات، افتح `references/store-profile.md` والصقه في أول المحادثة بعد ما تعبّيه.

تفاصيل كل سطح وإيه اللي بيتكسر فيه: [`INSTALL.md`](INSTALL.md).

---

## أول ٦٠ ثانية

لو عمرك ما فتحت تيرمنال قبل كده، فيه دليل بالصور خطوة بخطوة: [`../docs/merchant-guide.md`](../docs/merchant-guide.md).

محتاج Python 3.8 أو أحدث، ومن غير أي مكتبات.

```bash
git clone https://github.com/instinctai05/skills-and-tools.git
cd skills-and-tools/store-copy-ar

# صفحة منتج واحدة من ملف جاهز
python3 scripts/build_product_page.py examples/perfume-product.json

# كتالوج كامل: صفحات + CSV + تقرير مراجعة + معاينة
python3 scripts/build_catalog.py examples/catalog.json --out build
open build/preview.html

# الحزمة بتختبر نفسها
python3 tests/test_pack.py
```

الاختبارات بتطبع `179/179 cases passed` وبتخرج بـ 0. كود الخروج من السكربتات: `0` نظيف، `1` أخطاء محتوى تمنع النشر، `2` ملف الإدخال نفسه بايظ.

---

## مثال كامل: من نص ميت لصفحة تبيع

### المدخل

الملف الكامل [`examples/perfume-product.json`](examples/perfume-product.json) فيه بيانات المنتج وسياسات المتجر اللي الفحص بيقارن بيها.

```bash
python3 scripts/build_product_page.py examples/perfume-product.json
```

### المخرج

ده اللي السكربت بيطبعه بالحرف، منسوخ من تشغيل حقيقي مش مكتوب بإيد:

```text
النتيجة: الصفحة جاهزة (راجع التنبيهات).
# عطر عود كمبودي 50 مل — ثبات من 8 إلى 10 ساعات

عود كمبودي بلمسة عنبر ومسك أبيض، ثبات من 8 إلى 10 ساعات على البشرة ويومين على الثوب. تركيز Extrait de Parfum، عبوة 50 مل فيها نحو 600 بخّة، ومعه فاتورة ضريبية وضمان استرجاع 14 يوم حسب سياسة المتجر.

**السعر:** 199 ر.س

ريحة تثبت على الثوب ليومين، وتبدأ هادئة ثم تفتح على العود بعد نصف ساعة.

- عائلة العطر: خشبي شرقي — عود كمبودي، عنبر، مسك أبيض
- الثبات: من 8 إلى 10 ساعات على البشرة، ويومين على الثوب
- التركيز: Extrait de Parfum، 50 مل، نحو 600 بخّة في العبوة
- الأنسب لـ: المساء والمناسبات، والجو البارد أكثر من الصيف

| المواصفة | القيمة |
| --- | --- |
| الحجم | 50 مل |
| التركيز | Extrait de Parfum |
| العائلة العطرية | خشبي شرقي (Woody Oriental) |
| المقدمة | برغموت، فلفل وردي |
| القلب | عود كمبودي، ورد |
| القاعدة | عنبر، مسك أبيض، خشب الصندل |
| ما في العلبة | العبوة 50 مل + علبة هدية |

**قبل ما تطلب:**
- الشحن داخل السعودية من 2 إلى 4 أيام عمل، والخليج من 5 إلى 8 أيام.
- الدفع: مدى، تابي، تمارا، Apple Pay، والدفع عند الاستلام.
- أصلي ومعه فاتورة ضريبية وضمان استرجاع 14 يوم.

**أسئلة شائعة:**

**هل هو أصلي؟**
نعم، ويصلك معه فاتورة ضريبية وضمان استرجاع 14 يوم حسب سياسة المتجر.

**كم يجلس على الثوب؟**
يومين في الجو العادي، وقد يزيد في الجو البارد.

**يناسب النهار؟**
العود ثقيل للنهار في الصيف. الأفضل للمساء والمناسبات، وبخّة واحدة تكفي للنهار في الشتاء.

**إذا ما عجبني؟**
ترجعه خلال 14 يوم بشرط أن يكون مغلقاً أو مستخدماً استخداماً بسيطاً، وشحن الإرجاع على المتجر.

---
**حقول SEO**
- عنوان الصفحة: عطر عود كمبودي 50 مل — ثبات يومين على الثوب
- وصف ميتا: عطر عود كمبودي بتركيز Extrait، ثبات من 8 إلى 10 ساعات على البشرة ويومين على الثوب، عبوة 50 مل، مع ضمان استرجاع 14 يوم وشحن من 2 إلى 4 أيام داخل السعودية.
- كلمات البحث: عطر عود, عود كمبودي, عطر رجالي ثابت, عطر للمناسبات, عطر عود 50 مل
- ALT الصورة الرئيسية: عطر عود كمبودي 50 مل بغطاء ذهبي على خلفية خشبية داكنة
```

ولما تشغّل الكتالوج كامل، `python3 scripts/build_catalog.py examples/catalog.json --out build`، بيطبع:

```text
منتجات: 2 · أخطاء: 0 · تنبيهات: 0
جاهز في build/: pages/ , products_for_import.csv , listings.md , preview.html
```

و`python3 tests/test_pack.py` بيطبع `179/179 cases passed`.

والمقارنة بين نص المتجر القديم والنص بعد المسار: [`examples/before-after.md`](examples/before-after.md).

---

## اللي جوه الحزمة

| الملف | بيعمل إيه |
| --- | --- |
| `SKILL.md` | السكيل نفسه: يقرأ الطلب، يختار المسار، ويفرض النبرة وفحوص الجودة |
| `references/store-profile.md` | صفحة واحدة تعبّيها مرة: المتجر، السوق، اللهجة، السياسات، الأدلة |
| `references/gulf-arabic.md` | قواعد النبرة: خليجي أو مصري أو فصحى مبسطة، والكلمات الممنوعة، والأرقام والعملة |
| `references/platform-specs.md` | حدود الحقول في سلة وزد وشوبيفاي وميتا وسناب وتيك توك وواتساب |
| `references/headline-formulas.md` | اثنتا عشرة صيغة عنوان، ولكل واحدة مثال |
| `references/review-rubric.md` | تقييم بثمانية محاور وسلم خطورة وقاعدة تحرير |
| `workflows/product-page.md` | صفحة منتج كاملة: عنوان، وصف، نقاط، جدول مواصفات، أسئلة شائعة، SEO، نص بديل للصور |
| `workflows/ad-copy.md` | مجموعة إعلانات لكل منصة: hooks، نص أساسي، عنوان، CTA، وفحص سياسات |
| `workflows/whatsapp-replies.md` | مكتبة ردود للمواقف الثمانية اللي المتجر بيستقبلها فعلاً |
| `workflows/campaign-calendar.md` | خطة أربعة أسابيع لرمضان والجمعة البيضاء واليوم الوطني |
| `scripts/build_product_page.py` | يبني صفحة واحدة ويوقف لو فيها خطأ |
| `scripts/build_catalog.py` | يبني كتالوج كامل: صفحات، CSV، تقرير مراجعة، معاينة HTML |
| `tests/test_pack.py` | اختبارات الحزمة: 179 حالة من غير مكتبات ولا إنترنت |

---

## اللي الحزمة ما تعمله

- **ما تخترعش رقم.** سعر، خصم، ضمان، مدة شحن، شهادة، «أصلي» — كل واحد لازم يكون في ملف المتجر أو في رسالة صاحب المتجر، وإلا يطلع `[أكمل]`.
- **الوعود بتتمسك بصيغها المعروفة بس:** فحص الشحن السريع والشحن برا البلد وشرط الاسترجاع بيدوّر على كلمات محددة، فصيغة جديدة ممكن تعدّي. راجع النص قبل النشر.
- **`lasting_hours`:** رقم الثبات بالساعات من غير مصدر بيطلع تنبيه. لو جربته فعلاً ضيفه في ملف المنتج، مثال: `"lasting_hours": [8, 10]`.
- **مبلغ الشحن أو الهدية أو عرض الكمية مالوش حقل:** بيطلع تنبيه تقراه، مش بيوقف النشر.
- **خمسة أرقام بس بيتقارنوا آلياً:** السعر المكتوب في النص مقابل `price`، وسعر قبل العرض مقابل `offer`، ونسبة الخصم مقابل سعري العرض، ومدة الشحن (وبس لو أسرع من المعلن)، ومدة الاسترجاع والضمان. أي رقم تاني زي «ثبات 30 ساعة» أو «بطارية 2000 مللي» مش مربوط بحقل، فبيعدي ولو غلط.
- **الفحص سقف مش أرضية.** كلمة ادعاء مكتوبة بغير الكلمات اللي في القائمة ممكن تعدي: مقارنة ببراند بالاسم، أو «الدكتور نصحه بيها». القائمة بتمنع الغلط الشائع، مش كل غلط.
- **مدة الشحن بتتقارن بالمدى، بس بالحد الأقل.** «شحن 2–4 أيام» في الصفحة وسياسة معلنة 5–9 أيام بتترفض، لأن أسرع مدة في الصفحة أسرع من أسرع مدة معلنة. أما «3–4 أيام» مع سياسة 2–5 فبتعدي، لأن أبطأ مدة في الصفحة جوه المدى.
- **التحذيرات محتاجة حد يقراها.** في فرق بين خطأ بيوقف النشر وتحذير بيطبع للقراءة: «الأول في السعودية» و«أكتر من 5000 عميل» تحذيرات، مش أوامر.
- **الإعلانات والواتساب وخطة المواسم مفيش لها فاحص آلي.** دي مخرجات نصية بتتراجع بالعين. الفاحص الوحيد الآلي هو صفحة المنتج والكتالوج.
- **ملف CSV مش قالب جاهز للرفع.** أعمدة بأسماء الحقول الشائعة. افتح قالب الاستيراد الحالي من لوحة سلة أو زد وطابق الأعمدة قبل الرفع.
- **ما بتترجمش.** النص الإنجليزي بيتكتب عربي من الأول للعميل العربي، مش ترجمة حرفية.
- **ما تعرفش متجرك.** هي بتقارن النص باللي كتبته أنت في ملف المتجر. لو الملف غلط، الفحص بيمرر الغلط.

---

## الرخصة

مجاني للاستخدام في متجرك وفي شغل عملائك، وتعدّل فيه زي ما تحب. اللي مش مسموح: تبيعه أو تحطه جوه باكدج أو كورس بتبيعه، أو تنسب تأليفه لنفسك. التفاصيل: [`LICENSE.md`](LICENSE.md).

---

# English

A free skill pack for Arabic e-commerce stores on Salla, Zid and Shopify. It writes the four things a store needs every week (product pages, ad copy, WhatsApp replies, a seasonal campaign plan) in the store's own dialect and inside the platform's real field limits, and it refuses to ship a page whose promises contradict the store's declared shipping, return or payment policy.

## What it does, in three lines

1. You fill the store profile once: market, dialect, shipping days, return policy, payment methods.
2. You ask for the piece you need in your own words, in Arabic.
3. You get the Salla/Zid field set, and a visible `[أكمل]` marker where a fact is missing instead of a guess. The price written in the copy, the discount percentage, and the shipping, return and warranty windows are checked against the store file. Performance numbers such as a durability or battery claim are not tied to a field and pass as written, so read the output before publishing.

## Install

```bash
git clone https://github.com/instinctai05/skills-and-tools.git
mkdir -p ~/.claude/skills && cp -r skills-and-tools/store-copy-ar ~/.claude/skills/ar-store-copy
```

Keep the folder name `ar-store-copy`: it has to match `name` in `SKILL.md`. On claude.ai, zip the folder and upload it under Customize → Skills. Per-surface caveats are in [`INSTALL.md`](INSTALL.md).

## 60-second quickstart

```bash
cd skills-and-tools/store-copy-ar
python3 scripts/build_product_page.py examples/perfume-product.json
python3 scripts/build_catalog.py examples/catalog.json --out build
python3 tests/test_pack.py     # 179/179 cases passed
```

Python 3.8+, standard library only, no network. Exit codes: `0` clean, `1` content errors that block publishing, `2` the input file itself is broken.

## What it refuses

Policies in the product file are numbers (`policy_facts`), and the build compares the page against them:

```json
"policy_facts": {"shipping_days": {"min": 2, "max": 4}, "return_days": 14, "cod": true}
```

A page that says cash on delivery is available when the store set `cod: false` does not build. The build stops with one line naming the contradiction, and the page comes out under a "draft, do not publish" banner.

The same applies to an undeclared free-shipping promise, a return or warranty window that disagrees with the declared number, a one-day delivery promise against a two-day minimum, a price written in the text that disagrees with the price field, a discount with no `offer` (before price, after price, end date), medical or guaranteed-result claims, and any field over the platform limit.

## What it does not do

- It does not invent a price, a warranty, a delivery time or a certification.
- Five numbers are checked against the file: a price written in the copy against `price`, an old price against `offer`, a discount percentage against the offer's two prices, a shipping window against `shipping_days` (only when it promises something faster than declared), and the return and warranty windows. A performance number such as a durability or battery claim is not tied to a field and passes as written.
- The claim list is a floor, not a ceiling: a claim worded outside the list can pass.
- A shipping window is compared on its fastest end: 2–4 days against a declared 5–9 is refused, while 3–4 days against a declared 2–5 passes.
- Ad copy, WhatsApp replies and the season plan have no automated checker; they are reviewed by eye.
- The CSV export is a data sheet, not the platform's import template; map the columns first.

## License

Free to use in your own store and in client work, free to edit. Do not resell it or ship it inside a paid bundle or course, and do not claim authorship. Full text in [`LICENSE.md`](LICENSE.md).
