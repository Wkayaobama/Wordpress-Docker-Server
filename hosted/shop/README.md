# H2-Evo shop drafts

Boutique (2567) and Générateur portable KK402 PRT (2565) are unpublished WordPress Pages on the hosted H2-Evo site. Each uses Elementor Canvas and one Custom HTML block. The [shop](https://www.h2-evo.com/?page_id=2567&preview=true) links to the [portable model](https://www.h2-evo.com/?page_id=2565&preview=true) through **Voir la fiche**. The product links back to Boutique. **Acheter maintenant** opens the existing [Contact page](https://www.h2-evo.com/contact/). There is no checkout or form submission.

## Rebuild privately

From the checkout root use PowerShell 7.5+, PHP 8.3 CLI, Python with Beautiful Soup and Playwright, and installed Chrome. Set `$php` to the executable path if necessary. The first two steps cache existing public assets for offline review. The generator and tests do not write to WordPress.

```powershell
$php = 'php'
.\hosted\Build-Catalogue.ps1 -Php $php
if (!(Test-Path .\.local\Picture3.png)) {
    Invoke-WebRequest -Uri 'https://www.h2-evo.com/wp-content/uploads/2024/07/Picture3.png' -OutFile .\.local\Picture3.png -MaximumRedirection 0
}
& $php -n .\hosted\shop\build.php 2567 2565
if ($LASTEXITCODE) { throw 'Review the draft build.' }
python -B .\hosted\shop\test_shop.py 2567 2565
if ($LASTEXITCODE) { throw 'Review the failing width or link.' }
Start-Process -FilePath .\.local\shop\index.html
```

Pass the gallery ID first and product ID second. Omitting both IDs builds only the two standalone previews. The WordPress exports and comparison screenshots stay in `.local/shop`. Keep the two current draft IDs separate from the seven-page release and the disposable practice lab.

## Review and update

- [components.php](components.php) shares the menu, images, zoom controls and footer. It uses the four [catalogue records](../catalogue/models.json) without their legacy links. The shop header uses a snapshot of [menu destinations](../site/menu.json). New page IDs do not inherit the production plugin’s dynamic menu and photo controls. Zoom uses native popovers and a checkbox, with no global script or plugin edit.
- [portable.json](portable.json) contains the French copy. The supplied presentation shows the same case photo on page 1. Page 5 lists 3 V, 2 L/min and 40 × 25 × 36. It gives no explicit model code or dimension unit. Confirm the model-specific values and unit before publication. Other models have no product pages in this revision.
- Verify the target ID, title, template and **Brouillon** status before editing. Save the previous block privately and compare with the current revision. Replace the single block in the WordPress code editor with its matching `.wp.html`, then save the draft and return to visual mode. Never paste the standalone review HTML into the CMS.
- Reopen both drafts, check the gallery at 390, 768 and 1280 px, and test all zoom controls, the two draft links, the purchase link and the existing Contact form without sending a message. Anonymous visitors should receive 404 for the two drafts.
- A future release needs approved public links in both directions in place of `preview=true`, plus a decision on navigation. To undo a draft edit, restore that page’s prior revision. Leave the existing homepage, gallery, product pages, forms and menu untouched.
