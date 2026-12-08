<?php
/**
 * アラート API
 *   GET  /api/alerts.php                          未読件数 + 最新アラート一覧
 *   POST /api/alerts.php { action: "read", id }   1件既読
 *   POST /api/alerts.php { action: "read_all" }   すべて既読
 */
declare(strict_types=1);
require_once __DIR__ . '/../includes/bootstrap.php';
api_bootstrap();

$pdo = db();

function alert_payload(PDO $pdo): array
{
    $rows = $pdo->query(
        'SELECT a.*, s.animal_type, s.risk_level, s.location_label, s.status, z.name AS zone_name, z.zone_type
         FROM alerts a
         JOIN sightings s ON s.id = a.sighting_id
         LEFT JOIN zones z ON z.id = a.zone_id
         ORDER BY a.is_read ASC, a.created_at DESC, a.id DESC
         LIMIT 30'
    )->fetchAll();
    $alerts = array_map(static fn (array $r): array => [
        'id'           => (int) $r['id'],
        'sighting_id'  => (int) $r['sighting_id'],
        'zone_id'      => $r['zone_id'] !== null ? (int) $r['zone_id'] : null,
        'zone_name'    => $r['zone_name'],
        'zone_type'    => $r['zone_type'],
        'message'      => $r['message'],
        'is_read'      => (bool) $r['is_read'],
        'animal_type'  => $r['animal_type'],
        'animal_label' => ANIMAL_TYPES[$r['animal_type']]['label'],
        'risk_level'   => $r['risk_level'],
        'status'       => $r['status'],
        'status_label' => STATUSES[$r['status']]['label'],
        'created_at'   => $r['created_at'],
    ], $rows);
    $unread = (int) $pdo->query('SELECT COUNT(*) FROM alerts WHERE is_read = 0')->fetchColumn();
    return ['unread_count' => $unread, 'alerts' => $alerts];
}

$method = $_SERVER['REQUEST_METHOD'];

if ($method === 'GET') {
    json_response(alert_payload($pdo));
}

if ($method === 'POST') {
    $in = request_body();
    $action = (string) ($in['action'] ?? '');
    if ($action === 'read') {
        $id = filter_var($in['id'] ?? null, FILTER_VALIDATE_INT);
        if ($id === false || $id === null) {
            json_error('アラートIDが不正です。');
        }
        $pdo->prepare('UPDATE alerts SET is_read = 1 WHERE id = :id')->execute([':id' => $id]);
        json_response(alert_payload($pdo));
    }
    if ($action === 'read_all') {
        $pdo->exec('UPDATE alerts SET is_read = 1 WHERE is_read = 0');
        json_response(alert_payload($pdo));
    }
    json_error('action の値が不正です。');
}

header('Allow: GET, POST');
json_error('許可されていないメソッドです。', 405);
