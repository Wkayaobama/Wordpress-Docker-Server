<?php
namespace H2Evo\Catalogue;
if (PHP_SAPI !== 'cli') { exit; }
require __DIR__.'/components.php';

$dir = dirname(__DIR__,2).'/.local';
$pages = json_decode(file_get_contents(__DIR__.'/pages.json'),true,512,JSON_THROW_ON_ERROR);
$fonts = file_get_contents($dir.'/review-fonts.css');
$shared = file_get_contents(__DIR__.'/../catalogue/catalogue.css');
$styles = file_get_contents(__DIR__.'/sections.css');
if (!$fonts || !$styles || !$shared || array_keys($pages) !== ['presentation','services']) {
    throw new \RuntimeException('Check review inputs.');
}
foreach ($pages as $key=>$page) {
    $id = '#h2v-'.$key;
    $css = str_replace(['#h2v-catalogue','#h2v-page'], $id, $shared.$styles);
    $markup = sections($key,$page,false);
    if (substr_count($markup,'<section class="h2v-feature') !== count($page['features'])
        || preg_match('/(?:\[forminator|<form\b|#contact|<script|localhost)/i',$markup)) {
        throw new \RuntimeException('Unexpected component count or form.');
    }
    saveDraft($dir.'/'.$key, draft($page['title'],$page['slug'],$css,$markup));
    $document = '<!doctype html><html lang="fr"><head><meta charset="utf-8">'
        . '<meta name="viewport" content="width=device-width,initial-scale=1">'
        . '<title>'.esc($page['title']).'</title><style>body{margin:0}'.$fonts.$css.'</style>'
        . '</head><body><main>'.sections($key,$page,true).'</main></body></html>';
    if (file_put_contents($dir.'/'.$key.'.html',$document) === false) {
        throw new \RuntimeException('Unable to write local preview.');
    }
    echo "Built $key draft and offline preview.\n";
}
