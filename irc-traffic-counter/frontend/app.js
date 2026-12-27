/**
 * IRC Traffic Survey Counter — Frontend Application (Vanilla ES Module)
 * Indian Highway & Urban ATCC Control Room (IRC:64-1990, IRC:106-1990, IRC:SP:19, IRC:9-2022)
 */

const DEFAULT_META_STANDARDS = [
  { code: "IRC64_1990", name: "IRC:64-1990 (Rural / Highway)", description: "Rural highways & expressways" },
  { code: "IRC106_1990_5PCT", name: "IRC:106-1990 (Urban 5% Share)", description: "Urban roads with ~5% class share" },
  { code: "IRC106_1990_10PCT", name: "IRC:106-1990 (Urban >=10% Share)", description: "Urban roads with >=10% class share" },
];

const DEFAULT_META_CLASSES = [
  { code: "2W", label: "Two-Wheeler (Motorcycle/Scooter)", short_label: "2W", pcu_irc64: 0.5, pcu_irc106_5: 0.5, pcu_irc106_10: 0.75, commercial: false, heavy: false },
  { code: "3W_AUTO", label: "Three-Wheeler (Auto Rickshaw)", short_label: "3W Auto", pcu_irc64: 1.0, pcu_irc106_5: 1.2, pcu_irc106_10: 2.0, commercial: true, heavy: false },
  { code: "E_RICKSHAW", label: "E-Rickshaw / Toto", short_label: "E-Rick", pcu_irc64: 1.0, pcu_irc106_5: 1.2, pcu_irc106_10: 2.0, commercial: true, heavy: false },
  { code: "CAR_JEEP", label: "Car / Jeep / Van / Taxi", short_label: "Car/Jeep", pcu_irc64: 1.0, pcu_irc106_5: 1.0, pcu_irc106_10: 1.0, commercial: false, heavy: false },
  { code: "LCV", label: "Light Commercial Vehicle (LCV)", short_label: "LCV", pcu_irc64: 1.5, pcu_irc106_5: 1.4, pcu_irc106_10: 2.0, commercial: true, heavy: false },
  { code: "MINI_BUS", label: "Mini Bus", short_label: "Mini Bus", pcu_irc64: 1.5, pcu_irc106_5: 1.5, pcu_irc106_10: 2.0, commercial: true, heavy: true },
  { code: "BUS", label: "Standard Bus", short_label: "Bus", pcu_irc64: 3.0, pcu_irc106_5: 2.2, pcu_irc106_10: 3.7, commercial: true, heavy: true },
  { code: "TRUCK_2A", label: "2-Axle Rigid Truck", short_label: "2A Truck", pcu_irc64: 3.0, pcu_irc106_5: 2.2, pcu_irc106_10: 3.7, commercial: true, heavy: true },
  { code: "TRUCK_3A", label: "3-Axle Rigid Truck", short_label: "3A Truck", pcu_irc64: 3.0, pcu_irc106_5: 2.2, pcu_irc106_10: 3.7, commercial: true, heavy: true },
  { code: "MAV", label: "Multi-Axle Vehicle (MAV / Trailer)", short_label: "MAV", pcu_irc64: 4.5, pcu_irc106_5: 4.0, pcu_irc106_10: 5.0, commercial: true, heavy: true },
  { code: "TRACTOR", label: "Agricultural Tractor", short_label: "Tractor", pcu_irc64: 1.5, pcu_irc106_5: 4.0, pcu_irc106_10: 5.0, commercial: true, heavy: true },
  { code: "TRACTOR_TRAILER", label: "Tractor with Trailer", short_label: "Trac+Trl", pcu_irc64: 4.5, pcu_irc106_5: 4.0, pcu_irc106_10: 5.0, commercial: true, heavy: true },
  { code: "BICYCLE", label: "Bicycle", short_label: "Bicycle", pcu_irc64: 0.5, pcu_irc106_5: 0.4, pcu_irc106_10: 0.5, commercial: false, heavy: false },
  { code: "CYCLE_RICKSHAW", label: "Cycle Rickshaw", short_label: "Cyc Rick", pcu_irc64: 2.0, pcu_irc106_5: 1.5, pcu_irc106_10: 2.0, commercial: false, heavy: false },
  { code: "ANIMAL_HAND_CART", label: "Animal / Hand Cart", short_label: "Cart", pcu_irc64: 6.0, pcu_irc106_5: 2.0, pcu_irc106_10: 3.0, commercial: false, heavy: false },
];

const state = {
  meta: {
    standards: [...DEFAULT_META_STANDARDS],
    classes: [...DEFAULT_META_CLASSES],
    classByCode: Object.fromEntries(DEFAULT_META_CLASSES.map((c) => [c.code, c])),
  },
  surveys: [],
  activeSurveyId: null,
  survey: null,
  runtime: null,
  metrics: null,
  activeTab: "lines",

  // Tab 1: Counting Line Setup
  lines: [],
  linesDirty: false,
  frameImg: null,
  frameLoaded: false,
  frameLoadSurveyId: null,
  dragging: false,
  dragStart: null,
  dragCurrent: null,

  // Tab 2: Live preview
  previewVisible: true,
  previewStreamUrl: "",

  // Tab 3: Hourly chart
  chartMode: "vehicles",
  chartHitRegions: [],

  // Tab 4: QC Audit
  qc: {
    limit: 50,
    offset: 0,
    total: 0,
    items: [],
    ircClass: "",
    direction: "",
    loading: false,
  },

  // Live transport
  ws: null,
  wsConnected: false,
  wsReconnectTimer: null,
  pollTimer: null,
};

// ---------------------------------------------------------------------------
// DOM Helpers (Safe construction — never injects untrusted HTML)
// ---------------------------------------------------------------------------

const $ = (id) => document.getElementById(id);

function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "className") {
      node.className = String(v);
    } else if (k === "textContent") {
      node.textContent = String(v);
    } else if (k === "dataset" && typeof v === "object") {
      for (const [dk, dv] of Object.entries(v)) {
        node.dataset[dk] = String(dv);
      }
    } else if (k.startsWith("on") && typeof v === "function") {
      node.addEventListener(k.slice(2).toLowerCase(), v);
    } else if (v === true) {
      node.setAttribute(k, "");
    } else {
      node.setAttribute(k, String(v));
    }
  }
  for (const child of children) {
    if (child === null || child === undefined || child === false) continue;
    if (typeof child === "string" || typeof child === "number") {
      node.appendChild(document.createTextNode(String(child)));
    } else {
      node.appendChild(child);
    }
  }
  return node;
}

function clearEl(node) {
  while (node.firstChild) {
    node.removeChild(node.firstChild);
  }
}

function showToast(message, type = "info") {
  const region = $("toast-region");
  if (!region) return;
  const toast = el("div", {
    className: `toast toast-${type}`,
    textContent: message,
  });
  region.appendChild(toast);
  window.setTimeout(() => {
    toast.remove();
  }, 4200);
}

// ---------------------------------------------------------------------------
// Formatting Utilities
// ---------------------------------------------------------------------------

function fmtInt(n) {
  const num = Number(n);
  if (!Number.isFinite(num)) return "0";
  return Math.round(num).toLocaleString("en-IN");
}

