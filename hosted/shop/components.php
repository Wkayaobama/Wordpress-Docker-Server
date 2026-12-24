<?php
declare(strict_types=1);
namespace H2Evo\Catalogue;

require_once __DIR__.'/../site/components.php';

const SHOP_CONTACT = ORIGIN.'/#contact';
const ANTIOXIDANT_STUDY = 'https://www.frontiersin.org/journals/nutrition/articles/10.3389/fnut.2024.1328705/full';

// The live navigation plugin only serves the seven released page IDs.
// Render its menu structure from the reviewed paths. Never import old product links.
function shopHeader(array $menu, string $page, bool $local): void {
    $logo = $local ? '../Picture3.png' : ORIGIN.'/wp-content/uploads/2024/07/Picture3.png'; ?>
<div id="h2v-shop" lang="fr">
    <div class="h2v-bar">
        <header class="h2v-site-head h2v-frame">
            <a class="h2v-brand" href="<?=ORIGIN?>/" aria-label="H2-Evo, accueil"><img class="h2v-logo" src="<?=esc($logo)?>" width="134" height="167" alt=""> H₂-Evo</a>
            <details class="h2v-toggle">
                <summary aria-controls="h2v-navigation">Menu <span aria-hidden="true"></span></summary>
            </details>
            <nav class="h2v-nav h2v-cms" id="h2v-navigation" aria-label="Navigation principale">
            <?php foreach ($menu as $key=>$item):
                [$name,$path] = $item;
                $current = $key==='boutique' ? ($page==='boutique'?'page':'location') : '';
                $href = match ($key) {
                    'contact' => SHOP_CONTACT,
                    'boutique' => $local ? 'boutique.html' : localLink($path),
                    default => localLink($path),
                };
                $sub = $item[2] ?? []; ?>
                <div class="h2v-entry<?=$sub?' h2v-parent':($key==='contact'?' h2v-cta':'')?>">
                    <a href="<?=$href?>"<?=$current?' aria-current="'.$current.'"':''?>><?=esc($name)?></a>
                    <?php if ($sub): ?>
                    <details class="h2v-children">
                        <summary aria-label="Sous-menu <?=esc($name)?>"></summary>
                        <div class="h2v-submenu">
                            <?php foreach ($sub as [$label,$url]): ?>
                            <a href="<?=localLink($url)?>"><?=esc($label)?></a>
                            <?php endforeach; ?>
                        </div>
                    </details>
                    <?php endif; ?>
                </div>
            <?php endforeach; ?>
            </nav>
        </header>
    </div>
<?php }

function shopPhoto(array $model, bool $local): void {
    $code = esc($model['code']);
    $id = strtolower(substr($code,0,5));
    $src = $local ? '../'.strtoupper($id).'.jpg' : coverUrl($model['image'], false);
    $image = '<img src="'.$src.'" width="'.(int)$model['width'].'" height="'.(int)$model['height'].'" alt="'.esc($model['alt']).'">'; ?>
    <button class="shop-photo" type="button" popovertarget="photo-<?=$id?>" aria-label="Agrandir la photo du <?=$code?>">
        <?=$image?>
        <span class="shop-lens"><svg viewBox="0 0 24 24" width="21" height="21" fill="none" stroke="currentColor" stroke-linecap="round" stroke-width="1.8" aria-hidden="true"><circle cx="10" cy="10" r="7"/><path d="m15 15 6 6M7 10h6m-3-3v6"/></svg></span>
    </button>
    <div popover="auto" id="photo-<?=$id?>" class="shop-view" role="dialog" aria-label="Photo du <?=$code?>">
        <div class="shop-tools">
            <strong><?=$code?></strong>
            <label><input type="checkbox" id="zoom-<?=$id?>"> Zoom ×2</label>
            <button type="button" popovertarget="photo-<?=$id?>" popovertargetaction="hide" aria-label="Fermer la photo">×</button>
        </div>
        <div class="shop-pan" tabindex="0" role="region" aria-label="Photo agrandie">
            <label for="zoom-<?=$id?>"><?=$image?></label>
        </div>
    </div>
<?php }

function shopIntroduction(array $intro): void { ?>
    <div class="shop-context">
        <p class="shop-line"><strong><?=esc($intro['headline'])?></strong></p>
        <a class="shop-skip" href="#modeles">Voir les modèles <?=icon('down')?></a>
        <ol class="shop-topics">
        <?php foreach ($intro['topics'] as $index=>$topic): ?>
            <li>
                <h2><span aria-hidden="true"><?=sprintf('%02d',$index+1)?></span><?=esc($topic['title'])?></h2>
                <p><?php if (isset($topic['study'])): ?><a href="<?=esc(ANTIOXIDANT_STUDY)?>"><?=esc($topic['study'])?></a> <?php endif; ?><?=esc($topic['text'])?></p>
            </li>
        <?php endforeach; ?>
        </ol>
    </div>
<?php }

