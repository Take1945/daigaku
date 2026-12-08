<?php
/**
 * 目撃情報 API
 *   GET  /api/sightings.php                 一覧（?animal_type=&risk_level=&status= で絞り込み）
 *   GET  /api/sightings.php?id=1            1件取得（対応履歴を含む）
 *   POST /api/sightings.php                 新規登録 + 自動アラート判定
 */
declare(strict_types=1);
require_once __DIR__ . '/../includes/bootstrap.php';
api_bootstrap();

$pdo = db();
$method = $_SERVER['REQUEST_METHOD'];

if ($method === 'GET') {
    if (isset($_GET['id'])) {
        $id = filter_var($_GET['id'], FILTER_VALIDATE_INT);
        if ($id === false) {
            json_error('IDが不正です。');
        }
        $stmt = $pdo->prepare(
            'SELECT s.*, u.name AS user_name FROM sightings s
             LEFT JOIN users u ON u.id = s.user_id WHERE s.id = :id'
        );
        $stmt->execute([':id' => $id]);
        $row = $stmt->fetch();
        if (!$row) {
            json_error('目撃情報が見つかりません。', 404);
        }
        json_response(['sighting' => format_sighting($row)]);
    }

    $where = [];
    $params = [];
    $filters = [
        'animal_type' => ANIMAL_TYPES,
        'risk_level'  => RISK_LEVELS,
        'status'      => STATUSES,
    ];
    foreach ($filters as $column => $allowed) {
        $value = $_GET[$column] ?? '';
        if ($value === '') {
            continue;
        }
        if (!array_key_exists($value, $allowed)) {
            json_error("{$column} の値が不正です。");
        }
        $where[] = "s.{$column} = :{$column}";
        $params[":{$column}"] = $value;
    }
    $sql = 'SELECT s.*, u.name AS user_name FROM sightings s
            LEFT JOIN users u ON u.id = s.user_id';
    if ($where !== []) {
        $sql .= ' WHERE ' . implode(' AND ', $where);
    }
    $sql .= ' ORDER BY s.sighted_at DESC, s.id DESC';
    $stmt = $pdo->prepare($sql);
    $stmt->execute($params);
    $rows = array_map('format_sighting', $stmt->fetchAll());
    json_response(['count' => count($rows), 'sightings' => $rows]);
}

if ($method === 'POST') {
    $in = request_body();
    $errors = [];

    $animalType = (string) ($in['animal_type'] ?? '');
    if (!array_key_exists($animalType, ANIMAL_TYPES)) {
        $errors['animal_type'] = '獣種を選択してください。';
    }
    $riskLevel = (string) ($in['risk_level'] ?? '');
    if (!array_key_exists($riskLevel, RISK_LEVELS)) {
        $errors['risk_level'] = '危険度を選択してください。';
    }
    $lat = filter_var($in['latitude'] ?? null, FILTER_VALIDATE_FLOAT);
    $lng = filter_var($in['longitude'] ?? null, FILTER_VALIDATE_FLOAT);
    if ($lat === false || $lat < -90 || $lat > 90 || $lng === false || $lng < -180 || $lng > 180) {
        $errors['location'] = '地図をクリックするか、プリセット地点を選んで位置を指定してください。';
    }
    $label = trim((string) ($in['location_label'] ?? ''));
    if ($label === '' || mb_strlen($label) > 200) {
        $errors['location_label'] = '場所の目安を200文字以内で入力してください。';
    }
    $headCount = filter_var($in['head_count'] ?? 1, FILTER_VALIDATE_INT);
    if ($headCount === false || $headCount < 1 || $headCount > 10) {
        $errors['head_count'] = '頭数は1〜10の範囲で入力してください。';
    }
    $sightedAtRaw = trim((string) ($in['sighted_at'] ?? ''));
    $sightedAt = $sightedAtRaw === '' ? new DateTimeImmutable() : date_create_immutable($sightedAtRaw);
    if ($sightedAt !== false) {
        $sightedAt = $sightedAt->setTimezone(new DateTimeZone(date_default_timezone_get()));
    }
    if ($sightedAt === false) {
        $errors['sighted_at'] = '目撃日時の形式が正しくありません。';
    } elseif ($sightedAt > new DateTimeImmutable('+10 minutes')) {
        $errors['sighted_at'] = '未来の日時は指定できません。';
    }
    $description = trim((string) ($in['description'] ?? ''));
    if (mb_strlen($description) > 2000) {
        $errors['description'] = '目撃状況メモは2000文字以内で入力してください。';
    }
    $imageUrl = trim((string) ($in['image_url'] ?? ''));
    if ($imageUrl !== '' && !preg_match('#^(https?://|assets/img/|uploads/)[^\s<>"]+$#u', $imageUrl)) {
        $errors['image_url'] = '画像URLは http(s):// で始まるURLを入力してください。';
    }
    $userId = filter_var($in['user_id'] ?? null, FILTER_VALIDATE_INT);
    if ($userId !== false && $userId !== null) {
        $check = $pdo->prepare('SELECT COUNT(*) FROM users WHERE id = :id');
        $check->execute([':id' => $userId]);
        if ((int) $check->fetchColumn() === 0) {
            $userId = null;
        }
    } else {
        $userId = null;
    }

    if ($errors !== []) {
        json_error('入力内容に誤りがあります。', 422, $errors);
    }

    $data = [
        'animal_type'    => $animalType,
        'risk_level'     => $riskLevel,
        'latitude'       => $lat,
        'longitude'      => $lng,
        'location_label' => $label,
        'head_count'     => $headCount,
    ];

    $pdo->beginTransaction();
    try {
        $stmt = $pdo->prepare(
            'INSERT INTO sightings
               (user_id, animal_type, risk_level, status, latitude, longitude, location_label,
                head_count, description, image_url, sighted_at, created_at)
             VALUES
               (:user_id, :animal_type, :risk_level, \'UNVERIFIED\', :latitude, :longitude, :location_label,
                :head_count, :description, :image_url, :sighted_at, NOW())'
        );
        $stmt->execute([
            ':user_id'        => $userId,
            ':animal_type'    => $animalType,
            ':risk_level'     => $riskLevel,
            ':latitude'       => $lat,
            ':longitude'      => $lng,
            ':location_label' => $label,
            ':head_count'     => $headCount,
            ':description'    => $description,
            ':image_url'      => $imageUrl !== '' ? $imageUrl : null,
            ':sighted_at'     => $sightedAt->format('Y-m-d H:i:s'),
        ]);
        $sightingId = (int) $pdo->lastInsertId();
        $alerts = generate_alerts($pdo, $sightingId, $data);
        $pdo->commit();
    } catch (Throwable $e) {
        $pdo->rollBack();
        throw $e;
    }

    $stmt = $pdo->prepare(
        'SELECT s.*, u.name AS user_name FROM sightings s
         LEFT JOIN users u ON u.id = s.user_id WHERE s.id = :id'
    );
    $stmt->execute([':id' => $sightingId]);
    $unread = (int) $pdo->query('SELECT COUNT(*) FROM alerts WHERE is_read = 0')->fetchColumn();

    json_response([
        'message'      => '目撃情報を登録しました。',
        'sighting'     => format_sighting($stmt->fetch()),
        'alerts'       => $alerts,
        'unread_count' => $unread,
    ], 201);
}

header('Allow: GET, POST');
json_error('許可されていないメソッドです。', 405);
