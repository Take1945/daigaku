<?php
/** 共通フッター（通知ドロワー・新規投稿モーダル・トーストを含む） */
declare(strict_types=1);
$pageScripts = $pageScripts ?? [];
?>
</main>

<footer class="bg-emerald-950 text-emerald-200 text-xs">
  <div class="max-w-7xl mx-auto px-4 py-4 flex flex-col sm:flex-row gap-1 sm:justify-between">
    <span>© KemoGuard（ケモガード） — 地域で守る、クマ・イノシシ出没情報共有サービス</span>
    <span>地図データ © OpenStreetMap contributors</span>
  </div>
</footer>

<!-- 通知ドロワー -->
<div id="alertDrawerOverlay" class="fixed inset-0 bg-black/40 z-[1200] hidden"></div>
<aside id="alertDrawer"
       class="fixed top-0 right-0 h-full w-full sm:w-[400px] bg-white shadow-2xl z-[1201] translate-x-full transition-transform duration-300 flex flex-col">
  <div class="flex items-center justify-between px-5 py-4 border-b bg-emerald-900 text-white">
    <div>
      <h2 class="font-bold text-lg">通知・アラート</h2>
      <p class="text-xs text-emerald-200">未読 <span id="drawerUnread">0</span> 件</p>
    </div>
    <div class="flex items-center gap-2">
      <button id="alertReadAllBtn" type="button" class="text-xs bg-emerald-700 hover:bg-emerald-600 px-2 py-1 rounded">すべて既読</button>
      <button id="alertDrawerClose" type="button" class="text-2xl leading-none px-2" aria-label="閉じる">&times;</button>
    </div>
  </div>
  <ul id="alertList" class="flex-1 overflow-y-auto divide-y"></ul>
</aside>