function fmtFloat(n, digits = 2) {
  const num = Number(n);
  if (!Number.isFinite(num)) return (0).toFixed(digits);
  return num.toLocaleString("en-IN", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
}

function fmtPct(n, digits = 1) {
  const num = Number(n);
  if (!Number.isFinite(num)) return `${(0).toFixed(digits)}%`;
  return `${num.toFixed(digits)}%`;
}

function fmtDuration(seconds) {
  const s = Number(seconds);
  if (!Number.isFinite(s) || s <= 0) return "—";
  const total = Math.round(s);
  const hrs = Math.floor(total / 3600);
  const mins = Math.floor((total % 3600) / 60);
  const secs = total % 60;
  if (hrs > 0) return `${hrs}h ${String(mins).padStart(2, "0")}m`;
  if (mins > 0) return `${mins}m ${String(secs).padStart(2, "0")}s`;
  return `${secs}s`;
}

function fmtTimestamp(iso) {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return String(iso);
  const yyyy = d.getFullYear();
  const mm = String(d.getMonth() + 1).padStart(2, "0");
  const dd = String(d.getDate()).padStart(2, "0");
  const hh = String(d.getHours()).padStart(2, "0");
  const mi = String(d.getMinutes()).padStart(2, "0");
  const ss = String(d.getSeconds()).padStart(2, "0");
  return `${yyyy}-${mm}-${dd} ${hh}:${mi}:${ss}`;
}

function getDefaultLocalDateTimeValue() {
  const now = new Date();
  now.setMinutes(0, 0, 0);
  const offsetMs = now.getTimezoneOffset() * 60000;
  const local = new Date(now.getTime() - offsetMs);
  return local.toISOString().slice(0, 16);
}

function basename(filePath) {
  if (!filePath) return "—";
  const parts = String(filePath).split(/[\\/]/);
  return parts[parts.length - 1] || String(filePath);
}

function clamp01(v) {
  return Math.max(0, Math.min(1, v));
}

function getEffectiveStatus(survey, runtime) {
  const raw = (runtime && runtime.status) || (survey && survey.status) || "idle";
  const norm = String(raw).toLowerCase();
  if (norm === "created" || norm === "ready") return "idle";
  return norm;
}

function getStandardPcuFactor(cls, standardCode) {
  if (!cls) return 1.0;
  const std = String(standardCode || "IRC64_1990").toUpperCase();
  if (std === "IRC106_1990_5PCT") return Number(cls.pcu_irc106_5 ?? cls.pcu_irc64 ?? 1.0);
  if (std === "IRC106_1990_10PCT") return Number(cls.pcu_irc106_10 ?? cls.pcu_irc64 ?? 1.0);
  return Number(cls.pcu_irc64 ?? 1.0);
}

// ---------------------------------------------------------------------------
// API Client
// ---------------------------------------------------------------------------

async function apiFetch(url, options = {}) {
  const opts = { ...options };
  if (opts.body && typeof opts.body === "object" && !(opts.body instanceof FormData)) {
    opts.headers = { "Content-Type": "application/json", ...(opts.headers || {}) };
    opts.body = JSON.stringify(opts.body);
  }
  const resp = await fetch(url, opts);
  const contentType = resp.headers.get("content-type") || "";
  let data = null;
  if (contentType.includes("application/json")) {
    data = await resp.json();
  } else {
    data = await resp.text();
  }
  if (!resp.ok) {
    const detail =
      (data && typeof data === "object" && (data.detail || data.message)) ||
      (typeof data === "string" && data) ||
      `HTTP ${resp.status}`;
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  return data;
}

// ---------------------------------------------------------------------------
// Boot & Survey Management
// ---------------------------------------------------------------------------

async function loadMeta() {
  try {
    const data = await apiFetch("/api/meta");
    if (Array.isArray(data.standards) && data.standards.length > 0) {
      state.meta.standards = data.standards;
    }
    if (Array.isArray(data.classes) && data.classes.length > 0) {
      state.meta.classes = data.classes;
      state.meta.classByCode = Object.fromEntries(data.classes.map((c) => [c.code, c]));
    }
  } catch (err) {
    console.warn("Using built-in IRC metadata fallback:", err);
  }
  populateMetaDropdowns();
}

function populateMetaDropdowns() {
  const stdSelect = $("ns-standard");
  if (stdSelect) {
    const prev = stdSelect.value || "IRC64_1990";
    clearEl(stdSelect);
    for (const s of state.meta.standards) {
      const label = s.name ? `${s.code} — ${s.name}` : s.code;
      stdSelect.appendChild(el("option", { value: s.code, textContent: label }));
    }
    stdSelect.value = prev;
  }

  const qcClassSelect = $("qc-filter-class");
  if (qcClassSelect) {
    const prev = qcClassSelect.value || "";
    clearEl(qcClassSelect);
    qcClassSelect.appendChild(el("option", { value: "", textContent: "All 15 Classes" }));
    for (const c of state.meta.classes) {
      qcClassSelect.appendChild(
        el("option", { value: c.code, textContent: `${c.code} — ${c.short_label || c.label}` })
      );
    }
    qcClassSelect.value = prev;
  }
}

async function refreshSurveyList(preferredId = null) {
  try {
    const data = await apiFetch("/api/surveys");
    state.surveys = Array.isArray(data.surveys) ? data.surveys : [];
    renderSurveySelect();

    const targetId =
      preferredId ||
      (state.activeSurveyId && state.surveys.some((s) => s.id === state.activeSurveyId)
        ? state.activeSurveyId
        : state.surveys[0]?.id || null);

    if (targetId && targetId !== state.activeSurveyId) {
      await selectSurvey(targetId);
    } else if (!targetId) {
      state.activeSurveyId = null;
      state.survey = null;
      state.runtime = null;
      state.metrics = null;
      disconnectLiveTransport();
      updateEmptyAndPanelsVisibility();
      updateHeaderControls();
    }
  } catch (err) {
    showToast(`Failed to load surveys: ${err.message}`, "error");
  }
}

function renderSurveySelect() {
  const select = $("survey-select");
  if (!select) return;
  clearEl(select);

  if (state.surveys.length === 0) {
    select.appendChild(el("option", { value: "", textContent: "No surveys yet — create or run demo" }));
    select.value = "";
    return;
  }

  for (const s of state.surveys) {
    const status = getEffectiveStatus(s, s.runtime);
    const countPart = typeof s.total_vehicles === "number" ? ` (${fmtInt(s.total_vehicles)} veh)` : "";
    const label = `${s.name}${countPart} [${status.toUpperCase()}]`;
    select.appendChild(el("option", { value: s.id, textContent: label }));
  }

  if (state.activeSurveyId) {
    select.value = state.activeSurveyId;
  }
}

async function selectSurvey(surveyId) {
  if (!surveyId) return;
  state.activeSurveyId = surveyId;
  state.linesDirty = false;
  state.qc.offset = 0;

  const select = $("survey-select");
  if (select) select.value = surveyId;

  disconnectLiveTransport();
  stopPreviewStream();

  try {
    const payload = await apiFetch(`/api/surveys/${encodeURIComponent(surveyId)}/stats`);
    applyStatsPayload(payload, { forceLinesSync: true });
    updateEmptyAndPanelsVisibility();
    connectLiveTransport(surveyId);
    loadFirstFrame(surveyId);
    if (state.activeTab === "live") {
      syncPreviewStream();
    } else if (state.activeTab === "qc") {
      await loadQcCrossings();
    } else if (state.activeTab === "analysis") {
      renderHourlyChart();
    }
  } catch (err) {
    showToast(`Error loading survey: ${err.message}`, "error");
  }
}

function applyStatsPayload(payload, opts = {}) {
  if (!payload) return;
  if (payload.survey) state.survey = payload.survey;
  if (payload.runtime) state.runtime = payload.runtime;
  if (payload.metrics) state.metrics = payload.metrics;

  if (state.survey && (!state.linesDirty || opts.forceLinesSync)) {
    const srcLines = Array.isArray(state.survey.lines) ? state.survey.lines : [];
    state.lines = srcLines.map((ln, idx) => ({
      id: ln.id || `line-${idx + 1}`,
      name: ln.name || `Line ${idx + 1}`,
      x1: Number(ln.x1 ?? 0.1),
      y1: Number(ln.y1 ?? 0.5),
      x2: Number(ln.x2 ?? 0.9),
      y2: Number(ln.y2 ?? 0.5),
      flip_direction: Boolean(ln.flip_direction),
    }));
    const upInput = $("input-dir-up");
    const downInput = $("input-dir-down");
    if (upInput && document.activeElement !== upInput) {
      upInput.value = state.survey.direction_up_label || "Up (Dir A)";
    }
    if (downInput && document.activeElement !== downInput) {
      downInput.value = state.survey.direction_down_label || "Down (Dir B)";
    }
    renderLinesList();
    drawLineCanvas();
  }

  // Keep active survey option counts/status fresh in dropdown
  if (state.survey && state.metrics) {
    const idx = state.surveys.findIndex((s) => s.id === state.survey.id);
    if (idx >= 0) {
      state.surveys[idx] = {
        ...state.surveys[idx],
        ...state.survey,
        runtime: state.runtime,
        total_vehicles: state.metrics.total_vehicles,
        total_pcu: state.metrics.total_pcu,
      };
      renderSurveySelect();
    }
  }

  updateHeaderControls();
  renderLiveMonitor();
  renderAnalysisTab();
}

function updateEmptyAndPanelsVisibility() {
  const hasSurvey = Boolean(state.activeSurveyId && state.survey);
  $("empty-state").hidden = hasSurvey;
  $("survey-meta-strip").hidden = !hasSurvey;

  const panels = {
    lines: $("panel-lines"),
    live: $("panel-live"),
    analysis: $("panel-analysis"),
    qc: $("panel-qc"),
  };
  for (const [key, panel] of Object.entries(panels)) {
    if (!panel) continue;
    panel.hidden = !hasSurvey || state.activeTab !== key;
  }
}

function updateHeaderControls() {
  const hasSurvey = Boolean(state.activeSurveyId && state.survey);
  $("btn-download-excel").disabled = !hasSurvey;

  const status = hasSurvey ? getEffectiveStatus(state.survey, state.runtime) : "idle";
  const pill = $("status-pill");
  const pillText = $("status-pill-text");
  if (pill && pillText) {
    pill.className = `status-pill status-${status}`;
    pillText.textContent = status;
  }

  if (hasSurvey) {
    const s = state.survey;
    $("meta-location").textContent = s.location || "Unspecified Station";
    $("meta-standard").textContent = s.irc_standard || "IRC64_1990";
    const rt = state.runtime || {};
    const engineLabel = rt.detector_backend || rt.detector_name || s.model_name || "auto";
    $("meta-model").textContent = `Engine: ${engineLabel} · Stride ${s.frame_stride || 1}x`;
    $("legend-up-text").textContent = s.direction_up_label || "UP Direction";
    $("legend-down-text").textContent = s.direction_down_label || "DOWN Direction";
  }
}

// ---------------------------------------------------------------------------
// Live Transport: WebSocket with 2-Second Polling Fallback
// ---------------------------------------------------------------------------

function disconnectLiveTransport() {
  if (state.wsReconnectTimer) {
    window.clearTimeout(state.wsReconnectTimer);
    state.wsReconnectTimer = null;
  }
  if (state.pollTimer) {
    window.clearInterval(state.pollTimer);
    state.pollTimer = null;
  }
  if (state.ws) {
    try {
      state.ws.onclose = null;
      state.ws.onerror = null;
      state.ws.onmessage = null;
      state.ws.close();
    } catch (_) {
      // ignore close errors
    }
    state.ws = null;
  }
  state.wsConnected = false;
  updateConnectionChip("Standby");
}

function updateConnectionChip(text) {
  const chip = $("meta-connection");
  if (chip) chip.textContent = text;
}

function startPollingFallback(surveyId) {
  if (state.pollTimer) return;
  updateConnectionChip("Polling 2s");
  state.pollTimer = window.setInterval(async () => {
    if (state.activeSurveyId !== surveyId || state.wsConnected) return;
    try {
      const payload = await apiFetch(`/api/surveys/${encodeURIComponent(surveyId)}/stats`);
      applyStatsPayload(payload);
    } catch (_) {
      // keep polling quietly
    }
  }, 2000);
}

function stopPollingFallback() {
  if (state.pollTimer) {
    window.clearInterval(state.pollTimer);
    state.pollTimer = null;
  }
}

function connectLiveTransport(surveyId) {
  if (!surveyId) return;
  const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
  const wsUrl = `${proto}//${window.location.host}/api/surveys/${encodeURIComponent(surveyId)}/ws`;

  try {
    const ws = new WebSocket(wsUrl);
    state.ws = ws;

    ws.onopen = () => {
      if (state.activeSurveyId !== surveyId) {
        ws.close();
        return;
      }
      state.wsConnected = true;
      stopPollingFallback();
      updateConnectionChip("Live WS");
    };

    ws.onmessage = (event) => {
      if (state.activeSurveyId !== surveyId) return;
      try {
        const payload = JSON.parse(event.data);
        applyStatsPayload(payload);
      } catch (err) {
        console.warn("Malformed WS payload:", err);
      }
    };

    ws.onerror = () => {
      state.wsConnected = false;
      startPollingFallback(surveyId);
    };

    ws.onclose = () => {
      state.wsConnected = false;
      if (state.activeSurveyId !== surveyId) return;
      startPollingFallback(surveyId);
      state.wsReconnectTimer = window.setTimeout(() => {
        if (state.activeSurveyId === surveyId && !state.wsConnected) {
          connectLiveTransport(surveyId);
        }
      }, 4000);
    };
  } catch (_) {
    startPollingFallback(surveyId);
  }
}

// ---------------------------------------------------------------------------
// Tab Navigation (Accessible Roving Keyboard + Panels)
// ---------------------------------------------------------------------------

function switchTab(tabKey, { focusTab = false } = {}) {
  state.activeTab = tabKey;
  const tabBtns = Array.from(document.querySelectorAll('.tab-btn[role="tab"]'));
  for (const btn of tabBtns) {
    const active = btn.dataset.tab === tabKey;
    btn.setAttribute("aria-selected", active ? "true" : "false");
    btn.tabIndex = active ? 0 : -1;
    if (active && focusTab) btn.focus();
  }

  updateEmptyAndPanelsVisibility();

  if (!state.activeSurveyId) return;

  if (tabKey === "lines") {
    stopPreviewStream();
    if (state.frameLoadSurveyId !== state.activeSurveyId) {
      loadFirstFrame(state.activeSurveyId);
    } else {
      drawLineCanvas();
    }
  } else if (tabKey === "live") {
    syncPreviewStream();
    renderLiveMonitor();
  } else if (tabKey === "analysis") {
    stopPreviewStream();
    renderAnalysisTab();
    window.requestAnimationFrame(() => renderHourlyChart());
  } else if (tabKey === "qc") {
    stopPreviewStream();
    loadQcCrossings();
  }
}

function setupTabs() {
  const tabBtns = Array.from(document.querySelectorAll('.tab-btn[role="tab"]'));
  for (const btn of tabBtns) {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
    btn.addEventListener("keydown", (e) => {
      const idx = tabBtns.indexOf(btn);
      let nextIdx = null;
      if (e.key === "ArrowRight") nextIdx = (idx + 1) % tabBtns.length;
      else if (e.key === "ArrowLeft") nextIdx = (idx - 1 + tabBtns.length) % tabBtns.length;
      else if (e.key === "Home") nextIdx = 0;
      else if (e.key === "End") nextIdx = tabBtns.length - 1;
      if (nextIdx !== null) {
        e.preventDefault();
        switchTab(tabBtns[nextIdx].dataset.tab, { focusTab: true });
      }
    });
  }
}

// ---------------------------------------------------------------------------
// Tab 1: Counting Line Setup (Interactive Canvas + Controls)
// ---------------------------------------------------------------------------

function loadFirstFrame(surveyId) {
  if (!surveyId) return;
  state.frameLoadSurveyId = surveyId;
  state.frameLoaded = false;

  const overlay = $("canvas-empty-overlay");
  const msg = $("canvas-overlay-msg");
  if (overlay && msg) {
    msg.textContent = "Loading video frame 0...";
    overlay.hidden = false;
  }

  const img = new Image();
  img.onload = () => {
    if (state.activeSurveyId !== surveyId) return;
    state.frameImg = img;
    state.frameLoaded = true;
    const canvas = $("line-canvas");
    if (canvas && img.naturalWidth > 0 && img.naturalHeight > 0) {
      canvas.width = img.naturalWidth;
      canvas.height = img.naturalHeight;
    }
    if (overlay) overlay.hidden = true;
    drawLineCanvas();
  };
  img.onerror = () => {
    if (state.activeSurveyId !== surveyId) return;
    state.frameImg = null;
    state.frameLoaded = false;
    if (overlay && msg) {
      msg.textContent = "Unable to decode video frame 0. You can still draw normalized counting lines.";
      overlay.hidden = false;
    }
    drawLineCanvas();
  };
  img.src = `/api/surveys/${encodeURIComponent(surveyId)}/first-frame?t=${Date.now()}`;
}

function getCanvasNormalizedCoords(canvas, clientX, clientY) {
  const rect = canvas.getBoundingClientRect();
  const nx = clamp01((clientX - rect.left) / Math.max(1, rect.width));
  const ny = clamp01((clientY - rect.top) / Math.max(1, rect.height));
  return { x: Number(nx.toFixed(4)), y: Number(ny.toFixed(4)) };
}

function drawArrowWithLabel(ctx, mx, my, ux, uy, length, color, labelText, scale) {
  const tipX = mx + ux * length;
  const tipY = my + uy * length;
  const headLen = 13 * scale;
  const angle = Math.atan2(uy, ux);

  // Dark outline halo for daylight & night visibility
  ctx.save();
  ctx.lineCap = "round";
  ctx.lineJoin = "round";

  ctx.strokeStyle = "rgba(15, 23, 42, 0.85)";
  ctx.lineWidth = 6.5 * scale;
  ctx.beginPath();
  ctx.moveTo(mx, my);
  ctx.lineTo(tipX, tipY);
  ctx.stroke();

  ctx.strokeStyle = color;
  ctx.lineWidth = 3.5 * scale;
  ctx.beginPath();
  ctx.moveTo(mx, my);
  ctx.lineTo(tipX, tipY);
  ctx.stroke();

  // Arrowhead
  ctx.fillStyle = color;
  ctx.strokeStyle = "rgba(15, 23, 42, 0.9)";
  ctx.lineWidth = 1.6 * scale;
  ctx.beginPath();
  ctx.moveTo(tipX, tipY);
  ctx.lineTo(tipX - headLen * Math.cos(angle - Math.PI / 6), tipY - headLen * Math.sin(angle - Math.PI / 6));
  ctx.lineTo(tipX - headLen * Math.cos(angle + Math.PI / 6), tipY - headLen * Math.sin(angle + Math.PI / 6));
  ctx.closePath();
  ctx.fill();
  ctx.stroke();

  // Pill Label
  const labelDist = length + 20 * scale;
  const lx = mx + ux * labelDist;
  const ly = my + uy * labelDist;
  const fontSize = Math.max(11, Math.round(12 * scale));
  ctx.font = `700 ${fontSize}px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace`;
  const textMetrics = ctx.measureText(labelText);
  const padX = 7 * scale;
  const boxW = textMetrics.width + padX * 2;
  const boxH = fontSize + 8 * scale;

  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.roundRect(lx - boxW / 2, ly - boxH / 2, boxW, boxH, 5 * scale);
  ctx.fill();
  ctx.strokeStyle = "rgba(15, 23, 42, 0.85)";
  ctx.lineWidth = 1.2 * scale;
  ctx.stroke();

  ctx.fillStyle = "#ffffff";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(labelText, lx, ly + 0.5 * scale);
  ctx.restore();
}

function drawSingleCountingLine(ctx, ln, w, h, { isPreview = false, upShort = "UP", downShort = "DOWN" } = {}) {
  const x1 = ln.x1 * w;
  const y1 = ln.y1 * h;
  const x2 = ln.x2 * w;
  const y2 = ln.y2 * h;
  const dx = x2 - x1;
  const dy = y2 - y1;
  const len = Math.hypot(dx, dy);
  if (len < 4) return;

  const scale = Math.max(0.8, Math.min(1.6, w / 960));

  ctx.save();
  // Dark halo
  ctx.strokeStyle = "rgba(15, 23, 42, 0.9)";
  ctx.lineWidth = (isPreview ? 6 : 7.5) * scale;
  ctx.lineCap = "round";
  if (isPreview) ctx.setLineDash([10 * scale, 6 * scale]);
  ctx.beginPath();
  ctx.moveTo(x1, y1);
  ctx.lineTo(x2, y2);
  ctx.stroke();

  // Main line
  ctx.strokeStyle = isPreview ? "#facc15" : "#38bdf8";
  ctx.lineWidth = (isPreview ? 3.2 : 4) * scale;
  ctx.beginPath();
  ctx.moveTo(x1, y1);
  ctx.lineTo(x2, y2);
  ctx.stroke();
  ctx.setLineDash([]);

  // Endpoints
  for (const [px, py] of [[x1, y1], [x2, y2]]) {
    ctx.beginPath();
    ctx.arc(px, py, 6.5 * scale, 0, Math.PI * 2);
    ctx.fillStyle = "#ffffff";
    ctx.fill();
    ctx.lineWidth = 2.5 * scale;
    ctx.strokeStyle = "#0f172a";
    ctx.stroke();
  }

  // Exact normal matching backend tracker.py:
  // For line vector (dx, dy), motion vector (nx, ny) yields cp = dx*ny - dy*nx.
  // With n_up = (dy/len, -dx/len), cp = -len < 0 => "UP". Inverted when flip_direction is true.
  const sign = ln.flip_direction ? -1 : 1;
  const upUx = (dy / len) * sign;
  const upUy = (-dx / len) * sign;
  const downUx = -upUx;
  const downUy = -upUy;

  const mx = (x1 + x2) / 2;
  const my = (y1 + y2) / 2;
  const arrowLen = Math.max(32, Math.min(54, h * 0.085));

  drawArrowWithLabel(ctx, mx, my, upUx, upUy, arrowLen, "#059669", upShort, scale);
  drawArrowWithLabel(ctx, mx, my, downUx, downUy, arrowLen, "#d97706", downShort, scale);

  // Line Name Badge near P1
  if (!isPreview && ln.name) {
    const fontSize = Math.max(11, Math.round(12 * scale));
    ctx.font = `700 ${fontSize}px "Inter", "Segoe UI", system-ui, sans-serif`;
    const metrics = ctx.measureText(ln.name);
    const padX = 8 * scale;
    const boxW = metrics.width + padX * 2;
    const boxH = fontSize + 8 * scale;
    const bx = Math.max(8, Math.min(w - boxW - 8, x1 + 10 * scale));
    const by = Math.max(8, Math.min(h - boxH - 8, y1 - boxH - 8 * scale));

    ctx.fillStyle = "rgba(15, 23, 42, 0.9)";
    ctx.beginPath();
    ctx.roundRect(bx, by, boxW, boxH, 5 * scale);
    ctx.fill();
    ctx.strokeStyle = "#38bdf8";
    ctx.lineWidth = 1.2 * scale;
    ctx.stroke();

    ctx.fillStyle = "#f8fafc";
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ctx.fillText(ln.name, bx + padX, by + boxH / 2);
  }
  ctx.restore();
}

function drawLineCanvas() {
  const canvas = $("line-canvas");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  const w = canvas.width;
  const h = canvas.height;

  ctx.clearRect(0, 0, w, h);

  if (state.frameLoaded && state.frameImg) {
    ctx.drawImage(state.frameImg, 0, 0, w, h);
  } else {
    // Clean engineering grid fallback
    ctx.fillStyle = "#0f172a";
    ctx.fillRect(0, 0, w, h);
    ctx.strokeStyle = "rgba(148, 163, 184, 0.14)";
    ctx.lineWidth = 1;
    for (let x = 0; x < w; x += 60) {
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, h);
      ctx.stroke();
    }
    for (let y = 0; y < h; y += 60) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(w, y);
      ctx.stroke();
    }
  }

  const upShort = "UP";
  const downShort = "DOWN";

  for (const ln of state.lines) {
    drawSingleCountingLine(ctx, ln, w, h, { isPreview: false, upShort, downShort });
  }

  if (state.dragging && state.dragStart && state.dragCurrent) {
    drawSingleCountingLine(
      ctx,
      {
        name: "New Line",
        x1: state.dragStart.x,
        y1: state.dragStart.y,
        x2: state.dragCurrent.x,
        y2: state.dragCurrent.y,
        flip_direction: false,
      },
      w,
      h,
      { isPreview: true, upShort, downShort }
    );
  }
}

