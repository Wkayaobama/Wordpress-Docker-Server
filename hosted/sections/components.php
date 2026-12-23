<?php
namespace H2Evo\Catalogue;
require_once __DIR__.'/../catalogue/components.php';

function assetUrl(array $asset, bool $offline): string {
    $path = $asset['path'];
    if (!preg_match('~^\d{4}/\d{2}/[\w.-]+\.(jpg|mp4)$~D', $path)) {
        throw new \InvalidArgumentException('Unexpected media path.');
    }
    return $offline ? basename($path) : ORIGIN.'/wp-content/uploads/'.$path;
}

function visual(array $item, bool $offline): void {
    $assets = $item['assets'];
    $src = esc(assetUrl($assets[0], $offline));
    $alt = esc($assets[0]['alt']);
    switch ($item['media']) {
        case 'image': ?>
            <img src="<?=$src?>" width="900" height="675" alt="<?=$alt?>">
<?php       break;
        case 'video': ?>
            <video src="<?=$src?>" aria-label="<?=$alt?>" width="720" height="1280" playsinline controls controlslist="nodownload" loop preload="metadata">
                <a href="<?=$src?>">Voir la vidéo</a>
            </video>
<?php       break;
        case 'slides':
            if (count($assets) !== 3) { throw new \InvalidArgumentException('Expected three sport photos.'); } ?>
<?php       foreach ($assets as $asset): ?>
                <img src="<?=esc(assetUrl($asset,$offline))?>" alt="<?=esc($asset['alt'])?>">
<?php       endforeach; ?>
            <label class="h2v-pause"><input type="checkbox"><span>Pause du diaporama</span></label>
<?php       break;
        default: throw new \InvalidArgumentException('Unknown media slot.');
    }
}

function feature(array $item, int $index, bool $offline): void {
    $level = $index === 0 ? 'h1' : 'h2';
    $anchor = 'h2v-title-'.($index+1);
    if (!in_array($item['link'], ['/contact/', '/beauty/', '/sport-3/'], true)) {
        throw new \InvalidArgumentException('Unexpected service link.');
    } ?>
    <section class="h2v-feature<?=empty($item['reverse'])?'':' h2v-reverse'?>" aria-labelledby="<?=$anchor?>">
        <div class="h2v-frame h2v-pair">
            <div class="h2v-words">
                <p class="h2v-kicker"><?=esc($item['label'])?></p>
                <<?=$level?> id="<?=$anchor?>"><?=esc($item['title'])?></<?=$level?>>
                <p class="h2v-lead"><?=esc($item['intro'])?></p>
                <a class="h2v-action" href="<?=esc(!empty($item['localContact']) ? '#contact' : ORIGIN.$item['link'])?>"><?=esc($item['action'])?> <?=icon('arrow')?></a>
            </div>
            <div class="h2v-visual h2v-<?=esc($item['media'])?>">
<?php       visual($item,$offline); ?>
            </div>
        </div>
    </section>
<?php }

function figure(array $fact): void { ?>
            <div class="h2v-stat">
                <strong><?=esc($fact['value'])?></strong>
                <span><?=esc($fact['caption'])?></span>
            </div>
<?php }

function about(array $page): void { ?>
    <div class="h2v-about">
        <div class="h2v-frame h2v-pair">
            <div class="h2v-facts">
<?php       foreach ($page['facts'] as $fact) { figure($fact); } ?>
            </div>
            <section class="h2v-prose" aria-labelledby="h2v-about-title">
                <h2 id="h2v-about-title">À propos de nous</h2>
<?php       foreach ($page['about'] as $paragraph): ?>
                <p><?=esc($paragraph)?></p>
<?php       endforeach; ?>
            </section>
        </div>
    </div>
<?php }

function sections(string $key, array $page, bool $offline): string {
    ob_start();
    pageStart('h2v-'.$key, false);
    foreach ($page['features'] as $index => $item) { feature($item,$index,$offline); }
    if (isset($page['facts'])) { about($page); }
    pageEnd();
    return trim(ob_get_clean());
}
