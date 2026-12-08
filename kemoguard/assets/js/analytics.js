/* 出没傾向分析（Chart.js）・監視エリア管理 */
(function () {
  'use strict';
  const { M, esc, api, createMap, drawZones, toast } = window.KG;
  const animalKeys = Object.keys(M.animals);
  const animalLabels = animalKeys.map((k) => M.animals[k].label);
  const animalColors = animalKeys.map((k) => M.animals[k].color);

  Chart.defaults.font.family = '"Noto Sans JP", "Hiragino Kaku Gothic ProN", Meiryo, sans-serif';

  /* ---------------- 統計グラフ ---------------- */
  async function loadCharts() {
    const st = await api('api/stats.php');
    const s = st.summary;
    const cards = [
      ['総目撃件数', s.total, 'border-emerald-600'],
      ['クマの目撃', st.by_animal.BEAR, 'border-red-600'],
      ['高危険度', s.high, 'border-orange-500'],
      ['対応済み率', s.total ? `${Math.round((s.resolved / s.total) * 100)}%` : '-', 'border-sky-500'],
    ];
    document.getElementById('analyticsSummary').innerHTML = cards.map(([label, v, c]) => `
      <div class="bg-white rounded-xl shadow-sm p-4 border-l-4 ${c}">
        <div class="text-xs text-slate-500 font-bold">${label}</div>
        <div class="text-2xl font-extrabold mt-1">${v}</div>
      </div>`).join('');

    const animalCounts = animalKeys.map((k) => st.by_animal[k]);
    new Chart(document.getElementById('chartAnimalBar'), {
      type: 'bar',
      data: { labels: animalLabels, datasets: [{ label: '目撃件数', data: animalCounts, backgroundColor: animalColors, borderRadius: 6 }] },
      options: { maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true, ticks: { precision: 0 } } } },
    });
    new Chart(document.getElementById('chartAnimalPie'), {
      type: 'doughnut',
      data: { labels: animalLabels, datasets: [{ data: animalCounts, backgroundColor: animalColors, borderWidth: 2 }] },
      options: { maintainAspectRatio: false, plugins: { legend: { position: 'right' } } },
    });

    const bandKeys = Object.keys(M.timeBands);
    new Chart(document.getElementById('chartTimeBand'), {
      type: 'bar',
      data: {
        labels: bandKeys.map((b) => M.timeBands[b]),
        datasets: animalKeys.map((k, i) => ({
          label: animalLabels[i],
          data: bandKeys.map((b) => st.by_time_band[b][k]),
          backgroundColor: animalColors[i],
          borderRadius: 4,
        })),
      },
      options: {
        maintainAspectRatio: false,
        scales: { x: { stacked: true }, y: { stacked: true, beginAtZero: true, ticks: { precision: 0 } } },
      },
    });

    const days = Object.keys(st.daily);
    new Chart(document.getElementById('chartDaily'), {
      type: 'line',
      data: {
        labels: days.map((d) => d.slice(5).replace('-', '/')),
        datasets: [
          {
            label: '合計',
            data: days.map((d) => Object.values(st.daily[d]).reduce((a, b) => a + b, 0)),
            borderColor: '#047857', backgroundColor: '#04785722', fill: true, tension: 0.3,
          },
          ...animalKeys.map((k, i) => ({
            label: animalLabels[i],
            data: days.map((d) => st.daily[d][k]),
            borderColor: animalColors[i], backgroundColor: animalColors[i], borderDash: [4, 4], tension: 0.3, pointRadius: 2,
          })),
        ],
      },
      options: { maintainAspectRatio: false, scales: { y: { beginAtZero: true, ticks: { precision: 0 } } } },
    });
  }

  /* ---------------- 監視エリア管理 ---------------- */
  const zoneMap = createMap('zoneMap', { zoom: 12, scrollWheelZoom: false });
  const zoneLayer = L.layerGroup().addTo(zoneMap);
  const picker = createMap('zonePickerMap', { zoom: 12 });
  const pickerZones = L.layerGroup().addTo(picker);
  const form = document.getElementById('zoneForm');
  const errorsBox = document.getElementById('zoneErrors');
  let preview = null;
  let zonesFitted = false;

  function renderZones(zones) {
    document.getElementById('zoneTable').innerHTML = zones.map((z) => {
      const t = M.zoneTypes[z.zone_type];
      return `
      <tr class="${z.alert_enabled ? '' : 'bg-slate-50 text-slate-400'}">
        <td class="px-4 py-3 font-bold">${esc(z.name)}</td>
        <td class="px-2 py-3"><span class="kg-badge" style="background:${t.color}1a;color:${t.color};border:1px solid ${t.color}55">${esc(t.label)}</span></td>
        <td class="px-2 py-3 text-right whitespace-nowrap">${Math.round(z.radius_meters).toLocaleString()} m</td>
        <td class="px-2 py-3 text-right whitespace-nowrap"><span class="font-bold ${z.recent_count ? 'text-red-600' : ''}">${z.recent_count}</span> ／ ${z.sighting_count} 件</td>
        <td class="px-2 py-3 text-center">
          <button type="button" class="kg-switch ${z.alert_enabled ? 'is-on' : ''}" data-toggle-zone="${z.id}" data-enabled="${z.alert_enabled ? 1 : 0}" aria-label="アラート切り替え"></button>
          <div class="text-[10px] mt-0.5">${z.alert_enabled ? '有効' : '無効'}</div>
        </td>
        <td class="px-2 py-3 text-right"><button type="button" class="text-xs text-slate-400 hover:text-red-600" data-delete-zone="${z.id}" data-name="${esc(z.name)}">削除</button></td>
      </tr>`;
    }).join('') || '<tr><td colspan="6" class="p-6 text-center text-slate-400">監視エリアがありません</td></tr>';
    drawZones(zoneMap, zones, zoneLayer);
    drawZones(picker, zones, pickerZones);
    if (!zonesFitted && zones.length) {
      const bounds = L.latLngBounds(zones.map((z) => L.latLng(z.center_lat, z.center_lng).toBounds(z.radius_meters * 2)));
      zoneMap.fitBounds(bounds, { padding: [20, 20] });
      picker.fitBounds(bounds, { padding: [10, 10] });
      zonesFitted = true;
    }
  }

  async function loadZones() {
    renderZones((await api('api/zones.php')).zones);
  }

  function updatePreview() {
    const lat = parseFloat(form.center_lat.value);
    const lng = parseFloat(form.center_lng.value);
    const r = Number(form.radius_meters.value);
    document.getElementById('radiusLabel').textContent = r.toLocaleString();
    if (Number.isNaN(lat) || Number.isNaN(lng)) return;
    const color = M.zoneTypes[form.zone_type.value].color;
    if (preview) preview.setLatLng([lat, lng]).setRadius(r).setStyle({ color, fillColor: color });
    else preview = L.circle([lat, lng], { radius: r, color, fillColor: color, fillOpacity: 0.25, weight: 3, dashArray: '4 4' }).addTo(picker);
  }

  picker.on('click', (e) => {
    form.center_lat.value = e.latlng.lat.toFixed(6);
    form.center_lng.value = e.latlng.lng.toFixed(6);
    updatePreview();
  });
  form.radius_meters.addEventListener('input', updatePreview);
  form.zone_type.addEventListener('change', updatePreview);

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    errorsBox.classList.add('hidden');
    const body = {
      name: form.name.value,
      zone_type: form.zone_type.value,
      center_lat: form.center_lat.value,
      center_lng: form.center_lng.value,
      radius_meters: form.radius_meters.value,
      alert_enabled: form.alert_enabled.checked,
    };
    try {
      const res = await api('api/zones.php', { method: 'POST', body });
      renderZones(res.zones);
      toast(`✅ ${esc(res.message)}`, 'success');
      form.reset();
      document.getElementById('radiusLabel').textContent = '500';
      if (preview) { preview.remove(); preview = null; }
    } catch (err) {
      const details = err.details ? Object.values(err.details) : [];
      errorsBox.innerHTML = `<p class="font-bold">${esc(err.message)}</p>${details.map((d) => `<p>${esc(d)}</p>`).join('')}`;
      errorsBox.classList.remove('hidden');
    }
  });

  document.getElementById('zoneTable').addEventListener('click', async (e) => {
    const t = e.target.closest('[data-toggle-zone]');
    if (t) {
      const enabled = t.dataset.enabled !== '1';
      try {
        const res = await api('api/zones.php', { method: 'POST', body: { action: 'toggle', id: Number(t.dataset.toggleZone), alert_enabled: enabled } });
        renderZones(res.zones);
        toast(esc(res.message), 'info');
      } catch (err) { toast(esc(err.message), 'error'); }
      return;
    }
    const d = e.target.closest('[data-delete-zone]');
    if (d && confirm(`監視エリア「${d.dataset.name}」を削除しますか？`)) {
      try {
        const res = await api('api/zones.php', { method: 'POST', body: { action: 'delete', id: Number(d.dataset.deleteZone) } });
        renderZones(res.zones);
        toast(esc(res.message), 'info');
      } catch (err) { toast(esc(err.message), 'error'); }
    }
  });

  loadCharts().catch((err) => toast(esc(err.message), 'error'));
  loadZones().catch((err) => toast(esc(err.message), 'error'));
})();
