# H2-Evo shop

[**Boutique**](https://www.h2-evo.com/boutique/) (2567) and [**Générateur portable KK402 PRT**](https://www.h2-evo.com/generateur-portable-kk402-prt/) (2565) are published WordPress Pages. Each uses Elementor Canvas with one Custom HTML block. Only the KK402 PRT card links to a product page. All four photos enlarge without leaving Boutique. The product page links back to the gallery, and **Acheter maintenant** opens the [homepage Contact section](https://www.h2-evo.com/#contact) (form 2395). There is no checkout.

## Rebuild and verify

Use PowerShell 7.5+, PHP 8.3 CLI, Python with Requests, Beautiful Soup and Playwright, and installed Chrome. From the checkout root, supply the full path to PHP if necessary. The first two steps cache public assets. The build and tests do not write to WordPress.

```powershell
$php = 'php'
.\hosted\Build-Catalogue.ps1 -Php $php
if (!(Test-Path .\.local\Picture3.png)) {
    Invoke-WebRequest -Uri 'https://www.h2-evo.com/wp-content/uploads/2024/07/Picture3.png' -OutFile .\.local\Picture3.png -MaximumRedirection 0
}
& $php -n .\hosted\shop\build.php --public
if ($LASTEXITCODE) { throw 'Review the shop build.' }
python -B .\hosted\shop\test_shop.py --public
if ($LASTEXITCODE) { throw 'Review the failing width or link.' }
Start-Process -FilePath .\.local\shop\index.html
python -B .\hosted\shop\check_public.py
if ($LASTEXITCODE) { throw 'Inspect the public shop and menu.' }
```

`--public` generates canonical links in both exported blocks and leaves the JSON payloads in draft status as a safeguard. The offline previews link to each other using local filenames. Open `.local/shop/index.html` to review the pages or copy a block. Without arguments the build updates only the standalone previews. For a separate pair of future drafts, pass their actual gallery and product IDs instead of `--public` to the build and offline test. Those exports contain signed-in preview links. Regenerate with `--public` and check the actual WordPress slugs before publishing.

## Components and content

- [components.php](components.php) shares the header, photos, zoom controls and footer. It reads the four [catalogue records](../catalogue/models.json) and discards the legacy model links. Zoom uses native popovers and a checkbox. The existing six galleries retain their original WordPress plugin behavior.
- [introduction.json](introduction.json) supplies the lead and four topics. The study link cites a [meta-analysis of six studies](https://www.frontiersin.org/journals/nutrition/articles/10.3389/fnut.2024.1328705/full) measuring post-exercise antioxidant potential. That result is distinct from a reduction in oxidative stress. The research covered several forms of hydrogen exposure and did not evaluate this generator.
- [portable.json](portable.json) holds the product copy. The supplied presentation shows the same portable case on page 1. Page 5 lists 3 V, 2 L/min and 40 × 25 × 36. It omits the model code and dimension unit. The product page attributes the figures to the presentation and identifies the unit as unconfirmed. The owner confirmed that the electrolysis electrodes are titanium-free. No comparative purity figures were supplied. Keep this material specification separate from outlet gas composition.

## Publication and recovery

1. The release reused both draft IDs. Save private copies of the current blocks and menu order before any future change. Compare each block to the version under review. Preserve intervening CMS edits.
2. The two drafts were updated in the WordPress code editor, reopened and checked against the exports, then published together through **Pages → Actions groupées → Modifier → État → Publié**. Only the two shop pages were selected. Future edits to a published page become visible when saved. Use separate drafts when another review is needed.
3. **Appearance → Menus → Nav** contains the actual Boutique page as item 2573, directly before Contact. Keep the three Applications children in place. The seven earlier pages use the dynamic menu plugin. The two shop pages render a snapshot from [menu.json](../site/menu.json) plus Boutique. Both headers and buttons use `SHOP_CONTACT` in components.php. Regenerate their blocks if those destinations change. The original seven-page build and its hashes remain separate.
4. Check desktop, tablet and mobile layouts, then follow **Boutique → Voir la fiche → Acheter maintenant**. Verify the Contact form without sending a message. Check the return link and the magnifiers. The [public checker](check_public.py) uses anonymous requests. The [original release checker](../release/check_public.py) compares the seven earlier pages with their saved release artifacts while accounting for the new menu entry.
5. To undo only a copy change, restore the relevant page revision with permanent links. For a full rollback, remove only the Boutique item from Nav, return the two pages to draft together and restore the original blocks if needed. Keep preview URLs off public pages. Verify that the original menu and galleries still work.
