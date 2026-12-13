# حقول المنصات وفحوص السياسات — Platform fields and policy checks

Two things live here: the fields each platform expects, and the checks that decide whether an ad
runs or gets rejected.

**On limits:** the character counts below are the practical limits these editors enforce or show a
counter for. They change. The rule that does not change: when a field has a counter, stay inside it,
and check the counter in the editor before you publish. If the editor disagrees with this file, the
editor wins.

---

## 1. سلة — Salla product page

| الحقل | الحد العملي | ملاحظة |
| --- | --- | --- |
| اسم المنتج | 60–70 حرفاً مثالياً، والحد الأقصى في المنصة أطول | ابدأ بنوع المنتج ثم الميزة: "عطر عود كمبودي 50 مل — ثبات 8–10 ساعات" |
| الوصف المختصر | 150–250 حرفاً | هذا اللي يظهر في نتائج البحث وفي البطاقة |
| الوصف الكامل | 400–900 كلمة | نقاط، ثم جدول مواصفات، ثم أسئلة شائعة |
| الكلمات المفتاحية / SEO | 5–8 كلمات كما يكتبها العميل | لا تحشو |
| وصف ميتا | 150–160 حرفاً | جملة واحدة فيها المنتج + الفائدة + سبب الشراء |
| نص ALT للصور | 60–100 حرف | "عطر عود كمبودي 50 مل على خلفية خشبية" |
| SKU | ثابت لكل متغير | لا تغيّره بعد أول بيع |

**بنية الوصف الكامل التي تعمل:**

```
سطر واحد: المنتج + الفائدة الأساسية + لمن.
3–4 نقاط مواصفات (مادة، مقاس/حجم، تركيز، ما يميزه).
جدول المواصفات.
"قبل ما تطلب" — الشحن، الدفع، الاسترجاع، الأصلي.
أسئلة شائعة (4 أسئلة تجيب الاعتراضات).
```

## 2. زد — Zid product page

Same field set as Salla with three differences worth knowing:

- The short description is used in the store's product grid, so it must stand alone without the
  title.
- Variants (مقاس/لون) need their own short line each; the page-level description cannot cover
  "المقاس الكبير يفرق درجة" without confusing the other variants.
- Zid stores often run **الدفع عند الاستلام** as the main payment, so the COD line belongs in the
  first screen, not at the bottom.

## 3. شوبيفاي — Shopify

| الحقل | الحد العملي |
| --- | --- |
| Product title | 60–70 characters |
| Description (body HTML) | Structure matters more than length; keep bullets and a spec table |
| SEO title | 60 characters |
| SEO description | 155–160 characters |
| Handle / URL | 3–5 words, Latin transliteration, no dates |
| Image alt text | 125 characters max |

For a bilingual store: one product, two markets, two descriptions. Do not put Arabic and English in
the same body — it halves the reading speed for both buyers.

## 4. الإعلانات — Meta, Snap, TikTok

Practical field limits used when building a test set:

| المنصة | الحقل | الحد العملي |
| --- | --- | --- |
| Meta | Primary text | 125 حرفاً قبل "شاهد المزيد" (حتى 500 مسموح) |
| Meta | Headline | 40 حرفاً |
| Meta | Description | 30 حرفاً |
| Snapchat | Brand name | 25 حرفاً |
| Snapchat | Headline | 34 حرفاً |
| TikTok | Ad text | 12–100 حرفاً (المثالي 40–70) |
| TikTok | Display name | 40 حرفاً |

**قاعدة البناء:** ثلاثة إعلانات لكل منصة على الأقل — زاوية السعر، زاوية المشكلة، زاوية الدليل
(تقييم أو ضمان). كل إعلان يختبر فكرة واحدة، وإلا ما تعرف أي شيء من النتيجة.

**Hook في أول 5 كلمات.** العربي في الإعلانات يُقرأ بالعين الأولى فقط: "عود كمبودي، ثبات يومين على
الثوب" تنجح أكثر من "هل تبحث عن عطر يدوم؟".

## 5. واتساب — WhatsApp Business

| العنصر | الحد |
| --- | --- |
| نص الرسالة العادية | 1024 حرفاً مثالياً للقراءة السريعة |
| قالب معتمد (Template) | نص 1024 حرفاً، عنوان 60، فوتر 60 |
| أزرار الرد السريع | 3 أزرار، كل واحد 20 حرفاً |
| وقت الرد المتوقع | اذكره في أول رسالة تلقائية |

**قاعدة:** الرسالة الواحدة تجيب سؤالاً واحداً وتنتهي بسؤال واحد أو إجراء واحد. لا ترسل ثلاث فقرات
ورد السؤال في الرابعة.

## 6. فحوص السياسات — قبل أي إعلان

مرّ على هذي القائمة قبل تسليم أي نص إعلاني:

- [ ] لا وعد بدخل أو ربح أو وظيفة ("اشتغل من البيت واكسب").
- [ ] لا نتيجة طبية أو صحية مؤكدة (علاج، شفاء، إنقاص وزن، "بدون أعراض").
- [ ] لا before/after لنتائج شخصية في منتجات صحة أو جمال.
- [ ] لا استهداف مباشر لحالة الشخص ("تعاني من…؟" في منتجات الصحة يحتاج حذراً شديداً).
- [ ] لا ادعاء "الأفضل/الرقم واحد" بلا دليل.
- [ ] لا خصم وهمي: السعر قبل الخصم لازم يكون سعراً حقيقياً سابقاً.
- [ ] لا معلومات اتصال في نص الإعلان (رقم واتساب في المتن يخفض الوصول).
- [ ] المنتج المقيّد (مكملات، أدوات طبية، أسلحة، تبغ) يحتاج مراجعة سياسة الفئة قبل الكتابة.
- [ ] العربية سليمة الاتجاه: لا خلط أرقام لاتينية داخل جملة عربية بدون مسافة.

## 7. ما يُسلَّم مع أي نص إعلاني

1. النص لكل منصة، في حقولها.
2. الفكرة اللي يختبرها كل إعلان.
3. قائمة الفحوص أعلاه، مع علامة على اللي ينطبق.
4. أي شيء ناقص من ملف المتجر، مكتوب `[أكمل]`.
