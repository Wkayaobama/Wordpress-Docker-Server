#!/bin/sh
set -eu
cd /var/www/html
test "$WP_URL" = 'http://127.0.0.1:8092' || { echo "Expected H2Evo loopback." >&2; exit 1; }
site() { wp --url="$WP_URL" "$@"; }

if site core is-installed; then
    home=$(site --skip-plugins --skip-themes option get home)
    test "$home" = "$WP_URL" || { echo "Unexpected existing home, stopping." >&2; exit 1; }
else
    site core install --url="$WP_URL" --title="$WP_TITLE" --admin_user="$WP_ADMIN_USER" \
        --admin_password="$WP_ADMIN_PASSWORD" --admin_email="$WP_ADMIN_EMAIL" --skip-email
    site option update blog_public 0
    site rewrite structure '/%postname%/' --hard
fi
if ! site theme is-installed hello-elementor; then
    site theme install hello-elementor
fi
if ! site plugin is-installed elementor; then
    site plugin install elementor --version=4.4.0
fi
test "$(site plugin get elementor --field=version)" = '4.4.0' || { echo 'Review installed Elementor version.' >&2; exit 1; }
if ! site plugin is-active elementor; then site plugin activate elementor; fi
if ! site theme is-active h2evo-child; then site theme activate h2evo-child; fi
site eval-file /opt/h2evo/enable-mcp.php
site option get home
