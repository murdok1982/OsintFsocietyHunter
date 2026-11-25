/* ============================================================
   OsintFsocietyHunter — Advanced Intelligence Platform
   Capa de navegación y workbenches: dashboard, evidencias,
   correlación, IA local, informes y source manager.
   ============================================================ */
"use strict";

const P = {
  view: "dashboard",
  dash: null,
  evidence: [],
  intel: null,
  ai: null,
  sources: null,
  reportTypesLoaded: false,
  loading: new Set(),
  lastCase: null,
};

const PLATFORM_VIEWS = ["dashboard", "evidence", "intelligence", "ai", "reports", "sources"];
const LEGACY_VIEWS = ["graph", "list", "map", "timeline", "notes"];
const VIEW_TO_TAB = { graph: "graph", list: "list", map: "map", timeline: "timeline" };

const STATUS_ES = {
  ok: "ok", empty: "sin resultados", skipped: "omitida", error: "error", cancelled: "cancelada",
  running: "en curso", ready: "lista", configured: "configurada", degraded: "degradada",
  open: "abierto", closed: "cerrado", half_open: "semiabierto", done: "completado",
  interrupted: "interrumpido", unverified: "sin verificar", verified: "verificada",
  disputed: "disputada", inferred: "inferida",
};
const statusLabel = (s) => STATUS_ES[s] || s;
const verificationLabel = (s) => STATUS_ES[s] || s;
const REL_STATUS_ES = { candidate: "candidata", verified: "verificada", unverified: "sin verificar" };
const relStatusLabel = (s) => REL_STATUS_ES[s] || s;

function relTime(ts) {
  if (!ts) return "—";
  const diff = Date.now() / 1000 - Number(ts);
  if (!Number.isFinite(diff)) return "—";
  if (diff < 60) return "ahora";
  if (diff < 3600) return `hace ${Math.floor(diff / 60)} min`;
  if (diff < 86400) return `hace ${Math.floor(diff / 3600)} h`;
  if (diff < 86400 * 30) return `hace ${Math.floor(diff / 86400)} d`;
  return new Date(Number(ts) * 1000).toLocaleDateString();
}
function dateShort(ts) {
  if (!ts) return "";
  try { return new Date(Number(ts) * 1000).toLocaleString(); } catch { return ""; }
}
function fmtBytes(n) {
  const v = Number(n) || 0;
  if (v > 1024 * 1024) return `${(v / 1024 / 1024).toFixed(1)} MB`;
  if (v > 1024) return `${(v / 1024).toFixed(1)} KB`;
  return `${v} B`;
}
const viewRoot = (id) => document.getElementById(id);

function currentCaseName() {
  const c = (S.cases || []).find((x) => x.id === S.caseId);
  return c?.name || "Sin caso";
}

function setRail(view) {
  document.querySelectorAll(".rail-item[data-view]").forEach((b) => {
    b.setAttribute("aria-current", b.dataset.view === view ? "page" : "false");
  });
  document.body.dataset.view = view;
}

function showPlatformView(view) {
  if (!PLATFORM_VIEWS.includes(view)) return;
  P.view = view;
  document.querySelectorAll(".tab").forEach((t) => t.classList.remove("active"));
  document.querySelectorAll(".view").forEach((v) => v.classList.add("hidden"));
  const target = viewRoot(`${view}View`);
  if (target) target.classList.remove("hidden");
  document.body.classList.add("platform-focus");
  setRail(view);
  const renderers = {
    dashboard: renderDashboard,
    evidence: renderEvidence,
    intelligence: renderIntelligence,
    ai: renderAI,
    reports: renderReports,
    sources: renderSources,
  };
  renderers[view]?.();
}

function navigate(view) {
  if (LEGACY_VIEWS.includes(view)) {
    const tab = VIEW_TO_TAB[view] || "graph";
    document.querySelectorAll(".platform-view").forEach((v) => v.classList.add("hidden"));
    document.body.classList.remove("platform-focus");
    setRail(view);
    P.view = tab;
    switchTab(tab);
    return;
  }
  showPlatformView(view);
}

function emptyCaseHtml(message, action = "Crear investigación") {
  return `<div class="panel empty-inline">
    <p>${esc(message)}</p>
    <button type="button" class="primary small" data-platform-new-case>${esc(action)}</button>
  </div>`;
}

