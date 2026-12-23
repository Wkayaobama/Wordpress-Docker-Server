# Disposable exercise with a real WordPress server

Run this only when a local test installation is appropriate. It starts MySQL and Apache, downloads Elementor, creates a temporary local user and an application password, writes synthetic pages and publishes them **inside a new loopback project**. It then tears down that project's containers, network and volumes. It accepts no existing project name, host, credentials or production URL. It does not deploy a site or test a remote proxy.

For repeated practice across sessions, use the [persistent PowerShell lab in the repository](https://github.com/Wkayaobama/Wordpress-Docker-Server/tree/main/lab). From that checkout run `.\lab.ps1` to create or resume the two pages on port 8093. `.\lab.ps1 stop` preserves the practice files and Docker volumes.

## PowerShell

Use a local Linux-container Docker engine with Compose v2, Python 3.10+, Requests, Beautiful Soup, Playwright and Chrome or Playwright Chromium. The optional PHP portion needs the companion skill and PHP 8.3 CLI. The first run can download large images and a plugin. Verify free space on the Docker storage drive as well as the source drive. The helper's 2 GiB source-drive guard is only an early warning. It cannot predict image downloads or validate the Docker virtual disk.

```powershell
$loop = '.\.agents\skills\wordpress-render-loop'
$design = '.\.agents\skills\wordpress-responsive-components'
$py = 'python'
docker context show
docker compose version
docker system df
Get-PSDrive -PSProvider FileSystem | Select-Object Name,Free
# Once in the intended virtual environment
& $py -m pip install requests beautifulsoup4 "playwright>=1.41"
# If Google Chrome is unavailable
& $py -m playwright install chromium
```

Choose one run. For just the Elementor exercise use `& $py -B "$loop/scripts/rehearsal.py" --disposable`. To also compare a separate PHP-generated page, use the following from the checkout root. Only supply the trusted, reviewed example. Its filename and structural checks cannot establish that arbitrary HTML is safe.

```powershell
php -n "$design/scripts/build.php" .local/component-review
if ($LASTEXITCODE) { throw 'Fix the component build first.' }
& $py -B "$loop/scripts/rehearsal.py" --disposable --overview .local/component-review/overview.wp.html
if ($LASTEXITCODE) { throw 'Check the last successful phase and confirm project cleanup.' }
```

## Follow both writers

1. [sandbox.yaml](../scripts/sandbox.yaml) pins WordPress 7.1.4 with Apache and PHP 8.3, MySQL 8.4.13 and WP-CLI 2.12.0. Docker allocates a host port on 127.0.0.1. [rehearsal.py](../scripts/rehearsal.py) chooses a random project name, checks for collisions and supplies generated credentials in memory. It uses the packaged Compose file with new volumes. The CLI shares the WordPress files and database. This is separate from H2-Evo's local port 8092.
2. WP-CLI installs WordPress and Elementor 4.4.0 and enables Atomic and MCP with version-specific PHP classes in the test site. Check the installed version before adapting those calls. The Basic header is captured by the caller and never sent to the browser. Anyone with Docker administrator access can inspect container state. Treat the environment as private.
3. The client requests the available design resources and the `e-heading` schema. It creates an empty draft via `elementor-create-page` and reads its returned `id`. For later requests that integer goes into `post_id`. The template is Canvas. The CLI checks the draft, mode and template independently.
4. The draft receives a proposed widget with `xml_structure` set to `<e-heading configuration-id="title"/>`. The matching `element_config.title` contains a literal heading and `tag` of `h1`. The first `elementor-build-composition` uses `dry_run=true`. Compare the tracked state, then apply once with `dry_run=false`. Inspect the newly assigned `root_element_ids` and reread that subtree with `include_content=true`. Expect one root and a changed tree digest. A stable digest says nothing about unobserved metadata or revision history.
5. Publish only that synthetic document with `elementor-publish-document`. Compare the saved tree with the MCP root structure and verify the known heading in both the anonymous HTML and visible DOM. Inspect overflow, root identity and any blocked requests at 390 and 1280 px. The script compares state again after the browser checks.
6. The optional second page uses a separate WordPress draft from the companion skill's exact block, via `wp post create -`. WP-CLI sets the Canvas template, checks the normalized bytes and inactive builder mode, then publishes that local page. Verify that the widget API correctly identifies the non-builder page, the SVGs survive, four cards form the expected columns, an anchor moves keyboard focus and Space opens a disclosure. A different anonymous or restricted CMS role may sanitize the same export.

For Workshop the trace also compares the four saved card titles returned by WP-CLI with the initial response and visible headings at both widths. Look for `titlesMatched` in the browser results.

This is a deliberately small test of two rendering paths. It does not exercise a Pro license, a visual editor sign-in, publication of an existing customer page, remote credentials, CDN caching or a physical phone. For a real change, review a draft with its owner before the scoped release decision. Do not transfer the automatic publication step to an existing site.

## Recorded run

The first disposable attempt stopped when host storage ran out. After [Docker recovery](docker-chrome.md) a new isolated run completed both paths on WordPress 7.1.4 with Elementor 4.4.0 and the Twenty Twenty-Five theme. The negotiated MCP protocol was 2025-11-25 with 36 tools. These are observations from this run. IDs, versions, counts and ports are not cross-site requirements.

| Local test | WP-CLI and MCP | Browser at 390 and 1280 CSS px |
| --- | --- | --- |
| Atomic draft → local publication | Page 5, Canvas, one root, active builder mode. Dry run left observed fields unchanged. The subtree returned the requested heading. The stored tree digest was unchanged across publication. | The heading matched in initial HTML and visible DOM. One H1, zero horizontal overflow and two blocked requests at each width. The blocked resources were not identified. |
| PHP export → separate local publication | Page 9, Canvas, exact normalized block digest, no Elementor data, recognized non-builder response. | Both illustrations survived. Four cards formed one column then four. Keyboard navigation opened the first disclosure. No horizontal overflow or blocked requests. |

The exercise used a fresh local administrator and real WordPress writes. The browser received only ordinary guest requests. Repeating the trial creates another isolated site. Inspecting the pending draft in wp-admin, editing a previously published Atomic document and testing a production release remain separate workflows.

## Failure and recovery

A timeout, tool error, invalid schema, lost browser dependency or missing image means that stage was not verified. Keep the last successful phase and the printed project name. First check the file version, port, Docker space and readiness. Avoid retrying a write to the same live page on a transport failure.

If Docker stops responding, assume cleanup may be incomplete. Recover the engine with the operator's approval, especially if other projects are running. Verify the temporary name against the original run. The following example refuses names outside the generated format. Inspect the listed resources before removing anything. The two example environment values only let Compose parse the file for cleanup.

```powershell
$lab = Read-Host 'Temporary project name printed by this run'
if ($lab -cnotmatch '^wploop[0-9a-f]{16}$') { throw 'Unexpected lab name.' }
$label = "label=com.docker.compose.project=$lab"
docker ps -a --filter $label --format '{{.Names}} {{.Status}}'
docker volume ls --filter $label
docker network ls --filter $label
```

After confirming that these belong only to the failed exercise, run in a fresh PowerShell session with `$lab` and `$loop` set as above.

```powershell
if ($lab -cnotmatch '^wploop[0-9a-f]{16}$') { throw 'Unexpected lab name.' }
$env:LOOP_DB = 'cleanup-only'
$env:LOOP_ROOT = 'cleanup-only'
try {
    docker compose -p $lab -f "$loop/scripts/sandbox.yaml" --profile tools down --volumes
    if ($LASTEXITCODE) { throw 'Cleanup incomplete.' }
} finally {
    Remove-Item Env:LOOP_DB,Env:LOOP_ROOT -ErrorAction SilentlyContinue
}
```

Repeat the filtered inventory. Check previously running services independently. Never prune the engine, remove another project's volumes or reset Docker Desktop as a substitute for a scoped cleanup.
