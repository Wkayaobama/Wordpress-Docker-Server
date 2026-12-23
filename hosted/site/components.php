<?php
namespace H2Evo\Catalogue;
require_once __DIR__.'/../sections/components.php';

function localLink(string $path): string {
    if (!preg_match('~^/(?:[a-zA-Z0-9_+-]+/)*$~D', $path)) {
        throw new \InvalidArgumentException('Unexpected internal link '.$path);
    }
    return esc(ORIGIN.$path);
}

function siteHeader(array $menu, string $key, bool $offline): string {
    $apps = $menu['applications'][2];
    ob_start(); ?>
    <div class="h2v-bar">
        <header class="h2v-site-head h2v-frame">
            <a class="h2v-brand" href="<?=ORIGIN?>/" aria-label="H2-Evo, accueil"><?=icon('drop')?> H₂-Evo</a>
            <details class="h2v-toggle">
                <summary aria-controls="h2v-navigation">Menu <span aria-hidden="true"></span></summary>
            </details>
            <nav class="h2v-nav" id="h2v-navigation" aria-label="Navigation principale">
<?php foreach ($menu as $target=>[$label,$path]):
    $url = ($key==='accueil' && $target==='contact') ? '#contact' : reviewLink($target,$path,$offline);
    $current = $target===$key ? 'page' : ($target==='applications' && isset($apps[$key]) ? 'location' : ''); ?>
                <a href="<?=$url?>"<?=$current ? ' aria-current="'.$current.'"' : ''?>><?=esc($label)?></a>
<?php endforeach; ?>
            </nav>
        </header>
    </div>
<?php return ob_get_clean();
}

function coverUrl(string $path, bool $offline): string {
    if (!preg_match('~^/wp-content/uploads/\d{4}/\d{2}/[\w.-]+\.(?:png|jpe?g|webp)$~iD',$path)) {
        throw new \InvalidArgumentException('Unexpected media filename.');
    }
    return esc($offline ? basename($path) : ORIGIN.$path);
}

function hero(bool $offline): void { ?>
    <section class="h2v-hero" aria-labelledby="h2v-home">
        <div class="h2v-scenes" aria-hidden="true">
<?php foreach (['h22.png','h2.png','jong-marshes-79mNMAvSORg-unsplash.jpg'] as $i=>$file): ?>
            <img alt="" src="<?=coverUrl('/wp-content/uploads/2023/04/'.$file,$offline)?>" fetchpriority="<?=$i===0?'high':'low'?>">
<?php endforeach; ?>
        </div>
        <div class="h2v-frame h2v-headline">
            <h1 id="h2v-home">H2-Evo</h1>
            <p>Molecular hydrogen</p>
            <a class="h2v-action" href="#contact">Prendre rendez-vous <?=icon('down')?></a>
        </div>
        <label class="h2v-motion"><input type="checkbox" aria-label="Pause du diaporama d’accueil"><span aria-hidden="true"></span></label>
    </section>
<?php }

function biography(array $bio, bool $offline): void {
    if (count($bio['paragraphs'])!==5) { throw new \RuntimeException('Check biography source.'); } ?>
    <section class="h2v-bio" id="qui-suis-je" aria-labelledby="h2v-bio-title">
        <div class="h2v-frame h2v-bio-layout">
            <div class="h2v-bio-title">
                <h2 id="h2v-bio-title"><?=esc($bio['title'])?></h2>
                <span><?=esc($bio['name'])?></span>
                <img src="<?=coverUrl($bio['portrait'],$offline)?>" width="640" height="640" loading="lazy" alt="<?=esc($bio['name'])?>">
            </div>
            <div class="h2v-story">
<?php foreach ($bio['paragraphs'] as $text): ?>
                <p><?=esc($text)?></p>
<?php endforeach; ?>
            </div>
        </div>
    </section>
<?php }

function homepage(array $pages,array $models,array $images,string $form,bool $offline): void {
    hero($offline);
    $intro = $pages['presentation']['features'][0];
    $intro['localContact'] = true;
    feature($intro,1,$offline);
    about($pages['presentation']);
    biography($pages['biography'],$offline);
    productGrid($models,$images);
    foreach ($pages['services']['features'] as $i=>$item) { feature($item,$i+2,$offline); }
    contact($form);
}