function setError(id, message, retry) {
  const el = viewRoot(id);
  if (!el) return;
  if (!message) { el.classList.add("hidden"); el.innerHTML = ""; return; }
  el.classList.remove("hidden");
  el.innerHTML = `<span>${esc(message)}</span>${retry ? '<button type="button" class="ghost small" data-platform-retry>Reintentar</button>' : ""}`;
  el.querySelector("[data-platform-retry]")?.addEventListener("click", retry);
}

function setNoCase(id, message) {
  const el = viewRoot(id);
  if (!el) return;
  el.classList.remove("hidden");
  el.innerHTML = `<span>${esc(message)}</span><button type="button" class="small" data-platform-new-case>Crear investigación</button>`;
  bindNewCase(el.parentElement || el);
}

async function requireCase() {
  return S.caseId || null;
}

/* ------------------------------------------------------------------ Dashboard */
async function renderDashboard() {
  const skeleton = viewRoot("dashSkeleton");
  const content = viewRoot("dashContent");
  const error = viewRoot("dashError");
  setError("dashError", "");
  const cid = await requireCase();
  if (!cid) {
    if (skeleton) skeleton.classList.add("hidden");
    if (content) content.classList.add("hidden");
    setNoCase("dashError", "No hay ninguna investigación abierta. Crea la primera para empezar.");
    return;
  }
  skeleton?.classList.remove("hidden");
  content?.classList.add("hidden");
  try {
    const data = await api(`/api/cases/${cid}/dashboard`);
    P.dash = data;
    renderDashboardData(data);
    skeleton?.classList.add("hidden");
    content?.classList.remove("hidden");
  } catch (e) {
    skeleton?.classList.add("hidden");
    content?.classList.remove("hidden");
    setError("dashError", `No se pudo cargar el panel: ${e.message}`, renderDashboard);
  }
}

function renderDashboardData(d) {
  const counts = d.counts || {};
  const metrics = [
    { label: "Entidades", value: counts.entities || 0, icon: "◎", cls: "info", sub: `${counts.roots || 0} objetivos raíz` },
    { label: "Relaciones", value: counts.edges || 0, icon: "⬡", cls: "", sub: "aristas observadas" },
    { label: "Evidencias", value: counts.evidence || 0, icon: "▣", cls: "ok", sub: fmtBytes(counts.evidence_bytes) },
    { label: "Fuentes OK", value: d.sources?.ok || 0, icon: "▦", cls: "info", sub: `${d.sources?.errors || 0} con error` },
    { label: "Cuentas", value: d.identity?.accounts || 0, icon: "◉", cls: "violet", sub: `${d.identity?.confirmed || 0} confirmadas` },
    { label: "Trabajos", value: counts.jobs || 0, icon: "◷", cls: "warn", sub: `${d.jobs?.filter((j) => j.status === "running").length || 0} en curso` },
  ];
  viewRoot("dashMetrics").innerHTML = metrics.map((m) => `
    <article class="metric ${m.cls}">
      <div class="m-top"><span>${esc(m.label)}</span><span class="m-icon">${m.icon}</span></div>
      <b>${Number(m.value).toLocaleString()}</b><small>${esc(m.sub)}</small>
    </article>`).join("");

  const activity = d.activity || [];
  viewRoot("dashActivity").innerHTML = activity.length ? activity.map((a) => {
    const title = a.kind === "run" ? String(a.title).replace(/^(.*) · ([a-z_]+)$/, (_, mod, st) => `${mod} · ${statusLabel(st)}`) : a.title;
    return `
    <div class="feed-item">
      <span class="fi-icon">${a.kind === "evidence" ? "▣" : "▸"}</span>
      <div><div class="fi-title">${esc(title)}</div><div class="fi-detail">${esc(a.detail || "")}</div></div>
      <time>${esc(relTime(a.at))}</time>
    </div>`;
  }).join("") : `<p class="muted small">Sin actividad todavía. Inicia una búsqueda para generar hallazgos.</p>`;

  const health = d.health || {};
  const resources = health.resources || {};
  const engines = [
    { name: "SQLite", state: "ok", meta: `schema v${health.schema ?? "?"}` },
    { name: "FTS5", state: health.fts ? "ok" : "warn", meta: health.fts ? "búsqueda de evidencias activa" : "no disponible" },
    { name: "Motor HTTP", state: "ok", meta: "httpx · async" },
    { name: "IA local", state: health.ai ? "ok" : "info", meta: health.ai ? "configurada" : "opcional · sin configurar" },
    { name: "Circuit breakers", state: (d.sources?.circuit_open || 0) ? "warn" : "ok", meta: `${d.sources?.circuit_open || 0} abiertos` },
    { name: "Memoria", state: "info", meta: `${resources.memory_mb ?? "?"} MB · CPU ${resources.cpu_user_s ?? "?"} s` },
  ];
  viewRoot("dashEngines").innerHTML = engines.map((e) => `
    <div class="engine-row"><span class="er-name">${esc(e.name)}</span><span class="status-pill ${e.state}">${esc(e.meta)}</span></div>`).join("");
  const healthBadge = viewRoot("dashHealthBadge");
  if (healthBadge) {
    const degraded = (d.sources?.errors || 0) > 0 || (d.sources?.circuit_open || 0) > 0;
    healthBadge.className = `status-pill ${degraded ? "warn" : "ok"}`;
    healthBadge.textContent = degraded ? "degradado" : "operativo";
  }

  const roots = d.roots || [];
  const rootCount = viewRoot("dashRootCount");
  if (rootCount) rootCount.textContent = `${roots.length} objetivo(s)`;
  viewRoot("dashRoots").innerHTML = roots.length ? roots.map((r) => `
    <div class="root-item"><span>${badge(r.type)} ${esc(r.label || r.value)}</span><button type="button" class="ghost small" data-root="${esc(r.id)}">Ver</button></div>`).join("")
    : `<p class="muted small">Sin objetivos. Usa la búsqueda rápida o el panel de nueva búsqueda.</p>`;
  viewRoot("dashRoots").querySelectorAll("[data-root]").forEach((b) => b.addEventListener("click", () => {
    navigate("graph");
    setTimeout(() => { try { select(b.dataset.root, true); } catch { /* noop */ } }, 120);
  }));

  const types = Object.entries(d.counts?.by_type || {}).sort((a, b) => b[1] - a[1]).slice(0, 9);
  const max = Math.max(1, ...types.map(([, n]) => n));
  viewRoot("dashTypes").innerHTML = types.length ? types.map(([t, n]) => {
    const info = typeInfo(t);
    return `<div class="bar-row"><span>${esc(info.label || t)}</span><div class="bar-track"><div class="bar-fill" style="width:${Math.max(3, Math.round(n / max * 100))}%"></div></div><span class="bar-value">${n}</span></div>`;
  }).join("") : `<p class="muted small">Aún no hay entidades tipificadas.</p>`;
}

