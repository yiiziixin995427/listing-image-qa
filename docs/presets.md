# Marketplace presets — sources and rules

The marketplace presets (`amazon-main`, `ebay-main`, `etsy-main`,
`shopify-main`, `walmart-main`) encode only numbers published on each
platform's official help pages. Every figure below was checked against the
linked official page on **2026-12-31**.

> Platform rules change without notice and can differ by category and
> country. The official page always wins over this document. These presets
> are a pre-upload checking aid only — passing them does not guarantee a
> listing will be accepted, because platforms also judge content (props,
> text, watermarks, authenticity) that this tool does not check.

How severity maps to the platforms' wording:

- **Error** — the platform states a hard limit (upload fails / not permitted).
- **Warning** — the platform states a recommendation ("we recommend",
  "usually displays best", "may not finish uploading", "generally best").

## Amazon — `amazon-main`

Source: Amazon Seller Central, *Product image guide* —
<https://sellercentral.amazon.com/help/hub/reference/external/1881>

- Image size: minimum 500 px and maximum 10,000 px on the longest side;
  images below 500 px on the longest side cannot be uploaded. *(error)*
- 1,000+ px on the longest side is recommended and enables zoom. *(warning)*
- Main image background: pure white, RGB 255, 255, 255. *(near-white warning)*
- The guide also asks for the product to fill 85% of the frame; use the
  reported `foreground_fill_ratio` metric to eyeball this — the preset does
  not hard-fail on it because fill depends on product shape.
- No file-size cap is stated in the guide's specification table, so the
  preset sets none. (Before v0.4.0 the preset carried an unverified 10 MB
  cap; it was removed — see CHANGELOG.)

## eBay — `ebay-main`

Source: eBay Help, *Adding pictures to your listings* —
<https://www.ebay.com/help/ebay/blows/chunks?id=4148>

- "Images should have a minimum resolution of 500 x 500 pixels" *(error)*
- "we recommend images that are about 1600 x 1600" *(warning below 1600 px
  on the longest side)*
- Photo uploader accepts up to 12 MB per photo. *(error)*
- "photos in a 1:1 or 16:9 aspect ratio look best" — advice, not a rule,
  so the preset does not check aspect ratio.
- "White backgrounds are generally best" but a neutral/darker backdrop is
  allowed (e.g. jewellery), so the preset does not check background.

## Etsy — `etsy-main`

Source: Etsy Help, *Requirements and Best Practices for Images in Your
Etsy Shop* —
<https://help.etsy.com/hc/en-us/articles/115015663347-Requirements-and-Best-Practices-for-Images-in-Your-Etsy-Shop>

- "We recommend your listing photos have a width and height of at least
  2000 pixels or more." *(warning below 2000 px on either side)*
- "Your first listing photo should have a width and height of at least
  635 pixels to avoid showing up lower in searches." (Covered by the
  2000 px warning above.)
- "Images larger than 1MB in file size may not finish uploading."
  *(warning over 1 MB)*
- "The first photo in a listing should be horizontal (landscape) or
  square." *(warning when portrait, aspect < 1.0)*
- Etsy also requires at least one unedited photo of the actual item
  against a real background (authenticity rule) — not something a size
  checker can verify; read the official page.

## Shopify — `shopify-main`

Source: Shopify Help Center, *Product media types* —
<https://help.shopify.com/en/manual/products/product-media/product-media-types>

- "Your product and collection images can be any size up to 5000 x 5000
  px, or 25 megapixels." *(error over either)*
- "Product and collection images need to have a file size smaller than
  20 MB." *(error at/over the 20 MB preset limit)*
- "For square product images, a size of 2048 x 2048 px usually displays
  best." *(warning for smaller square images)*
- Shopify sets no minimum size and no required aspect ratio or background
  for product images, so the preset checks none of those.

## Walmart — `walmart-main`

Source: Walmart Marketplace Learn, *Product detail page: Image guidelines
& requirements* (page last updated Dec 15, 2026) —
<https://marketplacelearn.walmart.com/guides/Item%20setup/Item%20content,%20imagery%20and%20media/Product-detail-page:-Image-guidelines-&-requirements>

- Pixel dimensions: 2200 x 2200 px. *(warning below 2200 px on either side)*
- Minimum pixel dimensions for zoom: 1500 x 1500 px. *(error below)*
- Aspect ratio: 1:1 (square). *(error outside 0.99–1.01, allowing for
  rounding)*
- Background: seamless white (255/255/255 RGB); primary images should
  feature items on a seamless white background. *(near-white warning)*
- File size: 5 MB or less. *(error)*
- Formats JPEG/JPG/PNG/BMP (GIF not permitted) — check your export format;
  this tool scans the formats it can read and does not police extensions.

## Generic presets

`square-800`, `square-1600`, `square-2048`, `portrait-3x4`,
`landscape-4x3`, `detail-desktop`, `detail-mobile`, and `detail-750` are
exact-size checks for common export sizes. They are **not** claimed to be
any platform's official specification.
