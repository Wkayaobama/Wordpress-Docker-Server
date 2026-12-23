<?php
namespace H2Evo\Release;
defined('ABSPATH') || exit;

// Source ID, public URL path and SHA-256 of the exact reviewed block. Homepage last.
const SITE = 'https://www.h2-evo.com';
const TARGETS = [
    2528 => [2528, '/applications/', '36bdccc1f9a773166ad958d8cc0abddbe75dd0cb2ae3b0c6ef0cba677eca22fe'],
    777  => [2514, '/wellness-2/', '143fd9cdc3a86337d2a2af54c388979ca22d1ad73cc05b16ff01a177fcea5410'],
    2352 => [2521, '/naturopathie/', '13b2387f000cf0e5d60946423399b2a66a85d073157bf0ff54fa95cf9c1d93f3'],
    928  => [2519, '/wellness/', 'bd4828f2d92291210d3f246941581d3abdb84b1831d6c7f8eb945714dc62b278'],
    872  => [2517, '/sport-3/', 'de63511f80743af1638a1aca4aa9fec1932f5f11ba6d8480ba8242b3d3f4ac8f'],
    2332 => [2523, '/gaming/', '3ae505ad200c007c6e9bdad1af4118e5dbcb88f75cb4f43e78b4e37ce4269011'],
    6    => [2511, '/', '1ec374b05c31ab4a131e0463f3bb1d0f5ac3be93d790043c5d3b432ddc30a40f'],
];
// Existing Nav items, in publication order. No deletion or duplication of menu items.
const NAV = [
    1697 => [6, 'Accueil', 0],
    1701 => [777, 'Santé', 0],
    2120 => [2528, 'Applications', 0],
    1704 => [928, 'Wellness', 2120],
    1702 => [872, 'Sport', 2120],
    2371 => [2332, 'Gaming', 2120],
    2370 => [2352, 'Naturopathie', 0],
    2260 => [2238, 'Contact', 0],
];

function public_block(int $id, string $block): string {
    $block = trim(str_replace("\r\n", "\n", $block));
    if (hash('sha256', $block) !== TARGETS[$id][2]) {
        throw new \RuntimeException('Révision différente du bloc approuvé, page '.TARGETS[$id][0].' ('.strlen($block).' octets).');
    }
    foreach (TARGETS as [$source, $path]) {
        $block = str_replace(SITE.'/?page_id='.$source.'&amp;preview=true', SITE.$path, $block);
    }
    if (strpos($block, 'preview=') !== false || strpos($block, 'page_id=') !== false ||
        substr_count($block, 'class="h2v-nav"') !== 1 || substr_count($block, '<h1') !== 1) {
        throw new \RuntimeException('Vérifier les liens ou la structure de la page '.$id);
    }
    return $block;
}
