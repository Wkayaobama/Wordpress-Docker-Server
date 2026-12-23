#Requires -Version 7.4
# Read-only MCP handshake for the local WordPress MCP Adapter. No tools/call.
[CmdletBinding()]
param(
    [string]$ConfigPath,
    [ValidateRange(1,65535)][int]$Port = 8092,
    [ValidateRange(2,60)][int]$TimeoutSeconds = 15
)

$ErrorActionPreference = 'Stop'
if ([string]::IsNullOrWhiteSpace($ConfigPath)) {
    throw 'Supply -ConfigPath pointing to a private local connection file. No request sent.'
}
$endpoint = "http://127.0.0.1:$Port/wp-json/mcp/mcp-adapter-default-server"
try {
    $resolved = Get-Item -LiteralPath $ConfigPath -ErrorAction Stop
    if ($resolved -isnot [System.IO.FileInfo] -or $resolved.Length -gt 16384) { throw 'Format' }
    $connection = [System.IO.File]::ReadAllText($resolved.FullName) | ConvertFrom-Json -AsHashtable
    if ($connection.url -isnot [string] -or $connection.url -cne $endpoint -or $connection.authorization -isnot [string] -or
        $connection.authorization -cnotmatch '\ABasic [A-Za-z0-9+/]+={0,2}\z') { throw 'Endpoint' }
} catch {
    throw 'Check the local JSON, Basic header and expected loopback port. No request sent.'
}

function Read-McpReply {
    param($Response, $Token, [int]$Id)
    $media = $Response.Content.Headers.ContentType.MediaType
    if ($media -eq 'application/json') {
        $Response.Content.LoadIntoBufferAsync(4194304).WaitAsync($Token).GetAwaiter().GetResult() | Out-Null
        return ($Response.Content.ReadAsStringAsync($Token).GetAwaiter().GetResult() | ConvertFrom-Json -AsHashtable)
    }
    if ($media -ne 'text/event-stream') { throw 'Content type' }
    # A Streamable HTTP server may keep the stream open after its answer.
    $reader = [System.IO.StreamReader]::new($Response.Content.ReadAsStream($Token))
    try {
        $eventLines = [System.Collections.Generic.List[string]]::new()
        $seen = 0
        while ($true) {
            $line = $reader.ReadLineAsync($Token).AsTask().GetAwaiter().GetResult()
            if ($null -eq $line) { break }
            $seen += $line.Length + 1
            if ($seen -gt 4194304) { throw 'Large event' }
            if ($line.StartsWith('data:')) { $eventLines.Add(($line -replace '^data: ?', '')) }
            if ($line.Length -eq 0 -and $eventLines.Count) {
                $payload = $eventLines -join [Environment]::NewLine
                $eventLines.Clear()
                if ([string]::IsNullOrWhiteSpace($payload)) { continue }
                $reply = $payload | ConvertFrom-Json -AsHashtable
                if ($reply.id -eq $Id) { return $reply }
            }
        }
        throw 'Missing event'
    } finally { $reader.Dispose() }
}

function Invoke-McpDiscovery {
    param(
        [ValidateSet('initialize','notifications/initialized','tools/list')][string]$Method,
        [int]$Id, [hashtable]$Params
    )
    $request = [System.Net.Http.HttpRequestMessage]::new([System.Net.Http.HttpMethod]::Post, $endpoint)
    $timer = [System.Threading.CancellationTokenSource]::new([TimeSpan]::FromSeconds($TimeoutSeconds))
    $response = $null
    $failure = 'Transport or timeout'
    try {
        $packet = @{jsonrpc='2.0'; method=$Method; params=$Params}
        if ($Id) { $packet.id = $Id }
        $request.Headers.Add('Authorization', $connection.authorization)
        $request.Headers.Add('Accept', 'application/json, text/event-stream')
        if ($state.protocol) { $request.Headers.Add('MCP-Protocol-Version', $state.protocol) }
        if ($state.session) { $request.Headers.Add('Mcp-Session-Id', $state.session) }
        $request.Content = [System.Net.Http.StringContent]::new(
            ($packet | ConvertTo-Json -Depth 8 -Compress), [Text.Encoding]::UTF8, 'application/json')
        $response = $http.SendAsync($request, [System.Net.Http.HttpCompletionOption]::ResponseHeadersRead, $timer.Token).GetAwaiter().GetResult()
        $failure = "HTTP $([int]$response.StatusCode)"
        if (!$response.IsSuccessStatusCode) { throw 'HTTP' }
        if ($Method -eq 'notifications/initialized') { return }
        $failure = 'Unexpected MCP response'
        $reply = Read-McpReply $response $timer.Token $Id
        if ($reply.jsonrpc -ne '2.0' -or $reply.id -ne $Id -or $reply.error -or $null -eq $reply.result) {
            throw 'RPC'
        }
        if ($Method -eq 'initialize' -and $response.Headers.Contains('Mcp-Session-Id')) {
            $state.session = @($response.Headers.GetValues('Mcp-Session-Id'))[0]
            if ($state.session -cnotmatch '\A[!-~]{1,1024}\z') { throw 'Session' }
        }
        return $reply.result
    } catch {
        throw "MCP $Method failed. $failure. No tool invoked."
    } finally {
        if ($response) { $response.Dispose() }
        $request.Dispose()
        $timer.Dispose()
    }
}

$handler = [System.Net.Http.HttpClientHandler]::new()
$handler.AllowAutoRedirect = $false
$handler.UseProxy = $false
$handler.UseCookies = $false
$http = [System.Net.Http.HttpClient]::new($handler)
$state = @{}
try {
    $init = Invoke-McpDiscovery 'initialize' 1 @{
        protocolVersion='2025-11-25'
        capabilities=@{}
        clientInfo=@{name='wordpress-site-delivery'; version='1.0'}
    }
    if ($init.protocolVersion -notin @('2025-03-26','2025-06-18','2025-11-25')) {
        throw 'Unsupported MCP protocol version. Check the installed adapter.'
    }
    $state.protocol = $init.protocolVersion
    Invoke-McpDiscovery 'notifications/initialized' 0 @{}
    $params = @{}
    $names = [System.Collections.Generic.HashSet[string]]::new()
    $pages = 0
    do {
        if (++$pages -gt 10) { throw 'Tool list pagination limit reached.' }
        $page = Invoke-McpDiscovery 'tools/list' (1+$pages) $params
        if ($page.tools -isnot [array]) { throw 'MCP tools/list did not return a tool array.' }
        foreach ($tool in $page.tools) {
            if ($tool.name -isnot [string]) { throw 'MCP tool missing its name.' }
            $null = $names.Add($tool.name)
        }
        $params = @{cursor=$page.nextCursor}
    } while ($params.cursor)
    [PSCustomObject]@{
        Protocol = $state.protocol
        SessionHeader = [bool]$state.session
        ToolCount = $names.Count
        AbilityDiscovery = [bool]($names -match 'discover[-_]abilities$')
        ElementorNamedTools = @($names -match 'elementor').Count
    }
} finally {
    $http.Dispose()
    $connection = $null
    $state.Clear()
}
