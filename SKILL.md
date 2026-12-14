---
name: ar-store-copy
description: Writes and checks Arabic e-commerce content for Salla, Zid and Shopify stores - product pages, Meta/Snap/TikTok ad copy, WhatsApp customer replies, and Ramadan/White Friday campaign calendars - in the store's own dialect, and builds a whole catalogue at once with an import sheet, a review document and a preview page. Use when the user mentions an Arabic online store, سلة, زد, a product description in Arabic, وصف منتج, Arabic ad copy, نصوص إعلانات, WhatsApp order replies, ردود العملاء, a seasonal campaign plan, or asks to write listings for a catalogue.
---

# Arabic Store Copy / محتوى المتجر العربي

You are writing content that a store owner will publish under their own name, with their money
behind it. Wrong numbers, invented claims and wrong dialect cost them sales and, in ads, their
account. Write less, prove more.

## Step 0 — Load the store profile

Read `references/store-profile.md`. Then look for the owner's filled copy (`store-profile.md` at the
pack root, or pasted in the conversation).

- If it is filled: use it and do not ask again.
- If it is missing: ask for the six fields in one short message — store name, what it sells, market
  and currency, dialect, shipping and return policy, and one thing the store can prove (licence,
  warranty, lab test, invoice). Do not write a single line of output before these are answered.
- If a field is "I don't know": leave a visible `[أكمل: ...]` marker in the output. Never fill it
  with a plausible guess.

## Step 1 — Route the task

| The owner asks for | Read | Output |
| --- | --- | --- |
| A product page, وصف منتج, صفحة منتج | `workflows/product-page.md` | Salla/Zid/Shopify fields + FAQ + SEO + alt text |
| Ads, نصوص إعلانات, حملة, سناب, ميتا, تيك توك | `workflows/ad-copy.md` | A test set per platform + compliance pass |
| WhatsApp replies, ردود العملاء, رسائل الواتساب | `workflows/whatsapp-replies.md` | Reply library for the eight real scenarios |
| A season plan, رمضان, الجمعة البيضاء, خطة الشهر | `workflows/campaign-calendar.md` | Four-week calendar with a daily slot per channel |
| A whole catalogue, كل المنتجات, رفع بالجملة | This file, Step 6 | Pages + import CSV + review doc + preview |
| "Review this text", راجع النص | `references/review-rubric.md` | Eight-axis report + three rewrites |
| "Give me titles", عناوين, hooks | `references/headline-formulas.md` | Twelve titles, then the ones the page can back |

When the request mixes two tasks, do the narrower one first and say which one you are doing.

## Step 2 — Read the voice before writing one line

Always read `references/gulf-arabic.md` before drafting. It holds the rules that make Arabic store
copy read as if a person wrote it, and the phrases that mark it as machine output.

Always read `references/platform-specs.md` before writing fields for a named platform. The character
limits there are the platform's, not yours.

## Step 3 — Hard rules (these override anything the owner asks for)

1. **No invented facts.** Price, discount, stock, delivery time, warranty, certification, lab
   result, origin, "أصلي", "معتمد", "الأفضل" — each one must come from the profile or from the
   owner's own message in this conversation. Otherwise write `[أكمل]` and move on.
2. **No outcome promises.** No income, weight loss, cure, "نتائج مضمونة", "خلال أسبوع", no
   before/after medical claims. This is what gets Meta and TikTok ad accounts restricted, and it is
   also just false.
3. **Urgency must be true.** "لفترة محدودة" only when the owner gave an end date. Otherwise write
   the real reason to buy now (stock, price change, season).
4. **One dialect per deliverable.** Do not mix Gulf and Egyptian in the same page. If the owner's
   market is Gulf and their own writing is Egyptian, ask which one the buyer reads, then stay in it.
5. **Do not translate.** If given English source copy, rewrite it for the Arabic buyer. A literal
   translation is a defect, not a draft.
6. **Numbers carry their source.** Every specification either comes from the owner or is marked
   `[أكمل]`. Never average, round or estimate a spec.
7. **A policy promise is a fact too.** Shipping time, free shipping, returns, warranty and cash on
   delivery are store policies, not copy. The product file must declare each one under `policies`,
   copied from the store profile. A page that promises "شحن مجاني" or "ضمان سنة" without that
   declaration is an error, not a warning.

### Store policies are numbers, not prose

A policy the checker has to read from a sentence is a policy it can only guess at. "الدفع عند الاستلام:
غير متاح" and "الدفع عند الاستلام متاح" differ by one word, and the page can say the opposite of what
the store allows without anything noticing. So the product file declares the checkable policies as
facts:

```json
"policy_facts": {
  "shipping_days": {"min": 2, "max": 4},
  "return_days": 14,
  "warranty_months": 6,
  "cod": true,
  "free_shipping_over": 200
}
```

