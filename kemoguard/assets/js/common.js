/* KemoGuard 共通スクリプト：API呼び出し・表示ヘルパー・通知ドロワー・新規投稿モーダル */
(function () {
  'use strict';

  const M = window.KG_MASTER;
  const WEEK = ['日', '月', '火', '水', '木', '金', '土'];

  const esc = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  })[c]);

  async function api(url, options = {}) {
    const opts = { headers: { Accept: 'application/json' }, ...options };
    if (opts.body && typeof opts.body !== 'string' && !(opts.body instanceof FormData)) {
      opts.headers['Content-Type'] = 'application/json';
      opts.body = JSON.stringify(opts.body);
    }
    const res = await fetch(url, opts);
    let data = null;
    try { data = await res.json(); } catch (_) { /* noop */ }
    if (!res.ok) {
      const err = new Error((data && data.error) || `通信エラー (${res.status})`);
      err.details = data && data.details;
      err.status = res.status;
      throw err;
    }
    return data;
  }

  const JST_OFFSET_MS = 9 * 3600 * 1000;
  const parseDate = (s) => {
    const str = String(s).replace(' ', 'T');
    return new Date(/(Z|[+-]\d{2}:?\d{2})$/.test(str) ? str : `${str}+09:00`);
  };
  function fmtDate(s) {
    const d = new Date(parseDate(s).getTime() + JST_OFFSET_MS);
    const p = (n) => String(n).padStart(2, '0');
    return `${d.getUTCFullYear()}/${p(d.getUTCMonth() + 1)}/${p(d.getUTCDate())}(${WEEK[d.getUTCDay()]}) ${p(d.getUTCHours())}:${p(d.getUTCMinutes())}`;
  }
  function fmtRelative(s) {
    const diff = (Date.now() - parseDate(s).getTime()) / 1000;
    if (diff < 60) return 'たった今';
    if (diff < 3600) return `${Math.floor(diff / 60)}分前`;
    if (diff < 86400) return `${Math.floor(diff / 3600)}時間前`;
    return `${Math.floor(diff / 86400)}日前`;
  }
  function toLocalInput(d = new Date()) {
    const p = (n) => String(n).padStart(2, '0');
    return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}`;
  }

  const animalBadge = (t) => {
    const a = M.animals[t];
    return `<span class="kg-badge" style="background:${a.color}1f;color:${a.color};border:1px solid ${a.color}66">${a.emoji} ${esc(a.label)}</span>`;
  };
  const riskBadge = (r) => `<span class="kg-badge kg-risk-${r}">危険度 ${esc(M.risks[r].label)}</span>`;
  const statusBadge = (s) => `<span class="kg-badge kg-status-${s}">${esc(M.statuses[s].label)}</span>`;

  function markerIcon(s) {
    const a = M.animals[s.animal_type];
    const cls = ['kg-marker'];
    if (s.risk_level === 'HIGH' && s.status !== 'RESOLVED') cls.push('is-high');
    if (s.status === 'RESOLVED') cls.push('is-resolved');
    return L.divIcon({
      className: '',
      html: `<div class="${cls.join(' ')}" style="background:${a.color}"><span>${a.emoji}</span></div>`,
      iconSize: [34, 34],
      iconAnchor: [17, 34],
      popupAnchor: [0, -32],
    });
  }
  const pickIcon = () => L.divIcon({ className: '', html: '<div class="kg-pick-marker"></div>', iconSize: [22, 22], iconAnchor: [11, 11] });

  function createMap(el, opts = {}) {
    const map = L.map(el, { zoomControl: true, ...opts }).setView([M.center.lat, M.center.lng], opts.zoom || 13);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    }).addTo(map);
    return map;
  }

  function drawZones(map, zones, layer) {
    const group = layer || L.layerGroup().addTo(map);
    group.clearLayers();
    zones.forEach((z) => {
      const t = M.zoneTypes[z.zone_type];
      const enabled = z.alert_enabled === true || z.alert_enabled === 1 || z.alert_enabled === '1';
      L.circle([z.center_lat, z.center_lng], {
        radius: z.radius_meters,
        color: t.color,
        weight: 2,
        dashArray: enabled ? null : '6 6',
        fillColor: t.color,
        fillOpacity: enabled ? 0.15 : 0.05,
      }).bindTooltip(`${esc(t.label)}｜${esc(z.name)}（半径${Math.round(z.radius_meters)}m）${enabled ? '' : '・アラートOFF'}`, { sticky: true })
        .addTo(group);
      L.marker([z.center_lat, z.center_lng], {
        interactive: false,
        icon: L.divIcon({
          className: 'kg-zone-label',
          html: `<div style="transform:translate(-50%,-50%);white-space:nowrap;background:${t.color};color:#fff;font-size:11px;font-weight:700;padding:2px 8px;border-radius:9999px;box-shadow:0 1px 4px rgba(0,0,0,.3);opacity:${enabled ? 1 : 0.6}">${esc(t.label)}｜${esc(z.name)}${enabled ? '' : '（OFF）'}</div>`,
          iconSize: [0, 0],
        }),
      }).addTo(group);
    });
    if (!map.kgLabelToggle) {
      const toggle = () => map.getContainer().classList.toggle('kg-hide-zone-labels', map.getZoom() < 14);
      map.on('zoomend', toggle);
      map.kgLabelToggle = toggle;
    }
    map.kgLabelToggle();
    return group;
  }

  function toast(message, type = 'success', timeout = 4500) {
    const colors = {
      success: 'bg-emerald-700',
      error: 'bg-red-600',
      alert: 'bg-red-700 ring-4 ring-red-300',
      info: 'bg-slate-800',
    };
    const el = document.createElement('div');
    el.className = `kg-toast ${colors[type] || colors.info} text-white text-sm rounded-xl shadow-xl px-4 py-3`;
    el.innerHTML = message;
    document.getElementById('toastContainer').appendChild(el);
    setTimeout(() => { el.style.transition = 'opacity .4s'; el.style.opacity = '0'; }, timeout);
    setTimeout(() => el.remove(), timeout + 500);
  }

  /* ------------------------------------------------------------------
   * 通知ドロワー（未読アラート）
   * ---------------------------------------------------------------- */
  const drawer = document.getElementById('alertDrawer');
  const overlay = document.getElementById('alertDrawerOverlay');
  let latestAlerts = { unread_count: 0, alerts: [] };

  function renderAlerts(data) {
    latestAlerts = data;
    const badge = document.getElementById('alertBadge');
    badge.textContent = data.unread_count > 99 ? '99+' : data.unread_count;
    badge.classList.toggle('hidden', data.unread_count === 0);
    document.getElementById('drawerUnread').textContent = data.unread_count;
    const list = document.getElementById('alertList');
    if (!data.alerts.length) {
      list.innerHTML = '<li class="p-8 text-center text-slate-400 text-sm">アラートはありません</li>';
    } else {
      list.innerHTML = data.alerts.map((a) => `
        <li>
          <a href="sighting_detail.php?id=${a.sighting_id}" data-alert-id="${a.id}"
             class="block px-5 py-4 hover:bg-slate-50 ${a.is_read ? 'opacity-60' : 'bg-red-50/60 border-l-4 border-red-500'}">
            <div class="flex items-center gap-2 mb-1">
              ${a.is_read ? '' : '<span class="w-2 h-2 rounded-full bg-red-500"></span>'}
              ${animalBadge(a.animal_type)} ${statusBadge(a.status)}
              <span class="ml-auto text-[11px] text-slate-400">${fmtRelative(a.created_at)}</span>
            </div>
            <p class="text-sm ${a.is_read ? '' : 'font-bold'} text-slate-800">${esc(a.message)}</p>
          </a>
        </li>`).join('');
    }
    document.dispatchEvent(new CustomEvent('kg:alerts', { detail: data }));
  }

  async function refreshAlerts() {
    try { renderAlerts(await api('api/alerts.php')); } catch (e) { console.error(e); }
  }

  function openDrawer() {
    overlay.classList.remove('hidden');
    drawer.classList.remove('translate-x-full');
    refreshAlerts();
  }
  function closeDrawer() {
    overlay.classList.add('hidden');
    drawer.classList.add('translate-x-full');
  }
  document.getElementById('alertBellBtn').addEventListener('click', openDrawer);
  document.getElementById('alertDrawerClose').addEventListener('click', closeDrawer);
  overlay.addEventListener('click', closeDrawer);
  document.getElementById('alertReadAllBtn').addEventListener('click', async () => {
    renderAlerts(await api('api/alerts.php', { method: 'POST', body: { action: 'read_all' } }));
    toast('すべてのアラートを既読にしました。', 'info');
  });
  document.getElementById('alertList').addEventListener('click', async (e) => {
    const link = e.target.closest('[data-alert-id]');
    if (!link) return;
    e.preventDefault();
    try { await api('api/alerts.php', { method: 'POST', body: { action: 'read', id: Number(link.dataset.alertId) } }); } catch (_) { /* noop */ }
    location.href = link.getAttribute('href');
  });
  setInterval(refreshAlerts, 30000);

  /* ------------------------------------------------------------------
   * 新規投稿モーダル
   * ---------------------------------------------------------------- */
  const modal = document.getElementById('postModal');
  const form = document.getElementById('postForm');
  const errorsBox = document.getElementById('postErrors');
  const imgPreview = document.getElementById('postImagePreview');
  let pickerMap = null;
  let pickerMarker = null;
  let pickerZones = null;

  function setPickedLocation(lat, lng, pan = true) {
    form.latitude.value = lat.toFixed(6);
    form.longitude.value = lng.toFixed(6);
    if (!pickerMap) return;
    if (pickerMarker) pickerMarker.setLatLng([lat, lng]);
    else pickerMarker = L.marker([lat, lng], { icon: pickIcon() }).addTo(pickerMap);
    if (pan) pickerMap.setView([lat, lng], Math.max(pickerMap.getZoom(), 15));
  }

  function updateImagePreview() {
    const url = form.image_url.value.trim();
    imgPreview.classList.toggle('hidden', !url);
    if (url) imgPreview.src = url;
  }

  async function openPostModal(opts = {}) {
    form.reset();
    errorsBox.classList.add('hidden');
    form.sighted_at.value = toLocalInput();
    form.animal_type.value = 'BEAR';
    form.risk_level.value = 'HIGH';
    form.latitude.value = '';
    form.longitude.value = '';
    updateImagePreview();
    modal.classList.remove('hidden');
    document.body.style.overflow = 'hidden';

    if (!pickerMap) {
      pickerMap = createMap('postPickerMap', { zoom: 13 });
      pickerMap.on('click', (e) => setPickedLocation(e.latlng.lat, e.latlng.lng, false));
      pickerZones = L.layerGroup().addTo(pickerMap);
    }
    if (pickerMarker) { pickerMarker.remove(); pickerMarker = null; }
    setTimeout(() => {
      pickerMap.invalidateSize();
      if (opts.lat != null && opts.lng != null) {
        setPickedLocation(opts.lat, opts.lng, true);
      } else {
        pickerMap.setView([M.center.lat, M.center.lng], 13);
      }
    }, 50);
    if (opts.label) form.location_label.value = opts.label;
    try {
      const { zones } = await api('api/zones.php');
      drawZones(pickerMap, zones, pickerZones);
    } catch (_) { /* noop */ }
  }

  function closePostModal() {
    modal.classList.add('hidden');
    document.body.style.overflow = '';
  }

  document.querySelectorAll('[data-open-post]').forEach((b) => b.addEventListener('click', () => openPostModal()));
  modal.querySelectorAll('[data-close-post]').forEach((b) => b.addEventListener('click', closePostModal));
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') { closePostModal(); closeDrawer(); }
  });

  // クマ選択時は自動的に「高：警戒」
  form.querySelectorAll('input[name="animal_type"]').forEach((r) => r.addEventListener('change', () => {
    if (form.animal_type.value === 'BEAR') {
      form.risk_level.value = 'HIGH';
      toast('🐻 クマが選択されたため、危険度を「高：警戒」に設定しました。', 'info', 2500);
    }
  }));

  document.getElementById('presetSelect').addEventListener('change', (e) => {
    const p = M.presets[e.target.value];
    if (!p) return;
    setPickedLocation(p.lat, p.lng, true);
    form.location_label.value = p.label;
  });

  form.querySelectorAll('[data-sample-image]').forEach((b) => b.addEventListener('click', () => {
    form.image_url.value = b.dataset.sampleImage;
    updateImagePreview();
  }));
  form.image_url.addEventListener('change', updateImagePreview);
  document.getElementById('postPhotoFile').addEventListener('change', async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    const fd = new FormData();
    fd.append('photo', file);
    try {
      const res = await api('api/upload.php', { method: 'POST', body: fd });
      form.image_url.value = res.url;
      updateImagePreview();
      toast('写真をアップロードしました。');
    } catch (err) {
      toast(esc(err.message), 'error');
    } finally {
      e.target.value = '';
    }
  });

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = document.getElementById('postSubmitBtn');
    const fd = new FormData(form);
    const body = Object.fromEntries(fd.entries());
    if (body.sighted_at) body.sighted_at = new Date(body.sighted_at).toISOString();
    btn.disabled = true;
    btn.textContent = '送信中…';
    try {
      const res = await api('api/sightings.php', { method: 'POST', body });
      closePostModal();
      toast(`✅ ${esc(res.message)} <a href="sighting_detail.php?id=${res.sighting.id}" class="underline font-bold ml-1">詳細を見る</a>`, 'success', 6000);
      res.alerts.forEach((a, i) => setTimeout(() => toast(`🚨 アラート発信：${esc(a.message)}`, 'alert', 7000), 300 + i * 300));
      await refreshAlerts();
      document.dispatchEvent(new CustomEvent('kg:sighting-created', { detail: res }));
    } catch (err) {
      const details = err.details ? Object.values(err.details) : [];
      errorsBox.innerHTML = `<p class="font-bold">${esc(err.message)}</p>${details.length ? `<ul class="list-disc pl-5 mt-1">${details.map((d) => `<li>${esc(d)}</li>`).join('')}</ul>` : ''}`;
      errorsBox.classList.remove('hidden');
      errorsBox.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    } finally {
      btn.disabled = false;
      btn.textContent = '投稿する';
    }
  });

  refreshAlerts();

  window.KG = {
    M, esc, api, fmtDate, fmtRelative, animalBadge, riskBadge, statusBadge,
    markerIcon, createMap, drawZones, toast, openPostModal, refreshAlerts,
    get alerts() { return latestAlerts; },
  };
})();