function renderLinesList() {
  const container = $("lines-list");
  const countEl = $("lines-count");
  if (!container) return;
  clearEl(container);
  if (countEl) countEl.textContent = String(state.lines.length);

  if (state.lines.length === 0) {
    container.appendChild(
      el("div", {
        className: "mono-muted",
        textContent: "No counting lines yet. Click and drag across the carriageway or click Reset Center Line.",
      })
    );
    return;
  }

  state.lines.forEach((ln, index) => {
    const nameInput = el("input", {
      type: "text",
      className: "line-name-input",
      value: ln.name,
      maxlength: "100",
      "aria-label": `Line ${index + 1} name`,
      onInput: (e) => {
        ln.name = e.target.value;
        state.linesDirty = true;
        drawLineCanvas();
      },
    });

    const coordsText = `(${ln.x1.toFixed(3)}, ${ln.y1.toFixed(3)}) -> (${ln.x2.toFixed(3)}, ${ln.y2.toFixed(3)})`;

    const flipBtn = el("button", {
      type: "button",
      className: "btn btn-secondary btn-xs",
      textContent: "Flip Direction",
      onClick: () => {
        ln.flip_direction = !ln.flip_direction;
        state.linesDirty = true;
        renderLinesList();
        drawLineCanvas();
      },
    });

    const delBtn = el("button", {
      type: "button",
      className: "btn btn-danger btn-xs",
      textContent: "Delete",
      onClick: () => {
        state.lines.splice(index, 1);
        state.linesDirty = true;
        renderLinesList();
        drawLineCanvas();
      },
    });

    const item = el(
      "div",
      { className: "line-item" },
      el("div", { className: "line-item-top" }, nameInput),
      el("div", { className: "line-coords", textContent: coordsText }),
      el(
        "div",
        { className: "line-item-actions" },
        el("span", {
          className: "line-dir-hint",
          textContent: ln.flip_direction ? "Direction: Flipped" : "Direction: Standard",
        }),
        el("div", { className: "line-btn-group" }, flipBtn, delBtn)
      )
    );
    container.appendChild(item);
  });
}

