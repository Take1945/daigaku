<?php
declare(strict_types=1);
require_once __DIR__ . '/includes/bootstrap.php';

$id = filter_var($_GET['id'] ?? null, FILTER_VALIDATE_INT);
$sighting = null;
$zones = [];
$alerts = [];
if ($id !== false && $id !== null) {
    try {
        $stmt = db()->prepare(
            'SELECT s.*, u.name AS user_name, u.role AS user_role FROM sightings s
             LEFT JOIN users u ON u.id = s.user_id WHERE s.id = :id'
        );
        $stmt->execute([':id' => $id]);
        $sighting = $stmt->fetch() ?: null;
        if ($sighting) {
            $zones = db()->query('SELECT * FROM zones ORDER BY id')->fetchAll();
            $stmt = db()->prepare(
                'SELECT a.*, z.name AS zone_name FROM alerts a LEFT JOIN zones z ON z.id = a.zone_id
                 WHERE a.sighting_id = :id ORDER BY a.created_at'
            );
            $stmt->execute([':id' => $id]);
            $alerts = $stmt->fetchAll();
        }
    } catch (PDOException $e) {
        // header.php で DB エラー画面を表示する
    }
}

$pageTitle = $sighting ? '目撃詳細 #' . $sighting['id'] : '目撃情報が見つかりません';
$activeNav = '';
$pageScripts = $sighting ? ['assets/js/detail.js'] : [];
if (!$sighting) {
    http_response_code(404);
}
require __DIR__ . '/includes/header.php';

if (!$sighting):
?>
  <div class="bg-white rounded-xl shadow-sm p-10 text-center">
    <div class="text-5xl mb-3">🔍</div>
    <h1 class="text-xl font-bold mb-2">目撃情報が見つかりません</h1>
    <p class="text-slate-500 mb-6">指定されたIDの目撃情報は存在しないか、削除されました。</p>
    <a href="index.php" class="inline-block bg-emerald-700 text-white font-bold px-5 py-2 rounded-lg">ダッシュボードへ戻る</a>
  </div>
<?php
    require __DIR__ . '/includes/footer.php';
    exit;
endif;

$animal = ANIMAL_TYPES[$sighting['animal_type']];
$zoneDistances = array_map(static function (array $z) use ($sighting): array {
    $d = haversine_distance(
        (float) $sighting['latitude'],
        (float) $sighting['longitude'],
        (float) $z['center_lat'],
        (float) $z['center_lng']
    );
    return $z + ['distance' => $d, 'inside' => $d <= (float) $z['radius_meters']];
}, $zones);
usort($zoneDistances, static fn ($a, $b) => $a['distance'] <=> $b['distance']);

$detailData = [
    'sighting' => format_sighting($sighting),
    'zones'    => array_map(static fn ($z) => [
        'id'            => (int) $z['id'],
        'name'          => $z['name'],
        'zone_type'     => $z['zone_type'],
        'center_lat'    => (float) $z['center_lat'],
        'center_lng'    => (float) $z['center_lng'],
        'radius_meters' => (float) $z['radius_meters'],
        'alert_enabled' => (bool) $z['alert_enabled'],
    ], $zones),
];
$adminId = 0;
foreach ($users as $u) {
    if ($u['role'] === 'ADMIN') {
        $adminId = (int) $u['id'];
        break;
    }
}
$statusKeys = array_keys(STATUSES);
?>
<script>window.KG_DETAIL = <?= json_encode($detailData, JSON_UNESCAPED_UNICODE | JSON_HEX_TAG) ?>;</script>

<div class="flex items-center gap-2 text-sm text-slate-500 mb-4">
  <a href="index.php" class="hover:text-emerald-700">ダッシュボード</a><span>›</span><span>目撃詳細 #<?= (int) $sighting['id'] ?></span>
</div>

