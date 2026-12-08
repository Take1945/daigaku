<?php
declare(strict_types=1);
$pageTitle = 'わな監視・捕獲ログ';
$activeNav = 'traps';
$pageScripts = ['assets/js/traps.js'];
require __DIR__ . '/includes/header.php';
?>
<div class="mb-5">
  <h1 class="text-2xl font-extrabold text-emerald-900">わな監視・捕獲ログ</h1>
  <p class="text-sm text-slate-500">箱わな・くくりわな等の設置状況と見回り記録を一元管理します。最終見回りから<?= TRAP_CHECK_INTERVAL_HOURS ?>時間を超えたわなは「要見回り」と表示されます。</p>
</div>

<section class="grid grid-cols-2 md:grid-cols-4 gap-4 mb-5" id="trapSummary"></section>

<section class="grid lg:grid-cols-5 gap-5 mb-8">
  <div class="lg:col-span-3 bg-white rounded-xl shadow-sm overflow-hidden flex flex-col">
    <div class="px-5 py-3 border-b flex items-center justify-between">
      <span class="font-bold text-slate-700">わな設置マップ</span>
      <span class="text-xs text-slate-500 flex gap-3">
        <?php foreach (TRAP_STATUSES as $s): ?><span><span class="inline-block w-3 h-3 rounded-sm align-middle" style="background:<?= h($s['color']) ?>"></span> <?= h($s['label']) ?></span><?php endforeach; ?>
        <span><span class="inline-block w-3 h-3 rounded-sm align-middle border-2 border-amber-400"></span> 要見回り</span>
      </span>
    </div>
    <div id="trapMap" class="h-80"></div>
    <div class="overflow-x-auto border-t">
      <table class="w-full text-sm">
        <thead class="bg-slate-50 text-slate-500 text-xs">
          <tr>
            <th class="text-left px-4 py-2">わな名・設置場所</th>
            <th class="text-left px-2 py-2">種類／対象</th>
            <th class="text-left px-2 py-2">状態</th>
            <th class="text-right px-2 py-2">最終見回り</th>
            <th class="text-right px-4 py-2">捕獲累計</th>
          </tr>
        </thead>
        <tbody id="trapTable" class="divide-y"></tbody>
      </table>
    </div>
  </div>

  <div class="lg:col-span-2 bg-white rounded-xl shadow-sm p-5" id="trapPanel">
    <p class="text-slate-400 text-sm">左の一覧または地図からわなを選択してください。</p>
  </div>
</section>

<section class="bg-white rounded-xl shadow-sm p-5">
  <h2 class="font-bold text-slate-700 mb-1">わなを新規設置</h2>
  <p class="text-xs text-slate-500 mb-4">地図をクリックして設置場所を指定してください。</p>
  <form id="trapForm" class="grid lg:grid-cols-2 gap-5" novalidate>
    <div id="trapPickerMap" class="h-72 rounded-lg border"></div>
    <div class="space-y-3">
      <label class="block"><span class="kg-label">わな名 <span class="text-red-500">*</span></span>
        <input type="text" name="name" maxlength="120" class="kg-input" placeholder="例）青山 畑の獣道 くくりわな"></label>
      <div class="grid grid-cols-2 gap-2">
        <label class="block"><span class="kg-label">種類</span>
          <select name="trap_type" class="kg-input"><?php foreach (TRAP_TYPES as $k => $t): ?><option value="<?= h($k) ?>"><?= h($t['label']) ?></option><?php endforeach; ?></select></label>
        <label class="block"><span class="kg-label">対象獣種</span>
          <select name="target_animal" class="kg-input"><?php foreach (ANIMAL_TYPES as $k => $a): ?><option value="<?= h($k) ?>" <?= $k === 'BOAR' ? 'selected' : '' ?>><?= h($a['label']) ?></option><?php endforeach; ?></select></label>
      </div>
      <div class="grid grid-cols-2 gap-2">
        <label class="block"><span class="kg-label">緯度</span><input type="text" name="latitude" class="kg-input bg-slate-50" readonly placeholder="地図をクリック"></label>
        <label class="block"><span class="kg-label">経度</span><input type="text" name="longitude" class="kg-input bg-slate-50" readonly placeholder="地図をクリック"></label>
      </div>
      <label class="block"><span class="kg-label">設置場所の目安 <span class="text-red-500">*</span></span>
        <input type="text" name="location_label" maxlength="200" class="kg-input" placeholder="例）青山 県道513号沿い 畑の北側"></label>
      <label class="block"><span class="kg-label">管理担当者</span>
        <select name="manager_user_id" class="kg-input"><?php foreach ($users as $u): ?><option value="<?= (int) $u['id'] ?>" <?= $u['role'] === 'ADMIN' ? 'selected' : '' ?>><?= h($u['name']) ?>（<?= h(ROLES[$u['role']]) ?>）</option><?php endforeach; ?></select></label>
      <div id="trapErrors" class="hidden text-sm text-red-700 bg-red-50 border border-red-200 rounded-lg p-3"></div>
      <button type="submit" class="w-full bg-emerald-700 hover:bg-emerald-600 text-white font-bold py-2.5 rounded-lg shadow">わなを登録</button>
    </div>
  </form>
</section>
<script>window.KG_USERS = <?= json_encode($users, JSON_UNESCAPED_UNICODE | JSON_HEX_TAG) ?>;</script>
<?php require __DIR__ . '/includes/footer.php'; ?>
