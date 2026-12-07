<?php
declare(strict_types=1);
$pageTitle = '出没傾向分析・監視エリア管理';
$activeNav = 'analytics';
$pageScripts = ['https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js', 'assets/js/analytics.js'];
require __DIR__ . '/includes/header.php';
?>
<div class="mb-5">
  <h1 class="text-2xl font-extrabold text-emerald-900">出没傾向分析</h1>
  <p class="text-sm text-slate-500">登録された目撃情報から、獣種別・時間帯別の出没傾向を可視化します。</p>
</div>

<section class="grid grid-cols-2 md:grid-cols-4 gap-4 mb-5" id="analyticsSummary"></section>

<section class="grid lg:grid-cols-2 gap-5 mb-8">
  <div class="bg-white rounded-xl shadow-sm p-5">
    <h2 class="font-bold text-slate-700 mb-3">獣種別 目撃件数</h2>
    <div class="h-72"><canvas id="chartAnimalBar"></canvas></div>
  </div>
  <div class="bg-white rounded-xl shadow-sm p-5">
    <h2 class="font-bold text-slate-700 mb-3">獣種別 構成比</h2>
    <div class="h-72"><canvas id="chartAnimalPie"></canvas></div>
  </div>
  <div class="bg-white rounded-xl shadow-sm p-5">
    <h2 class="font-bold text-slate-700 mb-1">時間帯別 出没傾向</h2>
    <p class="text-xs text-slate-400 mb-2">早朝 4-7時 ／ 日中 8-15時 ／ 夕方 16-18時 ／ 夜間 19-3時</p>
    <div class="h-72"><canvas id="chartTimeBand"></canvas></div>
  </div>
  <div class="bg-white rounded-xl shadow-sm p-5">
    <h2 class="font-bold text-slate-700 mb-3">直近7日間の出没推移</h2>
    <div class="h-72"><canvas id="chartDaily"></canvas></div>
  </div>
</section>

<div class="mb-5">
  <h1 class="text-2xl font-extrabold text-emerald-900">監視エリア管理</h1>
  <p class="text-sm text-slate-500">通学路・農地・住宅地などの監視エリア内で目撃情報が投稿されると、自動でアラートが発信されます（ハバーサイン公式で距離判定）。</p>
</div>

<section class="grid lg:grid-cols-5 gap-5">
  <div class="lg:col-span-3 bg-white rounded-xl shadow-sm overflow-hidden">
    <div class="px-5 py-3 border-b font-bold text-slate-700">監視エリア一覧</div>
    <div class="overflow-x-auto">
      <table class="w-full text-sm">
        <thead class="bg-slate-50 text-slate-500 text-xs">
          <tr>
            <th class="text-left px-4 py-2">エリア名</th>
            <th class="text-left px-2 py-2">種別</th>
            <th class="text-right px-2 py-2">半径</th>
            <th class="text-right px-2 py-2">エリア内目撃<br><span class="font-normal">(直近7日／累計)</span></th>
            <th class="text-center px-2 py-2">アラート</th>
            <th class="px-2 py-2"></th>
          </tr>
        </thead>
        <tbody id="zoneTable" class="divide-y"></tbody>
      </table>
    </div>
    <div id="zoneMap" class="h-80 border-t"></div>
  </div>

  <div class="lg:col-span-2 bg-white rounded-xl shadow-sm p-5">
    <h2 class="font-bold text-slate-700 mb-1">監視エリアを追加</h2>
    <p class="text-xs text-slate-500 mb-4">下の地図をクリックして中心地点を指定してください。</p>
    <form id="zoneForm" class="space-y-3" novalidate>
      <label class="block">
        <span class="kg-label">エリア名 <span class="text-red-500">*</span></span>
        <input type="text" name="name" maxlength="120" class="kg-input" placeholder="例）中野中学校 通学路エリア">
      </label>
      <label class="block">
        <span class="kg-label">種別 <span class="text-red-500">*</span></span>
        <select name="zone_type" class="kg-input">
          <?php foreach (ZONE_TYPES as $k => $z): ?><option value="<?= h($k) ?>"><?= h($z['label']) ?></option><?php endforeach; ?>
        </select>
      </label>
      <div id="zonePickerMap" class="h-56 rounded-lg border"></div>
      <div class="grid grid-cols-2 gap-2">
        <label class="block"><span class="kg-label">中心 緯度</span><input type="text" name="center_lat" class="kg-input bg-slate-50" readonly placeholder="地図をクリック"></label>
        <label class="block"><span class="kg-label">中心 経度</span><input type="text" name="center_lng" class="kg-input bg-slate-50" readonly placeholder="地図をクリック"></label>
      </div>
      <label class="block">
        <span class="kg-label">半径：<span id="radiusLabel">500</span> m</span>
        <input type="range" name="radius_meters" min="100" max="3000" step="50" value="500" class="w-full accent-emerald-700">
      </label>
      <label class="flex items-center gap-2 text-sm">
        <input type="checkbox" name="alert_enabled" checked class="w-4 h-4 accent-emerald-700"> アラートを有効にする
      </label>
      <div id="zoneErrors" class="hidden text-sm text-red-700 bg-red-50 border border-red-200 rounded-lg p-3"></div>
      <button type="submit" class="w-full bg-emerald-700 hover:bg-emerald-600 text-white font-bold py-2.5 rounded-lg shadow">監視エリアを追加</button>
    </form>
  </div>
</section>
<?php require __DIR__ . '/includes/footer.php'; ?>
