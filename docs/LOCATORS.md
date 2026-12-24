# eBay locators (plan 3.1)

Date: 2026-12-23. **Checked on saved pages, not live.**

Source: 5 pages saved manually from regular Chrome (incognito), kept outside the repo:

| Key | File                | Content                                                               |
|-----|---------------------|-----------------------------------------------------------------------|
| H   | `home_popup.html`   | home page with the "Are you shipping to...?" dialog open              |
| S1  | `shoes_p1.html`     | search "shoes", page 1                                                |
| S2  | `shoes_p2.html`     | search "shoes", page 2                                                |
| M   | `shoes_max220.html` | "shoes" with max price 220                                            |
| L   | `laptop_p1.html`    | search "laptop", page 1 (the max 220 filter is still applied, see Q5) |

How it was checked: a temporary Playwright script outside the repo, headless Chromium,
`java_script_enabled=False`, every request except `file://` aborted (950 https requests
blocked during the locator run). For each locator and each page: number of matches
(`locator.count()`) and whether the first match is visible (`.first.is_visible()`).
For elements 6 and 7 the locator is applied **inside each card**
(`card.locator(...)`), and the result is "cards with a match / all cards".
Viewport 1920x1080. "—" = not applicable / no match.

## Locators

Recommended 2–3 locators per element, ordered as they should go into `Element(name, locators)`.