function setupLineCanvasInteractions() {
  const canvas = $("line-canvas");
  if (!canvas) return;

  canvas.addEventListener("pointerdown", (e) => {
    if (!state.activeSurveyId || e.button !== 0) return;
    canvas.setPointerCapture(e.pointerId);
    const pt = getCanvasNormalizedCoords(canvas, e.clientX, e.clientY);
    state.dragging = true;
    state.dragStart = pt;
    state.dragCurrent = pt;
    drawLineCanvas();
  });

  canvas.addEventListener("pointermove", (e) => {
    const pt = getCanvasNormalizedCoords(canvas, e.clientX, e.clientY);
    const coordEl = $("canvas-cursor-coords");
    if (coordEl) {
      coordEl.textContent = `x: ${pt.x.toFixed(3)}, y: ${pt.y.toFixed(3)}`;
    }
    if (!state.dragging) return;
    state.dragCurrent = pt;
    drawLineCanvas();
  });

  const finishDrag = (e) => {
    if (!state.dragging) return;
    const endPt = getCanvasNormalizedCoords(canvas, e.clientX, e.clientY);
    const startPt = state.dragStart;
    state.dragging = false;
    state.dragStart = null;
    state.dragCurrent = null;

    if (startPt) {
      const distNorm = Math.hypot(endPt.x - startPt.x, endPt.y - startPt.y);
      if (distNorm >= 0.03) {
        if (state.lines.length >= 12) {
          showToast("Maximum 12 counting lines allowed per survey.", "warn");
        } else {
          const nextNum = state.lines.length + 1;
          state.lines.push({
            id: `line-${Date.now().toString(36)}-${nextNum}`,
            name: `Screenline ${nextNum}`,
            x1: startPt.x,
            y1: startPt.y,
            x2: endPt.x,
            y2: endPt.y,
            flip_direction: false,
          });
          state.linesDirty = true;
          renderLinesList();
        }
      }
    }
    drawLineCanvas();
  };

  canvas.addEventListener("pointerup", finishDrag);
  canvas.addEventListener("pointercancel", () => {
    state.dragging = false;
    state.dragStart = null;
    state.dragCurrent = null;
    drawLineCanvas();
  });

  $("btn-reset-center-line").addEventListener("click", () => {
    state.lines = [
      {
        id: "line-1",
        name: "Main Screenline",
        x1: 0.08,
        y1: 0.52,
        x2: 0.92,
        y2: 0.52,
        flip_direction: false,
      },
    ];
    state.linesDirty = true;
    renderLinesList();
    drawLineCanvas();
    showToast("Reset to default horizontal center counting line.", "info");
  });

  $("btn-clear-lines").addEventListener("click", () => {
    if (state.lines.length <= 1) {
      showToast("At least one counting line is required.", "warn");
      return;
    }
    state.lines = [state.lines[0]];
    state.linesDirty = true;
    renderLinesList();
    drawLineCanvas();
  });

  $("btn-reload-frame").addEventListener("click", () => {
    if (state.activeSurveyId) loadFirstFrame(state.activeSurveyId);
  });

  const syncLabels = () => {
    state.linesDirty = true;
    const upVal = $("input-dir-up").value.trim() || "UP Direction";
    const downVal = $("input-dir-down").value.trim() || "DOWN Direction";
    $("legend-up-text").textContent = upVal;
    $("legend-down-text").textContent = downVal;
  };
  $("input-dir-up").addEventListener("input", syncLabels);
  $("input-dir-down").addEventListener("input", syncLabels);

  $("btn-save-lines").addEventListener("click", () => saveCountingLines({ startAfter: false }));
  $("btn-save-and-start").addEventListener("click", () => saveCountingLines({ startAfter: true }));
}

async function saveCountingLines({ startAfter = false } = {}) {
  if (!state.activeSurveyId) return;
  if (state.lines.length === 0) {
    showToast("Draw at least one counting line before saving.", "error");
    return;
  }

  const sanitizedLines = state.lines.map((ln, idx) => ({
    id: String(ln.id || `line-${idx + 1}`).slice(0, 64),
    name: String(ln.name || `Line ${idx + 1}`).trim() || `Line ${idx + 1}`,
    x1: clamp01(Number(ln.x1)),
    y1: clamp01(Number(ln.y1)),
    x2: clamp01(Number(ln.x2)),
    y2: clamp01(Number(ln.y2)),
    flip_direction: Boolean(ln.flip_direction),
  }));

  const direction_up_label = $("input-dir-up").value.trim() || "Up (Dir A)";
  const direction_down_label = $("input-dir-down").value.trim() || "Down (Dir B)";

  const saveBtn = $("btn-save-lines");
  const startBtn = $("btn-save-and-start");
  saveBtn.disabled = true;
  startBtn.disabled = true;

  try {
    const res = await apiFetch(`/api/surveys/${encodeURIComponent(state.activeSurveyId)}/lines`, {
      method: "PUT",
      body: {
        lines: sanitizedLines,
        direction_up_label,
        direction_down_label,
      },
    });
    if (res.survey) state.survey = res.survey;
    state.linesDirty = false;
    updateHeaderControls();

    if (startAfter) {
      await sendSurveyControl("start");
      showToast("Counting lines saved & processing started!", "success");
      switchTab("live");
    } else {
      showToast("Counting lines & direction labels saved.", "success");
    }
  } catch (err) {
    showToast(`Failed to save lines: ${err.message}`, "error");
  } finally {
    saveBtn.disabled = false;
    startBtn.disabled = false;
  }
}

