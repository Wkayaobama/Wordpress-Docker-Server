# Foxdrive patterns for an existing host or a Linux VPS

Use the first path when WordPress is already running under a hosting provider. Use the second for a fresh, operator-managed installation. Installing Docker locally does not grant access to the hosted WordPress site.

The script names below refer to the **separate Foxdrive source tree**. They describe one implementation. This skill does not bundle the client’s assets, authentication helpers or deployment snapshots. Run examples only in the corresponding project after verifying its target. The H2-Evo project uses different commands and a different theme.

## Existing WordPress site

### Establish a read-only baseline

The hosted helpers use PowerShell 7.5 on Windows. They pin a particular HTTPS origin, theme and page structure. Changing just the URL leaves the other checks bound to the original site.

| File under `hosted/` | What to reuse |
| --- | --- |
| `Import-FoxdriveCredential.ps1` | For an approved Windows account, restrict file access, reject linked files, validate the intended admin origin, protect fields with current-user DPAPI and verify a separate encrypted cache by rereading it. The original input remains sensitive. |
| `Connect-Foxdrive.ps1` | Confirm the expected login form, keep the session in memory, prevent redirects to unfamiliar origins and stop on a challenge or rejected login. Use the host’s supported interactive flow when required. |
| `WordPress-Session.ps1` | Restrict requests to the intended origin and specific resource families. Use WordPress REST authorization for the current session. Its write helper permits media uploads and new draft pages only. |
| `Disconnect-Foxdrive.ps1` | Use the normal logout action, confirm that the dashboard now redirects to sign-in and dispose of the session. |

Do not store credentials, authentication headers, local connection files or raw editor responses in the repository. An encrypted cache tied to a Windows account is not a portable deployment secret.

With the original project already configured and access authorized, run from the Foxdrive root. The site check makes no theme, page, media or cache changes.

```powershell
$session = & .\hosted\Connect-Foxdrive.ps1
try {
    . .\hosted\WordPress-Session.ps1 -Session $session
    $site = Invoke-FoxdriveRest '/settings?_fields=page_on_front'
    $theme = Invoke-FoxdriveRest '/themes?status=active&_fields=stylesheet,template'
    $page = Invoke-FoxdriveRest "/pages/$($site.page_on_front)?context=edit&_fields=id,status,slug,modified_gmt"
    [pscustomobject]$page | Select-Object id, status, slug, modified_gmt
    $theme | Select-Object stylesheet, template
    & .\hosted\Invoke-FoxdriveGalleryRelease.ps1 -Session $session -Mode Check
} finally {
    & .\hosted\Disconnect-Foxdrive.ps1 -Session $session
}
```

For a new site, record the selected homepage ID, published slug, active child and parent, editor type, menu links, languages and the two sections surrounding the insertion point. Check the existing template’s native header and footer before adding either. Treat labels such as “preview” as editorial text. Verify publication status and the actual front-page assignment separately.

### Build and measure a gallery without replacing the homepage

1. `Sync-FoxdriveMedia.ps1` checks the active child theme and validates filenames and slugs from `fleet.json`. It matches each attachment by slug. Multiple matches stop the run. Missing items trigger uploads, so this step needs media-write authorization. It checks the returned URL, alt text and generated image size and records the attachment ID and local hash in `media.json`. The local hash alone does not verify remote bytes.
2. `hosted/wp-content/themes/blocksy-child/functions.php` registers a shortcode and renders attachment images with unique control IDs, responsive sizes and translated labels. Retain the current site’s unrelated hooks. Never transplant another client’s role, login, recovery or permission filters.
3. Give an explicit shortcode precedence over automatic insertion. Check both the raw page content and the Elementor document. The automatic hook runs once on the real front page, immediately before a reviewed Elementor container, outside the editor. A missing anchor is a reason to inspect the layout again.
4. This solved a real duplication bug. The draft had its own shortcode because the front-page hook did not run there. Promotion activated both paths. Count the rendered gallery after promotion, even when the signed-in draft looked correct.
5. The gallery stylesheet loads only where needed and uses the theme’s container width. Its version follows the stylesheet modification time. Keep the surrounding sections in normal document flow.

Foxdrive’s measured layout is a starting example. Recalculate from the destination site’s container and spacing tokens. Let `W` be the track’s inner width and `g` the measured gap.

