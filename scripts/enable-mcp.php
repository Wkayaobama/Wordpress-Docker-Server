<?php
// Run through WP-CLI after installing the pinned Elementor release.
if (!class_exists('\Elementor\Modules\AtomicWidgets\OptIn\Opt_In') ||
    !class_exists('\Elementor\MCP\Composer\Admin\McpSettingsController')) {
    WP_CLI::error('The installed Elementor release does not provide the expected Atomic/MCP APIs.');
}

(new \Elementor\Modules\AtomicWidgets\OptIn\Opt_In())->opt_in_v4();
$result = \Elementor\MCP\Composer\Admin\McpSettingsController::set_enabled(true);
if (is_wp_error($result)) {
    WP_CLI::error($result->get_error_message());
}
WP_CLI::success('Atomic Editor and Elementor MCP are enabled.');
