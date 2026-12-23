# Wordpress-Docker-Server

H2-Evo is the first site in this repository. [Production deployment and rollback](hosted/release/README.md) covers the seven live pages and their WordPress Nav menu. Git and Docker are separate from the hosted WordPress deployment.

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
