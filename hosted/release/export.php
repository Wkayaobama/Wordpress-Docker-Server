<?php
// Reproduce the seven approved public HTML blocks offline. No WordPress access.
if (PHP_SAPI !== 'cli') { exit; }
define('ABSPATH',__DIR__);
require __DIR__.'/h2evo-navigation/plan.php';
$base=dirname(__DIR__,2).'/.local';
$dir=$base.'/production';
if (!is_dir($dir)) { mkdir($dir,0700,true); }
$keys=[6=>'accueil',777=>'sante',2352=>'naturopathie',2528=>'applications',928=>'wellness',872=>'sport',2332=>'gaming'];
foreach ($keys as $id=>$name) {
    $input=$base.'/site/'.$name.'.wp.html';
    if (!is_file($input)) { throw new RuntimeException('Build the site first.'); }
    $content=\H2Evo\Release\public_block($id,file_get_contents($input));
    if (file_put_contents($dir.'/'.$name.'.wp.html',$content)===false) { throw new RuntimeException('Write failed'); }
    echo $id.' '.$name.' '.hash('sha256',$content).PHP_EOL;
}