| Viewport | Gallery calculation |
| --- | --- |
| Above 960 px | Narrow tile width `(W − 2g) / 4`. A wide tile spans two units. One wide tile plus two narrow tiles and two gaps fills the track. Height uses `clamp(280px, 28.5vw, 410px)`. |
| 641–960 px | Two equal tiles of width `(W − g) / 2`, with height `36vw`. |
| Up to 640 px | Tile width `88%`, leaving a hint of the next item. Height uses `clamp(216px, 65vw, 360px)`. |

Scope horizontal scrolling to the track. Compute each step from the next tile’s rendered edge so mixed widths still align. Hide controls when overflow is at most one pixel. Use `cover` for thumbnails and `contain` in the full-size viewer. Test keyboard focus, arrows, Escape, the first and last items, and reduced motion.

The preview renderer loads the actual PHP gallery with minimal local WordPress stand-ins. The Python builder checks eight images and both languages’ alternative text, then produces a standalone example and a separate draft fragment. The build fetches public fonts and selected assets, so building requires network access even though the completed preview can be opened offline.

```powershell
$php = (Get-Command php -CommandType Application | Select-Object -First 1).Source
& $php -n -l .\hosted\wp-content\themes\blocksy-child\functions.php
if ($LASTEXITCODE) { throw 'PHP lint failed.' }
python -B .\hosted\preview\build.py $php
if ($LASTEXITCODE) { throw 'Preview build failed.' }
Start-Process -FilePath .\hosted\previews\Foxdrive-Homepage-Preview.html
```

### Keep the hero reversible

- `New-FoxdriveHeroVideo.ps1` accepts the supplied 1920 × 1080 source. It crops the upper 1920 × 900 region and scales to 1600 × 750, leaving room for the existing vehicle navigation. It preserves the original, refuses to overwrite the derivative, removes audio and metadata, encodes H.264 with fast start, then probes for one video stream. Re-measure the crop and text clearance for new footage.
- `New-FoxdriveVideoPreview.ps1` searches drafts and published pages by exact title, rejects ambiguous matches and returns an existing page without rewriting it. If missing, it checks the original front page, verifies or uploads the video and creates a separate draft. An interrupted creation can leave an incomplete draft. Inspect it before resuming.
- `Set-FoxdriveVideoDraft.ps1` validates the source and target documents, their states, section count, anchor order and video attachment. It drops cached widget HTML, retains original section IDs and order, preserves the existing image as fallback and inserts one extras container before the anchor. It rechecks draft status before saving and rereads the result.
- That last helper used a version-specific internal Elementor save action on a dedicated draft. Prefer the supported editor or an available official MCP tool on a compatible document. Replacing a page’s raw post content does not reliably update an existing Elementor layout.
- `preview/hero-controls.html` scopes preview framing to the selected page, leaves the background non-interactive and provides a 44 px play/pause control. Verify muted inline playback, fallback imagery and the reduced-motion pause. Check that text, booking links and controls clear each other on phones.

For a separate approved rotation, switch between the existing published variants in **Settings → Reading**. Verify the selected homepage, language routes, Home links, browser title and sharing title. Reusing the existing pages avoids multiplying clones. The child theme’s menu and SEO filters were specific to the original variants.

### Release checks and recovery

`Invoke-FoxdriveGalleryRelease.ps1` recognizes only the reviewed homepage variants and two child-theme files. It compares normalized theme hashes after removing carriage returns and trimming trailing whitespace. It hashes the raw homepage separately. Unknown file changes stop deployment. An already-matching target skips the write.

| Mode | Effect and boundary |
| --- | --- |
| `Check` | Reports live file states, local approval matches and homepage hash. It does not perform all deployment checks. |
| `Deploy` | Verifies backups, preserves the original file prefix, checks page content, placement and media, then rechecks the front page. Writes CSS before PHP, rereading each file. |
| `RefreshCache` | Refreshes only the two homepage paths using that installation’s cache plugin. Use after confirming the files are correct and stale output remains. |
| `RestorePrevious` | Recovers only the verified earlier gallery PHP. That revision can reintroduce the duplicate on the video homepage. |
| `Restore` | Restores original PHP before CSS. The script blocks full removal on the homepage that depends on the shortcode. |

The original host allowed the WordPress theme editor. The two saves are separate operations. If a response is uncertain, read back both files before retrying. Prefer a versioned release over an authorized SSH or Git deployment when available. Keep rollback copies private and verify that a restore is possible before a write.

