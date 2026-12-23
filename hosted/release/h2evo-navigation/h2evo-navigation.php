<?php
/**
 * Plugin Name: H2-Evo Navigation
 * Description: Relie les pages H2-Evo au menu WordPress Nav et propose la mise en ligne contrôlée des maquettes approuvées.
 * Version: 1.2.1
 * Requires PHP: 7.4
 */
namespace H2Evo\Navigation;

defined('ABSPATH') || exit;
require_once __DIR__.'/menu.php';
require_once __DIR__.'/previews.php';
if (is_admin()) {
    require_once __DIR__.'/release.php';
    require_once __DIR__.'/admin.php';
}
