<?php
namespace H2Evo\Release;
defined('ABSPATH') || exit;
require_once __DIR__.'/plan.php';

const BACKUP = 'h2evo_release_2eba59a_original';
const STATE = 'h2evo_release_2eba59a_state';
const META = ['_wp_page_template', '_elementor_edit_mode', '_elementor_data', '_elementor_page_settings', '_elementor_version'];

function guard($value, string $message): void {
    if (is_wp_error($value)) {
        throw new \RuntimeException($message.' '.$value->get_error_message());
    }
    if (!$value) { throw new \RuntimeException($message); }
}

function scope(): void {
    guard(untrailingslashit(home_url()) === SITE && (int)get_option('page_on_front') === 6
        && get_option('show_on_front') === 'page', 'Site ou accueil inattendu.');
    foreach (['manage_options','edit_theme_options','publish_pages','unfiltered_html'] as $cap) {
        guard(current_user_can($cap), 'Droits insuffisants.');
    }
    foreach (TARGETS as $id => [$source]) {
        guard(current_user_can('edit_post',$id) && current_user_can('edit_post',$source), 'Page protégée '.$id);
    }
}

function read_page(int $id): array {
    $p = get_post($id);
    guard($p && $p->post_type === 'page', 'Page introuvable '.$id);
    $data = ['post_title'=>$p->post_title, 'post_name'=>$p->post_name, 'post_status'=>$p->post_status,
             'post_content'=>$p->post_content, 'post_excerpt'=>$p->post_excerpt];
    foreach (META as $key) {
        $data['meta'][$key] = get_post_meta($id, $key, false);
    }
    return $data;
}

function current_nav(): array {
    $menu = wp_get_nav_menu_object('Nav');
    guard($menu && !is_wp_error($menu) && $menu->name === 'Nav', 'Menu Nav introuvable.');
    $items = [];
    foreach ((array)wp_get_nav_menu_items($menu->term_id) as $item) {
        $id = (int)$item->ID;
        guard(isset(NAV[$id]), 'Le menu Nav a changé. Vérifier le lien '.$id);
        $items[$id] = [
            'menu-item-type'=>$item->type, 'menu-item-object'=>$item->object,
            'menu-item-object-id'=>(int)$item->object_id, 'menu-item-position'=>(int)$item->menu_order,
            'menu-item-title'=>get_post_field('post_title',$id,'raw'),
            'menu-item-parent-id'=>(int)$item->menu_item_parent,
            'menu-item-url'=>$item->type==='custom' ? $item->url : '',
            'menu-item-target'=>$item->target, 'menu-item-classes'=>implode(' ',(array)$item->classes),
            'menu-item-description'=>$item->description, 'menu-item-attr-title'=>$item->attr_title,
            'menu-item-xfn'=>$item->xfn, 'menu-item-status'=>'publish'
        ];
    }
    guard(count($items) === count(NAV), 'Nombre de liens inattendu dans Nav.');
    return ['term'=>(int)$menu->term_id, 'items'=>$items];
}

function snapshot(): array {
    scope();
    $nav = current_nav();
    foreach (NAV as $id=>[$target]) {
        $row = $nav['items'][$id];
        $was = $id === 2120 ? 2104 : $target;
        guard($row['menu-item-type'] === 'post_type' && $row['menu-item-object-id'] === $was, 'Lien modifié '.$id);
    }
    $conflict = get_page_by_path('applications');
    guard(!$conflict || (int)$conflict->ID === 2528, 'Adresse /applications/ déjà utilisée.');
    guard(get_post_status(2238)==='publish' && get_permalink(2238)===SITE.'/contact/', 'Vérifier Contact.');
    $pages = [];
    foreach (TARGETS as $id => [$source,$path]) {
        $p = read_page($id);
        $templates=wp_get_theme()->get_page_templates(get_post($id));
        $originalTemplate=get_page_template_slug($id);
        guard(isset($templates['elementor_canvas']) && (!$originalTemplate || isset($templates[$originalTemplate])),
            'Modèle de page indisponible '.$id);
        guard($p['post_status'] === ($id===2528 ? 'draft' : 'publish'), 'État inattendu '.$id);
        if ($id!==2528) { guard(get_permalink($id)===SITE.$path, 'Vérifier le permalien '.$id); }
        if (function_exists('wp_check_post_lock')) { guard(!wp_check_post_lock($id), 'Page en cours de modification '.$id); }
        $draft = read_page($source);
        guard($draft['post_status']==='draft' && get_page_template_slug($source)==='elementor_canvas', 'Brouillon inattendu '.$source);
        public_block($id,$draft['post_content']);
        $pages[$id]=$p;
    }
    return ['pages'=>$pages, 'nav'=>$nav];
}

function stage(): void {
    $s = snapshot();
    guard(add_option(BACKUP, $s, '', 'no'), 'Une sauvegarde existe déjà.');
    guard(get_option(BACKUP) === $s, 'Relecture de la sauvegarde impossible.');
    guard(add_option(STATE, ['step'=>'staged'], '', 'no'), 'État de préparation inattendu.');
}

