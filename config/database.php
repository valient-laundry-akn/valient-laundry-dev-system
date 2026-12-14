<?php
/**
 * PDO MySQL Connection Factory.
 *
 * Priority order for configuration:
 *   1. config/database.local.php (recommended for InfinityFree shared hosting)
 *   2. Environment variables (DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASS)
 *   3. Local XAMPP development defaults (127.0.0.1 / root / empty password)
 */

declare(strict_types=1);

function getDbConfig(): array
{
    $localFile = __DIR__ . '/database.local.php';
    if (is_file($localFile)) {
        $cfg = require $localFile;
        if (is_array($cfg)) {
            return $cfg;
        }
    }

    return [
        'host'    => getenv('DB_HOST') ?: '127.0.0.1',
        'port'    => getenv('DB_PORT') ?: '3306',
        'dbname'  => getenv('DB_NAME') ?: 'valient_laundry',
        'user'    => getenv('DB_USER') ?: 'root',
        'pass'    => getenv('DB_PASS') !== false ? getenv('DB_PASS') : '',
        'charset' => 'utf8mb4',
    ];
}

function getPDO(): PDO
{
    static $pdo = null;
    if ($pdo instanceof PDO) {
        return $pdo;
    }

    $cfg = getDbConfig();
    $dsn = sprintf(
        'mysql:host=%s;port=%s;dbname=%s;charset=%s',
        $cfg['host'],
        $cfg['port'],
        $cfg['dbname'],
        $cfg['charset'] ?? 'utf8mb4'
    );

    $options = [
        PDO::ATTR_ERRMODE            => PDO::ERRMODE_EXCEPTION,
        PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
        PDO::ATTR_EMULATE_PREPARES   => false,
    ];

    $pdo = new PDO($dsn, $cfg['user'], $cfg['pass'], $options);
    $pdo->exec("SET time_zone = '+07:00'");

    return $pdo;
}
