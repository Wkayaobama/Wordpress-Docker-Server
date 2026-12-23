# What actually connects the tools

## Follow the request

```text
PowerShell on host
  |-- docker compose run --rm wpcli wp ... --> WordPress PHP + shared files + MySQL
  |-- MCP client --> 127.0.0.1:port --> Apache + WordPress REST
  |                                      |-- WordPress MCP Adapter
  |                                      |-- Elementor tools and document state
  |-- browser --> same port /page/ --> template + content filters + plugin output
  |                                      |-- anonymous HTML response
  |                                      |-- computed layout and DOM after scripts
  +-- compare observations --> choose the smallest correction --> repeat reads
```

In the reference Compose project, the browser and MCP client run on the host. Docker publishes the WordPress container's port 80 to `127.0.0.1:8092`. Apache and PHP serve the requests. No proxy is needed here. The CLI container boots WordPress from the same volume and uses the same database service. Its own loopback refers to that container. Passing `--url` to WP-CLI selects WordPress context. It does not tunnel a browser request through the web server. The browser does not inherit an MCP application password or the permissions of the CLI user.

## Inspect the existing sandbox

From the reference checkout, inspect the port and canonical site before invoking the private connection. WordPress page 2 and this port are sample values. A new site needs its own mapping. The project's `apply.ps1` is provisioning code. It can install, activate and enable software and create credentials. It is unnecessary for an existing running project. Avoid logging expanded Compose configuration, application passwords or editor responses.

```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$skill = '.\.agents\skills\wordpress-render-loop'
$compose = @('compose','-p','h2evo','--file','compose.yaml','--profile','tools')
docker @compose config --quiet
docker @compose port wp 80
$wp = $compose + @('run','--rm','--no-deps','-T','wpcli','wp','--url=http://127.0.0.1:8092')
docker @wp option get home
docker @wp core version
docker @wp plugin get elementor --field=version
docker @wp theme list --status=active --fields=name,version
docker @wp post list --post_type=page --fields=ID,post_status
Get-Content -LiteralPath "$skill/scripts/observe.php" -Raw | docker @wp eval-file - 2
```

The last command uses [WP-CLI eval-file](https://developer.wordpress.org/cli/commands/eval-file/) with a fixed trusted PHP reader fed on stdin, running inside the local CLI container. Its first argument is the selected page ID. The reader checks the local environment and returns only selected fields, hashes, root count and local URLs. It does not invoke the theme template or apply content filters. Use the browser next.

## Read the MCP conversation

The [WordPress MCP Adapter](https://github.com/WordPress/mcp-adapter) exposes WordPress abilities. In the local installation, the adapter endpoint also listed direct Elementor tools. An adapter-only server may offer just discovery, metadata and execution. A name match or total count cannot tell you whether an account can change a specific document.

1. Compare the expected URL and the private configuration. The reader accepts only the matching IPv4 loopback origin and `/wp-json/mcp/mcp-adapter-default-server`. Send HTTP POST requests with JSON, the private authorization header and support for JSON or server-sent events. Never send the header to a browser, a remote URL or a redirected location.
2. Follow the [MCP lifecycle](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle). Send `initialize` with client identity, capabilities and offered version. Retain the negotiated version and optional session header in memory. Send `notifications/initialized` without an ID, then `tools/list` with the next cursor until exhausted. A JSON-RPC error, a tool's `isError` flag and an HTTP failure mean different things.
3. Examine the actual input schema before `tools/call`. In the local 4.4.0 build, `elementor-list-resources` advertised seven resources. `elementor-read-resource` accepted a `uri`. The trace checks the two available design guides and reports their lengths. That confirms access. It does not interpret their recommendations. For design work read the content in the trusted client, identify applicable guidance and reconcile it with the owner's brief.
4. Ask for the root structure before requesting details. In this build `include_content=true` requires `element_id`. Use the ID returned by the composition operation or the read tree. The local H2-Evo sandbox's sample page 2 had no Elementor data. It returned a specific tool-level non-builder response even though HTTP and the protocol were healthy.
5. Have one writer for a given page. Read the editor type first. If the page is a saved HTML block, keep the block editor as owner. If Atomic is supported, check the concrete widget and properties rather than inferring availability from the plugin version. Do not enable a site-wide editor setting merely to make a trace pass.

These are examples of the **params** values inside `tools/call` in the examined installation. Substitute the correct ID. The second request checks the V4 heading schema before constructing a payload.

```json
[
  {"name":"elementor-get-page-structure","arguments":{"post_id":2}},
  {"name":"elementor-get-widget-schemas","arguments":{"widget_type":["e-heading"]}}
]
```

## Read what visitors receive

Compare only like with like. A PHP-generated block can be checked against raw `post_content` with the same encoding, normalization and link mapping. A builder document has a different representation in `_elementor_data`. The theme, block rendering, shortcodes and filters can change either before delivery. Comparing the entire HTTP response hash with a saved block hash is meaningless.

The browser test opens separate guest contexts at 390 and 1280 CSS pixels, each 900 px tall, with reduced motion. It uses a local request allowlist, no shared login and no service workers. It parses the original navigation response, then inspects the DOM after load and font readiness. The normal report includes blocked request counts. A count of zero is no substitute for checking loaded assets, JavaScript errors and the behavior of an open control. This is Chromium width emulation. It does not simulate touch, every mobile browser, a signed-in editor or a CDN. A guest GET can still affect normal application logs or cache state.

| First disagreement | Next discriminating check |
| --- | --- |
| CLI home differs from the bound port | Inspect selected Compose project, environment and DB identity. Stop before MCP authentication. |
| MCP returns HTML, redirect, 401 or 403 | Verify canonical route, account, application password and host policy. Do not follow a credentialed redirect. |
| Handshake works but an operation is missing | Inspect the returned tool names, ability schemas and account permissions. Avoid falling back to an unrelated generic executor. |
| Structure says the page was never built with Elementor | Confirm the exact ID, inactive builder mode and absence of a stored tree, then inspect the block editor. If mode is active or data survives, preserve both versions and check revisions and access before writing. |
| Stored block is correct but old layout is visible | Compare editor mode and template, then the current post's Elementor root, theme wrappers and cache. Preserve both representations. |
| Correct server HTML, wrong dimensions | Inspect rendered CSS, missing fonts, specificity, root width, breakpoints and state. Reproduce on the failing viewport and one adjacent width. |
| Correct grid, wrong interaction | Confirm loaded code, one handler per control, focus, hash, scroll and URL after interaction. Check both the offline fixture and the served page. |
| Write timed out | Reread ID, status, revision and tree before retrying. A second append can duplicate a previously successful write. |

For production diagnostics, the [hosted example](hosted-debugging.md) explains how these comparisons work without remote shell access or Elementor MCP. Do not aim this local trace at an external hostname.
