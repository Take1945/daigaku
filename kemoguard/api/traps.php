<?php
/**
 * わな監視 API
 *   GET  /api/traps.php                 一覧（要見回り判定・最新ログ付き）＋サマリー
 *   GET  /api/traps.php?id=1            1件＋見回りログ
 *   POST /api/traps.php                 新規設置 { name, trap_type, target_animal, latitude, longitude, location_label, manager_user_id }
 *   POST /api/traps.php { action: "log", trap_id, result, captured_animal, captured_count, note, user_id }  見回り・捕獲ログ登録
 *   POST /api/traps.php { action: "set_status", id, status }   稼働／停止の切り替え
 */
declare(strict_types=1);
require_once __DIR__ . '/../includes/bootstrap.php';
api_bootstrap();

$pdo = db();

function format_trap(array $r): array
{
    $last = $r['last_checked_at'] ?? null;
    $base = new DateTimeImmutable($last ?? $r['installed_at']);
    $hours = (int) floor((time() - $base->getTimestamp()) / 3600);
    return [
        'id'                 => (int) $r['id'],
        'name'               => $r['name'],
        'trap_type'          => $r['trap_type'],
        'trap_type_label'    => TRAP_TYPES[$r['trap_type']]['label'],
        'target_animal'      => $r['target_animal'],
        'target_label'       => ANIMAL_TYPES[$r['target_animal']]['label'],
        'status'             => $r['status'],
        'status_label'       => TRAP_STATUSES[$r['status']]['label'],
        'latitude'           => (float) $r['latitude'],
        'longitude'          => (float) $r['longitude'],
        'location_label'     => $r['location_label'],
        'manager_user_id'    => $r['manager_user_id'] !== null ? (int) $r['manager_user_id'] : null,
        'manager_name'       => $r['manager_name'] ?? null,
        'installed_at'       => $r['installed_at'],
        'last_checked_at'    => $last,
        'hours_since_check'  => $hours,
        'needs_check'        => $r['status'] !== 'INACTIVE' && $hours >= TRAP_CHECK_INTERVAL_HOURS,
        'log_count'          => (int) ($r['log_count'] ?? 0),
        'capture_total'      => (int) ($r['capture_total'] ?? 0),
    ];
}