// ---------------------------------------------------------------------------
// Tab 2: Live Monitor, Batch Controls, MJPEG Preview & 15-Class IRC Table
// ---------------------------------------------------------------------------

async function sendSurveyControl(action) {
  if (!state.activeSurveyId) return;
  try {
    const res = await apiFetch(
      `/api/surveys/${encodeURIComponent(state.activeSurveyId)}/${action}`,
      { method: "POST" }
    );
    if (res.runtime) {
      state.runtime = res.runtime;
    }
    const payload = await apiFetch(`/api/surveys/${encodeURIComponent(state.activeSurveyId)}/stats`);
    applyStatsPayload(payload);
    if (state.activeTab === "live") {
      syncPreviewStream();
    }
    showToast(`Survey ${action} command accepted.`, "success");
  } catch (err) {
    showToast(`Failed to ${action} survey: ${err.message}`, "error");
  }
}

function stopPreviewStream() {
  const img = $("live-preview-img");
  if (img) {
    img.hidden = true;
    if (img.getAttribute("src")) {
      img.removeAttribute("src");
    }
  }
  state.previewStreamUrl = "";
}

function syncPreviewStream() {
  const img = $("live-preview-img");
  const placeholder = $("feed-placeholder");
  const phTitle = $("feed-placeholder-title");
  const phSub = $("feed-placeholder-sub");
  const toggleBtn = $("btn-toggle-preview");
  if (!img || !placeholder) return;

  if (toggleBtn) {
    toggleBtn.textContent = state.previewVisible ? "Hide Video Preview" : "Show Video Preview";
    toggleBtn.setAttribute("aria-pressed", state.previewVisible ? "true" : "false");
  }

  if (!state.activeSurveyId || !state.previewVisible) {
    stopPreviewStream();
    placeholder.hidden = false;
    if (phTitle) {
      phTitle.textContent = state.previewVisible
        ? "No Active Survey"
        : "Video Preview Hidden (Max CPU Speed Mode)";
    }
    if (phSub) {
      phSub.textContent = state.previewVisible
        ? "Select or create a traffic survey to view the annotated stream."
        : "MJPEG decoding is paused for overnight 60–100 hr batch speed. Counting continues in real time.";
    }
    return;
  }

  const desiredBase = `/api/surveys/${encodeURIComponent(state.activeSurveyId)}/preview.mjpg`;
  if (!state.previewStreamUrl.startsWith(desiredBase)) {
    state.previewStreamUrl = `${desiredBase}?t=${Date.now()}`;
    img.src = state.previewStreamUrl;
  }
  img.hidden = false;
  placeholder.hidden = true;
}

function computeProgressMetrics(survey, runtime) {
  const rt = runtime || {};
  const sv = survey || {};
  const videoPaths = Array.isArray(sv.video_paths) ? sv.video_paths : [];
  const totalVideos = Number(rt.total_videos ?? videoPaths.length ?? 0);

  let videoIdx = Number(rt.current_video_index ?? rt.video_index ?? sv.checkpoint_video_index ?? 0);
  const status = getEffectiveStatus(sv, rt);
  const displayVideoNum =
    totalVideos === 0
      ? 0
      : status === "completed"
      ? totalVideos
      : Math.min(totalVideos, videoIdx + 1);

  const framesProcessed = Number(rt.total_frames_processed ?? rt.frames_processed ?? sv.total_frames_processed ?? 0);
  const framesEstimated = Number(rt.total_frames_estimated ?? rt.frames_total ?? sv.total_frames_estimated ?? 0);

  let progressPct = Number(rt.progress_pct);
  if (!Number.isFinite(progressPct)) {
    if (status === "completed") {
      progressPct = 100;
    } else if (framesEstimated > 0) {
      progressPct = Math.min(100, (framesProcessed / framesEstimated) * 100);
    } else {
      progressPct = 0;
    }
  }
  progressPct = Math.max(0, Math.min(100, progressPct));

  const fps = Number(rt.processing_fps ?? rt.fps ?? sv.processing_fps ?? 0);

  let etaLabel = "—";
  if (rt.eta_formatted || rt.eta_text) {
    etaLabel = String(rt.eta_formatted || rt.eta_text);
  } else if (Number.isFinite(Number(rt.eta_sec ?? rt.eta_seconds)) && Number(rt.eta_sec ?? rt.eta_seconds) > 0) {
    etaLabel = fmtDuration(Number(rt.eta_sec ?? rt.eta_seconds));
  } else if (status === "running" && fps > 0 && framesEstimated > framesProcessed) {
    const stride = Math.max(1, Number(sv.frame_stride || 1));
    const remFrames = (framesEstimated - framesProcessed) / stride;
    etaLabel = fmtDuration(remFrames / fps);
  } else if (status === "completed") {
    etaLabel = "Done";
  }

  const currentVideoName =
    rt.current_video ||
    rt.video_file ||
    (videoPaths[videoIdx] ? basename(videoPaths[videoIdx]) : "");

  const currentFrame = Number(rt.current_frame ?? rt.frame_number ?? sv.checkpoint_frame ?? 0);
  const detectorBackend = rt.detector_backend || rt.detector_name || sv.model_name || "auto";
  const errorMsg = rt.error || rt.error_message || sv.error_message || "";

  return {
    status,
    totalVideos,
    displayVideoNum,
    progressPct,
    fps,
    etaLabel,
    currentVideoName,
    currentFrame,
    detectorBackend,
    errorMsg,
  };
}

function renderLiveMonitor() {
  const s = state.survey;
  const m = state.metrics;
  if (!s || !m) return;

  const byDir = m.by_direction || {};
  const upDir = byDir.UP || { vehicles: 0, pcu: 0 };
  const downDir = byDir.DOWN || { vehicles: 0, pcu: 0 };

  $("kpi-total-veh").textContent = fmtInt(m.total_vehicles);
  $("kpi-up-veh").textContent = fmtInt(upDir.vehicles);
  $("kpi-down-veh").textContent = fmtInt(downDir.vehicles);

  $("kpi-total-pcu").textContent = fmtFloat(m.total_pcu, 2);
  $("kpi-up-pcu").textContent = fmtFloat(upDir.pcu, 2);
  $("kpi-down-pcu").textContent = fmtFloat(downDir.pcu, 2);

  const peak = m.peak_hour || {};
  $("kpi-peak-hour").textContent =
    peak.hour_label && peak.hour_label !== "N/A" ? peak.hour_label : "—";
  $("kpi-phf").textContent = Number(peak.phf || 0).toFixed(3);
  $("kpi-peak-pcu").textContent = `${fmtFloat(peak.pcu || 0, 1)} PCU`;

  // HCV & Commercial %
  const byClass = m.by_class || {};
  let commCount = 0;
  for (const cls of state.meta.classes) {
    if (cls.commercial) {
      commCount += Number(byClass[cls.code]?.count || 0);
    }
  }
  const commPct = m.total_vehicles > 0 ? (commCount / m.total_vehicles) * 100 : 0;

  $("kpi-hcv-pct").textContent = fmtPct(m.hcv_pct || 0, 1);
  $("kpi-hcv-count").textContent = fmtInt(m.hcv_count || 0);
  $("kpi-comm-pct").textContent = fmtPct(commPct, 1);

  // Batch Progress & Controls
  const prog = computeProgressMetrics(s, state.runtime);
  $("kpi-progress-pct").textContent = `${prog.progressPct.toFixed(1)}%`;
  $("batch-progress-fill").style.width = `${prog.progressPct}%`;
  $("batch-progress-bar").setAttribute("aria-valuenow", String(Math.round(prog.progressPct)));
  $("kpi-video-idx").textContent = `Video ${prog.displayVideoNum}/${prog.totalVideos}`;
  $("kpi-fps").textContent = `${prog.fps.toFixed(1)} FPS`;
  $("kpi-eta").textContent = `ETA ${prog.etaLabel}`;

  const isRunning = prog.status === "running";
  const isPaused = prog.status === "paused";
  $("btn-ctrl-start").disabled = isRunning || isPaused;
  $("btn-ctrl-pause").disabled = !isRunning;
  $("btn-ctrl-resume").disabled = !isPaused;
  $("btn-ctrl-stop").disabled = !isRunning && !isPaused;

  const errBanner = $("runtime-error-banner");
  if (errBanner) {
    if (prog.errorMsg) {
      errBanner.textContent = `Processing Alert: ${prog.errorMsg}`;
      errBanner.hidden = false;
    } else {
      errBanner.hidden = true;
    }
  }

  // Feed metadata
  $("feed-video-name").textContent = prog.currentVideoName
    ? `Active Clip: ${basename(prog.currentVideoName)}`
    : "Standby — ready to process video queue";
  $("feed-detector-badge").textContent = `Engine: ${prog.detectorBackend}`;
  $("feed-frame-counter").textContent = `Frame ${fmtInt(prog.currentFrame)}`;

  // 15-Class IRC Table
  $("irc-standard-pill").textContent = m.standard || s.irc_standard || "IRC64_1990";
  $("th-dir-up").textContent = s.direction_up_label ? `Up` : "Up";
  $("th-dir-up").title = s.direction_up_label || "Up Direction";
  $("th-dir-down").textContent = s.direction_down_label ? `Down` : "Down";
  $("th-dir-down").title = s.direction_down_label || "Down Direction";

  renderIrcClassTable(m, s.irc_standard);
}