function applicationIndex(array $copy,array $destinations,array $services,bool $offline): void { ?>
    <section class="h2v-apps" aria-labelledby="h2v-app-title">
        <div class="h2v-frame">
            <p class="h2v-kicker">Applications</p>
            <h1 id="h2v-app-title"><?=esc($copy['title'])?></h1>
            <p class="h2v-lead"><?=esc($copy['intro'])?></p>
            <div class="h2v-app-grid">
<?php foreach ($destinations as $key=>[$label,$path]):
    $record = $services[$key]; ?>
                <article class="h2v-app-card">
                    <img src="<?=coverUrl($record['image'],$offline)?>" alt="<?=esc($record['alt'])?>">
                    <h2><a class="h2v-app-link" href="<?=reviewLink($key,$path,$offline)?>"><?=esc($label)?> <?=icon('arrow')?></a></h2>
                    <p><?=esc($copy['summaries'][$key])?></p>
                </article>
<?php endforeach; ?>
            </div>
        </div>
    </section>
    <div class="h2v-frame h2v-app-help">
        <h2><?=esc($copy['question'])?></h2>
        <a class="h2v-action" href="<?=ORIGIN?>/contact/">Poser une question <?=icon('arrow')?></a>
    </div>
<?php }

function appointmentGuide(array $guide): void { ?>
    <section class="h2v-guide" aria-labelledby="h2v-guide-title">
        <div class="h2v-frame h2v-guide-layout">
            <div>
                <p class="h2v-kicker">Avant votre rendez-vous</p>
                <h2 id="h2v-guide-title"><?=esc($guide['title'])?></h2>
            </div>
            <div class="h2v-questions">
<?php foreach ($guide['questions'] as [$question,$answer]): ?>
                <details>
                    <summary><?=esc($question)?></summary>
                    <p><?=esc($answer)?></p>
                </details>
<?php endforeach; ?>
            </div>
        </div>
    </section>
<?php }

function service(string $key,array $record): void { ?>
    <section class="h2v-feature h2v-service" aria-labelledby="h2v-service-title">
        <div class="h2v-frame h2v-pair">
            <div class="h2v-words">
                <p class="h2v-kicker"><?=esc($record['label'])?></p>
                <h1 id="h2v-service-title"><?=esc($record['title'])?></h1>
                <p class="h2v-lead"><?=esc($record['intro'])?></p>
                <a class="h2v-action" href="<?=ORIGIN?>/contact/">Prendre rendez-vous <?=icon('arrow')?></a>
            </div>
            <div class="h2v-cover">
                <img src="<?=$record['src']?>" alt="<?=esc($record['alt'])?>" fetchpriority="high">
            </div>
        </div>
    </section>
    <div class="h2v-frame h2v-topics">
<?php foreach ($record['topics'] as $i=>$topic): ?>
        <section class="h2v-topic">
            <span aria-hidden="true"><?=sprintf('%02d',$i+1)?></span>
            <h2><?=esc($topic['title'])?></h2>
            <p><?=esc($topic['body'])?></p>
        </section>
<?php endforeach; ?>
    </div>
<?php if (isset($record['guide'])) { appointmentGuide($record['guide']); }
if ($record['links']): ?>
    <section class="h2v-frame h2v-reading">
        <h2>Pour aller plus loin</h2>
<?php foreach ($record['links'] as $link): ?>
        <a href="<?=localLink($link['path'])?>"><?=esc($link['title'])?> <?=icon('arrow')?></a>
<?php endforeach; ?>
    </section>
<?php endif;
}

function sitePage(string $key, array $menu, array $pages, array $services, array $models, bool $offline): string {
    $images = array_map(static fn($p)=>$offline ? substr($p['code'],0,5).'.jpg' : ORIGIN.$p['image'], $models);
    $form = $offline
        ? '<p>Le formulaire de contact est disponible dans l’aperçu WordPress.</p>'
        : '[forminator_form id="2395"]';
    ob_start();
    echo '<div id="h2v-'.$key.'" lang="fr">'."\n".siteHeader($menu,$key,$offline);
    if ($key==='accueil') {
        homepage($pages,$models,$images,$form,$offline);
    } elseif ($key==='applications') {
        applicationIndex($pages['applications'],$menu['applications'][2],$services,$offline);
    } elseif (isset($services[$key])) {
        $record = $services[$key];
        $record['src'] = coverUrl($record['image'],$offline);
        service($key,$record);
        productGrid($models,$images);
    } elseif ($key==='catalogue') {
        productGrid($models,$images,true);
        echo '    ';
        contact($form);
    } else {
        foreach ($pages[$key]['features'] as $i=>$item) { feature($item,$i,$offline); }
        if (isset($pages[$key]['facts'])) { about($pages[$key]); }
    }
    pageEnd();
    return trim(ob_get_clean());
}
