# Wordpress-Docker-Server

H2-Evo is the first site in this repository. [Production deployment and rollback](hosted/release/README.md) covers the seven original pages and the WordPress Nav menu. [Boutique and the portable generator](hosted/shop/README.md) covers the two additional public pages, their reusable components and link checks. Git and Docker are separate from the hosted WordPress deployment.

## Practice locally

Run `.\lab.ps1` in PowerShell 7.5+ on Windows to create or resume a separate WordPress lab on `127.0.0.1:8093`. Run `.\lab.ps1 help` for the commands. The [practice guide](lab/README.md) walks through setup, an Elementor Atomic page, a reusable PHP component edit, WP-CLI inspection, Chrome checks and stopping without losing work.

## Focused WordPress skills

For an interrupted local installation, start with [Docker diagnosis, recovery and Chrome handover](.agents/skills/wordpress-render-loop/references/docker-chrome.md). For a working sandbox, follow the [MCP, WP-CLI and browser trace](.agents/skills/wordpress-render-loop/references/loopback.md) or the [two-page disposable rehearsal](.agents/skills/wordpress-render-loop/references/rehearsal.md). The rehearsal runs an Atomic document and a PHP export on separate WordPress pages.

- [WordPress Render Loop](.agents/skills/wordpress-render-loop/SKILL.md) compares WP-CLI, the WordPress MCP Adapter, Elementor and the rendered page. It distinguishes local experiments from the actual hosted deployment.
- [WordPress Responsive Components](.agents/skills/wordpress-responsive-components/SKILL.md) explains the H2-Evo design decisions and includes two runnable PHP page compositions with shared components, responsive checks and a reproducible regression.

## Reuse this workflow on another site

The [WordPress Site Delivery skill](.agents/skills/wordpress-site-delivery/SKILL.md) contains a standalone PHP example, PowerShell scripts, a single-page HTML inventory and a Playwright layout checker. Its sample runs locally without WordPress or credentials. Start a Codex session in this repository and ask `$wordpress-site-delivery to audit the current header and catalogue, measure the grid and propose changes before deployment.` To take the skill to another repo, copy the entire `.agents/skills/wordpress-site-delivery` directory, including its four sample assets.

From the checkout root, use PowerShell 7.5+, PHP 8.3 CLI, Python 3.10+ and Chrome or Playwright Chromium.

```powershell
$skill = '.\.agents\skills\wordpress-site-delivery'
python -m venv .venv
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install beautifulsoup4 playwright
# Skip the next line if Chrome is installed
& $py -m playwright install chromium
& "$skill\scripts\Test-Workflow.ps1" -Python $py -Screenshots
Start-Process -FilePath .\.local\site-delivery\preview.html
```

The script renders twice, checks for identical output, inventories the HTML and measures the layout at five widths. Inspect `.local/site-delivery/layout.json` and `inventory.json`. Adapt copies of [example.json](.agents/skills/wordpress-site-delivery/assets/example.json) and [layout.json](.agents/skills/wordpress-site-delivery/assets/layout.json) using `-Data` and `-Contract`. Keep rule files outside the output directory. Pass `-Php` if the executable is outside PATH.

| Task | Guide |
| --- | --- |
| Inventory a page, preserve existing components and turn design decisions into checks | [Design rules](.agents/skills/wordpress-site-delivery/references/design-rules.md) |
| Measure dimensions, grids, fonts, gaps and collisions, including 12 H2-Evo widths | [Layout checks](.agents/skills/wordpress-site-delivery/references/layout-audit.md) |
| Reproduce the PHP builds, preview pages, CMS menu, logo, zoom and rollback | [PHP and PowerShell](.agents/skills/wordpress-site-delivery/references/php-powershell.md) |
| Connect the Docker sandbox to MCP and inspect Atomic support with WP-CLI | [Elementor, Codex and Claude Code](.agents/skills/wordpress-site-delivery/references/elementor-mcp-cli.md) |
| Compare existing hosting, child theme deployment and a Linux VPS | [Foxdrive and hosting](.agents/skills/wordpress-site-delivery/references/foxdrive-and-hosting.md) |

The H2-Evo release plugin is specific to its reviewed records and domain. A new project needs its own target mapping, credentials and change approval. The GitHub checkpoint excludes private files, backups, credentials and downloaded media.

## Review the assembled site

The [review workflow](hosted/site/README.md) reproduces the approved inputs locally. The old draft IDs have been retired. Use the [release build](hosted/release/README.md) for production blocks. Use PowerShell 7.5 or later and PHP 8.3 CLI. The first build downloads the existing public media and review fonts.

```powershell
.\hosted\Build-Site.ps1
Start-Process -FilePath .\.local\site\index.html
```

The commands below still build the earlier standalone components. For the versions with navigation use the generated files inside `.local/site/`.

## Review the catalogue

Run from the repository root in PowerShell 7.5 or later with PHP 8.3 CLI. The first build needs internet access for product photos and fonts.

```powershell
.\hosted\Build-Catalogue.ps1
Start-Process -FilePath .\.local\H2Evo-Catalogue.html
```

The [hosted workflow](hosted/README.md) covers the editable WordPress draft, verification and rollback. [Product data](hosted/catalogue/models.json), [PHP components](hosted/catalogue/components.php) and [page-scoped CSS](hosted/catalogue/catalogue.css) produce one Custom HTML block for Elementor Canvas. The hosted draft uses H₂-Evo blue and the site's existing Forminator form. The offline comparison has a disabled sample form.

To run the responsive checks, install Google Chrome and use a Python environment with Playwright. These commands use a project-local environment.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install playwright
.\.venv\Scripts\python.exe .\hosted\test_catalogue.py
```

## Review the presentation and services pages

The [presentation and service drafts](hosted/README.md#presentation-and-services) share the catalogue's layout and typography. They reuse one reversible text and media component for an illustration, a video and a sport slideshow.

```powershell
.\hosted\Build-Sections.ps1
.\.venv\Scripts\python.exe .\hosted\test_sections.py
Start-Process -FilePath .\.local\presentation.html
Start-Process -FilePath .\.local\services.html
```

## Optional local WordPress environment

Use Docker Desktop in Linux container mode with Docker Compose v2 and PowerShell 7.5 or later. Run the following commands from this directory.

```powershell
.\apply.ps1
docker compose --project-name h2evo ps
Start-Process 'http://127.0.0.1:8092/wp-admin/'
```

The script creates local credentials in `.env` on first use. MySQL and WordPress keep their data in named volumes. WP-CLI installs Hello Elementor, activates the [child theme](theme/h2evo-child/style.css) and enables the Atomic Editor and Elementor MCP for the pinned local Elementor release. The local MCP client configuration in `.local/mcp.json` contains an application password encoded in an authorization header. Treat it as a password.

This sandbox expects `http://127.0.0.1:8092`. It does not copy the hosted site's database, uploads, form or pages. There is no need to run it for the hosted catalogue. To stop the local services and retain the volumes, run

```powershell
docker compose --project-name h2evo stop
```

## Checkpoint and recovery

The tag `h2evo-catalogue-v1` identifies the review source. To inspect that version without changing the current working tree, run

```powershell
git fetch origin --tags
git worktree add --detach ..\h2evo-catalogue-v1 h2evo-catalogue-v1
```

Git restores the source files. Use WordPress revisions for a saved draft. Keep credentials, generated HTML, private materials, archives and database exports out of version control.
