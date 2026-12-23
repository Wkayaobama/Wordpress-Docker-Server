# WordPress practice lab

Use [lab.ps1](../lab.ps1) from the checkout root in PowerShell 7.5+ on Windows. The first run creates a private WordPress installation at `http://127.0.0.1:8093`. Later runs reuse it. H2-Evo on port 8092 and hosted sites are outside this exercise.

## First run

Start Docker Desktop with Linux containers and a local context. Use Docker Compose 2.24.4+ for the port override. Install Python 3.10+ and Google Chrome. Docker supplies PHP and WP-CLI. Allow room for the database and image downloads on the Docker storage drive. The first install needs internet access.

```powershell
docker compose version
docker system df
Get-PSDrive -PSProvider FileSystem | Select-Object Name,Free

# Skip the environment setup if your current Python already has these packages.
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install requests beautifulsoup4 "playwright>=1.41"

.\lab.ps1
.\lab.ps1 inspect
.\lab.ps1 open
```

`inspect` prints the actual WP-CLI queries and results, including the home URL, versions and page IDs. `open` verifies both pages as a guest before opening them in your desktop Chrome. If you used the virtual environment, reactivate it in each new shell or pass `-Python .\.venv\Scripts\python.exe` to the launcher.

| Page | How it is made | What to inspect |
| --- | --- | --- |
| [Field notes](http://127.0.0.1:8093/field-notes/) | Elementor MCP creates a Canvas draft. The lab checks the Atomic heading schema, dry-runs the composition, saves it once, reads it back and publishes locally. | Look for the single “Field journal” heading. Compare the builder mode and root count with Workshop. |
| [Workshop](http://127.0.0.1:8093/workshop/) | PHP renders shared components. WP-CLI stores the overview as one Custom HTML block on a separate Canvas page. | Compare the four cards on desktop with the single column on mobile. Follow the first link, then press Tab and Space to open a tip. |

For [local wp-admin](http://127.0.0.1:8093/wp-admin/) use `lab_editor`. Run `.\lab.ps1 password` only when ready to paste the generated password. It replaces your clipboard contents. Clear the clipboard after login. The launcher talks to MCP directly and does not register a server in an external editor.

## Repeat this drill

1. Run `.\lab.ps1 start` to resume and `.\lab.ps1 inspect` to identify the pages. Verify the home address ends in `:8093`.
2. Edit `.local\wp-lab\components\content.json`. In `grid.cards[0].title` change “The frame” to “The morning frame”. Save and close the file.
3. Build and inspect the local previews. Refresh the WordPress Workshop page now. It should still show the old title.

```powershell
.\lab.ps1 build
Start-Process -FilePath .\.local\wp-lab\preview\overview.html
Start-Process -FilePath .\.local\wp-lab\preview\catalogue.html
```

4. Apply the change and refresh Workshop. The title should change there while Field notes stays intact. Run `apply` again to see “Workshop already matches”. Restore the title in the JSON and apply once more to undo the exercise.

```powershell
.\lab.ps1 apply
.\lab.ps1 check
$report = Get-Content -Raw .\.local\wp-lab\report.json | ConvertFrom-Json
$report.workshop.browser | Select-Object width,overflow,workshop
.\lab.ps1 stop
```

`build` runs PHP in a temporary container without network access and tests both layouts at 11 widths each. Edit `components.php` and `components.css` in the same working folder to practise component changes. Keep four cards for these tests. The catalogue is a file preview only.

`apply` rebuilds and tests first. It writes only Workshop, then checks the running site. If someone has edited the saved block, compare it with the local source before continuing. If WordPress holds an edit lock, close the editor and let the lock expire. A failed browser check after a write does not automatically revert the write.

`check` compares WP-CLI and MCP with the anonymous server HTML and the Chrome DOM at 390 and 1280 CSS pixels. It checks page identity, headings, overflow, Workshop card titles, column count and keyboard interaction. These are emulated widths. The report records the last successful run.

## Preserve the lab

- `.\lab.ps1 help` lists the commands. `stop` stops only this project's WordPress and MySQL containers. `start` retains the volumes, page IDs and editable files.
- Keep the ignored `.local\wp-lab` directory with this checkout. `state.dpapi` contains credentials protected by your Windows account. Keep the same account and machine. Docker administrators can inspect the containers. Git saves the scaffold, while your practice edits stay local.
- To identify this project's containers, run `$project = Get-Content .\.local\wp-lab\project` followed by `docker ps -a --filter "label=com.docker.compose.project=$project"`. If port 8093 is occupied or the volumes are missing, check the project and Docker context before taking action. See [Docker recovery and Chrome handover](../.agents/skills/wordpress-render-loop/references/docker-chrome.md).
- For a one-time installation that removes its own volumes, follow the separate [disposable rehearsal](../.agents/skills/wordpress-render-loop/references/rehearsal.md).
