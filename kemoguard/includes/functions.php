<?php
declare(strict_types=1);

const ANIMAL_TYPES = [
    'BEAR'  => ['label' => 'クマ',     'color' => '#dc2626', 'emoji' => '🐻'],
    'BOAR'  => ['label' => 'イノシシ', 'color' => '#f97316', 'emoji' => '🐗'],
    'DEER'  => ['label' => 'シカ',     'color' => '#eab308', 'emoji' => '🦌'],
    'OTHER' => ['label' => 'その他',   'color' => '#6b7280', 'emoji' => '🐾'],
];

const RISK_LEVELS = [
    'HIGH'   => ['label' => '高：警戒',     'short' => '高'],
    'MEDIUM' => ['label' => '中：要注意',   'short' => '中'],
    'LOW'    => ['label' => '低：目撃のみ', 'short' => '低'],
];

const STATUSES = [
    'UNVERIFIED' => ['label' => '未確認'],
    'VERIFYING'  => ['label' => '確認中'],
    'RESOLVED'   => ['label' => '対応済'],
];

const ZONE_TYPES = [
    'SCHOOL_ROUTE' => ['label' => '通学路', 'color' => '#2563eb'],
    'FARMLAND'     => ['label' => '農地',   'color' => '#16a34a'],
    'RESIDENTIAL'  => ['label' => '住宅地', 'color' => '#9333ea'],
];

const TRAP_TYPES = [
    'BOX'       => ['label' => '箱わな'],
    'SNARE'     => ['label' => 'くくりわな'],
    'ENCLOSURE' => ['label' => '囲いわな'],
];

const TRAP_STATUSES = [
    'ACTIVE'   => ['label' => '稼働中',   'color' => '#059669'],
    'CAPTURED' => ['label' => '捕獲あり', 'color' => '#dc2626'],
    'INACTIVE' => ['label' => '停止中',   'color' => '#64748b'],
];

const TRAP_RESULTS = [
    'EMPTY'       => ['label' => '異常なし'],
    'CAPTURED'    => ['label' => '捕獲あり'],
    'TRIGGERED'   => ['label' => '空はじき'],
    'MAINTENANCE' => ['label' => '整備・餌補充'],
];

/** 最終見回りからこの時間を超えたわなは「要見回り」とする */
const TRAP_CHECK_INTERVAL_HOURS = 24;

const ROLES = [
    'RESIDENT' => '地域住民',
    'FARMER'   => '農家',
    'ADMIN'    => '自治体・管理者',
];

/** 時間帯区分（早朝 4-7時 / 日中 8-15時 / 夕方 16-18時 / 夜間 19-3時） */
function time_band(int $hour): string
{
    if ($hour >= 4 && $hour <= 7) {
        return 'EARLY';
    }
    if ($hour >= 8 && $hour <= 15) {
        return 'DAY';
    }
    if ($hour >= 16 && $hour <= 18) {
        return 'EVENING';
    }
    return 'NIGHT';
}

const TIME_BANDS = [
    'EARLY'   => '早朝（4-7時）',
    'DAY'     => '日中（8-15時）',
    'EVENING' => '夕方（16-18時）',
    'NIGHT'   => '夜間（19-3時）',
];

