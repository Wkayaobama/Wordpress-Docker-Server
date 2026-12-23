# Trace a WordPress page from PHP to the browser

Use this [H2-Evo release record][record] to diagnose the first point where a page differs from the approved design. The hosted code links pin `4e2026f`. Its migration and homepage repair were single-use operations. For another site, start with that site's origin, IDs, editor, assets, approved revisions and backups.

**Which system wrote the page?** The hosted team used wp-admin, the block editor and a reviewed plugin. Hello Elementor Child stayed active. Each page used Elementor Canvas with one Custom HTML block. PHP CLI generated the layout locally. The plugin ran PHP again on WordPress requests. The separate Docker sandbox used WP-CLI and Elementor MCP. Neither published these hosted pages. A local MCP tool list establishes nothing about the hosted editor or its permissions.

## Reproduce the two PHP stages

Run from the H2-Evo repository root with PowerShell 7.5+, PHP 8.3 CLI, Python 3.10+, Playwright and installed Google Chrome. Keep generated files private under `.local` and preserve prior test evidence before rebuilding. [Build-Site.ps1][build] fetches missing media and Google Fonts. Supply the original 134 × 167 logo as `.local\Picture3.png` for the header test. For a disconnected run, supply the complete asset cache first. The build and tests below perform no WordPress writes.

```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$php = (Get-Command php -CommandType Application | Select-Object -First 1).Source
.\hosted\Build-Site.ps1 -Php $php
python -B .\hosted\test_site.py
.\hosted\release\Build-Release.ps1 -Php $php
Get-FileHash -LiteralPath .\.local\production\accueil.wp.html -Algorithm SHA256
& $php -n .\hosted\release\test_home.php
python -B .\hosted\release\test_previews.py --php $php
python -B .\hosted\release\test_header.py --php $php --logo .\.local\Picture3.png
```

| Evidence | What to compare |
| --- | --- |
| [Local renderer][renderer] | `.local/site/accueil.html` uses local links, cached assets and a stand-in form. `accueil.wp.html` contains a draft block with preview URLs and a Forminator shortcode. Its sibling JSON records the intended template and status. Historical draft links are obsolete. |
| [Release converter][plan] | The exporter normalizes CRLF to LF and trims the draft before checking its SHA-256. It converts preview links to public paths and rejects leftover preview parameters. Compare raw saved `post_content` with `.local/production/accueil.wp.html` **after conversion**. The homepage digest is `HOME_HASH` in [home.php][home]. The separately built ZIP contains 11 plugin files. |
| WordPress response | [Photo PHP][photos] at `the_content` priority 18 converts matching KK401–404 links into buttons. [Menu PHP][menu] at 20 replaces the original brand SVG and uses Nav to replace the fallback navigation and synchronize Applications card URLs. Compare resulting structure and destinations. A whole-response hash would include intentional changes. |
| Browser | The server emits buttons. [previews.js][dialog] creates a reusable dialog and attaches handlers. Check the raw HTML response before inspecting the JavaScript-modified DOM. |

If a source hash fails, diff the reviewed block, line endings, scoped CSS and preview URLs before proceeding. Changing a digest to silence the check would discard the evidence of drift. A successful local build leaves saved WordPress records unchanged.

## Follow a failed check to its owner

1. **Offline page fails.** [test_site.py][site-test] checks ten local pages at 320, 390, 768, 1024 and 1440 CSS px. Record the first failing page, width, selector and actual value. Check the data record, shared renderer, cached image dimensions and scoped CSS. Rebuild and rerun both the failing case and pages sharing the component.
2. **Only the WordPress preview fails.** HTML in the block editor is expected. Use Preview. Confirm the exact post, one block, retained styles, Canvas template and inactive builder mode. On the homepage expect one real `#forminator-module-2395` under `#contact`. Check the saved revision for sanitization or concurrent edits. The [first catalogue review][review] showed four fields signed in and returned 404 to guests. Verify draft privacy separately and leave forms unsubmitted.
3. **Signed-in and guest views differ.** Check canonical URL, HTTP status, body page ID, revision, cache headers and the absence of the admin bar. Compare stored text and metadata separately. When the correct root is present but `.h2v-cms` is absent, check plugin activation, mapped page ID, original navigation marker and available Nav items. A working fallback can hide a failed transformation. Check Wellness 1704, Sport 1702 and Gaming 2371 if only the three Applications card links drift.
4. **Buttons render but clicks fail.** Check actual script and stylesheet responses, browser errors and whether exactly one `dialog.h2v-preview` exists after load. If links remain in the server response, check the PHP card match first. If only the public site fails, compare the deployed plugin files, cache versions and theme button rules with the local fixture.

## Measure guest HTML and test interaction separately

For an authorized public read, [check_public.py][public] has a fixed H2-Evo origin and needs Requests, Beautiful Soup and the exported blocks. It checks seven pages plus Contact and Beauty. Review any changed CMS links against the current brief. The static measurement command uses the companion delivery skill, [added after the release][measure].

