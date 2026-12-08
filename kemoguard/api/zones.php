<?php
/**
 * 監視エリア API
 *   GET    /api/zones.php                       一覧（エリア内の目撃件数付き）
 *   POST   /api/zones.php                       新規追加 { name, zone_type, center_lat, center_lng, radius_meters, alert_enabled }
 *   POST   /api/zones.php  { action: "toggle", id, alert_enabled }   アラート ON/OFF 切り替え
 *   POST   /api/zones.php  { action: "delete", id }                  削除
 */
declare(strict_types=1);
require_once __DIR__ . '/../includes/bootstrap.php';
api_bootstrap();

$pdo = db();

function list_zones(PDO $pdo): array
{
    $zones = $pdo->query('SELECT * FROM zones ORDER BY id')->fetchAll();
    $sightings = $pdo->query(
        'SELECT latitude, longitude, sighted_at FROM sightings'
    )->fetchAll();
    $since = new DateTimeImmutable('-7 days');

    return array_map(static function (array $z) use ($sightings, $since): array {
        $total = 0;
        $recent = 0;
        foreach ($sightings as $s) {
            $d = haversine_distance(
                (float) $s['latitude'],
                (float) $s['longitude'],
                (float) $z['center_lat'],
                (float) $z['center_lng']
            );
            if ($d <= (float) $z['radius_meters']) {
                $total++;
                if (new DateTimeImmutable($s['sighted_at']) >= $since) {
                    $recent++;
                }
            }
        }
        return [
            'id'              => (int) $z['id'],
            'name'            => $z['name'],
            'zone_type'       => $z['zone_type'],
            'zone_type_label' => ZONE_TYPES[$z['zone_type']]['label'],
            'center_lat'      => (float) $z['center_lat'],
            'center_lng'      => (float) $z['center_lng'],
            'radius_meters'   => (float) $z['radius_meters'],
            'alert_enabled'   => (bool) $z['alert_enabled'],
            'sighting_count'  => $total,
            'recent_count'    => $recent,
        ];
    }, $zones);
}

$method = $_SERVER['REQUEST_METHOD'];

if ($method === 'GET') {
    json_response(['zones' => list_zones($pdo)]);
}

if ($method === 'POST') {
    $in = request_body();
    $action = (string) ($in['action'] ?? 'create');

    if ($action === 'toggle') {
        $id = filter_var($in['id'] ?? null, FILTER_VALIDATE_INT);
        if ($id === false || $id === null) {
            json_error('エリアIDが不正です。');
        }
        $enabled = filter_var($in['alert_enabled'] ?? false, FILTER_VALIDATE_BOOLEAN) ? 1 : 0;
        $stmt = $pdo->prepare('UPDATE zones SET alert_enabled = :enabled WHERE id = :id');
        $stmt->execute([':enabled' => $enabled, ':id' => $id]);
        $exists = $pdo->prepare('SELECT COUNT(*) FROM zones WHERE id = :id');
        $exists->execute([':id' => $id]);
        if ((int) $exists->fetchColumn() === 0) {
            json_error('監視エリアが見つかりません。', 404);
        }
        json_response([
            'message' => $enabled ? 'アラートを有効にしました。' : 'アラートを無効にしました。',
            'zones'   => list_zones($pdo),
        ]);
    }

    if ($action === 'delete') {
        $id = filter_var($in['id'] ?? null, FILTER_VALIDATE_INT);
        if ($id === false || $id === null) {
            json_error('エリアIDが不正です。');
        }
        $stmt = $pdo->prepare('DELETE FROM zones WHERE id = :id');
        $stmt->execute([':id' => $id]);
        if ($stmt->rowCount() === 0) {
            json_error('監視エリアが見つかりません。', 404);
        }
        json_response(['message' => '監視エリアを削除しました。', 'zones' => list_zones($pdo)]);
    }

    if ($action !== 'create') {
        json_error('action の値が不正です。');
    }

    $errors = [];
    $name = trim((string) ($in['name'] ?? ''));
    if ($name === '' || mb_strlen($name) > 120) {
        $errors['name'] = 'エリア名を120文字以内で入力してください。';
    }
    $zoneType = (string) ($in['zone_type'] ?? '');
    if (!array_key_exists($zoneType, ZONE_TYPES)) {
        $errors['zone_type'] = 'エリア種別を選択してください。';
    }
    $lat = filter_var($in['center_lat'] ?? null, FILTER_VALIDATE_FLOAT);
    $lng = filter_var($in['center_lng'] ?? null, FILTER_VALIDATE_FLOAT);
    if ($lat === false || $lat < -90 || $lat > 90 || $lng === false || $lng < -180 || $lng > 180) {
        $errors['center'] = '地図をクリックして中心座標を指定してください。';
    }
    $radius = filter_var($in['radius_meters'] ?? 500, FILTER_VALIDATE_FLOAT);
    if ($radius === false || $radius < 50 || $radius > 5000) {
        $errors['radius_meters'] = '半径は50〜5000mの範囲で入力してください。';
    }
    if ($errors !== []) {
        json_error('入力内容に誤りがあります。', 422, $errors);
    }
    $enabled = filter_var($in['alert_enabled'] ?? true, FILTER_VALIDATE_BOOLEAN) ? 1 : 0;

    $stmt = $pdo->prepare(
        'INSERT INTO zones (name, zone_type, center_lat, center_lng, radius_meters, alert_enabled)
         VALUES (:name, :zone_type, :lat, :lng, :radius, :enabled)'
    );
    $stmt->execute([
        ':name'      => $name,
        ':zone_type' => $zoneType,
        ':lat'       => $lat,
        ':lng'       => $lng,
        ':radius'    => $radius,
        ':enabled'   => $enabled,
    ]);
    json_response([
        'message' => '監視エリア「' . $name . '」を追加しました。',
        'id'      => (int) $pdo->lastInsertId(),
        'zones'   => list_zones($pdo),
    ], 201);
}

header('Allow: GET, POST');
json_error('許可されていないメソッドです。', 405);