function h(?string $value): string
{
    return htmlspecialchars((string) $value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
}

/**
 * ハバーサイン公式で2点間の距離（メートル）を求める。
 */
function haversine_distance(float $lat1, float $lng1, float $lat2, float $lng2): float
{
    $earthRadius = 6371000.0;
    $dLat = deg2rad($lat2 - $lat1);
    $dLng = deg2rad($lng2 - $lng1);
    $a = sin($dLat / 2) ** 2
        + cos(deg2rad($lat1)) * cos(deg2rad($lat2)) * sin($dLng / 2) ** 2;
    return $earthRadius * 2 * atan2(sqrt($a), sqrt(1 - $a));
}

/**
 * 目撃情報に対するアラート判定を行い、alerts テーブルへ INSERT する。
 *  - 有効な監視エリアの半径内 → エリアごとにアラート
 *  - 高危険度（HIGH）でどのエリアにも該当しない → エリアなしのアラート
 *
 * @return array<int, array<string, mixed>> 生成したアラート
 */
function generate_alerts(PDO $pdo, int $sightingId, array $sighting): array
{
    $animal = ANIMAL_TYPES[$sighting['animal_type']]['label'];
    $headCount = (int) $sighting['head_count'];
    $animalText = $headCount > 1 ? "{$animal}{$headCount}頭" : $animal;
    $isHigh = $sighting['risk_level'] === 'HIGH';
    $riskSuffix = $isHigh ? '（危険度：高）' : '';

    $zones = $pdo->query('SELECT * FROM zones WHERE alert_enabled = 1')->fetchAll();
    $insert = $pdo->prepare(
        'INSERT INTO alerts (sighting_id, zone_id, message, is_read, created_at)
         VALUES (:sighting_id, :zone_id, :message, 0, NOW())'
    );

    $created = [];
    foreach ($zones as $zone) {
        $distance = haversine_distance(
            (float) $sighting['latitude'],
            (float) $sighting['longitude'],
            (float) $zone['center_lat'],
            (float) $zone['center_lng']
        );
        if ($distance > (float) $zone['radius_meters']) {
            continue;
        }
        $typeLabel = ZONE_TYPES[$zone['zone_type']]['label'];
        $message = sprintf(
            '【%s】%s内（中心から約%dm）で%sの目撃情報%s',
            $typeLabel,
            $zone['name'],
            (int) round($distance / 10) * 10,
            $animalText,
            $riskSuffix
        );
        $message = mb_strimwidth($message, 0, 255, '…');
        $insert->execute([
            ':sighting_id' => $sightingId,
            ':zone_id'     => (int) $zone['id'],
            ':message'     => $message,
        ]);
        $created[] = [
            'id'              => (int) $pdo->lastInsertId(),
            'zone_id'         => (int) $zone['id'],
            'zone_name'       => $zone['name'],
            'distance_meters' => round($distance, 1),
            'message'         => $message,
        ];
    }

    if ($isHigh && $created === []) {
        $message = mb_strimwidth(
            sprintf('【高危険度】%sで%sの目撃情報', $sighting['location_label'], $animalText),
            0,
            255,
            '…'
        );
        $insert->execute([
            ':sighting_id' => $sightingId,
            ':zone_id'     => null,
            ':message'     => $message,
        ]);
        $created[] = [
            'id'              => (int) $pdo->lastInsertId(),
            'zone_id'         => null,
            'zone_name'       => null,
            'distance_meters' => null,
            'message'         => $message,
        ];
    }

    return $created;
}

/* ---------------------------------------------------------------
 * JSON API ヘルパー
 * ------------------------------------------------------------- */

function json_response(mixed $data, int $status = 200): never
{
    http_response_code($status);
    header('Content-Type: application/json; charset=utf-8');
    header('Cache-Control: no-store');
    echo json_encode($data, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
    exit;
}

function json_error(string $message, int $status = 400, array $details = []): never
{
    $body = ['error' => $message];
    if ($details !== []) {
        $body['details'] = $details;
    }
    json_response($body, $status);
}

/** リクエストボディ（JSON またはフォーム）を配列で取得 */
function request_body(): array
{
    $contentType = $_SERVER['CONTENT_TYPE'] ?? '';
    if (str_contains($contentType, 'application/json')) {
        $decoded = json_decode((string) file_get_contents('php://input'), true);
        if (!is_array($decoded)) {
            json_error('JSONの形式が正しくありません。', 400);
        }
        return $decoded;
    }
    return $_POST;
}

/** API 共通の例外ハンドラ */
function api_bootstrap(): void
{
    set_exception_handler(static function (Throwable $e): void {
        error_log('[KemoGuard] ' . $e->getMessage());
        $message = $e instanceof PDOException
            ? 'データベースエラーが発生しました。DB接続設定を確認してください。'
            : 'サーバーエラーが発生しました。';
        json_error($message, 500);
    });
}

/** sightings 行を API 返却用に整形 */
function format_sighting(array $row): array
{
    return [
        'id'             => (int) $row['id'],
        'user_id'        => $row['user_id'] !== null ? (int) $row['user_id'] : null,
        'user_name'      => $row['user_name'] ?? null,
        'animal_type'    => $row['animal_type'],
        'animal_label'   => ANIMAL_TYPES[$row['animal_type']]['label'],
        'risk_level'     => $row['risk_level'],
        'risk_label'     => RISK_LEVELS[$row['risk_level']]['label'],
        'status'         => $row['status'],
        'status_label'   => STATUSES[$row['status']]['label'],
        'latitude'       => (float) $row['latitude'],
        'longitude'      => (float) $row['longitude'],
        'location_label' => $row['location_label'],
        'head_count'     => (int) $row['head_count'],
        'description'    => $row['description'],
        'image_url'      => $row['image_url'],
        'sighted_at'     => $row['sighted_at'],
        'created_at'     => $row['created_at'],
    ];
}

/** 画面側 JavaScript に渡すマスターデータ */
function master_data(): array
{
    return [
        'animals'   => ANIMAL_TYPES,
        'risks'     => RISK_LEVELS,
        'statuses'  => STATUSES,
        'zoneTypes' => ZONE_TYPES,
        'timeBands' => TIME_BANDS,
        'roles'     => ROLES,
        'trapTypes'    => TRAP_TYPES,
        'trapStatuses' => TRAP_STATUSES,
        'trapResults'  => TRAP_RESULTS,
        'center'    => ['lat' => 35.600, 'lng' => 139.235],
        'presets'   => PRESET_LOCATIONS,
    ];
}

const PRESET_LOCATIONS = [
    ['label' => '中野 津久井中央小学校 前',       'lat' => 35.5866, 'lng' => 139.2712],
    ['label' => '根小屋 観光農園',                 'lat' => 35.5800, 'lng' => 139.2465],
    ['label' => '相模湖駅前 ロータリー',           'lat' => 35.6146, 'lng' => 139.1904],
    ['label' => '津久井湖城山公園 花の苑地',       'lat' => 35.5932, 'lng' => 139.2558],
    ['label' => '三ヶ木 バス停付近',               'lat' => 35.6040, 'lng' => 139.2180],
    ['label' => '青山 県道513号沿い',              'lat' => 35.6075, 'lng' => 139.2330],
    ['label' => '相模湖公園',                      'lat' => 35.6118, 'lng' => 139.1940],
];
