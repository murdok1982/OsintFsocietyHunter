/* ============================================================
   OsintFsocietyHunter 3.0 — Workbenches del Command Center
   Consume /api/v3. Sin datos simulados: estados loading/error/empty.
   ============================================================ */
"use strict";

const I3 = {
  tab: "sources",
  data: {},
  busy: false,
};

const I3_TABS = {
  sources: ["Fiabilidad de fuentes", "Estado real de adaptadores y scoring explicable. No se puntúa por popularidad."],
  entities: ["Resolución de entidades", "Candidatos explicables con homónimos, contradicciones y revisión humana."],
  temporal: ["Inteligencia temporal", "Vigencia de relaciones, contradicciones, snapshots y replay de la investigación."],
  graph: ["Grafo avanzado", "Comunidades, centralidad, caminos y advertencia de acumulación de relaciones débiles."],
  geoint: ["GEOINT con precisión", "Niveles de precisión, reducción y seudonimización. La IP nunca es la posición de una persona."],
  cti: ["Cyber Threat Intelligence", "IOC normalizados, TLP, STIX 2.1, MITRE ATT&CK y ciclo de vida."],
  custody: ["Cadena de custodia", "Checkpoints encadenados y firmados. El hash no prueba la veracidad de la fuente."],
  hypotheses: ["Hipótesis y contradicciones", "Apoyo, refutación, lagunas, sesgos y confianza heurística explicada."],
  agents: ["Monitor de agentes", "16 agentes con presupuesto, eventos y citas verificables. Sin IA: salida determinista."],
  privacy: ["Privacidad y gobernanza", "Finalidad, base, retención, redacción de PII y borrado verificable."],
  evaluation: ["Laboratorio de evaluación", "Precision, recall, F1, FPR, FNR, Brier y calibración sobre dataset sintético."],
  reports: ["Informe 3.0", "21 secciones, citas a evidencia, paquete reproducible y formatos múltiples."],
};

const i3Esc = (value) => (typeof esc === "function" ? esc(value) : String(value ?? "")
  .replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])));

function i3Case() {
  try { return typeof S !== "undefined" ? S.caseId : null; } catch { return null; }
}

function i3Toast(message, error = false) {
  if (typeof toast === "function") return toast(message, error);
  console[error ? "error" : "log"](message);
}

async function i3Api(path, opts) {
  if (typeof api === "function") return api(path, opts);
  const response = await fetch(path, opts);
  if (!response.ok) throw new Error(response.statusText);
  return response.json();
}

function i3ShowError(message) {
  const box = document.getElementById("intel3Error");
  if (!box) return;
  if (!message) { box.classList.add("hidden"); box.innerHTML = ""; return; }
  box.classList.remove("hidden");
  box.innerHTML = `<span>${i3Esc(message)}</span><button type="button" class="ghost small" id="i3Retry">Reintentar</button>`;
  document.getElementById("i3Retry")?.addEventListener("click", () => i3Render(I3.tab, true));
}

function i3Skeleton(on) {
  document.getElementById("intel3Skeleton")?.classList.toggle("hidden", !on);
  const body = document.getElementById("intel3Body");
  if (on && body) body.innerHTML = "";
}