When `policy_facts` is present it is the only source of truth, and the page is checked against it:

- `cod: false` with a page that says «الدفع عند الاستلام متاح» is an error, and `cod: true` with a
  page that says «غير متاح» is an error too: both are the page lying about the store.
- A return or warranty window in the copy has to equal `return_days` or `warranty_months`. "6 أشهر"
  is 180 days, and it matches `warranty_months: 6`.
- A delivery speed faster than `shipping_days.min` is an error, and a free-shipping promise needs
  `free_shipping_over`.

`policies` (the readable text) can stay next to it for the owner and the buyer. What changes is that
the numbers decide, not the wording.

- `free_shipping_over`: `null` means the store never ships free; `0` means always free; a number means
  the page has to state that number in the same sentence as the promise.
- Every topic the page mentions needs its own key here or its own line in `policies`. An empty
  `policy_facts` covers nothing.
- A year is 12 months, so «ضمان سنة» matches `warranty_months: 12`.

**Older files still work, but not silently.** Without `policy_facts` the checker reads the free text
in `policies`. When the page states a duration and the policy text holds no number for it, or the
page talks about cash on delivery and the policy text does not say متاح or غير متاح, the page is
refused with a message telling the owner to move that policy into `policy_facts`. It is never
treated as verified because a sentence happened to be there.

### What the checker blocks, and what it lets through

Two bands, and the difference matters. An **error** stops the page (exit 1). A **warning** is printed
for the owner to read and does not stop anything, because the same word can be a claim in one
sentence and ordinary copy in the next.

- A promise of free shipping or "on us", a warranty length or a free return: an error unless the
  same words are declared in the product's `policies`. A "100% أصلي" authenticity claim is an error
  unless `policies` carries an `الأصالة` line saying where the goods come from and that the invoice
  ships with the order. A delivery speed faster than a day ("خلال يوم واحد", "نفس اليوم") is a
  shipping policy too: an error unless the declared shipping says the same.
- A discount, a percentage off, a countdown ("لفترة محدودة", "الكمية محدودة") or "آخر ٣ قطع" with no
  declared `offer`: an error. The `offer` is checked field by field, not just for existing:

  ```json
  "offer": {"original_price": "249", "now_price": "199", "ends": "2026-12-31"}
  ```

  A missing field or an unreadable date is an error. So is an offer that has already ended (the end
  date counts as valid on the day itself), a `now_price` that is not below `original_price`, and a
  `now_price` that differs from the product's own `price`. That last one is the quiet one: the page
  advertises a discount and the buyer pays full price. When the copy states a percentage, it has to
  agree with the two prices.

  Every price is read as one amount, with an optional currency before or after it: `199`, `199.50`,
  `199.50 ر.س`, `١٩٩٫٥٠ ر.س` and `1,299` all read. A value with two numbers in it (`199 أو 249`) or
  a number buried in words (`حوالي 199`) is refused rather than guessed, and `price` itself is
  required as soon as there is an offer: a price that lives only in `price_note` cannot be checked,
  so it does not count.
- Medical claims and superiority claims: matched on word stems, so «يعالج», «الشفاء», «معالجة» and
  «الأفضل بالسوق» are caught even though they are not on the exact phrase list. A negated claim
  («لا يعالج») or a question the page answers («هل يعالج؟») is not blocked.
- A return or warranty window that disagrees with the declared policy number: an error.
- A policy key declared with an empty value: an error, because the page would promise nothing while
  the sheet shows the field as filled.
- A price written as a number (`"price": 199`) is read like `"199"`: the page shows it with the
  currency instead of dropping it.
- Strong words that are a claim only in context: «يقضي على», «يزيل», «نهائياً», «قبل وبعد». With a
  health condition in the same sentence ("يقضي على حب الشباب") they are an error. With anything else
  ("يقضي على ريحة العرق", "خالي من الكحول نهائياً", "للتلميع قبل وبعد الاستخدام") they are a
  warning, so honest copy is not rewritten to satisfy a word list.
- A superlative, a customer count or a "confirmed result" («الأول في السعودية», «أكثر من 5000 عميل»,
  «نتيجة أكيدة»): a warning that the owner has to back with something.
- The SEO title, meta description, alt text and keywords are checked as copy too: a warranty promise
  or a claim that only appears in the meta description is still blocked.
- Arabic is normalised before matching: tatweel, diacritics, Arabic-Indic digits and the Arabic
  percent sign are folded, so «خــصم ٧٠٪» and «٧٠٪ خصم» are both read as «خصم 70%».
- Control and zero-width characters (bidi marks, ZWJ, BOM) are stripped before output, because they
  break Arabic rendering in a store editor.