| #  | Element                   | Locator                                                                                | Type  | Based on | Found (per page)              | Visible  |
|----|---------------------------|----------------------------------------------------------------------------------------|-------|----------|-------------------------------|----------|
| 1  | Search input              | `#gh-ac`                                                                               | CSS   | id       | H 1 · S1 1 · S2 1 · M 1 · L 1 | yes, all |
| 1  | Search input              | `input[name='_nkw']`                                                                   | CSS   | name attribute (= URL query param) | H 1 · S1 1 · S2 1 · M 1 · L 1 | yes, all |
| 1  | Search input              | `//input[@placeholder='Search for anything']`                                          | XPath | placeholder text | H 1 · S1 1 · S2 1 · M 1 · L 1 | yes, all |
| 2  | Search button             | `#gh-search-btn`                                                                       | CSS   | id | H 1 · S1 1 · S2 1 · M 1 · L 1 | yes, all |
| 2  | Search button             | `button.gh-search-button`                                                              | CSS   | class | H 1 · S1 1 · S2 1 · M 1 · L 1 | yes, all |
| 2  | Search button             | `//form[.//input[@name='_nkw']]//button[normalize-space()='Search']`                   | XPath | structure (form of the input) + text | H 1 · S1 1 · S2 1 · M 1 · L 1 | yes, all |
| 3  | Max price input           | `input[type='text'][placeholder^='Max']`                                               | CSS   | placeholder ("Max ILS") | S1 1 · S2 1 · M 1 · L 1 | yes, all |
| 3  | Max price input           | `div.su-textrange__input-wrapper:nth-of-type(2) input`                                 | CSS   | structure (2nd box of the min–max range) | S1 1 · S2 1 · M 1 · L 1 | yes, all |
| 3  | Max price input           | `//span[contains(@class,'su-textrange__separator')]/following::input[@type='text'][1]` | XPath | structure (first text box after the "to" separator) | S1 1 · S2 1 · M 1 · L 1 | yes, all |
| 4  | Apply price filter button | `button[title='Submit price range']`                                                   | CSS   | title attribute | S1 1 · S2 1 · M 1 · L 1 | yes, all |
| 4  | Apply price filter button | `button.su-textrange__submit-button`                                                   | CSS   | class | S1 1 · S2 1 · M 1 · L 1 | yes, all |
| 4  | Apply price filter button | `//input[starts-with(@placeholder,'Max')]/following::button[1]`                        | XPath | structure (first button after the max box) | S1 1 · S2 1 · M 1 · L 1 | yes, all |
| 5  | Result card               | `ul.srp-results > li[data-listingid]`                                                  | CSS   | data-* (listing id) + results list | S1 60 · S2 60 · M 60 · L 60 | yes, all |
| 5  | Result card               | `ul.srp-results > li.s-card`                                                           | CSS   | class | S1 60 · S2 60 · M 60 · L 60 | yes, all |
| 5  | Result card               | `//ul[contains(@class,'srp-results')]/li[.//a[contains(@href,'/itm/')]]`               | XPath | structure (list item with an item link) | S1 61 · S2 61 · M 61 · L 61 | yes, all |
| 6  | Price (in card)           | `.s-card__price`                                                                       | CSS | class | 60/60 cards on S1, S2, M, L | yes, all |
| 6  | Price (in card)           | `//div[contains(@class,'s-card__attribute-row')][1]//span[starts-with(normalize-space(),'ILS')]` | XPath | structure (first attribute row) + currency text | 60/60 cards on S1, S2, M, L | yes, all |
| 7  | Link (in card) | `//a[.//*[@role='heading']]` | XPath | structure (link that wraps the title heading) | 60/60 cards on S1, S2, M, L; exactly 1 per card | yes, all |
| 7  | Link (in card) | `a[href*='/itm/']` | CSS | href | 60/60 cards on S1, S2, M, L; 2 per card | yes, all |
| 7  | Link (in card) | `a.s-card__link` | CSS | class | 60/60 cards on S1, S2, M, L; 2 per card | yes, all |
| 8  | Next page button | `a.pagination__next` | CSS | class | S1 1 · S2 1 · M 1 · L 1 | yes, all |
| 8  | Next page button | `[aria-label='Go to next search page']` | CSS | aria-label | S1 1 · S2 1 · M 1 · L 1 | yes, all |
| 8  | Next page button | `//nav[@role='navigation']//a[@type='next']` | XPath | structure (nav role) + type attribute | S1 1 · S2 1 · M 1 · L 1 | yes, all |
| 9  | Shipping popup | `[data-testid='address-dialog']` | CSS | data-testid | H 1 · S1/S2/M/L 0 | yes (H) |
| 9  | Shipping popup | `div.address-dialog__lightbox[role='dialog']` | CSS | class + role | H 1 · S1/S2/M/L 0 | yes (H) |
| 9  | Shipping popup | `//div[@role='dialog'][.//*[starts-with(normalize-space(),'Are you shipping to')]]` | XPath | title text | H 1 · S1/S2/M/L 0 | yes (H) |
| 10 | Popup: Confirm button | `button[type='submit']` | CSS | type attribute | H 1 (inside iframe) | yes |
| 10 | Popup: Confirm button | `button.submit-button` | CSS | class | H 1 (inside iframe) | yes |
| 10 | Popup: Confirm button | `//button[normalize-space()='Confirm']` | XPath | text | H 1 (inside iframe) | yes |
| 11 | Popup: close button (X) | `[data-testid='address-dialog'] button[aria-label='Dismiss']` | CSS | data-testid + aria-label | H 1 · S1/S2/M/L 0 | yes (H) |
| 11 | Popup: close button (X) | `.address-dialog__lightbox button.lightbox-dialog__close` | CSS | class | H 1 · S1/S2/M/L 0 | yes (H) |
| 11 | Popup: close button (X) | `//*[@data-testid='address-dialog-title']/following::button[1]` | XPath | structure (first button after the title) | H 1 · S1/S2/M/L 0 | yes (H) |

Notes on the table:

- **Confirm (10) is inside an iframe** (`iframe[title='Shipping Address']`). The counts were taken
  with `page.frame_locator("iframe[title='Shipping Address']").locator(...)`. `Element`/`SmartLocator`
  currently search from a page or a locator, not inside a frame: this needs a decision before
  `HomePage` is written.
- **Apply (4) is disabled** until a value is typed: `is_enabled()` is False on S1, S2
  (empty box) and True on M, L (box = 220). In the live page JS enables it on input; the saved
  pages can't show that.
- **Link (7):** each card has 2 item links (image and title) with the same href, so CSS locators
  give 2 per card (`.first` = image link). The XPath gives exactly the title link.
- **Price (6):** a card can have more than one match (see Q2): a range has 3
  `.s-card__price` spans (`ILS X`, ` to `, `ILS Y`), auction cards have 2 price rows (bid and
  Buy It Now). `.first` is always the first (main) price; the full main price text is the
  `.s-card__price` spans of the first price row joined together.