function i3Table(headers, rows) {
  if (!rows.length) return "";
  return `<div class="table-wrap"><table class="data-table"><thead><tr>${headers.map((h) => `<th>${i3Esc(h)}</th>`).join("")}</tr></thead><tbody>${rows.map((row) => `<tr>${row.map((cell) => `<td>${cell}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
}

function i3Empty(title, text, action = "") {
  return `<div class="panel empty-inline"><strong>${i3Esc(title)}</strong><p>${i3Esc(text)}</p>${action}</div>`;
}

function i3Shell(tab) {
  const [title, sub] = I3_TABS[tab] || I3_TABS.sources;
  document.getElementById("intel3Title").textContent = title;
  document.getElementById("intel3Sub").textContent = sub;
  document.querySelectorAll("#intel3Tabs [data-intel]").forEach((btn) => {
    btn.setAttribute("aria-current", btn.dataset.intel === tab ? "page" : "false");
  });
  document.querySelectorAll(".rail-intel").forEach((btn) => {
    const active = btn.dataset.intel === tab;
    btn.setAttribute("aria-current", active ? "page" : "false");
    btn.classList.toggle("active", active);
  });
}

function i3NoCase() {
  const body = document.getElementById("intel3Body");
  if (!body) return;
  body.innerHTML = i3Empty("Sin caso abierto", "Crea o abre una investigación para usar los motores 3.0.",
    '<button type="button" class="primary small" onclick="document.querySelector(\'[data-platform-new-case]\')?.click()">Crear investigación</button>');
}

async function i3Render(tab = I3.tab, force = false) {
  if (!document.getElementById("intel3View")) return;
  showIntel3(tab, false);
  I3.tab = tab;
  i3Shell(tab);
  i3ShowError("");
  if (!i3Case()) { i3NoCase(); return; }
  if (I3.data[tab] && !force) { i3Paint(tab, I3.data[tab]); return; }
  i3Skeleton(true);
  try {
    const data = await (I3_LOADERS[tab] || (() => Promise.resolve({})))();
    I3.data[tab] = data;
    i3Paint(tab, data);
  } catch (err) {
    i3ShowError(err.message || "No se pudo cargar el workbench");
    document.getElementById("intel3Body").innerHTML = i3Empty("Error de carga", err.message || "Error desconocido",
      '<button type="button" class="ghost small" onclick="i3Render(I3.tab, true)">Reintentar</button>');
  } finally {
    i3Skeleton(false);
  }
}

function i3Paint(tab, data) {
  const body = document.getElementById("intel3Body");
  if (!body) return;
  body.innerHTML = (I3_PAINTERS[tab] || (() => i3Empty("Workbench", "Sin renderizador")))(data || {});
  (I3_BINDERS[tab] || (() => {}))();
}

/* ---------------------------------------------------------------- loaders */
const I3_LOADERS = {
  sources: () => i3Api("/api/v3/sources"),
  entities: () => i3Api(`/api/v3/cases/${i3Case()}/entity-candidates`),
  temporal: () => i3Api(`/api/v3/cases/${i3Case()}/temporal`),
  graph: () => i3Api(`/api/v3/cases/${i3Case()}/graph`),
  geoint: () => i3Api(`/api/v3/cases/${i3Case()}/geoint?max_precision=city`),
  cti: () => i3Api(`/api/v3/cases/${i3Case()}/cti`),
  custody: () => i3Api(`/api/v3/cases/${i3Case()}/custody/checkpoints`),
  hypotheses: () => i3Api(`/api/v3/cases/${i3Case()}/hypotheses`),
  agents: () => i3Api("/api/v3/agents"),
  privacy: () => i3Api(`/api/v3/cases/${i3Case()}/privacy`),
  evaluation: () => i3Api(`/api/v3/cases/${i3Case()}/evaluation`),
  reports: () => i3Api(`/api/v3/cases/${i3Case()}/report3?format=json`),
};

/* --------------------------------------------------------------- painters */
const I3_PAINTERS = {
  sources(data) {
    const states = data.states || {};
    const chips = Object.entries(states).map(([k, v]) => `<span class="status-pill state-${i3Esc(k.toLowerCase())}">${i3Esc(k)} · ${v}</span>`).join("");
    const rows = (data.adapters || []).map((a) => [
      `<strong>${i3Esc(a.title)}</strong><br><code>${i3Esc(a.id)}</code>`,
      i3Esc(a.category),
      `<span class="status-pill state-${i3Esc(String(a.state).toLowerCase())}">${i3Esc(a.state)}</span>`,
      i3Esc(a.state_reason || "—"),
      `${((a.health?.success_rate || 0) * 100).toFixed(0)}% · ${a.health?.runs || 0} runs`,
    ]);
    return `<div class="metric-grid compact">${chips}</div>
      <section class="panel"><div class="panel-head"><h2>Catálogo real</h2><span class="muted small">${data.total || 0} adaptadores</span></div>
      ${i3Table(["Adaptador", "Categoría", "Estado", "Motivo", "Salud"], rows)}</section>
      <section class="panel"><div class="panel-head"><h2>Evaluar fiabilidad</h2><span class="muted small">Componentes medidos, no popularidad</span></div>
      <form id="i3Reliability" class="grid-form">
        <label>Fuente <input name="source" required placeholder="dns_records"></label>
        <label>Independencia <input type="number" step="0.05" min="0" max="1" name="independence" value="0.6"></label>
        <label>Frescura <input type="number" step="0.05" min="0" max="1" name="freshness" value="0.6"></label>
        <label>Cobertura <input type="number" step="0.05" min="0" max="1" name="coverage" value="0.6"></label>
        <label>Reproducibilidad <input type="number" step="0.05" min="0" max="1" name="reproducibility" value="0.6"></label>
        <label>Ausencia de sesgo <input type="number" step="0.05" min="0" max="1" name="bias" value="0.6"></label>
        <label>Disponibilidad <input type="number" step="0.05" min="0" max="1" name="availability" value="0.7"></label>
        <label>Racional <input name="rationale" maxlength="4000" placeholder="Qué se midió y cómo"></label>
        <button class="primary" type="submit">Guardar y calcular</button>
      </form></section>`;
  },
  entities(data) {
    const items = data.candidates || [];
    const rows = items.map((c) => {
      const a = c.a_entity || {}, b = c.b_entity || {};
      return [
        `${i3Esc(a.value || c.a)} ↔ ${i3Esc(b.value || c.b)}`,
        `<strong>${Number(c.score).toFixed(2)}</strong>`,
        `<span class="status-pill">${i3Esc(c.status)}</span>`,
        i3Esc(c.explanation || ""),
        `<button class="ghost small" data-i3-review="${i3Esc(c.id)}" data-status="confirmed">Confirmar</button>
         <button class="ghost small" data-i3-review="${i3Esc(c.id)}" data-status="rejected">Rechazar</button>`,
      ];
    });
    return `<div class="view-actions"><button class="primary small" id="i3GenCandidates">Generar candidatos</button></div>
      ${items.length ? i3Table(["Par", "Score", "Estado", "Explicación", "Revisión"], rows)
        : i3Empty("Sin candidatos", "Ejecuta la generación para comparar alias y atributos del caso.")}`;
  },
  temporal(data) {
    const relations = data.relations || [];
    const contradictions = data.contradictions || [];
    const rows = relations.map((r) => [
      `${i3Esc(r.src)} → ${i3Esc(r.dst)}`, i3Esc(r.rel), i3Esc(r.status),
      r.valid_from ? new Date(r.valid_from * 1000).toLocaleString() : "—",
      r.valid_until ? new Date(r.valid_until * 1000).toLocaleString() : "—",
      `<button class="ghost small" data-i3-snapshot="1">Snapshot</button>`,
    ]);
    return `<div class="view-actions"><button class="primary small" id="i3Snapshot">Capturar snapshot</button></div>
      ${contradictions.length ? `<section class="panel"><div class="panel-head"><h2>Contradicciones temporales</h2><span class="status-pill state-error">${contradictions.length}</span></div>
        ${i3Table(["Tipo", "Relación", "Detalle", "Severidad"], contradictions.map((c) => [i3Esc(c.type), `<code>${i3Esc(c.relation_id)}</code>`, i3Esc(c.detail), i3Esc(c.severity)]))}</section>`
        : i3Empty("Sin contradicciones", "No se han detectado inconsistencias de vigencia o publicación.")}
      <section class="panel"><div class="panel-head"><h2>Relaciones con vigencia</h2></div>
      ${relations.length ? i3Table(["Relación", "Tipo", "Estado", "Válida desde", "Válida hasta", ""], rows)
        : i3Empty("Sin relaciones temporales", "Las relaciones se crean al registrar evidencia con fechas o manualmente.")}</section>
      <section class="panel"><div class="panel-head"><h2>Replay</h2></div>
        <div class="row"><input type="datetime-local" id="i3ReplayAt"><button class="ghost small" id="i3Replay">Reconstruir</button></div>
        <div id="i3ReplayOut" class="muted small"></div></section>`;
  },
  graph(data) {
    const counts = data.counts || {};
    const weak = data.weak_relationships || {};
    return `<div class="metric-grid compact">
        <div class="metric"><span class="metric-label">Entidades</span><strong>${counts.entities || 0}</strong></div>
        <div class="metric"><span class="metric-label">Aristas</span><strong>${counts.edges || 0}</strong></div>
        <div class="metric"><span class="metric-label">Comunidades</span><strong>${(data.communities || []).length}</strong></div>
        <div class="metric"><span class="metric-label">Aristas débiles</span><strong>${((weak.ratio || 0) * 100).toFixed(0)}%</strong></div>
      </div>
      <section class="panel"><div class="panel-head"><h2>Advertencia epistémica</h2></div><p>${i3Esc(weak.warning || data.note || "")}</p></section>
      <section class="panel"><div class="panel-head"><h2>Centralidad (PageRank)</h2></div>
        ${i3Table(["Nodo", "Valor"], (data.pagerank || []).map((n) => [`<code>${i3Esc(n.node)}</code>`, Number(n.value).toFixed(6)]))}</section>
      <section class="panel"><div class="panel-head"><h2>Camino entre entidades</h2></div>
        <form id="i3Path" class="grid-form"><label>Origen <input name="src" required></label><label>Destino <input name="dst" required></label>
        <button class="ghost" type="submit">Buscar camino</button></form><div id="i3PathOut" class="muted small"></div></section>`;
  },
  geoint(data) {
    const meta = data.metadata || {};
    const features = data.features || [];
    return `<div class="metric-grid compact">
        <div class="metric"><span class="metric-label">Puntos</span><strong>${meta.count || 0}</strong></div>
        <div class="metric"><span class="metric-label">Precisión máx.</span><strong>${i3Esc(meta.max_precision || "—")}</strong></div>
        <div class="metric"><span class="metric-label">Seudonimizado</span><strong>${meta.pseudonymized ? "sí" : "no"}</strong></div>
      </div>
      <section class="panel"><div class="panel-head"><h2>Política</h2></div><ul>${(meta.policy || []).map((p) => `<li>${i3Esc(p)}</li>`).join("")}</ul></section>
      <section class="panel"><div class="panel-head"><h2>Exportar</h2></div>
        <div class="row"><select id="i3GeoPrecision"><option value="gps">GPS</option><option value="street">Calle</option><option value="city" selected>Ciudad</option><option value="region">Región</option><option value="country">País</option></select>
        <label class="check"><input type="checkbox" id="i3GeoPseudo"> Seudonimizar</label>
        <button class="primary small" id="i3GeoExport">Generar GeoJSON</button></div></section>
      <section class="panel"><div class="panel-head"><h2>Features</h2></div>
      ${features.length ? i3Table(["ID", "Etiqueta", "Precisión", "Fuente"], features.slice(0, 200).map((f) => [
        `<code>${i3Esc(f.id)}</code>`, i3Esc(f.properties?.label), i3Esc(f.properties?.precision), i3Esc(f.properties?.source)]))
        : i3Empty("Sin coordenadas", "Analiza una imagen con EXIF o registra una ubicación con latitud/longitud.")}</section>`;
  },
  cti(data) {
    const items = data.indicators || [];
    const summary = data.summary || {};
    return `<div class="metric-grid compact">
        <div class="metric"><span class="metric-label">IOC</span><strong>${summary.total || 0}</strong></div>
        <div class="metric"><span class="metric-label">Activos</span><strong>${summary.by_lifecycle?.active || 0}</strong></div>
        <div class="metric"><span class="metric-label">Expirados</span><strong>${summary.by_lifecycle?.expired || 0}</strong></div>
        <div class="metric"><span class="metric-label">MISP</span><strong>${i3Esc(summary.misp?.status || "NOT_CONFIGURED")}</strong></div>
      </div>
      <section class="panel"><div class="panel-head"><h2>Añadir IOC</h2></div>
        <form id="i3Ioc" class="grid-form"><label>Valor <input name="value" required placeholder="dominio, IP, URL, hash, email"></label>
        <label>TLP <select name="tlp"><option>AMBER</option><option>GREEN</option><option>RED</option><option>CLEAR</option></select></label>
        <label>Confianza <input type="number" name="confidence" min="0" max="1" step="0.05" value="0.6"></label>
        <label>Etiquetas <input name="labels" placeholder="phishing, c2"></label>
        <button class="primary" type="submit">Registrar</button></form></section>
      ${items.length ? i3Table(["Tipo", "Valor", "TLP", "Ciclo", "Confianza"], items.map((i) => [
        i3Esc(i.type), `<code>${i3Esc(i.value)}</code>`, i3Esc(i.tlp), `<span class="status-pill">${i3Esc(i.lifecycle)}</span>`,
        Number(i.confidence).toFixed(2)])) : i3Empty("Sin indicadores", "Registra un IOC para exportarlo en STIX 2.1.")}
      <section class="panel"><div class="panel-head"><h2>Interoperabilidad</h2></div>
        <p><a class="ghost small" href="/api/v3/cases/${i3Case()}/cti/stix" target="_blank" rel="noopener">Ver STIX 2.1</a>
        <a class="ghost small" href="/api/v3/cases/${i3Case()}/cti/misp" target="_blank" rel="noopener">Payload MISP</a></p>
        <p class="muted small">${i3Esc(summary.note || "")}</p></section>`;
  },
  custody(data) {
    const chain = data.chain || {};
    const rows = (data.checkpoints || []).map((c) => [
      c.seq, `<code>${i3Esc(String(c.root_hash).slice(0, 16))}…</code>`, i3Esc(c.alg),
      new Date(c.created * 1000).toLocaleString(),
    ]);
    return `<div class="metric-grid compact">
        <div class="metric"><span class="metric-label">Checkpoints</span><strong>${(data.checkpoints || []).length}</strong></div>
        <div class="metric"><span class="metric-label">Cadena</span><strong>${chain.ok ? "VÁLIDA" : "NO VERIFICADA"}</strong></div>
        <div class="metric"><span class="metric-label">Firma</span><strong>${i3Esc(data.signing?.algorithm || "—")}</strong></div>
      </div>
      <div class="view-actions"><button class="primary small" id="i3Checkpoint">Crear checkpoint firmado</button>
        <a class="ghost small" href="/api/v3/cases/${i3Case()}/custody/package" target="_blank" rel="noopener">Exportar paquete</a></div>
      ${rows.length ? i3Table(["#", "Root hash", "Algoritmo", "Fecha"], rows)
        : i3Empty("Sin checkpoints", "Crea un checkpoint para sellar el conjunto actual de evidencias.")}
      <p class="policy-note">${i3Esc(data.signing?.note || "")}</p>`;
  },
  hypotheses(data) {
    const items = data.hypotheses || [];
    const cards = items.map((h) => `<article class="panel hypothesis-card">
      <div class="panel-head"><h2>${i3Esc(h.statement)}</h2><span class="status-pill">${i3Esc(h.status)}</span></div>
      <p class="muted small">Confianza heurística ${Number(h.confidence).toFixed(2)} · ${i3Esc(h.confidence_kind)}</p>
      <p>${i3Esc(h.rationale)}</p>
      <p class="muted small">Apoyo: ${(h.support || []).map((e) => `<code>${i3Esc(e.id.slice(0, 8))}</code>`).join(" ") || "sin evidencia directa"}</p>
      <p class="muted small">Refutación: ${(h.contradict || []).map((e) => `<code>${i3Esc(e.id.slice(0, 8))}</code>`).join(" ") || "ninguna"}</p>
      <p class="muted small">Lagunas: ${(h.missing || []).map(i3Esc).join(" · ") || "—"}</p>
      <div class="row"><button class="ghost small" data-i3-hyp="${i3Esc(h.id)}" data-status="supported">Marcar apoyada</button>
      <button class="ghost small" data-i3-hyp="${i3Esc(h.id)}" data-status="refuted">Refutar</button></div>
    </article>`).join("");
    return `<div class="view-actions"><button class="primary small" id="i3GenHyp">Generar hipótesis</button></div>
      ${cards || i3Empty("Sin hipótesis", "Genera hipótesis a partir de infraestructura compartida, alias y contradicciones.")}
      <section class="panel"><div class="panel-head"><h2>Próximos pasos lícitos</h2></div><ul>${(data.next_steps || []).map((s) => `<li>${i3Esc(s)}</li>`).join("")}</ul></section>`;
  },
  agents(data) {
    const agents = data.agents || [];
    return `<section class="panel"><div class="panel-head"><h2>Ejecutar agente</h2><span class="muted small">${agents.length} agentes</span></div>
      <form id="i3AgentRun" class="grid-form">
        <label>Agente <select name="agent">${agents.map((a) => `<option value="${i3Esc(a.id)}">${i3Esc(a.name)} · ${a.budget_tokens} tok</option>`).join("")}</select></label>
        <label>Pregunta <input name="question" maxlength="2000" placeholder="Resume el estado de verificación del caso"></label>
        <button class="primary" type="submit">Ejecutar</button>
      </form><div id="i3AgentOut" class="agent-output"></div></section>
      <section class="panel"><div class="panel-head"><h2>Agentes disponibles</h2></div>
      ${i3Table(["Agente", "Enfoque", "Presupuesto"], agents.map((a) => [`<strong>${i3Esc(a.name)}</strong><br><code>${i3Esc(a.id)}</code>`, i3Esc(a.focus), `${a.budget_tokens} tokens · ${a.max_seconds}s`]))}</section>`;
  },
  privacy(data) {
    const p = data.policy || {};
    const r = data.retention || {};
    return `<section class="panel"><div class="panel-head"><h2>Política del caso</h2><span class="status-pill">${i3Esc(p.review_status || "pending")}</span></div>
      <form id="i3Privacy" class="grid-form">
        <label>Finalidad <input name="purpose" value="${i3Esc(p.purpose || "")}" maxlength="2000"></label>
        <label>Base legítima <input name="legal_basis" value="${i3Esc(p.legal_basis || "")}" maxlength="1000"></label>
        <label>Alcance <input name="scope" value="${i3Esc(p.scope || "")}" maxlength="2000"></label>
        <label>Sensibilidad <select name="sensitivity">${["standard", "elevated", "sensitive", "restricted"].map((s) => `<option ${p.sensitivity === s ? "selected" : ""}>${s}</option>`).join("")}</select></label>
        <label>Retención (días) <input type="number" name="retention_days" min="1" max="3650" value="${p.retention_days || 365}"></label>
        <label>Revisión <select name="review_status">${["pending", "approved", "rejected", "needs_changes"].map((s) => `<option ${p.review_status === s ? "selected" : ""}>${s}</option>`).join("")}</select></label>
        <button class="primary" type="submit">Guardar política</button>
      </form>
      <p class="muted small">${i3Esc(p.compliance_note || "La plataforma facilita el cumplimiento; no lo garantiza por sí sola.")}</p></section>
      <section class="panel"><div class="panel-head"><h2>Minimización y PII</h2></div>
        <div class="row"><button class="ghost small" id="i3ScanPii">Escanear PII</button>
        <button class="ghost small" id="i3AccessLog">Registro de accesos</button></div><div id="i3PrivacyOut" class="muted small">
        ${r.configured ? `Retención: ${r.retention_days} días · quedan ${r.days_left} días${r.expired ? " · EXPIRADO" : ""}` : "Sin política configurada"}</div></section>`;
  },
  evaluation(data) {
    const runs = data.runs || [];
    return `<div class="view-actions"><button class="primary small" id="i3EvalRun">Ejecutar evaluación</button></div>
      ${runs.length ? runs.map((r) => `<section class="panel"><div class="panel-head"><h2>${i3Esc(r.name)}</h2><span class="muted small">${new Date(r.created * 1000).toLocaleString()}</span></div>
        <pre class="code-block">${i3Esc(JSON.stringify(r.metrics, null, 2))}</pre></section>`).join("")
        : i3Empty("Sin evaluaciones", "Ejecuta la suite sintética para medir precisión, recall, F1, FPR, FNR, Brier y calibración.")}`;
  },
  reports(data) {
    const sections = data.sections || [];
    const links = ["html", "md", "json", "csv", "pdf"].map((f) => `<a class="ghost small" href="/api/v3/cases/${i3Case()}/report3?format=${f}" target="_blank" rel="noopener">${f.toUpperCase()}</a>`).join(" ");
    return `<section class="panel"><div class="panel-head"><h2>Descargar informe 3.0</h2></div><p>${links}</p>
      <p class="muted small">Cada afirmación material apunta a evidencia. El paquete de custodia se exporta por separado.</p></section>
      <section class="panel"><div class="panel-head"><h2>21 secciones</h2></div><ol class="section-list">${sections.map((s) => `<li>${i3Esc(s)}</li>`).join("")}</ol></section>
      <section class="panel"><div class="panel-head"><h2>Resumen</h2></div><p>${i3Esc(data.summary || "")}</p>
      <p class="muted small">${i3Esc(data.confidence_model?.note || "")}</p></section>`;
  },
};

/* ---------------------------------------------------------------- binders */
const I3_BINDERS = {
  sources() {
    document.getElementById("i3Reliability")?.addEventListener("submit", async (event) => {
      event.preventDefault();
      const form = new FormData(event.target);
      const payload = { source: form.get("source"), rationale: form.get("rationale") || "" };
      ["independence", "freshness", "coverage", "reproducibility", "bias", "availability"].forEach((key) => {
        payload[key] = Number(form.get(key));
      });
      try {
        const result = await i3Api("/api/v3/sources/reliability", { method: "POST", body: payload });
        i3Toast(`Fiabilidad ${result.score} guardada · confianza ${result.confidence}`);
        i3Render("sources", true);
      } catch (err) { i3Toast(err.message, true); }
    });
  },
  entities() {
    document.getElementById("i3GenCandidates")?.addEventListener("click", async () => {
      try {
        const result = await i3Api(`/api/v3/cases/${i3Case()}/entity-candidates/generate`, { method: "POST" });
        i3Toast(`${result.generated} candidatos generados`);
        i3Render("entities", true);
      } catch (err) { i3Toast(err.message, true); }
    });
    document.querySelectorAll("[data-i3-review]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        try {
          await i3Api(`/api/v3/cases/${i3Case()}/entity-candidates/${encodeURIComponent(btn.dataset.i3Review)}/review`, {
            method: "POST", body: { status: btn.dataset.status, reviewer: "local-analyst" },
          });
          i3Toast("Revisión registrada");
          i3Render("entities", true);
        } catch (err) { i3Toast(err.message, true); }
      });
    });
  },
  temporal() {
    const snap = async () => {
      try {
        const result = await i3Api(`/api/v3/cases/${i3Case()}/temporal/snapshots`, { method: "POST" });
        i3Toast(`Snapshot ${String(result.root_hash).slice(0, 12)}…`);
        i3Render("temporal", true);
      } catch (err) { i3Toast(err.message, true); }
    };
    document.getElementById("i3Snapshot")?.addEventListener("click", snap);
    document.getElementById("i3Replay")?.addEventListener("click", async () => {
      const value = document.getElementById("i3ReplayAt")?.value;
      if (!value) return i3Toast("Selecciona fecha y hora", true);
      const at = new Date(value).getTime() / 1000;
      try {
        const result = await i3Api(`/api/v3/cases/${i3Case()}/temporal/replay?at=${at}`);
        document.getElementById("i3ReplayOut").textContent =
          `${result.counts.entities} entidades · ${result.counts.relations} relaciones · ${result.note}`;
      } catch (err) { i3Toast(err.message, true); }
    });
  },
  graph() {
    document.getElementById("i3Path")?.addEventListener("submit", async (event) => {
      event.preventDefault();
      const form = new FormData(event.target);
      try {
        const result = await i3Api(`/api/v3/cases/${i3Case()}/graph/path`, {
          method: "POST", body: { src: form.get("src"), dst: form.get("dst") },
        });
        document.getElementById("i3PathOut").textContent = result.found
          ? `Camino (${result.path.length} nodos): ${result.path.join(" → ")}` : result.note;
      } catch (err) { i3Toast(err.message, true); }
    });
  },
  geoint() {
    document.getElementById("i3GeoExport")?.addEventListener("click", async () => {
      const precision = document.getElementById("i3GeoPrecision").value;
      const pseudo = document.getElementById("i3GeoPseudo").checked;
      try {
        const result = await i3Api(`/api/v3/cases/${i3Case()}/geoint?max_precision=${precision}&pseudonymize=${pseudo}`);
        const blob = new Blob([JSON.stringify(result, null, 2)], { type: "application/geo+json" });
        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url; link.download = `geoint_${i3Case()}.geojson`; link.click();
        URL.revokeObjectURL(url);
        i3Toast(`${result.features.length} features exportadas`);
      } catch (err) { i3Toast(err.message, true); }
    });
  },
  cti() {
    document.getElementById("i3Ioc")?.addEventListener("submit", async (event) => {
      event.preventDefault();
      const form = new FormData(event.target);
      try {
        await i3Api(`/api/v3/cases/${i3Case()}/cti/indicators`, {
          method: "POST",
          body: {
            value: form.get("value"), tlp: form.get("tlp"), confidence: Number(form.get("confidence")),
            labels: String(form.get("labels") || "").split(",").map((s) => s.trim()).filter(Boolean),
          },
        });
        i3Toast("IOC registrado");
        i3Render("cti", true);
      } catch (err) { i3Toast(err.message, true); }
    });
  },
  custody() {
    document.getElementById("i3Checkpoint")?.addEventListener("click", async () => {
      try {
        const result = await i3Api(`/api/v3/cases/${i3Case()}/custody/checkpoints`, { method: "POST" });
        i3Toast(`Checkpoint #${result.seq} firmado (${result.alg})`);
        i3Render("custody", true);
      } catch (err) { i3Toast(err.message, true); }
    });
  },
  hypotheses() {
    document.getElementById("i3GenHyp")?.addEventListener("click", async () => {
      try {
        const result = await i3Api(`/api/v3/cases/${i3Case()}/hypotheses/generate`, { method: "POST" });
        i3Toast(`${result.generated} hipótesis generadas`);
        i3Render("hypotheses", true);
      } catch (err) { i3Toast(err.message, true); }
    });
    document.querySelectorAll("[data-i3-hyp]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        try {
          await i3Api(`/api/v3/cases/${i3Case()}/hypotheses/${encodeURIComponent(btn.dataset.i3Hyp)}/review`, {
            method: "POST", body: { status: btn.dataset.status, reviewer: "local-analyst" },
          });
          i3Toast("Hipótesis revisada");
          i3Render("hypotheses", true);
        } catch (err) { i3Toast(err.message, true); }
      });
    });
  },
  agents() {
    document.getElementById("i3AgentRun")?.addEventListener("submit", async (event) => {
      event.preventDefault();
      const form = new FormData(event.target);
      const out = document.getElementById("i3AgentOut");
      out.innerHTML = '<div class="sk-panel"></div>';
      try {
        const result = await i3Api(`/api/v3/cases/${i3Case()}/agents/${form.get("agent")}/run`, {
          method: "POST", body: { question: form.get("question") || "" },
        });
        out.innerHTML = `<pre class="code-block">${i3Esc(JSON.stringify(result, null, 2))}</pre>`;
      } catch (err) {
        out.innerHTML = `<p class="error-banner">${i3Esc(err.message)}</p>`;
      }
    });
  },
  privacy() {
    document.getElementById("i3Privacy")?.addEventListener("submit", async (event) => {
      event.preventDefault();
      const form = new FormData(event.target);
      try {
        await i3Api(`/api/v3/cases/${i3Case()}/privacy`, {
          method: "PUT",
          body: {
            purpose: form.get("purpose"), legal_basis: form.get("legal_basis"), scope: form.get("scope"),
            sensitivity: form.get("sensitivity"), retention_days: Number(form.get("retention_days")),
            review_status: form.get("review_status"),
          },
        });
        i3Toast("Política guardada");
        i3Render("privacy", true);
      } catch (err) { i3Toast(err.message, true); }
    });
    document.getElementById("i3ScanPii")?.addEventListener("click", async () => {
      try {
        const result = await i3Api(`/api/v3/cases/${i3Case()}/privacy/pii`);
        document.getElementById("i3PrivacyOut").textContent =
          `${result.evidence_with_pii} evidencias con PII · ${result.personal_entities} entidades personales · ${result.recommendation}`;
      } catch (err) { i3Toast(err.message, true); }
    });
    document.getElementById("i3AccessLog")?.addEventListener("click", async () => {
      try {
        const result = await i3Api(`/api/v3/cases/${i3Case()}/privacy/access`);
        document.getElementById("i3PrivacyOut").textContent =
          result.access.length ? result.access.map((a) => `${new Date(a.created * 1000).toLocaleString()} · ${a.actor} · ${a.action}`).join("\n") : "Sin accesos registrados";
      } catch (err) { i3Toast(err.message, true); }
    });
  },
  evaluation() {
    document.getElementById("i3EvalRun")?.addEventListener("click", async () => {
      try {
        i3Toast("Ejecutando suite de evaluación…");
        await i3Api(`/api/v3/cases/${i3Case()}/evaluation/run`, { method: "POST" });
        i3Render("evaluation", true);
      } catch (err) { i3Toast(err.message, true); }
    });
  },
  reports() {},
};

