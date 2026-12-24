<?php
namespace H2Evo\Navigation;

defined('ABSPATH') || exit;

const PAGE_PATHS = [
    6 => '/', 777 => '/wellness-2/', 2528 => '/applications/',
    2352 => '/naturopathie/', 928 => '/wellness/', 872 => '/sport-3/', 2332 => '/gaming/',
];

const CONTACT_URL = 'https://www.h2-evo.com/#contact';

// Preserve the accessible home link and wordmark. Only replace its original inline icon.
function brand_logo(string $content): string {
    return preg_replace_callback(
        '~(<a class="h2v-brand"[^>]*>\s*)<svg\b[^>]*>(?:(?!</svg>).)*</svg>(?=\s*H₂-Evo</a>)~s',
        static function (array $match): string {
            return $match[1].'<img class="h2v-logo" src="https://www.h2-evo.com/wp-content/uploads/2024/07/Picture3.png" width="134" height="167" alt="">';
        }, $content, 1
    ) ?? $content;
}

// Match local absolute and root-relative URLs. Leave external destinations alone.
function menu_path(string $url): string {
    $parts = parse_url($url);
    if (!$parts || (isset($parts['host']) && !in_array(strtolower($parts['host']), ['www.h2-evo.com','h2-evo.com'], true))) {
        return '';
    }
    $path = $parts['path'] ?? '';
    return substr($path, 0, 1) === '/' ? rtrim($path, '/').'/' : '';
}

function is_contact_url(string $url): bool {
    return $url === CONTACT_URL || (menu_path($url) === '/contact/' && strpbrk($url, '?#') === false);
}

// The theme and Elementor menus also read Nav. Keep the saved page item and its position.
function contact_menu_items($items) {
    if (!is_array($items) || is_admin() || (defined('REST_REQUEST') && REST_REQUEST)) { return $items; }
    foreach ($items as $key => $item) {
        if ((int) ($item->ID ?? 0) === 2260 && is_contact_url((string) ($item->url ?? ''))) {
            $items[$key] = clone $item;
            $items[$key]->url = CONTACT_URL;
        }
    }
    return $items;
}
add_filter('wp_get_nav_menu_items', __NAMESPACE__.'\\contact_menu_items', 20);

function link_attributes($item, int $page_id): string {
    $url = is_contact_url($item->url) ? ($page_id === 6 ? '#contact' : CONTACT_URL) : $item->url;
    $attributes = ' href="'.esc_url($url).'"';
    $rel = trim((string) ($item->xfn ?? ''));
    if (($item->target ?? '') === '_blank') {
        $attributes .= ' target="_blank"';
        $rel = trim($rel.' noopener');
    }
    return $attributes.($rel !== '' ? ' rel="'.esc_attr($rel).'"' : '');
}

function render_menu(array $items, int $page_id): string {
    $groups = [];
    foreach ($items as $item) {
        if (empty($item->ID) || empty($item->title) || empty($item->url) || !esc_url($item->url) || !empty($item->_invalid)) {
            continue;
        }
        $groups[(int) $item->menu_item_parent][] = $item;
    }
    if (empty($groups[0]) || !isset(PAGE_PATHS[$page_id])) {
        return '';
    }
    $current = PAGE_PATHS[$page_id];
    $html = '<nav class="h2v-nav h2v-cms" id="h2v-navigation" aria-label="Navigation principale">';
    foreach ($groups[0] as $item) {
        $children = $groups[(int) $item->ID] ?? [];
        // A homepage fragment must not give Contact the current-page state of Accueil.
        $path = is_contact_url($item->url) ? '/contact/' : menu_path($item->url);
        $active = $path === $current ? ' aria-current="page"' : '';
        $submenu = '';
        foreach ($children as $child) {
            $selected = menu_path($child->url) === $current;
            if ($selected && !$active) {
                $active = ' aria-current="location"';
            }
            $submenu .= '<a'.link_attributes($child, $page_id).($selected ? ' aria-current="page"' : '').'>'
                .esc_html($child->title).'</a>';
        }
        $label = esc_html($item->title);
        $html .= '<div class="h2v-entry'.($path === '/contact/' ? ' h2v-cta' : '').($children ? ' h2v-parent' : '').'">';
        $html .= '<a'.link_attributes($item, $page_id).$active.'>'.$label.'</a>';
        if ($children) {
            $html .= '<details class="h2v-children"><summary aria-label="'.esc_attr('Sous-menu '.$item->title).'"></summary>'
                .'<div class="h2v-submenu">'.$submenu.'</div></details>';
        }
        $html .= '</div>';
    }
    return $html.'</nav>';
}

function integrate_menu(string $content, array $items, int $page_id): string {
    if (strpos($content, '<div id="h2v-') === false || strpos($content, 'id="h2v-navigation"') === false) {
        return $content;
    }
    if (isset(PAGE_PATHS[$page_id]) && $page_id !== 6) {
        $content = str_replace('<a class="h2v-action" href="https://www.h2-evo.com/contact/"',
            '<a class="h2v-action" href="'.CONTACT_URL.'"', $content);
    }
    $nav = render_menu($items, $page_id);
    if (!$nav) {
        return $content;
    }
    $html = preg_replace_callback('~<nav class="h2v-nav" id="h2v-navigation"[^>]*>.*?</nav>~s',
        static function () use ($nav) { return $nav; }, $content, 1, $count);
    if ($html === null || !$count) {
        return $content;
    }
    if ($page_id === 2528) {
        // Map cards to stable CMS item IDs even if an editor renames or reorders the links.
        $cards = [1704 => 'Wellness', 1702 => 'Sport', 2371 => 'Gaming'];
        foreach ($items as $item) {
            if (!isset($cards[$item->ID]) || empty($item->url) || !esc_url($item->url) || !empty($item->_invalid)) {
                continue;
            }
            $pattern = '~<a class="h2v-app-link" href="[^"]*">(?='.$cards[$item->ID].'\s)~';
            $html = preg_replace_callback($pattern, static function () use ($item, $page_id) {
                return '<a class="h2v-app-link"'.link_attributes($item, $page_id).'>';
            }, $html, 1) ?? $html;
        }
    }
    return $html;
}

add_filter('the_content', static function ($content) {
    if (!is_page(array_keys(PAGE_PATHS)) || strpos($content, 'id="h2v-navigation"') === false) {
        return $content;
    }
    $content = brand_logo($content);
    $menu = wp_get_nav_menu_object('nav') ?: wp_get_nav_menu_object('Nav');
    $items = $menu ? wp_get_nav_menu_items($menu->term_id) : false;
    return $items ? integrate_menu($content, $items, (int) get_queried_object_id()) : $content;
}, 20);

add_action('wp_enqueue_scripts', static function () {
    if (is_page(array_keys(PAGE_PATHS))) {
        wp_enqueue_style('h2evo-navigation', plugins_url('menu.css', __FILE__), [], '1.2.0');
        wp_enqueue_script('h2evo-navigation', plugins_url('menu.js', __FILE__), [], '1.0.0', true);
    }
});
