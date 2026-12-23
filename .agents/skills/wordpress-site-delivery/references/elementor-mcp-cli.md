# Elementor MCP and WP-CLI

## Choose the interface from the site you actually have

| Observed surface | Use it for | Verify first |
| --- | --- | --- |
| WP-CLI in Docker or over authorized SSH | Repeatable core, plugin, theme and URL checks. Provisioning on a designated environment. | Container or installation path, WordPress home, environment type and user |
| WordPress MCP Adapter | Discovery of registered WordPress abilities and their schemas | Server URL, identity, allowed tools and exposed abilities |
| Elementor MCP | Reading and editing supported Elementor structures, classes and variables | Editor generation, widget types, supported actions and required permissions |
| Hosted admin with older Elementor | Draft pages, preview, WordPress menus and reviewed theme or plugin changes | Active theme, page type, current template, live URL, backup and approved scope |

The [WordPress MCP Adapter](https://github.com/WordPress/mcp-adapter) exposes abilities through MCP. Its default server includes discovery, schema lookup and execution. An adapter response alone says nothing about which Elementor operations are available. For a WordPress-only server, inspect the ability catalog before assuming the server can modify a layout.

The [Elementor connection guide](https://elementor.com/help/how-to-connect-elementor-to-an-ai-tool-using-mcp/) lists WordPress 6.8+ and Elementor Core and Pro 4.3.0+ for its documented setup. It describes **Elementor → Elementor MCP → Enable MCP access**. The generated connection prompt creates an application password and contains sensitive configuration. Use a dedicated account with only the rights required for the task. Keep credentials out of prompt histories, repository files, terminal output and screenshots. Revoke the particular password in the WordPress user profile when access ends.

For an Atomic workflow, check the actual editor mode before creating elements. The [Elementor editing guide](https://elementor.com/help/how-to-build-and-edit-your-site-using-elementor-mcp/) describes V4 Atomic elements and some supported V3 widgets. Avoid treating every widget as interchangeable. A site-wide V4 opt-in, global class change or conversion of an existing Elementor page needs its own scope assessment.

## Local reference from Wordpress-Docker-Server

These PowerShell commands assume the reference repository root with its Compose file and scripts. A standalone skill installation does not include the site stack. Replace the project, URL and service names together when adapting the example.

On an authorized local sandbox, `.\apply.ps1` initializes missing local settings, starts MySQL and WordPress and runs the WP-CLI bootstrap. It can install packages, activate a theme, enable Atomic and MCP and create an application password. Skip it for a read-only inspection of an existing site. The stack uses a Linux Apache container published on loopback. The CLI shares WordPress files and database connectivity with the web container. A container health check does not prove an authenticated MCP session works.

```powershell
# Provision only when the local sandbox is in scope.
.\apply.ps1
```

For inspection, use explicit repeatable arguments. The supplied Compose profile runs WP-CLI as a disposable process.

```powershell
$compose = @('compose','--project-name','h2evo','--file','compose.yaml','--env-file','.env')
docker @compose config --quiet
docker @compose ps
docker @compose port wp 80
$cli = $compose + @('--profile','tools','run','--rm','--no-deps','-T','wpcli','wp','--url=http://127.0.0.1:8092')
docker @cli core version
docker @cli option get home
docker @cli plugin get elementor --field=version
docker @cli theme list --status=active --fields=name,status,version
docker @cli option get page_on_front
docker @cli post list --post_type=page --fields=ID,post_status,post_name
```

Stop if the URL, project or expected target differs. Check `$LASTEXITCODE` after each native command in automation. The [WP-CLI command reference](https://developer.wordpress.org/cli/commands/plugin/get/) describes global target options. On authorized SSH, check the host and WordPress installation path before running any command that changes state. The hosted H2-Evo work used wp-admin, without remote WP-CLI.

### How the bootstrap is wired

- `compose.yaml` binds WordPress to `127.0.0.1:8092` by default, uses named data volumes and mounts a child theme and CLI scripts. `apply.ps1` validates Compose silently and waits for healthy services. It reuses an existing private `.env`. Avoid printing fully interpolated Compose output.
- `scripts/bootstrap.sh` checks the local URL before installation, verifies an existing database home, sets pretty permalinks on first installation, checks the pinned Elementor 4.4.0 version and activates the Hello Elementor child theme. This reference depends on a specific loopback port in several files. Changing `WP_PORT` alone leaves guards and the credential check inconsistent.
- `scripts/enable-mcp.php` checks for Elementor’s `Opt_In` and `McpSettingsController` classes before using `opt_in_v4()` and `set_enabled(true)`. These are version-specific PHP entry points. If unavailable, inspect the installed release and supported admin workflow. Avoid writing guessed option keys.
- `scripts/create-mcp-credentials.php` checks the configured user and WordPress application-password availability, generates a named credential and returns JSON to PowerShell. `apply.ps1` writes `.local/mcp.json` only if missing. Do not run this PHP helper interactively or log its output. A missing file after a database restore or a changed password warrants checking the account and revoking obsolete credentials first.
- FoxDrive used port 8080 and separate `apply.ps1` and `connect-mcp.ps1` steps. Its connector preserved existing `.codex/config.toml` and otherwise wrote a literal Basic header to an ignored local TOML file. Preserve existing client settings on a new project. Prefer an environment reference for shareable client configuration. Neither project’s credentials or local ports transfer to another site.

## Test a local connection without invoking a tool

The [PowerShell probe](../scripts/Test-ElementorMcp.ps1) takes a private JSON file with `url` and `authorization` string fields. It accepts only the exact WordPress Adapter route on IPv4 loopback and the explicit port. The Basic header is a credential, even when base64 encoded. No path means no request. This helper disables redirects, proxy use and cookies. Use HTTPS and the provider’s supported authentication for remote sites. The local probe intentionally refuses remote URLs.

```powershell
$skill = '.\.agents\skills\wordpress-site-delivery'
$probe = Join-Path $skill 'scripts\Test-ElementorMcp.ps1'
& $probe -ConfigPath .\.local\mcp.json -Port 8092
```

The probe negotiates `initialize`, acknowledges `notifications/initialized` and pages through `tools/list`. It accepts JSON and server-sent events, forwards any negotiated session header and returns only protocol, session presence and tool counts. It never calls `tools/call`. See the [MCP lifecycle](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle) and [Streamable HTTP transport](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports).

The H2-Evo sandbox reported Elementor 4.4.0 and negotiated MCP 2025-11-25 with 36 tools, including 33 Elementor-named tools. This is an observed baseline. Counts change with plugin version, capabilities and account permissions. A successful handshake alone does not establish edit or publish permission.

## Connect a trusted client

For the local example only, open the intended trusted repository. Check the private file with the probe first. In the same PowerShell process, expose the header only while starting the chosen client. Use a unique variable per project and avoid global environment settings. The client and its child processes can inherit this value.

```powershell
$private = '.\.local\mcp.json'
& $probe -ConfigPath $private -Port 8092
$config = Get-Content -LiteralPath $private -Raw | ConvertFrom-Json
if ($config.url -cne 'http://127.0.0.1:8092/wp-json/mcp/mcp-adapter-default-server') { throw 'Unexpected endpoint.' }
try {
    $env:H2EVO_MCP_AUTH = $config.authorization
    codex
    # Use claude instead of codex for a Claude Code session.
} finally {
    Remove-Item Env:H2EVO_MCP_AUTH -ErrorAction SilentlyContinue
    Remove-Variable config -ErrorAction SilentlyContinue
}
```

Merge the following entry into the trusted project’s `.codex/config.toml` for [Codex](https://developers.openai.com/codex/mcp/). Use `env_http_headers` for the complete Basic value. A bearer-token option would produce the wrong authentication scheme.

```toml
[mcp_servers.h2evo_local]
url = "http://127.0.0.1:8092/wp-json/mcp/mcp-adapter-default-server"
env_http_headers = { Authorization = "H2EVO_MCP_AUTH" }
```

For [Claude Code](https://code.claude.com/docs/en/mcp), merge this server into the existing `.mcp.json`. Keep the variable reference literal when generating the file from PowerShell.

```json
{
  "mcpServers": {
    "h2evo_local": {
      "type": "http",
      "url": "http://127.0.0.1:8092/wp-json/mcp/mcp-adapter-default-server",
      "headers": { "Authorization": "${H2EVO_MCP_AUTH}" }
    }
  }
}
```

Restart the chosen client from the prepared shell. Inspect `/mcp` in the session to confirm the server is connected. An entry in a configuration file alone does not show that it negotiated a connection. Use one writer per draft. Read the advertised tool schema and any Elementor instructions or resources, inspect the target, enumerate the intended sections, assets, shared classes and expected changes, then edit only within the authorized scope. Verify the rendered draft at multiple widths and retain a rollback reference before release.

## Failure decisions

| Observation | Next check |
| --- | --- |
| Timeout or wrong URL | Confirm the host port and stored WordPress home. A host CLI reaches the published port. Another container has its own loopback interface. |
| Redirect or HTML response | Inspect the canonical URL, permalink route, reverse proxy and normal sign-in or challenge flow. Avoid forwarding credentials across redirects. |
| HTTP 401 or 403 | Check the account, application password, authorization header delivery and relevant capabilities. Avoid exposing the header or disabling security controls. |
| HTTP 404 or stale session | Repeat discovery once with a fresh initialization. If the route is absent, check the adapter and plugin version. |
| Only adapter tools | Inspect discoverable abilities under the current account. Confirm the Elementor integration and editor are available before planning changes. |
| Unsupported Elementor installation | Preserve the existing builder. Use scoped previews and approved WordPress APIs, or plan a separate tested upgrade. |

Hosted H2-Evo used WordPress 6.2.16 and Elementor 3.23.1 during the redesign. The working path was reusable PHP components rendered into a Custom HTML block, Elementor Canvas, and a scoped menu plugin. The raw HTML inside the block editor was expected. An unrelated Post Type Switcher warning was traced to compatibility and cleared after the owner authorized deactivation. The public release did not depend on the local MCP credential.