function fetch_traps(PDO $pdo, ?int $id = null): array
{
    $sql = 'SELECT t.*, u.name AS manager_name,
                   (SELECT COUNT(*) FROM trap_logs l WHERE l.trap_id = t.id) AS log_count,
                   (SELECT COALESCE(SUM(l.captured_count), 0) FROM trap_logs l WHERE l.trap_id = t.id AND l.result = \'CAPTURED\') AS capture_total
            FROM traps t LEFT JOIN users u ON u.id = t.manager_user_id';
    $params = [];
    if ($id !== null) {
        $sql .= ' WHERE t.id = :id';
        $params[':id'] = $id;
    }
    $sql .= ' ORDER BY t.id';
    $stmt = $pdo->prepare($sql);
    $stmt->execute($params);
    return array_map('format_trap', $stmt->fetchAll());
}

function fetch_logs(PDO $pdo, int $trapId): array
{
    $stmt = $pdo->prepare(
        'SELECT l.*, u.name AS user_name FROM trap_logs l
         LEFT JOIN users u ON u.id = l.user_id
         WHERE l.trap_id = :id ORDER BY l.checked_at DESC, l.id DESC'
    );
    $stmt->execute([':id' => $trapId]);
    return array_map(static fn (array $l): array => [
        'id'              => (int) $l['id'],
        'result'          => $l['result'],
        'result_label'    => TRAP_RESULTS[$l['result']]['label'],
        'captured_animal' => $l['captured_animal'],
        'captured_label'  => $l['captured_animal'] ? ANIMAL_TYPES[$l['captured_animal']]['label'] : null,
        'captured_count'  => (int) $l['captured_count'],
        'note'            => $l['note'],
        'user_name'       => $l['user_name'],
        'checked_at'      => $l['checked_at'],
    ], $stmt->fetchAll());
}

function trap_summary(PDO $pdo, array $traps): array
{
    $captures = (int) $pdo->query(
        "SELECT COALESCE(SUM(captured_count), 0) FROM trap_logs
         WHERE result = 'CAPTURED' AND checked_at >= NOW() - INTERVAL 30 DAY"
    )->fetchColumn();
    $checksToday = (int) $pdo->query(
        'SELECT COUNT(*) FROM trap_logs WHERE checked_at >= CURDATE()'
    )->fetchColumn();
    return [
        'active'       => count(array_filter($traps, static fn ($t) => $t['status'] === 'ACTIVE')),
        'captured'     => count(array_filter($traps, static fn ($t) => $t['status'] === 'CAPTURED')),
        'needs_check'  => count(array_filter($traps, static fn ($t) => $t['needs_check'])),
        'captures_30d' => $captures,
        'checks_today' => $checksToday,
    ];
}

function valid_user_id(PDO $pdo, mixed $value): ?int
{
    $id = filter_var($value, FILTER_VALIDATE_INT);
    if ($id === false || $id === null) {
        return null;
    }
    $stmt = $pdo->prepare('SELECT COUNT(*) FROM users WHERE id = :id');
    $stmt->execute([':id' => $id]);
    return (int) $stmt->fetchColumn() > 0 ? $id : null;
}

$method = $_SERVER['REQUEST_METHOD'];

if ($method === 'GET') {
    if (isset($_GET['id'])) {
        $id = filter_var($_GET['id'], FILTER_VALIDATE_INT);
        $trap = $id ? (fetch_traps($pdo, $id)[0] ?? null) : null;
        if ($trap === null) {
            json_error('指定されたわなが見つかりません。', 404);
        }
        json_response(['trap' => $trap, 'logs' => fetch_logs($pdo, $id)]);
    }
    $traps = fetch_traps($pdo);
    json_response(['traps' => $traps, 'summary' => trap_summary($pdo, $traps)]);
}

if ($method !== 'POST') {
    json_error('許可されていないメソッドです。', 405);
}

$in = request_body();
$action = (string) ($in['action'] ?? 'create');

if ($action === 'log') {
    $trapId = filter_var($in['trap_id'] ?? null, FILTER_VALIDATE_INT);
    $result = (string) ($in['result'] ?? '');
    $note = trim((string) ($in['note'] ?? ''));
    $errors = [];
    if (!isset(TRAP_RESULTS[$result])) {
        $errors['result'] = '見回り結果を選択してください。';
    }
    $capturedAnimal = null;
    $capturedCount = 0;
    if ($result === 'CAPTURED') {
        $capturedAnimal = (string) ($in['captured_animal'] ?? '');
        $capturedCount = filter_var($in['captured_count'] ?? 1, FILTER_VALIDATE_INT, ['options' => ['min_range' => 1, 'max_range' => 20]]);
        if (!isset(ANIMAL_TYPES[$capturedAnimal])) {
            $errors['captured_animal'] = '捕獲した獣種を選択してください。';
        }
        if ($capturedCount === false) {
            $errors['captured_count'] = '捕獲頭数は1〜20で入力してください。';
        }
    }
    if (mb_strlen($note) > 1000) {
        $errors['note'] = 'メモは1000文字以内で入力してください。';
    }
    if ($errors !== []) {
        json_error('入力内容に誤りがあります。', 422, $errors);
    }

    $pdo->beginTransaction();
    $stmt = $pdo->prepare('SELECT status FROM traps WHERE id = :id FOR UPDATE');
    $stmt->execute([':id' => $trapId ?: 0]);
    $current = $stmt->fetchColumn();
    if ($current === false) {
        $pdo->rollBack();
        json_error('指定されたわなが見つかりません。', 404);
    }
    $pdo->prepare(
        'INSERT INTO trap_logs (trap_id, user_id, result, captured_animal, captured_count, note, checked_at)
         VALUES (:trap_id, :user_id, :result, :animal, :count, :note, NOW())'
    )->execute([
        ':trap_id' => $trapId,
        ':user_id' => valid_user_id($pdo, $in['user_id'] ?? null),
        ':result'  => $result,
        ':animal'  => $capturedAnimal,
        ':count'   => (int) $capturedCount,
        ':note'    => $note,
    ]);
    $nextStatus = $result === 'CAPTURED' ? 'CAPTURED' : ($current === 'INACTIVE' ? 'INACTIVE' : 'ACTIVE');
    $pdo->prepare('UPDATE traps SET status = :status, last_checked_at = NOW() WHERE id = :id')
        ->execute([':status' => $nextStatus, ':id' => $trapId]);
    $pdo->commit();

    json_response([
        'message' => '見回りログを登録しました。',
        'trap'    => fetch_traps($pdo, $trapId)[0],
        'logs'    => fetch_logs($pdo, $trapId),
    ], 201);
}

if ($action === 'set_status') {
    $id = filter_var($in['id'] ?? null, FILTER_VALIDATE_INT);
    $status = (string) ($in['status'] ?? '');
    if (!in_array($status, ['ACTIVE', 'INACTIVE'], true)) {
        json_error('ステータスは ACTIVE または INACTIVE を指定してください。', 422);
    }
    $stmt = $pdo->prepare('UPDATE traps SET status = :status WHERE id = :id');
    $stmt->execute([':status' => $status, ':id' => $id ?: 0]);
    $trap = $id ? (fetch_traps($pdo, $id)[0] ?? null) : null;
    if ($trap === null) {
        json_error('指定されたわなが見つかりません。', 404);
    }
    json_response(['message' => $status === 'ACTIVE' ? 'わなを再稼働しました。' : 'わなを停止しました。', 'trap' => $trap]);
}

if ($action !== 'create') {
    json_error('不明な操作です。', 400);
}

$name = trim((string) ($in['name'] ?? ''));
$trapType = (string) ($in['trap_type'] ?? '');
$target = (string) ($in['target_animal'] ?? '');
$lat = filter_var($in['latitude'] ?? null, FILTER_VALIDATE_FLOAT);
$lng = filter_var($in['longitude'] ?? null, FILTER_VALIDATE_FLOAT);
$label = trim((string) ($in['location_label'] ?? ''));
$errors = [];
if ($name === '' || mb_strlen($name) > 120) {
    $errors['name'] = 'わな名を120文字以内で入力してください。';
}
if (!isset(TRAP_TYPES[$trapType])) {
    $errors['trap_type'] = 'わなの種類を選択してください。';
}
if (!isset(ANIMAL_TYPES[$target])) {
    $errors['target_animal'] = '対象獣種を選択してください。';
}
if ($lat === false || $lng === false || $lat < -90 || $lat > 90 || $lng < -180 || $lng > 180) {
    $errors['location'] = '地図をクリックして設置場所を指定してください。';
}
if ($label === '' || mb_strlen($label) > 200) {
    $errors['location_label'] = '設置場所の目安を200文字以内で入力してください。';
}
if ($errors !== []) {
    json_error('入力内容に誤りがあります。', 422, $errors);
}
$pdo->prepare(
    'INSERT INTO traps (name, trap_type, target_animal, status, latitude, longitude, location_label, manager_user_id, installed_at)
     VALUES (:name, :type, :target, \'ACTIVE\', :lat, :lng, :label, :manager, NOW())'
)->execute([
    ':name'    => $name,
    ':type'    => $trapType,
    ':target'  => $target,
    ':lat'     => $lat,
    ':lng'     => $lng,
    ':label'   => $label,
    ':manager' => valid_user_id($pdo, $in['manager_user_id'] ?? null),
]);
$id = (int) $pdo->lastInsertId();
json_response(['message' => "わな「{$name}」を登録しました。", 'trap' => fetch_traps($pdo, $id)[0]], 201);
