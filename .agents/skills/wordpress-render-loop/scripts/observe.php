<?php
// Input to wp eval-file - <page-id>. Report content digests and editor state, never page copy.
if (!defined('WP_CLI') || !WP_CLI) { exit; }
$id = (int)($args[0] ?? 0);
if (wp_get_environment_type() !== 'local' || !preg_match('~^http://127\.0\.0\.1:\d+$~D',home_url())) {
    WP_CLI::error('Select a local loopback installation.');
}
$p = get_post($id);
if (!$id || !$p || $p->post_type !== 'page') { WP_CLI::error('Expected a page.'); }
$raw = (string)get_post_meta($id,'_elementor_data',true);
$tree = json_decode($raw,true);
echo wp_json_encode([
    'id'=>$p->ID, 'home'=>home_url(), 'url'=>get_permalink($id),
    'status'=>$p->post_status, 'public'=>is_post_publicly_viewable($p) && $p->post_password==='',
    'template'=>get_page_template_slug($id) ?: 'default', 'theme'=>get_stylesheet(),
    'contentHash'=>hash('sha256',$p->post_content),
    'builderMode'=>get_post_meta($id,'_elementor_edit_mode',true)==='builder',
    'elementorHash'=>$raw==='' ? null : hash('sha256',$raw),
    'roots'=>is_array($tree) ? count($tree) : null,
    'wordpress'=>get_bloginfo('version'),
    'elementor'=>defined('ELEMENTOR_VERSION') ? ELEMENTOR_VERSION : null
],JSON_UNESCAPED_SLASHES);
