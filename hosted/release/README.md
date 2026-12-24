# H2-Evo production release

The [live homepage](https://www.h2-evo.com/) and [Applications](https://www.h2-evo.com/applications/) display the published designs. Use those URLs in place of old review links. Page 6 remains the WordPress front page. The active theme remains Hello Elementor Child. The seven pages use Elementor Canvas with one editable Custom HTML block each. The navigation plugin reads the existing WordPress menu at render time.

The later [Boutique and portable product release](../shop/README.md) adds two public pages. Nav item 2573 points to [Boutique](https://www.h2-evo.com/boutique/) before Contact. The original seven-page artifacts remain unchanged. The public checker includes the additional menu entry. Run `python -B .\hosted\shop\check_public.py` to verify the new routes and all nine H2-Evo headers.

## Edit the three custom links

In [Appearance → Menus](https://www.h2-evo.com/wp-admin/nav-menus.php), open **Nav**. Expand **Applications**, then edit the URL of the relevant **Lien personnalisé** in place. Save the menu. Check both the dropdown and the matching card on Applications in a signed-out window.

| Menu label | Item ID | Public path at release |
| --- | ---: | --- |
| Wellness | 1704 | `/wellness/` |
| Sport | 1702 | `/sport-3/` |
| Gaming | 2371 | `/gaming/` |

The plugin matches these card destinations by menu item ID. Deleting and recreating a link changes its ID. If an item must be replaced, update the mapping in [menu.php](h2evo-navigation/menu.php) to match. The card photographs, titles and descriptions remain page content. Menu labels and ordering follow Nav. Other theme pages using Nav also reflect menu changes.

The parent **Applications** opens the landing page. The arrow opens a separate submenu. Escape closes it. Contact opens the [homepage form](https://www.h2-evo.com/#contact) from every page. Deactivating the plugin leaves the published blocks’ fallback links in place, without the CMS dropdown or card synchronization.

## Contact routing

H2-Evo Navigation 1.2.2 keeps Nav item 2260 in its existing position. The front-end filter clones the menu item and changes the destination to `https://www.h2-evo.com/#contact` for both WordPress and Elementor menus. The homepage uses the short `#contact` fragment. The editor still shows the original page association. The old page (2238) remains accessible by direct link.

The six earlier subpages also have a Contact button stored in each approved block. The plugin changes its exact link during rendering. This preserves the original block hashes. The [shop renderer](../shop/components.php) supplies its two headers and both buttons separately. The homepage section keeps Forminator form 2395.

Run `python -B .\hosted\release\check_contact.py` from the checkout root to inspect the anonymous HTML of all published Pages and Posts. The deployment verified 29 links across 17 pages and 9 posts. Check the actual scroll position on mobile and desktop without submitting the form.

The deployed 1.2.2 archive had SHA-256 `F15A1ADB2CCF2FFDB0004C276CFF298ACF6DBD4FF87AC5D3B5008DB64D5D07B6`. For rollback, restore the saved 1.2.1 ZIP for menu and service routing. Restore the appropriate revisions of pages 2567 and 2565 separately if reverting shop links or copy. Do not run the seven-page release action for this update.

## Header logo and homepage recovery

H2-Evo Navigation 1.2.2 serves the [original 134 × 167 PNG](https://www.h2-evo.com/wp-content/uploads/2024/07/Picture3.png) on all seven pages. [menu.php](h2evo-navigation/menu.php) replaces the original SVG once inside the labelled home link. The wordmark stays in place. [menu.css](h2evo-navigation/menu.css) displays the logo at 36 px wide on phones or 44 px on desktop. The existing 72/84 px header heights and intrinsic image ratio are preserved.

Use the WordPress block editor for these seven pages. The Custom HTML block is the source for the page design. Opening an older document in Elementor can re-enable its builder mode and reveal the previous website. Compare both the saved content and the anonymous response before assuming a design was lost.

The homepage recovery is complete. Page 6 still contained the exact approved production block, while Elementor mode was active again. In **Tools → H2-Evo → Accueil uniquement · page 6**, the backup action stored and verified a separate copy of the current WordPress post, all post metadata and the tracked page fields. The repair action rechecked those fields and restored the Canvas rendering without replacing matching content. The post, its Elementor document and the public permalink were retained. The recovery did not republish the other pages or change Nav.

[home.php](h2evo-navigation/home.php) uses the non-autoloaded option `h2evo_home_6_before_repair_120`. The separate `h2evo_home_6_after_repair_120` journal stores completion and a digest of the resulting page. These are single-use records. Keep both private. To recover later edits, compare the snapshot to current content and revisions on a protected copy. Use only the affected fields through the WordPress API after review. Never use the seven-page rollback to undo just a logo or editor-mode change. A package downgrade to 1.1.1 restores the old icon while retaining machine previews. It leaves the saved WordPress state untouched.

## Machine photos

H2-Evo Navigation 1.1.1 turns the existing four cards on the homepage and five service pages into **Agrandir la photo** buttons during server rendering. [The PHP filter](h2evo-navigation/previews.php) only adapts the original product markup. [The browser script](h2evo-navigation/previews.js) opens the same image in a native dialog. Select the image to magnify it again. Close with the × button, Escape or a click outside. Focus and scroll return to the original card. The dialog needs JavaScript. The 358 × 358 KK404 image has less detail than the other originals.

The stored release blocks remain unchanged to preserve their checksums and the original rollback. Disabling this plugin or reverting to 1.0.0 restores the old product links. Keep the plugin active. A later rebuild should retain the filter or render the preview buttons directly. The plugin upgrade requires no new page publication or menu changes.

## Published records

| Page | Approved source | Public page ID | URL |
| --- | ---: | ---: | --- |
| Accueil | 2511 | 6 | [Homepage](https://www.h2-evo.com/) |
| Santé | 2514 | 777 | [Santé](https://www.h2-evo.com/wellness-2/) |
| Applications | 2528 | 2528 | [Applications](https://www.h2-evo.com/applications/) |
| Naturopathie | 2521 | 2352 | [Naturopathie](https://www.h2-evo.com/naturopathie/) |
| Wellness | 2519 | 928 | [Wellness](https://www.h2-evo.com/wellness/) |
| Sport | 2517 | 872 | [Sport](https://www.h2-evo.com/sport-3/) |
| Gaming | 2523 | 2332 | [Gaming](https://www.h2-evo.com/gaming/) |

Six existing records received the matching approved block. Applications was published in place. The six replaced sources and three standalone component reviews (2503, 2507, 2509) moved to WordPress Trash after the signed-out checks passed. Their shared components appear on the homepage. WordPress can empty Trash automatically. Commit `2eba59a` preserves the source for those inputs. The three unrelated drafts were left in place. The separate Services review 2513 was already in Trash.

## Rebuild and verify from PowerShell

From the repository root, use PHP 8.3 CLI, PowerShell 7.5+, Python with Requests and Beautiful Soup, and the [review prerequisites](../site/README.md). Supply `-Php` to either PowerShell build script if needed.

```powershell
.\hosted\Build-Site.ps1
python -B .\hosted\test_site.py
.\hosted\release\Build-Release.ps1
Invoke-WebRequest -Uri 'https://www.h2-evo.com/wp-content/uploads/2024/07/Picture3.png' -MaximumRedirection 0 -OutFile .\.local\Picture3.png
python -B .\hosted\release\test_header.py
php -n .\hosted\release\test_home.php
python -B .\hosted\release\test_previews.py
Get-FileHash -LiteralPath .\.local\h2evo-navigation.zip -Algorithm SHA256
python -B .\hosted\release\check_public.py
```

The first build creates the historical inputs in `.local/site`. The release build checks the seven approved SHA-256 hashes, converts preview links to public URLs, writes the fallback blocks to `.local/production` and packages only the allowlisted plugin files in `.local/h2evo-navigation.zip`. It performs no site writes. The offline photo test checks all 24 buttons at two screen sizes. Use `--php` to pass the PHP executable if needed. The public check compares anonymous responses to the release baseline, including URLs, page IDs, styles, section order, headings, images, contact form, navigation, photo controls and card links. Intentional CMS changes can cause baseline differences. No test message is sent.

### Measure the public header and photo buttons

The [live layout rules](header-layout.json) cover the signed-out homepage after the server-side transformations. Run this static check with the skill's Python dependencies installed. It measures the header, logo, menu and four photo controls at 390 and 1280 px. Check the report for blocked resources. The local interaction tests above exercise JavaScript separately.

```powershell
$skill = '.\.agents\skills\wordpress-site-delivery'
python -B "$skill\scripts\measure_layout.py" 'https://www.h2-evo.com/' --allow-public `
    --contract .\hosted\release\header-layout.json --out .\.local\live-header.json
if ($LASTEXITCODE) { throw 'Inspect the layout check and network results.' }
```

The deployed 1.2.1 archive had SHA-256 `CE20F85201FA4AFA92C72AB5B73DF029724DE41612CCD0B4E2D73D725D1D37BD`. A fresh ZIP can differ because of filesystem timestamps. Compare its eleven entries with the reviewed source before using it. To upgrade this existing plugin on an approved site, use **Extensions → Ajouter → Téléverser une extension**, upload the generated ZIP, check both names and both versions and replace only the intended installation. Keep a prior archive for rollback and run the anonymous checks again. The release and recovery controls in Tools are separate operations.

## Deployment record and rollback

The WordPress installer accepted the locally built H2-Evo Navigation plugin. Activation registers the menu integration and an administrator screen. It leaves page and menu records untouched. On [Tools → H2-Evo](https://www.h2-evo.com/wp-admin/tools.php?page=h2evo-release), **Vérifier et sauvegarder** checked the domain, permissions, active homepage, existing permalinks, templates, Nav item IDs and reviewed blocks. It saved a non-autoloaded copy of the relevant WordPress page fields, Elementor settings and menu items. **Publier les 7 pages et mettre à jour Nav** rechecked the snapshot, updated each target with the WordPress API and verified the results. The six old Elementor layouts are no longer in active builder mode. The plugin preserves their existing Elementor data.

The release is specific to the approved inputs and the listed page and menu IDs. The saved state prevents repeating publication. A subsequent release needs its own reviewed inputs, plan and backup. Keep a separate database and uploads backup as part of regular site maintenance.

For an authorized rollback, open **Outils → H2-Evo** and use **Restaurer les pages et le menu précédents**. Restoration checks for intervening page or menu edits and stops on disagreement. Compare changes first if the guard fires. The restore returns Applications to draft, restores the old content, Elementor metadata, templates and menu, and leaves the homepage assignment on 6. Recover any needed review drafts separately from **Pages → Corbeille** while available. Never empty Trash as part of rollback. Check the public pages and contact form again.
