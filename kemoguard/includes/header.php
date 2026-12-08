<?php
/**
 * 共通ヘッダー
 * 呼び出し前に $pageTitle, $activeNav（'dashboard' | 'analytics' | 'traps' | ''）を設定する。
 */
declare(strict_types=1);
require_once __DIR__ . '/bootstrap.php';

$pageTitle = $pageTitle ?? 'KemoGuard';
$activeNav = $activeNav ?? '';

try {
    $users = db()->query('SELECT id, name, role FROM users ORDER BY id')->fetchAll();
    $unreadCount = (int) db()->query('SELECT COUNT(*) FROM alerts WHERE is_read = 0')->fetchColumn();
} catch (PDOException $e) {
    http_response_code(500);
    require __DIR__ . '/db_error.php';
    exit;
}

$navItems = [
    'dashboard' => ['href' => 'index.php',     'label' => 'ダッシュボード・目撃マップ'],
    'analytics' => ['href' => 'analytics.php', 'label' => '出没傾向分析・監視エリア'],
    'traps'     => ['href' => 'traps.php',     'label' => 'わな監視・捕獲ログ'],
];
?>
<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title><?= h($pageTitle) ?> | KemoGuard（ケモガード）</title>
  <link rel="icon" href="assets/img/favicon.svg" type="image/svg+xml">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;500;700;900&display=swap">
  <script src="https://cdn.tailwindcss.com"></script>
  <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" crossorigin="">
  <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" crossorigin=""></script>
  <link rel="stylesheet" href="assets/css/app.css">
  <script>
    window.KG_MASTER = <?= json_encode(master_data(), JSON_UNESCAPED_UNICODE | JSON_HEX_TAG) ?>;
    window.KG_USERS = <?= json_encode($users, JSON_UNESCAPED_UNICODE | JSON_HEX_TAG) ?>;
  </script>
</head>
<body class="bg-slate-100 text-slate-800 min-h-screen flex flex-col">
<header class="bg-emerald-900 text-white shadow-lg sticky top-0 z-[1100]">
  <div class="max-w-7xl mx-auto px-4 h-16 flex items-center gap-4">
    <a href="index.php" class="flex items-center gap-2 shrink-0">
      <img src="assets/img/favicon.svg" alt="" class="w-9 h-9">
      <div class="leading-tight">
        <div class="text-xl font-extrabold tracking-wide">KemoGuard</div>
        <div class="text-[10px] text-emerald-200 -mt-0.5">地域連携 害獣出没共有サービス</div>
      </div>
    </a>
    <nav class="hidden md:flex items-center gap-1 ml-4">
      <?php foreach ($navItems as $key => $item): ?>
        <a href="<?= h($item['href']) ?>"
           class="px-3 py-2 rounded-md text-sm font-medium <?= $activeNav === $key ? 'bg-emerald-700 text-white' : 'text-emerald-100 hover:bg-emerald-800' ?>">
          <?= h($item['label']) ?>
        </a>
      <?php endforeach; ?>
    </nav>
    <div class="ml-auto flex items-center gap-2">
      <button id="alertBellBtn" type="button" class="relative p-2 rounded-full hover:bg-emerald-800" aria-label="通知">
        <svg class="w-6 h-6" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="M15 17h5l-1.4-1.4A2 2 0 0118 14.2V11a6 6 0 10-12 0v3.2c0 .5-.2 1-.6 1.4L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9"/></svg>
        <span id="alertBadge"
              class="absolute -top-0.5 -right-0.5 min-w-[20px] h-5 px-1 rounded-full bg-red-600 text-white text-xs font-bold flex items-center justify-center ring-2 ring-emerald-900 <?= $unreadCount > 0 ? '' : 'hidden' ?>"><?= $unreadCount ?></span>
      </button>
      <button type="button" data-open-post
              class="flex items-center gap-1 bg-amber-400 hover:bg-amber-300 text-emerald-950 font-bold text-sm px-3 sm:px-4 py-2 rounded-lg shadow">
        <span class="text-lg leading-none">＋</span><span class="hidden sm:inline">目撃情報を投稿</span>
      </button>
    </div>
  </div>
  <nav class="md:hidden flex border-t border-emerald-800">
    <?php foreach ($navItems as $key => $item): ?>
      <a href="<?= h($item['href']) ?>" class="flex-1 text-center py-2 text-xs <?= $activeNav === $key ? 'bg-emerald-700' : 'text-emerald-100' ?>"><?= h($item['label']) ?></a>
    <?php endforeach; ?>
  </nav>
</header>
<main class="flex-1 w-full max-w-7xl mx-auto px-4 py-6">
