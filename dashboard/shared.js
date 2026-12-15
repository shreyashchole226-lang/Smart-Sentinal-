/* ═══════════════════════════════════════════════════════════════════
   SmartGrid Sentinel — Shared JavaScript Utilities + Feature Logos
   ═══════════════════════════════════════════════════════════════════ */

const API = window.location.origin + "/api";
const REFRESH_INTERVAL = 30; // seconds

const BAND_COLOR = {
  Normal:     "var(--green)",
  Suspicious: "var(--yellow)",
  "High Risk":"var(--orange)",
  Critical:   "var(--red)"
};

const BC = b => (b || "Normal").replace(" ", "-");

/* ─── Architectural Vector Brand & Feature Logos (Evening/Stormy/Cloud/Sunset) ─── */
const FEATURE_LOGOS = {
  brand: `<img src="brand-logo.png" alt="SmartGrid Sentinel Logo" style="width:100%;height:100%;object-fit:cover;display:block;border-radius:inherit;"/>`,

  command: `<svg viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg">
    <rect x="4" y="4" width="40" height="40" rx="9" fill="#192231" stroke="#494E6B" stroke-width="1.6"/>
    <rect x="11" y="11" width="11" height="11" rx="2" fill="#8b92bc"/>
    <rect x="26" y="11" width="11" height="7" rx="2" fill="#98878F" fill-opacity="0.85"/>
    <rect x="26" y="22" width="11" height="15" rx="2" fill="#212b3e" stroke="#494E6B" stroke-width="1.4"/>
    <rect x="11" y="26" width="11" height="11" rx="2" fill="#985E6D"/>
  </svg>`,

  consumer: `<svg viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg">
    <rect x="4" y="4" width="40" height="40" rx="9" fill="#192231" stroke="#494E6B" stroke-width="1.6"/>
    <circle cx="24" cy="24" r="13" stroke="#8b92bc" stroke-opacity="0.7" stroke-width="1.5"/>
    <circle cx="24" cy="24" r="7.5" stroke="#98878F" stroke-opacity="0.6" stroke-width="1.2" stroke-dasharray="3 2.5"/>
    <circle cx="24" cy="24" r="3.6" fill="#985E6D"/>
    <circle cx="33" cy="16" r="2.4" fill="#c98597"/>
    <circle cx="15" cy="31" r="2.2" fill="#8b92bc"/>
    <path d="M24 8V12M24 36V40M8 24H12M36 24H40" stroke="#98878F" stroke-width="1.4" stroke-linecap="round"/>
  </svg>`,

  tract: `<svg viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg">
    <rect x="4" y="4" width="40" height="40" rx="9" fill="#192231" stroke="#494E6B" stroke-width="1.6"/>
    <path d="M13 35L20.5 13H27.5L35 35" stroke="#98878F" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
    <path d="M11 20H37M14.5 28H33.5" stroke="#8b92bc" stroke-width="1.6" stroke-linecap="round"/>
    <path d="M24.5 15L20 24H24.5L22.5 33L29.5 22H24.5V15Z" fill="#985E6D" stroke="#f2eff3" stroke-width="0.6"/>
  </svg>`,

  satellite: `<svg viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg">
    <rect x="4" y="4" width="40" height="40" rx="9" fill="#192231" stroke="#494E6B" stroke-width="1.6"/>
    <path d="M15 33C15 23.6 22.6 16 32 16" stroke="#8b92bc" stroke-width="1.8" stroke-linecap="round"/>
    <path d="M20.5 33C20.5 26.6 25.6 21.5 32 21.5" stroke="#98878F" stroke-width="1.6" stroke-linecap="round"/>
    <rect x="27.5" y="11" width="9" height="5.5" rx="1.2" transform="rotate(45 27.5 11)" fill="#985E6D" stroke="#f2eff3" stroke-width="0.7"/>
    <circle cx="15" cy="33" r="3" fill="#c98597"/>
    <path d="M18 30L28 20" stroke="#98878F" stroke-width="1.4" stroke-linecap="round"/>
  </svg>`,

  evidence: `<svg viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg">
    <rect x="4" y="4" width="40" height="40" rx="9" fill="#192231" stroke="#494E6B" stroke-width="1.6"/>
    <path d="M24 10L36 15V24C36 31.5 30.8 37.2 24 39.5C17.2 37.2 12 31.5 12 24V15L24 10Z" fill="#212b3e" stroke="#8b92bc" stroke-width="1.5"/>
    <rect x="18" y="22.5" width="12" height="9.5" rx="2" fill="#192231" stroke="#985E6D" stroke-width="1.6"/>
    <path d="M20.5 22.5V19.5C20.5 17.6 22.1 16 24 16C25.9 16 27.5 17.6 27.5 19.5V22.5" stroke="#98878F" stroke-width="1.6" stroke-linecap="round"/>
    <circle cx="24" cy="27.2" r="1.5" fill="#c98597"/>
  </svg>`,

  simulate: `<svg viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg">
    <rect x="4" y="4" width="40" height="40" rx="9" fill="#192231" stroke="#494E6B" stroke-width="1.6"/>
    <path d="M19 12H29M21 12V19.5L13.5 32.5C12.6 34.1 13.8 36 15.6 36H32.4C34.2 36 35.4 34.1 34.5 32.5L27 19.5V12" stroke="#98878F" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
    <path d="M16.5 29C19 27.2 21.5 27.2 24 29C26.5 30.8 29 30.8 31.5 29" stroke="#985E6D" stroke-width="2" stroke-linecap="round"/>
    <circle cx="22.5" cy="23.5" r="1.5" fill="#c98597"/>
    <circle cx="27" cy="25" r="1.3" fill="#8b92bc"/>
  </svg>`,

  directory: `<svg viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg">
    <rect x="4" y="4" width="40" height="40" rx="9" fill="#192231" stroke="#494E6B" stroke-width="1.6"/>
    <circle cx="19" cy="18.5" r="4.5" fill="#8b92bc" stroke="#f2eff3" stroke-width="0.9"/>
    <path d="M11.5 32.5C11.5 28 14.8 25.2 19 25.2C23.2 25.2 26.5 28 26.5 32.5" stroke="#8b92bc" stroke-width="2" stroke-linecap="round"/>
    <rect x="28" y="14" width="9" height="19" rx="2" fill="#212b3e" stroke="#985E6D" stroke-width="1.4"/>
    <path d="M30.5 19H34.5M30.5 23.5H34.5M30.5 28H33" stroke="#c98597" stroke-width="1.4" stroke-linecap="round"/>
  </svg>`,

  rules: `<svg viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg">
    <rect x="4" y="4" width="40" height="40" rx="9" fill="#192231" stroke="#494E6B" stroke-width="1.6"/>
    <rect x="13" y="10" width="22" height="28" rx="3" fill="#212b3e" stroke="#8b92bc" stroke-width="1.5"/>
    <path d="M18 17.5H30M18 23.5H27M18 29.5H23.5" stroke="#98878F" stroke-width="1.7" stroke-linecap="round"/>
    <circle cx="31.5" cy="30.5" r="5.5" fill="#192231" stroke="#985E6D" stroke-width="1.6"/>
    <path d="M29.2 30.5L30.8 32.2L34 28.8" stroke="#c98597" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>
  </svg>`
};

function injectFeatureLogos() {
  document.querySelectorAll('[data-logo]').forEach(el => {
    const key = el.getAttribute('data-logo');
    if (FEATURE_LOGOS[key]) {
      el.innerHTML = FEATURE_LOGOS[key];
    }
  });
}

/* ─── Toast Notifications ────────────────────────────────────────── */
function showToast(message, type = 'info') {
  let container = document.getElementById('sgsToastContainer');
  if (!container) {
    container = document.createElement('div');
    container.id = 'sgsToastContainer';
    container.className = 'sgs-toast-container';
    document.body.appendChild(container);
  }
  const toast = document.createElement('div');
  toast.className = `sgs-toast sgs-toast-${type}`;
  toast.innerHTML = `<span>${message}</span>`;
  container.appendChild(toast);
  requestAnimationFrame(() => toast.classList.add('show'));
  setTimeout(() => {
    toast.classList.remove('show');
    setTimeout(() => toast.remove(), 260);
  }, 2600);
}

/* ─── Quick Jump Command Palette (Ctrl+K) ────────────────────────── */
const PALETTE_ITEMS = [
  { icon: '🏠', title: 'Home / Interactive Landing', sub: 'Overview, quick AI tester & live radar', href: 'landing.html' },
  { icon: '⚡', title: 'Command Center', sub: 'Grid KPIs, architecture & priority feed', href: 'index.html' },
  { icon: '🔍', title: 'Live Theft Risk Heatmap', sub: 'Consumer map, satellite view & AI scoring', href: 'consumer.html' },
  { icon: '📋', title: 'Consumers & Theft Notices', sub: 'Profiles, address, supply vs. consume & notices', href: 'consumers.html' },
  { icon: '🛰️', title: 'Satellite Analysis & VIIRS View', sub: 'Nighttime radiance map & mismatch scanner', href: 'satellite.html' },
  { icon: '🔌', title: 'Tract Theft Tracker', sub: 'Transmission energy balance & flow simulator', href: 'tract.html' },
  { icon: '🔒', title: 'Blockchain Evidence Ledger', sub: 'SHA-256 hash chain & integrity verifier', href: 'evidence.html' },
  { icon: '🧪', title: 'Simulation Lab + Groq AI', sub: '9-signal simulator & FIR report generator', href: 'simulate.html' },
  { icon: '📄', title: 'Terms & Electricity Parameters (PDF)', sub: 'Open anomaly thresholds & legal clauses PDF', href: '/api/terms/pdf', external: true },
  { icon: '📝', title: 'Terms & Electricity Parameters (Word)', sub: 'Download Word (.docx) specification file', href: '/api/terms/docx', external: true },
];

function initCommandPalette() {
  // Add compact Quick Jump trigger (Ctrl+K) to top-bar-right if present
  const topRight = document.querySelector('.top-bar-right');
  if (topRight && !document.getElementById('cmdPaletteBtn')) {
    const btn = document.createElement('button');
    btn.id = 'cmdPaletteBtn';
    btn.className = 'cmd-trigger-btn';
    btn.title = 'Quick Jump (Ctrl+K)';
    btn.innerHTML = '<span>⌘K</span>';
    btn.onclick = openCommandPalette;
    topRight.insertBefore(btn, topRight.firstChild);
  }

  if (!document.getElementById('sgsCmdModal')) {
    const modal = document.createElement('div');
    modal.id = 'sgsCmdModal';
    modal.className = 'cmd-modal';
    modal.innerHTML = `
      <div class="cmd-box">
        <div class="cmd-input-row">
          <span>🔎</span>
          <input id="sgsCmdInput" type="text" placeholder="Jump to page or enter Consumer / Tract code…" autocomplete="off"/>
          <button class="btn-sm" onclick="closeCommandPalette()">ESC</button>
        </div>
        <div class="cmd-list" id="sgsCmdList"></div>
      </div>`;
    modal.addEventListener('click', e => { if (e.target === modal) closeCommandPalette(); });
    document.body.appendChild(modal);

    document.getElementById('sgsCmdInput').addEventListener('input', renderPaletteList);
    document.getElementById('sgsCmdInput').addEventListener('keydown', e => {
      if (e.key === 'Escape') closeCommandPalette();
      if (e.key === 'Enter') {
        const first = document.querySelector('#sgsCmdList .cmd-item');
        if (first) first.click();
      }
    });
  }

  document.addEventListener('keydown', e => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
      e.preventDefault();
      openCommandPalette();
    }
  });
}

function openCommandPalette() {
  const modal = document.getElementById('sgsCmdModal');
  if (!modal) return;
  modal.classList.add('open');
  const inp = document.getElementById('sgsCmdInput');
  inp.value = '';
  renderPaletteList();
  setTimeout(() => inp.focus(), 40);
}

function closeCommandPalette() {
  const modal = document.getElementById('sgsCmdModal');
  if (modal) modal.classList.remove('open');
}

function renderPaletteList() {
  const q = (document.getElementById('sgsCmdInput')?.value || '').trim();
  const ql = q.toLowerCase();
  const list = document.getElementById('sgsCmdList');
  let items = PALETTE_ITEMS.filter(it => !ql || it.title.toLowerCase().includes(ql) || it.sub.toLowerCase().includes(ql));
  let html = items.map(it => `
    <a class="cmd-item" href="${it.href}"${it.external ? ' target="_blank" rel="noopener"' : ''}>
      <span class="cmd-item-icon">${it.icon}</span>
      <div><div class="cmd-item-title">${it.title}</div><div class="cmd-item-sub">${it.sub}</div></div>
      <span class="cmd-item-go">↵</span>
    </a>`).join('');

  if (q.length >= 4) {
    if (q.toUpperCase().startsWith('TRACT-')) {
      html = `<a class="cmd-item" href="tract.html?tract=${encodeURIComponent(q.toUpperCase())}">
        <span class="cmd-item-icon">🔌</span>
        <div><div class="cmd-item-title">Inspect Tract ${q.toUpperCase()}</div><div class="cmd-item-sub">Open in Tract Theft Tracker</div></div>
        <span class="cmd-item-go">↵</span>
      </a>` + html;
    } else {
      html += `<a class="cmd-item" href="consumer.html?code=${encodeURIComponent(q)}">
        <span class="cmd-item-icon">🎯</span>
        <div><div class="cmd-item-title">Inspect Consumer "${q}" on Heatmap</div><div class="cmd-item-sub">Run AI ensemble & locate on map</div></div>
        <span class="cmd-item-go">↵</span>
      </a>
      <a class="cmd-item" href="satellite.html?code=${encodeURIComponent(q)}">
        <span class="cmd-item-icon">🛰️</span>
        <div><div class="cmd-item-title">Scan "${q}" on Satellite View</div><div class="cmd-item-sub">Check VIIRS radiance vs meter kWh</div></div>
        <span class="cmd-item-go">↵</span>
      </a>`;
    }
  }
  list.innerHTML = html || '<div style="padding:16px;text-align:center;color:var(--text-dim);font-size:12px;">No matching command.</div>';
}

