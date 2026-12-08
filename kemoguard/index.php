<?php
declare(strict_types=1);
$pageTitle = 'ダッシュボード・目撃マップ';
$activeNav = 'dashboard';
$pageScripts = ['assets/js/dashboard.js'];
require __DIR__ . '/includes/header.php';
?>
<!-- 緊急アラートバナー -->
<div id="emergencyBanner" class="hidden mb-5"></div>

<!-- サマリーカード -->
<section class="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
  <div class="bg-white rounded-xl shadow-sm p-4 border-t-4 border-emerald-600">
    <div class="text-xs font-bold text-slate-500">総目撃件数</div>
    <div class="mt-1 flex items-end gap-1"><span id="cardTotal" class="text-3xl font-extrabold text-slate-800">-</span><span class="text-sm text-slate-500 mb-1">件</span></div>
    <div class="text-[11px] text-slate-400 mt-1">登録されたすべての目撃情報</div>
  </div>
  <div class="bg-white rounded-xl shadow-sm p-4 border-t-4 border-sky-500">
    <div class="text-xs font-bold text-slate-500">直近24時間の出没</div>
    <div class="mt-1 flex items-end gap-1"><span id="cardLast24h" class="text-3xl font-extrabold text-sky-700">-</span><span class="text-sm text-slate-500 mb-1">件</span></div>
    <div class="text-[11px] text-slate-400 mt-1">過去24時間以内に目撃</div>
  </div>
  <div class="bg-white rounded-xl shadow-sm p-4 border-t-4 border-red-600">
    <div class="text-xs font-bold text-slate-500">高危険度（クマ等・警戒）</div>
    <div class="mt-1 flex items-end gap-1"><span id="cardHigh" class="text-3xl font-extrabold text-red-600">-</span><span class="text-sm text-slate-500 mb-1">件</span></div>
    <div class="text-[11px] text-slate-400 mt-1">うち未対応 <span id="cardHighOpen" class="font-bold text-red-600">-</span> 件</div>
  </div>
  <div class="bg-white rounded-xl shadow-sm p-4 border-t-4 border-violet-500">
    <div class="text-xs font-bold text-slate-500">未確認・対応中</div>
    <div class="mt-1 flex items-end gap-1"><span id="cardOpen" class="text-3xl font-extrabold text-violet-700">-</span><span class="text-sm text-slate-500 mb-1">件</span></div>
    <div class="text-[11px] text-slate-400 mt-1">未確認 <span id="cardUnverified">-</span> ／ 確認中 <span id="cardVerifying">-</span></div>
  </div>
</section>

<section class="grid lg:grid-cols-3 gap-5">
  <!-- 地図 -->
  <div class="lg:col-span-2 bg-white rounded-xl shadow-sm overflow-hidden flex flex-col">
    <div class="flex flex-wrap items-center gap-3 px-4 py-3 border-b">
      <h2 class="font-bold text-emerald-900">目撃マップ</h2>
      <div class="flex flex-wrap gap-3 text-xs text-slate-600">
        <?php foreach (ANIMAL_TYPES as $a): ?>
          <span class="flex items-center gap-1"><span class="w-3 h-3 rounded-full" style="background: <?= h($a['color']) ?>"></span><?= h($a['label']) ?></span>
        <?php endforeach; ?>
        <span class="text-slate-300">|</span>
        <?php foreach (ZONE_TYPES as $z): ?>
          <span class="flex items-center gap-1"><span class="w-3 h-3 rounded-full border-2" style="border-color: <?= h($z['color']) ?>; background: <?= h($z['color']) ?>33"></span><?= h($z['label']) ?></span>
        <?php endforeach; ?>
      </div>
    </div>
    <div class="relative flex-1">
      <div id="mainMap" class="h-[480px] lg:h-[600px] w-full"></div>
      <div class="absolute bottom-3 left-3 z-[500] bg-white/95 text-xs text-slate-700 px-3 py-2 rounded-lg shadow pointer-events-none">
        💡 地図をクリックすると、その地点の目撃情報を投稿できます
      </div>
    </div>
  </div>

  <!-- 絞り込み＆一覧 -->
  <div class="bg-white rounded-xl shadow-sm flex flex-col lg:h-[653px]">
    <div class="px-4 py-3 border-b">
      <div class="flex items-center justify-between mb-2">
        <h2 class="font-bold text-emerald-900">目撃一覧 <span id="listCount" class="text-sm font-normal text-slate-500"></span></h2>
        <button id="filterReset" type="button" class="text-xs text-emerald-700 hover:underline">条件をクリア</button>
      </div>
      <div class="grid grid-cols-3 gap-2">
        <select id="filterAnimal" class="kg-input !py-1.5 !text-xs">
          <option value="">獣種：すべて</option>
          <?php foreach (ANIMAL_TYPES as $k => $a): ?><option value="<?= h($k) ?>"><?= h($a['label']) ?></option><?php endforeach; ?>
        </select>
        <select id="filterRisk" class="kg-input !py-1.5 !text-xs">
          <option value="">危険度：すべて</option>
          <?php foreach (RISK_LEVELS as $k => $r): ?><option value="<?= h($k) ?>"><?= h($r['label']) ?></option><?php endforeach; ?>
        </select>
        <select id="filterStatus" class="kg-input !py-1.5 !text-xs">
          <option value="">状態：すべて</option>
          <?php foreach (STATUSES as $k => $s): ?><option value="<?= h($k) ?>"><?= h($s['label']) ?></option><?php endforeach; ?>
        </select>
      </div>
    </div>
    <ul id="sightingList" class="flex-1 overflow-y-auto divide-y max-h-[600px] lg:max-h-none"></ul>
  </div>
</section>
<?php require __DIR__ . '/includes/footer.php'; ?>