/* ------------------------------------------------------------- navigation */
function showIntel3(tab = "sources", render = true) {
  const view = document.getElementById("intel3View");
  if (!view) return;
  document.querySelectorAll(".view").forEach((item) => item.classList.add("hidden"));
  document.body.classList.add("platform-focus");
  view.classList.remove("hidden");
  document.querySelectorAll(".tab").forEach((item) => item.classList.remove("active"));
  document.querySelectorAll(".rail-item").forEach((btn) => {
    btn.classList.remove("active");
    if (btn.dataset.view) btn.setAttribute("aria-current", "false");
  });
  I3.tab = tab;
  i3Shell(tab);
  if (render) i3Render(tab, false);
}

let i3Bound = false;
function bindIntel3() {
  if (i3Bound) return;
  i3Bound = true;
  document.querySelectorAll("#intel3Tabs [data-intel]").forEach((btn) => {
    btn.addEventListener("click", () => i3Render(btn.dataset.intel));
  });
  document.querySelectorAll(".rail-intel[data-intel]").forEach((btn) => {
    btn.addEventListener("click", () => i3Render(btn.dataset.intel));
  });
  document.getElementById("intel3Refresh")?.addEventListener("click", () => i3Render(I3.tab, true));
  window.addEventListener("osint:case", () => { I3.data = {}; if (!document.getElementById("intel3View")?.classList.contains("hidden")) i3Render(I3.tab, true); });
}

document.addEventListener("DOMContentLoaded", bindIntel3);
if (document.readyState !== "loading") bindIntel3();

window.showIntel3 = showIntel3;
window.i3Render = i3Render;