/* ─── Expanded 7-Feature Sidebar Metadata & Interactive Controls ────── */
const SIDEBAR_FEATURES = {
  'landing.html':   { logo: 'brand',     title: 'Home',                desc: 'Overview, live radar & tester' },
  'index.html':     { logo: 'command',   title: 'Command Center',      desc: 'Grid KPIs, alerts & flow' },
  'consumer.html':  { logo: 'consumer',  title: 'Consumer Risk',       desc: 'GPS heatmap & 3-ML scoring' },
  'consumers.html': { logo: 'directory', title: 'Consumers & Notices', desc: 'Address, supply & theft notice' },
  'tract.html':     { logo: 'tract',     title: 'Tract Theft Tracker', desc: 'Transmission balance & loss' },
  'satellite.html': { logo: 'satellite', title: 'Satellite Analysis',  desc: 'NASA VIIRS radiance vs kWh' },
  'evidence.html':  { logo: 'evidence',  title: 'Evidence Ledger',     desc: 'SHA-256 chain & audit' },
  'simulate.html':  { logo: 'simulate',  title: 'Simulation Lab',      desc: '9-signal lab & Groq AI' },
};

function toggleSidebar() {
  const sidebar = document.getElementById('sidebar');
  if (!sidebar) return;
  if (window.innerWidth <= 768) {
    sidebar.classList.toggle('open');
  } else {
    const hidden = document.body.classList.toggle('sidebar-hidden');
    localStorage.setItem('sgs-sidebar-hidden', hidden ? '1' : '0');
    updateSidebarToggleTitle();
    setTimeout(() => window.dispatchEvent(new Event('resize')), 260);
  }
}

function updateSidebarToggleTitle() {
  const ham = document.getElementById('hamburger');
  const isHidden = document.body.classList.contains('sidebar-hidden');
  if (ham) {
    ham.title = isHidden ? 'Show Sidebar (Ctrl+B)' : 'Hide Sidebar (Ctrl+B)';
    ham.innerHTML = isHidden ? '☰' : '◧';
  }
}

function triggerSidebarSync(btn) {
  if (btn) btn.classList.add('spinning');
  if (typeof refreshFn === 'function') {
    refreshFn();
    countdown = REFRESH_INTERVAL;
  }
  pollChainStatus().finally(() => {
    setTimeout(() => btn && btn.classList.remove('spinning'), 650);
  });
  showToast('Syncing live telemetry & blockchain status…', 'info');
}

function initSidebar() {
  const currentPage = window.location.pathname.split('/').pop() || 'index.html';
  const sidebar = document.getElementById('sidebar');

  const nav = sidebar ? sidebar.querySelector('.sidebar-nav') : document.querySelector('.sidebar-nav');
  if (nav) {
    const secLbl = nav.querySelector('.sidebar-section-label');
    const modCount = nav.querySelectorAll('.nav-item[data-page]').length || 8;
    if (secLbl) secLbl.innerHTML = `<span>Workspace</span><span class="sidebar-sec-pill">${modCount} MODULES</span>`;
  }

  document.querySelectorAll('.nav-item').forEach((el, i) => {
    el.style.setProperty('--nav-i', i);
    const page = el.dataset.page || '';
    const isActive = Boolean(page) && page === currentPage;
    if (isActive) el.classList.add('active');

    const meta = SIDEBAR_FEATURES[page];
    if (meta) {
      const svg = FEATURE_LOGOS[meta.logo] || FEATURE_LOGOS.brand;
      el.setAttribute('title', `${meta.title} — ${meta.desc}`);
      el.innerHTML = `
        <span class="nav-emblem">${svg}</span>
        <span class="nav-meta">
          <span class="nav-title">${meta.title}</span>
          <span class="nav-desc">${meta.desc}</span>
        </span>
        <span class="nav-arrow">›</span>
      `;
    }
  });

  // Restore saved desktop sidebar hidden state
  if (window.innerWidth > 768 && localStorage.getItem('sgs-sidebar-hidden') === '1') {
    document.body.classList.add('sidebar-hidden');
  }

  const ham = document.getElementById('hamburger');
  if (ham && sidebar) {
    ham.addEventListener('click', toggleSidebar);
    updateSidebarToggleTitle();
    sidebar.querySelectorAll('.nav-item').forEach(el => {
      el.addEventListener('click', () => sidebar.classList.remove('open'));
    });
  }

  // Inject compact collapse button inside sidebar header
  const sbLogo = document.querySelector('.sidebar-logo');
  if (sbLogo && !document.getElementById('sidebarCollapseBtn')) {
    const btn = document.createElement('button');
    btn.id = 'sidebarCollapseBtn';
    btn.className = 'sidebar-collapse-btn';
    btn.title = 'Hide Sidebar (Ctrl+B)';
    btn.innerHTML = '«';
    btn.onclick = toggleSidebar;
    sbLogo.appendChild(btn);
  }

  // Fill lower sidebar space with a clean live telemetry card above .sidebar-bottom
  const sbBottom = sidebar ? sidebar.querySelector('.sidebar-bottom') : null;
  if (sidebar && sbBottom && !document.getElementById('sidebarTelemetryCard')) {
    const card = document.createElement('div');
    card.id = 'sidebarTelemetryCard';
    card.className = 'sidebar-telemetry-card';
    card.innerHTML = `
      <div class="sb-tel-head">
        <span>Grid Telemetry</span>
        <span class="sb-tel-badge">● ML READY</span>
      </div>
      <div class="sb-tel-kpis">
        <div class="sb-tel-kpi"><div class="sb-tel-val" id="sbTotalNodes">—</div><div class="sb-tel-lbl">Nodes</div></div>
        <div class="sb-tel-kpi crit"><div class="sb-tel-val" id="sbCritNodes">—</div><div class="sb-tel-lbl">Critical</div></div>
        <div class="sb-tel-kpi"><div class="sb-tel-val" id="sbOpenCases">—</div><div class="sb-tel-lbl">Cases</div></div>
      </div>
      <div class="sb-tel-actions">
        <button type="button" class="sb-action-btn primary" onclick="openCommandPalette()">⌘K Jump</button>
        <button type="button" class="sb-action-btn sb-sync-spin" onclick="triggerSidebarSync(this)"><span class="sync-glyph">↻</span> Sync</button>
      </div>
    `;
    sidebar.insertBefore(card, sbBottom);
  }

  // Ctrl+B shortcut to hide/show sidebar
  document.addEventListener('keydown', e => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'b') {
      e.preventDefault();
      toggleSidebar();
    }
  });
}

