<?php
/**
 * 目撃写真アップロード API
 *   POST /api/upload.php (multipart/form-data, field: photo)  → { url: "uploads/xxxx.jpg" }
 */
declare(strict_types=1);
require_once __DIR__ . '/../includes/bootstrap.php';
api_bootstrap();

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    json_error('許可されていないメソッドです。', 405);
}
$file = $_FILES['photo'] ?? null;
if (!is_array($file) || ($file['error'] ?? UPLOAD_ERR_NO_FILE) !== UPLOAD_ERR_OK) {
    json_error('画像ファイルを選択してください（5MBまで）。', 422);
}
if ($file['size'] > 5 * 1024 * 1024) {
    json_error('画像ファイルは5MB以下にしてください。', 422);
}
$extensions = ['image/jpeg' => 'jpg', 'image/png' => 'png', 'image/webp' => 'webp', 'image/gif' => 'gif'];
$mime = (new finfo(FILEINFO_MIME_TYPE))->file($file['tmp_name']);
if (!isset($extensions[$mime]) || @getimagesize($file['tmp_name']) === false) {
    json_error('JPEG / PNG / WebP / GIF 形式の画像を選択してください。', 422);
}
$dir = __DIR__ . '/../uploads';
if (!is_dir($dir) && !mkdir($dir, 0775, true)) {
    json_error('アップロード先フォルダを作成できません。', 500);
}
$name = date('Ymd_His') . '_' . bin2hex(random_bytes(6)) . '.' . $extensions[$mime];
if (!move_uploaded_file($file['tmp_name'], "{$dir}/{$name}")) {
    json_error('画像の保存に失敗しました。uploads フォルダの書き込み権限を確認してください。', 500);
}
json_response(['url' => "uploads/{$name}"], 201);
