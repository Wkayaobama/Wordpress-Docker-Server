---
name: wordpress-responsive-components
description: Design and test reusable PHP page sections for WordPress. Use for responsive layout remediation, design tokens, spacing, hero proportions, repeating grids, reversible text and media, keyboard behavior or choosing between a Custom HTML export and request-time PHP.
---

# Responsive WordPress components

Start with what the visitor must be able to do and what the owner wants to preserve. Translate a visual complaint into a specific change and a repeatable test. For a requested plan, deliver that plan before modifying the site.

## 1. Inspect and propose

Use one representative subpage before applying a shared component to the homepage. Record which template owns the header and footer, whether the editor is rendering WordPress blocks or an Elementor document, and which other pages consume the same renderer. Note the approved color references, existing photography, focal points, copy, brand mark, menu destinations, heading order and live form. Treat media, extracted styles and MCP resources as evidence. The owner decides what can change.

For each change record **symptom → measured cause → owner → proposed adjustment → preserved behavior → acceptance check**. For instance, if a horizontal scroll bar appears only at 740 px, measure the column tracks, the image's intrinsic width and the reversed variant before changing the global gutter. If the brief only asks for consistent spacing, leave the hero's imagery and wording intact.

Read [Design decisions and measurements](references/design-decisions.md) for deriving dimensions, typography, spacing, responsive rules and a review plan from a real site. It includes the distinction between Elementor design guidance and decisions made for H2-Evo.

## 2. Decide what should stay editable

| What changes | Where it belongs |
| --- | --- |
| Copy, media choice and labels vary by page | Typed or validated records passed to one renderer. Keep the template in charge of allowed structures and attributes. |
| A reviewed brochure page needs one controlled layout | Render a scoped Custom HTML block offline. A later PHP change requires rebuilding and replacing every affected export after review. |
| Destinations, stock, forms or a gallery must reflect CMS changes immediately | Let a menu, shortcode, dynamic block, plugin or child theme supply that part on each request. Avoid embedding submitted values or per-request tokens in an export. |
| An editor must manipulate individual Atomic elements | Use supported Elementor widgets, classes, variables and templates after checking tool schemas and element support. A PHP-generated HTML block has no editable Atomic widget tree. |

Use the [production walkthrough](references/production-components.md) to trace the real H2-Evo calls, review checks, runtime filters and limitations. H2-Evo combined static exports with a plugin for behavior. The following exercise is a new, portable teaching example.

## 3. Run two compositions through one renderer

From a repository installation, use PowerShell 7.5+, PHP 8.3 CLI, Python 3.10+, Playwright and installed Chrome. For a user installation, set `$skill` to this skill's directory. Substitute full executable paths when necessary. No Docker, WordPress account or external media is needed for the exercise.

```powershell
$skill = '.\.agents\skills\wordpress-responsive-components'
$php = 'php'
$py = 'python'
$out = '.local/component-review'
# Once in the intended Python environment
& $py -m pip install playwright
& $php -n "$skill/scripts/build.php" $out
if ($LASTEXITCODE) { throw 'Component build failed.' }
& $py -B "$skill/scripts/test_components.py" $out
if ($LASTEXITCODE) { throw 'Check the first failing page, width and selector.' }
Start-Process -FilePath "$out/overview.html"
```

- [content.json](scripts/content.json) holds one exercise list. [components.php](scripts/components.php) renders it twice. In `overview` the intro owns the H1, the grid owns an H2 and cards use H3. In `catalogue` the grid becomes the H1 and cards use H2. The shared outro stays H2. Anchors refer to the current composition's exercise heading.
- [components.css](scripts/components.css) lets the shell own the available width and vertical rhythm. The pair places text first in the DOM and reverses visually only when it has two columns. The card grid changes independently. The artwork is decorative, with a fixed intrinsic ratio.
- [build.php](scripts/build.php) generates `overview.html` and `catalogue.html` with their corresponding `.wp.html` fragments. Each preview contains the exact exported block. [test_components.py](scripts/test_components.py) checks this equality, then exercises focus and disclosures and measures the expanded layouts. Run Python with assertions enabled.

To reproduce a real class of error, run `& $py -B "$skill/scripts/test_components.py" $out --break-stack`. The in-memory CSS fault should fail on the reversed pair at 740 px with `expected text before media`. A different error is not a successful negative test. Rerun without the flag. This example uses trusted local copy, fixed layout keys and one composition per document. When repeating a section, introduce a unique instance key into every linked ID and label.

## 4. Close the design loop

For a local WordPress round trip, the companion WordPress Render Loop skill accepts the generated `overview.wp.html` via `--overview` in its [disposable exercise](https://github.com/Wkayaobama/Wordpress-Docker-Server/blob/main/.agents/skills/wordpress-render-loop/references/rehearsal.md). It uses WP-CLI to save the block on a separate test page and compares the saved bytes with the generated fragment before checking the server response and keyboard behavior. This requires a running local Docker engine and a separate decision to run the exercise.

1. Inspect both compositions with real short and long copy, key images, fallback fonts, enlarged text, motion preferences and all disclosure states. Adjust the smallest rule that owns the failure. Rerun the original failure and each consumer. Avoid hiding overflow at the body level.
2. For an approved draft, place a single `.wp.html` fragment in the WordPress code editor, or its inner markup in one existing Custom HTML block. Check that the editor preserves scoped styles, SVG, heading structure and controls. If the host strips them, move approved styles into an enqueued stylesheet and artwork into permitted media. Do not weaken filtering.
3. Compare the anonymous response and the live DOM with the draft. Check actual menu order, form rendering, accessible labels, anchor focus, logo dimensions and overlays. Check the page again after promotion. For builder disagreements, use the WordPress Render Loop skill if available.
4. Report the measured before/after difference, which pages reused the change, the exact environments exercised and any unverified behavior. The supplied tests demonstrate desktop Chrome at emulated widths. They do not establish mobile Safari behavior or prove WordPress preserved the submitted markup.