function renderIrcClassTable(metrics, standardCode) {
  const tbody = $("irc-table-body");
  const tfoot = $("irc-table-foot");
  if (!tbody || !tfoot) return;

  clearEl(tbody);
  clearEl(tfoot);

  const byClass = metrics.by_class || {};
  let sumUp = 0;
  let sumDown = 0;
  let sumTotal = 0;
  let sumPcu = 0;

  for (const cls of state.meta.classes) {
    const row = byClass[cls.code] || {};
    const up = Number(row.up ?? 0);
    const down = Number(row.down ?? 0);
    const total = Number(row.count ?? up + down);
    const factor = Number(row.pcu_factor ?? getStandardPcuFactor(cls, standardCode));
    const pcu = Number(row.pcu ?? total * factor);
    const share = Number(row.share_pct ?? (metrics.total_vehicles > 0 ? (total / metrics.total_vehicles) * 100 : 0));

    sumUp += up;
    sumDown += down;
    sumTotal += total;
    sumPcu += pcu;

    const classCell = el(
      "div",
      { className: "class-cell" },
      el("span", { className: "class-code-badge", textContent: cls.code }),
      el("span", { className: "class-label-text", textContent: cls.short_label || cls.label }),
      cls.heavy ? el("span", { className: "tag-heavy", textContent: "HCV" }) : null
    );

    const shareFill = el("div", { className: "share-bar-fill" });
    shareFill.style.width = `${Math.max(0, Math.min(100, share))}%`;

    const shareCell = el(
      "div",
      { className: "share-cell" },
      el("div", { className: "share-bar-track" }, shareFill),
      el("span", { className: "mono-num", textContent: `${share.toFixed(1)}%` })
    );

    const tr = el(
      "tr",
      {},
      el("td", { title: cls.label }, classCell),
      el("td", { className: "num-col td-up", textContent: fmtInt(up) }),
      el("td", { className: "num-col td-down", textContent: fmtInt(down) }),
      el("td", { className: "num-col", textContent: fmtInt(total) }),
      el("td", { className: "num-col", textContent: factor.toFixed(2) }),
      el("td", { className: "num-col", textContent: fmtFloat(pcu, 2) }),
      el("td", { className: "num-col" }, shareCell)
    );
    tbody.appendChild(tr);
  }

  const avgPcu = sumTotal > 0 ? (sumPcu / sumTotal).toFixed(2) : "—";
  tfoot.appendChild(
    el(
      "tr",
      {},
      el("td", { textContent: "TOTAL (15 IRC CLASSES)" }),
      el("td", { className: "num-col td-up", textContent: fmtInt(sumUp) }),
      el("td", { className: "num-col td-down", textContent: fmtInt(sumDown) }),
      el("td", { className: "num-col", textContent: fmtInt(sumTotal) }),
      el("td", { className: "num-col", textContent: avgPcu }),
      el("td", { className: "num-col", textContent: fmtFloat(sumPcu, 2) }),
      el("td", { className: "num-col", textContent: sumTotal > 0 ? "100.0%" : "0.0%" })
    )
  );
}

// ---------------------------------------------------------------------------
// Tab 3: 15-Min & Hourly IRC Analysis (Canvas Grouped Bar Chart + Table)
// ---------------------------------------------------------------------------

function renderAnalysisTab() {
  const s = state.survey;
  const m = state.metrics;
  if (!s || !m) return;

  $("chart-legend-up").textContent = s.direction_up_label || "UP Direction";
  $("chart-legend-down").textContent = s.direction_down_label || "DOWN Direction";
  const pcuLegend = $("chart-legend-pcu-wrap");
  if (pcuLegend) {
    pcuLegend.hidden = state.chartMode !== "both";
  }

  renderIntervalsTable(m.intervals_15m || []);
  if (state.activeTab === "analysis") {
    renderHourlyChart();
  }
}

function renderIntervalsTable(intervals) {
  const tbody = $("intervals-table-body");
  const tfoot = $("intervals-table-foot");
  const badge = $("intervals-count-badge");
  if (!tbody || !tfoot) return;

  clearEl(tbody);
  clearEl(tfoot);
  if (badge) badge.textContent = `${intervals.length} interval${intervals.length === 1 ? "" : "s"}`;

  if (intervals.length === 0) {
    tbody.appendChild(
      el(
        "tr",
        {},
        el("td", {
          colspan: "7",
          className: "empty-table-cell",
          textContent: "No 15-minute intervals recorded yet. Start survey processing to populate IRC:SP:19 tables.",
        })
      )
    );
    return;
  }

  let peakVal = 0;
  for (const row of intervals) {
    peakVal = Math.max(peakVal, Number(row.total_vehicles || 0));
  }

  let sumUpV = 0;
  let sumDnV = 0;
  let sumTotV = 0;
  let sumUpP = 0;
  let sumDnP = 0;
  let sumTotP = 0;

  for (const row of intervals) {
    const upV = Number(row.up_vehicles || 0);
    const dnV = Number(row.down_vehicles || 0);
    const totV = Number(row.total_vehicles ?? upV + dnV);
    const upP = Number(row.up_pcu || 0);
    const dnP = Number(row.down_pcu || 0);
    const totP = Number(row.total_pcu ?? upP + dnP);

    sumUpV += upV;
    sumDnV += dnV;
    sumTotV += totV;
    sumUpP += upP;
    sumDnP += dnP;
    sumTotP += totP;

    const isPeak = peakVal > 0 && totV === peakVal;
    const label = row.bucket_label || row.bucket_start || "—";

    tbody.appendChild(
      el(
        "tr",
        { className: isPeak ? "is-peak-row" : "" },
        el("td", { className: "mono-num", textContent: label }),
        el("td", { className: "num-col td-up", textContent: fmtInt(upV) }),
        el("td", { className: "num-col td-down", textContent: fmtInt(dnV) }),
        el("td", { className: "num-col", textContent: fmtInt(totV) }),
        el("td", { className: "num-col td-up", textContent: fmtFloat(upP, 2) }),
        el("td", { className: "num-col td-down", textContent: fmtFloat(dnP, 2) }),
        el("td", { className: "num-col", textContent: fmtFloat(totP, 2) })
      )
    );
  }

  tfoot.appendChild(
    el(
      "tr",
      {},
      el("td", { textContent: `TOTAL (${intervals.length} × 15-MIN)` }),
      el("td", { className: "num-col td-up", textContent: fmtInt(sumUpV) }),
      el("td", { className: "num-col td-down", textContent: fmtInt(sumDnV) }),
      el("td", { className: "num-col", textContent: fmtInt(sumTotV) }),
      el("td", { className: "num-col td-up", textContent: fmtFloat(sumUpP, 2) }),
      el("td", { className: "num-col td-down", textContent: fmtFloat(sumDnP, 2) }),
      el("td", { className: "num-col", textContent: fmtFloat(sumTotP, 2) })
    )
  );
}

function renderHourlyChart() {
  const canvas = $("hourly-chart");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;

  const rect = canvas.getBoundingClientRect();
  const cssW = Math.max(320, Math.floor(rect.width || 960));
  const cssH = 320;
  const dpr = Math.min(2, window.devicePixelRatio || 1);

  if (canvas.width !== Math.floor(cssW * dpr) || canvas.height !== Math.floor(cssH * dpr)) {
    canvas.width = Math.floor(cssW * dpr);
    canvas.height = Math.floor(cssH * dpr);
  }

  ctx.save();
  ctx.scale(dpr, dpr);
  ctx.clearRect(0, 0, cssW, cssH);

  const hourly = (state.metrics && Array.isArray(state.metrics.hourly)) ? state.metrics.hourly : [];
  state.chartHitRegions = [];

  if (hourly.length === 0) {
    ctx.fillStyle = "#f8fafc";
    ctx.fillRect(0, 0, cssW, cssH);
    ctx.fillStyle = "#64748b";
    ctx.font = '500 13px "Inter", "Segoe UI", system-ui, sans-serif';
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText("No hourly traffic data yet — start survey processing to plot hourly UP/DOWN profiles.", cssW / 2, cssH / 2);
    ctx.restore();
    return;
  }

  const mode = state.chartMode;
  const pad = { top: 24, right: mode === "both" ? 64 : 24, bottom: 54, left: 60 };
  const plotW = Math.max(100, cssW - pad.left - pad.right);
  const plotH = Math.max(100, cssH - pad.top - pad.bottom);

  const upVals = hourly.map((h) => (mode === "pcu" ? Number(h.up_pcu || 0) : Number(h.up_vehicles || 0)));
  const dnVals = hourly.map((h) => (mode === "pcu" ? Number(h.down_pcu || 0) : Number(h.down_vehicles || 0)));
  const pcuTotals = hourly.map((h) => Number(h.total_pcu || 0));

  const rawMax = Math.max(1, ...upVals, ...dnVals);
  const yMax = niceAxisMax(rawMax);
  const pcuMax = niceAxisMax(Math.max(1, ...pcuTotals));

  // Horizontal gridlines & left Y-axis ticks
  const ticks = 5;
  ctx.font = '600 11px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace';
  ctx.textBaseline = "middle";

  for (let i = 0; i <= ticks; i++) {
    const frac = i / ticks;
    const y = pad.top + plotH - frac * plotH;
    const val = yMax * frac;

    ctx.strokeStyle = i === 0 ? "#94a3b8" : "#e2e8f0";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(pad.left, y);
    ctx.lineTo(pad.left + plotW, y);
    ctx.stroke();

    ctx.fillStyle = "#64748b";
    ctx.textAlign = "right";
    ctx.fillText(mode === "pcu" ? val.toFixed(0) : Math.round(val).toString(), pad.left - 8, y);

    if (mode === "both") {
      const pVal = pcuMax * frac;
      ctx.fillStyle = "#0f172a";
      ctx.textAlign = "left";
      ctx.fillText(pVal.toFixed(0), pad.left + plotW + 8, y);
    }
  }

  // Axis unit labels
  ctx.fillStyle = "#475569";
  ctx.font = '700 10px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace';
  ctx.textAlign = "left";
  ctx.fillText(mode === "pcu" ? "PCU / HR" : "VEH / HR", pad.left, 11);
  if (mode === "both") {
    ctx.textAlign = "right";
    ctx.fillStyle = "#0f172a";
    ctx.fillText("TOTAL PCU", pad.left + plotW + 52, 11);
  }

  // Grouped bars
  const n = hourly.length;
  const groupW = plotW / n;
  const barGap = Math.max(2, Math.min(6, groupW * 0.08));
  const maxBarW = Math.min(34, Math.max(6, (groupW * 0.72 - barGap) / 2));
  const pairW = maxBarW * 2 + barGap;
  const labelStep = Math.max(1, Math.ceil((n * 76) / plotW));

  const pcuLinePts = [];

  for (let i = 0; i < n; i++) {
    const gx = pad.left + i * groupW;
    const startX = gx + (groupW - pairW) / 2;
    const upV = upVals[i];
    const dnV = dnVals[i];

    const upH = (upV / yMax) * plotH;
    const dnH = (dnV / yMax) * plotH;
    const baseY = pad.top + plotH;

    // UP bar (Emerald)
    ctx.fillStyle = "#059669";
    ctx.fillRect(startX, baseY - upH, maxBarW, upH);

    // DOWN bar (Amber)
    ctx.fillStyle = "#d97706";
    ctx.fillRect(startX + maxBarW + barGap, baseY - dnH, maxBarW, dnH);

    // X-axis label
    if (i % labelStep === 0 || n <= 8) {
      const rawLabel = hourly[i].hour_label || "";
      const shortLabel = rawLabel.length > 11 ? rawLabel.slice(-11) : rawLabel;
      ctx.fillStyle = "#334155";
      ctx.font = '600 10px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace';
      ctx.textAlign = "center";
      ctx.textBaseline = "top";
      ctx.fillText(shortLabel, gx + groupW / 2, baseY + 10);
    }

    if (mode === "both") {
      const py = baseY - (pcuTotals[i] / pcuMax) * plotH;
      pcuLinePts.push({ x: gx + groupW / 2, y: py });
    }

    state.chartHitRegions.push({
      x1: gx,
      x2: gx + groupW,
      data: hourly[i],
    });
  }

  // Optional Total PCU trend overlay line
  if (mode === "both" && pcuLinePts.length > 0) {
    ctx.strokeStyle = "#0f172a";
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    pcuLinePts.forEach((pt, idx) => {
      if (idx === 0) ctx.moveTo(pt.x, pt.y);
      else ctx.lineTo(pt.x, pt.y);
    });
    ctx.stroke();

    for (const pt of pcuLinePts) {
      ctx.beginPath();
      ctx.arc(pt.x, pt.y, 4, 0, Math.PI * 2);
      ctx.fillStyle = "#ffffff";
      ctx.fill();
      ctx.lineWidth = 2.2;
      ctx.strokeStyle = "#0f172a";
      ctx.stroke();
    }
  }

  ctx.restore();
}

