<?php
namespace H2Evo\Release;
defined('ABSPATH') || exit;

// One incident, one immutable backup. Never invoke the multi-page publication or its rollback.
const HOME_COPY = 'h2evo_home_6_before_repair_120';
const HOME_DONE = 'h2evo_home_6_after_repair_120';
const HOME_HASH = '1ecc034f3bdde73bcab00aa96353ce7165552d809e28a349798f10013c2c6f6c';

function home_scope(): array {
    guard(untrailingslashit(home_url())===SITE && (int)get_option('page_on_front')===6
        && get_option('show_on_front')==='page' && get_permalink(6)===SITE.'/'
        && (get_option(STATE)['step']??'')==='live', 'Accueil ou version inattendue.');
    foreach (['manage_options','publish_pages','unfiltered_html'] as $cap) {
        guard(current_user_can($cap),'Droits insuffisants.');
    }
    guard(current_user_can('edit_post',6) && !wp_check_post_lock(6), 'Accueil verrouillé ou protégé.');
    $p=read_page(6);
    guard($p['post_status']==='publish' && isset(wp_get_theme()->get_page_templates(get_post(6))['elementor_canvas']),
        'Vérifier la publication et le modèle Canvas.');
    return $p;
}

function approved_home(string $current): string {
    if (hash('sha256',$current)===HOME_HASH) { return $current; }
    $source=get_post(TARGETS[6][0]);
    if ($source && $source->post_type==='page'
        && hash('sha256',trim(str_replace("\r\n","\n",$source->post_content)))===TARGETS[6][2]) {
        $block=public_block(6,$source->post_content);
        if (hash('sha256',$block)===HOME_HASH) { return $block; }
    }
    foreach (wp_get_post_revisions(6) as $revision) {
        if (hash('sha256',$revision->post_content)===HOME_HASH) { return $revision->post_content; }
    }
    throw new \RuntimeException('Bloc approuvé introuvable. Aucune modification.');
}

function home_backup(): void {
    $page=home_scope();
    $block=approved_home($page['post_content']);
    guard($page['post_content']!==$block || $page['meta']['_elementor_edit_mode'] ||
        $page['meta']['_wp_page_template']!==['elementor_canvas'], 'Accueil déjà conforme.');
    $copy=['page'=>$page,'raw'=>get_post(6,ARRAY_A,'raw'),'metadata'=>get_post_meta(6),
           'saved'=>gmdate('c'),'by'=>get_current_user_id()];
    guard(add_option(HOME_COPY,$copy,'','no') && get_option(HOME_COPY)===$copy,
        'Sauvegarde non confirmée. Aucune modification de la page.');
}

function home_repair(): void {
    $page=home_scope();
    $copy=get_option(HOME_COPY);
    guard($copy && $page===$copy['page'] && !get_option(HOME_DONE), 'Comparer les modifications avant de poursuivre.');
    $block=approved_home($page['post_content']);
    guard(hash('sha256',$block)===HOME_HASH && home_scope()===$page, 'Accueil modifié.');
    guard(add_option(HOME_DONE,['step'=>'running'],'','no'), 'Réparation déjà commencée.');
    if ($page['post_content']!==$block) {
        guard(wp_update_post(wp_slash(['ID'=>6,'post_content'=>$block]),true),'Enregistrement impossible.');
    }
    if ($page['meta']['_wp_page_template']!==['elementor_canvas']) {
        update_post_meta(6,'_wp_page_template','elementor_canvas');
    }
    if ($page['meta']['_elementor_edit_mode']) { delete_post_meta(6,'_elementor_edit_mode'); }
    clean_post_cache(6);
    $after=read_page(6);
    guard($after['post_content']===$block && !$after['meta']['_elementor_edit_mode']
        && $after['meta']['_wp_page_template']===['elementor_canvas'] && get_permalink(6)===SITE.'/',
        'Contrôler la page 6. Sauvegarde conservée.');
    guard(update_option(HOME_DONE,['step'=>'done','hash'=>hash('sha256',serialize($after))],false),
        'Vérifier le journal de réparation.');
}

function home_repair_panel(): void {
    $copy=get_option(HOME_COPY);
    $done=get_option(HOME_DONE);
    echo '<hr><h2>Accueil uniquement · page 6</h2>';
    if ($copy) {
        $page=$copy['page'];
        echo '<p>Copie indépendante conservée · '.esc_html($copy['saved']).'. Bloc approuvé présent avant réparation : '
            .(hash('sha256',$page['post_content'])===HOME_HASH?'oui':'non').'. Mode Elementor enregistré : '
            .($page['meta']['_elementor_edit_mode']?'oui':'non').'.</p>';
    }
    if ($done) {
        echo $done['step']==='done' ? '<p>Accueil rétabli et vérifié. Menu et autres pages inchangés.</p>'
            : '<p>Opération commencée. Comparer la page et la sauvegarde.</p>';
        return;
    }
    echo '<form method="post">';
    wp_nonce_field('h2evo_release_step');
    echo '<input type="hidden" name="h2evo_step" value="'.($copy?'home_repair':'home_backup').'">';
    submit_button($copy?'Rétablir uniquement le bloc approuvé de la page 6':'Sauvegarder uniquement la page 6');
    echo '</form>';
}
