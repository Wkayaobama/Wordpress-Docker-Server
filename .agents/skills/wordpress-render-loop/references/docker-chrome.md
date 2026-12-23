# Docker Desktop recovery and Chrome handover

Use the [diagnosis](#diagnose-before-changing-state) for a failing engine, the [recovery](#recover-only-the-affected-layer) for confirmed storage or startup faults, or skip directly to the [Chrome handover](#hand-the-verified-page-to-chrome) when Docker is healthy. These examples use PowerShell on Windows with Docker Desktop running Linux containers. The public H2-Evo website is hosted separately.

## What happened in this exercise

| Direct observation | What it established |
| --- | --- |
| The local page trace worked before the disposable install. During setup Windows reported zero free bytes on C:. Docker could list containers, but removal failed with a read-only filesystem error on containerd's metadata database. | The Docker storage layer could no longer complete writes. A listing or an old healthy badge did not prove the engine could create, remove or persist data. Exhaustion coincided with the fault. The logs do not establish which process filled the drive. |
| Freeing a small amount of scratch space did not restore writes. The operator approved clearing npm's download cache, which held about 13 GB. | Enough space returned for recovery. The npm cache was a local opportunity to recover space, separate from the Docker failure. No installed project packages were removed. |
| The first Desktop restart timed out. WSL reported that the data disk could not detach. Docker's bootstrap mentioned filesystem creation and refused a device still in use. | Further startup attempts were stopped. No manual format, factory reset, distribution unregister or volume prune was performed. A recognizable filesystem signature alone cannot establish integrity. |
| Only Docker's WSL distribution was running at the shutdown check. A temporary compressed copy of the stopped Docker data disk was made and tested. An overlapping Desktop startup could not attach the disk. | Wait for the copy to release the source disk before starting Desktop. The tested archive was temporary and removed after service recovery. No restore from that archive was tested. There is no retained VM backup from this exercise. |
| Desktop started. The original database and WordPress containers were started in that order. The two other containers reached healthy status and later received separate stop events. | The later stop events were respected. The failed exercise was removed by its exact generated project label. After rerunning the exercise both temporary projects had zero matching containers, networks and volumes. |
| The original page 2 returned the same stored block digest, no builder data and the same guest heading counts as before. A second, isolated run completed the Atomic and PHP paths. | The tested local page and the Docker write lifecycle recovered. No claim is made about unrelated data integrity or hosted production state. |

## Diagnose before changing state

Record the time, exact project, running container IDs, statuses, port, first failing operation and last known good page response. Keep records private. Avoid printing environment values, raw API headers, application passwords or full container inspections. Skip unresponsive commands rather than spawning multiple hanging clients.

```powershell
$project = 'h2evo'
Get-PSDrive -PSProvider FileSystem | Select-Object Name,Used,Free
docker context show
docker desktop status
docker version
docker ps -a --format '{{.ID}} {{.Names}} {{.Status}}'
docker compose -p $project ps
docker compose -p $project port wp 80
docker system df
wsl.exe --list --verbose
Get-ChildItem -LiteralPath "$env:LOCALAPPDATA\Docker\wsl" -Recurse -Filter *.vhdx |
    Select-Object FullName,Length,LastWriteTime
```

The Docker disk can live on a different volume. Check Desktop's actual disk location. `docker system df` summarizes Docker objects. It does not report remaining physical space on Windows. The script's early free-space guard covers the filesystem holding the scripts only. For startup failures inspect the Docker Desktop troubleshooting view and local backend logs for a timestamped transition, disk attachment error or timeout. Do not publish those logs.

| Symptom | Discriminating check | Action |
| --- | --- | --- |
| Missing named pipe, engine 500, Desktop stuck starting | Compare Desktop status, current context and server section of `docker version` | Diagnose engine startup before changing WordPress or credentials. |
| Containers visible, writes fail as read-only | Check host disk, Docker data location and metadata errors | Pause builds, downloads and retries. Free verified expendable data with approval. |
| WordPress loads, MCP returns HTML or 401 | Confirm home URL, port, canonical REST route and identity | Resolve the endpoint or credential in the private client. A restart alone will not repair authentication. |
| MCP lists tools, page structure fails | Compare post ID, status, edit mode and stored Elementor data | A valid WordPress block page can have no Elementor tree. See [loopback checks](loopback.md). |
| HTML is correct, visible page differs | Compare guest and signed-in views, cached CSS, blocked requests, scripts, fonts and measured widths | Follow the [hosted diagnosis](hosted-debugging.md). Do not republish the page as a diagnostic step. |

## Recover only the affected layer

1. **Restore space first.** Inspect specific expendable caches. Use the package manager, with the owner's permission, after verifying the path. In this incident the operator approved the following Windows npm operation. This discards cached downloads and may require network access on the next install. Skip it on a healthy machine or if offline use matters. See [npm cache commands](https://docs.npmjs.com/cli/v11/commands/npm-cache/).

```powershell
$cache = ([string](npm.cmd config get cache)).Trim()
if ($LASTEXITCODE -or $cache -ne (Join-Path $env:LOCALAPPDATA 'npm-cache')) { throw 'Review the cache location.' }
# Only after this cache has been identified and its removal approved
npm.cmd cache clean --force --cache "$cache"
Get-PSDrive -PSProvider FileSystem | Select-Object Name,Free
```

2. **Coordinate downtime.** Capture active services and confirm the impact on other projects. With authorization, try a [normal Desktop restart](https://docs.docker.com/reference/cli/docker/desktop/restart/) once. A healthy restart can skip the remaining WSL steps.

```powershell
docker desktop restart --timeout 100
docker desktop status
docker version
```

3. **If shutdown hangs**, stop retries and reconcile active workloads. A [forced Desktop stop](https://docs.docker.com/reference/cli/docker/desktop/stop/) can interrupt writes. Use it only when the operator has accepted that impact. The following recovery branch refuses a global WSL shutdown if another distribution is listed. [WSL shutdown](https://learn.microsoft.com/en-us/windows/wsl/basic-commands#shutdown) affects the whole WSL VM. Check for other active work even if the distribution list looks familiar.

```powershell
docker desktop stop --force --timeout 40
if ($LASTEXITCODE) { throw 'Confirm Desktop is stopped before proceeding.' }
$active = @(wsl.exe --list --running --quiet | ForEach-Object {
    ($_ -replace "`0",'').Trim()
} | Where-Object { $_ })
if ($LASTEXITCODE -or @($active | Where-Object { $_ -ne 'docker-desktop' }).Count) {
    throw 'Other WSL work or unknown state. Coordinate recovery first.'
}
if ($active.Count -eq 1 -and $active[0] -eq 'docker-desktop') { wsl.exe --shutdown }
wsl.exe --list --verbose
```

4. **Protect the data disk.** Before retrying a failed attachment, follow [Docker's backup and restore instructions](https://docs.docker.com/desktop/settings-and-maintenance/backup-and-restore/). Confirm Desktop and the disk are offline. Use private storage with sufficient space, preferably a separate drive. Keep the original untouched. Verify the copy, close the copying tool and avoid simultaneous startup. A VM disk can contain client databases, credentials, uploads and other applications. Never put it in Git or attach it to a ticket. If the disk is missing, requests formatting, still fails to attach or shows filesystem damage, stop and preserve it for qualified recovery.
5. **Resume existing services.** After resolving the attachment issue, start Desktop, check the engine, compare the pre-incident inventory and start only the previously active containers that are still meant to run. `start` preserves existing containers. A fresh `up`, bootstrap or installer can create new state and hide a wrong project or missing volume.

```powershell
docker desktop start --timeout 120
if ($LASTEXITCODE) { throw 'Inspect engine and disk attachment before retrying.' }
docker ps -a --format '{{.ID}} {{.Names}} {{.Status}}'
# Use only in the reference checkout after comparing names and IDs
docker compose -p h2evo start db
docker compose -p h2evo ps
```

Wait for database health. If the database fails readiness, inspect its redacted diagnostics and stop. Then run `docker compose -p h2evo start wp`, wait for both services to become healthy and verify `docker compose -p h2evo port wp 80`. For temporary resources only, follow the [project-scoped cleanup](rehearsal.md#failure-and-recovery). Check for later operator actions instead of blindly replaying the original inventory.

## Hand the verified page to Chrome

Use the persistent sandbox for an interactive handover. The disposable lab dismantles its port on exit. A URL from an old run will not work. A local Chrome window and a guest browser trace do not establish a hosted deployment.

**Tested readiness command.** Run from the reference repository with Chrome, Python and the [trace dependencies](../SKILL.md) installed. Choose the intended public page ID from WP-CLI first. The script checks the local home, page, MCP identity, original HTML, guest DOM and stable tracked fields. `--chrome-handoff` requires the Chrome channel, disables fallback to bundled Chromium and prints the verified guest URL as JSON. Diagnostic progress goes to stderr.

```powershell
$ErrorActionPreference='Stop'
$skill = '.\.agents\skills\wordpress-render-loop'
$pageId = 2
$port = 8092
$json = python -B "$skill/scripts/trace.py" --project h2evo --port $port --page-id $pageId --config .local/mcp.json --chrome-handoff
if ($LASTEXITCODE) { throw 'Readiness check failed. Leave Chrome closed.' }
$review = ($json -join [Environment]::NewLine) | ConvertFrom-Json
$uri = [uri]$review.reviewUrl
if (!$review.observedFieldsStable -or $review.wp.id -ne $pageId -or
    $uri.Scheme -ne 'http' -or $uri.Host -ne '127.0.0.1' -or $uri.Port -ne $port -or
    $uri.UserInfo -or $uri.Query -or $uri.Fragment -or $review.browser.Count -ne 2 -or
    @($review.browser | Where-Object { $_.channel -ne 'chrome' -or $_.overflow -gt 1 }).Count) {
    throw 'Unexpected page or browser. Review the trace.'
}
$review.browser | Format-Table channel,version,width,h1,rawH1,overflow,blocked
$uri.AbsoluteUri
```

The recovery check returned `http://127.0.0.1:8092/sample-page/` and Google Chrome 159.0.8154.113. At 390 and 1280 CSS px it found one H1 in the response and one in the DOM, 48 px tall, with no horizontal overflow. Two requests were blocked at each width by the restricted browser. This proves basic rendering for the observed page. The check did not identify the blocked resources or establish complete visual fidelity.

**Optional operator handover.** This is a manual follow-up, separate from the automated run. Inspect the URL above. Use a fresh Chrome Guest window and paste only that URL, or open it from the same PowerShell session with the command below. Close any existing Incognito windows first if an isolated session is required. Never pass the MCP JSON, cookies, Basic header or preview token to Chrome. Incognito does not import the Playwright context and is not the same as an authenticated wp-admin preview.

```powershell
$chrome = Join-Path $env:ProgramFiles 'Google\Chrome\Application\chrome.exe'
if (!(Test-Path -LiteralPath $chrome) -or !$uri.IsLoopback -or $uri.Port -ne $port -or
    $uri.Scheme -ne 'http' -or $uri.Host -ne '127.0.0.1' -or $uri.UserInfo -or
    $uri.Query -or $uri.Fragment -or $uri.AbsoluteUri -cne $review.reviewUrl) {
    throw 'Check the local Chrome location and verified guest URL.'
}
Start-Process -FilePath $chrome -ArgumentList @('--incognito','--new-window',$uri.AbsoluteUri)
```

In Chrome check the final address, page identity, absence of the admin toolbar, Network document response, CSS and font requests, then compare Elements and Computed values at the measured widths. Check breakpoint edges, keyboard order, menus and any zoom dialog. [Chrome Device Mode](https://developer.chrome.com/docs/devtools/device-mode/) and [Playwright emulation](https://playwright.dev/python/docs/emulation) approximate devices. Record actual hardware testing separately. For a draft, use a separately authenticated session and a CMS-generated preview. Never publish a draft just to make the guest handover work.
