<?php
/**
 * GET /api/couriers.php
 * Lists active couriers with their profile, vehicle, availability, and active task count (Admin).
 */

declare(strict_types=1);

require_once __DIR__ . '/../includes/bootstrap.php';

requireMethod('GET');
requireRole('Admin');

try {
    $pdo = getPDO();
    $stmt = $pdo->query(
        "SELECT cr.courier_id, cr.vehicle_type, cr.plate_number, cr.availability_status, cr.current_zone,
                sp.full_name, sp.phone_number, sp.assigned_zone, u.email,
                (SELECT COUNT(*)
                 FROM courier_assignments ca
                 WHERE ca.courier_id = cr.courier_id
                   AND ca.assignment_status IN ('Assigned', 'On the Way')) AS active_tasks
         FROM couriers cr
         INNER JOIN staff_profiles sp ON sp.profile_id = cr.staff_profile_id
         INNER JOIN users u ON u.user_id = sp.user_id
         WHERE u.is_active = 1 AND u.role = 'Courier'
         ORDER BY sp.full_name ASC"
    );

    jsonSuccess($stmt->fetchAll());
} catch (Throwable $e) {
    jsonError('Failed to load couriers.', 500);
}
