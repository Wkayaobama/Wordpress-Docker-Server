# H2-Evo production release

The [live homepage](https://www.h2-evo.com/) and [Applications](https://www.h2-evo.com/applications/) display the published designs. Use those URLs in place of old review links. Page 6 remains the WordPress front page. The active theme remains Hello Elementor Child. The seven pages use Elementor Canvas with one editable Custom HTML block each. The navigation plugin reads the existing WordPress menu at render time.

## Edit the three custom links

In [Appearance → Menus](https://www.h2-evo.com/wp-admin/nav-menus.php), open **Nav**. Expand **Applications**, then edit the URL of the relevant **Lien personnalisé** in place. Save the menu. Check both the dropdown and the matching card on Applications in a signed-out window.

| Menu label | Item ID | Public path at release |
| --- | ---: | --- |
| Wellness | 1704 | `/wellness/` |
| Sport | 1702 | `/sport-3/` |
| Gaming | 2371 | `/gaming/` |

The plugin matches these card destinations by menu item ID. Deleting and recreating a link changes its ID. If an item must be replaced, update the mapping in [menu.php](h2evo-navigation/menu.php) to match. The card photographs, titles and descriptions remain page content. Menu labels and ordering follow Nav. Other theme pages using Nav also reflect menu changes.

The parent **Applications** opens the landing page. The arrow opens a separate submenu. Escape closes it. Contact scrolls to the form on the homepage and opens `/contact/` on other pages. Deactivating the plugin leaves the published blocks’ fallback links in place, without the CMS dropdown or card synchronization.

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
Get-FileHash -LiteralPath .\.local\h2evo-navigation.zip -Algorithm SHA256
python -B .\hosted\release\check_public.py
```

The first build creates the historical inputs in `.local/site`. The release build checks the seven approved SHA-256 hashes, converts preview links to their public URLs, writes the fallback blocks to `.local/production` and packages only the seven plugin files in `.local/h2evo-navigation.zip`. It performs no site writes. The public check compares anonymous responses to the release baseline, including URLs, page IDs, styles, section order, headings, images, contact form, navigation and card links. Intentional CMS changes can cause baseline differences. No test message is sent.

## Deployment record and rollback

The WordPress installer accepted the locally built H2-Evo Navigation plugin. Activation registers the menu integration and an administrator screen. It leaves page and menu records untouched. On [Tools → H2-Evo](https://www.h2-evo.com/wp-admin/tools.php?page=h2evo-release), **Vérifier et sauvegarder** checked the domain, permissions, active homepage, existing permalinks, templates, Nav item IDs and reviewed blocks. It saved a non-autoloaded copy of the relevant WordPress page fields, Elementor settings and menu items. **Publier les 7 pages et mettre à jour Nav** rechecked the snapshot, updated each target with the WordPress API and verified the results. The six old Elementor layouts are no longer in active builder mode. The plugin preserves their existing Elementor data.

The release is specific to the approved inputs and the listed page and menu IDs. The saved state prevents repeating publication. A subsequent release needs its own reviewed inputs, plan and backup. Keep a separate database and uploads backup as part of regular site maintenance.

For an authorized rollback, open **Outils → H2-Evo** and use **Restaurer les pages et le menu précédents**. Restoration checks for intervening page or menu edits and stops on disagreement. Compare changes first if the guard fires. The restore returns Applications to draft, restores the old content, Elementor metadata, templates and menu, and leaves the homepage assignment on 6. Recover any needed review drafts separately from **Pages → Corbeille** while available. Never empty Trash as part of rollback. Check the public pages and contact form again.
