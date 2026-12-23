<?php
declare(strict_types=1);

namespace Workshop;

function esc(string $text): string
{
    // Keep record text literal even when WordPress runs shortcode processing.
    return str_replace(['[', ']'], ['&#91;', '&#93;'],
        htmlspecialchars($text, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8'));
}

// Original decorative artwork. The viewBox and intrinsic dimensions agree.
function landscape(string $scene): void
{
    $sky = match ($scene) {
        'morning' => '#f6dfb8',
        'evening' => '#adbaca',
    };
    ?>
    <svg class="ws-art" aria-hidden="true" focusable="false" viewBox="0 0 640 480" width="640" height="480">
        <rect width="640" height="480" fill="<?= $sky ?>"/>
        <?php if ($scene === 'morning'): ?>
            <circle cx="440" cy="155" r="82" fill="#de6240"/>
            <path d="M0 295 Q146 150 318 240 T640 222 V480 H0Z" fill="#bf835d"/>
            <path d="M0 273 Q228 241 640 397 V480 H0Z" fill="#647b62"/>
        <?php else: ?>
            <circle cx="184" cy="123" r="54" fill="#fff0c7"/>
            <path d="M0 320 L160 196 276 269 480 114 640 249 V480 H0Z" fill="#657494"/>
            <path d="M0 400 Q366 260 640 274 V480 H0Z" fill="#365667"/>
        <?php endif ?>
        <path d="M0 380 Q184 322 353 393 T640 343 V480 H0Z" fill="#193e3c"/>
        <path d="M84 359 l35-162 35 162 M163 362 l26-111 26 111 M511 428 l38-174 38 174" fill="#193e3c"/>
    </svg>
    <?php
}

function feature(array $item, string $id, string $target, string $scene, bool $lead = false, bool $reverse = false): void
{
    $tag = $lead ? 'h1' : 'h2';
    ?>
    <section class="ws-pair<?= $reverse ? ' ws-reverse' : '' ?>" aria-labelledby="<?= esc($id) ?>">
        <div class="ws-words">
            <p class="ws-label"><?= esc($item['label']) ?></p>
            <<?= $tag ?> id="<?= esc($id) ?>"><?= esc($item['title']) ?></<?= $tag ?>>
            <p class="ws-copy"><?= esc($item['copy']) ?></p>
            <a href="#<?= esc($target) ?>"><?= esc($item['action']) ?></a>
        </div>
        <?php landscape($scene); ?>
    </section>
    <?php
}

function card(array $item, bool $standalone): void
{
    $tag = $standalone ? 'h2' : 'h3';
    ?>
    <li class="ws-card">
        <<?= $tag ?>><?= esc($item['title']) ?></<?= $tag ?>>
        <details>
            <summary><?= esc($item['prompt']) ?></summary>
            <p><?= esc($item['tip']) ?></p>
        </details>
    </li>
    <?php
}

function cardGrid(array $grid, string $id, bool $standalone): void
{
    if (!$grid['cards'] || !array_is_list($grid['cards'])) {
        throw new \InvalidArgumentException('Expected a nonempty list of cards.');
    }
    $tag = $standalone ? 'h1' : 'h2';
    ?>
    <section class="ws-exercises" aria-labelledby="<?= esc($id) ?>">
        <p class="ws-label"><?= esc($grid['label']) ?></p>
        <<?= $tag ?> id="<?= esc($id) ?>" tabindex="-1"><?= esc($grid['title']) ?></<?= $tag ?>>
        <ul class="ws-grid">
            <?php foreach ($grid['cards'] as $item) { card($item, $standalone); } ?>
        </ul>
    </section>
    <?php
}

// One full-page composition per document. The caller loads components.css once.
function renderPage(string $page, array $data): string
{
    if (!in_array($page, ['overview', 'catalogue'], true)) {
        throw new \InvalidArgumentException('Unknown composition.');
    }
    $root = "ws-$page";
    $target = "$root-exercises";
    ob_start();
    try {
        ?>
        <div class="ws-page" id="<?= $root ?>" lang="en">
            <?php
            if ($page === 'overview') {
                feature($data['intro'], "$root-intro", $target, 'morning', lead: true);
            }
            cardGrid($data['grid'], $target, standalone: $page === 'catalogue');
            feature($data['outro'], "$root-outro", $target, 'evening', reverse: true);
            ?>
        </div>
        <?php
        return trim(ob_get_contents());
    } finally {
        ob_end_clean();
    }
}
