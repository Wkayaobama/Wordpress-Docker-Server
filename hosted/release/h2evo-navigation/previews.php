<?php
namespace H2Evo\Navigation;

defined('ABSPATH') || exit;

// Adapt only the original machine cards. Existing page content and rollback records stay intact.
function machine_previews(string $content): string {
    if (strpos($content, 'class="h2v-product"') === false) { return $content; }
    return preg_replace_callback(
        '~(<li class="h2v-product" data-model="KK40[1-4]">\s*)<a\b[^>]*>((?:(?!</li>).)*?)</a>(\s*</li>)~s',
        static function (array $m): string {
            $icon = '<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="10" cy="10" r="7"/><path d="m15 15 6 6M7 10h6m-3-3v6"/></svg>';
            $body = preg_replace('~<span class="h2v-link">.*?</span>~s',
                '<span class="h2v-link">Agrandir la photo '.$icon.'</span>', $m[2], 1);
            return $m[1].'<button class="h2v-enlarge" type="button" aria-haspopup="dialog">'.$body.'</button>'.$m[3];
        }, $content
    ) ?? $content;
}

add_filter('the_content', static function ($content) {
    return is_page(array_keys(PAGE_PATHS)) ? machine_previews($content) : $content;
}, 18);

add_action('wp_enqueue_scripts', static function () {
    if (is_page([6,777,2352,928,872,2332])) {
        wp_enqueue_style('h2evo-previews', plugins_url('previews.css',__FILE__), [], '1.1.1');
        wp_enqueue_script('h2evo-previews', plugins_url('previews.js',__FILE__), [], '1.1.1', true);
    }
});