function niceAxisMax(val) {
  if (val <= 5) return 5;
  const exp = Math.pow(10, Math.floor(Math.log10(val)));
  const frac = val / exp;
  let nice = 10;
  if (frac <= 1.2) nice = 1.2;
  else if (frac <= 1.5) nice = 1.5;
  else if (frac <= 2) nice = 2;
  else if (frac <= 2.5) nice = 2.5;
  else if (frac <= 5) nice = 5;
  else if (frac <= 8) nice = 8;
  return nice * exp;
}

function setupChartInteractions() {
  const segBtns = Array.from(document.querySelectorAll(".seg-btn[data-chart-mode]"));
  for (const btn of segBtns) {
    btn.addEventListener("click", () => {
      state.chartMode = btn.dataset.chartMode;
      for (const b of segBtns) {
        b.classList.toggle("is-active", b === btn);
      }
      renderAnalysisTab();
    });
  }

  const canvas = $("hourly-chart");
  const tooltip = $("chart-tooltip");
  if (canvas && tooltip) {
    canvas.addEventListener("pointermove", (e) => {
      const rect = canvas.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const hit = state.chartHitRegions.find((r) => x >= r.x1 && x <= r.x2);
      if (!hit) {
        tooltip.hidden = true;
        return;
      }
      const d = hit.data;
      clearEl(tooltip);
      tooltip.appendChild(el("div", { textContent: d.hour_label || "Hour" }));
      tooltip.appendChild(
        el("div", { textContent: `UP:   ${fmtInt(d.up_vehicles)} veh | ${fmtFloat(d.up_pcu, 2)} PCU` })
      );
      tooltip.appendChild(
        el("div", { textContent: `DOWN: ${fmtInt(d.down_vehicles)} veh | ${fmtFloat(d.down_pcu, 2)} PCU` })
      );
      tooltip.appendChild(
        el("div", { textContent: `TOT:  ${fmtInt(d.total_vehicles)} veh | ${fmtFloat(d.total_pcu, 2)} PCU (HCV ${fmtPct(d.hcv_pct, 1)})` })
      );

      tooltip.hidden = false;
      const tipX = Math.min(rect.width - 240, Math.max(12, x + 14));
      tooltip.style.left = `${tipX}px`;
      tooltip.style.top = "14px";
    });

    canvas.addEventListener("pointerleave", () => {
      tooltip.hidden = true;
    });
  }

  window.addEventListener("resize", () => {
    if (state.activeTab === "analysis") {
      renderHourlyChart();
    }
  });
}

// ---------------------------------------------------------------------------
// Tab 4: QC Audit & 1-Click Re-Tag (IRC:9-2022)
// ---------------------------------------------------------------------------

async function loadQcCrossings() {
  if (!state.activeSurveyId || state.qc.loading) return;
  state.qc.loading = true;

  const params = new URLSearchParams({
    limit: String(state.qc.limit),
    offset: String(state.qc.offset),
    irc_class: state.qc.ircClass,
    direction: state.qc.direction,
  });

  try {
    const data = await apiFetch(
      `/api/surveys/${encodeURIComponent(state.activeSurveyId)}/crossings?${params.toString()}`
    );
    state.qc.total = Number(data.total || 0);
    state.qc.items = Array.isArray(data.items) ? data.items : [];
    renderQcTable();
  } catch (err) {
    showToast(`Failed to load QC crossings: ${err.message}`, "error");
  } finally {
    state.qc.loading = false;
  }
}

function renderQcTable() {
  const tbody = $("qc-table-body");
  if (!tbody) return;
  clearEl(tbody);

  const { total, offset, limit, items } = state.qc;
  const startIdx = total === 0 ? 0 : offset + 1;
  const endIdx = Math.min(total, offset + items.length);
  const currentPage = Math.floor(offset / limit) + 1;
  const totalPages = Math.max(1, Math.ceil(total / limit));

  $("qc-summary-text").textContent = `Showing ${startIdx}–${endIdx} of ${fmtInt(total)} crossings`;
  $("qc-page-indicator").textContent = `Page ${currentPage} / ${totalPages}`;
  $("btn-qc-prev").disabled = offset <= 0;
  $("btn-qc-next").disabled = offset + limit >= total;

  if (items.length === 0) {
    tbody.appendChild(
      el(
        "tr",
        {},
        el("td", {
          colspan: "7",
          className: "empty-table-cell",
          textContent: "No vehicle crossings match the selected filters.",
        })
      )
    );
    return;
  }

  for (const item of items) {
    const tr = buildQcRow(item);
    tbody.appendChild(tr);
  }
}

function buildQcRow(item) {
  // Crop thumbnail cell
  const thumbBtn = el("button", {
    type: "button",
    className: "crop-thumb-btn",
    title: item.crop_url ? "Click to inspect full vehicle crop" : "No crop image saved",
    onClick: () => {
      if (item.crop_url) openCropLightbox(item);
    },
  });

  if (item.crop_url) {
    const img = el("img", {
      src: item.crop_url,
      alt: `Crossing #${item.id} (${item.irc_class})`,
      loading: "lazy",
    });
    img.addEventListener("error", () => {
      clearEl(thumbBtn);
      thumbBtn.appendChild(el("span", { className: "crop-placeholder", textContent: "No Crop" }));
    });
    thumbBtn.appendChild(img);
  } else {
    thumbBtn.disabled = true;
    thumbBtn.appendChild(el("span", { className: "crop-placeholder", textContent: "No Crop" }));
  }

  // Direction pill
  const isUp = String(item.direction || "").toUpperCase() === "UP";
  const dirPill = el("span", {
    className: `badge-pill ${isUp ? "badge-up" : "badge-down"}`,
    textContent: isUp ? "UP" : "DOWN",
  });

  // Confidence %
  const confRaw = Number(item.confidence ?? 0);
  const confPct = confRaw <= 1.0 ? confRaw * 100 : confRaw;

  // Status cell (mutable reference for 1-click re-tag updates)
  const statusBadge = el("span", {
    className: `badge-pill ${item.qc_verified ? "badge-verified" : "badge-auto"}`,
    textContent: item.qc_verified ? "QC Verified" : "Auto",
  });

  const origNote = el("span", {
    className: "qc-orig-note",
    textContent:
      item.original_class && item.original_class !== item.irc_class
        ? `Orig: ${item.original_class}`
        : "",
  });

  // Live 1-Click Re-Tag <select>
  const classSelect = el("select", {
    className: "qc-retag-select",
    "aria-label": `Re-tag IRC class for crossing #${item.id}`,
  });
  for (const c of state.meta.classes) {
    classSelect.appendChild(
      el("option", {
        value: c.code,
        textContent: `${c.code} — ${c.short_label || c.label}`,
      })
    );
  }
  classSelect.value = item.irc_class || "CAR_JEEP";

  classSelect.addEventListener("change", async () => {
    const newClass = classSelect.value;
    const prevClass = item.irc_class;
    classSelect.disabled = true;
    try {
      const res = await apiFetch(
        `/api/surveys/${encodeURIComponent(state.activeSurveyId)}/crossings/${encodeURIComponent(item.id)}`,
        {
          method: "PATCH",
          body: { irc_class: newClass },
        }
      );
      if (res.crossing) {
        item.irc_class = res.crossing.irc_class;
        item.qc_verified = res.crossing.qc_verified;
        item.original_class = res.crossing.original_class;
      } else {
        item.irc_class = newClass;
        item.qc_verified = 1;
      }

      statusBadge.className = "badge-pill badge-verified";
      statusBadge.textContent = "QC Verified";
      origNote.textContent =
        item.original_class && item.original_class !== item.irc_class
          ? `Orig: ${item.original_class}`
          : "";

      if (res.metrics) {
        applyStatsPayload({ metrics: res.metrics });
      }
      showToast(`Crossing #${item.id} re-tagged -> ${newClass} (SQLite & Live Excel updated).`, "success");
    } catch (err) {
      classSelect.value = prevClass;
      showToast(`Re-tag failed: ${err.message}`, "error");
    } finally {
      classSelect.disabled = false;
    }
  });

  const videoInfo = el(
    "div",
    {},
    el("div", { className: "mono-num", textContent: basename(item.video_file) }),
    el("div", {
      className: "mono-muted",
      textContent: `Frame ${fmtInt(item.frame_number)} · Track #${item.track_id ?? "—"} · ${item.line_name || "Line"}`,
    })
  );

  return el(
    "tr",
    {},
    el("td", {}, thumbBtn),
    el("td", { className: "mono-num", textContent: fmtTimestamp(item.event_time_iso) }),
    el("td", {}, videoInfo),
    el("td", {}, dirPill),
    el("td", { className: "num-col", textContent: `${confPct.toFixed(1)}%` }),
    el("td", {}, classSelect, origNote),
    el("td", {}, statusBadge)
  );
}