<!-- 新規投稿モーダル -->
<div id="postModal" class="fixed inset-0 z-[1300] hidden">
  <div class="absolute inset-0 bg-black/50" data-close-post></div>
  <div class="relative mx-auto my-4 sm:my-8 w-[95%] max-w-4xl bg-white rounded-2xl shadow-2xl max-h-[calc(100vh-2rem)] sm:max-h-[calc(100vh-4rem)] flex flex-col">
    <div class="flex items-center justify-between px-6 py-4 border-b">
      <div>
        <h2 class="text-lg font-bold text-emerald-900">目撃情報を投稿する</h2>
        <p class="text-xs text-slate-500">地図をクリックして目撃地点を指定してください。高危険度・監視エリア内の出没は自動でアラートが発信されます。</p>
      </div>
      <button type="button" class="text-3xl leading-none text-slate-400 hover:text-slate-700" data-close-post aria-label="閉じる">&times;</button>
    </div>
    <form id="postForm" class="overflow-y-auto px-6 py-5 grid md:grid-cols-2 gap-5" novalidate>
      <div class="space-y-4">
        <fieldset>
          <legend class="kg-label">獣種 <span class="text-red-500">*</span></legend>
          <div class="grid grid-cols-4 gap-2">
            <?php foreach (ANIMAL_TYPES as $key => $animal): ?>
              <label class="kg-choice">
                <input type="radio" name="animal_type" value="<?= h($key) ?>" class="sr-only peer" <?= $key === 'BEAR' ? 'checked' : '' ?>>
                <span class="kg-choice-body" style="--c: <?= h($animal['color']) ?>">
                  <span class="text-2xl"><?= $animal['emoji'] ?></span>
                  <span class="text-xs font-bold"><?= h($animal['label']) ?></span>
                </span>
              </label>
            <?php endforeach; ?>
          </div>
        </fieldset>
        <fieldset>
          <legend class="kg-label">危険度 <span class="text-red-500">*</span>
            <span id="bearRiskNote" class="ml-1 text-[11px] font-normal text-red-600">※クマは自動的に「高：警戒」になります</span>
          </legend>
          <div class="grid grid-cols-3 gap-2">
            <?php $riskColors = ['HIGH' => '#dc2626', 'MEDIUM' => '#f59e0b', 'LOW' => '#0ea5e9']; ?>
            <?php foreach (RISK_LEVELS as $key => $risk): ?>
              <label class="kg-choice">
                <input type="radio" name="risk_level" value="<?= h($key) ?>" class="sr-only peer" <?= $key === 'HIGH' ? 'checked' : '' ?>>
                <span class="kg-choice-body py-2" style="--c: <?= $riskColors[$key] ?>">
                  <span class="text-sm font-bold"><?= h($risk['label']) ?></span>
                </span>
              </label>
            <?php endforeach; ?>
          </div>
        </fieldset>
        <div class="grid grid-cols-2 gap-3">
          <label class="block">
            <span class="kg-label">目撃日時 <span class="text-red-500">*</span></span>
            <input type="datetime-local" name="sighted_at" class="kg-input">
          </label>
          <label class="block">
            <span class="kg-label">頭数（1〜10頭）</span>
            <input type="number" name="head_count" min="1" max="10" value="1" class="kg-input">
          </label>
        </div>
        <label class="block">
          <span class="kg-label">目撃状況メモ</span>
          <textarea name="description" rows="3" class="kg-input" placeholder="例）畑の脇を山側へ移動していった。体長は1mほど。"></textarea>
        </label>
        <div>
          <label class="block">
            <span class="kg-label">写真・画像URL（任意）</span>
            <input type="text" name="image_url" class="kg-input" placeholder="https://example.com/photo.jpg">
          </label>
          <div class="flex flex-wrap items-center gap-2 mt-2 text-xs">
            <label class="kg-chip cursor-pointer bg-emerald-50 border-emerald-300 text-emerald-800 font-bold">📷 写真をアップロード
              <input type="file" id="postPhotoFile" accept="image/jpeg,image/png,image/webp,image/gif" class="hidden">
            </label>
            <span class="text-slate-500">サンプル画像：</span>
            <button type="button" class="kg-chip" data-sample-image="assets/img/sample_bear.svg">🐻 クマ</button>
            <button type="button" class="kg-chip" data-sample-image="assets/img/sample_boar.svg">🐗 イノシシ</button>
            <button type="button" class="kg-chip" data-sample-image="assets/img/sample_deer.svg">🦌 シカ</button>
            <button type="button" class="kg-chip" data-sample-image="">クリア</button>
          </div>
          <img id="postImagePreview" alt="" class="hidden mt-2 h-24 rounded-lg border object-cover">
        </div>
        <label class="block">
          <span class="kg-label">投稿者</span>
          <select name="user_id" class="kg-input">
            <?php foreach ($users as $u): ?>
              <option value="<?= (int) $u['id'] ?>"><?= h($u['name']) ?>（<?= h(ROLES[$u['role']]) ?>）</option>
            <?php endforeach; ?>
          </select>
        </label>
      </div>
      <div class="space-y-3">
        <span class="kg-label">目撃地点 <span class="text-red-500">*</span></span>
        <div id="postPickerMap" class="h-64 md:h-80 rounded-xl border overflow-hidden"></div>
        <p class="text-xs text-slate-500">地図をクリックするとピンが立ち、緯度・経度が入力されます。</p>
        <div class="grid grid-cols-2 gap-3">
          <label class="block">
            <span class="kg-label">緯度</span>
            <input type="text" name="latitude" class="kg-input bg-slate-50" readonly placeholder="地図をクリック">
          </label>
          <label class="block">
            <span class="kg-label">経度</span>
            <input type="text" name="longitude" class="kg-input bg-slate-50" readonly placeholder="地図をクリック">
          </label>
        </div>
        <label class="block">
          <span class="kg-label">プリセット地点から選ぶ</span>
          <select id="presetSelect" class="kg-input">
            <option value="">-- 地点を選択 --</option>
            <?php foreach (PRESET_LOCATIONS as $i => $p): ?>
              <option value="<?= $i ?>"><?= h($p['label']) ?></option>
            <?php endforeach; ?>
          </select>
        </label>
        <label class="block">
          <span class="kg-label">場所の目安 <span class="text-red-500">*</span></span>
          <input type="text" name="location_label" maxlength="200" class="kg-input" placeholder="例）根小屋 観光農園の東側の畑">
        </label>
        <div id="postErrors" class="hidden text-sm text-red-700 bg-red-50 border border-red-200 rounded-lg p-3"></div>
      </div>
    </form>
    <div class="flex justify-end gap-3 px-6 py-4 border-t bg-slate-50 rounded-b-2xl">
      <button type="button" class="px-4 py-2 rounded-lg border text-slate-600 hover:bg-white" data-close-post>キャンセル</button>
      <button type="submit" form="postForm" id="postSubmitBtn" class="px-6 py-2 rounded-lg bg-emerald-700 hover:bg-emerald-600 text-white font-bold shadow">投稿する</button>
    </div>
  </div>
</div>

<div id="toastContainer" class="fixed bottom-4 right-4 z-[1400] space-y-2 w-[90%] max-w-sm"></div>

<script src="assets/js/common.js"></script>
<?php foreach ($pageScripts as $script): ?>
<script src="<?= h($script) ?>"></script>
<?php endforeach; ?>
</body>
</html>