/* ------------------------------------------------------------------ Evidencias */
async function renderEvidence() {
  const cid = await requireCase();
  const skeleton = viewRoot("evSkeleton");
  const content = viewRoot("evContent");
  const empty = viewRoot("evEmpty");
  setError("evError", "");
  if (!cid) {
    skeleton?.classList.add("hidden");
    content?.classList.add("hidden");
    setNoCase("evError", "No hay investigación abierta. Crea una para registrar evidencias.");
    return;
  }
  skeleton?.classList.remove("hidden");
  content?.classList.add("hidden");
  const q = viewRoot("evSearch")?.value || "";
  const verification = viewRoot("evFilter")?.value || "";
  const params = new URLSearchParams();
  if (q) params.set("q", q);
  if (verification) params.set("verification", verification);
  params.set("limit", "300");
  try {
    const data = await api(`/api/cases/${cid}/evidence?${params}`);
    P.evidence = data.evidence || [];
    const stats = data.stats || {};
    viewRoot("evStats").innerHTML = [
      `<span class="pill info">${stats.total || 0} evidencias</span>`,
      ...Object.entries(stats.by_verification || {}).map(([k, v]) => `<span class="pill ${k === "verified" ? "ok" : k === "disputed" ? "err" : "warn"}">${esc(verificationLabel(k))}: ${v}</span>`),
      `<span class="pill ${data.fts ? "ok" : "warn"}">${data.fts ? "FTS5 activo" : "búsqueda LIKE"}</span>`,
    ].join("");
    renderEvidenceTable();
    skeleton?.classList.add("hidden");
    content?.classList.remove("hidden");
  } catch (e) {
    skeleton?.classList.add("hidden");
    content?.classList.remove("hidden");
    setError("evError", `No se pudieron cargar las evidencias: ${e.message}`, renderEvidence);
  }
}

