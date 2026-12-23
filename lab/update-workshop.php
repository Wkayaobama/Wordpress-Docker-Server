<?php
// Only the practice runner substitutes the generated block and passes it on stdin.
if (!defined('WP_CLI') || !WP_CLI) { exit; }
$id=(int)($args[0]??0);
$page=get_post($id);
$body=base64_decode('__WORKSHOP_BASE64__',true);
if (!$id || !$page || !$body || $id===(int)($args[2]??0)
    || wp_get_environment_type()!=='local' || home_url()!=='http://127.0.0.1:8093'
    || $page->post_type!=='page' || $page->post_status!=='publish' || $page->post_password!==''
    || get_page_template_slug($id)!=='elementor_canvas' || get_post_meta($id,'_elementor_edit_mode',true)
    || !current_user_can('edit_post',$id) || !current_user_can('unfiltered_html')
    || substr_count($page->post_content,'id="ws-overview"')!==1
    || !hash_equals(hash('sha256',$page->post_content),$args[1]??'')) {
    WP_CLI::error('Wrong page, editor, or revision.');
}
require_once ABSPATH.'wp-admin/includes/post.php';
$lock=(int)get_post_meta($id,'_edit_lock',true);
// A browser and this CLI can share lab_editor. WordPress otherwise exempts the same user.
if (wp_check_post_lock($id) || $lock>time()-(int)apply_filters('wp_check_post_lock_window',150)) {
    WP_CLI::error('Page is being edited.');
}
$updated=wp_update_post(wp_slash(['ID'=>$id,'post_content'=>$body]),true);
if (is_wp_error($updated) || $updated!==$id || get_post($id)->post_content!==$body) {
    WP_CLI::error('Verify workshop content.');
}
echo 'updated';