function write_nav(array $nav): void {
    foreach ($nav['items'] as $id=>$row) {
        foreach (['menu-item-title','menu-item-attr-title','menu-item-description'] as $field) {
            $row[$field] = wp_slash($row[$field]);
        }
        guard(wp_update_nav_menu_item($nav['term'], $id, $row), 'Échec du lien '.$id);
    }
    clean_term_cache($nav['term'], 'nav_menu');
}

function release_nav(array $before): void {
    $items = [];
    foreach (NAV as $id=>[$object,$label,$parent]) {
        $item = $before['items'][$id];
        $item['menu-item-title']=$label;
        $item['menu-item-position']=count($items)+1;
        $item['menu-item-parent-id']=$parent;
        $item['menu-item-object-id']=$object;
        if ($parent) {
            $item['menu-item-type']='custom';
            $item['menu-item-object']='custom';
            $item['menu-item-url']=SITE.TARGETS[$object][1];
        }
        $items[$id]=$item;
    }
    write_nav(['term'=>$before['term'],'items'=>$items]);
    $actual=current_nav()['items'];
    guard(array_keys($actual)===array_keys(NAV),'Ordre du menu inattendu.');
    foreach (NAV as $id=>[$object,$label,$parent]) {
        $item=$actual[$id];
        guard($item['menu-item-parent-id']===$parent &&
            ($parent ? $item['menu-item-url']===SITE.TARGETS[$object][1] : $item['menu-item-object-id']===$object),
            'Navigation incorrecte '.$id);
    }
}

function save_page(int $id, string $body): void {
    $update=['ID'=>$id, 'post_content'=>$body, 'post_status'=>'publish'];
    if ($id===2528) { $update += ['post_title'=>'Applications', 'post_name'=>'applications']; }
    delete_post_meta($id,'_elementor_edit_mode');
    update_post_meta($id,'_wp_page_template','elementor_canvas');
    guard(wp_update_post(wp_slash($update),true), 'Enregistrement impossible '.$id);
    clean_post_cache($id);
    $p=read_page($id);
    guard($p['post_status']==='publish' && $p['post_content']===$body
        && get_page_template_slug($id)==='elementor_canvas' && get_permalink($id)===SITE.TARGETS[$id][1],
        'Vérification de page impossible '.$id);
}

function fingerprint(): string {
    $set=[current_nav()];
    foreach (TARGETS as $id=>$_) { $set[]=read_page($id); }
    return hash('sha256',serialize($set));
}

function rollback(): void {
    scope();
    $state=get_option(STATE);
    $original=get_option(BACKUP);
    guard($original && in_array($state['step']??'', ['applying','live','restoring'],true), 'Restauration indisponible.');
    if ($state['step']==='live') {
        guard(hash_equals($state['fingerprint'],fingerprint()), 'Changements intervenus après publication. Comparer avant de restaurer.');
    }
    $state['step']='restoring';
    update_option(STATE,$state,false);
    if (!empty($state['menu'])) { write_nav($original['nav']); }
    foreach (array_reverse($state['started']) as $id) {
        $post=$original['pages'][$id];
        $meta=$post['meta'];
        unset($post['meta']);
        guard(wp_update_post(wp_slash(['ID'=>$id]+$post),true), 'Restaurer la page '.$id);
        foreach ($meta as $name=>$values) {
            if (get_post_meta($id,$name,false)===$values) { continue; }
            delete_post_meta($id,$name);
            foreach ($values as $v) { add_post_meta($id,$name,wp_slash($v)); }
        }
        clean_post_cache($id);
        guard(read_page($id)===$original['pages'][$id], 'Comparer la restauration '.$id);
    }
    update_option(STATE,['step'=>'restored'],false);
}

function publish_release(): void {
    guard((get_option(STATE)['step']??'')==='staged', 'Préparer la sauvegarde avant publication.');
    $original=get_option(BACKUP);
    guard(snapshot()===$original, 'Le contenu ou le menu a changé depuis la sauvegarde.');
    $blocks=[];
    foreach (TARGETS as $id=>[$source]) {
        $blocks[$id]=public_block($id,get_post($source)->post_content);
    }
    $state=['step'=>'applying','started'=>[],'menu'=>false];
    guard(update_option(STATE,$state,false), 'Publication déjà en cours.');
    try {
        foreach ($blocks as $id=>$block) {
            $state['started'][]=$id;
            guard(update_option(STATE,$state,false), 'Échec du journal.');
            save_page($id,$block);
        }
        $state['menu']=true;
        guard(update_option(STATE,$state,false),'Échec du journal du menu.');
        release_nav($original['nav']);
        $state['step']='live';
        $state['fingerprint']=fingerprint();
        guard(update_option(STATE,$state,false),'État final non confirmé.');
    } catch (\Throwable $e) {
        rollback();
        throw $e;
    }
}
