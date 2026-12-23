<?php
namespace H2Evo\Catalogue;
if (PHP_SAPI !== 'cli') { exit; }
require __DIR__.'/components.php';

function dataFile(string $name): array {
    return json_decode(file_get_contents(__DIR__.'/'.$name.'.json'), true, 512, JSON_THROW_ON_ERROR);
}

$base = dirname(__DIR__,2).'/.local';
$dir = $base.'/site';
$fonts = file_get_contents($base.'/review-fonts.css');
$menu = dataFile('menu');
$models = dataFile('../catalogue/models');
$pages = dataFile('../sections/pages');
$services = dataFile('services');
if (count($services)!==6 || count($menu)!==8 || count($models)!==4) {
    throw new \RuntimeException('Unexpected service, menu or catalogue data.');
}
$shared = file_get_contents(__DIR__.'/../catalogue/catalogue.css');
$features = file_get_contents(__DIR__.'/../sections/sections.css');
$navigation = file_get_contents(__DIR__.'/navigation.css');
$site = file_get_contents(__DIR__.'/site.css');
$manifest = ['accueil'=>['H2-Evo | Accueil', 'h2-evo-accueil']];
foreach ($services as $key=>$record) {
    if (!isset($menu[$key]) || count($record['topics'])!==3) { throw new \RuntimeException('Check '.$key); }
    $manifest[$key] = ['H2-Evo | '.$menu[$key][0], 'h2-evo-'.$key];
}
require __DIR__.'/review.php';
foreach (['catalogue','presentation','services'] as $key) {
    $original = json_decode(file_get_contents($base.'/'.$key.'.wp.json'),true,512,JSON_THROW_ON_ERROR);
    $manifest[$key] = [$original['title'],$original['slug']];
}
$cards = '';
foreach ($manifest as $key=>[$title,$slug]) {
    $existing = in_array($key,['catalogue','presentation','services'],true);
    $source = $shared.($key==='catalogue'?'':$features).$navigation.($existing?'':$site);
    $css = str_replace(['#h2v-catalogue','#h2v-page'],'#h2v-'.$key,$source);
    $markup = sitePage($key,$menu,$pages,$services,$models,false);
    $draft = draft($title,$slug,$css,$markup);
    if (substr_count($markup,'class="h2v-nav"')!==1 ||
        substr_count($markup,'[forminator_form')!==(int)in_array($key,['accueil','catalogue'],true)) {
        throw new \RuntimeException('Review menu or form count.');
    }
    $previous = '';
    if ($existing) {
        $previous = file_get_contents($base.'/'.$key.'.wp.html');
        // Fail closed if the existing page would change anywhere below the header.
        $section = '    <section class="';
        if (strstr($previous,$section) !== strstr($draft['content'],$section)) {
            throw new \RuntimeException('Unexpected change to existing content for '.$key);
        }
    }
    saveDraft($dir.'/'.$key,$draft);
    $html = '<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
        .'<title>'.esc($title).'</title><style>body{margin:0}'.$fonts.$css.'</style></head><body><main>'
        .sitePage($key,$menu,$pages,$services,$models,true).'</main></body></html>';
    file_put_contents($dir.'/'.$key.'.html',$html);
    $cards .= reviewCard($key,$draft,$previous);
    echo $key.' '.hash('sha256',$draft['content']).PHP_EOL;
}
file_put_contents($dir.'/index.html',reviewIndex($cards));
