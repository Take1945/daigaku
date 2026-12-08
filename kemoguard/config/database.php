<?php
/**
 * データベース接続設定
 *
 * Docker では docker-compose.yml の環境変数が優先されます。
 * XAMPP 等で動かす場合は、下記のデフォルト値を環境に合わせて書き換えてください。
 */
return [
    'host'     => getenv('DB_HOST') ?: '127.0.0.1',
    'port'     => (int) (getenv('DB_PORT') ?: 3306),
    'dbname'   => getenv('DB_NAME') ?: 'kemoguard',
    'username' => getenv('DB_USER') ?: 'root',
    'password' => getenv('DB_PASS') !== false ? getenv('DB_PASS') : '',
    'charset'  => 'utf8mb4',
];
