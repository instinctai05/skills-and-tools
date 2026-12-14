# دليل التاجر — اعمل صفحة منتج من غير ما تفتح تيرمنال قبل كده

الدليل ده لصاحب متجر عمره ما فتح شاشة أوامر. فيه خمس خطوات، كل خطوة فيها اللي هتشوفه بعينك. الصور من الصفحات الحقيقية، مش رسومات.

## اللي هتحتاجه

- كمبيوتر ويندوز أو ماك.
- Python 3.8 أو أحدث. ماك بييجي فيه Python جاهز في العادة. ويندوز: نزّله من python.org وفي أول شاشة في التنزيل علّم على «Add Python to PATH».
- مش محتاج إنترنت بعد التنزيل، ومش محتاج تسجّل في أي حاجة، ومش محتاج تدفع.

## خطوة 1: نزّل الحزمة

افتح الرابط ده في المتصفح:

https://github.com/instinctai05/skills-and-tools

اضغط الزرار الأخضر **Code**، وبعدين **Download ZIP**.

![الصفحة الرئيسية للحزمة والزرار الأخضر Code](img/2-repo.png)

هينزل ملف اسمه `skills-and-tools-main.zip` في مجلد التنزيلات. على ماك: اضغط عليه مرتين هيتفك لوحده. على ويندوز: كليك يمين عليه، وبعدين **Extract All**، وبعدين **Extract**.

## خطوة 2: افتح مجلد الحزمة

جوّه المجلد اللي اتفك هتلاقي مجلد اسمه `store-copy-ar`. ده الحزمة نفسها. سيبك من باقي الملفات.

## خطوة 3: عبّي ملف متجرك

جوّه `store-copy-ar` افتح `references` وبعدين `store-profile.md`. افتحه بأي محرر نصوص: Notepad على ويندوز، TextEdit على ماك.

هتلاقي جدول زي ده، عبّي الخانات اللي تعرفها:

![ملف المتجر وخاناته](img/3-profile.png)

مهم: أي خانة مش متأكد منها سيبها زي ما هي `[أكمل]`. الأداة مش هتخترع رقم مكانك، وهتوقف النشر وتقولك:

```
خطأ: فيه 1 موضع [أكمل] — حقائق ناقصة. عبّئها أو احذف السطر قبل النشر
```

يعني الخانة اللي سبتها ناقصة هي اللي موقفة النشر، مش عطل في الأداة.

## خطوة 4: اعمل صفحة منتج واحدة

1. افتح مجلد `store-copy-ar`.
2. على ويندوز: في شريط العنوان فوق، اكتب `cmd` واضغط Enter. هتفتح شاشة سوداء.
   على ماك: افتح تطبيق Terminal، اكتب `cd` ومسافة، واسحب مجلد `store-copy-ar` على نافذة Terminal، واضغط Enter.
3. الصق السطر ده واضغط Enter:

```
python3 scripts/build_product_page.py examples/perfume-product.json
```

لو ويندوز قال «python3 مش معروف»، استخدم `python` بدل `python3`.

هيطلع لك على الشاشة صفحة المنتج كاملة: عنوان، وصف، نقاط، جدول مواصفات، أسئلة شائعة، وحقول SEO. وآخر سطر هيقول:

```
النتيجة: الصفحة جاهزة (راجع التنبيهات).
```

## خطوة 5: شوف الفحص وهو بيرفض

عايز تشوف الأداة وهي بتوقف نشر غلط؟ افتح `examples/perfume-product.json` بأي محرر نصوص، وفي قائمة `bullets` ضيف سطر جديد: `"السعر 99 ريال بس"`، واحفظ، وشغّل نفس السطر من خطوة 4.

هيطلع لك:

```
خطأ: سعر مكتوب في النص «السعر 99 ريال» مش زي سعر المنتج (199) — عدّل الرقم في النص أو امسحه، السلة هتحسب 199 مهما كتبت

النتيجة: ممنوع النشر — 1 خطأ.
```

ده مش عطل. ده الفحص شغال: النص بيوعد بـ99، والسلة هتحسب 199، فالأداة رفضت تنشر. امسح السطر اللي ضفته وكمّل.

## اللي الحزمة مش بتعمله، وده مهم تعرفه قبل ما تبدأ

- **مفيش واجهة رسومية.** كل اللي في الدليل ده سطر واحد في شاشة الأوامر. مش محتاج تعرف غيره، بس لازم تعرف إن الشكل ده هو الشكل.
- **مفيش نسخة في متجر تطبيقات ولا إضافة للمتصفح.** الحزمة مجلد ملفات، وبتشتغل بـ Python على جهازك.
- **مسار «من غير سطر أوامر خالص» مش متاح دلوقتي.** اتفحص حساب claude.ai وفيه قسم Capabilities بس مفيش فيه قسم Skills، وClaude Code في المتصفح طلب توثيق الحساب قبل ما يشتغل. فالدليل ده بيقولك الطريق اللي شغال فعلًا، مش الطريق اللي نفسنا فيه.
- **خمسة أرقام بس بيتقارنوا آلياً:** السعر المكتوب في النص مقابل سعر المنتج، سعر قبل العرض، نسبة الخصم، مدة الشحن (وبس لو أسرع من المعلن)، ومدة الاسترجاع والضمان. رقم زي «ثبات 30 ساعة» مش مربوط بحقل، فبيعدي زي ما هو، وده مكتوب في README كمان.

## English summary

A five-step guide for a store owner who has never opened a terminal: download the ZIP from GitHub, open the `store-copy-ar` folder, fill `references/store-profile.md` leaving unknown cells as `[أكمل]`, run one command to build a product page, then add a bullet saying the price is 99 to watch the checker refuse it against the 199 price field. Screenshots are of the real pages. The guide states plainly that there is no graphical interface, no app-store or browser version, and that a fully terminal-free path through claude.ai was not available to verify: the account's Capabilities settings have no Skills section, and Claude Code in the browser asked for account verification before it would run.
