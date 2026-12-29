/* Frontend controller for Chatbot Trợ lý Đầu tư Giảm Rủi ro Tài chính */
(function () {
  const QUICK_PROMPTS = {
    vn100: [
      { label: 'Khám SSI, VCI, MBB', text: 'Tôi đang cầm SSI, VCI, MBB thì có rủi ro trùng lặp không?' },
      { label: 'Chia 50 triệu', text: 'Tôi có 50 triệu, gợi ý chia vốn vào 5 mã ít tương quan nhất' },
      { label: 'Khác nhịp MBB', text: 'Tìm các mã đi khác nhịp với MBB để giảm rủi ro' },
      { label: 'Test 2025–2026', text: 'So sánh danh mục SSI, VCI, MBB với Medoid Inv-Vol giai đoạn 2025-2026' },
    ],
    sp100: [
      { label: 'Check AAPL, MSFT, NVDA', text: 'Kiểm tra rủi ro trùng cụm cho AAPL, MSFT, NVDA' },
      { label: 'Chia 10,000 USD', text: 'Tôi có 10000 USD, gợi ý chia vốn vào 5 mã ít tương quan nhất' },
      { label: 'Khác nhịp AAPL', text: 'Tìm mã ít tương quan nhất với AAPL' },
      { label: 'Test 2025–2026', text: 'So sánh hiệu suất AAPL, MSFT, NVDA với Medoid Inv-Vol giai đoạn 2025-2026' },
    ],
  };

  const state = {
    market: 'vn100',
    meta: null,
    history: [],
    loading: false,
    charts: [],
    clusterView: null,
  };

  const els = {
    mainStage: document.getElementById('main-stage'),
    aiOrb: document.getElementById('ai-orb'),
    statusDot: document.getElementById('status-dot'),
    statusText: document.getElementById('status-text'),
    resetBtn: document.getElementById('reset-btn'),
    heroIntro: document.getElementById('hero-intro'),
    heroChips: document.getElementById('hero-chips'),
    activeChips: document.getElementById('active-chips'),
    messagesWrap: document.getElementById('messages-wrap'),
    messagesList: document.getElementById('messages-list'),
    chatForm: document.getElementById('chat-form'),
    chatInput: document.getElementById('chat-input'),
    sendBtn: document.getElementById('send-btn'),
    stage3d: document.getElementById('stage-3d'),
    stage3dTitle: document.getElementById('stage-3d-title'),
    stage3dMeta: document.getElementById('stage-3d-meta'),
    legendExtra: document.getElementById('legend-extra'),
    legendSafe: document.getElementById('legend-safe'),
    btnModeAll: document.getElementById('btn-mode-all'),
    btnModeFocus: document.getElementById('btn-mode-focus'),
    toggle3dMobile: document.getElementById('toggle-3d-mobile'),
    close3dMobile: document.getElementById('close-3d-mobile'),
    canvasHost: document.getElementById('cluster-canvas-host'),
    tooltip: document.getElementById('cluster-tooltip'),
  };

  const getColor = (clusterId) =>
    window.ClusterStage3D
      ? window.ClusterStage3D.getClusterColor(clusterId)
      : '#4f46e5';

  function escapeHtml(str) {
    return String(str ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function renderMarkdownLight(text) {
    const safe = escapeHtml(text);
    const lines = safe.split(/\r?\n/);
    let html = '';
    let inList = false;

    const inlineFmt = (line) =>
      line
        .replace(/`([^`]+)`/g, '<code class="px-1.5 py-0.5 rounded bg-slate-100 text-indigo-700 text-[12px] font-medium">$1</code>')
        .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.+?)\*/g, '<em>$1</em>');

    for (const raw of lines) {
      const line = raw.trim();
      if (!line) {
        if (inList) {
          html += '</ul>';
          inList = false;
        }
        continue;
      }
      if (/^[-•]\s+/.test(line)) {
        if (!inList) {
          html += '<ul>';
          inList = true;
        }
        html += `<li>${inlineFmt(line.replace(/^[-•]\s+/, ''))}</li>`;
      } else {
        if (inList) {
          html += '</ul>';
          inList = false;
        }
        html += `<p>${inlineFmt(line)}</p>`;
      }
    }
    if (inList) html += '</ul>';
    return html || `<p>${safe}</p>`;
  }

  function formatMoney(value, currency) {
    const num = Math.round(Number(value) || 0);
    if (currency === 'USD') return `$${num.toLocaleString('en-US')}`;
    return `${num.toLocaleString('vi-VN')} đ`;
  }

  function attachSoftTilt(cardEl) {
    cardEl.addEventListener('mousemove', (e) => {
      const r = cardEl.getBoundingClientRect();
      const px = (e.clientX - r.left) / r.width - 0.5;
      const py = (e.clientY - r.top) / r.height - 0.5;
      cardEl.style.transform = `perspective(900px) rotateX(${(-py * 3).toFixed(2)}deg) rotateY(${(px * 3).toFixed(2)}deg)`;
    });
    cardEl.addEventListener('mouseleave', () => {
      cardEl.style.transform = '';
    });
  }

  function setViewState(isActive) {
    if (isActive) {
      els.mainStage.classList.remove('is-empty');
      els.mainStage.classList.add('is-active');
      els.heroIntro.classList.add('hidden');
      els.heroChips.classList.add('hidden');
      els.activeChips.classList.remove('hidden');
      els.messagesWrap.classList.remove('hidden');
      els.resetBtn.classList.remove('hidden');
    } else {
      els.mainStage.classList.remove('is-active');
      els.mainStage.classList.add('is-empty');
      els.heroIntro.classList.remove('hidden');
      els.heroChips.classList.remove('hidden');
      els.activeChips.classList.add('hidden');
      els.messagesWrap.classList.add('hidden');
      els.resetBtn.classList.add('hidden');
      els.stage3d.classList.remove('mobile-open');
    }
  }

  function renderQuickPrompts() {
    const items = QUICK_PROMPTS[state.market] || QUICK_PROMPTS.vn100;
    const makeBtn = (item) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'prompt-chip';
      btn.textContent = item.label;
      btn.addEventListener('click', () => sendMessage(item.text));
      return btn;
    };

    els.heroChips.innerHTML = '';
    els.activeChips.innerHTML = '';
    items.forEach((it) => {
      els.heroChips.appendChild(makeBtn(it));
      els.activeChips.appendChild(makeBtn(it));
    });
  }

  async function loadHealth() {
    try {
      const res = await fetch('/api/health');
      const data = await res.json();
      if (data.llmConfigured) {
        els.statusDot.classList.add('online');
        els.statusText.textContent = data.model || 'VAI-1.3';
      } else {
        els.statusDot.classList.remove('online');
        els.statusText.textContent = 'Dự phòng';
      }
    } catch {
      els.statusDot.classList.remove('online');
      els.statusText.textContent = 'Offline';
    }
  }

  async function loadMarket(market) {
    state.market = market;
    document.querySelectorAll('.seg-btn').forEach((btn) => {
      const active = btn.dataset.market === market;
      btn.classList.toggle('active', active);
      btn.setAttribute('aria-selected', String(active));
    });

    renderQuickPrompts();
    els.stage3dTitle.textContent = `Mạng cụm 3D · ${market === 'sp100' ? 'S&P 100' : 'VN100'}`;
    els.legendExtra.classList.add('hidden');
    els.legendSafe.classList.add('hidden');

    try {
      const res = await fetch(`/api/meta?market=${encodeURIComponent(market)}`);
      const meta = await res.json();
      state.meta = meta;
      els.stage3dMeta.textContent = `${meta.symbolCount} mã · ${meta.clusters.length} cụm · ${meta.modelMeta.linkage}`;
      if (state.clusterView) {
        state.clusterView.setData(meta);
      }
    } catch (err) {
      els.stage3dMeta.textContent = 'Không tải được dữ liệu';
    }
  }

  function sync3DWithCard(card) {
    if (!state.clusterView || !card) return;
    els.legendExtra.classList.add('hidden');
    els.legendSafe.classList.add('hidden');

    if (card.type === 'portfolio_check') {
      const d = card.data;
      const primary = d.holdings.map((h) => h.symbol);
      const safe = d.suggestedAdditions.map((s) => s.symbol);
      const dangerEdges = [];
      d.duplicateClusters.forEach((dc) => {
        for (let i = 0; i < dc.symbols.length; i++) {
          for (let j = i + 1; j < dc.symbols.length; j++) {
            dangerEdges.push([dc.symbols[i], dc.symbols[j]]);
          }
        }
      });
      const safeEdges = [];
      if (primary[0]) {
        safe.forEach((s) => safeEdges.push([primary[0], s]));
      }
      state.clusterView.setHighlight({ primary, safe, dangerEdges, safeEdges });
      if (dangerEdges.length) els.legendExtra.classList.remove('hidden');
      if (safeEdges.length) els.legendSafe.classList.remove('hidden');
    } else if (card.type === 'portfolio_suggest') {
      const syms = card.data.allocations.map((a) => a.symbol);
      const safeEdges = [];
      for (let i = 0; i < syms.length; i++) {
        for (let j = i + 1; j < syms.length; j++) {
          safeEdges.push([syms[i], syms[j]]);
        }
      }
      state.clusterView.setHighlight({ primary: [], safe: syms, safeEdges });
      els.legendSafe.classList.remove('hidden');
    } else if (card.type === 'related_stocks') {
      const d = card.data;
      const tgt = d.target.symbol;
      const sim = d.mostSimilar.slice(0, 3).map((x) => x.symbol);
      const safe = d.leastCorrelated.slice(0, 3).map((x) => x.symbol);
      state.clusterView.setHighlight({
        primary: [tgt, ...sim],
        safe,
        simEdges: sim.map((s) => [tgt, s]),
        safeEdges: safe.map((s) => [tgt, s]),
      });
      els.legendSafe.classList.remove('hidden');
    } else if (card.type === 'backtest_compare') {
      const primary = card.data.holdings.map((h) => h.symbol);
      state.clusterView.setHighlight({ primary, safe: [] });
    }
  }

  function renderCheckCard(d) {
    const score = Number(d.diversificationScore) || 0;
    const riskCls = d.riskLevel === 'Thấp' ? 'risk-low' : d.riskLevel === 'Trung bình' ? 'risk-mid' : 'risk-high';
    const strokeColor = d.riskLevel === 'Thấp' ? '#10b981' : d.riskLevel === 'Trung bình' ? '#f59e0b' : '#ef4444';
    const circ = 2 * Math.PI * 36;
    const dashOffset = circ * (1 - score / 100);

    const card = document.createElement('div');
    card.className = 'result-card';
    card.innerHTML = `
      <div class="card-header">
        <span class="card-title">Điểm Đa dạng hóa</span>
        <span class="risk-badge ${riskCls}">Rủi ro ${escapeHtml(d.riskLevel)}</span>
      </div>
      <div class="flex flex-wrap items-center gap-5">
        <div class="relative w-[92px] h-[92px] flex items-center justify-center shrink-0">
          <svg width="92" height="92" viewBox="0 0 92 92" class="-rotate-90">
            <circle cx="46" cy="46" r="36" fill="none" stroke="#e2e8f0" stroke-width="9"></circle>
            <circle cx="46" cy="46" r="36" fill="none" stroke="${strokeColor}" stroke-width="9"
              stroke-linecap="round" stroke-dasharray="${circ.toFixed(1)}" stroke-dashoffset="${dashOffset.toFixed(1)}"></circle>
          </svg>
          <div class="absolute text-center">
            <div class="text-xl font-bold tabular-nums leading-none text-slate-900">${score}</div>
            <div class="text-[10px] text-slate-400">/100</div>
          </div>
        </div>
        <div class="grid grid-cols-2 gap-2.5 flex-1 min-w-[190px]">
          <div class="kpi-tile">
            <div class="kpi-label">Cụm nắm giữ</div>
            <div class="kpi-val">${d.distinctClusterCount}/${d.totalClusters}</div>
          </div>
          <div class="kpi-tile">
            <div class="kpi-label">ρ trung bình</div>
            <div class="kpi-val">${d.avgPairwiseCorr !== null ? d.avgPairwiseCorr.toFixed(2) : '—'}</div>
          </div>
        </div>
      </div>
      ${d.duplicateClusters.length ? `
        <div class="mt-3 flex flex-wrap items-center gap-1.5">
          <span class="text-[11px] font-semibold text-rose-600 mr-1">Trùng cụm:</span>
          ${d.duplicateClusters.map((dc) =>
            dc.symbols.map((s) => `<span class="ticker-chip is-danger">${escapeHtml(s)} · C${dc.clusterId}</span>`).join('')
          ).join('')}
        </div>
      ` : ''}
      ${d.suggestedAdditions.length ? `
        <div class="mt-2.5 flex flex-wrap items-center gap-1.5" data-suggest-row>
          <span class="text-[11px] font-semibold text-emerald-600 mr-1">Gợi ý thêm:</span>
        </div>
      ` : ''}
    `;

    const suggestRow = card.querySelector('[data-suggest-row]');
    if (suggestRow) {
      d.suggestedAdditions.forEach((s) => {
        const chip = document.createElement('button');
        chip.type = 'button';
        chip.className = 'ticker-chip is-safe';
        chip.textContent = `${s.symbol} · ρ=${s.avgCorrToPortfolio.toFixed(2)}`;
        chip.addEventListener('click', () =>
          sendMessage(`Tìm mã ít tương quan nhất với ${s.symbol}`),
        );
        suggestRow.appendChild(chip);
      });
    }

    attachSoftTilt(card);
    return card;
  }

  function renderSuggestCard(d) {
    const card = document.createElement('div');
    card.className = 'result-card';
    const stratLabel = d.strategy === 'inv_vol' ? 'Inv-Vol' : 'Equal-Weight';
    const chartId = `doughnut-${Date.now()}-${Math.floor(Math.random() * 999)}`;

    card.innerHTML = `
      <div class="card-header">
        <span class="card-title">Phân bổ đề xuất · ${stratLabel}</span>
        <span class="text-xs font-semibold tabular-nums text-indigo-600">${formatMoney(d.budget, d.currency)} · ρ=${d.avgPairwiseCorr.toFixed(2)}</span>
      </div>
      <div class="grid grid-cols-1 sm:grid-cols-[160px_1fr] gap-4 items-center">
        <div class="w-[155px] h-[155px] mx-auto relative">
          <canvas id="${chartId}"></canvas>
        </div>
        <div class="space-y-1.5">
          ${d.allocations.map((a) => `
            <div class="flex items-center justify-between gap-2 text-[12.5px] py-1 px-2 rounded-lg bg-slate-50/80">
              <div class="flex items-center gap-2 min-w-0">
                <span class="w-2.5 h-2.5 rounded-full shrink-0" style="background:${getColor(a.clusterId)}"></span>
                <strong class="text-slate-800">${escapeHtml(a.symbol)}</strong>
                <span class="text-[11px] text-slate-400 truncate">C${a.clusterId}</span>
              </div>
              <div class="flex items-center gap-3 tabular-nums shrink-0">
                <span class="font-semibold text-indigo-600">${(a.weight * 100).toFixed(1)}%</span>
                <span class="text-slate-500 text-[12px]">${formatMoney(a.amount, d.currency)}</span>
              </div>
            </div>
          `).join('')}
        </div>
      </div>
    `;

    attachSoftTilt(card);

    requestAnimationFrame(() => {
      const ctx = document.getElementById(chartId);
      if (ctx && window.Chart) {
        const chart = new Chart(ctx, {
          type: 'doughnut',
          data: {
            labels: d.allocations.map((a) => a.symbol),
            datasets: [
              {
                data: d.allocations.map((a) => Number((a.weight * 100).toFixed(1))),
                backgroundColor: d.allocations.map((a) => getColor(a.clusterId)),
                borderWidth: 2,
                borderColor: '#ffffff',
                hoverOffset: 5,
              },
            ],
          },
          options: {
            cutout: '64%',
            plugins: { legend: { display: false } },
          },
        });
        state.charts.push(chart);
      }
    });

    return card;
  }

  function renderRelatedCard(d) {
    const card = document.createElement('div');
    card.className = 'result-card';
    const mkRows = (items, barColor) =>
      items
        .map(
          (x) => `
          <div class="flex items-center justify-between gap-2 text-[12px]">
            <div class="flex items-center gap-1.5 min-w-0">
              <span class="w-2 h-2 rounded-full shrink-0" style="background:${getColor(x.clusterId)}"></span>
              <strong class="text-slate-800">${escapeHtml(x.symbol)}</strong>
              <span class="text-[10.5px] text-slate-400">C${x.clusterId}</span>
            </div>
            <div class="flex items-center gap-2 shrink-0">
              <div class="w-16 h-1.5 rounded-full bg-slate-100 overflow-hidden">
                <div class="h-full rounded-full" style="width:${Math.max(8, Math.min(100, Math.round(Math.max(0, x.corr) * 100)))}%;background:${barColor}"></div>
              </div>
              <span class="tabular-nums font-semibold text-slate-600 w-9 text-right">${x.corr.toFixed(2)}</span>
            </div>
          </div>`,
        )
        .join('');

    card.innerHTML = `
      <div class="card-header">
        <span class="card-title">Soi tương quan · ${escapeHtml(d.target.symbol)}</span>
        <span class="text-[11.5px] text-slate-500">Cụm ${d.target.clusterId} · ${escapeHtml(d.target.sector)}</span>
      </div>
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div class="p-3 rounded-2xl bg-indigo-50/45 border border-indigo-100/70 space-y-2">
          <div class="text-[11px] font-bold text-indigo-600 uppercase">Cùng nhịp (ρ cao)</div>
          ${mkRows(d.mostSimilar, '#4f46e5')}
        </div>
        <div class="p-3 rounded-2xl bg-emerald-50/45 border border-emerald-100/70 space-y-2">
          <div class="text-[11px] font-bold text-emerald-600 uppercase">Khác nhịp (Phòng thủ)</div>
          ${mkRows(d.leastCorrelated, '#10b981')}
        </div>
      </div>
    `;

    attachSoftTilt(card);
    return card;
  }

  function renderBacktestCard(d) {
    const card = document.createElement('div');
    card.className = 'result-card';
    const chartId = `line-${Date.now()}-${Math.floor(Math.random() * 999)}`;
    const u = d.metrics.user;
    const m = d.metrics.medoidInvVol;
    const mk = d.metrics.marketEqualWeight;
    const fmtPct = (v) => `${v > 0 ? '+' : ''}${v.toFixed(2)}%`;

    card.innerHTML = `
      <div class="card-header">
        <span class="card-title">Kiểm thử Out-of-Sample</span>
        <span class="text-[11px] text-slate-500 tabular-nums">${escapeHtml(d.testPeriod)}</span>
      </div>
      <div class="grid grid-cols-3 gap-2 mb-3">
        <div class="kpi-tile">
          <div class="kpi-label">Danh mục của bạn</div>
          <div class="kpi-val text-[15px]" style="color:#4f46e5">${fmtPct(u.cumulativeReturnPct)}</div>
          <div class="text-[10.5px] text-slate-400 tabular-nums">SR ${u.sharpeRatio} · MDD ${u.maxDrawdownPct}%</div>
        </div>
        <div class="kpi-tile">
          <div class="kpi-label">Medoid Inv-Vol</div>
          <div class="kpi-val text-[15px]" style="color:#10b981">${fmtPct(m.cumulativeReturnPct)}</div>
          <div class="text-[10.5px] text-slate-400 tabular-nums">SR ${m.sharpeRatio} · MDD ${m.maxDrawdownPct}%</div>
        </div>
        <div class="kpi-tile">
          <div class="kpi-label">Thị trường EW</div>
          <div class="kpi-val text-[15px]" style="color:#64748b">${fmtPct(mk.cumulativeReturnPct)}</div>
          <div class="text-[10.5px] text-slate-400 tabular-nums">SR ${mk.sharpeRatio} · MDD ${mk.maxDrawdownPct}%</div>
        </div>
      </div>
      <div class="h-[190px] w-full">
        <canvas id="${chartId}"></canvas>
      </div>
    `;

    attachSoftTilt(card);

    requestAnimationFrame(() => {
      const ctx = document.getElementById(chartId);
      if (ctx && window.Chart) {
        // Downsample points slightly for crisp fast rendering
        const step = d.dates.length > 160 ? Math.ceil(d.dates.length / 120) : 1;
        const labels = [];
        const userPts = [];
        const medPts = [];
        const mktPts = [];
        for (let i = 0; i < d.dates.length; i += step) {
          labels.push(d.dates[i].slice(2, 7));
          userPts.push(d.userCurve[i]);
          medPts.push(d.medoidInvVolCurve[i]);
          mktPts.push(d.marketEqualWeightCurve[i]);
        }

        const chart = new Chart(ctx, {
          type: 'line',
          data: {
            labels,
            datasets: [
              {
                label: 'Medoid Inv-Vol',
                data: medPts,
                borderColor: '#10b981',
                backgroundColor: 'rgba(16, 185, 129, 0.08)',
                borderWidth: 2.2,
                pointRadius: 0,
                fill: true,
                tension: 0.25,
              },
              {
                label: 'Bạn',
                data: userPts,
                borderColor: '#4f46e5',
                borderWidth: 2.2,
                pointRadius: 0,
                tension: 0.25,
              },
              {
                label: 'Thị trường',
                data: mktPts,
                borderColor: '#94a3b8',
                borderDash: [4, 4],
                borderWidth: 1.6,
                pointRadius: 0,
                tension: 0.25,
              },
            ],
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: { mode: 'index', intersect: false },
            plugins: {
              legend: {
                position: 'bottom',
                labels: { boxWidth: 10, font: { size: 11, family: 'Be Vietnam Pro' } },
              },
            },
            scales: {
              x: { grid: { display: false }, ticks: { maxTicksLimit: 6, font: { size: 10 } } },
              y: { grid: { color: 'rgba(148,163,184,0.16)' }, ticks: { font: { size: 10 } } },
            },
          },
        });
        state.charts.push(chart);
      }
    });

    return card;
  }

  function renderCard(card) {
    switch (card.type) {
      case 'portfolio_check':
        return renderCheckCard(card.data);
      case 'portfolio_suggest':
        return renderSuggestCard(card.data);
      case 'related_stocks':
        return renderRelatedCard(card.data);
      case 'backtest_compare':
        return renderBacktestCard(card.data);
      default:
        return null;
    }
  }

  function appendUserMessage(text) {
    const row = document.createElement('div');
    row.className = 'msg-row user';
    row.innerHTML = `<div class="bubble-user">${escapeHtml(text)}</div>`;
    els.messagesList.appendChild(row);
    els.messagesWrap.scrollTop = els.messagesWrap.scrollHeight;
  }

  function appendTyping() {
    const row = document.createElement('div');
    row.className = 'msg-row assistant';
    row.innerHTML = `<div class="typing-dots"><span></span><span></span><span></span></div>`;
    els.messagesList.appendChild(row);
    els.messagesWrap.scrollTop = els.messagesWrap.scrollHeight;
    return row;
  }

  function appendBotMessage(resp) {
    const row = document.createElement('div');
    row.className = 'msg-row assistant';

    const bubble = document.createElement('div');
    bubble.className = 'bubble-bot';
    bubble.innerHTML = renderMarkdownLight(resp.reply);
    row.appendChild(bubble);

    if (Array.isArray(resp.cards) && resp.cards.length > 0) {
      resp.cards.forEach((card) => {
        const cardEl = renderCard(card);
        if (cardEl) row.appendChild(cardEl);
      });
      sync3DWithCard(resp.cards[0]);
    }

    const badge = document.createElement('div');
    badge.className = 'bot-meta';
    badge.textContent = resp.usedLlm ? `● ${resp.model}` : '○ Chế độ dự phòng';
    row.appendChild(badge);

    els.messagesList.appendChild(row);
    els.messagesWrap.scrollTop = els.messagesWrap.scrollHeight;
  }

  async function sendMessage(rawText) {
    const text = String(rawText || '').trim();
    if (!text || state.loading) return;

    setViewState(true);
    els.chatInput.value = '';
    appendUserMessage(text);

    state.loading = true;
    els.sendBtn.disabled = true;
    els.aiOrb.classList.add('is-thinking');
    const typingRow = appendTyping();

    try {
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          market: state.market,
          message: text,
          history: state.history.slice(-6),
        }),
      });
      const data = await res.json();
      typingRow.remove();

      if (!res.ok) {
        appendBotMessage({
          reply: data.error || 'Đã xảy ra lỗi khi xử lý yêu cầu.',
          usedLlm: false,
          cards: [],
        });
      } else {
        state.history.push({ role: 'user', content: text });
        state.history.push({ role: 'assistant', content: data.reply });
        appendBotMessage(data);
      }
    } catch {
      typingRow.remove();
      appendBotMessage({
        reply: 'Không thể kết nối tới máy chủ. Vui lòng thử lại.',
        usedLlm: false,
        cards: [],
      });
    } finally {
      state.loading = false;
      els.sendBtn.disabled = false;
      els.aiOrb.classList.remove('is-thinking');
    }
  }

  function resetChat() {
    state.history = [];
    state.charts.forEach((c) => c.destroy());
    state.charts = [];
    els.messagesList.innerHTML = '';
    els.legendExtra.classList.add('hidden');
    els.legendSafe.classList.add('hidden');
    if (state.clusterView) state.clusterView.clearHighlight();
    setViewState(false);
  }

  // Event bindings
  document.querySelectorAll('.seg-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      const m = btn.dataset.market;
      if (m && m !== state.market) {
        resetChat();
        loadMarket(m);
      }
    });
  });

  els.chatForm.addEventListener('submit', (e) => {
    e.preventDefault();
    sendMessage(els.chatInput.value);
  });

  els.resetBtn.addEventListener('click', resetChat);

  els.btnModeAll.addEventListener('click', () => {
    els.btnModeAll.classList.add('active');
    els.btnModeFocus.classList.remove('active');
    if (state.clusterView) state.clusterView.setMode('all');
  });

  els.btnModeFocus.addEventListener('click', () => {
    els.btnModeFocus.classList.add('active');
    els.btnModeAll.classList.remove('active');
    if (state.clusterView) state.clusterView.setMode('focus');
  });

  els.toggle3dMobile.addEventListener('click', () => {
    els.stage3d.classList.toggle('mobile-open');
  });

  els.close3dMobile.addEventListener('click', () => {
    els.stage3d.classList.remove('mobile-open');
  });

  // Boot
  if (window.ClusterStage3D) {
    state.clusterView = new window.ClusterStage3D(els.canvasHost, els.tooltip);
  }
  loadHealth();
  loadMarket('vn100');
})();