- **Card (5), why 61 vs 60:** the XPath also matches the
  `li.srp-river-answer--ITEMS_CAROUSEL_WITH_COLOR` block (a carousel of other items inserted in
  the list, it contains `/itm/` links but is not a result). The two CSS locators exclude it; the
  second river block (`NAVIGATION_ANSWER_COLLAPSIBLE_CAROUSEL`) has no item links and is excluded
  by all three. The XPath is therefore a weaker fallback; it should be fixed to
  `//ul[contains(@class,'srp-results')]/li[contains(@class,'s-card')]` or kept last.
  `li[data-listingid]` **without** the `ul.srp-results >` scope finds 62: +2 "Shop on eBay" stubs.

### Rejected candidates

| Element         | Locator                                                   | Why rejected                                                                                           |
|-----------------|-----------------------------------------------------------|--------------------------------------------------------------------------------------------------------|
| Max price input | `input[aria-label='Maximum Value in ILS'][type='text']`   | aria-label changes when a value is set: "Maximum value ILS220" on M and L, found 0 there (1 on S1, S2) |
| Max price input | `input[aria-label^='Maximum']` (without `type`)           | also matches the price-graph range slider (`#price-graph-knob-max`)                                    |
| Max price input | `#s0-2-0-1-47-...-textbox`, `#f1798034963747_...-textbox` | generated ids, differ between pages                                                                    |
| Result card     | `#item3e2644f8c7` style ids                               | generated per item                                                                                     |
| Popup close     | `[role='dialog'] .lightbox-dialog__close`                 | not unique: 3 on H, 5 hidden on result pages (other lightbox dialogs)                                  |
| Popup title     | `#s0-1-4-6-7-9-0-@dialog-dialog-title`                    | generated id                                                                                           |
| Sponsored label | `#s-s05h868`, `#s-ww8b091`                                | random id, different on every page (see Q1)                                                            |

## Answers

### Q1. "Shop on eBay" stubs and ads

- **Stubs:** 2 per results page, on every saved page (S1, S2, M, L). Title "Shop on eBay",
  fake link `https://ebay.com/itm/123456?...`, 16-digit `data-listingid`, no item position
  (`data-item-pos` missing). They sit in `div.s-clipped[aria-hidden='true']` **outside**
  `ul.srp-results`, so `ul.srp-results > li[...]` never returns them. With JS off they render
  and Playwright reports them visible (1904x494 box), so visibility is not a reliable filter;
  the scope to `ul.srp-results >` is.
- **Other non-result items in the list:** 2 `li.srp-river-answer--*` blocks per page
  (item carousel, navigation carousel). No `data-listingid`, no `s-card` class.
- **Ads (Sponsored):** S1 16/60, S2 16/60, M 16/60, L 15/60 cards. The word is not in the card
  text. Every card footer has `<b role="heading" aria-level="6" aria-labelledby="s-XXXX s-YYYY">`;
  the ids point to hidden `div`s at the top of the page, some contain "Sponsored", some are empty.
  The ids are random per page. What works: the accessible name. Playwright
  `card.filter(has=page.locator("role=heading[level=6][name='Sponsored']"))` gave exactly
  the same counts (16/16/16/15) as resolving `aria-labelledby` by hand. Sponsored cards are
  normal items (real `/itm/` link and price), so they don't have to be skipped for the task.

### Q2. Price format

- Currency: always `ILS`, prefix, comma thousands separator, dot decimals (D2 holds).
- Forms seen in the main price row:
  - single: `ILS 279.90`, `ILS 43.29`, `ILS 8.44`, `ILS 2,499.15`, `ILS 1,428.07`
  - range: `ILS 17.31 to ILS 43.32`, `ILS 929.68 to ILS 1,906.02`, `ILS 789.73 to ILS 906.36`
  - discount: `ILS 1,067.80` + strikethrough `ILS 1,256.24` in a separate span
    `aria-label="Previous Price ILS 1,256.24"` (no `s-card__price` class)
  - auction: bid row `ILS 142.62` + "0 bids · 6d 22h left", then a second price row
    `ILS 606.13` + "Buy It Now"
- Shipping is a separate row, `+ILS 106.96 delivery` (not part of the price).
- Ranges: S1 10, S2 15, M 16, L 2 of 60 cards.

`parse_price` (utils/price.py, unchanged) on the main price text of every card
(`.s-card__price` spans of the first price row, joined):

