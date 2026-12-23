<?php
namespace H2Evo\Catalogue;

// Keep navigation inside the signed-in reviews until the public pages are ready.
// Remove the matching entry once its public destination has been verified.
function reviewLink(string $key, string $path, bool $offline): string {
    $ids = ['accueil'=>2511, 'sante'=>2514, 'applications'=>2528, 'naturopathie'=>2521,
            'wellness'=>2519, 'sport'=>2517, 'gaming'=>2523];
    if (!isset($ids[$key])) { return localLink($path); }
    if ($offline) { return $key.'.html'; }
    return esc(ORIGIN.'/?page_id='.$ids[$key].'&preview=true');
}

// The review index contains generated page content only. It never connects to WordPress.
function reviewCard(string $key, array $draft, string $previous): string {
    $name = esc($draft['title']);
    $slug = esc($draft['slug']);
    $revision = $previous===''?'Nouvelle page':'En-tête uniquement';
    $source = esc($draft['content']);
    $comparison = $previous===''?'':'<details><summary>Version précédente</summary><textarea readonly aria-label="Version précédente">'.esc($previous).'</textarea></details>';
    return <<<HTML
    <article id="$key"><p>$revision</p><h2>$name</h2><code>$slug</code>
      <a href="$key.html" target="_blank" rel="noopener">Aperçu local ↗</a>
      <details><summary>Bloc WordPress</summary><textarea readonly aria-label="Bloc WordPress">$source</textarea></details>
      $comparison
    </article>
    HTML;
}

function reviewIndex(string $cards): string {
    return <<<HTML
    <!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
    <title>H2-Evo · Revue des pages</title>
    <style>
    *{box-sizing:border-box}body{color:#081e30;background:#f2f8fa;margin:0 auto;padding:40px 20px;max-width:1180px;font:16px/1.5 system-ui}
    main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(310px,100%),1fr));gap:20px}
    article{background:white;padding:26px;border:1px solid #d6e5e9;border-radius:12px}
    h1,h2{font-family:Georgia,serif;line-height:1.1}h1{font-size:40px}h2{margin:12px 0}article p{margin:0;font-size:13px;color:#006882}
    code{display:block;color:#496171}a{display:inline-block;color:#006882;margin:20px 0;font-weight:600}summary{cursor:pointer;padding:12px 0;border-top:1px solid #d6e5e9}
    textarea{width:100%;height:220px;font:13px/1.45 monospace}
    </style><h1>H₂-Evo · Revue des pages</h1>
    <p>La navigation principale ouvre les aperçus locaux, sauf le lien vers la page Contact. Les formulaires sont désactivés.</p>
    <main>$cards</main></html>
    HTML;
}