function renderEvidenceTable() {
  const table = viewRoot("evTable");
  const tbody = table?.querySelector("tbody");
  const empty = viewRoot("evEmpty");
  if (!tbody) return;
  if (!P.evidence.length) {
    tbody.innerHTML = "";
    table.classList.add("hidden");
    empty?.classList.remove("hidden");
    return;
  }
  table.classList.remove("hidden");
  empty?.classList.add("hidden");
  tbody.innerHTML = P.evidence.map((e) => {
    const ver = e.verification || "unverified";
    const cls = ver === "verified" ? "ok" : ver === "disputed" ? "err" : ver === "inferred" ? "info" : "warn";
    return `<tr>
      <td><code title="${esc(e.sha256 || "")}">${esc((e.id || "").slice(0, 8))}…</code><div class="muted small">v${e.version || 1}</div></td>
      <td><b>${esc(e.source || "")}</b><div class="muted small">${esc(e.method || "")}</div></td>
      <td><code>${esc(e.entity_id || "—")}</code></td>
      <td><span class="pill ${cls}">${esc(verificationLabel(ver))}</span></td>
      <td>${Number(e.confidence || 0).toFixed(2)}</td>
      <td><span title="${esc(dateShort(e.collected_at))}">${esc(relTime(e.collected_at))}</span></td>
      <td><button type="button" class="ghost small" data-ev-verify="${esc(e.id)}">Verificar</button></td>
    </tr>`;
  }).join("");
  tbody.querySelectorAll("[data-ev-verify]").forEach((b) => b.addEventListener("click", async () => {
    b.disabled = true;
    try {
      const r = await api(`/api/evidence/${b.dataset.evVerify}/verify`, { method: "POST" });
      toast(r.ok ? "Integridad verificada: el hash coincide" : "ALERTA: el contenido no coincide con el hash", r.ok ? { type: "ok" } : { type: "err" });
      renderEvidence();
    } catch (e) { toast(e.message, true); b.disabled = false; }
  }));
}

async function submitEvidence(ev) {
  ev.preventDefault();
  const cid = await requireCase();
  if (!cid) return;
  const form = ev.target;
  const fd = new FormData(form);
  const content = String(fd.get("content") || "");
  const payload = {
    source: String(fd.get("source") || "").trim(),
    method: String(fd.get("method") || "manual").trim() || "manual",
    content: content,
    entity_id: String(fd.get("entity_id") || "").trim() || null,
    url: String(fd.get("url") || "").trim() || null,
    confidence: Number(fd.get("confidence") || 0.5),
    verification: String(fd.get("verification") || "unverified"),
    notes: String(fd.get("notes") || ""),
  };
  const btn = form.querySelector('button[type="submit"]');
  if (btn) btn.disabled = true;
  try {
    const r = await api(`/api/cases/${cid}/evidence`, { method: "POST", body: payload });
    form.reset();
    viewRoot("evDlg")?.close();
    toast(r.created ? "Evidencia registrada con SHA-256" : "La evidencia ya existía (deduplicada)");
    renderEvidence();
  } catch (e) { toast(e.message, true); }
  finally { if (btn) btn.disabled = false; }
}

/* ------------------------------------------------------------------ Correlación */
async function renderIntelligence() {
  const cid = await requireCase();
  const skeleton = viewRoot("intelSkeleton");
  const content = viewRoot("intelContent");
  setError("intelError", "");
  if (!cid) {
    skeleton?.classList.add("hidden");
    content?.classList.add("hidden");
    setNoCase("intelError", "No hay investigación abierta para correlacionar.");
    return;
  }
  skeleton?.classList.remove("hidden");
  content?.classList.add("hidden");
  try {
    const data = await api(`/api/cases/${cid}/intelligence`);
    P.intel = data;
    renderIntelligenceData(data);
    skeleton?.classList.add("hidden");
    content?.classList.remove("hidden");
  } catch (e) {
    skeleton?.classList.add("hidden");
    content?.classList.remove("hidden");
    setError("intelError", `No se pudo calcular la correlación: ${e.message}`, renderIntelligence);
  }
}

