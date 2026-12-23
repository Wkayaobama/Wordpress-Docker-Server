# H2-Evo homepage, services and navigation

These are unpublished WordPress Pages built with PHP and saved as a single Custom HTML block on Elementor Canvas. WordPress stores the generated output. Rebuilding locally never changes a hosted page. There is no global theme hook, shared WordPress block or automatic deployment.

The block editor shows HTML and CSS by design. Use **Prévisualiser** to inspect the rendered page. The separate Post Type Switcher 4.0.1 editor warning on WordPress 6.2.16 cleared after deactivating that plugin site-wide. It remains installed. No draft was converted between post types. Check [the maintainer’s compatibility notes](https://wordpress.org/support/topic/wp-6-2-gutenberg-block-editor-error/) before considering reactivation.

## Build and test

Use PowerShell 7.5+, PHP 8.3 CLI, Python, Playwright and Google Chrome. Run from the project root. If PHP is outside PATH, pass its executable path with `-Php`.

```powershell
.\hosted\Build-Site.ps1
Start-Process -FilePath .\.local\site\index.html
python .\hosted\test_site.py
Get-FileHash .\.local\site\*.wp.html -Algorithm SHA256
```

The local index links the previews and shows the generated source. Keep the images and video alongside the pages. The local form is a placeholder. The WordPress homepage and catalogue each render Forminator 2395 once. The other pages link to the existing Contact page. Sign in to WordPress to follow the Applications review links.

## Review map

| Source key | WordPress review title | Menu target |
| --- | --- | --- |
| accueil | H2-Evo \| Accueil | `/` |
| esthetique | H2-Evo \| Services | `/beauty/` |
| sante | H2-Evo \| Santé | `/wellness-2/` |
| applications | H2-Evo \| Applications | `/applications/` (new draft 2528) |
| sport | H2-Evo \| Sport | `/sport-3/` |
| wellness | H2-Evo \| Wellness | `/wellness/` |
| naturopathie | H2-Evo \| Naturopathie | `/naturopathie/` |
| gaming | H2-Evo \| Gaming | `/gaming/` |
| catalogue | H2-Evo \| Générateurs et contact | Standalone review |
| presentation | H2-Evo \| Présentation | Standalone review |
| services | H2-Evo \| Esthétique et sport | Standalone review |

Contact leads to `#contact` on the homepage and `/contact/` elsewhere. The shared [menu data](menu.json) preserves the existing service destinations. The [header](components.php) uses a native disclosure below 1000 px and appears once on each draft. Each page has its own scoped stylesheet. The original three reviews retain their existing body markup. The builder checks that the content from the first section onward is unchanged.

The shared header has six links. **Applications** opens a separate Page with its own [French copy](applications.json) and [layout](applications.css). Three cards reuse the Wellness, Sport and Gaming service photos. Each links to its respective review. [Review routing](review.php) uses local HTML files offline and WordPress preview IDs 2528, 2519, 2517 and 2523 when signed in. Other page destinations retain their public URLs, including Services at `/beauty/`.

Before publication, confirm the four public paths in [menu.json](menu.json), remove their preview overrides from `reviewLink`, update the link expectations in the tests and rebuild all pages. Check that no guest-facing link contains `preview=true`. This build is for draft review only.

The homepage reuses the introduction, facts, About, model grid, video, sport slideshow and contact components. The [first-person biography](biography.json) appears once at `#qui-suis-je`, between About and the generator models. Its wording is a personal account for review before publication. The hero uses the three existing images, a five-second slide interval, half-second fades, a pause control and a still image with reduced motion. The height ranges from 330 to 480 CSS pixels under normal text sizing. The appointment link is inside the hero and scrolls to the form. The treatment video starts on request.

The [six service records](services.json) use a shared layout, the existing photos and concise French draft copy. Review the copy against the original pages before any release. The drafts omit the old promotional popups, long medical and performance claims and third-party background playback. The homepage retains its original figures and health wording for visual review. No clinical or factual validation is implied.

## Save a revision safely

1. Build and inspect the local previews. Use the title and slug in the matching `.local/site/<key>.wp.json` to find the single intended draft in WordPress. Stop on a published match, conflicting edit or uncertain identity.
2. Preserve the previous block and WordPress revision. For the earlier three pages the local index also provides the pre-navigation block. Check the stored code for manual edits. Skip a block that already matches the build.
3. In the WordPress code editor, replace the single block with `.local/site/<key>.wp.html`. If editing directly inside the Custom HTML block, omit the outer WordPress block comments. Use Elementor Canvas and **Enregistrer le brouillon**. Never append a second copy. Return to the original editor mode afterwards.
4. Check the signed-in preview, header links, small-screen toggle, images, hero controls, contact anchor and unique form. Check the preview is unavailable as a guest and the original homepage is unchanged. No test enquiry is needed.
5. To roll back, restore that draft's previous revision or saved block. A newly created draft can stay unpublished or be moved to Trash. No homepage selection or existing published page needs to change.

The offline checks exercise eleven pages at 320, 390, 768, 1024 and 1440 px. They check unique IDs, navigation links, the mobile disclosure, overflow, expected content counts and loaded images. For screenshots at 390 and 1440 px, set `$env:H2EVO_SCREENSHOTS='1'` before the test. The homepage's real form requires a signed-in WordPress preview.
