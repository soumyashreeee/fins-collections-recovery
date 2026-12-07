(() => {
  const state = {
    persona: "manager",
    accountId: null,
    account: null,
    allowedNext: [],
    serving: "warming",
  };

  const $ = (id) => document.getElementById(id);
  const fmt = (n) =>
    n == null || n === ""
      ? "—"
      : typeof n === "number"
        ? n.toLocaleString("en-IN", { maximumFractionDigits: 2 })
        : String(n);

  async function api(path, opts = {}) {
    const res = await fetch(path, {
      headers: { "Content-Type": "application/json", ...(opts.headers || {}) },
      ...opts,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || data.error || res.statusText);
    return data;
  }

  function setServing(mode, banner) {
    state.serving = mode;
    const chip = $("servingChip");
    chip.textContent = mode === "lakebase" ? "Serving: Lakebase" : "Serving: Delta fallback";
    chip.classList.toggle("delta", mode !== "lakebase");
    const b = $("fallbackBanner");
    if (banner || mode === "delta") {
      b.textContent = banner || "Serving: Delta fallback (Lakebase cold/unavailable)";
      b.classList.add("show");
    } else {
      b.classList.remove("show");
    }
  }

  function renderPersonas(personas) {
    const root = $("personaSwitch");
    root.innerHTML = "";
    (personas || []).forEach((p) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.textContent = p.label;
      btn.dataset.persona = p.id;
      if (p.id === state.persona) btn.classList.add("active");
      btn.addEventListener("click", async () => {
        state.persona = p.id;
        [...root.querySelectorAll("button")].forEach((b) =>
          b.classList.toggle("active", b.dataset.persona === p.id)
        );
        await api("/api/persona", {
          method: "POST",
          body: JSON.stringify({ persona: p.id }),
        }).catch(() => null);
        await Promise.all([loadKpis(), loadWorklist()]);
        if (state.accountId) await loadAccount(state.accountId);
      });
      root.appendChild(btn);
    });
  }

  function bucketPill(bucket) {
    const b = bucket || "";
    const cls = b.startsWith("NPA") ? "npa" : b.startsWith("SMA") ? "sma" : "ok";
    return `<span class="pill ${cls}">${b || "—"}</span>`;
  }

  async function loadHealth() {
    const h = await api("/api/health");
    setServing(h.serving, h.banner);
    renderPersonas(h.personas);
    return h;
  }

  async function loadKpis() {
    const root = $("kpiGrid");
    root.innerHTML = `<div class="skeleton" style="height:88px"></div><div class="skeleton" style="height:88px"></div><div class="skeleton" style="height:88px"></div>`;
    try {
      const data = await api(`/api/kpis?persona=${state.persona}`);
      setServing(data.serving, data.banner);
      const k = data.kpis || {};
      const p = data.ptp || {};
      root.innerHTML = [
        ["Worklist", fmt(k.worklist_n), `SMA ${fmt(k.sma_n)} · NPA ${fmt(k.npa_n)}`],
        ["Avg propensity", fmt(k.avg_propensity), `Priority ${fmt(k.avg_priority)}`],
        ["PTP follow-ups", fmt(p.open_ptp_n || k.nba_ptp_n), `Broken ${fmt(p.broken_n)} · Kept ${fmt(p.kept_n)}`],
      ]
        .map(
          ([label, value, meta]) =>
            `<div class="kpi"><div class="label">${label}</div><div class="value">${value}</div><div class="meta">${meta}</div></div>`
        )
        .join("");
      const langs = `EN ${fmt(k.en_n)} · HI ${fmt(k.hi_n)} · TA ${fmt(k.ta_n)}`;
      const legal = (data.legal_by_process || [])
        .map((r) => `${r.process}: ${r.cases}`)
        .join(" · ");
      $("kpiExtra").innerHTML = `<div class="detail-grid">
        <div class="field"><div class="k">Language mix (queue)</div><div class="v">${langs}</div></div>
        <div class="field"><div class="k">Legal processes</div><div class="v">${legal || "—"}</div></div>
        <div class="field"><div class="k">Freshness</div><div class="v">${data.freshness || "—"} · as-of ${data.as_of || ""}</div></div>
        <div class="field"><div class="k">Persona scope</div><div class="v">${state.persona}</div></div>
      </div>`;
    } catch (e) {
      root.innerHTML = `<div class="empty">KPI load failed: ${e.message}</div>`;
    }
  }

  async function loadWorklist() {
    const root = $("worklist");
    root.innerHTML = `<div class="skeleton"></div><div class="skeleton"></div><div class="skeleton"></div>`;
    const circle = $("circleFilter").value;
    const q = new URLSearchParams({ persona: state.persona, limit: "60" });
    if (circle) q.set("circle", circle);
    try {
      const data = await api(`/api/worklist?${q}`);
      setServing(data.serving, data.banner);
      if (!data.rows?.length) {
        root.innerHTML = `<div class="empty">No accounts in queue for this persona/filter</div>`;
        return;
      }
      root.innerHTML = `<table>
        <thead><tr>
          <th>Account</th><th>Bucket</th><th>DPD</th><th>Propensity</th><th>Priority</th><th>NBA</th><th>Lang</th><th>Circle</th>
        </tr></thead>
        <tbody>
          ${data.rows
            .map(
              (r) => `<tr data-account="${r.account_id}" class="${r.account_id === state.accountId ? "selected" : ""}">
              <td><strong>${r.account_id}</strong><div style="color:var(--muted);font-size:.8rem">${r.customer_name || ""} · ${r.product_code || ""}</div></td>
              <td>${bucketPill(r.bucket)}</td>
              <td>${fmt(r.dpd)}</td>
              <td>${fmt(r.score_propensity)}</td>
              <td>${fmt(r.dialer_priority)}</td>
              <td><span class="pill nba">${r.nba_action || "—"}</span></td>
              <td>${(r.language_pref || "").toUpperCase()}</td>
              <td>${r.circle || ""}</td>
            </tr>`
            )
            .join("")}
        </tbody></table>`;
      root.querySelectorAll("tr[data-account]").forEach((tr) => {
        tr.addEventListener("click", () => loadAccount(tr.dataset.account));
      });
    } catch (e) {
      root.innerHTML = `<div class="empty">Worklist failed: ${e.message}</div>`;
    }
  }

  function renderAccount(data) {
    const a = data.account || {};
    state.account = a;
    state.allowedNext = data.allowed_transitions || [];
    $("accountSub").textContent = `${a.account_id || ""} · ${a.circle || ""} · serving ${data.serving}`;
    $("copilotAccount").value = a.account_id || "";
    const piiNote =
      state.persona === "compliance"
        ? "PII unmasked (compliance)"
        : "PII masked via governance views";
    $("accountDetail").innerHTML = `
      <div class="detail-grid">
        <div class="field"><div class="k">Customer</div><div class="v">${a.customer_name || "—"}</div></div>
        <div class="field"><div class="k">Phone</div><div class="v">${a.phone_synth || "—"}</div></div>
        <div class="field"><div class="k">Aadhaar</div><div class="v">${a.aadhaar_synth || "—"}</div></div>
        <div class="field"><div class="k">PAN</div><div class="v">${a.pan_synth || "—"}</div></div>
        <div class="field"><div class="k">Product / Bucket</div><div class="v">${a.product_code || "—"} · ${bucketPill(a.bucket)}</div></div>
        <div class="field"><div class="k">DPD / OS principal</div><div class="v">${fmt(a.dpd)} · ₹${fmt(a.os_principal)}</div></div>
        <div class="field"><div class="k">Scores</div><div class="v">P ${fmt(a.score_propensity)} · R ${fmt(a.score_roll_rate)} · E ${fmt(a.score_early_warning)}</div></div>
        <div class="field"><div class="k">NBA / Lang</div><div class="v"><span class="pill nba">${a.nba_action || "—"}</span> · ${(a.language_pref || "").toUpperCase()}</div></div>
        <div class="field"><div class="k">Legal</div><div class="v">${a.legal_track || "—"} / ${a.legal_stage || "—"}</div></div>
        <div class="field"><div class="k">Policy</div><div class="v">${piiNote}</div></div>
      </div>
      <h2 style="margin-top:1rem;font-size:1rem">Open PTPs</h2>
      <div class="table-wrap" style="max-height:160px">
        <table><thead><tr><th>PTP</th><th>Due</th><th>Amount</th><th>Outcome</th></tr></thead>
        <tbody>${(data.ptps || [])
          .slice(0, 8)
          .map(
            (p) =>
              `<tr><td>${p.ptp_id}</td><td>${p.due_date || ""}</td><td>₹${fmt(p.ptp_amount)}</td><td>${p.outcome || ""}</td></tr>`
          )
          .join("") || `<tr><td colspan="4">No PTPs</td></tr>`}
        </tbody></table>
      </div>`;
    renderLegal(data);
  }

  function renderLegal(data) {
    const board = data.legal_board || {};
    const stages = board.stages || [];
    if (!board.process) {
      $("legalBoard").innerHTML = `<div class="empty">No legal track on this account</div>`;
      $("legalNext").innerHTML = "";
      $("legalTimeline").innerHTML = "";
      return;
    }
    $("legalBoard").innerHTML = `<div style="margin-bottom:.5rem"><strong>${board.process}</strong> · current <span class="pill sma">${board.current_stage || "—"}</span></div>
      <div class="legal-board">${stages
        .map(
          (s) =>
            `<div class="legal-stage ${s.status}"><div class="stage-name">${s.stage}</div><div>${s.status}</div></div>`
        )
        .join("")}</div>`;
    const next = data.allowed_transitions || [];
    $("legalNext").innerHTML = next.length
      ? next.map((s) => `<option value="${s}">${s}</option>`).join("")
      : `<option value="">No allowed transition</option>`;
    $("legalTimeline").innerHTML = (data.legal_timeline || [])
      .map(
        (e) => `<div class="tl-item"><div class="tl-dot"></div><div class="tl-body">
          <strong>${e.from_stage || "∅"} → ${e.to_stage}</strong>
          <span>${e.event_ts || ""} · ${e.actor_role || ""} · ${e.document_type || ""}</span>
        </div></div>`
      )
      .join("") || `<div class="empty">No stage events</div>`;
  }

  async function loadAccount(accountId) {
    state.accountId = accountId;
    $("accountDetail").innerHTML = `<div class="skeleton"></div><div class="skeleton"></div>`;
    try {
      const data = await api(`/api/account/${accountId}?persona=${state.persona}`);
      setServing(data.serving, data.banner);
      renderAccount(data);
      document.querySelectorAll("#worklist tr[data-account]").forEach((tr) => {
        tr.classList.toggle("selected", tr.dataset.account === accountId);
      });
    } catch (e) {
      $("accountDetail").innerHTML = `<div class="empty">${e.message}</div>`;
    }
  }

  function addBubble(role, text, meta = false) {
    const log = $("chatLog");
    const div = document.createElement("div");
    div.className = `bubble ${meta ? "meta" : role}`;
    div.textContent = text;
    log.appendChild(div);
    log.scrollTop = log.scrollHeight;
  }

  async function sendCopilot(message, proposedCallTs = null) {
    const account_id = $("copilotAccount").value.trim() || state.accountId;
    const language = $("copilotLang").value || null;
    if (!message.trim()) return;
    addBubble("user", message);
    addBubble("bot", "Thinking…", true);
    $("btnSend").disabled = true;
    try {
      const result = await api("/api/copilot", {
        method: "POST",
        body: JSON.stringify({
          message,
          account_id,
          persona: state.persona,
          language,
          proposed_call_ts: proposedCallTs,
        }),
      });
      $("chatLog").lastChild.remove();
      addBubble("bot", result.reply || JSON.stringify(result));
      if (result.guardrail_block) {
        addBubble("bot", "Guardrail block recorded in action log.", true);
      }
      if (result.trace_id) addBubble("bot", `trace: ${result.trace_id}`, true);
      if (account_id) await loadAccount(account_id);
    } catch (e) {
      $("chatLog").lastChild.remove();
      addBubble("bot", `Error: ${e.message}`);
    } finally {
      $("btnSend").disabled = false;
    }
  }

  function wireNav() {
    document.querySelectorAll(".nav-tabs button").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".nav-tabs button").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        document.querySelectorAll(".view").forEach((v) => v.classList.add("hidden"));
        $(`view-${btn.dataset.view}`).classList.remove("hidden");
      });
    });
  }

  function wireActions() {
    $("btnWarm").addEventListener("click", async () => {
      const r = await api("/api/warm", { method: "POST" });
      setServing(r.serving, r.ping?.ok ? null : r.ping?.error);
    });
    $("btnRefresh").addEventListener("click", async () => {
      await loadHealth();
      await Promise.all([loadKpis(), loadWorklist()]);
    });
    $("btnLoadWorklist").addEventListener("click", loadWorklist);
    $("btnPtp").addEventListener("click", async () => {
      if (!state.accountId) return alert("Select an account first");
      const body = {
        account_id: state.accountId,
        amount: Number($("ptpAmount").value || 0),
        due_date: $("ptpDue").value,
        persona: state.persona,
      };
      const r = await api("/api/ptp", { method: "POST", body: JSON.stringify(body) });
      alert(r.ok ? `PTP ${r.ptp_id} logged` : r.error || "Failed");
      await loadAccount(state.accountId);
    });
    $("btnLegal").addEventListener("click", async () => {
      if (!state.accountId) return alert("Select an account first");
      const to_stage = $("legalNext").value;
      if (!to_stage) return alert("No allowed transition");
      const r = await api("/api/legal/advance", {
        method: "POST",
        body: JSON.stringify({
          account_id: state.accountId,
          to_stage,
          persona: state.persona,
        }),
      });
      alert(r.ok ? `Advanced to ${r.to_stage}` : r.reason || "Blocked");
      await loadAccount(state.accountId);
    });
    $("btnSend").addEventListener("click", () => {
      const msg = $("chatInput").value;
      $("chatInput").value = "";
      sendCopilot(msg);
    });
    document.querySelectorAll(".chat-tools button").forEach((btn) => {
      btn.addEventListener("click", () =>
        sendCopilot(btn.dataset.prompt, btn.dataset.callTs || null)
      );
    });
  }

  async function boot() {
    wireNav();
    wireActions();
    addBubble("bot", "Copilot ready. Open a Tamil-pref case and try a script or after-hours call.");
    try {
      await loadHealth();
      await Promise.all([loadKpis(), loadWorklist()]);
    } catch (e) {
      setServing("delta", e.message);
    }
  }

  boot();
})();
