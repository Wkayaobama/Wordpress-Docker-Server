<?php
declare(strict_types=1);
namespace H2Evo\Catalogue;
if (PHP_SAPI!=='cli') { exit; }
require_once __DIR__.'/components.php';
require_once __DIR__.'/../site/review.php';

function shopFile(string $path): string {
    $text=file_get_contents(__DIR__.'/'.$path);
    if ($text===false || $text==='') { throw new \RuntimeException($path); }
    return str_replace("\r\n","\n",$text);
}
function shopData(string $path): array {
    return json_decode(shopFile($path),true,512,JSON_THROW_ON_ERROR);
}

$dest = dirname(__DIR__,2).'/.local/shop';
if (!is_dir($dest) && !mkdir($dest,0700,true)) { throw new \RuntimeException('Cannot create preview folder.'); }
$menu = shopData('../site/menu.json');
$contact = $menu['contact'];
unset($menu['contact']);
$menu['boutique'] = ['Boutique','/boutique/'];
$menu['contact'] = $contact;
$copy = shopData('portable.json');
$copy['introduction'] = shopData('introduction.json');
$models = [];
foreach (shopData('../catalogue/models.json') as $model) {
    $id = substr($model['code'],0,5);
    if (isset($models[$id]) || !isset($copy['formats'][$id])) { throw new \RuntimeException('Check model map.'); }
    unset($model['link']);
    $models[$id] = $model;
}
if (count($models)!==4 || $models[$copy['portable']]['code']!=='KK402 PRT') {
    throw new \RuntimeException('Check the four models and the portable identity.');
}
$pages = [
    'boutique'=>['Boutique','boutique','portable'],
    'portable'=>['Générateur portable KK402 PRT','generateur-portable-kk402-prt','boutique']
];
// --public changes link targets only. The build never publishes or authenticates.
$public=$argc===2 && $argv[1]==='--public';
$ids=[];
if (!$public && $argc!==1) {
    if ($argc!==3 || $argv[1]===$argv[2] || !preg_match('/^[1-9][0-9]*$/D',$argv[1]) || !preg_match('/^[1-9][0-9]*$/D',$argv[2])) {
        throw new \InvalidArgumentException('Expected two different positive IDs, gallery then product.');
    }
    $ids=array_combine(array_keys($pages),array_slice($argv,1));
}
$css = str_replace(['#h2v-catalogue','#h2v-page'],'#h2v-shop',
    shopFile('../catalogue/catalogue.css')."\n".shopFile('../site/navigation.css'));
$css .= "\n".shopFile('../release/h2evo-navigation/menu.css')."\n".shopFile('shop.css');
$fonts = is_file($dest.'/../review-fonts.css') ? shopFile('../../.local/review-fonts.css') : '';
$cards = '';
foreach ($pages as $key=>[$title,$slug,$other]) {
    $local = shopPage($key,$models,$menu,$copy,$other.'.html',true);
    $html = '<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'.
        '<title>'.esc($title).'</title><style>body{margin:0}'.$fonts.$css.'</style><body>'.$local.'</body></html>';
    if (file_put_contents($dest.'/'.$key.'.html',$html)===false) { throw new \RuntimeException($key); }
    if ($ids || $public) {
        $url = $public ? ORIGIN.'/'.$pages[$other][1].'/' : ORIGIN.'/?page_id='.$ids[$other].'&preview=true';
        $draft = draft($title,$slug,$css,shopPage($key,$models,$menu,$copy,$url,false));
        if (str_contains($draft['content'],'/modele-hydrogen')
            || substr_count($draft['content'],'&amp;preview=true')!==($public?0:1)
            || ($public && str_contains($draft['content'],'?page_id='))) {
            throw new \RuntimeException('Check shop links.');
        }
        saveDraft($dest.'/'.$key,$draft);
        $cards .= reviewCard($key,$draft,'');
    }
    echo $key.($public ? ' + WordPress block with public links' : ($ids ? ' + draft links' : ' local only')).PHP_EOL;
}
if ($cards !== '') {
    $review = str_replace('La navigation principale ouvre les aperçus locaux, sauf le lien vers la page Contact. Les formulaires sont désactivés.',
        'Les deux aperçus sont reliés entre eux. La navigation et le bouton d’achat ouvrent le site public.',reviewIndex($cards));
    if (file_put_contents($dest.'/index.html',$review)===false) { throw new \RuntimeException('Cannot write review.'); }
}
