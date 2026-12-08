/* ダッシュボード：サマリー・緊急バナー・目撃マップ・絞り込み一覧 */
(function () {
  'use strict';
  const { M, esc, api, fmtDate, fmtRelative, animalBadge, riskBadge, statusBadge, markerIcon, createMap, drawZones, openPostModal, toast } = window.KG;

  const map = createMap('mainMap', { zoom: 13 });
  const zoneLayer = L.layerGroup().addTo(map);
  const pinLayer = L.layerGroup().addTo(map);
  const markers = new Map();
  let sightings = [];
  let zones = [];
  let stats = null;
  let firstFit = true;
  let clickMarker = null;

  const filters = {
    animal_type: document.getElementById('filterAnimal'),
    risk_level: document.getElementById('filterRisk'),
    status: document.getElementById('filterStatus'),
  };

  function popupHtml(s) {
    return `
      <div class="space-y-1.5 text-[13px]">
        <div class="flex flex-wrap gap-1">${animalBadge(s.animal_type)} ${riskBadge(s.risk_level)}</div>
        <div class="font-bold text-slate-800 text-sm">${esc(s.location_label)}</div>
        <table class="text-xs text-slate-600">
          <tr><td class="pr-2 text-slate-400">日時</td><td>${fmtDate(s.sighted_at)}（${fmtRelative(s.sighted_at)}）</td></tr>
          <tr><td class="pr-2 text-slate-400">頭数</td><td>${s.head_count}頭</td></tr>
          <tr><td class="pr-2 text-slate-400">状態</td><td>${statusBadge(s.status)}</td></tr>
        </table>
        <a href="sighting_detail.php?id=${s.id}" class="block text-center mt-2 bg-emerald-700 hover:bg-emerald-600 !text-white font-bold text-xs py-1.5 rounded-md">詳細を見る・対応状況を更新</a>
      </div>`;
  }

  function renderSummary() {
    const s = stats.summary;
    document.getElementById('cardTotal').textContent = s.total;
    document.getElementById('cardLast24h').textContent = s.last24h;
    document.getElementById('cardHigh').textContent = s.high;
    document.getElementById('cardHighOpen').textContent = s.high_open;
    document.getElementById('cardOpen').textContent = s.open;
    document.getElementById('cardUnverified').textContent = s.unverified;
    document.getElementById('cardVerifying').textContent = s.verifying;
  }

  function renderBanner(alertData) {
    const el = document.getElementById('emergencyBanner');
    if (!stats) return;
    const unread = (alertData?.alerts || []).filter((a) => !a.is_read);
    const recentHigh = stats.recent_high || [];
    if (!unread.length && !recentHigh.length) {
      el.classList.add('hidden');
      return;
    }
    const top = unread[0];
    const headline = top
      ? esc(top.message)
      : `${esc(M.animals[recentHigh[0].animal_type].label)}の目撃（${esc(recentHigh[0].location_label)}・${fmtRelative(recentHigh[0].sighted_at)}）`;
    const targetId = top ? top.sighting_id : recentHigh[0].id;
    el.innerHTML = `
      <div class="kg-banner bg-gradient-to-r from-red-700 to-red-500 text-white rounded-xl shadow-lg px-5 py-4 flex flex-col md:flex-row md:items-center gap-3">
        <div class="flex items-start gap-3 flex-1">
          <span class="text-3xl animate-pulse">⚠️</span>
          <div>
            <div class="text-xs font-bold tracking-wider bg-white/20 inline-block px-2 py-0.5 rounded mb-1">緊急警戒情報</div>
            <div class="font-bold text-base md:text-lg leading-snug">${headline}</div>
            <div class="text-xs text-red-100 mt-1">
              未読アラート ${unread.length}件 ／ 直近24時間の高危険度（未対応）${recentHigh.length}件 — 外出時は周囲に十分注意し、目撃した場合は近づかずに投稿してください。
            </div>
          </div>
        </div>
        <div class="flex gap-2 shrink-0">
          <button type="button" data-banner-focus="${targetId}" class="bg-white text-red-700 font-bold text-sm px-4 py-2 rounded-lg hover:bg-red-50">地図で確認</button>
          <button type="button" data-banner-drawer class="border border-white/70 text-white text-sm px-4 py-2 rounded-lg hover:bg-white/10">通知一覧</button>
        </div>
      </div>`;
    el.classList.remove('hidden');
  }

  function renderList() {
    const list = document.getElementById('sightingList');
    document.getElementById('listCount').textContent = `（${sightings.length}件）`;
    if (!sightings.length) {
      list.innerHTML = '<li class="p-8 text-center text-slate-400 text-sm">条件に一致する目撃情報はありません</li>';
      return;
    }
    list.innerHTML = sightings.map((s) => {
      const a = M.animals[s.animal_type];
      return `
      <li class="kg-list-item border-l-4 border-transparent hover:bg-slate-50 cursor-pointer px-4 py-3" data-id="${s.id}">
        <div class="flex gap-3">
          <div class="w-10 h-10 shrink-0 rounded-full flex items-center justify-center text-xl" style="background:${a.color}22;border:2px solid ${a.color}">${a.emoji}</div>
          <div class="min-w-0 flex-1">
            <div class="flex flex-wrap items-center gap-1 mb-0.5">
              <span class="font-bold text-sm">${esc(a.label)}${s.head_count > 1 ? ` ×${s.head_count}` : ''}</span>
              ${riskBadge(s.risk_level)} ${statusBadge(s.status)}
            </div>
            <div class="text-xs text-slate-700 truncate">📍 ${esc(s.location_label)}</div>
            <div class="flex items-center justify-between text-[11px] text-slate-400 mt-0.5">
              <span>${fmtDate(s.sighted_at)}（${fmtRelative(s.sighted_at)}）</span>
              <a href="sighting_detail.php?id=${s.id}" class="text-emerald-700 font-bold hover:underline" data-detail-link>詳細 →</a>
            </div>
          </div>
        </div>
      </li>`;
    }).join('');
  }

  function renderPins() {
    pinLayer.clearLayers();
    markers.clear();
    sightings.forEach((s) => {
      const m = L.marker([s.latitude, s.longitude], {
        icon: markerIcon(s),
        zIndexOffset: s.risk_level === 'HIGH' ? 500 : 0,
      }).bindPopup(popupHtml(s));
      m.on('click', () => highlightListItem(s.id));
      m.addTo(pinLayer);
      markers.set(s.id, m);
    });
    if (firstFit) {
      const pts = [...sightings.map((s) => [s.latitude, s.longitude]), ...zones.map((z) => [z.center_lat, z.center_lng])];
      if (pts.length) map.fitBounds(pts, { padding: [40, 40], maxZoom: 15 });
      firstFit = false;
    }
  }

  function highlightListItem(id) {
    document.querySelectorAll('.kg-list-item').forEach((li) => li.classList.toggle('is-active', Number(li.dataset.id) === id));
    const li = document.querySelector(`.kg-list-item[data-id="${id}"]`);
    if (li) li.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }

  function focusSighting(id) {
    const m = markers.get(id);
    if (!m) {
      toast('現在の絞り込み条件では地図に表示されていません。', 'info');
      return;
    }
    map.flyTo(m.getLatLng(), 16, { duration: 0.8 });
    map.once('moveend', () => m.openPopup());
    highlightListItem(id);
    document.getElementById('mainMap').scrollIntoView({ behavior: 'smooth', block: 'center' });
  }

  async function loadSightings() {
    const params = new URLSearchParams();
    Object.entries(filters).forEach(([k, el]) => { if (el.value) params.set(k, el.value); });
    const data = await api(`api/sightings.php?${params}`);
    sightings = data.sightings;
    renderList();
    renderPins();
  }

  async function loadAll() {
    const [st, zn] = await Promise.all([api('api/stats.php'), api('api/zones.php')]);
    stats = st;
    zones = zn.zones;
    renderSummary();
    drawZones(map, zones, zoneLayer);
    renderBanner(window.KG.alerts);
    await loadSightings();
  }

  // 地図クリック → 緯度経度を取得し「この地点の目撃情報を投稿する」
  map.on('click', (e) => {
    const { lat, lng } = e.latlng;
    if (clickMarker) clickMarker.remove();
    clickMarker = L.marker([lat, lng], {
      icon: L.divIcon({ className: '', html: '<div class="kg-pick-marker"></div>', iconSize: [22, 22], iconAnchor: [11, 11] }),
    }).addTo(map);
    clickMarker.bindPopup(`
      <div class="text-[13px] space-y-2">
        <div class="font-bold text-slate-700">📍 選択した地点</div>
        <div class="text-xs text-slate-500">緯度 ${lat.toFixed(6)} / 経度 ${lng.toFixed(6)}</div>
        <button type="button" id="postHereBtn" class="w-full bg-amber-400 hover:bg-amber-300 text-emerald-950 font-bold text-xs py-2 rounded-md">この地点の目撃情報を投稿する</button>
      </div>`).openPopup();
    clickMarker.on('popupclose', () => { if (clickMarker) { clickMarker.remove(); clickMarker = null; } });
    setTimeout(() => {
      const btn = document.getElementById('postHereBtn');
      if (btn) btn.addEventListener('click', () => { map.closePopup(); openPostModal({ lat, lng }); });
    }, 0);
  });

  document.getElementById('sightingList').addEventListener('click', (e) => {
    if (e.target.closest('[data-detail-link]')) return;
    const li = e.target.closest('.kg-list-item');
    if (li) focusSighting(Number(li.dataset.id));
  });
  Object.values(filters).forEach((el) => el.addEventListener('change', loadSightings));
  document.getElementById('filterReset').addEventListener('click', () => {
    Object.values(filters).forEach((el) => { el.value = ''; });
    loadSightings();
  });
  document.getElementById('emergencyBanner').addEventListener('click', (e) => {
    const f = e.target.closest('[data-banner-focus]');
    if (f) {
      Object.values(filters).forEach((el) => { el.value = ''; });
      loadSightings().then(() => focusSighting(Number(f.dataset.bannerFocus)));
    }
    if (e.target.closest('[data-banner-drawer]')) document.getElementById('alertBellBtn').click();
  });

  document.addEventListener('kg:alerts', (e) => renderBanner(e.detail));
  document.addEventListener('kg:sighting-created', async (e) => {
    Object.values(filters).forEach((el) => { el.value = ''; });
    await loadAll();
    focusSighting(e.detail.sighting.id);
  });

  loadAll().catch((err) => toast(esc(err.message), 'error'));
  setInterval(() => { api('api/stats.php').then((st) => { stats = st; renderSummary(); renderBanner(window.KG.alerts); }); }, 60000);
})();
