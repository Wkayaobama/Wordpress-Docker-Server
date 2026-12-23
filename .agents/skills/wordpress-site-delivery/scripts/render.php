<?php
// Local starter. Supply a JSON record and an output directory. No database or HTTP calls.
namespace SiteDelivery;
if (PHP_SAPI !== 'cli') { exit; }
if ($argc !== 3) { fwrite(STDERR,"Usage: php -n render.php input.json output-folder\n"); exit(2); }
function text(string $value): string {
    // Avoid treating supplied copy as a WordPress shortcode.
    return str_replace(['[',']'],['&#91;','&#93;'],htmlspecialchars($value,ENT_QUOTES|ENT_SUBSTITUTE,'UTF-8'));
}
function required(array $source,array $fields): void {
    foreach ($fields as $key) {
        if (!isset($source[$key]) || !is_string($source[$key]) || trim($source[$key])==='') {
            throw new \InvalidArgumentException('Missing text field '.$key);
        }
    }
}
function card(array $item,int $i): string {
    required($item,['title','body']);
    return '<article class="wd-card"><span aria-hidden="true">'.sprintf('%02d',$i+1).
        '</span><h3>'.text($item['title']).'</h3><p>'.text($item['body']).'</p></article>';
}
$raw=file_get_contents($argv[1]);
if ($raw===false) { fwrite(STDERR,"Cannot read input file.\n"); exit(2); }
if (str_starts_with($raw,"\xef\xbb\xbf")) { $raw=substr($raw,3); }
try {
    $data=json_decode($raw,true,512,JSON_THROW_ON_ERROR);
} catch (\JsonException $e) {
    fwrite(STDERR,"Invalid UTF-8 JSON input.\n");
    exit(2);
}
if (!is_array($data)) { fwrite(STDERR,"Expected a page object.\n"); exit(2); }
required($data,['slug','lang','brand','title','intro','section']);
if (!preg_match('/^[a-z][a-z0-9-]{0,55}$/D',$data['slug']) ||
    !preg_match('/^[a-z]{2}(-[A-Za-z]{2,4})?$/D',$data['lang'])) {
    throw new \InvalidArgumentException('Invalid slug or language.');
}
if (empty($data['cards']) || !is_array($data['cards']) || !array_is_list($data['cards'])) { throw new \InvalidArgumentException('Provide a list of cards'); }
$root='wd-'.$data['slug'];
$vars=[];
foreach (['ink','paper','accent'] as $key) {
    $value=$data['palette'][$key]??'';
    if (!preg_match('/^#[0-9a-f]{6}$/iD',$value)) { throw new \InvalidArgumentException('Invalid colour '.$key); }
    $vars[]='--wd-'.$key.':'.$value;
}
$css=str_replace(['#wd-root','/*tokens*/'],['#'.$root,implode(';',$vars).';'],file_get_contents(__DIR__.'/../assets/starter.css'));
$cards='';
foreach (array_values($data['cards']) as $i=>$item) { $cards.=card($item,$i); }
$markup='<div id="'.$root.'" lang="'.$data['lang'].'"><section class="wd-hero"><div class="wd-frame">'.
    '<strong>'.text($data['brand']).'</strong><h1>'.text($data['title']).'</h1><p>'.text($data['intro']).'</p>'.
    '</div></section><section class="wd-frame wd-section"><h2>'.text($data['section']).'</h2>'.
    '<div class="wd-grid">'.$cards.'</div></section></div>';
$block="<!-- wp:html -->\n<style>\n".$css."\n</style>\n".$markup."\n<!-- /wp:html -->";
$html='<!doctype html><html lang="'.$data['lang'].'"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>'.
    text($data['brand']).'</title><style>body{margin:0}</style></head><body><main>'.$block.'</main></body></html>';
$out=$argv[2];
if (!is_dir($out) && !mkdir($out,0700,true)) { throw new \RuntimeException('Output directory unavailable'); }
foreach (['preview.html'=>$html,'block.wp.html'=>$block] as $file=>$content) {
    if (file_put_contents($out.'/'.$file,$content,LOCK_EX)===false) { throw new \RuntimeException('Cannot write '.$file); }
}
echo 'Block SHA-256 '.hash('sha256',$block).PHP_EOL;