<section class="grid lg:grid-cols-5 gap-5">
  <!-- 詳細情報 -->
  <div class="lg:col-span-3 space-y-5">
    <div class="bg-white rounded-xl shadow-sm overflow-hidden">
      <div class="px-6 py-5 border-b" style="background: linear-gradient(90deg, <?= h($animal['color']) ?>22, transparent)">
        <div class="flex flex-wrap items-center gap-2 mb-2">
          <span class="kg-badge" style="background: <?= h($animal['color']) ?>1f; color: <?= h($animal['color']) ?>; border: 1px solid <?= h($animal['color']) ?>66"><?= $animal['emoji'] ?> <?= h($animal['label']) ?></span>
          <span class="kg-badge kg-risk-<?= h($sighting['risk_level']) ?>">危険度 <?= h(RISK_LEVELS[$sighting['risk_level']]['label']) ?></span>
          <span id="statusBadge" class="kg-badge kg-status-<?= h($sighting['status']) ?>"><?= h(STATUSES[$sighting['status']]['label']) ?></span>
        </div>
        <h1 class="text-2xl font-extrabold text-slate-800"><?= h($sighting['location_label']) ?></h1>
        <p class="text-sm text-slate-500 mt-1">目撃日時：<span data-datetime="<?= h($sighting['sighted_at']) ?>"><?= h($sighting['sighted_at']) ?></span></p>
      </div>
      <div class="p-6 grid sm:grid-cols-2 gap-6">
        <dl class="text-sm space-y-3">
          <div class="flex"><dt class="w-24 text-slate-400 shrink-0">獣種</dt><dd class="font-bold"><?= h($animal['label']) ?></dd></div>
          <div class="flex"><dt class="w-24 text-slate-400 shrink-0">頭数</dt><dd class="font-bold"><?= (int) $sighting['head_count'] ?> 頭</dd></div>
          <div class="flex"><dt class="w-24 text-slate-400 shrink-0">危険度</dt><dd><?= h(RISK_LEVELS[$sighting['risk_level']]['label']) ?></dd></div>
          <div class="flex"><dt class="w-24 text-slate-400 shrink-0">緯度・経度</dt><dd class="font-mono text-xs"><?= number_format((float) $sighting['latitude'], 6) ?>, <?= number_format((float) $sighting['longitude'], 6) ?></dd></div>
          <div class="flex"><dt class="w-24 text-slate-400 shrink-0">投稿者</dt><dd><?= h($sighting['user_name'] ?? '匿名') ?><?= $sighting['user_role'] ? '（' . h(ROLES[$sighting['user_role']]) . '）' : '' ?></dd></div>
          <div class="flex"><dt class="w-24 text-slate-400 shrink-0">投稿日時</dt><dd data-datetime="<?= h($sighting['created_at']) ?>"><?= h($sighting['created_at']) ?></dd></div>
        </dl>
        <div>
          <?php if (!empty($sighting['image_url'])): ?>
            <img src="<?= h($sighting['image_url']) ?>" alt="目撃画像" class="w-full h-44 object-cover rounded-lg border">
          <?php else: ?>
            <div class="w-full h-44 rounded-lg border-2 border-dashed flex flex-col items-center justify-center text-slate-400 text-sm">
              <span class="text-4xl mb-1"><?= $animal['emoji'] ?></span>画像なし
            </div>
          <?php endif; ?>
        </div>
      </div>
      <div class="px-6 pb-6">
        <h2 class="text-sm font-bold text-slate-500 mb-1">目撃状況メモ</h2>
        <p class="text-slate-700 whitespace-pre-wrap bg-slate-50 rounded-lg p-4 text-sm leading-relaxed"><?= h($sighting['description'] ?: '（メモなし）') ?></p>
      </div>
    </div>

    <div class="bg-white rounded-xl shadow-sm overflow-hidden">
      <div class="px-6 py-3 border-b font-bold text-emerald-900">目撃地点と周辺の監視エリア</div>
      <div id="detailMap" class="h-72"></div>
      <ul class="divide-y text-sm">
        <?php foreach ($zoneDistances as $z): ?>
          <li class="px-6 py-2 flex items-center gap-2">
            <span class="w-2.5 h-2.5 rounded-full" style="background: <?= h(ZONE_TYPES[$z['zone_type']]['color']) ?>"></span>
            <span class="flex-1"><?= h($z['name']) ?></span>
            <span class="text-slate-500 text-xs">中心から <?= number_format($z['distance']) ?> m（半径 <?= number_format((float) $z['radius_meters']) ?> m）</span>
            <?php if ($z['inside']): ?><span class="kg-badge kg-risk-HIGH">エリア内</span><?php else: ?><span class="kg-badge kg-status-UNVERIFIED">エリア外</span><?php endif; ?>
          </li>
        <?php endforeach; ?>
      </ul>
    </div>
  </div>

  <!-- 対応ステータス更新 -->
  <div class="lg:col-span-2 space-y-5">
    <div class="bg-white rounded-xl shadow-sm p-6">
      <h2 class="font-bold text-emerald-900 mb-1">対応ステータス</h2>
      <p class="text-xs text-slate-500 mb-4">自治体・猟友会・地域管理者向け</p>
      <ol id="statusStepper" class="flex items-center mb-6">
        <?php foreach ($statusKeys as $i => $key): ?>
          <li class="flex-1 flex items-center <?= $i < count($statusKeys) - 1 ? '' : 'flex-none' ?>" data-step="<?= h($key) ?>">
            <div class="flex flex-col items-center">
              <div class="kg-step-dot w-9 h-9 rounded-full flex items-center justify-center font-bold text-sm border-2"><?= $i + 1 ?></div>
              <div class="text-xs mt-1 font-bold"><?= h(STATUSES[$key]['label']) ?></div>
            </div>
            <?php if ($i < count($statusKeys) - 1): ?><div class="kg-step-line flex-1 h-1 mx-1 -mt-5 rounded"></div><?php endif; ?>
          </li>
        <?php endforeach; ?>
      </ol>

      <form id="statusForm" class="space-y-4" novalidate>
        <input type="hidden" name="sighting_id" value="<?= (int) $sighting['id'] ?>">
        <fieldset>
          <legend class="kg-label">変更後のステータス</legend>
          <div class="grid grid-cols-3 gap-2">
            <?php $stColors = ['UNVERIFIED' => '#64748b', 'VERIFYING' => '#7c3aed', 'RESOLVED' => '#16a34a']; ?>
            <?php foreach (STATUSES as $key => $st): ?>
              <label class="kg-choice">
                <input type="radio" name="next_status" value="<?= h($key) ?>" class="sr-only">
                <span class="kg-choice-body py-2" style="--c: <?= $stColors[$key] ?>"><span class="text-sm font-bold"><?= h($st['label']) ?></span></span>
              </label>
            <?php endforeach; ?>
          </div>
        </fieldset>
        <label class="block">
          <span class="kg-label">対応者</span>
          <select name="user_id" class="kg-input">
            <?php foreach ($users as $u): ?>
              <option value="<?= (int) $u['id'] ?>" <?= (int) $u['id'] === $adminId ? 'selected' : '' ?>><?= h($u['name']) ?>（<?= h(ROLES[$u['role']]) ?>）</option>
            <?php endforeach; ?>
          </select>
        </label>
        <div>
          <label class="block">
            <span class="kg-label">対応メモ <span class="text-red-500">*</span></span>
            <textarea name="note" rows="3" class="kg-input" placeholder="例）パトロール実施・電気柵点検完了"></textarea>
          </label>
          <div class="flex flex-wrap gap-1.5 mt-2 text-xs">
            <?php foreach (['猟友会へ出動を要請', 'パトロール実施', '電気柵点検完了', '注意看板を設置', '箱わなを設置', '学校・保護者へ注意喚起メール送信', '痕跡なし・経過観察'] as $chip): ?>
              <button type="button" class="kg-chip" data-note-chip="<?= h($chip) ?>">＋<?= h($chip) ?></button>
            <?php endforeach; ?>
          </div>
        </div>
        <div id="statusErrors" class="hidden text-sm text-red-700 bg-red-50 border border-red-200 rounded-lg p-3"></div>
        <button type="submit" class="w-full bg-emerald-700 hover:bg-emerald-600 text-white font-bold py-2.5 rounded-lg shadow">ステータスを更新して履歴に記録</button>
      </form>
    </div>

    <?php if ($alerts): ?>
    <div class="bg-white rounded-xl shadow-sm p-6">
      <h2 class="font-bold text-emerald-900 mb-3">発信されたアラート</h2>
      <ul class="space-y-2 text-sm">
        <?php foreach ($alerts as $a): ?>
          <li class="flex gap-2 items-start p-3 rounded-lg <?= $a['is_read'] ? 'bg-slate-50' : 'bg-red-50 border border-red-200' ?>">
            <span>🚨</span>
            <div class="flex-1">
              <p class="<?= $a['is_read'] ? 'text-slate-600' : 'font-bold text-red-800' ?>"><?= h($a['message']) ?></p>
              <p class="text-[11px] text-slate-400 mt-0.5" data-datetime="<?= h($a['created_at']) ?>"><?= h($a['created_at']) ?></p>
            </div>
          </li>
        <?php endforeach; ?>
      </ul>
    </div>
    <?php endif; ?>
  </div>
</section>

<!-- 対応履歴タイムライン -->
<section class="bg-white rounded-xl shadow-sm p-6 mt-5">
  <h2 class="font-bold text-emerald-900 mb-5">対応履歴タイムライン</h2>
  <ol id="timeline" class="relative border-l-2 border-emerald-200 ml-3 space-y-6"></ol>
</section>
<?php require __DIR__ . '/includes/footer.php'; ?>
