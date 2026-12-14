<?php
/**
 * POST /api/login.php
 * Authenticates Admin or Courier using email + password (bcrypt) and starts a PHP session.
 */

declare(strict_types=1);

require_once __DIR__ . '/../includes/bootstrap.php';

requireMethod('POST');

$body = readJsonBody();
$email = strtolower(trim((string) ($body['email'] ?? '')));
$password = (string) ($body['password'] ?? '');

if ($email === '' || $password === '') {
    jsonError('Email and password are required.', 422);
}

try {
    $pdo = getPDO();
    $stmt = $pdo->prepare(
        'SELECT u.user_id, u.email, u.password_hash, u.role, u.is_active,
                sp.profile_id, sp.full_name, sp.phone_number, sp.assigned_zone,
                c.courier_id, c.vehicle_type, c.plate_number, c.availability_status
         FROM users u
         INNER JOIN staff_profiles sp ON sp.user_id = u.user_id
         LEFT JOIN couriers c ON c.staff_profile_id = sp.profile_id
         WHERE u.email = ?
         LIMIT 1'
    );
    $stmt->execute([$email]);
    $row = $stmt->fetch();

    if (!$row || !password_verify($password, $row['password_hash'])) {
        jsonError('Invalid email or password.', 401);
    }

    if ((int) $row['is_active'] !== 1) {
        jsonError('This staff account is deactivated.', 403);
    }

    if ($row['role'] === 'Courier' && empty($row['courier_id'])) {
        jsonError('Courier profile is not configured for this account.', 403);
    }

    session_regenerate_id(true);

    $userSession = [
        'user_id'      => (int) $row['user_id'],
        'profile_id'   => (int) $row['profile_id'],
        'courier_id'   => $row['courier_id'] ? (int) $row['courier_id'] : null,
        'email'        => $row['email'],
        'full_name'    => $row['full_name'],
        'phone_number' => $row['phone_number'],
        'role'         => $row['role'],
        'assigned_zone'=> $row['assigned_zone'],
    ];

    $_SESSION['user'] = $userSession;

    jsonSuccess($userSession, 200, 'Signed in successfully.');
} catch (Throwable $e) {
    jsonError('Database error while signing in.', 500);
}
