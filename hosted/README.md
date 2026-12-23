# H2-Evo catalogue and contact review

The first review covers four product cards and a contact section in French. It is designed for a separate **draft** at `www.h2-evo.com`. Keep the current homepage, navigation, hero, theme, media, product pages and form settings unchanged. The WPvivid package is a reference sample only.

## Build and review

Use PowerShell 7.5 and PHP 8.3 CLI from the project root. This generates static files without a local web server or Docker deployment.

```powershell
.\hosted\Build-Catalogue.ps1
```

If PHP is outside PATH, pass its full executable path to `-Php`. The build downloads only the four existing catalogue JPEGs and two Latin font families for the offline preview. It uses `.local/` as a private build directory.

| Output | Intended use |
| --- | --- |
| `.local/H2Evo-Catalogue.html` | Offline comparison. Use the two colour controls to compare warm neutrals with H2-Evo blue. Form delivery is disabled. |
| `.local/catalogue.wp.html` | WordPress block editor content for one draft using the Elementor Canvas template. It references the original WordPress media URLs and uses the existing Forminator shortcode once. |
| `.local/catalogue.wp.json` | Same content with the draft metadata. No credentials or production writes are included. |

The shared PHP renderer in [components.php](catalogue/components.php) creates a card for each entry in [models.json](catalogue/models.json) and the contact block. All [styles](catalogue/catalogue.css) are scoped to `#h2v-catalogue`. PHP runs during generation. No executable PHP is added to a WordPress page. The hosted fragment relies on the existing site fonts with local fallbacks. The warm review palette uses darker bronze text for legibility.

## Hosted workflow

1. Sign into the existing WordPress dashboard normally. Complete the site's Cloudflare verification. Keep passwords, browser cookies and session tokens out of Git and chat.
2. Check the hostname and search Pages for `H2-Evo | Générateurs et contact` and `gamme-et-contact`. Reuse the existing review draft if it belongs to this project. Stop if the match is published, ambiguous or contains unrelated edits. Preserve a copy of any existing draft before updating it.
3. In the WordPress page editor, set the template to **Elementor Canvas** (Elementor canevas). Open **Options → Code editor** and paste the complete contents of `.local/catalogue.wp.html` into the content area of the review draft. For an update, replace the previously generated block once. Use **Save draft** (Enregistrer le brouillon) and **Preview in a new tab**. Return to the visual editor when finished. The saved page should contain one Custom HTML block. The hosted editor uses the existing shortcode and requires no Elementor metadata writes, Atomic migration or theme switch.
4. Verify the saved status and rendered layout before sharing the logged-in preview. Check the four links, one actual Forminator form (2395), labels, mobile widths, contrast, keyboard focus, CSS retention and absence of any duplicate site header. Avoid sending a test enquiry. A draft should be unavailable to anonymous visitors.
5. If WordPress sanitises the block, stop and review the result. Do not change account permissions, disable a security plugin or put the style rules into a global stylesheet. Keep any failed draft unpublished.
6. Roll back by reverting this draft to its saved revision or moving just a newly created review draft to the WordPress trash. The Reading settings and original front page remain untouched.

## First hosted review

The saved draft uses the blue palette. At 320 and 390 CSS pixels the catalogue has one column, at 768 it has two, and at 1024 and 1440 it has four. The signed-in preview rendered the four original photos and one Forminator form with four visible fields. The contact link reached the form. No enquiry was sent. A guest request to the preview returned HTTP 404. The public homepage retained its original page ID and had no catalogue block.

The catalogue and detail page title say `KK404 GMG`, but the destination heading says `KK404 GMT`. Preserve the catalogue name for the review and confirm before any editorial change to that page.

## Acceptance tests

With Python, Playwright and Chrome installed, run the offline component checks after the build.

```powershell
python .\hosted\test_catalogue.py
```

These check the 320, 390, 768, 1024 and 1440 pixel layouts in both palettes, the contact link, image fit, original product links and the draft payload. They also produce desktop, tablet and mobile captures. The offline form stands in for Forminator. Its live markup and validation require an authenticated WordPress preview.

To compare a rebuild with the first reviewed block, run `Get-FileHash .\.local\catalogue.wp.html -Algorithm SHA256`. The expected digest for `h2evo-catalogue-v1` is `7C65F7E3CBD0A32529CE367C781FE14C4C6DB052D18601F0FEE9CF4ABF44311E`. The digest covers the markup and stylesheet, including image URLs. The images and the existing WordPress form can change independently.
