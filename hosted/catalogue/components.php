<?php
// Component source for the single review page. No WordPress hooks or global CSS.
namespace H2Evo\Catalogue;

const ORIGIN = 'https://www.h2-evo.com';

function draft(string $title, string $slug, string $css, string $markup): array {
    $payload = "<!-- wp:html -->\n<style>\n" . $css . "\n</style>\n" . $markup . "\n<!-- /wp:html -->";
    if (preg_match('/<script|data:image|<form[ >]|<iframe|\son\w+\s*=/i',$payload)
        || substr_count($markup, 'class="h2v-bar"') !== 1
        || substr_count($markup, 'class="h2v-bottom"') !== 1
        || substr_count($markup,'<h1') !== 1) {
        throw new \RuntimeException('Invalid WordPress fragment.');
    }
    return [
        'title'=>$title, 'status'=>'draft', 'slug'=>$slug, 'template'=>'elementor_canvas',
        'content'=>$payload, 'comment_status'=>'closed', 'ping_status'=>'closed',
    ];
}

function saveDraft(string $path, array $draft): void {
    $json = json_encode($draft, JSON_UNESCAPED_UNICODE|JSON_UNESCAPED_SLASHES|JSON_THROW_ON_ERROR);
    if (file_put_contents($path.'.wp.html', $draft['content']) === false
        || file_put_contents($path.'.wp.json', $json) === false) {
        throw new \RuntimeException('Could not write draft files.');
    }
}

function esc(string $value): string {
    return htmlspecialchars($value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
}

function icon(string $type): string {
    $paths = [
        'arrow' => '<path d="M4 12h16m-6-6 6 6-6 6"/>',
        'down' => '<path d="M12 4v16m-6-6 6 6 6-6"/>',
        'phone' => '<path d="M6 3H4a2 2 0 0 0-2 2c.5 9 8 16.5 17 17a2 2 0 0 0 2-2v-3l-5-2-2 2a19 19 0 0 1-7-7l2-2-2-5Z"/>',
        'mail' => '<rect x="2" y="4" width="20" height="16" rx="3"/><path d="m3 6 9 7 9-7"/>',
        'message' => '<path d="M3 21l1.5-5a9 9 0 1 1 3.8 3.3Z"/><path d="M8 11h.1M12 11h.1M16 11h.1" stroke-width="2.4"/>',
        'pin' => '<path d="M20 10c0 5-8 12-8 12s-8-7-8-12a8 8 0 1 1 16 0Z"/><circle cx="12" cy="10" r="2.75"/>',
        'drop' => '<path d="M12 1.4C10 4 4.5 9.8 4.5 14.3a7.5 7.5 0 0 0 15 0C19.5 9.8 14 4 12 1.4Z" fill="currentColor" stroke="none"/><path d="M8 14a4.4 4.4 0 0 0 4 4.5" stroke="white" stroke-width="1.6"/>'
    ];
    return '<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" focusable="false" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">' . $paths[$type] . '</svg>';
}

function product(array $product, string $image): void { ?>
    <li class="h2v-product" data-model="<?=esc(substr($product['code'],0,5))?>">
        <a href="<?=esc(ORIGIN . $product['link'])?>">
            <span class="h2v-photo"><img src="<?=esc($image)?>" width="<?=(int)$product['width']?>" height="<?=(int)$product['height']?>" alt="<?=esc($product['alt'])?>" decoding="async"></span>
            <span class="h2v-meta"><span class="h2v-code"><?=esc($product['code'])?></span>
            <span class="h2v-link">Voir la fiche <?=icon('arrow')?></span></span>
        </a>
    </li>
<?php }

function contact(string $form): void { ?>
    <section class="h2v-contact" id="contact" aria-labelledby="h2v-contact-title">
        <div class="h2v-frame h2v-split">
            <div class="h2v-intro">
                <p class="h2v-kicker">Contact</p>
                <h2 id="h2v-contact-title">Quel modèle choisir&nbsp;?</h2>
                <p class="h2v-copy">Parlez-nous de vos besoins. Nous vous recontacterons pour une consultation gratuite.</p>
                <address>
                    <a href="tel:+41786753228"><?=icon('phone')?> +41 78 675 32 28</a>
                    <a href="mailto:info@h2-evo.com"><?=icon('mail')?> info@h2-evo.com</a>
                    <a href="https://wa.me/41786753228"><?=icon('message')?> Écrire sur WhatsApp</a>
                </address>
                <p class="h2v-place"><?=icon('pin')?> Case postale 102 · 1211 Genève, Suisse</p>
            </div>
            <div class="h2v-form">
                <h3>Envoyez-nous un message</h3>
                <?=$form . "\n"?>
            </div>
        </div>
    </section>
<?php }

function pageStart(string $id, bool $inlineContact): void { ?>
<div id="<?=esc($id)?>" lang="fr">
    <div class="h2v-bar">
        <div class="h2v-frame h2v-row">
            <a class="h2v-brand" href="<?=ORIGIN?>/" aria-label="H2-Evo, accueil"><?=icon('drop')?> H₂-Evo</a>
            <a class="h2v-jump" href="<?=$inlineContact ? '#contact' : ORIGIN.'/contact/'?>">Nous contacter <?=icon($inlineContact ? 'down' : 'arrow')?></a>
        </div>
    </div>
<?php }

function pageEnd(): void { ?>
    <div class="h2v-bottom">
        <div class="h2v-frame h2v-row">
            <a href="<?=ORIGIN?>/">H₂-Evo · Accueil</a>
            <a href="<?=ORIGIN?>/privacy-policy/">Confidentialité</a>
            <a href="<?=ORIGIN?>/terms-of-use/">Conditions</a>
        </div>
    </div>
</div>
<?php }

function productGrid(array $models, array $images, bool $standalone = false): void {
    $level = $standalone ? 'h1' : 'h2'; ?>
    <section class="h2v-models" aria-labelledby="h2v-title">
        <div class="h2v-frame">
            <p class="h2v-kicker">Hydrogène moléculaire</p>
            <<?=$level?> id="h2v-title">Nos générateurs</<?=$level?>>
            <ul class="h2v-grid">
                <?php foreach ($models as $i => $product) { product($product, $images[$i]); } ?>
            </ul>
        </div>
    </section>
<?php }

function catalogue(array $models, array $images, string $form): string {
    ob_start();
    pageStart('h2v-catalogue', true);
    productGrid($models, $images, true);
    echo '    ';
    contact($form);
    pageEnd();
    return trim(ob_get_clean());
}
