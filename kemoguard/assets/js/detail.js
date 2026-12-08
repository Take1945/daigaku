/* 目撃詳細：ミニ地図・対応ステータス更新・タイムライン */
(function () {
  'use strict';
  const { M, esc, api, fmtDate, fmtRelative, markerIcon, createMap, drawZones, toast, statusBadge } = window.KG;
  const { sighting, zones } = window.KG_DETAIL;
  const ORDER = ['UNVERIFIED', 'VERIFYING', 'RESOLVED'];
  const DOT = { UNVERIFIED: '#64748b', VERIFYING: '#7c3aed', RESOLVED: '#16a34a' };

  document.querySelectorAll('[data-datetime]').forEach((el) => {
    el.textContent = `${fmtDate(el.dataset.datetime)}（${fmtRelative(el.dataset.datetime)}）`;
  });

  const map = createMap('detailMap', { zoom: 15, scrollWheelZoom: false });
  drawZones(map, zones);
  L.marker([sighting.latitude, sighting.longitude], { icon: markerIcon(sighting) }).addTo(map);
  map.setView([sighting.latitude, sighting.longitude], 15);

  let currentStatus = sighting.status;
  const form = document.getElementById('statusForm');
  const errorsBox = document.getElementById('statusErrors');

  function renderStepper() {
    const idx = ORDER.indexOf(currentStatus);
    document.querySelectorAll('#statusStepper [data-step]').forEach((li, i) => {
      const dot = li.querySelector('.kg-step-dot');
      const line = li.querySelector('.kg-step-line');
      const done = i <= idx;
      dot.style.background = done ? DOT[ORDER[idx]] : '#fff';
      dot.style.borderColor = done ? DOT[ORDER[idx]] : '#cbd5e1';
      dot.style.color = done ? '#fff' : '#94a3b8';
      dot.innerHTML = i < idx ? '✓' : String(i + 1);
      if (line) line.style.background = i < idx ? DOT[ORDER[idx]] : '#e2e8f0';
    });
    const badge = document.getElementById('statusBadge');
    badge.className = `kg-badge kg-status-${currentStatus}`;
    badge.textContent = M.statuses[currentStatus].label;
    const next = ORDER[Math.min(idx + 1, ORDER.length - 1)];
    form.querySelector(`input[name="next_status"][value="${next}"]`).checked = true;
  }

  function renderTimeline(updates) {
    const items = [
      {
        icon: '📝', color: '#0ea5e9', at: sighting.created_at,
        title: `目撃情報が投稿されました（${esc(sighting.user_name || '匿名')}）`,
        body: `${esc(M.animals[sighting.animal_type].label)} ${sighting.head_count}頭 ／ 危険度 ${esc(M.risks[sighting.risk_level].label)}`,
      },
      ...updates.map((u) => ({
        icon: u.next_status === 'RESOLVED' ? '✅' : u.next_status === 'VERIFYING' ? '🔎' : '↩️',
        color: DOT[u.next_status] || '#64748b',
        at: u.created_at,
        title: `${statusBadge(u.prev_status)} → ${statusBadge(u.next_status)} <span class="text-slate-500 text-xs ml-1">${esc(u.user_name || '不明')}</span>`,
        body: esc(u.note),
      })),
    ];
    document.getElementById('timeline').innerHTML = items.map((it) => `
      <li class="relative pl-8">
        <span class="absolute -left-[17px] top-0 flex items-center justify-center w-8 h-8 rounded-full ring-4 ring-white text-sm" style="background:${it.color}22;border:2px solid ${it.color}">${it.icon}</span>
        <time class="block text-xs text-slate-400 mb-1">${fmtDate(it.at)}（${fmtRelative(it.at)}）</time>
        <div class="text-sm font-bold text-slate-800 flex flex-wrap items-center gap-1">${it.title}</div>
        <p class="text-sm text-slate-600 mt-1 bg-slate-50 rounded-lg px-3 py-2 inline-block">${it.body}</p>
      </li>`).reverse().join('');
  }

  document.querySelectorAll('[data-note-chip]').forEach((b) => b.addEventListener('click', () => {
    const v = form.note.value.trim();
    form.note.value = v ? `${v}・${b.dataset.noteChip}` : b.dataset.noteChip;
    form.note.focus();
  }));

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    errorsBox.classList.add('hidden');
    const body = Object.fromEntries(new FormData(form).entries());
    const btn = form.querySelector('button[type="submit"]');
    btn.disabled = true;
    try {
      const res = await api('api/update_status.php', { method: 'POST', body });
      currentStatus = res.status;
      renderStepper();
      renderTimeline(res.updates);
      form.note.value = '';
      toast(`✅ ${esc(res.message)}`, 'success');
      window.KG.refreshAlerts();
    } catch (err) {
      const details = err.details ? Object.values(err.details) : [];
      errorsBox.innerHTML = `<p class="font-bold">${esc(err.message)}</p>${details.map((d) => `<p>${esc(d)}</p>`).join('')}`;
      errorsBox.classList.remove('hidden');
    } finally {
      btn.disabled = false;
    }
  });

  renderStepper();
  api(`api/update_status.php?sighting_id=${sighting.id}`)
    .then((d) => renderTimeline(d.updates))
    .catch((err) => toast(esc(err.message), 'error'));
})();