function shopGallery(array $models, array $copy, string $productUrl, bool $local): void { ?>
    <main>
        <section class="shop-gallery" aria-labelledby="shop-heading">
            <div class="h2v-frame">
                <p class="h2v-kicker">Boutique</p>
                <h1 id="shop-heading">Nos générateurs d’hydrogène</h1>
                <?php shopIntroduction($copy['introduction']); ?>
                <ul class="h2v-grid" id="modeles" tabindex="-1" aria-label="Les quatre générateurs">
                <?php foreach ($models as $code=>$model): ?>
                    <li class="shop-card" data-model="<?=$code?>">
                        <?php shopPhoto($model,$local); ?>
                        <div class="shop-caption">
                            <h2><?=esc($model['code'])?></h2>
                            <p><?=esc($copy['formats'][$code])?></p>
                            <?php if ($code===$copy['portable']): ?>
                            <a class="shop-info" href="<?=esc($productUrl)?>" aria-label="Voir la fiche du <?=esc($model['code'])?>">Voir la fiche <?=icon('arrow')?></a>
                            <?php endif; ?>
                        </div>
                    </li>
                <?php endforeach; ?>
                </ul>
            </div>
        </section>
        <section class="shop-help h2v-frame" aria-labelledby="shop-choose">
            <div>
                <h2 id="shop-choose">Quel modèle choisir&nbsp;?</h2>
                <p>Décrivez-nous votre usage et l’espace dont vous disposez.</p>
            </div>
            <a class="h2v-jump" href="<?=SHOP_CONTACT?>">Nous contacter <?=icon('arrow')?></a>
        </section>
    </main>
<?php }

function shopDetail(array $model, array $copy, string $galleryUrl, bool $local): void { ?>
    <main>
        <div class="h2v-frame">
            <a class="shop-back" href="<?=esc($galleryUrl)?>"><?=icon('arrow')?> Retour à la boutique</a>
            <section class="shop-pair shop-lead" aria-labelledby="portable-heading">
                <div class="shop-image" data-model="<?=esc($copy['portable'])?>"><?php shopPhoto($model,$local); ?></div>
                <div class="shop-intro">
                    <p class="h2v-kicker">Générateur portable</p>
                    <h1 id="portable-heading"><?=esc($model['code'])?></h1>
                    <p class="shop-summary"><?=esc($copy['intro'])?></p>
                    <dl class="shop-numbers">
                        <?php foreach ($copy['figures'] as $name=>$value): ?>
                        <div><dt><?=esc($name)?></dt><dd><?=esc($value)?></dd></div>
                        <?php endforeach; ?>
                    </dl>
                    <a class="h2v-jump shop-buy" href="<?=SHOP_CONTACT?>">Acheter maintenant <?=icon('arrow')?></a>
                    <p class="shop-note">Contactez H₂-Evo pour connaître le prix et la disponibilité.</p>
                </div>
            </section>
        </div>
        <section class="shop-sheet" aria-labelledby="shop-specs">
            <div class="shop-pair h2v-frame">
                <div>
                    <p class="h2v-kicker">Fiche technique</p>
                    <h2 id="shop-specs">Caractéristiques</h2>
                    <p class="shop-source">Ces valeurs proviennent de la présentation du générateur en mallette. Notre équipe peut les confirmer pour votre configuration.</p>
                </div>
                <dl class="shop-table">
                    <?php foreach ($copy['specs'] + $copy['figures'] as $name=>$value): ?>
                    <div><dt><?=esc($name)?></dt><dd><?=esc($value)?></dd></div>
                    <?php endforeach; ?>
                </dl>
            </div>
        </section>
        <section class="shop-pair shop-questions h2v-frame" aria-labelledby="shop-more">
            <div>
                <p class="h2v-kicker">En pratique</p>
                <h2 id="shop-more">Avant de choisir</h2>
            </div>
            <div>
                <?php foreach ($copy['questions'] as $q=>$a): ?>
                <details><summary><?=esc($q)?></summary><p><?=esc($a)?></p></details>
                <?php endforeach; ?>
            </div>
        </section>
    </main>
<?php }

function shopPage(string $page, array $models, array $menu, array $copy, string $other, bool $local): string {
    ob_start();
    shopHeader($menu,$page,$local);
    if ($page==='boutique') {
        shopGallery($models,$copy,$other,$local);
    } else {
        shopDetail($models[$copy['portable']],$copy,$other,$local);
    }
    pageEnd();
    return trim(ob_get_clean());
}