/* ─── Blockchain status poller ───────────────────────────────────── */
async function pollChainStatus() {
  try {
    const res = await fetch(`${API}/dashboard/summary`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const s = await res.json();
    const ok = s.blockchain_status === 'VERIFIED';
    const dot = document.querySelector('.chain-dot');
    const text = document.getElementById('chainStatusText');
    const apiDot = document.getElementById('apiStatusDot');
    const apiText = document.getElementById('apiStatusText');

    if (dot) dot.classList.toggle('err', !ok);
    if (text) {
      text.textContent = ok
        ? `BLOCKCHAIN OK · ${s.blockchain_length} blocks`
        : `BLOCKCHAIN: ${s.blockchain_status}`;
    }
    const tn = document.getElementById('sbTotalNodes');
    const cn = document.getElementById('sbCritNodes');
    const oc = document.getElementById('sbOpenCases');
    if (tn) tn.textContent = s.total_consumers ?? '—';
    if (cn) cn.textContent = s.critical ?? '—';
    if (oc) oc.textContent = s.open_cases ?? '—';

    if (apiDot) apiDot.classList.remove('err');
    if (apiText) apiText.textContent = 'API LIVE';

    return s;
  } catch (e) {
    const dot = document.querySelector('.chain-dot');
    const text = document.getElementById('chainStatusText');
    const apiDot = document.getElementById('apiStatusDot');
    const apiText = document.getElementById('apiStatusText');
    if (dot) dot.classList.add('err');
    if (text) text.textContent = 'API OFFLINE';
    if (apiDot) apiDot.classList.add('err');
    if (apiText) apiText.textContent = 'API OFFLINE';
    return null;
  }
}

/* ─── Refresh countdown timer ────────────────────────────────────── */
let countdown = REFRESH_INTERVAL;
let refreshFn = null;

function startCountdown(fn) {
  refreshFn = fn;
  countdown = REFRESH_INTERVAL;
  setInterval(() => {
    countdown--;
    if (countdown <= 0) {
      countdown = REFRESH_INTERVAL;
      if (refreshFn) refreshFn();
      pollChainStatus();
    }
    const el = document.getElementById('refreshCountdown');
    if (el) el.textContent = `${countdown}s`;
  }, 1000);
}

/* ─── Animated number counter ────────────────────────────────────── */
function animateCount(el, target, duration = 800) {
  if (!el) return;
  const start = parseInt(el.textContent) || 0;
  const diff = target - start;
  const startTime = performance.now();
  function update(now) {
    const elapsed = now - startTime;
    const progress = Math.min(elapsed / duration, 1);
    const ease = 1 - Math.pow(1 - progress, 3);
    el.textContent = Math.round(start + diff * ease);
    if (progress < 1) requestAnimationFrame(update);
  }
  requestAnimationFrame(update);
}

/* ─── Theme Toggle (Dark / Light) ────────────────────────────────── */
const MOON_SVG = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>`;
const SUN_SVG  = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/></svg>`;

function initTheme() {
  const saved = localStorage.getItem('sgs-theme') || 'dark';
  applyTheme(saved, false);

  document.querySelectorAll('.theme-toggle').forEach(btn => {
    btn.addEventListener('click', () => {
      const current = document.documentElement.getAttribute('data-theme') || 'dark';
      applyTheme(current === 'dark' ? 'light' : 'dark', true);
    });
  });
}

function applyTheme(theme, save) {
  document.documentElement.setAttribute('data-theme', theme);
  if (save) localStorage.setItem('sgs-theme', theme);
  document.querySelectorAll('.theme-toggle').forEach(btn => {
    btn.innerHTML = theme === 'dark' ? MOON_SVG : SUN_SVG;
    btn.setAttribute('title', theme === 'dark' ? 'Switch to Light Mode' : 'Switch to Dark Mode');
  });
}

/* ─── Interactive Color Combination Plates Switcher ──────────────── */
const COLOR_PLATES = [
  { id: 'aurora-emerald', name: 'Aurora Emerald', tag: 'Pine + Violet Mint', colors: ['#0b1b19', '#112a26', '#10b981', '#a78bfa'] },
  { id: 'obsidian-cyber', name: 'Obsidian Cyber', tag: 'Aerospace + Amber', colors: ['#0a1628', '#172e50', '#38bdf8', '#f5a623'] },
  { id: 'evening-sunset', name: 'Evening Sunset', tag: 'Stormy Slate + Plum', colors: ['#192231', '#494E6B', '#98878F', '#985E6D'] },
  { id: 'abyssal-copper', name: 'Abyssal Copper', tag: 'Ocean Teal + Terracotta', colors: ['#003135', '#024950', '#0FA4AF', '#964734'] },
];

function applyPalette(paletteId, notify = false) {
  const valid = COLOR_PLATES.find(p => p.id === paletteId) || COLOR_PLATES[0];
  document.documentElement.setAttribute('data-palette', valid.id);
  localStorage.setItem('sgs-palette', valid.id);

  document.querySelectorAll('[data-plate-id]').forEach(el => {
    el.classList.toggle('active', el.dataset.plateId === valid.id);
    const badge = el.querySelector('.plate-active-badge');
    if (badge) badge.textContent = el.dataset.plateId === valid.id ? 'ACTIVE' : 'APPLY';
  });

  const mini = document.getElementById('paletteTriggerDots');
  if (mini) {
    mini.innerHTML = valid.colors.map(c => `<i style="background:${c}"></i>`).join('');
  }
  if (notify) {
    showToast(`🎨 Applied "${valid.name}" Color Plate`, 'success');
  }
}

function togglePalettePopover(e) {
  if (e) e.stopPropagation();
  const pop = document.getElementById('palettePopover');
  if (pop) pop.classList.toggle('open');
}

function initPalettePicker() {
  const saved = localStorage.getItem('sgs-palette') || 'aurora-emerald';

  // Render floating top-bar button & rich swatch-plate popover in the upper-right corner
  const host = document.querySelector('.top-bar-right') || document.querySelector('.lp-actions');
  if (host && !document.getElementById('paletteTriggerBtn')) {
    const wrap = document.createElement('div');
    wrap.className = 'palette-trigger-wrap';
    wrap.innerHTML = `
      <button type="button" id="paletteTriggerBtn" class="cmd-trigger-btn" title="Interactive Color Plates">
        <span class="palette-dots-mini" id="paletteTriggerDots"></span>
        <span>Plates</span>
      </button>
    `;
    const themeBtn = host.querySelector('.theme-toggle');
    host.insertBefore(wrap, themeBtn || host.firstChild);
    wrap.querySelector('#paletteTriggerBtn').addEventListener('click', togglePalettePopover);
  }

  if (!document.getElementById('palettePopover')) {
    const pop = document.createElement('div');
    pop.id = 'palettePopover';
    pop.className = 'palette-popover';
    pop.innerHTML = `
      <div class="palette-pop-head">
        <span>🎨 Color Combination Plates</span>
        <div style="display:flex;align-items:center;gap:6px;">
          <button type="button" class="btn-sm" onclick="document.querySelector('.theme-toggle')?.click()">◐ Mode</button>
          <button type="button" class="btn-sm" onclick="document.getElementById('palettePopover').classList.remove('open')">✕</button>
        </div>
      </div>
      <div class="palette-plate-list">
        ${COLOR_PLATES.map(p => `
          <button type="button" class="palette-plate-item" data-plate-id="${p.id}" onclick="applyPalette('${p.id}', true)">
            <div class="plate-swatches-bar">${p.colors.map(c => `<div class="plate-swatch-tile" style="background:${c}"><span class="plate-swatch-hex">${c}</span></div>`).join('')}</div>
            <div class="plate-meta-row">
              <div>
                <div class="plate-name">${p.name}</div>
                <div class="plate-tag">${p.tag}</div>
              </div>
              <span class="plate-active-badge">APPLY</span>
            </div>
          </button>
        `).join('')}
      </div>
    `;
    pop.addEventListener('click', e => e.stopPropagation());
    document.body.appendChild(pop);
    document.addEventListener('click', () => pop.classList.remove('open'));
  }

  applyPalette(saved, false);
}

/* ─── DOSS-Style Mega-Menu Navigation Bar ─────────────────────────── */
const DOSS_THUMBS = {
  heatmap: `<svg viewBox="0 0 132 76" fill="none" xmlns="http://www.w3.org/2000/svg">
    <ellipse cx="66" cy="38" rx="44" ry="20" stroke="#8b92bc" stroke-opacity=".5" stroke-dasharray="2 2"/>
    <ellipse cx="66" cy="38" rx="28" ry="12" stroke="#98878F" stroke-opacity=".55"/>
    <path d="M20 38H112M66 12V64" stroke="#323952" stroke-width="1"/>
    <polygon points="66,24 78,31 78,45 66,52 54,45 54,31" fill="#494E6B" stroke="#98878F" stroke-width="1.2"/>
    <circle cx="94" cy="27" r="3" fill="#985E6D"/>
    <circle cx="39" cy="49" r="2.5" fill="#c98597"/>
  </svg>`,
  tract: `<svg viewBox="0 0 132 76" fill="none" xmlns="http://www.w3.org/2000/svg">
    <path d="M18 44L66 20L114 44L66 66L18 44Z" stroke="#494E6B"/>
    <path d="M32 36L66 18L100 36" stroke="#98878F" stroke-opacity=".45"/>
    <rect x="52" y="29" width="28" height="18" rx="2" fill="#494E6B" stroke="#98878F" stroke-width="1.1"/>
    <circle cx="34" cy="44" r="4" fill="#192231" stroke="#8b92bc"/>
    <circle cx="98" cy="44" r="4" fill="#192231" stroke="#985E6D"/>
    <path d="M38 44H52M80 44H94" stroke="#c98597" stroke-width="1.4" stroke-dasharray="3 2"/>
  </svg>`,
  satellite: `<svg viewBox="0 0 132 76" fill="none" xmlns="http://www.w3.org/2000/svg">
    <path d="M22 56L46 44L70 56L46 68Z" stroke="#323952"/>
    <path d="M46 44L70 32L94 44L70 56Z" stroke="#8b92bc" stroke-opacity=".6"/>
    <path d="M70 32L94 20L118 32L94 44Z" stroke="#323952"/>
    <polygon points="46,35 58,41 58,53 46,59 34,53 34,41" fill="#494E6B" stroke="#98878F" stroke-width="1.2"/>
    <path d="M88 18L52 38" stroke="#c98597" stroke-width="1.2" stroke-dasharray="2 2"/>
    <circle cx="89" cy="17" r="4" fill="#985E6D"/>
  </svg>`,
  copilot: `<svg viewBox="0 0 132 76" fill="none" xmlns="http://www.w3.org/2000/svg">
    <path d="M28 50L66 31L104 50L66 69L28 50Z" stroke="#323952"/>
    <path d="M28 40L66 21L104 40L66 59L28 40Z" stroke="#8b92bc" stroke-opacity=".7"/>
    <polygon points="66,18 79,25 79,37 66,44 53,37 53,25" fill="#494E6B" stroke="#98878F" stroke-width="1.2"/>
    <circle cx="66" cy="30" r="3" fill="#985E6D"/>
  </svg>`
};

const DOSS_MENUS = {
  modules: {
    kicker: 'All Modules',
    headline: 'The Smart Grid Defense built for real-time telemetry',
    sub: 'Switch seamlessly between consumer AI scoring, transmission energy balance, satellite radiance, and blockchain forensics.',
    footerText: 'View all modules',
    footerHref: 'landing.html#modules',
    cards: [
      { logo: 'consumer',  title: 'HEATMAP',    href: 'consumer.html',  desc: 'Live GPS theft heatmap, satellite view toggle & 3-model ensemble', thumb: 'heatmap' },
      { logo: 'tract',     title: 'TRACT FLOW', href: 'tract.html',     desc: 'Transmission line energy balance & animated loss tracker',        thumb: 'tract' },
      { logo: 'satellite', title: 'SATELLITE',  href: 'satellite.html', desc: 'NASA VIIRS nighttime radiance vs meter kWh cross-check',         thumb: 'satellite' },
      { logo: 'command',   title: 'COMMAND',    href: 'index.html',     desc: 'Unified KPI dashboard, risk donut & priority dispatch feed',       thumb: 'copilot' },
    ]
  },
  detection: {
    kicker: 'Detection Engines',
    headline: 'Multi-modal theft detection from meter to orbit',
    sub: 'Supervised + unsupervised ML paired with line physics and spaceborne radiance.',
    footerText: 'Explore 4-layer pipeline',
    footerHref: 'landing.html#explorer',
    cards: [
      { logo: 'consumer',  title: 'AI ENSEMBLE',   href: 'consumer.html',  desc: 'Random Forest + GBM + MLP Autoencoder scoring 9 signals', thumb: 'heatmap' },
      { logo: 'tract',     title: 'LINE BALANCE',  href: 'tract.html',     desc: 'Detect illegal feeder taps invisible to individual meters', thumb: 'tract' },
      { logo: 'satellite', title: 'VIIRS RADIANCE',href: 'satellite.html', desc: 'Cloud-weighted orbital brightness vs billed electricity',  thumb: 'satellite' },
      { logo: 'simulate',  title: 'THREAT LAB',    href: 'simulate.html',  desc: 'Test bypass, night-hook & PF tampering scenarios live',    thumb: 'copilot' },
    ]
  },
  forensics: {
    kicker: 'Forensics & AI',
    headline: 'Tamper-evident proof & legal FIR drafting',
    sub: 'Seal high-risk detections onto a SHA-256 chain and draft Electricity Act 2003 reports with Groq AI.',
    footerText: 'Open Evidence Ledger',
    footerHref: 'evidence.html',
    cards: [
      { logo: 'evidence',  title: 'EVIDENCE CHAIN', href: 'evidence.html',  desc: 'Immutable SHA-256 block chain & instant hash verification', thumb: 'copilot' },
      { logo: 'directory', title: 'THEFT NOTICES',  href: 'consumers.html', desc: 'Consumer addresses, supply/consume balance & legal notices', thumb: 'tract' },
      { logo: 'simulate',  title: 'GROQ AI COPILOT',href: 'simulate.html',  desc: 'Generate formal FIR investigation reports & chat live',     thumb: 'heatmap' },
      { logo: 'brand',     title: 'HOMEPAGE',       href: 'landing.html',   desc: 'Interactive platform overview, radar & quick risk tester',  thumb: 'satellite' },
    ]
  }
};

let activeDossMenu = null;

function initDossNavbar() {
  if (document.getElementById('dossMegaPanel')) return;

  // Render clean top dropdown nav only on landing page (dashboard pages already have the left sidebar)
  const lpLinks = document.querySelector('.lp-links');
  if (!lpLinks) return;

  const navHtml = `
    <button class="doss-nav-btn" data-doss="modules" onclick="toggleDossMenu('modules', this)">Modules <span class="doss-caret">▾</span></button>
    <button class="doss-nav-btn" data-doss="detection" onclick="toggleDossMenu('detection', this)">Detection <span class="doss-caret">▾</span></button>
    <button class="doss-nav-btn" data-doss="forensics" onclick="toggleDossMenu('forensics', this)">Forensics <span class="doss-caret">▾</span></button>
  `;

  lpLinks.innerHTML = navHtml;
  lpLinks.classList.add('doss-nav-group');

  const backdrop = document.createElement('div');
  backdrop.id = 'dossMegaBackdrop';
  backdrop.className = 'doss-mega-backdrop';
  backdrop.onclick = closeDossMenu;

  const panel = document.createElement('div');
  panel.id = 'dossMegaPanel';
  panel.className = 'doss-mega-panel';
  panel.innerHTML = `<div class="doss-mega-inner" id="dossMegaInner"></div>`;

  document.body.appendChild(backdrop);
  document.body.appendChild(panel);

  document.addEventListener('keydown', e => {
    if (e.key === 'Escape') closeDossMenu();
  });
}

function toggleDossMenu(key, btn) {
  if (activeDossMenu === key) {
    closeDossMenu();
    return;
  }
  const cfg = DOSS_MENUS[key];
  if (!cfg) return;
  activeDossMenu = key;

  document.querySelectorAll('.doss-nav-btn[data-doss]').forEach(b => {
    b.classList.toggle('open', b.dataset.doss === key);
  });

  const inner = document.getElementById('dossMegaInner');
  inner.innerHTML = `
    <div class="doss-mega-left">
      <div class="doss-mega-kicker">${cfg.kicker}</div>
      <div class="doss-mega-headline">${cfg.headline}</div>
      <div class="doss-mega-sub">${cfg.sub}</div>
    </div>
    <div class="doss-mega-right">
      <div class="doss-mega-cards">
        ${cfg.cards.map(c => `
          <a class="doss-mega-card" href="${c.href}">
            <div class="doss-card-top">
              <div class="doss-card-icon">${FEATURE_LOGOS[c.logo] || FEATURE_LOGOS.brand}</div>
              <div class="doss-card-title">${c.title}</div>
              <span class="doss-card-arrow">→</span>
            </div>
            <div class="doss-card-body">
              <div class="doss-card-desc">${c.desc}</div>
              <div class="doss-card-thumb">${DOSS_THUMBS[c.thumb] || DOSS_THUMBS.copilot}</div>
            </div>
          </a>`).join('')}
      </div>
      <a class="doss-mega-footer" href="${cfg.footerHref}">
        <span>${cfg.footerText}</span>
        <span>→</span>
      </a>
    </div>`;

  document.getElementById('dossMegaBackdrop')?.classList.add('open');
  document.getElementById('dossMegaPanel')?.classList.add('open');
}

function closeDossMenu() {
  activeDossMenu = null;
  document.querySelectorAll('.doss-nav-btn[data-doss]').forEach(b => b.classList.remove('open'));
  document.getElementById('dossMegaBackdrop')?.classList.remove('open');
  document.getElementById('dossMegaPanel')?.classList.remove('open');
}

/* ─── Interactive Spotlight, Ripples, Scroll Progress & Reveals ─────── */
function initInteractiveFX() {
  const reducedMotion = Boolean(
    window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches
  );

  // 1. Delegated rAF-throttled pointer coordinates across static & dynamically rendered cards
  if (!reducedMotion) {
    let rafPending = false;
    let lastTarget = null;
    let lastX = 0;
    let lastY = 0;
    const spotSelector = '.panel, .stat, .module-card, .lp-feat-card, .arch-card, .consumer-vcard, .rule-card, .anomaly-tile, .notice-sent-card, .chain-block-box, .verdict-banner';
    document.addEventListener('mousemove', e => {
      const el = e.target && e.target.closest ? e.target.closest(spotSelector) : null;
      if (!el) return;
      lastTarget = el;
      lastX = e.clientX;
      lastY = e.clientY;
      if (rafPending) return;
      rafPending = true;
      requestAnimationFrame(() => {
        rafPending = false;
        if (!lastTarget) return;
        const rect = lastTarget.getBoundingClientRect();
        lastTarget.classList.add('sgs-spotlight');
        lastTarget.style.setProperty('--mx', `${(lastX - rect.left).toFixed(1)}px`);
        lastTarget.style.setProperty('--my', `${(lastY - rect.top).toFixed(1)}px`);
      });
    }, { passive: true });
  }

  // 2. Delegated tactile click ripple effect (covers buttons, tabs, pills & nav links)
  if (!reducedMotion) {
    const rippleSelector = '.btn-primary, .btn-outline, .btn-sm, .lp-btn, .pill-btn, .preset-btn, .cmd-trigger-btn, .sb-action-btn, .nav-item, .lp-plate-card, .palette-plate-item, .dir-tab, .ins-tab, .vt-btn, .clause-pill-btn, .kpi-card-btn, .sat-pill, .sig-pill, .check-pill, .doss-nav-btn, .run-btn';
    document.addEventListener('click', e => {
      const btn = e.target && e.target.closest ? e.target.closest(rippleSelector) : null;
      if (!btn || btn.disabled) return;
      const rect = btn.getBoundingClientRect();
      if (!rect.width || !rect.height) return;
      const rip = document.createElement('span');
      rip.className = 'sgs-ripple';
      const isKeyboard = !e.clientX && !e.clientY;
      rip.style.left = isKeyboard ? `${rect.width / 2}px` : `${e.clientX - rect.left}px`;
      rip.style.top  = isKeyboard ? `${rect.height / 2}px` : `${e.clientY - rect.top}px`;
      btn.appendChild(rip);
      setTimeout(() => rip.remove(), 580);
    });
  }

  // 3. Scroll-reveal observer with visibility safety net (never sticks at opacity:0)
  const revealEls = document.querySelectorAll('[data-reveal]');
  if (revealEls.length) {
    if (!reducedMotion && 'IntersectionObserver' in window) {
      const io = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
          if (entry.isIntersecting) {
            entry.target.classList.add('revealed');
            io.unobserve(entry.target);
          }
        });
      }, { threshold: 0.05, rootMargin: '0px 0px -16px 0px' });
      revealEls.forEach(el => {
        const rect = el.getBoundingClientRect();
        if (rect.top < window.innerHeight * 0.96) {
          el.classList.add('revealed');
        } else {
          io.observe(el);
        }
      });
      setTimeout(() => {
        revealEls.forEach(el => el.classList.add('revealed'));
      }, 1200);
    } else {
      revealEls.forEach(el => el.classList.add('revealed'));
    }
  }

  // 4. Global scroll progress bar on both landing page (window) and inner dashboard pages (.content)
  if (!document.querySelector('.sgs-scroll-bar')) {
    const contentEl = document.querySelector('.content');
    const bar = document.createElement('div');
    bar.className = 'sgs-scroll-bar';
    document.body.appendChild(bar);
    const updateScrollBar = () => {
      let top = 0;
      let max = 0;
      if (contentEl && contentEl.scrollHeight > contentEl.clientHeight + 24) {
        top = contentEl.scrollTop;
        max = contentEl.scrollHeight - contentEl.clientHeight;
      } else {
        top = window.scrollY || document.documentElement.scrollTop || 0;
        max = document.documentElement.scrollHeight - window.innerHeight;
      }
      const pct = max > 40 ? Math.min(100, Math.max(0, (top / max) * 100)) : 0;
      bar.style.width = `${pct.toFixed(1)}%`;
      bar.classList.toggle('active', top > 8 && max > 40);
    };
    window.addEventListener('scroll', updateScrollBar, { passive: true });
    if (contentEl) contentEl.addEventListener('scroll', updateScrollBar, { passive: true });
    window.addEventListener('resize', updateScrollBar, { passive: true });
    updateScrollBar();
  }
}