function renderIntelligenceData(data) {
  const s = data.summary || {};
  const metrics = [
    { label: "Relaciones", value: s.relations || 0, icon: "⬡", cls: "" },
    { label: "Candidatas", value: s.candidate_relations || 0, icon: "◌", cls: "warn" },
    { label: "Comunidades", value: s.communities || 0, icon: "◍", cls: "info" },
    { label: "Anomalías", value: s.anomalies || 0, icon: "⚠", cls: "danger" },
    { label: "Hipótesis", value: s.hypotheses || 0, icon: "✦", cls: "violet" },
    { label: "Evidencias", value: s.evidence || 0, icon: "▣", cls: "ok" },
  ];
  viewRoot("intelMetrics").innerHTML = metrics.map((m) => `
    <article class="metric ${m.cls}"><div class="m-top"><span>${esc(m.label)}</span><span class="m-icon">${m.icon}</span></div><b>${m.value}</b></article>`).join("");

  const byId = new Map((data.entities || []).map((e) => [e.id, e]));
  const label = (id) => byId.get(id)?.label || id;

  viewRoot("intelCentral").innerHTML = (data.central_nodes || []).length ? data.central_nodes.map((n) => `
    <div class="node-item"><div><b>${esc(n.label)}</b> <span class="muted small">${esc(n.type)}</span><div class="ni-meta">grado ${n.degree} · centralidad ${Number(n.centrality).toFixed(5)} · comunidad ${n.community ?? "—"}</div></div>${badge(n.type)}</div>`).join("")
    : `<p class="muted small">Sin nodos centrales.</p>`;

  viewRoot("intelCommunities").innerHTML = (data.communities || []).length ? data.communities.map((c) => `
    <div class="community-item"><b>${esc(c.label)}</b> <span class="muted small">${c.size} nodos</span>
    <div class="ci-members">${esc((c.members || []).slice(0, 10).map(label).join(" · "))}${c.size > 10 ? " …" : ""}</div></div>`).join("")
    : `<p class="muted small">Sin comunidades detectadas.</p>`;

  const rels = data.relations || [];
  viewRoot("intelRelCount").textContent = `${rels.length} relaciones`;
  viewRoot("intelRelations").innerHTML = rels.length ? rels.slice(0, 120).map((r) => `
    <div class="relation-item ${esc(r.status)}">
      <div class="ri-top"><span><b>${esc(label(r.src))}</b> ↔ <b>${esc(label(r.dst))}</b></span><span class="pill ${r.status === "verified" ? "ok" : "warn"}">${esc(relStatusLabel(r.status))} · ${Number(r.confidence).toFixed(2)}</span></div>
      <div class="ri-type">${esc(r.type)} · ${esc(r.method)}</div>
      <div class="ri-expl">${esc(r.explanation)}</div>
    </div>`).join("") : `<p class="muted small">No hay relaciones correlacionadas todavía.</p>`;

  viewRoot("intelHypotheses").innerHTML = (data.hypotheses || []).length ? data.hypotheses.map((h) => `
    <div class="hyp-item"><h3>${esc(h.id)} · ${esc(h.statement)}</h3>
      <div class="hi-meta">${esc(relStatusLabel(h.status))} · ${esc(verificationLabel(h.verification))} · confianza ${Number(h.confidence).toFixed(2)}</div>
      <div class="hi-meta">Apoyo: ${esc((h.support || []).join(", ") || "sin evidencia directa")}</div>
      <div class="hi-meta">Contradicciones: ${esc((h.contradictions || []).join(", ") || "ninguna registrada")}</div>
      <div class="hi-note">${esc(h.note || "")}</div>
    </div>`).join("") : `<p class="muted small">No se generaron hipótesis.</p>`;

  viewRoot("intelAnomalies").innerHTML = (data.anomalies || []).length ? data.anomalies.map((a) => `
    <div class="anomaly-item"><b>${esc(a.kind)}</b> · <span class="muted small">${esc(a.entity_id)}</span><div class="hi-meta">${esc(a.explanation)} (score ${Number(a.score).toFixed(2)})</div></div>`).join("")
    : `<p class="muted small">Sin anomalías relevantes.</p>`;
}

/* ------------------------------------------------------------------ IA local */
async function renderAI() {
  setError("aiError", "");
  try {
    const status = await api("/api/ai/status");
    P.ai = status;
    const pill = viewRoot("aiStatusPill");
    if (pill) {
      pill.className = `status-pill ${status.configured ? "ok" : "warn"}`;
      pill.textContent = status.configured ? `IA lista · ${status.model}` : "IA opcional · sin configurar";
    }
    const select = viewRoot("aiAgent");
    if (select && !select.dataset.loaded) {
      select.innerHTML = status.agents.map((a) => `<option value="${esc(a.id)}">${esc(a.name)} — ${esc(a.focus)}</option>`).join("");
      select.dataset.loaded = "1";
    }
    const notice = viewRoot("aiNotice");
    if (notice) {
      notice.className = `notice ${status.configured ? "" : "warn"}`;
      notice.innerHTML = status.configured
        ? `Proveedor: <code>${esc(status.base_url)}</code> · modelo <code>${esc(status.model)}</code>. El contenido externo se trata como dato no confiable.`
        : `La IA es opcional. Configura Ollama (<code>http://localhost:11434/v1</code>) o un proveedor compatible en <a href="#" data-platform-settings>Ajustes</a>. El resto de la plataforma funciona sin IA.`;
    }
  } catch (e) {
    setError("aiError", `No se pudo consultar el estado de IA: ${e.message}`, renderAI);
  }
}

