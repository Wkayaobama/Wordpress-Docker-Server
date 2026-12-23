<?php
// Generate a portable WordPress Canvas page and a separate inert, offline comparison.
namespace H2Evo\Catalogue;
if ( PHP_SAPI !== 'cli' ) { exit; }
require __DIR__ . '/components.php';
$private = dirname(__DIR__, 2) . '/.local';
$models = json_decode(file_get_contents(__DIR__.'/models.json'), true, 512, JSON_THROW_ON_ERROR);
$css = file_get_contents(__DIR__.'/catalogue.css');
$images = $embedded = [];
foreach ($models as $entry) {
    if (!preg_match('#^/wp-content/uploads/[a-zA-Z0-9/_\-.]+$#D', $entry['image']) || !preg_match('#^/modele-[a-z0-9\-_\+]+/$#D',$entry['link'])) {
        throw new \RuntimeException('Invalid product record.');
    }
    $images[] = ORIGIN . $entry['image'];
    $path = $private . '/' . substr($entry['code'],0,5) . '.jpg';
    if (!is_file($path) || getimagesize($path)[2] !== IMAGETYPE_JPEG) { throw new \RuntimeException('Check product JPEG.'); }
    $embedded[] = 'data:image/jpeg;base64,' . base64_encode(file_get_contents($path));
}
if (count($models) !== 4 || count(array_unique(array_column($models,'link'))) !== 4) { throw new \RuntimeException('Expected four unique products.'); }
$markup = catalogue($models, $images, '[forminator_form id="2395"]');
if (substr_count($markup,'[forminator_form') !== 1 || substr_count($markup,'class="h2v-product"') !== 4) {
    throw new \RuntimeException('Review WordPress fragment.');
}
saveDraft($private.'/catalogue', draft('H2-Evo | Générateurs et contact','gamme-et-contact',$css,$markup));
$form = '<div class="h2v-sample"><p class="h2v-preview-note">Aperçu du formulaire · Envoi désactivé</p>';
foreach (['Prénom *','Adresse de messagerie *','Numéro de téléphone','Message'] as $key=>$label) {
    $control = $key===3 ? '<textarea class="forminator-textarea" rows="3" maxlength="180" readonly></textarea>' : '<input class="forminator-input" type="text" readonly>';
    $form .= '<div class="forminator-row"><label><span class="forminator-label">'.$label.'</span>'.$control.'</label></div>';
}
$form .= '<button type="button" class="forminator-button-submit" disabled>Envoyer !</button></div>';
$comparison = file_get_contents(__DIR__.'/review.html');
$fonts = file_get_contents($private.'/review-fonts.css');
if (!$fonts) {throw new \RuntimeException('Missing review fonts.');}
$review = strtr($comparison, ['{{FONTS}}'=>$fonts, '{{STYLE}}'=>$css, '{{CONTENT}}'=>catalogue($models,$embedded,$form)]);
file_put_contents($private.'/H2Evo-Catalogue.html',$review);
echo 'Generated one draft payload and an offline comparison. No WordPress changes.' . PHP_EOL;