```powershell
python -B .\hosted\release\check_public.py
python -B .\.agents\skills\wordpress-site-delivery\scripts\measure_layout.py 'https://www.h2-evo.com/' --allow-public `
    --contract .\hosted\release\header-layout.json --out .\.local\live-header.json
```

- **Recorded geometry.** The [signed-out homepage check][layout] measured 390 and 1280 px with JavaScript off. Logo widths were 36 and 44 px inside 72 and 84 px headers, respectively. Inspect failed or blocked resources before trusting dimensions. [test_header.py][header-test] separately runs real PHP against a fixture menu and a local PNG at seven widths including 999 and 1000 px. Open the mobile menu, use the Applications arrow, count three children and close with Escape. The parent link should still navigate.
- **Recorded interactions.** [test_previews.py][photo-test] exercised 48 offline cases in Chrome with WordPress hooks stubbed, four cards on six pages at 390 × 844 and 1440 × 900. Applications has none. The hosted interaction check used a desktop browser. Mobile-width emulation leaves physical touch behavior unverified.
- **Repeat with JavaScript on.** Record URL, triggering card and scroll position. Open with Enter, image click or label click. Match the displayed model and loaded photo, check dialog bounds and magnification over 1.85× with `aria-pressed=true`. Try Escape, × and backdrop dismissal across cases. Confirm focus returns to the exact card, URL stays unchanged and scroll returns within 1 px. Keep separate results for offline, guest HTML, static geometry and interactive guest checks.

## Identify the write before deciding how to recover

The team uploaded `.local/h2evo-navigation.zip` in wp-admin. Activation enabled runtime rendering. In **Tools → H2-Evo**, **Vérifier et sauvegarder** checked the target, source hashes, templates, locks, permissions, permalinks and Nav IDs, then stored and reread page fields, selected metadata and menu items. A separate nonce-checked publish action updated six existing posts, published Applications 2528 in place and updated Nav. Source 2511 supplied the block for front page 6. For a subsequent migration prepare a new approved mapping, journal and backup.

**The old homepage resurfaced.** Page 6 still held the exact approved block. `_elementor_edit_mode` was active again. The record does not establish who or what reactivated it. Preserve recent revisions and inspect `_wp_page_template`, `_elementor_edit_mode`, `_elementor_data` and the anonymous response before rewriting content.

In [Tools → H2-Evo → Accueil uniquement · page 6][admin], [home.php][home] verified the origin, front-page assignment, permalink, release state, permissions, lock and Canvas availability. A separate backup captured the raw post, all metadata and tracked fields, then read the copy back. The repair rechecked tracked state, journaled `running`, cleared the conflicting mode and set Canvas only if needed. Matching content required zero body writes. It preserved the Elementor document, URL, other pages and Nav. It cleaned the post cache, reread the result and recorded `done` with a digest. [test_home.php][home-test] simulates both matching and changed content, duplicate attempts and a concurrent edit in memory.

- **Repair interrupted or content changed.** Keep the separate snapshot and journal private. Compare the current record with the snapshot, revisions and approved block on a protected copy. The code can recover a different block from a hash-verified source or revision. Reconcile newer edits first. Restore only reviewed fields through WordPress APIs. Avoid resetting a single-use journal.
- **Original publication interrupted.** [release.php][release] compared the snapshot again, journaled each page before writing, saved the homepage last and marked Nav before editing it. A caught write failure attempts rollback. If still `applying` or `restoring`, confirm the writer stopped and inspect actual changes first. These states lack the `live` fingerprint guard. For an authorized restoration, the plugin restores Nav if its journal flag was set, then restores and rereads each started page in reverse order. A `live` fingerprint mismatch requires reconciliation before restoration.
- **Logo-only regression.** The previous 1.1.1 package retained photo previews and the earlier icon. Reverting a runtime change should leave posts and Nav intact. Reserve the seven-page rollback for the original migration. Repeat guest and interaction checks, including one unaffected page. Report the smallest verified change and any remaining unknowns.

[record]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/release/README.md
[build]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/Build-Site.ps1
[renderer]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/site/build.php
[plan]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/release/h2evo-navigation/plan.php#L28
[photos]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/release/h2evo-navigation/previews.php
[menu]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/release/h2evo-navigation/menu.php#L112
[dialog]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/release/h2evo-navigation/previews.js
[site-test]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/test_site.py
[review]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/README.md
[public]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/release/check_public.py
[measure]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/fd1a5c72b4c46d6e66e2a280dc237c68ff5c5fab/.agents/skills/wordpress-site-delivery/scripts/measure_layout.py
[layout]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/release/header-layout.json
[header-test]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/release/test_header.py
[photo-test]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/release/test_previews.py#L28
[admin]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/release/h2evo-navigation/admin.php
[home]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/release/h2evo-navigation/home.php
[home-test]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/release/test_home.php
[release]: https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/4e2026fb702e44ccc0c025b25382c5521d567575/hosted/release/h2evo-navigation/release.php#L152