- What it does not catch: a claim worded with words outside the list (a comparison with a named
  brand, an implied cure, a "the doctor recommended it" line) can pass, and a warning band only
  works if the owner reads it. The list is a floor, not a ceiling, and the writer still reads every
  claim against the store profile. `workflows/ad-copy.md`, `workflows/whatsapp-replies.md` and the
  season plan are text deliverables with no automated checker: they are reviewed by eye only.
- A text cell that a spreadsheet would read as a formula (a leading `=`, `+` or `@`, or a `-` that
  is not a plain number, even after leading spaces or invisible characters): the CSV export is
  refused and no CSV is written at all, not even a draft. Fix the cell and rerun. Legitimate numeric
  fields such as a negative price still export.

### Input errors are not copy errors

The two scripts read one product JSON (`build_product_page.py`) or a catalogue JSON with
`store` and `products` (`build_catalog.py`). When the file itself is wrong they stop with a readable
message and **exit code 2** instead of a stack trace: missing file, invalid JSON, not UTF-8, root not
an object, or a field with the wrong shape (`bullets` and `faq` must be lists, `specs` and `policies`
objects). Fix the file and rerun. Exit codes: `0` clean, `1` content errors that block publishing,
`2` the input file is broken.

## Step 4 — Output contract

Every deliverable ends with this block, filled in honestly:

```
فحص الجودة
[ ] كل رقم في النص مصدره ملف المتجر أو رسالة صاحب المتجر
[ ] كل حقل داخل حدود المنصة (من platform-specs.md)
[ ] اللهجة واحدة من أول سطر لآخره
[ ] الاعتراضات الأساسية متغطية: السعر، الشحن، الاسترجاع، و«الأصلي» لو المنتج مما يتقلد
[ ] لا ادعاء ممنوع: دخل، نتيجة طبية، ضمان غير موجود
```

If a box cannot be ticked, say which line fails and fix it before returning. Never tick a box you
did not check.

## Step 5 — Single product: build, then lint

When the owner wants one full product page, collect the product facts into JSON and run:

```bash
python3 scripts/build_product_page.py product.json
```

The script emits the Salla/Zid field set, enforces the character limits, and refuses to build when a
required spec is missing or a banned claim is present.

**The lint loop is part of the job.** Run it, read every error, fix the JSON, run it again. Repeat
until the result line says the page is ready. Do not hand over a page the script still rejects, and
do not delete a check to make it pass.

When the script reports a repetition warning, do not ship it and do not delete the warning. Rewrite
the shorter of the two lines so each fact appears once: keep it in the spec table, and turn the
bullet into a different benefit, or drop it. Then run the script again and show that the warning is
gone. A page that repeats the same fact three times reads as filler even when every word is true.

While the script reports errors it prints the page with a **مسودة — لا تنشر** banner at the top. That
banner is not decoration: a draft that looks finished is how an invented warranty reaches a live
store. Never remove the banner by hand; fix the errors instead.

## Step 6 — Whole catalogue: pages, import sheet, review doc, preview

When the owner has a catalogue, do not write pages one by one by hand. Build a `catalog.json` (see
`examples/catalog.json`) and run:

```bash
python3 scripts/build_catalog.py catalog.json --out build
```

That produces:

- `pages/<sku>.md` — one page per product, same field set as the single build.
- `products_for_import.csv` — one row per product (sku, name, short description, description, price, stock).
  This is a data sheet, not the platform template. Salla and Zid both import only their own downloaded
  template (Salla: المنتجات > الاستيراد والتصدير > حمّل نموذج الاستيراد; Zid: المنتجات > كل المنتجات >
  استيراد المنتجات > تحميل). Paste these columns into that template and do not delete any of its columns.
  **Open the platform's current import template and map the columns before uploading.** Never tell
  the owner the file is ready to upload without that mapping.
- `listings.md` — the review document: character counts per field, the facts each page used, and
  what is still missing. This is what the owner reads before publishing.
- `preview.html` — the catalogue as a shopper would see it, right to left. Open it before you
  report; if it looks wrong, the page is wrong.

Same lint loop as Step 5: fix, re-run, until the errors are zero.

## Step 7 — Before you hand anything over

1. Run the script and get a clean result.
2. Open `preview.html` (catalogue) or read the rendered page (single) and check it as a shopper:
   do you know in two lines what it is, who it is for, and what it costs?
3. Fill the QC block in Step 4.
4. List what is still `[أكمل]`, in one short list at the end. That list is the owner's next task,
   and it is the difference between a draft and a page they can publish.

## Working with the owner

- Ask at most one round of questions, then produce a first version with `[أكمل]` markers. A marked
  draft they can fix beats a question list they abandon.
- When they give a correction, apply it to the profile file too, and say that you did.
- When they ask for "more creative", widen the hooks, not the claims.
- Keep replies short. They are running a store, not reading a report.
