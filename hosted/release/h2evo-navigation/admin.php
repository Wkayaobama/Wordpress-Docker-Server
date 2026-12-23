<?php
namespace H2Evo\Release;
defined('ABSPATH') || exit;
require_once __DIR__.'/home.php';

// No writes on installation, activation or GET. Only a signed-in administrator can run a step.
add_action('admin_menu', static function () {
    add_management_page('H2-Evo', 'H2-Evo', 'manage_options', 'h2evo-release', __NAMESPACE__.'\\release_screen');
});

function release_screen(): void {
    if (!current_user_can('manage_options')) { wp_die('Accès refusé.'); }
    echo '<div class="wrap"><h1>H2-Evo · Mise en ligne</h1>';
    if ($_SERVER['REQUEST_METHOD']==='POST') {
        check_admin_referer('h2evo_release_step');
        try {
            $step = sanitize_key($_POST['h2evo_step'] ?? '');
            if ($step==='stage') { stage(); }
            elseif ($step==='publish') { publish_release(); }
            elseif ($step==='restore') { rollback(); }
            elseif ($step==='home_backup') { home_backup(); }
            elseif ($step==='home_repair') { home_repair(); }
            else { throw new \RuntimeException('Action non reconnue.'); }
        } catch (\Throwable $e) {
            echo '<div class="notice notice-error"><p>'.esc_html($e->getMessage()).'</p></div>';
        }
    }
    $state = get_option(STATE, ['step'=>'ready'])['step'];
    $steps = [
        'ready'=>['Aucune publication effectuée.', 'stage', 'Vérifier et sauvegarder'],
        'staged'=>['Sauvegarde vérifiée. Pages et menu inchangés.', 'publish', 'Publier les 7 pages et mettre à jour Nav'],
        'live'=>['7 pages publiées et menu Nav vérifié. Sauvegarde conservée.', 'restore', 'Restaurer les pages et le menu précédents'],
        'applying'=>['Publication en cours. Ne restaurer qu’en cas d’interruption.', 'restore', 'Restaurer les éléments commencés'],
        'restoring'=>['Restauration commencée.', 'restore', 'Reprendre la restauration'],
        'restored'=>['Pages et menu restaurés.', '', '']
    ];
    [$message,$action,$label]=$steps[$state];
    echo '<p><strong>'.esc_html($message).'</strong></p><p>Les adresses et la sélection de la page d’accueil restent en place. Les trois liens personnalisés seront placés sous Applications.</p><ul>';
    foreach (TARGETS as $id=>[$source,$path]) {
        echo '<li>'.esc_html("$source → $id · $path").'</li>';
    }
    echo '</ul>';
    if ($action) {
        echo '<form method="post">';
        wp_nonce_field('h2evo_release_step');
        echo '<input type="hidden" name="h2evo_step" value="'.esc_attr($action).'">';
        submit_button($label, $action==='restore' ? 'secondary' : 'primary');
        echo '</form>';
    }
    if ($state==='live') { home_repair_panel(); }
    echo '</div>';
}