function openCropLightbox(item) {
  const dlg = $("crop-lightbox-dialog");
  const img = $("lightbox-img");
  const meta = $("lightbox-meta");
  if (!dlg || !img) return;
  img.src = item.crop_url;
  if (meta) {
    meta.textContent = `Crossing #${item.id} · ${item.irc_class} · ${item.direction} · ${fmtTimestamp(item.event_time_iso)} · ${basename(item.video_file)}`;
  }
  dlg.showModal();
}

function setupQcControls() {
  $("qc-filter-class").addEventListener("change", (e) => {
    state.qc.ircClass = e.target.value;
    state.qc.offset = 0;
    loadQcCrossings();
  });

  $("qc-filter-dir").addEventListener("change", (e) => {
    state.qc.direction = e.target.value;
    state.qc.offset = 0;
    loadQcCrossings();
  });

  $("btn-qc-refresh").addEventListener("click", () => loadQcCrossings());

  $("btn-qc-prev").addEventListener("click", () => {
    state.qc.offset = Math.max(0, state.qc.offset - state.qc.limit);
    loadQcCrossings();
  });

  $("btn-qc-next").addEventListener("click", () => {
    if (state.qc.offset + state.qc.limit < state.qc.total) {
      state.qc.offset += state.qc.limit;
      loadQcCrossings();
    }
  });
}

// ---------------------------------------------------------------------------
// New Survey Modal & 1-Click Demo Video
// ---------------------------------------------------------------------------

function openNewSurveyModal() {
  const dlg = $("new-survey-dialog");
  const errBox = $("new-survey-error");
  if (!dlg) return;
  if (errBox) errBox.hidden = true;
  const startInput = $("ns-start-time");
  if (startInput && !startInput.value) {
    startInput.value = getDefaultLocalDateTimeValue();
  }
  dlg.showModal();
}

async function handleCreateSurveySubmit(e) {
  e.preventDefault();
  const form = e.currentTarget;
  const errBox = $("new-survey-error");
  const submitBtn = $("btn-submit-new-survey");

  const name = $("ns-name").value.trim();
  const location = $("ns-location").value.trim();
  const rawPaths = $("ns-paths").value
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter(Boolean);
  const irc_standard = $("ns-standard").value || "IRC64_1990";
  const startVal = $("ns-start-time").value;
  const start_time_iso = startVal ? new Date(startVal).toISOString() : new Date().toISOString();
  const direction_up_label = $("ns-dir-up").value.trim() || "Up (Dir A)";
  const direction_down_label = $("ns-dir-down").value.trim() || "Down (Dir B)";
  const model_name = $("ns-model").value || "auto";
  const frame_stride = Math.max(1, Math.min(5, Number($("ns-stride").value || 2)));
  const custom_weights = $("ns-weights").value.trim() || null;

  if (!name) {
    errBox.textContent = "Please enter a Survey Name.";
    errBox.hidden = false;
    $("ns-name").focus();
    return;
  }
  if (rawPaths.length === 0) {
    errBox.textContent = "Please provide at least one video folder or file path.";
    errBox.hidden = false;
    $("ns-paths").focus();
    return;
  }

  errBox.hidden = true;
  submitBtn.disabled = true;
  submitBtn.textContent = "Creating...";

  try {
    const res = await apiFetch("/api/surveys", {
      method: "POST",
      body: {
        name,
        location,
        irc_standard,
        source_paths: rawPaths,
        start_time_iso,
        direction_up_label,
        direction_down_label,
        model_name,
        frame_stride,
        custom_weights,
      },
    });
    const created = res.survey;
    $("new-survey-dialog").close("created");
    form.reset();
    $("ns-dir-up").value = "Up (Dir A)";
    $("ns-dir-down").value = "Down (Dir B)";
    $("ns-stride").value = "2";
    showToast(`Survey "${created.name}" created. Draw counting lines to start.`, "success");
    await refreshSurveyList(created.id);
    switchTab("lines");
  } catch (err) {
    errBox.textContent = err.message;
    errBox.hidden = false;
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = "Create Survey";
  }
}

async function handleGenerateDemoSample() {
  const btns = [$("btn-demo-sample"), $("btn-empty-demo")].filter(Boolean);
  for (const b of btns) {
    b.disabled = true;
    b.dataset.origText = b.textContent;
    b.textContent = "Generating Demo...";
  }

  try {
    const res = await apiFetch("/api/demo/generate-sample", { method: "POST" });
    const survey = res.survey;
    if (!survey || !survey.id) {
      throw new Error("Server did not return a demo survey object.");
    }
    showToast(`Demo survey "${survey.name}" ready! Inspect lines or click Save & Start.`, "success");
    await refreshSurveyList(survey.id);
    switchTab("lines");
  } catch (err) {
    showToast(`Demo generation failed: ${err.message}`, "error");
  } finally {
    for (const b of btns) {
      b.disabled = false;
      b.textContent = b.dataset.origText || "1-Click Demo Video";
    }
  }
}

function setupDialogFallbacks() {
  // Progressive enhancement fallback for browsers lacking <dialog closedby="any">
  if (!("closedBy" in HTMLDialogElement.prototype)) {
    const isOutside = (e, dialog) => {
      const r = dialog.getBoundingClientRect();
      return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
    };
    for (const dialog of document.querySelectorAll('dialog[closedby="any"]')) {
      let pressedOutside = false;
      dialog.addEventListener("pointerdown", (e) => {
        pressedOutside = isOutside(e, dialog);
      });
      dialog.addEventListener("pointerup", (e) => {
        if (pressedOutside && isOutside(e, dialog)) dialog.close();
      });
    }
  }

  for (const dialog of document.querySelectorAll("dialog")) {
    dialog.addEventListener("close", () => {
      dialog.returnValue = "";
    });
  }
}

// ---------------------------------------------------------------------------
// Global Event Wiring & Initialization
// ---------------------------------------------------------------------------

function setupEventListeners() {
  $("survey-select").addEventListener("change", (e) => {
    if (e.target.value) selectSurvey(e.target.value);
  });

  $("btn-new-survey").addEventListener("click", openNewSurveyModal);
  $("btn-empty-new").addEventListener("click", openNewSurveyModal);

  $("btn-demo-sample").addEventListener("click", handleGenerateDemoSample);
  $("btn-empty-demo").addEventListener("click", handleGenerateDemoSample);

  $("btn-cancel-new-survey").addEventListener("click", () => {
    $("new-survey-dialog").close("cancel");
  });

  $("new-survey-form").addEventListener("submit", handleCreateSurveySubmit);

  $("btn-download-excel").addEventListener("click", () => {
    if (!state.activeSurveyId) return;
    const url = `/api/surveys/${encodeURIComponent(state.activeSurveyId)}/excel?t=${Date.now()}`;
    const a = el("a", { href: url, download: "" });
    document.body.appendChild(a);
    a.click();
    a.remove();
    showToast("Downloading live IRC Excel (.xlsx) workbook...", "success");
  });

  // Batch processing controls
  $("btn-ctrl-start").addEventListener("click", () => sendSurveyControl("start"));
  $("btn-ctrl-pause").addEventListener("click", () => sendSurveyControl("pause"));
  $("btn-ctrl-resume").addEventListener("click", () => sendSurveyControl("resume"));
  $("btn-ctrl-stop").addEventListener("click", () => sendSurveyControl("stop"));

  // Toggle video preview for overnight CPU speed
  $("btn-toggle-preview").addEventListener("click", () => {
    state.previewVisible = !state.previewVisible;
    syncPreviewStream();
  });

  // Native Desktop App folder/file pickers
  async function handleBrowseLocal(mode) {
    const btn = mode === "folder" ? $("btn-browse-folder") : $("btn-browse-files");
    if (!btn) return;
    btn.disabled = true;
    try {
      const res = await fetch(`/api/system/browse?mode=${encodeURIComponent(mode)}`, { method: "POST" });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Browse unavailable");
      if (Array.isArray(data.paths) && data.paths.length > 0) {
        const box = $("ns-paths");
        const existing = box.value.trim();
        const added = data.paths.join("\n");
        box.value = existing ? `${existing}\n${added}` : added;
        showToast(`Added ${data.paths.length} path(s)`, "success");
      }
    } catch (err) {
      showToast(err.message || "Paste folder path manually", "error");
    } finally {
      btn.disabled = false;
    }
  }
  $("btn-browse-folder")?.addEventListener("click", () => handleBrowseLocal("folder"));
  $("btn-browse-files")?.addEventListener("click", () => handleBrowseLocal("files"));
}

async function init() {
  setupTabs();
  setupDialogFallbacks();
  setupEventListeners();
  setupLineCanvasInteractions();
  setupChartInteractions();
  setupQcControls();

  await loadMeta();
  await refreshSurveyList();
}

init();