Visit each public language route signed out. Verify the original neighboring sections, exactly one gallery, expected photo count, working booking link, accessible viewer and the appropriate hero variant. Sample desktop, mobile and reduced motion. Foxdrive’s review used 1440 × 900 and 390 × 844, plus a reduced-motion pass at 1200 px.

## Fresh Linux VPS or cloud server

### Local and production responsibilities

- `apply.ps1` checks Compose and the Docker engine, validates configuration quietly, starts MySQL and WordPress, waits for health, runs a disposable WP-CLI job and discovers the published loopback port. Apache inside the WordPress container serves requests. Local Docker port forwarding needs no extra reverse proxy.
- `scripts/bootstrap.sh` installs WordPress only when missing. First install disables search indexing and enables pretty permalinks. The script installs the selected Elementor version when absent and activates it if inactive. An already-installed version is reported, so inspect it for compatibility. Check the public indexing setting deliberately before launch.
- `connect-mcp.ps1` is a separate local authorization step. It preserves an existing project configuration and otherwise enables Atomic and MCP through WP-CLI before generating a private client configuration. An existing file is not proof of a working connection. See [Elementor MCP and CLI](elementor-mcp-cli.md).
- `docker-compose.production.yml` resets the WordPress host port and exposes only Caddy on ports 80 and 443 for web traffic. Caddy terminates HTTPS and proxies to `wp:80`. MySQL remains private. Separate volumes persist the database, WordPress files and proxy state. Use unique project names and private settings per environment.

### Transfer and validate

Provision a Linux server with the provider’s console. Register the public SSH key, verify the server fingerprint independently, test the deployment account, restrict SSH to trusted sources and allow HTTP and HTTPS. Check both IPv4 and IPv6 DNS records when present. Install Docker Engine and Compose with support for the overlay’s `!reset` syntax. The Foxdrive project specified Compose 2.24.4 or newer.

Use PowerShell locally. Set `$server` to the verified SSH destination and `$keyPath` to the approved private key path. Transfer only reviewed scaffold files. This example assumes a fresh destination directory and a clean source checkout.

```powershell
$bundle = Join-Path ([IO.Path]::GetTempPath()) ("scaffold-" + [guid]::NewGuid() + ".tar.gz")
git archive --format=tar.gz --output=$bundle HEAD -- docker-compose.yml docker-compose.production.yml apply-production.sh .env.production.example config/Caddyfile config/php.conf.ini scripts/bootstrap.sh scripts/enable-mcp.php scripts/create-mcp-credentials.php
if ($LASTEXITCODE) { throw 'Scaffold packaging failed.' }
scp.exe -i $keyPath -o IdentitiesOnly=yes $bundle "${server}:~/scaffold.tar.gz"
if ($LASTEXITCODE) { throw 'Transfer failed.' }
ssh.exe -i $keyPath -o IdentitiesOnly=yes $server
```

The next commands are **Linux shell commands on the server**. Use a new unoccupied project directory. Set the private production file through the host’s secret-management process before validating.

```sh
umask 077
mkdir "$HOME/foxdrive" || exit 1
tar -xzf "$HOME/scaffold.tar.gz" -C "$HOME/foxdrive" || exit 1
cd "$HOME/foxdrive" || exit 1
cp -n .env.production.example .env.production
# Populate .env.production privately before continuing.
sudo sh ./apply-production.sh --check
```

`--check` validates Compose settings, domain, certificate email and placeholder credentials. It cannot prove DNS, TLS or site health. After deployment authorization, `sudo sh ./apply-production.sh` validates Caddy, waits for the services, runs bootstrap and checks both `home` and `siteurl` against the HTTPS origin. A mismatch requires a separate migration. It enables MCP, starts Caddy and checks public REST over HTTPS. Client authorization remains separate.

The scaffold does not transfer a hosted database, uploads, active child theme or existing pages. Plan those explicitly for migrations. The older `backup.ps1` only dumps MySQL. Use a protected, restore-tested database and file backup instead of assuming the scaffold or a dump alone is sufficient.

### Isolated proxy test

From the full Foxdrive checkout, `pwsh -NoProfile -File .\tests\test-production.ps1` starts a disposable Compose project with fresh volumes and loopback ports. It trusts a temporary Caddy CA for this test, verifies HTTPS, redirects and administrator routing, discovers authenticated MCP tools and reads a synthetic draft. It repeats bootstrap, restarts services and confirms the draft and application-password identities survived. Cleanup targets the generated test project only. Keep retained failure artifacts private. Public DNS, public certificate issuance and production data migration still need independent verification.