async function runAI() {
  const cid = await requireCase();
  if (!cid) return;
  const agent = viewRoot("aiAgent")?.value || "director";
  const question = viewRoot("aiQuestion")?.value || "";
  const loading = viewRoot("aiLoading");
  const result = viewRoot("aiResult");
  const btn = viewRoot("aiRun");
  setError("aiError", "");
  loading?.classList.remove("hidden");
  result?.classList.add("hidden");
  if (btn) btn.disabled = true;
  try {
    const data = await api(`/api/cases/${cid}/ai/analyze`, { method: "POST", body: { agent, question } });
    renderAIResult(data);
    result?.classList.remove("hidden");
  } catch (e) {
    const message = e.message.includes("Configura") ? e.message : `No se pudo completar el análisis: ${e.message}`;
    setError("aiError", message, runAI);
  } finally {
    loading?.classList.add("hidden");
    if (btn) btn.disabled = false;
  }
}

function renderAIResult(data) {
  const r = data.result || {};
  const block = (title, cls, items) => `<div class="ai-block ${cls}"><h3>${esc(title)}</h3>${(items || []).length ? `<ul>${items.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>` : `<p class="muted small">Sin elementos.</p>`}</div>`;
  const evidenceById = new Map((data.rag_evidence || []).map((e) => [e.id, e]));
  const citations = (r.citations || []).map((id) => {
    const ev = evidenceById.get(id);
    return `<span class="pill info" title="${esc(ev ? `${ev.source} · ${ev.method}` : id)}">${esc(id.slice(0, 8))}…</span>`;
  }).join("");
  viewRoot("aiResult").innerHTML = `<div class="panel">
    <div class="panel-head"><h2>${esc(data.agent?.name || "Agente")}</h2><span class="status-pill info">${esc(data.model || "")}</span></div>
    <p>${esc(r.summary || "")}</p>
    <div class="ai-answer">
      ${block("Hechos", "facts", r.facts)}
      ${block("Inferencias", "inferences", r.inferences)}
      ${block("Hipótesis", "hypotheses", r.hypotheses)}
      ${block("Datos desconocidos", "unknowns", r.unknowns)}
    </div>
    <div class="ai-citations"><span class="muted small">Citas de evidencia:</span>${citations || '<span class="pill warn">sin citas</span>'}</div>
    <p class="policy-note">La IA no confirma identidades ni ejecuta acciones. Confianza declarada: ${Number(r.confidence || 0).toFixed(2)}. Citas inválidas descartadas: ${(r.invalid_citations || []).length}.</p>
  </div>`;
}

/* ------------------------------------------------------------------ Informes */
async function renderReports() {
  setError("reportError", "");
  if (!P.reportTypesLoaded) {
    try {
      const data = await api("/api/reports/types");
      const sel = viewRoot("reportType");
      if (sel) sel.innerHTML = data.types.map((t) => `<option value="${esc(t.id)}">${esc(t.title)}</option>`).join("");
      P.reportTypesLoaded = true;
    } catch (e) {
      setError("reportError", `No se pudieron cargar los tipos de informe: ${e.message}`, renderReports);
    }
  }
}

function reportUrl(fmt) {
  const type = viewRoot("reportType")?.value || "full";
  return `/api/cases/${S.caseId}/report?format=${encodeURIComponent(fmt)}&type=${encodeURIComponent(type)}`;
}

async function generateReport(download) {
  const cid = await requireCase();
  if (!cid) return;
  setError("reportError", "");
  const fmt = viewRoot("reportFormat")?.value || "html";
  if (download) {
    const a = document.createElement("a");
    a.href = reportUrl(fmt);
    a.rel = "noopener";
    document.body.append(a);
    a.click();
    a.remove();
    toast("Informe solicitado: " + fmt.toUpperCase());
    return;
  }
  const preview = viewRoot("reportPreview");
  if (preview) preview.innerHTML = `<p class="muted">Generando vista previa…</p>`;
  try {
    const res = await fetch(reportUrl("html"), { headers: { "X-Osint-Token": getSessionToken() } });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const html = await res.text();
    preview.innerHTML = `<iframe sandbox="" title="Vista previa del informe"></iframe>`;
    preview.querySelector("iframe").srcdoc = html;
  } catch (e) {
    setError("reportError", `No se pudo generar la vista previa: ${e.message}`, () => generateReport(false));
    if (preview) preview.innerHTML = `<p class="muted">Sin vista previa.</p>`;
  }
}

/* ------------------------------------------------------------------ Fuentes */
async function renderSources() {
  const skeleton = viewRoot("srcSkeleton");
  const grid = viewRoot("srcGrid");
  setError("srcError", "");
  skeleton?.classList.remove("hidden");
  grid?.classList.add("hidden");
  try {
    const data = await api("/api/adapters");
    P.sources = data;
    renderSourcesGrid();
    skeleton?.classList.add("hidden");
    grid?.classList.remove("hidden");
  } catch (e) {
    skeleton?.classList.add("hidden");
    grid?.classList.remove("hidden");
    setError("srcError", `No se pudo cargar el catálogo de fuentes: ${e.message}`, renderSources);
  }
}

function renderSourcesGrid() {
  const grid = viewRoot("srcGrid");
  if (!grid || !P.sources) return;
  const q = (viewRoot("srcSearch")?.value || "").toLowerCase();
  const items = (P.sources.adapters || []).filter((a) => {
    if (!q) return true;
    return [a.name, a.title, a.category, a.description, ...(a.capabilities || []), ...(a.sources || [])].join(" ").toLowerCase().includes(q);
  });
  viewRoot("srcCount").textContent = `${items.length} / ${P.sources.total} fuentes`;
  grid.innerHTML = items.map((a) => {
    const breaker = a.breaker || {};
    const state = a.state === "degraded" ? "err" : a.ready ? "ok" : "warn";
    const last = a.last_run ? `${statusLabel(a.last_run.status)} · ${relTime(a.last_run.finished)}` : "sin ejecuciones";
    return `<article class="adapter-card">
      <div class="ac-head"><h3>${esc(a.title || a.name)}</h3><span class="status-pill ${state}">${esc(statusLabel(a.state || "ready"))}</span></div>
      <p class="ac-desc">${esc(a.description || "Sin descripción")}</p>
      <div class="ac-meta">
        <span class="pill info">${esc(a.category)}</span>
        ${(a.capabilities || []).slice(0, 4).map((c) => `<span class="pill">${esc(c)}</span>`).join("")}
        ${a.deep ? '<span class="pill warn">deep</span>' : ""}
      </div>
      <div class="ac-footer"><span>${esc(a.name)} · ${esc(a.rate_limit || "")}</span><span>${esc(last)}</span></div>
      ${breaker.state === "open" ? `<div class="muted small" style="margin-top:6px;color:var(--err)">Breaker abierto · reintento en ${esc(breaker.retry_in)}s</div>` : ""}
    </article>`;
  }).join("") || `<p class="muted small">Ninguna fuente coincide con el filtro.</p>`;
}

/* ------------------------------------------------------------------ Helpers / eventos */
function bindNewCase(root) {
  root?.querySelectorAll("[data-platform-new-case]").forEach((b) => b.addEventListener("click", async () => {
    try { await ensureCase("Investigación " + new Date().toLocaleDateString()); navigate(P.view); }
    catch (e) { toast(e.message, true); }
  }));
}

function fillDashTypes() {
  const sel = viewRoot("dashSearchType");
  if (!sel || sel.dataset.loaded) return;
  const types = Object.entries(S.types || {}).filter(([, v]) => v.input);
  if (!types.length) return;
  sel.innerHTML = `<option value="">Tipo automático</option>` + types.map(([k, v]) => `<option value="${k}">${esc(v.label)}</option>`).join("");
  sel.dataset.loaded = "1";
}

document.querySelectorAll(".rail-item[data-view]").forEach((b) => b.addEventListener("click", () => navigate(b.dataset.view)));
document.querySelectorAll(".rail-item[data-preset]").forEach((b) => b.addEventListener("click", () => {
  const type = b.dataset.preset;
  navigate("graph");
  setTimeout(() => {
    const sel = viewRoot("typeSelect");
    if (sel) sel.value = type;
    viewRoot("searchInput")?.focus();
    toast(`Modo ${b.querySelector(".lbl")?.textContent || type}: escribe el valor y pulsa Investigar`, { type: "info" });
  }, 80);
}));
document.querySelectorAll('[data-action="settings"]').forEach((b) => b.addEventListener("click", () => viewRoot("settingsDlg")?.showModal()));
document.querySelectorAll('[data-action="upload"]').forEach((b) => b.addEventListener("click", () => viewRoot("imageInput")?.click()));
document.querySelectorAll("[data-go]").forEach((b) => b.addEventListener("click", () => navigate(b.dataset.go)));
document.querySelectorAll("[data-platform-refresh]").forEach((b) => b.addEventListener("click", () => navigate(P.view)));
document.addEventListener("click", (ev) => {
  const settings = ev.target.closest("[data-platform-settings]");
  if (settings) { ev.preventDefault(); viewRoot("settingsDlg")?.showModal(); }
  const newCase = ev.target.closest("[data-platform-new-case]");
  if (newCase && !newCase.closest("[data-platform-bound]")) {
    bindNewCase(newCase.parentElement);
  }
});

viewRoot("dashSearch")?.addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const value = viewRoot("dashSearchInput")?.value.trim();
  if (!value) return;
  await requireCase();
  const type = viewRoot("dashSearchType")?.value || "";
  const main = viewRoot("searchInput");
  if (main) main.value = value;
  const sel = viewRoot("typeSelect");
  if (sel) sel.value = type;
  navigate("graph");
  setTimeout(() => viewRoot("searchForm")?.requestSubmit(), 60);
});

