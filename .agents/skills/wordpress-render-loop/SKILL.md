---
name: wordpress-render-loop
description: Trace a WordPress page from PHP and WP-CLI through the WordPress MCP Adapter, Elementor document state, HTTP response and browser DOM. Use when a preview, stored block or Atomic edit differs from the published page, or to rehearse the workflow on isolated Docker infrastructure.
---

# WordPress render loop

Identify which representation changed before writing again. A working MCP session, a saved WordPress page and a working visitor experience are different observations. Keep one identity throughout the comparison. Record the environment, canonical origin, post ID, status, template, active theme, builder mode, expected component and approved change.

## Select the path

Read the [protocol and evidence guide](references/loopback.md) to follow a request across the host, containers, PHP and browser. It includes the individual WP-CLI reads, MCP parameters and failure decisions.

If Docker stops responding, reports read-only storage or a browser shows an old page after restart, use [Docker recovery and Chrome handover](references/docker-chrome.md). It covers the incident, Windows and WSL checks, project-scoped cleanup, service recovery and a Chrome-only readiness test. For a healthy system skip to the handover. No existing browser session or login is transferred.

- **Existing local WordPress:** use the read-only trace below on a trusted Compose project. It compares a published page with a guest browser. Stop on conflicting page identity, redirects, missing tools or a change during measurement.
- **Hosted WordPress:** follow the [H2-Evo investigation](references/hosted-debugging.md) for the actual build, WordPress admin, PHP filter, browser and rollback workflow. The production rollout used wp-admin, generated Custom HTML and a plugin. The local Elementor MCP connection never deployed H2-Evo.
- **Disposable exercise:** the [isolated rehearsal](references/rehearsal.md) covers setup, writes, tests and cleanup. Run `python -B "$skill/scripts/rehearsal.py" --disposable` only for a local exercise. It creates and publishes a synthetic Atomic page inside a new Docker project. The optional PHP comparison uses a separate page. Never substitute an existing site for this lab.

## Follow one published page

Run from the project root with PowerShell, Docker Compose v2, Python 3.10+, Requests, Beautiful Soup, Playwright and an installed Chrome or Chromium. This example uses the repository's local services `wp` and `wpcli`. Verify the trusted checkout and page ID before running. Use `$skill` for the installed skill directory.

```powershell
$skill = '.\.agents\skills\wordpress-render-loop'
python -m pip install requests beautifulsoup4 playwright
docker compose -p h2evo ps
docker compose -p h2evo --profile tools run --rm --no-deps -T wpcli wp --url=http://127.0.0.1:8092 post list --post_type=page --fields=ID,post_status
python -B "$skill/scripts/trace.py" --project h2evo --port 8092 --page-id 2 --config .local/mcp.json
if ($LASTEXITCODE) { throw 'Trace stopped. Check the last confirmed layer.' }
```

1. [trace.py](scripts/trace.py) resolves the published loopback port. [observe.php](scripts/observe.php) runs inside WP-CLI via standard input. It reads the canonical WordPress home, URL, page type, template, theme, builder flag and content and Elementor hashes. It returns no page copy. It never runs as a public PHP endpoint.
2. Use the private local MCP JSON created by this repository's approved bootstrap. The script checks the exact URL before using the Basic header. Keep that file, cookies, preview URLs and authentication headers private. It sends `initialize`, acknowledges `notifications/initialized`, forwards protocol and session headers and paginates `tools/list`. Read the returned tool schemas before any call.
3. The client lists Elementor resources, reads the available design and WordPress guidance and asks `elementor-get-page-structure` about the same post ID. The local sample page 2 was a published WordPress page with no Elementor data. MCP reported that specific non-builder condition. An arbitrary tool error, missing widget or access failure is not evidence that a page is empty.
4. Compare the original response body with the rendered DOM in fresh guest Chromium contexts at 390 and 1280 CSS pixels. The trace checks page markers, the current page's Elementor root, document width and horizontal overflow. It records H1 counts and height, restricted requests and editor state. Browser requests are limited to local GETs. Review resource omissions and JavaScript interactions separately.
5. Re-read WP-CLI state to catch changes during the check. A passing run covers only the fields observed. Test controls, focus, content and layout against the actual change. If any layer disagrees, narrow the cause before retrying.

For an approved Atomic change, inspect supported widgets and resource guidance, describe the intended hierarchy and affected pages, use a draft, validate the payload if supported, apply it once and read the returned element IDs back. Compare the authenticated preview before any separate publish decision. After an uncertain write, reconcile state before retrying. Repeating an append operation can duplicate sections.

Report which reads succeeded, what changed, the first mismatch, the smallest safe correction and the result of rerunning the same checks. Separate observed production behavior from local experiments and planned actions.