| Page | Cards | Decimal | None | Errors |
|------|-------|---------|------|--------|
| S1   | 60    | 50      | 10   | 0      |
| S2   | 60    | 45      | 15   | 0      |
| M    | 60    | 44      | 16   | 0      |
| L    | 60    | 58      | 2    | 0      |

All `None` are ranges (`X to Y`), as D3 intends. **Pitfall found:** reading the whole price row
with `innerText` instead glues the strikethrough price on: `ILS 1,067.80ILS 1,256.24`,
`ILS 389.53ILS 432.82` → `parse_price` raises `ValueError("Unexpected price format: ...")`
(4 cards on S1, 2 on S2, 3 on L). The page object must read `.s-card__price` only.

### Q3. Item link

`https://www.ebay.com/itm/<item id>?_skw=shoes&itmmeta=<id>&hash=item<hex>:g:<id>&itmprp=enc%3A<long blob>[&epid=<id>]`

- `<item id>` = the card's `data-listingid` (all 60/60 links have host `www.ebay.com`, path `/itm/<digits>`).
- Extra params, all 60/60: `_skw` (search keyword), `itmmeta` (tracking id, equal to the card's
  `data-viewport.trackableId` on the cards inspected), `hash` (item hash + gallery image id),
  `itmprp` (long encrypted tracking blob). `epid` (catalog product id) on some: S1 8, S2 5, M 3, L 2.
- A stable link for logs/asserts is `https://www.ebay.com/itm/<data-listingid>`; the
  params are not needed to open the item (not verified live).

### Q4. shoes_max220 address and max price

- "saved from url" is `about:internet` in **all 5 files**: Chrome did not keep the address.
  The canonical link is the same for all shoes pages (`/sch/i.html?_nkw=shoes&_sop=12`), no filter.
- The filter is visible in the page links: 171 of 185 `/sch/i.html` links on M carry
  `_udhi=220`, e.g. Next =
  `/sch/i.html?_nkw=shoes&_sacat=0&_from=R40&rt=nc&_udhi=220&_pgn=2`. **Max price = `_udhi`.**
  The max box value is `220`. (Min price param not observed: the min box is empty.)
- Items above 220 on M: no main price above 220 (44 single prices all ≤ 220), but 3
  amounts above 220 are shown:
  - range `ILS 211.01 to ILS 234.46` and range `ILS 180.34 to ILS 220.33`: the low end is
    ≤ 220, the high end above;
  - an auction card: bid ≤ 220, Buy It Now `ILS 1,199.59`.
  So eBay filters by the lowest/current price. A check "every price ≤ max" must use the main
  (first) price and skip ranges (`None`), otherwise it fails on correct results.
- **L (laptop) is also filtered:** 193 of 206 links carry `_udhi=220` and the max box is
  `220` (the filter stuck from the previous search). So L is not an unfiltered page; the laptop
  checks above are "laptop, max 220".

### Q5. What the saved pages can't tell

- **Clicks and JS:** typing in the max box, Apply becoming enabled, what Apply does
  (navigate vs. in-page update), autocomplete under the search box, carousel/lazy images.
- **Last page:** not reachable from the files. Indirect hint: on page 1 "previous" is
  `<button class="pagination__previous" aria-disabled="true">`, on page 2 it is an `<a>`.
  Next on the last page is probably the same disabled `<button>` (then `a.pagination__next`
  finds nothing, while `[aria-label='Go to next search page']` still finds the button). Needs a
  live check.
- **Real visibility:** the stubs are hidden live (`s-clipped`, `aria-hidden`) but rendered with JS
  off; the dialog was saved in its open state (`aria-hidden="false"` baked in). Visibility counts
  here only show the static layout.
- **Popup behaviour:** when it appears (first visit, geo, cookies), timing, whether it blocks the
  search box, the real iframe origin (`src` is a local file in the save), what Confirm/X do.
- **Live HTML stability:** classes like `srp-mag-ui-variant2` suggest A/B variants; the page
  may differ per session, country (currency ILS comes from the location) or after a redesign.
- **Bot protection:** the live site returned 403 to the Playwright MCP browser on 2026-12-23;
  how the framework's own browser is treated is unknown.

Personal data from the files (postal code in the dialog title and the iframe input) is not
copied here.