viewRoot("evRefresh")?.addEventListener("click", renderEvidence);
viewRoot("evSearch")?.addEventListener("input", debounce(renderEvidence, 350));
viewRoot("evFilter")?.addEventListener("change", renderEvidence);
viewRoot("evAddBtn")?.addEventListener("click", () => viewRoot("evDlg")?.showModal());
viewRoot("evEmptyAdd")?.addEventListener("click", () => viewRoot("evDlg")?.showModal());
viewRoot("evForm")?.addEventListener("submit", submitEvidence);
viewRoot("evExportBtn")?.addEventListener("click", () => {
  if (!S.caseId) return toast("Abre una investigación primero", true);
  window.location.href = `/api/cases/${S.caseId}/evidence/export`;
});
viewRoot("aiRun")?.addEventListener("click", runAI);
viewRoot("aiRefresh")?.addEventListener("click", () => { viewRoot("aiAgent").dataset.loaded = ""; renderAI(); });
viewRoot("reportGenerate")?.addEventListener("click", () => generateReport(true));
viewRoot("reportPreviewBtn")?.addEventListener("click", () => generateReport(false));
viewRoot("srcSearch")?.addEventListener("input", debounce(renderSourcesGrid, 150));

document.addEventListener("osint:case", () => {
  if (S.caseId && S.caseId !== P.lastCase) {
    P.lastCase = S.caseId;
    P.dash = null; P.intel = null; P.evidence = [];
  }
  fillDashTypes();
  if (!P.booted) { bootPlatform(); return; }
  if (PLATFORM_VIEWS.includes(P.view)) navigate(P.view);
  else setRail(S.tab);
});
document.addEventListener("osint:refresh", () => {
  if (!PLATFORM_VIEWS.includes(P.view)) setRail(S.tab);
});
document.addEventListener("osint:data", debounce(() => {
  if (P.view === "dashboard") renderDashboard();
  if (P.view === "evidence") renderEvidence();
  if (P.view === "intelligence") renderIntelligence();
}, 900));

window.addEventListener("hashchange", () => {
  const h = location.hash.replace(/^#\/?/, "");
  if (h && (PLATFORM_VIEWS.includes(h) || LEGACY_VIEWS.includes(h))) navigate(h);
});

window.OFH = { navigate, renderDashboard, renderEvidence, renderIntelligence, renderAI, renderReports, renderSources };

// Arranque: el panel es la vista de aterrizaje. Espera a que app.js abra el caso.
function bootPlatform() {
  if (P.booted) return;
  P.booted = true;
  fillDashTypes();
  const initial = location.hash.replace(/^#\/?/, "");
  navigate(PLATFORM_VIEWS.includes(initial) ? initial : "dashboard");
}
document.addEventListener("osint:case", bootPlatform, { once: true });
setTimeout(bootPlatform, 1600);
