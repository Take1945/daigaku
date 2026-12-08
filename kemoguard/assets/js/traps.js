/* わな監視・捕獲ログ */
(function () {
  'use strict';
  const { M, esc, api, fmtDate, fmtRelative, createMap, toast } = window.KG;
  const users = window.KG_USERS || [];

  const map = createMap('trapMap', { zoom: 12, scrollWheelZoom: false });
  const layer = L.layerGroup().addTo(map);
  const picker = createMap('trapPickerMap', { zoom: 12 });
  const pickerLayer = L.layerGroup().addTo(picker);
  const markers = {};
  let traps = [];
  let selectedId = null;
  let fitted = false;
  let pickMarker = null;

  const trapIcon = (t) => L.divIcon({
    className: '',
    html: `<div class="kg-trap-marker ${t.needs_check ? 'needs-check' : ''}" style="background:${M.trapStatuses[t.status].color}">${t.trap_type === 'BOX' ? '▣' : t.trap_type === 'SNARE' ? '◎' : '▦'}</div>`,
    iconSize: [28, 28],
    iconAnchor: [14, 14],
  });
  const statusBadge = (t) => `<span class="kg-badge" style="background:${M.trapStatuses[t.status].color}1f;color:${M.trapStatuses[t.status].color};border:1px solid ${M.trapStatuses[t.status].color}66">${esc(t.status_label)}</span>`;
  const checkBadge = (t) => (t.needs_check ? '<span class="kg-badge bg-amber-100 text-amber-800 border border-amber-300">⚠ 要見回り</span>' : '');
  const lastCheck = (t) => (t.last_checked_at ? `${fmtRelative(t.last_checked_at)}` : '未実施');

  function renderSummary(s) {
    const cards = [
      ['稼働中のわな', s.active, '基', 'border-emerald-600', ''],
      ['捕獲あり（要対応）', s.captured, '基', 'border-red-600', 'text-red-600'],
      ['要見回り（24時間超）', s.needs_check, '基', 'border-amber-500', 'text-amber-600'],
      ['直近30日の捕獲数', s.captures_30d, '頭', 'border-sky-500', ''],
    ];
    document.getElementById('trapSummary').innerHTML = cards.map(([label, v, unit, b, c]) => `
      <div class="bg-white rounded-xl shadow-sm p-4 border-t-4 ${b}">
        <div class="text-xs text-slate-500 font-bold">${label}</div>
        <div class="text-3xl font-extrabold mt-1 ${c}">${v}<span class="text-sm text-slate-500 ml-1">${unit}</span></div>
      </div>`).join('');
  }

  function render() {
    layer.clearLayers();
    pickerLayer.clearLayers();
    traps.forEach((t) => {
      markers[t.id] = L.marker([t.latitude, t.longitude], { icon: trapIcon(t) })
        .bindTooltip(`${esc(t.name)}（${esc(t.status_label)}）`)
        .on('click', () => select(t.id))
        .addTo(layer);
      L.marker([t.latitude, t.longitude], { icon: trapIcon(t), interactive: false, opacity: 0.6 }).addTo(pickerLayer);
    });
    if (!fitted && traps.length) {
      const b = L.latLngBounds(traps.map((t) => [t.latitude, t.longitude]));
      map.fitBounds(b, { padding: [40, 40] });
      picker.fitBounds(b, { padding: [30, 30] });
      fitted = true;
    }
    document.getElementById('trapTable').innerHTML = traps.map((t) => `
      <tr class="cursor-pointer hover:bg-emerald-50 ${t.id === selectedId ? 'bg-emerald-50' : ''}" data-trap="${t.id}">
        <td class="px-4 py-2.5"><div class="font-bold">${esc(t.name)}</div><div class="text-xs text-slate-500">${esc(t.location_label)}</div></td>
        <td class="px-2 py-2.5 text-xs whitespace-nowrap">${esc(t.trap_type_label)}<br><span class="text-slate-500">${esc(t.target_label)}</span></td>
        <td class="px-2 py-2.5"><div class="flex flex-col gap-1 items-start">${statusBadge(t)}${checkBadge(t)}</div></td>
        <td class="px-2 py-2.5 text-right text-xs whitespace-nowrap ${t.needs_check ? 'text-amber-700 font-bold' : ''}">${lastCheck(t)}</td>
        <td class="px-4 py-2.5 text-right font-bold">${t.capture_total} 頭</td>
      </tr>`).join('') || '<tr><td colspan="5" class="p-6 text-center text-slate-400">わなが登録されていません</td></tr>';
  }

  async function load() {
    const res = await api('api/traps.php');
    traps = res.traps;
    renderSummary(res.summary);
    render();
    if (selectedId) await select(selectedId, false);
  }

  async function select(id, pan = true) {
    selectedId = id;
    const { trap: t, logs } = await api(`api/traps.php?id=${id}`);
    render();
    if (pan) map.setView([t.latitude, t.longitude], Math.max(map.getZoom(), 14));
    const userOpts = users.map((u) => `<option value="${u.id}" ${u.role === 'ADMIN' ? 'selected' : ''}>${esc(u.name)}</option>`).join('');
    const resultOpts = Object.entries(M.trapResults).map(([k, r]) => `
      <label class="kg-choice"><input type="radio" name="result" value="${k}" class="sr-only" ${k === 'EMPTY' ? 'checked' : ''}>
        <span class="kg-choice-body text-xs font-bold" style="--c:${k === 'CAPTURED' ? '#dc2626' : '#059669'}">${esc(r.label)}</span></label>`).join('');
    const animalOpts = Object.entries(M.animals).map(([k, a]) => `<option value="${k}" ${k === t.target_animal ? 'selected' : ''}>${esc(a.label)}</option>`).join('');
    document.getElementById('trapPanel').innerHTML = `
      <div class="flex items-start justify-between gap-2">
        <div>
          <h2 class="font-extrabold text-lg text-slate-800">${esc(t.name)}</h2>
          <p class="text-xs text-slate-500">${esc(t.trap_type_label)}／対象：${esc(t.target_label)}／管理：${esc(t.manager_name || '-')}</p>
        </div>
        <div class="flex flex-col items-end gap-1">${statusBadge(t)}${checkBadge(t)}</div>
      </div>
      <dl class="grid grid-cols-2 gap-2 text-xs mt-3 bg-slate-50 rounded-lg p-3">
        <div><dt class="text-slate-500">設置日</dt><dd class="font-bold">${fmtDate(t.installed_at)}</dd></div>
        <div><dt class="text-slate-500">最終見回り</dt><dd class="font-bold ${t.needs_check ? 'text-amber-700' : ''}">${t.last_checked_at ? `${fmtDate(t.last_checked_at)}（${fmtRelative(t.last_checked_at)}）` : '未実施'}</dd></div>
        <div class="col-span-2"><dt class="text-slate-500">設置場所</dt><dd class="font-bold">${esc(t.location_label)}</dd></div>
      </dl>
      <form id="trapLogForm" class="mt-4 space-y-3 border-t pt-4" novalidate>
        <h3 class="font-bold text-slate-700 text-sm">見回り結果を記録</h3>
        <div class="grid grid-cols-4 gap-2">${resultOpts}</div>
        <div id="captureFields" class="hidden grid grid-cols-2 gap-2">
          <label class="block"><span class="kg-label">捕獲した獣種</span><select name="captured_animal" class="kg-input">${animalOpts}</select></label>
          <label class="block"><span class="kg-label">頭数</span><input type="number" name="captured_count" min="1" max="20" value="1" class="kg-input"></label>
        </div>
        <label class="block"><span class="kg-label">メモ</span><textarea name="note" rows="2" class="kg-input" placeholder="例）餌を補充。足跡あり。"></textarea></label>
        <div class="flex gap-2">
          <select name="user_id" class="kg-input flex-1">${userOpts}</select>
          <button type="submit" class="bg-emerald-700 hover:bg-emerald-600 text-white font-bold px-4 rounded-lg shadow whitespace-nowrap">記録する</button>
        </div>
        <div class="text-right">
          <button type="button" id="trapToggle" class="text-xs underline text-slate-500 hover:text-slate-800">${t.status === 'INACTIVE' ? 'わなを再稼働する' : 'わなを停止（撤去）する'}</button>
        </div>
      </form>
      <h3 class="font-bold text-slate-700 text-sm mt-4 mb-2">見回りログ（${logs.length}件）</h3>
      <ol class="relative border-l-2 border-emerald-200 ml-2 space-y-3 max-h-72 overflow-y-auto pr-1">
        ${logs.map((l) => `
          <li class="ml-4">
            <span class="absolute -left-[7px] w-3 h-3 rounded-full ${l.result === 'CAPTURED' ? 'bg-red-600' : 'bg-emerald-500'}"></span>
            <div class="text-xs text-slate-500">${fmtDate(l.checked_at)}・${esc(l.user_name || '匿名')}</div>
            <div class="text-sm font-bold ${l.result === 'CAPTURED' ? 'text-red-700' : 'text-slate-700'}">${esc(l.result_label)}${l.captured_label ? `：${esc(l.captured_label)} ${l.captured_count}頭` : ''}</div>
            ${l.note ? `<div class="text-sm text-slate-600">${esc(l.note)}</div>` : ''}
          </li>`).join('') || '<li class="ml-4 text-sm text-slate-400">まだ見回りログがありません</li>'}
      </ol>`;

    const f = document.getElementById('trapLogForm');
    const syncCapture = () => document.getElementById('captureFields').classList.toggle('hidden', f.result.value !== 'CAPTURED');
    f.querySelectorAll('[name=result]').forEach((r) => r.addEventListener('change', syncCapture));
    f.addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        const res = await api('api/traps.php', {
          method: 'POST',
          body: {
            action: 'log', trap_id: t.id, result: f.result.value, captured_animal: f.captured_animal.value,
            captured_count: f.captured_count.value, note: f.note.value, user_id: f.user_id.value,
          },
        });
        toast(`✅ ${esc(res.message)}`, f.result.value === 'CAPTURED' ? 'alert' : 'success');
        await load();
      } catch (err) {
        toast(esc([err.message, ...Object.values(err.details || {})].join(' ')), 'error');
      }
    });
    document.getElementById('trapToggle').addEventListener('click', async () => {
      try {
        const res = await api('api/traps.php', { method: 'POST', body: { action: 'set_status', id: t.id, status: t.status === 'INACTIVE' ? 'ACTIVE' : 'INACTIVE' } });
        toast(esc(res.message), 'info');
        await load();
      } catch (err) { toast(esc(err.message), 'error'); }
    });
  }

  document.getElementById('trapTable').addEventListener('click', (e) => {
    const row = e.target.closest('[data-trap]');
    if (row) select(Number(row.dataset.trap));
  });

  const form = document.getElementById('trapForm');
  const errorsBox = document.getElementById('trapErrors');
  picker.on('click', (e) => {
    form.latitude.value = e.latlng.lat.toFixed(6);
    form.longitude.value = e.latlng.lng.toFixed(6);
    if (pickMarker) pickMarker.setLatLng(e.latlng);
    else pickMarker = L.marker(e.latlng, { icon: L.divIcon({ className: '', html: '<div class="kg-pick-marker"></div>', iconSize: [22, 22], iconAnchor: [11, 11] }) }).addTo(picker);
  });
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    errorsBox.classList.add('hidden');
    try {
      const res = await api('api/traps.php', { method: 'POST', body: Object.fromEntries(new FormData(form).entries()) });
      toast(`✅ ${esc(res.message)}`);
      form.reset();
      if (pickMarker) { pickMarker.remove(); pickMarker = null; }
      selectedId = res.trap.id;
      await load();
    } catch (err) {
      const details = err.details ? Object.values(err.details) : [];
      errorsBox.innerHTML = `<p class="font-bold">${esc(err.message)}</p>${details.map((d) => `<p>${esc(d)}</p>`).join('')}`;
      errorsBox.classList.remove('hidden');
    }
  });

  load().then(() => {
    const first = traps.find((t) => t.status === 'CAPTURED') || traps[0];
    if (first && !selectedId) select(first.id, false);
  }).catch((err) => toast(esc(err.message), 'error'));
})();
