# H2-Evo homepage, services and navigation

These are unpublished review pages built with PHP and saved as a single Custom HTML block on Elementor Canvas. WordPress stores the generated output. Rebuilding locally never changes a hosted page. There is no global theme hook, plugin change, shared WordPress block or automatic deployment.

## Build and test

Use PowerShell 7.5+, PHP 8.3 CLI, Python, Playwright and Google Chrome. Run from the project root. If PHP is outside PATH, pass its executable path with `-Php`.

```powershell
.\hosted\Build-Site.ps1
Start-Process -FilePath .\.local\site\index.html
python .\hosted\test_site.py
Get-FileHash .\.local\site\*.wp.html -Algorithm SHA256
```

The local index links the previews and shows the generated source. Keep the images and video alongside the pages. The local form is a placeholder. The WordPress homepage and catalogue each render Forminator 2395 once. The other pages link to the existing Contact page. Local and hosted menus use public destinations. To compare the drafts, open their individual WordPress previews while signed in.

## Review map

| Source key | WordPress review title | Menu target |
| --- | --- | --- |
| accueil | H2-Evo \| Accueil | `/` |
| esthetique | H2-Evo \| Services | `/beauty/` |
| sante | H2-Evo \| Santé | `/wellness-2/` |
| sport | H2-Evo \| Sport | `/sport-3/` |
| wellness | H2-Evo \| Wellness | `/wellness/` |
| naturopathie | H2-Evo \| Naturopathie | `/naturopathie/` |
| gaming | H2-Evo \| Gaming | `/gaming/` |
| catalogue | H2-Evo \| Générateurs et contact | Standalone review |
| presentation | H2-Evo \| Présentation | Standalone review |
| services | H2-Evo \| Esthétique et sport | Standalone review |

Contact leads to `#contact` on the homepage and `/contact/` elsewhere. The shared [menu data](menu.json) preserves the existing service destinations. The [header](components.php) uses a native disclosure below 1000 px and appears once on each draft. Each page has its own scoped stylesheet. The original three reviews retain their existing body markup. The builder checks that the content from the first section onward is unchanged.

The homepage reuses the introduction, facts, About, model grid, video, sport slideshow and contact components. Its hero uses the three existing images, a five-second slide interval, half-second fades, a pause control and a still image with reduced motion. The height ranges from 330 to 480 CSS pixels under normal text sizing. The appointment link is inside the hero and scrolls to the form. The treatment video starts on request.

The [six service records](services.json) use a shared layout, the existing photos and concise French draft copy. Review the copy against the original pages before any release. The drafts omit the old promotional popups, long medical and performance claims and third-party background playback. The homepage retains its original figures and health wording for visual review. No clinical or factual validation is implied.

## Save a revision safely

1. Build and inspect the local previews. Use the title and slug in the matching `.local/site/<key>.wp.json` to find the single intended draft in WordPress. Stop on a published match, conflicting edit or uncertain identity.
2. Preserve the previous block and WordPress revision. For the earlier three pages the local index also provides the pre-navigation block. Check the stored code for manual edits. Skip a block that already matches the build.
3. In the WordPress code editor, replace the single block with `.local/site/<key>.wp.html`. Use Elementor Canvas and **Save draft**. Never append a second copy. Return to the original editor mode afterwards.
4. Check the signed-in preview, header links, small-screen toggle, images, hero controls, contact anchor and unique form. Check the preview is unavailable as a guest and the original homepage is unchanged. No test enquiry is needed.
5. To roll back, restore that draft's previous revision or saved block. A newly created draft can stay unpublished or be moved to Trash. No homepage selection or existing published page needs to change.

The offline checks exercise ten pages at 320, 390, 768, 1024 and 1440 px. They check unique IDs, navigation links, the mobile disclosure, overflow, expected content counts and loaded images. The homepage's real form requires a signed-in WordPress preview.
