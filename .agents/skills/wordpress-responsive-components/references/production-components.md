# How H2-Evo reused PHP components across seven WordPress pages

At [revision 4e2026f][page], one PHP function generated 24 machine cards, four on the homepage and four on each of five service pages.
The seventh page, Applications, used three service cards whose destinations could follow edits to the WordPress menu.
The distinction matters when deciding **where to change a component**.

| Change | Where it takes effect | What to compare |
| --- | --- | --- |
| Edit a model, section function or shared CSS | The next local build of every affected page | Generated block against the latest saved revision, including manual edits |
| Save the generated block | One page’s `post_content` under Elementor Canvas | Stored markup, template and active editor mode |
| Edit an existing Nav destination | WordPress rendering of the menu and matching Applications link | Signed-out submenu and card hrefs, including cached responses |
| Change the photo script | Browser interaction after the server has supplied buttons | Loaded assets, dialog, focus and scroll |

The reusable components lived in the `H2Evo\Catalogue` namespace. WordPress stored **one Custom HTML block per page**.
The PHP generator ran at build time. Each WordPress revision kept markup and styles together. That repeated CSS across pages and made a rebuild necessary for each page using a changed component.

## Follow the build from one card to a whole page

1. [Build-Site.ps1](https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/Build-Site.ps1#L5-L28) calls the sections build, which calls the catalogue build. The first run can download media and fonts.
2. [site/build.php][build] reads model, section, biography, application, menu and service JSON. It checks counts and destination keys, then assembles ten review pages including three earlier standalone reviews.
3. [`sitePage()`][page] buffers output with `ob_start()`. It opens a French page root, emits `siteHeader()`, dispatches by key, calls `pageEnd()` and returns the captured HTML. Most child functions print markup and return `void`.
4. The builder invokes it twice per key. `$offline=true` supplies local media and [review routes](https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/site/review.php#L4-L12) for a standalone document. `false` supplies upload URLs and historical preview links for a WordPress fragment. Neither path publishes.
5. [`draft()`](https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/catalogue/components.php#L7-L27) wraps scoped CSS and markup in `<!-- wp:html -->` comments and sets `elementor_canvas` in the JSON payload. It checks for one bar, footer and H1 and rejects familiar script, event handler, image data URI, form and iframe patterns. This assumes a trusted generator.
6. During the header revision, the builder compared the three earlier reviews with their replacements starting at the first literal section marker. The comparison excludes CSS and saved CMS edits. If both markers disappear, both `strstr()` calls return `false` and the comparison passes. Check marker presence separately when adapting.

### The same introduction in two contexts

In the [original function](https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/site/components.php#L74-L84), call order determines reading order.

```php
function homepage(array $pages,array $models,array $images,string $form,bool $offline): void {
    hero($offline);
    $intro = $pages['presentation']['features'][0];
    $intro['localContact'] = true;
    feature($intro,1,$offline);
    about($pages['presentation']);
    biography($pages['biography'],$offline);
    productGrid($models,$images);
    foreach ($pages['services']['features'] as $i=>$item) { feature($item,$i+2,$offline); }
    contact($form);
}
```

- [`feature(array $item, int $index, bool $offline): void`][feature] uses H1 at index zero, H2 elsewhere. It derives the heading ID and `aria-labelledby` from the index plus one. The standalone introduction owns the H1 and links to `/contact/`. Here the hero owns the H1. A local copy switches the introduction to `#contact`. The three features get IDs ending in 2, 3 and 4.
- [`productGrid(array $models, array $images, bool $standalone = false): void`][grid] gives the catalogue review an H1 when passed `true`. Other callers get an H2. Each model goes to [`product()`][product] with `$images[$i]`. Reordering one array alone pairs the wrong images and models.
- Two grids on one page would duplicate the fixed `h2v-title` ID. For a second grid, parameterize the ID and matching reference together. For movable features, separate stable IDs from heading levels.
- [`service()`](https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/site/components.php#L110-L161) renders one cover and three topics. Santé and Naturopathie also get two native `details` questions. The caller appends the grid. [`applicationIndex()`](https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/site/components.php#L86-L108) joins menu labels and destinations, service images and summaries by service key.
- The components escape text and attributes with `esc()`. `feature()` also checks its destination against three allowed paths. [`contact(string $form): void`][product] deliberately prints trusted markup. The site builder supplies an offline message or `[forminator_form id="2395"]`. The [earlier offline catalogue review](https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/catalogue/build.php#L20-L35) used disabled controls. Only Accueil among the seven release pages embeds the shortcode. Verify form expansion and styles on the host.

## How one template fits different widths

[The builder][build] combines catalogue, section, navigation and site CSS as needed. It adds biography styles only on Accueil, Applications styles on its landing page and guide styles only for records with a guide.
It replaces both `#h2v-catalogue` and `#h2v-page` with the actual root, for example `#h2v-accueil`. [The shared rules][basecss] put `--ink`, `--action`, `--paper`, `--serif`, `--sans`, `--gutter` and `--space` on that root.
Frame width is `min(1140px,100% - 2 * var(--gutter))`. At 390 px, 20 px gutters leave 350 px for the form. Keyframe names remain global, so the hero and sport animations use distinct names.

| Component | Wide layout | Narrow layout and reason |
| --- | --- | --- |
| [Grid and contact][gridcss] | Four `minmax(0,1fr)` tracks, 80 px section spacing, 5∶6 contact columns | At ≤1023 px two cards across, 64 px spacing and 4∶5 contact. At ≤740 px contact stacks and spacing drops to 48 px. The grid drops to one column at ≤559 px. |
| [Features][paircss] | Two equal tracks. `reverse` places the visual at `grid-area:1/1` | At ≤740 px reset to `auto` and one column. Text already comes first in the DOM, so the desktop reversal needs no second mobile template. |
| [Biography][bio] | 4∶7 grid, portrait below name, story capped at 65ch | At ≤740 px the title, name and portrait stay together above the story. The lazy-loaded 640 × 640 image stays square up to 360 px wide. PHP requires five paragraphs for this release. |
| Topics, guide and Applications | Three topics, a two-column [guide](https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/site/guide.css#L1-L13) and three [Applications cards](https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/site/applications.css#L1-L16) | Topics and guide stack at ≤860 px. Applications stacks at ≤820 px. |

### Choose the media by role

- [`visual()`][visual] switches on `media`. A still takes the first image. A portrait MP4 has native controls, inline playback, looping and no autoplay. The sport slot requires exactly three photos and uses a 4∶3 cover crop with a nine-second cycle. Unknown types throw.
- `assetUrl()` accepts dated relative JPG or MP4 paths. [`coverUrl()`][cover] expects an uploads path for PNG, JPEG or WebP. Both flatten to basenames offline, so two uploads with identical filenames in different months can collide. Key cached files by full source path when adapting.
- [Products][basecss] use square frames and `object-fit:contain`. Image sizes vary by model from 68% to 100%. Reassess those percentages when photography changes. Service covers use `cover` and can crop.
- [`hero()`][cover] hardcodes three decorative images with empty alt text and prioritizes the first. [Its CSS][hero] isolates the image stack behind an overlay and real text. `min-height:clamp(330px,42vw,480px)` allows taller text. At ≤600 px the crop shifts to 26% and bottom padding clears the pause control.
- The hero’s 15-second cycle offsets three layers by five seconds with half-second fades. Both slideshows pause via `:has(input:checked)` and show a single still without a control under reduced motion. Changing image count requires revisiting delays and keyframes.

## From saved HTML to what a visitor sees

[export.php](https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/release/export.php#L9-L16) applies [`public_block()`][plan] to seven local reviews. It normalizes CRLF, trims, checks each approved SHA-256, rewrites known preview URLs and rejects residual preview parameters. The resulting files still contain fallback navigation, an SVG and ordinary product anchors.
[Publication][publish] was a separate administrator action. It rechecked the staged snapshot, converted WordPress source records, saved Canvas pages and updated Nav. A new release needs its own reviewed mapping and backup. The hashes cover only the reviewed blocks.

The plugin filters `the_content` on the listed pages in this order.

1. **Priority 18, [`machine_previews()`][photo].** Matching `KK401`–`KK404` product anchors become `button.h2v-enlarge` with `aria-haspopup="dialog"`. Six pages enqueue the assets. [One dialog][dialog] takes its title, alt text and image from the trigger. Closing restores focus and scroll. Zoom uses the same source, even the 358 px KK404 image.
2. **Priority 20, [`brand_logo()`][logo].** With the navigation marker present, this replaces one SVG in the home link, retaining its label and wordmark. The decorative PNG has empty alt text and intrinsic dimensions 134 × 167. [Plugin CSS][menucss] sets width to 36 px below 1000 px and 44 px otherwise.
3. **Priority 20, [`integrate_menu()`][menu].** The filter fetches Nav and passes its items to this helper. It replaces one fallback nav with top-level links and one child level. An empty menu or a markup mismatch leaves the fallback. An invalid individual item is skipped. On page 6 only, a plain local Contact URL becomes `#contact`. Applications stays a link beside a separate submenu disclosure.

[Below 1000 px][navcss], `.h2v-toggle[open] + .h2v-nav` reveals a two-column menu. Keep the native `details` and `nav` adjacent. The plugin resets the fallback `a:last-child` styling inside groups, spans Contact across the row and places submenus in normal flow. [menu.js][menujs] closes on outside click or focus and restores summary focus on Escape inside the menu.

**Three failures to distinguish**

- The plugin matches menu IDs 1704, 1702 and 2371 to the card titles Wellness, Sport and Gaming respectively. It updates link attributes only. Reordering Nav works. Recreating an item changes its ID. Renaming a card in the block can break the text match. Verify the submenu and card separately. A future renderer could emit stable data attributes.
- Disabling the plugin restores original links. Blocking JavaScript while PHP still transforms the cards leaves inert buttons. In a new implementation, keep links until the dialog script initializes. Test markup changes against the filters because exact classes and attribute order matter.
- [The homepage incident][incident] involved an intact saved block and reactivated Elementor builder mode. Compare the anonymous response, `post_content`, `_wp_page_template` and `_elementor_edit_mode` before rewriting anything. The repair preserved Elementor data and skipped replacing matching content.

## What the checks establish

These are assertions in the pinned source. They describe test coverage only.

| Check | Evidence and limits |
| --- | --- |
| [Catalogue][tc] and [sections][ts] | Five widths, two catalogue palettes, card fit and hrefs, text/media order and overflow. At 390 px the sections test checks video metadata and toggles the sport pause control. The offline catalogue has no working form. |
| [Site][tall] | Ten offline pages at 320, 390, 768, 1024 and 1440 px. Checks IDs, images, portrait bounds, guide questions, menu and overflow. Reduced motion is forced. The hero height assertion is only `0 < height ≤ 500`. Exercise the hero pause control and actual transitions separately. |
| [Header][th] and [photos][tp] | PHP with stubbed WordPress functions and offline Chrome. The header test covers seven widths including 999/1000, logo ratio, closed header height (72 or 84 px), submenu and Escape. The photo test checks 24 triggers at 390 and 1440 px, zoom, closing, URL, focus and scroll. Neither runs the deployed hook stack. |
| [Recovery][tr] | In-memory records exercise backup, conflicting edits, repeat attempts and selective writes. This cannot demonstrate that a live backup is recoverable. |
| [Anonymous comparison][ta] and [layout contract][tl] | The HTTP check compares page IDs, styles, sections, media URLs, menu links, buttons and form presence. An intentional menu edit can fail that baseline. The contract measures the homepage header and card controls at 390 and 1280 px. Neither proves JavaScript interactions or form delivery. |

For a new product photo, inspect the thumbnail and dialog on the homepage and a service page. Confirm that Applications still has only its three service cards. For a destination-only change, start with the existing menu item and verify both rendered links.

[build]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/site/build.php#L13-L73
[page]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/site/components.php#L163-L189
[feature]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/sections/components.php#L37-L56
[grid]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/catalogue/components.php#L99-L110
[product]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/catalogue/components.php#L46-L76
[basecss]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/catalogue/catalogue.css#L1-L37
[gridcss]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/catalogue/catalogue.css#L76-L101
[paircss]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/sections/sections.css#L1-L52
[bio]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/site/biography.css#L1-L14
[visual]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/sections/components.php#L5-L35
[cover]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/site/components.php#L33-L72
[hero]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/site/site.css#L1-L54
[plan]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/release/h2evo-navigation/plan.php#L28-L41
[publish]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/release/h2evo-navigation/release.php#L179-L205
[photo]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/release/h2evo-navigation/previews.php#L6-L29
[dialog]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/release/h2evo-navigation/previews.js#L4-L44
[logo]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/release/h2evo-navigation/menu.php#L11-L19
[menucss]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/release/h2evo-navigation/menu.css#L1-L43
[menu]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/release/h2evo-navigation/menu.php#L45-L120
[navcss]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/site/navigation.css#L9-L22
[menujs]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/release/h2evo-navigation/menu.js#L1-L23
[incident]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/release/README.md#L19-L33
[tc]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/test_catalogue.py#L9-L48
[ts]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/test_sections.py#L93-L121
[tall]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/test_site.py#L118-L176
[th]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/release/test_header.py#L14-L82
[tp]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/release/test_previews.py#L28-L96
[tr]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/release/test_home.php#L51-L76
[ta]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/release/check_public.py#L34-L84
[tl]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/release/header-layout.json#L1-L12