/* ─── Shared init ────────────────────────────────────────────────── */
document.addEventListener('DOMContentLoaded', () => {
  injectFeatureLogos();
  initTheme();
  initPalettePicker();
  initSidebar();
  initCommandPalette();
  initDossNavbar();
  initInteractiveFX();
  pollChainStatus();
});

/* ─── Printable Legal FIR Forensic Dossier Helper ─────────────────── */
function _escDossierHtml(v) {
  return String(v ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function _buildVerificationMatrixSvg(seedText) {
  const txt = String(seedText || 'SMARTGRID-SENTINEL');
  let h = 2166136261;
  for (let i = 0; i < txt.length; i++) {
    h ^= txt.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  const size = 15;
  const cells = [];
  const isFinder = (r, c) =>
    (r < 4 && c < 4) || (r < 4 && c >= size - 4) || (r >= size - 4 && c < 4);
  for (let r = 0; r < size; r++) {
    for (let c = 0; c < size; c++) {
      let on = false;
      if (isFinder(r, c)) {
        const lr = r < 4 ? r : r - (size - 4);
        const lc = c < 4 ? c : c - (size - 4);
        on = lr === 0 || lr === 3 || lc === 0 || lc === 3 || (lr >= 1 && lr <= 2 && lc >= 1 && lc <= 2);
      } else {
        h ^= (r * 31 + c * 17);
        h = Math.imul(h, 16777619);
        on = ((h >>> 0) % 11) < 5;
      }
      if (on) cells.push(`<rect x="${c * 4 + 4}" y="${r * 4 + 4}" width="3.6" height="3.6" fill="#0f172a"/>`);
    }
  }
  return `<svg viewBox="0 0 68 68" width="76" height="76" style="border:1px solid #cbd5e1;background:#fff;border-radius:4px;">${cells.join('')}</svg>`;
}

function _dossierMdToHtml(md) {
  return _escDossierHtml(md)
    .replace(/^### (.+)$/gm, '<h4 style="margin:10px 0 4px;font-size:13px;">$1</h4>')
    .replace(/^## (.+)$/gm, '<h3 style="margin:12px 0 4px;font-size:14px;color:#0f172a;">$1</h3>')
    .replace(/^# (.+)$/gm, '<h2 style="margin:14px 0 6px;font-size:16px;">$1</h2>')
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/`([^`]+)`/g, '<code style="background:#f1f5f9;padding:1px 4px;border-radius:3px;">$1</code>')
    .replace(/^\s*[-*] (.+)$/gm, '<li>$1</li>')
    .replace(/\n\n/g, '</p><p>')
    .replace(/\n/g, '<br>');
}

function _calcNiceStepMax(rawMax) {
  const m = Math.max(1, Number(rawMax || 1));
  const step = m > 2000 ? 500 : m > 600 ? 150 : m > 200 ? 50 : m > 80 ? 20 : m > 25 ? 10 : 5;
  return Math.max(step * 2, Math.ceil(m / step) * step);
}

function dayNightBadgeHtml(key, label) {
  const k = String(key || '').toLowerCase();
  let icon = '✅', fg = 'var(--green)', bg = 'rgba(34,201,122,0.12)', bd = 'rgba(34,201,122,0.35)';
  let shortLbl = label || 'Compliant';
  if (k === 'day') {
    icon = '☀️'; fg = 'var(--yellow)'; bg = 'rgba(245,166,35,0.12)'; bd = 'rgba(245,166,35,0.38)';
    if (!label) shortLbl = 'Daytime Thief';
  } else if (k === 'night') {
    icon = '🌙'; fg = 'var(--purple)'; bg = 'rgba(168,85,247,0.12)'; bd = 'rgba(168,85,247,0.38)';
    if (!label) shortLbl = 'Nighttime Thief';
  } else if (k === 'continuous') {
    icon = '🔄'; fg = 'var(--red)'; bg = 'rgba(224,60,84,0.12)'; bd = 'rgba(224,60,84,0.38)';
    if (!label) shortLbl = '24x7 Bypass';
  }
  return `<span class="dn-badge" style="display:inline-flex;align-items:center;gap:4px;padding:2px 7px;border-radius:4px;font-family:'JetBrains Mono',monospace;font-size:9.5px;font-weight:700;color:${fg};background:${bg};border:1px solid ${bd};white-space:nowrap;">${icon} ${_escDossierHtml(shortLbl)}</span>`;
}

function buildDayNightScheduleCard(d) {
  if (!d || !d.theft_schedule) return '';
  const k = String(d.schedule_key || 'compliant').toLowerCase();
  const ds = Math.max(0, Math.min(100, Number(d.day_score || 0)));
  const ns = Math.max(0, Math.min(100, Number(d.night_score || 0)));
  const wk = d.weekday_theft_pct != null ? Number(d.weekday_theft_pct).toFixed(1) : null;
  const su = d.sunday_theft_pct != null ? Number(d.sunday_theft_pct).toFixed(1) : null;
  const lead = Array.isArray(d.schedule_reasons) && d.schedule_reasons.length ? d.schedule_reasons[0] : '';
  const raid = d.recommended_raid_window || '';
  const borderAccent = k === 'day' ? 'var(--yellow)' : k === 'night' ? 'var(--purple)' : k === 'continuous' ? 'var(--red)' : 'var(--green)';

  return `
    <div class="dn-card" style="background:var(--surface-2);border:1px solid var(--border);border-left:3px solid ${borderAccent};border-radius:6px;padding:10px 12px;">
      <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;margin-bottom:8px;">
        <span style="font-family:'JetBrains Mono',monospace;font-size:9.5px;font-weight:800;letter-spacing:.06em;text-transform:uppercase;color:var(--text-muted);">☀️🌙 Day vs. Night Classifier</span>
        ${dayNightBadgeHtml(k, d.theft_schedule)}
      </div>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:7px;">
        <div>
          <div style="display:flex;justify-content:space-between;font-family:'JetBrains Mono',monospace;font-size:10px;margin-bottom:3px;">
            <span style="color:var(--yellow);">☀️ Day Signal</span>
            <b style="color:var(--text);">${ds.toFixed(0)}%</b>
          </div>
          <div style="height:5px;border-radius:99px;background:var(--surface);overflow:hidden;border:1px solid var(--border);">
            <div style="width:${ds.toFixed(0)}%;height:100%;background:var(--yellow);border-radius:99px;transition:width .4s ease;"></div>
          </div>
        </div>
        <div>
          <div style="display:flex;justify-content:space-between;font-family:'JetBrains Mono',monospace;font-size:10px;margin-bottom:3px;">
            <span style="color:var(--purple);">🌙 Night Signal</span>
            <b style="color:var(--text);">${ns.toFixed(0)}%</b>
          </div>
          <div style="height:5px;border-radius:99px;background:var(--surface);overflow:hidden;border:1px solid var(--border);">
            <div style="width:${ns.toFixed(0)}%;height:100%;background:var(--purple);border-radius:99px;transition:width .4s ease;"></div>
          </div>
        </div>
      </div>
      ${(wk !== null && su !== null) ? `
        <div style="display:flex;gap:10px;flex-wrap:wrap;font-family:'JetBrains Mono',monospace;font-size:9.5px;color:var(--text-muted);margin-bottom:5px;">
          <span>Mon–Sat Loss: <b style="color:var(--text)">${wk}%</b></span>
          <span>Sun Loss: <b style="color:var(--text)">${su}%</b></span>
        </div>` : ''}
      ${raid ? `<div style="font-size:10.5px;color:var(--accent);font-weight:700;margin-bottom:3px;">🎯 Raid Window: ${_escDossierHtml(raid)}</div>` : ''}
      ${lead ? `<div style="font-size:10.5px;color:var(--text-muted);line-height:1.38;">${_escDossierHtml(lead)}</div>` : ''}
    </div>`;
}

function buildReportUsageGraphSvg(opts = {}) {
  const isPrint = Boolean(opts.print);
  const pal = isPrint ? {
    bg: '#f8fafc', cardBg: '#ffffff', border: '#cbd5e1', grid: '#e2e8f0', axis: '#94a3b8',
    text: '#0f172a', muted: '#475569', dim: '#64748b',
    blue: '#0284c7', green: '#059669', amber: '#d97706', red: '#dc2626',
    dotRing: '#ffffff', shadeRecent: 'rgba(220,38,38,0.07)'
  } : {
    bg: 'var(--surface-2)', cardBg: 'var(--surface)', border: 'var(--border)', grid: 'var(--border)', axis: 'var(--border-2)',
    text: 'var(--text)', muted: 'var(--text-muted)', dim: 'var(--text-dim)',
    blue: 'var(--blue)', green: 'var(--green)', amber: 'var(--yellow)', red: 'var(--red)',
    dotRing: 'var(--surface)', shadeRecent: 'rgba(224,60,84,0.08)'
  };

  const readings = Array.isArray(opts.readings)
    ? [...opts.readings].sort((a, b) => String(a.timestamp || '').localeCompare(String(b.timestamp || '')))
    : [];
  const monthly = Array.isArray(opts.monthly) ? opts.monthly : [];
  const feats = opts.features || {};
  const blocks = [];
  const summaryStats = [];

  // 1) Daily Metered Consumption Graph (real consumer readings) OR Simulated 30d->7d Profile
  if (readings.length >= 2) {
    const pts = readings.slice(-30);
    const n = pts.length;
    const vals = pts.map(r => Math.max(0, Number(r.kwh || 0)));
    const dates = pts.map(r => r.timestamp || '');
    const avgAll = vals.reduce((s, v) => s + v, 0) / n;
    const recentSlice = pts.slice(-Math.min(7, n));
    const avgRecCalc = recentSlice.reduce((s, r) => s + Math.max(0, Number(r.kwh || 0)), 0) / recentSlice.length;
    const baseAvg = feats.avg_kwh_prior_30d != null ? Number(feats.avg_kwh_prior_30d) : avgAll;
    const recAvg = feats.avg_kwh_7d != null ? Number(feats.avg_kwh_7d) : avgRecCalc;
    const dropPct = feats.pct_drop_recent_vs_baseline != null
      ? Number(feats.pct_drop_recent_vs_baseline) * 100
      : (baseAvg > 0 ? Math.max(0, ((baseAvg - recAvg) / baseAvg) * 100) : 0);
    const peak = Math.max(...vals);
    const minVal = Math.min(...vals);

    summaryStats.push(
      `30d Base: <b style="color:${pal.green}">${baseAvg.toFixed(1)} kWh/d</b>`,
      `7d Avg: <b style="color:${dropPct >= 15 ? pal.red : pal.blue}">${recAvg.toFixed(1)} kWh/d</b>`,
      `Peak: <b style="color:${pal.text}">${peak.toFixed(1)}</b>`,
      `Min: <b style="color:${pal.text}">${minVal.toFixed(1)}</b>`,
      `Drop: <b style="color:${dropPct >= 15 ? pal.red : dropPct >= 5 ? pal.amber : pal.green}">${dropPct.toFixed(1)}%</b>`
    );

    const W = 700, H = 216;
    const pad = { top: 18, right: 20, bottom: 38, left: 56 };
    const pW = W - pad.left - pad.right;
    const pH = H - pad.top - pad.bottom;
    const yMax = _calcNiceStepMax(Math.max(peak, baseAvg, recAvg, 5));
    const yAt = v => pad.top + pH - (Math.min(Math.max(v, 0), yMax) / yMax) * pH;
    const xAt = i => pad.left + (n > 1 ? (i / (n - 1)) * pW : pW / 2);

    const yGrid = [0, 0.25, 0.5, 0.75, 1].map((f, idx) => {
      const val = yMax * f;
      const y = yAt(val).toFixed(1);
      const lbl = `${Number.isInteger(val) ? val : val.toFixed(1)}`;
      return `<line x1="${pad.left}" y1="${y}" x2="${W - pad.right}" y2="${y}" stroke="${pal.grid}" stroke-width="1" ${idx === 0 ? '' : 'stroke-dasharray="3,4" opacity="0.7"'}/>
        <text x="${pad.left - 7}" y="${(parseFloat(y) + 3.5).toFixed(1)}" text-anchor="end" font-family="'JetBrains Mono',monospace" font-size="10.5" fill="${pal.muted}">${lbl}</text>`;
    }).join('');

    const tickSet = new Set();
    const tCnt = Math.min(5, n);
    for (let k = 0; k < tCnt; k++) tickSet.add(Math.round((k / Math.max(tCnt - 1, 1)) * (n - 1)));
    const xTicks = [...tickSet].map((idx, pos, arr) => {
      const x = xAt(idx).toFixed(1);
      const lbl = dates[idx] ? _fmtChartDate(dates[idx]) : `D${idx + 1}`;
      const anc = pos === 0 ? 'start' : (pos === arr.length - 1 ? 'end' : 'middle');
      return `<line x1="${x}" y1="${pad.top + pH}" x2="${x}" y2="${pad.top + pH + 4}" stroke="${pal.axis}" stroke-width="1.2"/>
        <text x="${x}" y="${pad.top + pH + 17}" text-anchor="${anc}" font-family="'JetBrains Mono',monospace" font-size="10.5" fill="${pal.muted}">${_escDossierHtml(lbl)}</text>`;
    }).join('');

    const recentBand = n > 7 ? (() => {
      const rx = xAt(n - 7);
      const rw = Math.max(0, xAt(n - 1) - rx);
      return `<rect x="${rx.toFixed(1)}" y="${pad.top}" width="${rw.toFixed(1)}" height="${pH}" fill="${pal.shadeRecent}"/>
        <text x="${(rx + rw / 2).toFixed(1)}" y="${pad.top + 11}" text-anchor="middle" font-family="'JetBrains Mono',monospace" font-size="9" font-weight="700" fill="${pal.red}">7d Window</text>`;
    })() : '';

    const coords = pts.map((r, i) => ({
      x: xAt(i),
      y: yAt(Math.max(0, Number(r.kwh || 0))),
      v: Math.max(0, Number(r.kwh || 0)),
      d: r.timestamp ? _fmtChartDate(r.timestamp) : `Day ${i + 1}`,
      volt: r.voltage != null ? `${Number(r.voltage).toFixed(1)}V` : '',
      pf: r.power_factor != null ? `PF ${Number(r.power_factor).toFixed(2)}` : ''
    }));
    const ptStr = coords.map(p => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(' ');
    const areaPoly = `<polygon points="${xAt(0).toFixed(1)},${yAt(0).toFixed(1)} ${ptStr} ${xAt(n - 1).toFixed(1)},${yAt(0).toFixed(1)}" fill="${pal.blue}" fill-opacity="0.14"/>`;
    const mainLine = `<polyline points="${ptStr}" fill="none" stroke="${pal.blue}" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round"/>`;
    const baseLineY = yAt(baseAvg).toFixed(1);
    const recLineY = yAt(recAvg).toFixed(1);
    const baseLabelY = Math.max(pad.top + 12, parseFloat(baseLineY) - 4).toFixed(1);
    const recLabelY = (parseFloat(recLineY) > pad.top + pH - 18
      ? Math.max(pad.top + 12, parseFloat(recLineY) - 5)
      : Math.min(pad.top + pH - 5, parseFloat(recLineY) + 11)).toFixed(1);
    const refColor7d = dropPct >= 15 ? pal.red : pal.amber;
    const refLines = `
      <line x1="${pad.left}" y1="${baseLineY}" x2="${W - pad.right}" y2="${baseLineY}" stroke="${pal.green}" stroke-width="1.3" stroke-dasharray="5,4" opacity="0.9"/>
      <text x="${pad.left + 6}" y="${baseLabelY}" font-family="'JetBrains Mono',monospace" font-size="9.5" font-weight="700" fill="${pal.green}">30d Base ${baseAvg.toFixed(1)} kWh</text>
      <line x1="${pad.left}" y1="${recLineY}" x2="${W - pad.right}" y2="${recLineY}" stroke="${refColor7d}" stroke-width="1.3" stroke-dasharray="4,3" opacity="0.9"/>
      <text x="${W - pad.right - 4}" y="${recLabelY}" text-anchor="end" font-family="'JetBrains Mono',monospace" font-size="9.5" font-weight="700" fill="${refColor7d}">7d Avg ${recAvg.toFixed(1)} kWh</text>`;
    const dots = coords.map(p => {
      const meta = [p.volt, p.pf].filter(Boolean).join(' · ');
      return `<circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="2.8" fill="${pal.blue}" stroke="${pal.dotRing}" stroke-width="1.1"><title>${_escDossierHtml(p.d)}: ${p.v.toFixed(2)} kWh${meta ? ' (' + _escDossierHtml(meta) + ')' : ''}</title></circle>`;
    }).join('');

    blocks.push(`
      <div style="font-size:10.5px;font-weight:700;color:${pal.muted};margin-bottom:4px;">Daily Metered Usage Trend (Last ${n} Readings · kWh/day)</div>
      <svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto;max-height:225px;display:block;" role="img" aria-label="Consumer Daily Electricity Usage Graph">
        ${recentBand}
        ${yGrid}
        ${xTicks}
        <line x1="${pad.left}" y1="${pad.top}" x2="${pad.left}" y2="${pad.top + pH}" stroke="${pal.axis}" stroke-width="1.2"/>
        <line x1="${pad.left}" y1="${pad.top + pH}" x2="${W - pad.right}" y2="${pad.top + pH}" stroke="${pal.axis}" stroke-width="1.2"/>
        ${areaPoly}
        ${refLines}
        ${mainLine}
        ${dots}
        <text x="13" y="${(pad.top + pH / 2).toFixed(1)}" transform="rotate(-90 13 ${(pad.top + pH / 2).toFixed(1)})" text-anchor="middle" font-family="'JetBrains Mono',monospace" font-size="9.5" font-weight="700" fill="${pal.dim}">KWH</text>
        <text x="${(pad.left + pW / 2).toFixed(1)}" y="${H - 4}" text-anchor="middle" font-family="'JetBrains Mono',monospace" font-size="9.5" font-weight="700" fill="${pal.dim}">DATE</text>
      </svg>`);
  } else if (feats.avg_kwh_prior_30d != null || feats.avg_kwh_7d != null) {
    const baseAvg = Math.max(0, Number(feats.avg_kwh_prior_30d ?? feats.avg_kwh_7d ?? 0));
    const recAvg = Math.max(0, Number(feats.avg_kwh_7d ?? feats.avg_kwh_prior_30d ?? 0));
    const loadRatio = Number(feats.load_vs_contracted_ratio || 0);
    const contractedDaily = loadRatio > 0.05 ? Math.min(Math.max(baseAvg, recAvg) * 2.4, recAvg / loadRatio) : Math.max(baseAvg, recAvg) * 1.25;
    const dropPct = feats.pct_drop_recent_vs_baseline != null
      ? Number(feats.pct_drop_recent_vs_baseline) * 100
      : (baseAvg > 0 ? Math.max(0, ((baseAvg - recAvg) / baseAvg) * 100) : 0);

    summaryStats.push(
      `30d Base: <b style="color:${pal.green}">${baseAvg.toFixed(1)} kWh/d</b>`,
      `Recent 7d: <b style="color:${dropPct >= 15 ? pal.red : pal.blue}">${recAvg.toFixed(1)} kWh/d</b>`,
      `Contracted Cap: <b style="color:${pal.dim}">${contractedDaily.toFixed(1)} kWh/d</b>`,
      `Drop: <b style="color:${dropPct >= 15 ? pal.red : dropPct >= 5 ? pal.amber : pal.green}">${dropPct.toFixed(1)}%</b>`
    );

    const n = 30;
    const stepVals = Array.from({ length: n }, (_, i) => (i < 23 ? baseAvg : recAvg));
    const W = 700, H = 205;
    const pad = { top: 18, right: 20, bottom: 38, left: 56 };
    const pW = W - pad.left - pad.right;
    const pH = H - pad.top - pad.bottom;
    const yMax = _calcNiceStepMax(Math.max(baseAvg, recAvg, contractedDaily, 10));
    const yAt = v => pad.top + pH - (Math.min(Math.max(v, 0), yMax) / yMax) * pH;
    const xAt = i => pad.left + (i / (n - 1)) * pW;

    const yGrid = [0, 0.25, 0.5, 0.75, 1].map((f, idx) => {
      const val = yMax * f;
      const y = yAt(val).toFixed(1);
      return `<line x1="${pad.left}" y1="${y}" x2="${W - pad.right}" y2="${y}" stroke="${pal.grid}" stroke-width="1" ${idx === 0 ? '' : 'stroke-dasharray="3,4" opacity="0.7"'}/>
        <text x="${pad.left - 7}" y="${(parseFloat(y) + 3.5).toFixed(1)}" text-anchor="end" font-family="'JetBrains Mono',monospace" font-size="10.5" fill="${pal.muted}">${Math.round(val)}</text>`;
    }).join('');

    const xTicks = [0, 7, 14, 22, 29].map((idx, pos, arr) => {
      const x = xAt(idx).toFixed(1);
      const anc = pos === 0 ? 'start' : (pos === arr.length - 1 ? 'end' : 'middle');
      const lbl = idx < 23 ? `Day ${idx + 1}` : `Day ${idx + 1} (7d)`;
      return `<text x="${x}" y="${pad.top + pH + 17}" text-anchor="${anc}" font-family="'JetBrains Mono',monospace" font-size="10" fill="${pal.muted}">${lbl}</text>`;
    }).join('');

    const recX = xAt(23), recW = xAt(29) - recX;
    const shade7d = `<rect x="${recX.toFixed(1)}" y="${pad.top}" width="${recW.toFixed(1)}" height="${pH}" fill="${pal.shadeRecent}"/>`;
    const ptStr = stepVals.map((v, i) => `${xAt(i).toFixed(1)},${yAt(v).toFixed(1)}`).join(' ');
    const areaPoly = `<polygon points="${xAt(0).toFixed(1)},${yAt(0).toFixed(1)} ${ptStr} ${xAt(29).toFixed(1)},${yAt(0).toFixed(1)}" fill="${pal.blue}" fill-opacity="0.14"/>`;
    const capY = yAt(contractedDaily).toFixed(1);
    const capLabelY = Math.max(pad.top + 12, parseFloat(capY) - 4).toFixed(1);
    const capLine = `<line x1="${pad.left}" y1="${capY}" x2="${W - pad.right}" y2="${capY}" stroke="${pal.amber}" stroke-width="1.2" stroke-dasharray="5,4"/>
      <text x="${pad.left + 6}" y="${capLabelY}" font-family="'JetBrains Mono',monospace" font-size="9.5" font-weight="700" fill="${pal.amber}">Contracted ~${contractedDaily.toFixed(1)} kWh/d</text>`;
    const lineColor = dropPct >= 15 ? pal.red : pal.blue;

    blocks.push(`
      <div style="font-size:10.5px;font-weight:700;color:${pal.muted};margin-bottom:4px;">30-Day Baseline vs. Recent 7-Day Usage Window (Simulated Input Profile)</div>
      <svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto;max-height:210px;display:block;" role="img" aria-label="Simulated Consumer Usage Graph">
        ${shade7d}
        ${yGrid}
        ${xTicks}
        <line x1="${pad.left}" y1="${pad.top}" x2="${pad.left}" y2="${pad.top + pH}" stroke="${pal.axis}" stroke-width="1.2"/>
        <line x1="${pad.left}" y1="${pad.top + pH}" x2="${W - pad.right}" y2="${pad.top + pH}" stroke="${pal.axis}" stroke-width="1.2"/>
        ${areaPoly}
        ${capLine}
        <polyline points="${ptStr}" fill="none" stroke="${lineColor}" stroke-width="2.4" stroke-linejoin="round"/>
        <circle cx="${xAt(22).toFixed(1)}" cy="${yAt(baseAvg).toFixed(1)}" r="3.4" fill="${pal.green}" stroke="${pal.dotRing}" stroke-width="1.2"><title>30d Baseline Avg: ${baseAvg.toFixed(1)} kWh/day</title></circle>
        <circle cx="${xAt(29).toFixed(1)}" cy="${yAt(recAvg).toFixed(1)}" r="3.4" fill="${lineColor}" stroke="${pal.dotRing}" stroke-width="1.2"><title>Recent 7d Avg: ${recAvg.toFixed(1)} kWh/day</title></circle>
        <text x="13" y="${(pad.top + pH / 2).toFixed(1)}" transform="rotate(-90 13 ${(pad.top + pH / 2).toFixed(1)})" text-anchor="middle" font-family="'JetBrains Mono',monospace" font-size="9.5" font-weight="700" fill="${pal.dim}">KWH/D</text>
      </svg>`);
  }

  // 2) Monthly Supplied vs. Consumed vs. Unaccounted Usage Graph (when >=2 months available)
  if (monthly.length >= 2) {
    const ms = monthly.slice(-8);
    const W = 700, H = 175;
    const pad = { top: 20, right: 18, bottom: 34, left: 56 };
    const pW = W - pad.left - pad.right;
    const pH = H - pad.top - pad.bottom;
    const maxVal = Math.max(...ms.map(m => Math.max(Number(m.supplied_kwh || 0), Number(m.consumed_kwh || 0), 10)));
    const yMax = _calcNiceStepMax(maxVal);
    const yAt = v => pad.top + pH - (Math.min(Math.max(v, 0), yMax) / yMax) * pH;

    const yGrid = [0, 0.25, 0.5, 0.75, 1].map((f, idx) => {
      const val = yMax * f;
      const y = yAt(val).toFixed(1);
      return `<line x1="${pad.left}" y1="${y}" x2="${W - pad.right}" y2="${y}" stroke="${pal.grid}" stroke-width="1" ${idx === 0 ? '' : 'stroke-dasharray="3,4" opacity="0.7"'}/>
        <text x="${pad.left - 7}" y="${(parseFloat(y) + 3.5).toFixed(1)}" text-anchor="end" font-family="'JetBrains Mono',monospace" font-size="10" fill="${pal.muted}">${Math.round(val)}</text>`;
    }).join('');

    const slotW = pW / ms.length;
    const barW = Math.min(18, Math.max(6, (slotW * 0.68) / 3));
    const bars = ms.map((m, i) => {
      const sup = Math.max(0, Number(m.supplied_kwh || 0));
      const con = Math.max(0, Number(m.consumed_kwh || 0));
      const thf = Math.max(0, Number(m.theft_kwh || 0));
      const cx = pad.left + i * slotW + slotW / 2;
      const b1x = cx - barW * 1.55;
      const b2x = cx - barW * 0.45;
      const b3x = cx + barW * 0.65;
      const h1 = Math.max(1, yAt(0) - yAt(sup));
      const h2 = Math.max(1, yAt(0) - yAt(con));
      const h3 = thf > 0 ? Math.max(2, yAt(0) - yAt(thf)) : 0;
      const lbl = _escDossierHtml(m.month_label || m.month || `M${i + 1}`);
      return `
        <rect x="${b1x.toFixed(1)}" y="${yAt(sup).toFixed(1)}" width="${barW.toFixed(1)}" height="${h1.toFixed(1)}" rx="2" fill="${pal.blue}" fill-opacity="0.85"><title>${lbl} Supplied: ${sup.toFixed(1)} kWh</title></rect>
        <rect x="${b2x.toFixed(1)}" y="${yAt(con).toFixed(1)}" width="${barW.toFixed(1)}" height="${h2.toFixed(1)}" rx="2" fill="${pal.green}" fill-opacity="0.9"><title>${lbl} Consumed: ${con.toFixed(1)} kWh</title></rect>
        ${thf > 0 ? `<rect x="${b3x.toFixed(1)}" y="${yAt(thf).toFixed(1)}" width="${barW.toFixed(1)}" height="${h3.toFixed(1)}" rx="2" fill="${pal.red}" fill-opacity="0.9"><title>${lbl} Unaccounted: ${thf.toFixed(1)} kWh (${Number(m.theft_pct || 0).toFixed(1)}%)</title></rect>` : ''}
        <text x="${cx.toFixed(1)}" y="${pad.top + pH + 15}" text-anchor="middle" font-family="'JetBrains Mono',monospace" font-size="9.5" fill="${pal.muted}">${lbl}</text>`;
    }).join('');

    blocks.push(`
      <div style="display:flex;justify-content:space-between;align-items:center;margin-top:${blocks.length ? '12px' : '0'};margin-bottom:4px;flex-wrap:wrap;gap:6px;">
        <span style="font-size:10.5px;font-weight:700;color:${pal.muted};">Monthly Energy Balance (Last ${ms.length} Months · Supplied vs. Consumed vs. Deficit kWh)</span>
        <span style="font-family:'JetBrains Mono',monospace;font-size:9.5px;color:${pal.dim};">
          <span style="color:${pal.blue}">■</span> Supplied &nbsp;<span style="color:${pal.green}">■</span> Consumed &nbsp;<span style="color:${pal.red}">■</span> Theft/Deficit
        </span>
      </div>
      <svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto;max-height:180px;display:block;" role="img" aria-label="Consumer Monthly Usage Bar Chart">
        ${yGrid}
        <line x1="${pad.left}" y1="${pad.top}" x2="${pad.left}" y2="${pad.top + pH}" stroke="${pal.axis}" stroke-width="1.2"/>
        <line x1="${pad.left}" y1="${pad.top + pH}" x2="${W - pad.right}" y2="${pad.top + pH}" stroke="${pal.axis}" stroke-width="1.2"/>
        ${bars}
        <text x="13" y="${(pad.top + pH / 2).toFixed(1)}" transform="rotate(-90 13 ${(pad.top + pH / 2).toFixed(1)})" text-anchor="middle" font-family="'JetBrains Mono',monospace" font-size="9.5" font-weight="700" fill="${pal.dim}">KWH</text>
      </svg>`);
  } else if (!blocks.length && (opts.suppliedKwh != null || opts.consumedKwh != null)) {
    const sup = Math.max(0, Number(opts.suppliedKwh || 0));
    const con = Math.max(0, Number(opts.consumedKwh || 0));
    const loss = Math.max(0, Number(opts.techLossKwh || 0));
    const thf = Math.max(0, Number(opts.theftKwh || 0));
    const items = [
      { label: 'Supplied', val: sup, color: pal.blue },
      { label: 'Consumed', val: con, color: pal.green },
      { label: 'Tech Loss', val: loss, color: pal.amber },
      { label: 'Deficit / Theft', val: thf, color: pal.red },
    ];
    const W = 700, H = 160;
    const pad = { top: 18, right: 20, bottom: 32, left: 56 };
    const pW = W - pad.left - pad.right;
    const pH = H - pad.top - pad.bottom;
    const yMax = _calcNiceStepMax(Math.max(sup, con, thf, 10));
    const yAt = v => pad.top + pH - (Math.min(Math.max(v, 0), yMax) / yMax) * pH;
    const yGrid = [0, 0.5, 1].map((f, idx) => {
      const val = yMax * f;
      const y = yAt(val).toFixed(1);
      return `<line x1="${pad.left}" y1="${y}" x2="${W - pad.right}" y2="${y}" stroke="${pal.grid}" stroke-width="1" ${idx === 0 ? '' : 'stroke-dasharray="3,4" opacity="0.7"'}/>
        <text x="${pad.left - 7}" y="${(parseFloat(y) + 3.5).toFixed(1)}" text-anchor="end" font-family="'JetBrains Mono',monospace" font-size="10" fill="${pal.muted}">${Math.round(val)}</text>`;
    }).join('');
    const slotW = pW / items.length;
    const bW = Math.min(72, slotW * 0.48);
    const bars = items.map((it, i) => {
      const cx = pad.left + i * slotW + slotW / 2;
      const bh = Math.max(2, yAt(0) - yAt(it.val));
      const by = yAt(it.val);
      return `<rect x="${(cx - bW / 2).toFixed(1)}" y="${by.toFixed(1)}" width="${bW.toFixed(1)}" height="${bh.toFixed(1)}" rx="4" fill="${it.color}" fill-opacity="0.88"/>
        <text x="${cx.toFixed(1)}" y="${(by - 4).toFixed(1)}" text-anchor="middle" font-family="'JetBrains Mono',monospace" font-size="10.5" font-weight="700" fill="${it.color}">${it.val.toFixed(1)} kWh</text>
        <text x="${cx.toFixed(1)}" y="${pad.top + pH + 17}" text-anchor="middle" font-family="'JetBrains Mono',monospace" font-size="10.5" fill="${pal.muted}">${it.label}</text>`;
    }).join('');
    summaryStats.push(
      `Supplied: <b style="color:${pal.blue}">${sup.toFixed(1)} kWh</b>`,
      `Consumed: <b style="color:${pal.green}">${con.toFixed(1)} kWh</b>`,
      `Deficit: <b style="color:${thf > 0 ? pal.red : pal.green}">${thf.toFixed(1)} kWh</b>`
    );
    blocks.push(`
      <svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto;max-height:165px;display:block;" role="img" aria-label="Consumer Usage Breakdown Chart">
        ${yGrid}
        <line x1="${pad.left}" y1="${pad.top + pH}" x2="${W - pad.right}" y2="${pad.top + pH}" stroke="${pal.axis}" stroke-width="1.2"/>
        ${bars}
      </svg>`);
  }

  if (!blocks.length) return '';

  const statsStrip = summaryStats.length
    ? `<div style="display:flex;flex-wrap:wrap;gap:10px;font-family:'JetBrains Mono',monospace;font-size:10.5px;color:${pal.muted};">${summaryStats.map(s => `<span>${s}</span>`).join('')}</div>`
    : '';

  return `
    <div class="report-usage-card" style="background:${pal.bg};border:1px solid ${pal.border};border-radius:6px;padding:12px 14px;page-break-inside:avoid;break-inside:avoid;">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:8px;">
        <span style="font-size:11.5px;font-weight:800;text-transform:uppercase;letter-spacing:.06em;color:${pal.text};">📊 Consumer Electricity Usage Graph</span>
        ${statsStrip}
      </div>
      ${blocks.join('')}
    </div>`;
}

function openPrintableDossier(opts = {}) {
  const consumer = opts.consumerCode || 'UNKNOWN';
  const nowStr = new Date().toISOString().replace('T', ' ').slice(0, 19) + ' UTC';
  const caseId = opts.evidence?.case_id || '';
  const verifyUrl = caseId
    ? `${window.location.origin}/ui/evidence.html?verify=${encodeURIComponent(caseId)}`
    : `${window.location.origin}/ui/consumer.html?code=${encodeURIComponent(consumer)}`;

  const featLabels = {
    avg_kwh_7d: 'Avg Daily kWh (7d)',
    avg_kwh_prior_30d: 'Baseline kWh (30d)',
    pct_drop_recent_vs_baseline: 'Consumption Drop Ratio',
    night_current_ratio: 'Night-time Current Ratio',
    voltage_current_mismatch: 'V/I Mismatch Index',
    power_factor_avg: 'Average Power Factor',
    power_factor_std: 'PF Volatility (Std)',
    load_vs_contracted_ratio: 'Load vs Contracted Ratio',
    transformer_loss_share: 'Transformer Loss Share'
  };

  const usageGraphHtml = buildReportUsageGraphSvg({
    consumerCode: consumer,
    features: opts.features,
    readings: opts.readings,
    monthly: opts.monthly,
    suppliedKwh: opts.suppliedKwh,
    consumedKwh: opts.consumedKwh,
    theftKwh: opts.theftKwh,
    print: true,
  });

  const featuresHtml = Object.entries(opts.features || {}).map(([k, v]) => `
    <tr>
      <td>${_escDossierHtml(featLabels[k] || k)}</td>
      <td style="font-family:monospace;font-weight:700;text-align:right;">${typeof v === 'number' ? v.toFixed(3) : _escDossierHtml(v)}</td>
    </tr>`).join('');

  const reasonsHtml = (opts.explanation || []).map(r => `<li>${_escDossierHtml(r)}</li>`).join('') || '<li>No anomaly flags triggered.</li>';
  const reportHtml = opts.reportMarkdown
    ? `<div class="narrative">${_dossierMdToHtml(opts.reportMarkdown)}</div>`
    : `<p style="color:#475569;font-size:12.5px;">AI narrative was not attached to this export. Generate an AI Report first to embed full Electricity Act 2003 FIR prose.</p>`;

  const sat = opts.satellite;
  const schedSection = opts.theftSchedule ? `
    <section class="sec">
      <h3>Day Thief vs. Night Thief Schedule Classification</h3>
      <div class="kv-grid">
        <div><span>Detected Schedule</span><b>${_escDossierHtml(opts.theftSchedule)}</b></div>
        <div><span>Recommended Raid Window</span><b>${_escDossierHtml(opts.recommendedRaidWindow || 'Standard Field Verification')}</b></div>
        <div><span>Day Signal Strength</span><b>${Number(opts.dayScore || 0).toFixed(1)}%</b></div>
        <div><span>Night Signal Strength</span><b>${Number(opts.nightScore || 0).toFixed(1)}%</b></div>
      </div>
    </section>` : '';
  const satSection = sat ? `
    <section class="sec">
      <h3>Satellite Radiance Verification (${_escDossierHtml(sat.data_source || 'VIIRS')})</h3>
      <div class="kv-grid">
        <div><span>Night Radiance</span><b>${sat.radiance} nW/cm²/sr</b></div>
        <div><span>Expected kWh</span><b>${sat.expected_kwh} kWh</b></div>
        <div><span>Meter kWh</span><b>${sat.actual_kwh} kWh</b></div>
        <div><span>Mismatch</span><b>${sat.mismatch_pct}% (${_escDossierHtml(sat.mismatch_status)})</b></div>
      </div>
    </section>` : '';

  const ev = opts.evidence;
  const evSection = ev ? `
    <section class="sec">
      <h3>Cryptographic Blockchain Evidence Proof</h3>
      <div class="kv-grid">
        <div><span>Case ID</span><b>${_escDossierHtml(ev.case_id)}</b></div>
        <div><span>Block Index</span><b>#${ev.block_index}</b></div>
        <div><span>Block Hash (SHA-256)</span><b class="mono">${_escDossierHtml(ev.block_hash)}</b></div>
        <div><span>Evidence Hash (SHA-256)</span><b class="mono">${_escDossierHtml(ev.evidence_hash)}</b></div>
      </div>
    </section>` : `
    <section class="sec">
      <h3>Chain Seal Status</h3>
      <p style="font-size:12px;color:#64748b;">Pre-seal forensic diagnostic draft. Seal via Evidence Ledger to bind an immutable SHA-256 block hash.</p>
    </section>`;

  const docHtml = `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<title>FIR Dossier — ${_escDossierHtml(consumer)}</title>
<link rel="icon" type="image/png" href="${window.location.origin}/ui/brand-logo.png"/>
<style>
  body { font-family: 'Inter', 'Segoe UI', Arial, sans-serif; color: #0f172a; background: #f8fafc; margin: 0; padding: 24px; }
  .sheet { max-width: 860px; margin: 0 auto; background: #fff; border: 1px solid #cbd5e1; border-radius: 8px; padding: 32px 36px; box-shadow: 0 4px 20px rgba(15,23,42,.06); }
  .toolbar { max-width: 860px; margin: 0 auto 14px; display: flex; justify-content: space-between; align-items: center; }
  .print-btn { background: #0f172a; color: #fff; border: none; padding: 9px 18px; border-radius: 6px; font-weight: 700; cursor: pointer; font-size: 13px; }
  .head { display: flex; justify-content: space-between; align-items: flex-start; border-bottom: 2px solid #0f172a; padding-bottom: 16px; margin-bottom: 18px; gap: 16px; }
  .kicker { font-size: 10px; font-weight: 800; letter-spacing: .12em; text-transform: uppercase; color: #059669; }
  h1 { margin: 4px 0; font-size: 21px; }
  .meta { font-size: 12px; color: #475569; line-height: 1.5; }
  .sec { margin-top: 18px; padding-top: 14px; border-top: 1px solid #e2e8f0; }
  .sec h3 { margin: 0 0 10px; font-size: 12px; text-transform: uppercase; letter-spacing: .08em; color: #334155; }
  .score-grid { display: grid; grid-template-columns: repeat(5, 1fr); gap: 8px; }
  .sbox { border: 1px solid #cbd5e1; border-radius: 6px; padding: 8px 10px; background: #f8fafc; }
  .sbox span { display: block; font-size: 10px; color: #64748b; text-transform: uppercase; }
  .sbox b { font-size: 16px; }
  table { width: 100%; border-collapse: collapse; font-size: 12px; }
  td { padding: 5px 8px; border-bottom: 1px solid #e2e8f0; }
  .kv-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; font-size: 12px; }
  .kv-grid > div { background: #f8fafc; border: 1px solid #e2e8f0; padding: 7px 10px; border-radius: 5px; }
  .kv-grid span { display: block; font-size: 10px; color: #64748b; text-transform: uppercase; }
  .mono { font-family: monospace; font-size: 10.5px; word-break: break-all; }
  .narrative { font-size: 12.5px; line-height: 1.6; color: #1e293b; }
  .sigs { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 20px; margin-top: 28px; padding-top: 28px; border-top: 1px solid #cbd5e1; font-size: 11px; color: #475569; }
  .sig-line { border-top: 1px solid #334155; padding-top: 4px; margin-top: 26px; }
  @media print { body { background: #fff; padding: 0; } .toolbar { display: none; } .sheet { border: none; box-shadow: none; padding: 0; } }
</style>
</head>
<body>
  <div class="toolbar">
    <span style="font-size:12px;color:#475569;">SmartGrid Sentinel · Court / Field Inspection Dossier</span>
    <button class="print-btn" onclick="window.print()">🖨️ Print / Save PDF</button>
  </div>
  <div class="sheet">
    <div class="head">
      <div style="display:flex;align-items:flex-start;gap:14px;">
        <img src="${window.location.origin}/ui/brand-logo.png" alt="SmartGrid Sentinel" style="width:48px;height:48px;border-radius:10px;object-fit:cover;flex-shrink:0;border:1px solid #cbd5e1;"/>
        <div>
          <div class="kicker">SmartGrid Sentinel · Forensic Investigation Dossier</div>
          <h1>Consumer ${_escDossierHtml(consumer)}</h1>
          <div class="meta">
            Zone: <b>${_escDossierHtml(opts.zone || 'Grid')}</b> &nbsp;·&nbsp;
            Transformer: <b>${_escDossierHtml(opts.transformerId || 'N/A')}</b> &nbsp;·&nbsp;
            Generated: <b>${nowStr}</b><br/>
            Verification URL: <span class="mono">${_escDossierHtml(verifyUrl)}</span>
          </div>
        </div>
      </div>
      <div style="text-align:center;">
        ${_buildVerificationMatrixSvg(caseId || consumer)}
        <div style="font-size:9px;font-family:monospace;color:#64748b;margin-top:3px;">${_escDossierHtml(caseId || 'UNSEALED DRAFT')}</div>
      </div>
    </div>

    <section class="sec" style="border-top:none;margin-top:0;padding-top:0;">
      <h3>Multi-Model Ensemble Risk Assessment</h3>
      <div class="score-grid">
        <div class="sbox"><span>Ensemble Risk</span><b>${Number(opts.riskScore || 0).toFixed(1)}%</b></div>
        <div class="sbox"><span>Classification</span><b>${_escDossierHtml(opts.riskBand || 'Normal')}</b></div>
        <div class="sbox"><span>Random Forest</span><b>${Number(opts.rfScore || 0).toFixed(1)}%</b></div>
        <div class="sbox"><span>Grad. Boost</span><b>${Number(opts.xgbScore || 0).toFixed(1)}%</b></div>
        <div class="sbox"><span>Autoencoder</span><b>${Number(opts.aeScore || 0).toFixed(1)}%</b></div>
      </div>
    </section>

    ${usageGraphHtml ? `<section class="sec"><h3>Consumer Electricity Usage &amp; Baseline Graph</h3>${usageGraphHtml}</section>` : ''}

    ${schedSection}

    <section class="sec">
      <h3>Engineered Electrical Signals</h3>
      <table><tbody>${featuresHtml}</tbody></table>
    </section>

    <section class="sec">
      <h3>Automated Diagnostic Reasons</h3>
      <ul style="margin:0;padding-left:18px;font-size:12px;line-height:1.6;">${reasonsHtml}</ul>
    </section>

    ${satSection}
    ${evSection}

    <section class="sec">
      <h3>Investigation Narrative / Electricity Act 2003 FIR Brief</h3>
      ${reportHtml}
    </section>

    <div class="sigs">
      <div><div class="sig-line">Field Inspection Officer</div></div>
      <div><div class="sig-line">Revenue Protection Lead</div></div>
      <div><div class="sig-line">Station / Case Stamp (${nowStr.slice(0, 10)})</div></div>
    </div>
  </div>
</body>
</html>`;

  const w = opts.targetWindow && !opts.targetWindow.closed
    ? opts.targetWindow
    : window.open('', '_blank', 'width=940,height=980');
  if (!w) {
    showToast('Please allow pop-ups to open the Printable Dossier', 'warn');
    return;
  }
  w.document.open();
  w.document.write(docHtml);
  w.document.close();
}

/* ─── Shared Neat Time-Series Chart Builder (Uniform X/Y Axes) ───── */
function _fmtChartDate(iso) {
  if (!iso) return '';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return String(iso).slice(5, 10);
  const m = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][d.getUTCMonth()];
  return `${m} ${String(d.getUTCDate()).padStart(2, '0')}`;
}

function buildNeatTrendSvg(opts = {}) {
  const series = (opts.series || []).filter(s => Array.isArray(s.values) && s.values.length > 1);
  if (!series.length) return '';

  const W = 720, H = 250;
  const pad = { top: 18, right: 20, bottom: 42, left: 60 };
  const pW = W - pad.left - pad.right;
  const pH = H - pad.top - pad.bottom;

  const dates = opts.dates || [];
  const n = series[0].values.length;
  const allVals = series.flatMap(s => s.values.map(v => Number(v) || 0));
  const rawMax = Math.max(...allVals, 1);

  let yMax = opts.minYMax || 40;
  if (typeof opts.yStepFn === 'function') {
    yMax = opts.yStepFn(rawMax);
  } else {
    yMax = Math.max(yMax, rawMax);
  }

  const yAt = v => pad.top + pH - (Math.min(Math.max(v, 0), yMax) / yMax) * pH;
  const xAt = i => pad.left + (n > 1 ? (i / (n - 1)) * pW : pW / 2);

  // Equal 4-interval Y gridlines & ticks (11px monospace)
  const yTicks = [0, 0.25, 0.5, 0.75, 1].map(f => yMax * f);
  const ySuffix = opts.ySuffix || '';
  const unitSuffix = opts.unitSuffix != null ? opts.unitSuffix : ySuffix;
  const yGridSvg = yTicks.map((val, idx) => {
    const y = yAt(val).toFixed(1);
    const lbl = `${Number.isInteger(val) ? val : val.toFixed(1)}${ySuffix}`;
    return `
      <line x1="${pad.left}" y1="${y}" x2="${W - pad.right}" y2="${y}" stroke="var(--border)" stroke-width="1" ${idx === 0 ? '' : 'stroke-dasharray="3,4" opacity="0.7"'}/>
      <line x1="${pad.left - 4}" y1="${y}" x2="${pad.left}" y2="${y}" stroke="var(--border-2)" stroke-width="1.25"/>
      <text x="${pad.left - 8}" y="${(parseFloat(y) + 3.5).toFixed(1)}" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="11" fill="var(--text-muted)">${_escDossierHtml(lbl)}</text>`;
  }).join('');

  // Evenly spaced X-axis ticks & date labels (same 11px monospace size as Y)
  const tickCount = Math.min(5, n);
  const xIdxSet = new Set();
  for (let k = 0; k < tickCount; k++) {
    xIdxSet.add(Math.round((k / Math.max(tickCount - 1, 1)) * (n - 1)));
  }
  const xAxisSvg = [...xIdxSet].map((idx, pos, arr) => {
    const x = xAt(idx).toFixed(1);
    const lbl = dates[idx] ? _fmtChartDate(dates[idx]) : `D${idx + 1}`;
    const anchor = pos === 0 ? 'start' : (pos === arr.length - 1 ? 'end' : 'middle');
    return `
      <line x1="${x}" y1="${pad.top}" x2="${x}" y2="${pad.top + pH}" stroke="var(--border)" stroke-width="1" stroke-dasharray="2,5" opacity="0.45"/>
      <line x1="${x}" y1="${pad.top + pH}" x2="${x}" y2="${pad.top + pH + 4}" stroke="var(--border-2)" stroke-width="1.25"/>
      <text x="${x}" y="${pad.top + pH + 18}" text-anchor="${anchor}" font-family="'JetBrains Mono', monospace" font-size="11" fill="var(--text-muted)">${_escDossierHtml(lbl)}</text>`;
  }).join('');

  // Optional threshold zone / reference lines (e.g. 3% Alert, 20% Critical)
  const safeBandSvg = opts.safeMax != null ? (() => {
    const ySafe = yAt(opts.safeMax);
    const yBase = yAt(0);
    const bandH = Math.max(0, yBase - ySafe).toFixed(1);
    return `<rect x="${pad.left}" y="${ySafe.toFixed(1)}" width="${pW}" height="${bandH}" fill="var(--green)" fill-opacity="0.08"/>`;
  })() : '';

  const refLinesSvg = (opts.thresholds || []).map(th => {
    if (th.value > yMax) return '';
    const y = yAt(th.value).toFixed(1);
    return `
      <line x1="${pad.left}" y1="${y}" x2="${W - pad.right}" y2="${y}" stroke="${th.color}" stroke-width="1.15" stroke-dasharray="5,4" opacity="0.85"/>
      <text x="${W - pad.right - 4}" y="${(parseFloat(y) - 4).toFixed(1)}" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="9.5" font-weight="700" fill="${th.color}">${_escDossierHtml(th.label)}</text>`;
  }).join('');

  // Optional shaded divergence gap between series[0] and series[1]
  let gapFillSvg = '';
  if (opts.fillBetween && series.length >= 2) {
    const pTop = series[0].values.map((v, i) => `${xAt(i).toFixed(1)},${yAt(v).toFixed(1)}`);
    const pBot = [...series[1].values].reverse().map((v, ri) => `${xAt(n - 1 - ri).toFixed(1)},${yAt(v).toFixed(1)}`);
    gapFillSvg = `<polygon points="${pTop.concat(pBot).join(' ')}" fill="${opts.fillBetweenColor || 'var(--red)'}" fill-opacity="0.08"/>`;
  }

  // Data series lines + optional shaded area + circular data points with hover tooltip
  const seriesSvg = series.map(s => {
    const coords = s.values.map((v, i) => ({ x: xAt(i), y: yAt(v), v: Number(v) || 0, d: dates[i] ? _fmtChartDate(dates[i]) : `Point ${i + 1}` }));
    const ptStr = coords.map(p => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(' ');
    const area = s.area
      ? `<polygon points="${xAt(0).toFixed(1)},${yAt(0).toFixed(1)} ${ptStr} ${xAt(n - 1).toFixed(1)},${yAt(0).toFixed(1)}" fill="${s.color}" fill-opacity="0.14"/>`
      : '';
    const line = `<polyline points="${ptStr}" fill="none" stroke="${s.color}" stroke-width="${s.width || 2.2}" stroke-linejoin="round" stroke-linecap="round"${s.dash ? ` stroke-dasharray="${s.dash}"` : ''}/>`;
    const dots = coords.map(p =>
      `<circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="${s.dotRadius || 3}" fill="${s.color}" stroke="var(--surface-2)" stroke-width="1.2"><title>${_escDossierHtml(p.d)} — ${_escDossierHtml(s.label || 'Value')}: ${p.v.toFixed(1)}${unitSuffix}</title></circle>`
    ).join('');
    return `${area}${line}${dots}`;
  }).join('');

  const yTitle = opts.yAxisLabel ? `<text x="14" y="${(pad.top + pH / 2).toFixed(1)}" transform="rotate(-90 14 ${(pad.top + pH / 2).toFixed(1)})" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="10" font-weight="700" letter-spacing="0.08em" fill="var(--text-dim)">${_escDossierHtml(opts.yAxisLabel)}</text>` : '';
  const xTitle = opts.xAxisLabel ? `<text x="${(pad.left + pW / 2).toFixed(1)}" y="${H - 4}" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="10" font-weight="700" letter-spacing="0.08em" fill="var(--text-dim)">${_escDossierHtml(opts.xAxisLabel)}</text>` : '';

  return `<div class="neat-chart-box">
    <svg class="neat-chart-svg" viewBox="0 0 ${W} ${H}" preserveAspectRatio="xMidYMid meet" role="img" aria-label="${_escDossierHtml(opts.ariaLabel || 'Trend chart')}">
      ${safeBandSvg}
      ${yGridSvg}
      ${xAxisSvg}
      <line x1="${pad.left}" y1="${pad.top}" x2="${pad.left}" y2="${pad.top + pH}" stroke="var(--border-2)" stroke-width="1.25"/>
      <line x1="${pad.left}" y1="${pad.top + pH}" x2="${W - pad.right}" y2="${pad.top + pH}" stroke="var(--border-2)" stroke-width="1.25"/>
      ${refLinesSvg}
      ${gapFillSvg}
      ${seriesSvg}
      ${yTitle}
      ${xTitle}
    </svg>
  </div>`;
}

/* ─── Printable Legal Electricity Theft Notice Helper ─────────────── */
function openPrintableNotice(notice = {}) {
  const consumer = notice.consumer_code || 'UNKNOWN';
  const name = notice.consumer_name || consumer;
  const noticeId = notice.notice_id || 'DRAFT-NOTICE';
  const nowStr = (notice.sent_at || new Date().toISOString()).replace('T', ' ').slice(0, 19) + ' UTC';
  const isThief = notice.is_thief !== undefined
    ? Boolean(notice.is_thief)
    : (Number(notice.theft_kwh || 0) > 0.5 || (notice.risk_band && notice.risk_band !== 'Normal'));
  const accentHex = isThief ? '#991b1b' : '#047857';
  const badgeBg = isThief ? '#fef2f2' : '#ecfdf5';
  const badgeBorder = isThief ? '#fecaca' : '#a7f3d0';
  const docTitle = isThief ? `Electricity Theft Notice — ${name}` : `Compliance & Clearance Notice — ${name}`;
  const verdictTitle = notice.verdict_title || (isThief ? `Classified: Electricity Theft Risk (${notice.risk_band || 'Alert'})` : 'Not a Thief — Compliant Meter Verified');
  const verdictSummary = notice.verdict_summary || (isThief
    ? 'Consumer IS flagged for electricity theft / unauthorized use based on feeder balance and AI telemetry.'
    : 'Consumer is NOT classified as an electricity thief: metered supply reconciles within tolerance.');
  const whyChecks = Array.isArray(notice.why_thief_or_not) && notice.why_thief_or_not.length
    ? notice.why_thief_or_not
    : [
        {
          criterion: 'Feeder Balance',
          status: Number(notice.theft_kwh || 0) > 0.5 ? 'DEFICIT' : 'BALANCED',
          passed: Number(notice.theft_kwh || 0) <= 0.5,
          explanation: Number(notice.theft_kwh || 0) > 0.5
            ? `${Number(notice.theft_kwh || 0).toFixed(1)} kWh (${Number(notice.theft_pct || 0).toFixed(1)}%) unaccounted between supply and meter.`
            : 'Supplied energy aligns with metered consumption within technical loss tolerance.',
        },
        {
          criterion: 'AI Ensemble',
          status: notice.risk_band || 'Normal',
          passed: !notice.risk_band || notice.risk_band === 'Normal',
          explanation: `ML ensemble risk score: ${Number(notice.risk_score || 0).toFixed(1)}%.`,
        },
      ];
  const termsList = Array.isArray(notice.legal_terms) && notice.legal_terms.length
    ? notice.legal_terms
    : (isThief
      ? [
          'Classification Basis: Consumer flagged for unauthorized / unmetered abstraction under detected supply-meter deficit.',
          '7-Day Inspection Term: Keep meter seals, CT wiring, and service drop intact for field vigilance verification.',
          'Right to Contest: Submit connected-load documentation or calibrated meter test evidence within 7 days.',
        ]
      : [
          'Non-Theft Clearance Term: Account is NOT classified as an electricity thief; consumption reconciles within tolerance.',
          'Zero Penalty Confirmation: No Section 135 theft surcharge or disconnection order applies.',
        ]);

  const reasonsHtml = (notice.reasons && notice.reasons.length ? notice.reasons : [notice.primary_reason || 'Suspicious electricity consumption detected.'])
    .map(r => `<li>${_escDossierHtml(r)}</li>`).join('');
  const whyHtml = whyChecks.map(w => `
    <div style="border:1px solid ${w.passed ? '#a7f3d0' : '#fecaca'};background:${w.passed ? '#f0fdf4' : '#fef2f2'};padding:8px 10px;border-radius:6px;">
      <div style="display:flex;justify-content:space-between;align-items:center;font-size:11px;font-weight:800;color:${w.passed ? '#047857' : '#991b1b'};margin-bottom:3px;">
        <span>${w.passed ? '✓' : '✕'} ${_escDossierHtml(w.criterion)}</span>
        <span>${_escDossierHtml(w.status)}</span>
      </div>
      <div style="font-size:11.5px;color:#334155;line-height:1.4;">${_escDossierHtml(w.explanation)}</div>
    </div>`).join('');
  const termsHtml = termsList.map(t => `<li>${_escDossierHtml(t)}</li>`).join('');
  const usageGraphHtml = buildReportUsageGraphSvg({
    consumerCode: consumer,
    monthly: notice.monthly,
    suppliedKwh: notice.supplied_kwh,
    consumedKwh: notice.consumed_kwh,
    techLossKwh: notice.technical_loss_kwh,
    theftKwh: notice.theft_kwh,
    print: true,
  });
  const verifyUrl = `${window.location.origin}/ui/consumers.html?code=${encodeURIComponent(consumer)}`;

  const docHtml = `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<title>${_escDossierHtml(docTitle)} — ${_escDossierHtml(noticeId)}</title>
<link rel="icon" type="image/png" href="${window.location.origin}/ui/brand-logo.png"/>
<style>
  body { font-family: 'Inter', 'Segoe UI', Arial, sans-serif; color: #0f172a; background: #f8fafc; margin: 0; padding: 24px; }
  .sheet { max-width: 840px; margin: 0 auto; background: #fff; border: 1px solid #cbd5e1; border-radius: 8px; padding: 34px 38px; box-shadow: 0 4px 20px rgba(15,23,42,.06); }
  .toolbar { max-width: 840px; margin: 0 auto 14px; display: flex; justify-content: space-between; align-items: center; }
  .print-btn { background: ${accentHex}; color: #fff; border: none; padding: 9px 18px; border-radius: 6px; font-weight: 700; cursor: pointer; font-size: 13px; }
  .head { display: flex; justify-content: space-between; align-items: flex-start; border-bottom: 2px solid ${accentHex}; padding-bottom: 16px; margin-bottom: 16px; gap: 16px; }
  .kicker { font-size: 10px; font-weight: 800; letter-spacing: .12em; text-transform: uppercase; color: ${accentHex}; }
  h1 { margin: 4px 0; font-size: 20px; }
  .meta { font-size: 12px; color: #475569; line-height: 1.55; }
  .verdict-box { background: ${badgeBg}; border: 1px solid ${badgeBorder}; border-left: 4px solid ${accentHex}; border-radius: 6px; padding: 11px 14px; margin-bottom: 16px; }
  .sec { margin-top: 16px; padding-top: 14px; border-top: 1px solid #e2e8f0; }
  .sec h3 { margin: 0 0 9px; font-size: 11.5px; text-transform: uppercase; letter-spacing: .08em; color: #334155; }
  .kv-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; font-size: 12px; }
  .kv-grid > div { background: #f8fafc; border: 1px solid #e2e8f0; padding: 8px 10px; border-radius: 5px; }
  .kv-grid span { display: block; font-size: 10px; color: #64748b; text-transform: uppercase; }
  .why-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 8px; }
  .kpi-row { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; }
  .kpi-box { border: 1px solid #cbd5e1; border-radius: 6px; padding: 9px 10px; background: #f8fafc; }
  .kpi-box span { display: block; font-size: 10px; color: #64748b; text-transform: uppercase; }
  .kpi-box b { font-size: 16px; }
  .sigs { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 20px; margin-top: 28px; padding-top: 22px; border-top: 1px solid #cbd5e1; font-size: 11px; color: #475569; }
  .sig-line { border-top: 1px solid #334155; padding-top: 4px; margin-top: 24px; }
  @media print { body { background: #fff; padding: 0; } .toolbar { display: none; } .sheet { border: none; box-shadow: none; padding: 0; } }
</style>
</head>
<body>
  <div class="toolbar">
    <span style="font-size:12px;color:#475569;">SmartGrid Sentinel · Official Consumer Classification Notice</span>
    <button class="print-btn" onclick="window.print()">🖨️ Print / Save Legal Notice PDF</button>
  </div>
  <div class="sheet">
    <div class="head">
      <div style="display:flex;align-items:flex-start;gap:14px;">
        <img src="${window.location.origin}/ui/brand-logo.png" alt="SmartGrid Sentinel" style="width:48px;height:48px;border-radius:10px;object-fit:cover;flex-shrink:0;border:1px solid #cbd5e1;"/>
        <div>
          <div class="kicker">${isThief ? 'Electricity Theft Detection Notice' : 'Non-Theft Compliance & Clearance Notice'} · ${_escDossierHtml(notice.clause || 'Electricity Act 2003')}</div>
          <h1>${_escDossierHtml(docTitle)}</h1>
          <div class="meta">
            Notice Ref: <b>${_escDossierHtml(noticeId)}</b> &nbsp;·&nbsp;
            Status: <b>${_escDossierHtml(notice.status || 'SENT')}</b> &nbsp;·&nbsp;
            Issued: <b>${nowStr}</b><br/>
            Consumer Code: <b>${_escDossierHtml(consumer)}</b> &nbsp;·&nbsp;
            Recipient: <b>${_escDossierHtml(notice.recipient_contact || 'Consumer Record')}</b>
          </div>
        </div>
      </div>
      <div style="text-align:center;">
        ${_buildVerificationMatrixSvg(noticeId)}
        <div style="font-size:9px;font-family:monospace;color:#64748b;margin-top:3px;">${_escDossierHtml(noticeId)}</div>
      </div>
    </div>

    <div class="verdict-box">
      <div style="font-size:12.5px;font-weight:800;color:${accentHex};margin-bottom:3px;">${isThief ? '🚨' : '✅'} ${_escDossierHtml(verdictTitle)}</div>
      <div style="font-size:12px;color:#1e293b;line-height:1.45;">${_escDossierHtml(verdictSummary)}</div>
    </div>

    <section class="sec" style="border-top:none;margin-top:0;padding-top:0;">
      <h3>Why Classified as ${isThief ? 'Theft Suspect' : 'Not a Thief'} — 3-Signal Verification</h3>
      <div class="why-grid">${whyHtml}</div>
    </section>

    <section class="sec">
      <h3>Consumer Service Address &amp; Grid Location</h3>
      <div class="kv-grid">
        <div style="grid-column:1/-1;"><span>Service Address</span><b>${_escDossierHtml(notice.address || 'Grid Service Area')}</b></div>
        <div><span>GPS Coordinates</span><b>${_escDossierHtml(notice.location_coords || 'N/A')}</b></div>
        <div><span>Feeder Substation &amp; Transformer</span><b>${_escDossierHtml(notice.supply_node_name || '')} (${_escDossierHtml(notice.supply_node_code || 'N/A')}) · ${_escDossierHtml(notice.transformer_id || 'N/A')}</b></div>
      </div>
    </section>

    <section class="sec">
      <h3>Electricity Supplied vs. Consumed &amp; Risk Assessment</h3>
      <div class="kpi-row">
        <div class="kpi-box"><span>Electricity Supplied</span><b>${Number(notice.supplied_kwh || 0).toFixed(1)} kWh</b></div>
        <div class="kpi-box"><span>Consumed / Metered</span><b>${Number(notice.consumed_kwh || 0).toFixed(1)} kWh</b></div>
        <div class="kpi-box"><span>Unaccounted Deficit</span><b style="color:${Number(notice.theft_kwh || 0) > 0 ? '#b91c1c' : '#047857'};">${Number(notice.theft_kwh || 0).toFixed(1)} kWh (${Number(notice.theft_pct || 0).toFixed(1)}%)</b></div>
        <div class="kpi-box"><span>ML Ensemble Risk</span><b style="color:${accentHex};">${Number(notice.risk_score || 0).toFixed(1)}% (${_escDossierHtml(notice.risk_band || 'Normal')})</b></div>
      </div>
      ${notice.theft_schedule ? `
        <div style="margin-top:8px;padding:7px 10px;border-radius:5px;border:1px solid #cbd5e1;background:#f8fafc;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;font-size:11.5px;">
          <span><b>Time-of-Theft Profile:</b> ${_escDossierHtml(notice.theft_schedule)} (Day ${Number(notice.day_score || 0).toFixed(0)}% / Night ${Number(notice.night_score || 0).toFixed(0)}%)</span>
          <span><b>Raid Window:</b> ${_escDossierHtml(notice.recommended_raid_window || 'Field Audit')}</span>
        </div>` : ''}
      ${usageGraphHtml ? `<div style="margin-top:12px;">${usageGraphHtml}</div>` : ''}
    </section>

    <section class="sec">
      <h3>Notice Evidence &amp; Reason(s)</h3>
      <ul style="margin:0;padding-left:18px;font-size:12px;line-height:1.6;">${reasonsHtml}</ul>
      ${notice.custom_note ? `<p style="margin-top:9px;font-size:12px;background:#fef2f2;border:1px solid #fecaca;padding:8px 10px;border-radius:5px;"><b>Additional Officer Note:</b> ${_escDossierHtml(notice.custom_note)}</p>` : ''}
    </section>

    <section class="sec">
      <h3>Notice Terms &amp; Legal Classification Conditions</h3>
      <ol style="margin:0;padding-left:18px;font-size:12px;line-height:1.6;color:#1e293b;">${termsHtml}</ol>
      <div style="font-size:10.5px;color:#64748b;margin-top:8px;">
        Issuing Officer: <b>${_escDossierHtml(notice.inspector_name || 'Revenue Protection Officer')}</b> · Verify at <span style="font-family:monospace;">${_escDossierHtml(verifyUrl)}</span>
      </div>
    </section>

    <div class="sigs">
      <div><div class="sig-line">Issuing Officer (${_escDossierHtml(notice.inspector_name || 'RPO')})</div></div>
      <div><div class="sig-line">Grid Vigilance Supervisor</div></div>
      <div><div class="sig-line">Consumer / Receiver Acknowledgment</div></div>
    </div>
  </div>
</body>
</html>`;

  const w = notice.targetWindow && !notice.targetWindow.closed
    ? notice.targetWindow
    : window.open('', '_blank', 'width=920,height=960');
  if (!w) {
    showToast('Please allow pop-ups to open the Printable Notice', 'warn');
    return;
  }
  w.document.open();
  w.document.write(docHtml);
  w.document.close();
}
