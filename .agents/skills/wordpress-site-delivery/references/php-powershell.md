# How H2-Evo builds, reviews and releases WordPress pages

Use this as a map of the `hosted/` directory in [Wordpress-Docker-Server](https://github.com/Wkayaobama/Wordpress-Docker-Server). All commands start at the repository root. The build creates files locally. The separate WordPress plugin changes rendering when active and exposes a one-time publication workflow to administrators.

H2-Evo kept Hello Elementor Child and used Elementor Canvas with a single Custom HTML block per page. PHP renders the block on the build machine. The WordPress plugin handles behavior that must follow CMS edits. The block has no editable Elementor widget tree. For Atomic Editor or WP-CLI work, see [Elementor and CLI](elementor-mcp-cli.md). For a child theme, authentication and hosting, see [Foxdrive](foxdrive-and-hosting.md).

## Reproduce the review

Use PowerShell 7.5+, PHP 8.3 CLI, Python with Playwright, and installed Google Chrome. The public verifier also uses Requests and Beautiful Soup. Run the install line in a project Python environment if needed.

```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$php = (Get-Command php -CommandType Application | Select-Object -First 1).Source
& $php -n -v
python -m pip install playwright requests beautifulsoup4
.\hosted\Build-Site.ps1 -Php $php
Start-Process -FilePath .\.local\site\index.html
```

The first build fetches missing public H2-Evo assets and Google Fonts. For a different project, change the origins and asset inventory before running it. The default scripts require no CMS credentials. Keep `.local/`, authentication material and snapshots outside version control.

### PowerShell build order

1. `Build-Site.ps1` calls `Build-Sections.ps1`, which calls `Build-Catalogue.ps1`. Each accepts the same `-Php` executable. Each uses paths relative to `$PSScriptRoot`, invokes its PHP builder with `-n` to ignore php.ini and checks the exit code.
2. Catalogue checks product codes and JPEG paths in `catalogue/models.json`, caches four images by model, and embeds the Latin WOFF2 subset of Playfair Display and Roboto in the local review CSS. The WordPress fragment inherits site fonts.
3. Sections reads `sections/pages.json`, checks dated JPG and MP4 paths, and creates separate Presentation and Services reviews. Site adds the hero, service covers and portrait, deduplicates paths, then copies cached assets into `.local/site/`.
4. Media requests have timeouts and reject redirects. An existing filename skips the download. When a source changes, verify the cached bytes. For another site, key the cache by origin and full path to prevent basename collisions.

For a narrower rebuild, run the relevant pair below. Rebuild Site before checking the integrated pages or exporting the release.

```powershell
.\hosted\Build-Catalogue.ps1 -Php $php
python -B .\hosted\test_catalogue.py
.\hosted\Build-Sections.ps1 -Php $php
python -B .\hosted\test_sections.py
```

### PHP component boundaries

| Source under `hosted/` | Responsibility |
| --- | --- |
| `catalogue/components.php` | `esc()` escapes text and attributes. `productGrid()` repeats `product()`. `contact()` accepts a local form stand-in or the actual Forminator shortcode. |
| `catalogue/build.php` and `catalogue/review.html` | Build the draft and standalone `.local/H2Evo-Catalogue.html` comparison with embedded photos. |
| `sections/components.php` and `sections/build.php` | `visual()` chooses an image, video or slideshow. `feature()`, `figure()` and `about()` assemble reusable sections from records. |
| `site/components.php` | `sitePage()` chooses the page body. `siteHeader()` reads the fallback navigation from `menu.json`. The offline flag selects local destinations and media. |
| `site/services.json` | Five records share `service()`. Santé and Naturopathie also use `appointmentGuide()` with two expandable questions. |
| `site/applications.json` | `applicationIndex()` combines the landing copy, service covers and three destinations for Wellness, Sport and Gaming. |
| `site/biography.json` | `homepage()` composes the hero, sections, `biography()`, product grid and contact. The biography owns its portrait and copy. |
| `site/build.php` and `site/review.php` | Apply shared and conditional styles under `#h2v-<key>`, render ten reviews and build the index. Compare the three earlier fragments from their first section onward to detect unrelated body changes. |

`draft()` wraps CSS and HTML in one `wp:html` block. It requires one header bar, footer and H1, and rejects embedded forms, scripts, event attributes, iframes and data images. These checks cover the expected templates. Validate source URLs and escape all supplied values separately.

`saveDraft()` writes `<key>.wp.html` and a matching `<key>.wp.json` with title, slug, draft status, Canvas template and closed comments and pings. The standalone `<key>.html` is for local display. Only the block belongs in WordPress. Keep the block comments in the full page code editor, or use the inner markup inside an existing Custom HTML block.

## Test and package locally

```powershell
python -B .\hosted\test_site.py
.\hosted\release\Build-Release.ps1 -Php $php
Invoke-WebRequest -Uri 'https://www.h2-evo.com/wp-content/uploads/2024/07/Picture3.png' -MaximumRedirection 0 -OutFile .\.local\Picture3.png
python -B .\hosted\release\test_header.py --php $php
& $php -n .\hosted\release\test_home.php
python -B .\hosted\release\test_previews.py --php $php
Get-FileHash -LiteralPath .\.local\h2evo-navigation.zip -Algorithm SHA256
```

- `test_catalogue.py` compares both styles, column counts, card destinations, header dimensions and contact placement. It checks the draft payload against the saved block.
- `test_sections.py` checks text and media order, loading, video controls and slideshow pause behavior.
- `test_site.py` runs ten pages at 320, 390, 768, 1024 and 1440 px. It checks overflow, unique IDs, navigation, keyboard controls, hero height, the square portrait, application links and form count. Set `$env:H2EVO_SCREENSHOTS = '1'` before running it for phone and desktop captures. See [layout audit](layout-audit.md) for measurement techniques.
- `release/Build-Release.ps1` checks the exact allowed plugin file list, lints PHP and runs `export.php` before writing the ZIP. The ZIP contains only the plugin. Seven expected public blocks are exported separately to `.local/production/`.
- `release/test_previews.py` applies the actual PHP photo filter to local markup, checks the exported blocks and exercises four dialogs on each applicable page at 390 and 1440 px. It checks zoom, dismissal, focus, scroll restoration and unchanged URL.

- `release/test_header.py` uses the original PNG and a local menu fixture to exercise the production PHP and CSS at seven widths on all seven pages. It checks rendered logo size, aspect ratio, header height, accessibility, submenu opening, Escape and horizontal overflow. Download the logo once for offline use.
- `release/test_home.php` simulates changed and unchanged content, an intervening edit, repeat attempts and backup integrity. It uses in-memory WordPress substitutes. In version 1.2.1, `release/h2evo-navigation/home.php` isolated a homepage incident. The published block still matched its approved hash, but builder mode was active again. A separate verified snapshot preserved the full post and metadata. The repair rechecked the saved state and removed the conflicting mode without replacing matching text or touching the menu. Always compare page content, editor mode and public output independently.

### What the release checksums mean

`release/h2evo-navigation/plan.php` maps reviewed sources to targets, paths and menu items. `public_block()` normalizes CRLF to LF, trims outer whitespace and checks the source SHA-256 **before** replacing escaped preview URLs. It rejects leftover preview parameters or an unexpected navigation or H1 count.

A hash failure calls for a diff against the reviewed source. Review and approve a changed block before recording a new hash. The public block hash and ZIP hash cover different files. Record the Git revision and ZIP hash together for each deployment.

## What runs on WordPress

The plugin entry point `h2evo-navigation.php` loads the following files. A plugin upgrade can change the rendered site immediately. Review it in staging and retain the previous package before deploying an approved update.

- `previews.php` runs at `the_content` priority 18. It adapts only matching product links to buttons. `previews.js` and `previews.css` provide one reusable native dialog, magnification and focus return. Test with JavaScript enabled.
- `menu.php` runs at priority 20 on mapped pages containing the navigation marker. It reads the WordPress **Nav** menu, replaces one fallback navigation and keeps the built-in links if the menu is unavailable. `menu.css` and `menu.js` support the submenu and keyboard dismissal.
- Version 1.2.0 replaces the header SVG with a PNG inside the labelled home link at `.h2v-brand img.h2v-logo`, leaving the stored blocks unchanged.
- The Applications parent opens its page. The adjacent control opens its children. Edit the three custom links **in place** under Appearance → Menus. Their IDs also select the matching card URLs. Recreating a link requires updating the mapping. Contact uses `#contact` on the homepage and `/contact/` elsewhere.

## Publication and recovery

**The original seven-page migration is complete.** Historical preview IDs in the local index refer to retired drafts. Rebuilding, pushing Git or upgrading the runtime plugin does not rerun this migration. A new release needs a new reviewed mapping, fresh source drafts and distinct backup and state keys.

1. Before a migration, rehearse recovery on a restored copy and keep a separate database and uploads backup. Confirm page ownership, links, scope and approval. A local build creates no WordPress drafts.
2. `admin.php` exposes **Tools → H2-Evo**. Each operation checks an administrator capability and a POST nonce. Installation, activation and viewing the screen do not publish page content.
3. **Vérifier et sauvegarder** calls `stage()` in `release.php`. It checks the site, front page, permissions, page types, locks, statuses, template availability, paths, slug conflicts, source hashes and menu identities. It stores page fields, selected Elementor metadata and menu items in a non-autoloaded option, then reads it back.
4. The separate publish action rechecks the snapshot and stops on drift. It journals each target before writing. `save_page()` removes the Elementor edit-mode flag, preserves Elementor data, sets Canvas, writes with `wp_update_post(wp_slash(...), true)` and checks status, exact content, template and permalink.
5. Six existing pages retained their IDs and URLs. Applications was published in place and the homepage was updated last. `release_nav()` updated the existing items using `wp_update_nav_menu_item()` and verified order, parents and destinations. The plugin records a final fingerprint.

Only run the following signed-out network check against an authorized target after reviewing its configured origin and expectations.

```powershell
python -B .\hosted\release\check_public.py
```

The verifier compares page identity, styles, structure, headings, media, logo, links, product controls and contact form with expected output. It checks Contact and Beauty separately. Also exercise the menu and dialogs in a signed-out browser. A successful HTML comparison alone cannot verify interactive behavior.

- **Interrupted migration** — Caught write failures invoke `rollback()`. After a hard interruption, confirm the writer has stopped before resuming restoration in Tools. The journal restores a touched menu and processes started pages in reverse, including selected metadata. Each page is read back.
- **Later content rollback** — The live fingerprint protects subsequent CMS edits. On a mismatch, compare the current records with the snapshot and reconcile the changes explicitly. Keep the original backup intact.
- **Runtime regression** — Restore the previous plugin package, clear the relevant caches and check the affected pages again. Deactivation also removes menu synchronization, photo previews and branding overrides.
- **Draft cleanup** — The original cleanup moved only nine superseded sources to Trash after verification. This is a separate operation. Restore those records independently if needed before Trash expires.

For another site, replace the origins, asset paths, form shortcode, templates, page IDs, menu IDs, CSS selectors and test expectations together. Preserve the build order, shared renderers, isolated review, approved diffs, journal and signed-out checks.
