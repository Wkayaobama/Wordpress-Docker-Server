<?php
// No WordPress or network. Exercise the one-page recovery against generated files and in-memory records.
namespace H2Evo\Release;
if (PHP_SAPI!=='cli') { exit; }
define('ABSPATH',__DIR__);
define('ARRAY_A','ARRAY_A');
require __DIR__.'/h2evo-navigation/release.php';
require __DIR__.'/h2evo-navigation/home.php';
function is_wp_error($v) { return false; }
function untrailingslashit($s) { return rtrim($s,'/'); }
function home_url() { return SITE; }
function get_permalink($id) { return $id===6 ? SITE.'/' : ''; }
function current_user_can(...$args) { return true; }
function wp_check_post_lock($id) { return false; }
function get_current_user_id() { return 1; }
function wp_get_theme() { return new class { function get_page_templates($post){ return ['elementor_canvas'=>'Canvas']; } }; }
function get_option($key) { return $GLOBALS['options'][$key]??false; }
function add_option($key,$value,...$args) {
    if (get_option($key)) { return false; }
    return update_option($key,$value);
}
function update_option($key,$value,...$args) { $GLOBALS['options'][$key]=$value; return true; }
function get_post($id,$type=null,...$args) {
    if ($id===2511) { return (object)['post_type'=>'page','post_content'=>$GLOBALS['source']]; }
    if ($id!==6) { throw new \LogicException('Unexpected read'); }
    return $type===ARRAY_A ? $GLOBALS['post'] : (object)$GLOBALS['post'];
}
function get_post_meta($id,$key=null,...$args) { return $key===null?$GLOBALS['meta']:($GLOBALS['meta'][$key]??[]); }
function wp_slash($v) { return $v; }
function wp_update_post($v,$errors) {
    if ($v['ID']!==6 || count($v)!==2) { throw new \LogicException('Unexpected post update'); }
    $GLOBALS['writes']++;
    $GLOBALS['post']['post_content']=$v['post_content'];
    return 6;
}
function update_post_meta($id,$key,$value) {
    if ($id!==6 || $key!=='_wp_page_template') { throw new \LogicException('Unexpected template write'); }
    $GLOBALS['meta'][$key]=[$value];
}
function delete_post_meta($id,$key) {
    if ($id!==6 || $key!=='_elementor_edit_mode') { throw new \LogicException('Unexpected deletion'); }
    unset($GLOBALS['meta'][$key]);
}
function clean_post_cache($id) {}
function wp_get_post_revisions($id) { return []; }
function must_stop($fn) {
    try { $fn(); } catch (\RuntimeException $e) { return; }
    throw new \LogicException('Expected guard to stop.');
}

$base=dirname(__DIR__,2).'/.local';
$block=file_get_contents($base.'/production/accueil.wp.html');
foreach ([$block,'newer content'] as $original) {
    $source=file_get_contents($base.'/site/accueil.wp.html');
    $post=['post_type'=>'page','post_status'=>'publish','post_title'=>'Home','post_name'=>'home',
           'post_content'=>$original,'post_excerpt'=>'original'];
    $meta=['_elementor_edit_mode'=>['builder'],'_elementor_data'=>['newer data'],
           '_wp_page_template'=>['elementor_canvas'],'custom'=>['kept']];
    $options=[STATE=>['step'=>'live'],'show_on_front'=>'page','page_on_front'=>6];
    $writes=0;
    must_stop(function(){ home_repair(); });
    home_backup();
    must_stop(function(){ home_backup(); });
    $meta['_elementor_data']=['concurrent change'];
    must_stop(function(){ home_repair(); });
    $meta['_elementor_data']=['newer data'];
    home_repair();
    $copy=get_option(HOME_COPY);
    guard($copy['raw']['post_content']===$original && $copy['metadata']['custom']===['kept']
        && $copy['metadata']['_elementor_edit_mode']===['builder']
        && $post['post_content']===$block && $writes===(int)($original!==$block)
        && $meta['_elementor_data']===['newer data'] && !isset($meta['_elementor_edit_mode'])
        && get_option(HOME_DONE)['step']==='done','Unexpected recovery.');
    must_stop(function(){ home_repair(); });
}
echo "Home recovery checks passed.\n";
