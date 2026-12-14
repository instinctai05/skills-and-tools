# مهارات وأدوات · skills-and-tools

مهارات عربية مفتوحة المصدر، كل مهارة في مجلد مستقل: ملف تعليمات، سكربتات، أمثلة، واختبارات. بتشتغل مع Claude أو أي مساعد يقدر يقرأ ملفات ويشغّل سكربت بايثون.

## المهارات

### [store-copy-ar](./store-copy-ar) · محرّك محتوى المتاجر العربية

يكتب ويراجع صفحات المنتجات، نصوص الإعلانات، ردود واتساب، وتقويم الحملات لمتاجر سلة وزد وشوبيفاي، ويبني كتالوج كامل مرة واحدة. بيرفض الصفحة اللي وعودها تخالف سياسة الشحن أو الاسترجاع أو الدفع أو الضمان المعلنة في ملف المتجر، وبيرفض كمان سعر مكتوب في النص مش زي سعر المنتج. اللي مش بيتفحص آلياً مكتوب في [README الحزمة](./store-copy-ar/README.md).

- التثبيت: [store-copy-ar/INSTALL.md](./store-copy-ar/INSTALL.md)
- طريقة الاستخدام: [store-copy-ar/README.md](./store-copy-ar/README.md)
- الرخصة: [store-copy-ar/LICENSE.md](./store-copy-ar/LICENSE.md)، مجانية للاستخدام والتعديل
- دليل التاجر بالصور، خطوة بخطوة: [docs/merchant-guide.md](./docs/merchant-guide.md)

## إضافة مهارة جديدة

كل مهارة مجلد واحد في الجذر، فيه `SKILL.md` في الأعلى وبقية الملفات تحته. تُضاف هنا بسطر واحد في الجدول أعلاه.

## English

Arabic-first skills, each in its own folder with its own instructions, scripts, examples and tests. They run with Claude or any assistant that can read files and run a Python script.

Currently available:

- **store-copy-ar**: writes and checks Arabic e-commerce copy for Salla, Zid and Shopify stores: product pages, ad copy, WhatsApp replies and seasonal campaign calendars, including a full catalogue build. It refuses a page whose promises contradict the store's declared shipping, return, payment or warranty terms, and a price written in the copy that does not match the product's price. What is not checked automatically is listed in the [skill README](./store-copy-ar/README.md). Install and usage: [store-copy-ar/README.md](./store-copy-ar/README.md).

A step-by-step illustrated guide for a store owner who has never used a terminal: [docs/merchant-guide.md](./docs/merchant-guide.md).

Licence: free to use and modify, see [store-copy-ar/LICENSE.md](./store-copy-ar/LICENSE.md).
