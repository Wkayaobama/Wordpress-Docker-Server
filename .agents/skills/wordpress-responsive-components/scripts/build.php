<?php
declare(strict_types=1);

namespace Workshop;

require_once __DIR__ . '/components.php';

if (PHP_SAPI !== 'cli') {
    exit(1);
}
if ($argc !== 2 || $argv[1] === '') {
    fwrite(STDERR, "Usage: php -n build.php OUTPUT_DIRECTORY\n");
    exit(2);
}
$out = $argv[1];
if (!is_dir($out) && !mkdir($out, 0700, true)) {
    throw new \RuntimeException("Cannot create $out");
}

$json = file_get_contents(__DIR__ . '/content.json');
if ($json === false) { throw new \RuntimeException('Missing content record.'); }
if (str_starts_with($json, "\xef\xbb\xbf")) { $json = substr($json, 3); }
$data = json_decode($json, true, flags: JSON_THROW_ON_ERROR);
$css = file_get_contents(__DIR__ . '/components.css');
if ($css === false) {
    throw new \RuntimeException('Missing component styles.');
}
foreach (['overview', 'catalogue'] as $page) {
    $title = esc($data[$page === 'overview' ? 'intro' : 'grid']['title']);
    $markup = renderPage($page, $data);
    $block = "<!-- wp:html -->\n<style>\n$css</style>\n$markup\n<!-- /wp:html -->";
    $preview = <<<HTML
        <!doctype html>
        <html lang="en">
        <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width,initial-scale=1">
        <title>$title</title>
        </head>
        <body style="margin:0"><main>
        $block
        </main></body>
        </html>
        HTML;
    foreach (['html' => $preview, 'wp.html' => $block] as $ext => $content) {
        $path = "$out/$page.$ext";
        if (file_put_contents($path, $content) !== strlen($content)) {
            throw new \RuntimeException("Incomplete write to $path");
        }
        echo "$path\n";
    }
}
