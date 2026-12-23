<?php
// Output is a credential. The PowerShell caller captures it without printing it.
$user = get_user_by('login', getenv('WP_ADMIN_USER'));
if (!$user || !user_can($user, 'manage_options')) {
    WP_CLI::error('The configured WordPress administrator does not exist.');
}
if (!wp_is_application_passwords_available_for_user($user)) {
    WP_CLI::error('Application passwords are unavailable. Check the local environment configuration.');
}
$result = WP_Application_Passwords::create_new_application_password(
    $user->ID,
    ['name' => 'H2Evo Codex local']
);
if (is_wp_error($result)) {
    WP_CLI::error($result->get_error_message());
}
echo wp_json_encode([
    'url' => rest_url('mcp/mcp-adapter-default-server'),
    'authorization' => 'Basic ' . base64_encode($user->user_login . ':' . $result[0]),
]) . PHP_EOL;
