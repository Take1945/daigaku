<?php
/**
 * 対応ステータス更新 API
 *   GET  /api/update_status.php?sighting_id=1   対応履歴の取得
 *   POST /api/update_status.php                  ステータス更新 + 履歴保存
 *        { sighting_id, next_status, note, user_id }
 */
declare(strict_types=1);
require_once __DIR__ . '/../includes/bootstrap.php';
api_bootstrap();

$pdo = db();

function fetch_updates(PDO $pdo, int $sightingId): array
{
    $stmt = $pdo->prepare(
        'SELECT su.*, u.name AS user_name, u.role AS user_role
         FROM sighting_updates su LEFT JOIN users u ON u.id = su.user_id
         WHERE su.sighting_id = :id ORDER BY su.created_at ASC, su.id ASC'
    );
    $stmt->execute([':id' => $sightingId]);
    return array_map(static fn (array $r): array => [
        'id'                => (int) $r['id'],
        'user_name'         => $r['user_name'],
        'user_role'         => $r['user_role'],
        'prev_status'       => $r['prev_status'],
        'prev_status_label' => STATUSES[$r['prev_status']]['label'] ?? $r['prev_status'],
        'next_status'       => $r['next_status'],
        'next_status_label' => STATUSES[$r['next_status']]['label'] ?? $r['next_status'],
        'note'              => $r['note'],
        'created_at'        => $r['created_at'],
    ], $stmt->fetchAll());
}

$method = $_SERVER['REQUEST_METHOD'];

if ($method === 'GET') {
    $id = filter_var($_GET['sighting_id'] ?? null, FILTER_VALIDATE_INT);
    if ($id === false || $id === null) {
        json_error('sighting_id を指定してください。');
    }
    json_response(['updates' => fetch_updates($pdo, $id)]);
}

if ($method === 'POST') {
    $in = request_body();
    $sightingId = filter_var($in['sighting_id'] ?? null, FILTER_VALIDATE_INT);
    $nextStatus = (string) ($in['next_status'] ?? '');
    $note = trim((string) ($in['note'] ?? ''));
    $userId = filter_var($in['user_id'] ?? null, FILTER_VALIDATE_INT);

    $errors = [];
    if ($sightingId === false || $sightingId === null) {
        $errors['sighting_id'] = '対象の目撃情報が指定されていません。';
    }
    if (!array_key_exists($nextStatus, STATUSES)) {
        $errors['next_status'] = '変更後のステータスを選択してください。';
    }
    if ($note === '') {
        $errors['note'] = '対応メモを入力してください。';
    } elseif (mb_strlen($note) > 1000) {
        $errors['note'] = '対応メモは1000文字以内で入力してください。';
    }
    if ($errors !== []) {
        json_error('入力内容に誤りがあります。', 422, $errors);
    }

    $pdo->beginTransaction();
    try {
        $stmt = $pdo->prepare('SELECT status FROM sightings WHERE id = :id FOR UPDATE');
        $stmt->execute([':id' => $sightingId]);
        $prevStatus = $stmt->fetchColumn();
        if ($prevStatus === false) {
            $pdo->rollBack();
            json_error('目撃情報が見つかりません。', 404);
        }

        if ($userId !== false && $userId !== null) {
            $check = $pdo->prepare('SELECT COUNT(*) FROM users WHERE id = :id');
            $check->execute([':id' => $userId]);
            if ((int) $check->fetchColumn() === 0) {
                $userId = null;
            }
        } else {
            $userId = null;
        }

        $pdo->prepare('UPDATE sightings SET status = :status WHERE id = :id')
            ->execute([':status' => $nextStatus, ':id' => $sightingId]);
        $pdo->prepare(
            'INSERT INTO sighting_updates (sighting_id, user_id, prev_status, next_status, note, created_at)
             VALUES (:sighting_id, :user_id, :prev, :next, :note, NOW())'
        )->execute([
            ':sighting_id' => $sightingId,
            ':user_id'     => $userId,
            ':prev'        => $prevStatus,
            ':next'        => $nextStatus,
            ':note'        => $note,
        ]);
        if ($nextStatus === 'RESOLVED') {
            $pdo->prepare('UPDATE alerts SET is_read = 1 WHERE sighting_id = :id')
                ->execute([':id' => $sightingId]);
        }
        $pdo->commit();
    } catch (Throwable $e) {
        if ($pdo->inTransaction()) {
            $pdo->rollBack();
        }
        throw $e;
    }

    json_response([
        'message'      => 'ステータスを「' . STATUSES[$nextStatus]['label'] . '」に更新しました。',
        'prev_status'  => $prevStatus,
        'status'       => $nextStatus,
        'status_label' => STATUSES[$nextStatus]['label'],
        'updates'      => fetch_updates($pdo, $sightingId),
    ]);
}

header('Allow: GET, POST');
json_error('許可されていないメソッドです。', 405);
