const $ = (id) => document.getElementById(id),
  esc = (v) =>
    String(v ?? "").replace(/[&<>"']/g, (c) => "&#" + c.charCodeAt(0) + ";"),
  money = (n) => "₹" + Number(n).toLocaleString("en-IN"),
  date = (s) => {
    if (!s) return "Missing date";
    const parsed = new Date(s + "T00:00:00Z");
    if (
      Number.isNaN(parsed.valueOf()) ||
      parsed.toISOString().slice(0, 10) !== s
    )
      return "Invalid date · " + esc(s);
    return parsed.toLocaleDateString("en-IN", {
      timeZone: "UTC",
      day: "numeric",
      month: "short",
      year: "numeric",
    });
  },
  elapsed = (n) => (n < 60 ? Math.round(n) + "s" : Math.round(n / 60) + "m");
let keys =
    JSON.parse(localStorage.getItem("cw-keys") || "null") ||
    Array.from({ length: 6 }, (_, i) => "demo" + i),
  cache = {},
  current = keys[0],
  tab = 0,
  page = 0,
  timer;
function toast(msg) {
  $("toast").hidden = false;
  $("toast").textContent = msg;
  clearTimeout(timer);
  timer = setTimeout(() => ($("toast").hidden = true), 4800);
}
async function api(path, body) {
  const r = await fetch("/api/" + path, {
    cache: "no-store",
    ...(body instanceof FormData
      ? { method: "POST", body }
      : body
        ? {
            method: "POST",
            body: JSON.stringify(body),
            headers: { "Content-Type": "application/json" },
          }
        : {}),
  });
  if (r.status === 422) {
    const info = await r.json();
    if (typeof info.detail === "string") throw Error(info.detail);
  }
  if (!r.ok)
    throw Error(
      {
        413: "Files too large for this host.",
        422: "Check the amount, reason and required fields.",
        409: "Confirm the network and claim status first.",
      }[r.status] || "Could not complete this request. Try again.",
    );
  return r.json();
}
window.addEventListener("unhandledrejection", (e) => toast(e.reason.message));
const casepath = () => "cases/" + current;
const labels = {
  approve: "Approve",
  query: "Review",
  partial: "Partial",
  reject: "Reject",
  closed: "Closed",
};
function badge(x) {
  return `<span class="badge ${esc(x)}">${esc(labels[x] || x)}</span>`;
}
function list() {
  let count = 0,
    done = 0,
    seconds = 0;
  $("list").innerHTML =
    keys
      .map((k) => {
        let j = cache[k];
        if (!j) return "";
        if (j.closed) {
          done++;
          seconds += j.closed - j.created;
        }
        let r = j.analysis?.result,
          f = r?.fields,
          s = j.status == "ready" ? r.decision : j.status,
          name = f?.patient_name || j.number;
        if (
          ($("filter").value && $("filter").value !== s) ||
          !(name + " " + j.ref)
            .toLowerCase()
            .includes($("search").value.toLowerCase())
        )
          return "";
        count++;
        return `<button class="case ${k === current ? "active" : ""}" data-key="${esc(k)}"><span class="row"><b>${esc(name)}</b>${badge(s)}</span><span class="row"><small>${esc(j.ref)}</small><strong>${f ? money(f.total_billed) : "—"}</strong></span></button>`;
      })
      .join("") || '<div class="empty">No matching claims</div>';
  $("count").textContent = count;
  $("duration").textContent = keys.length - done + " open";
  $("metrics").textContent =
    done +
    " closed  ·  " +
    (done ? elapsed(seconds / done) : "—") +
    " avg. turnaround";
}
$("search").oninput = $("filter").onchange = list;
$("list").onclick = (e) => {
  let b = e.target.closest("[data-key]");
  if (b) {
    current = b.dataset.key;
    tab = page = 0;
    $("source").classList.remove("open");
    render();
    $("work").scrollTop = 0;
  }
};
async function load(k, attempt = 0) {
  let job;
  try {
    job = await api("cases/" + k);
  } catch (err) {
    if (attempt < 3) {
      setTimeout(() => load(k, attempt + 1), 1200 * (attempt + 1));
      return;
    }
    if (current === k) {
      $("work").innerHTML =
        '<div class="empty">The claim could not be loaded. <button id="again">Retry</button></div>';
      $("again").onclick = () => load(k);
    }
    toast(err.message);
    return;
  }
  cache[k] = job;
  if (["processing", "queued"].includes(job.status))
    setTimeout(() => load(k), 3000);
  list();
  if (k === current) render();
}
function render() {
  list();
  let j = cache[current],
    a = j.analysis,
    p = j.policy;
  if (!a) {
    $("work").innerHTML =
      `<h2>${esc(j.ref)}</h2><div class="empty">${esc(j.stage)}</div>`;
    $("source").innerHTML = "";
    return;
  }
  let r = a.result,
    f = r.fields,
    c = j.claim,
    closed = j.status == "closed";
  const idPage = j.pages.findIndex((x) => x.type === "id");
  const summary = c.sources.diagnosis;
  const invoice = c.sources.total_billed;
  const evidenceLinks = [
    ["Bill", invoice],
    ["Summary", summary],
    ["ID", idPage],
  ]
    .filter(([, n]) => n >= 0)
    .map(([t, n]) => `<button class="tag" data-page="${n}">${t} ↗</button>`)
    .join(" ");
  const lineSum = a.lines.reduce((sum, l) => sum + l.billed, 0);
  const field = (label, value, k) =>
    `<button class="field" data-page="${c.sources[k]}"><small>${label}</small>${esc(value)}</button>`;
  $("work").innerHTML =
    `<div class="row"><span class="eyebrow">${esc(j.ref)} &nbsp; · &nbsp; ${r.claim_type === "daycare" ? "Day care" : "Inpatient"}</span>${badge(j.final?.decision || r.decision)}</div>
 <div class="row"><h1><button class="link" style="font:inherit;color:inherit;letter-spacing:inherit" data-page="${c.sources.patient_name}">${esc(f.patient_name)}</button></h1><button class="mobile link" data-page="${page}">Sources ↗</button></div>
 <p class="muted" style="margin-top:5px">${esc({ SMART: "Smart Health", FAMILY: "Family Floater", SENIOR: "Senior Care" }[p.Plan])} &nbsp; · &nbsp; ${idPage >= 0 ? `<button class="link" data-page="${idPage}">${esc(j.number)} ↗</button>` : esc(j.number)} &nbsp; · &nbsp; <button class="link" data-page="${summary}">Age ${a.age} ↗</button></p>
 <div class="facts">${field("Hospital", c.hospital, "total_billed")}${field("Diagnosis", f.diagnosis, "diagnosis")}${field("Admitted", date(f.admission_date), "admission_date")}${field("Discharged", date(f.discharge_date), "discharge_date")}</div>
 <div class="row" style="margin-bottom:16px"><select class="network" id="network" aria-label="Hospital network" ${closed ? "disabled" : ""}><option value="" disabled>Set network</option><option value="true">In network</option><option value="false">Non-network</option></select><button class="link" id="version">Policy v${a.version} ↗</button></div>
 <div class="amounts"><div><button class="field" data-page="${c.sources.total_billed}"><small>Total billed</small><b>${money(f.total_billed)}</b></button></div><div><small>Deductions</small><b>${money(f.total_billed - (j.final?.amount ?? r.payable_amount))}</b></div><div><small>${closed ? "Recorded" : r.decision == "query" ? "Provisional" : "Payable"}</small><b>${money(j.final?.amount ?? r.payable_amount)}</b></div></div>
 ${r.decision == "query" ? `<div class="warning"><b>Review required</b> · ${esc([...r.fraud_flags, ...a.holds].join(" · ").replaceAll("_", " "))}${r.fraud_flags.includes("total_mismatch") ? `<p>Line sum ${money(lineSum)} · Printed total ${money(f.total_billed)}</p>` : ""}<p>${evidenceLinks}</p></div>` : ""}
 <nav>${["Calculation", "Policy basis", "Audit trail"].map((n, i) => `<button data-tab="${i}" class="${i === tab ? "active" : ""}">${n}</button>`).join("")}</nav><div id="body"></div>
 <div class="actions">${closed ? `<b>${j.reconciled ? "Core matched" : j.mode === "sample" ? "Training decision saved" : "Decision saved"}</b>${j.mode === "officer" && !j.reconciled ? '<button class="primary" id="sync">Sync to sandbox</button>' : ""}` : `<button id="override">Override</button><button class="primary" id="accept">${{ approve: "Approve", partial: "Approve partial", query: "Send for review", reject: "Record rejection" }[r.decision]} →</button>`}</div>`;
  $("version").onclick = () =>
    modal(
      "Policy comparison",
      `<div class="note"><span class="eyebrow">Admission date</span><h2>${date(f.admission_date)}</h2></div>
  <p>${a.version === "unresolved" ? "Verify the date before pricing." : a.version === "2026.1" ? "This admission predates 1 January 2027. Processing it later leaves the original terms intact." : "The 2027 amendment applies. The comparison holds the invoice, plan and member constant."}</p>
  <div class="row">2026 calculation <b>${money(j.previous ?? r.payable_amount)}</b></div>
  <div class="row">Applicable calculation <b>${money(r.payable_amount)}</b></div>
  <div class="row">Change <b>${money(r.payable_amount - (j.previous ?? r.payable_amount))}</b></div>
  <p class="muted">${r.claim_type === "daycare" ? "Day care bypasses the room cap and linked deductions. " : ""}${esc(a.reason)}. Amounts for review cases are provisional.</p><button class="primary">Back to claim</button>`,
      async () => {},
    );
  $("network").value = j.network == null ? "" : String(j.network);
  $("network").onchange = async (e) => {
    const key = current;
    for (const id of ["network", "accept", "override"])
      if ($(id)) $(id).disabled = true;
    try {
      await save({ network: e.target.value === "true" });
    } catch (err) {
      if (key === current) render();
      toast(err.message);
    }
  };
  if (!closed) {
    $("override").onclick = () => action(true);
    $("accept").onclick = () => action(false);
  }
  if ($("sync"))
    $("sync").onclick = async (e) => {
      let k = current;
      e.target.disabled = true;
      e.target.textContent = "Reconciling…";
      try {
        cache[k] = await api(casepath() + "/sync", {});
        if (current === k) tab = 2;
      } finally {
        if (current === k) render();
      }
    };
  content();
  source();
}
async function content() {
  let j = cache[current],
    a = j.analysis,
    r = a.result,
    b = $("body"),
    c = j.claim;
  if (tab === 0)
    b.innerHTML = `${j.final ? `<p class="breakdown">Original recommendation · ${money(r.payable_amount)}. Recorded · ${money(j.final.amount)}. The table shows the original calculation.</p>` : ""}<p class="breakdown">${esc(a.reason)}</p><table><thead><tr><th>Bill item ↗</th><th>Billed</th><th>Allowed</th><th>Payable</th></tr></thead><tbody>${a.lines.map((l) => `<tr data-page="${c.sources.total_billed}"><td>${esc(l.label)}<small>${esc(l.reason)}</small></td><td>${money(l.billed)}</td><td>${money(l.allowed)}</td><td>${money(l.paid)}</td></tr>`).join("")}</tbody></table><div class="note"><div class="row">Allowed after line deductions <b>${money(a.base)}</b></div><div class="row">After plan limits <b>${money(a.limited)}</b></div><div class="row">Co-pay (${a.share}%)<b>−${money(a.limited - r.payable_amount)}</b></div></div><small>Final shares are allocated proportionally across lines. ${c.copies ? c.copies + " repeat bill page(s) ignored." : ""}</small>`;
  if (tab === 1) {
    b.innerHTML = "<small>Retrieving policy wording…</small>";
    let notes = await api(casepath() + "/policy");
    if (tab !== 1 || cache[current] !== j) return;
    b.innerHTML =
      `<p class="breakdown">${esc(j.policy.Plan)} · ${money(j.policy.SumInsured)} insured · Since ${date(j.policy.FirstPolicyStartDate)}</p><small>Reviewed local model notes and source wording. The 2027 amendment takes precedence where applicable.</small>` +
      Object.entries(notes)
        .map(
          ([ref, v]) =>
            `<div class="note"><b>${ref === "M7" ? "2027 amendment" : "Clause " + ref + " · p. 1"}</b><p>${esc(v.note)}</p><blockquote>${esc(v.quote)}</blockquote></div>`,
        )
        .join("");
  }
  if (tab === 2)
    b.innerHTML =
      `<small>${j.mode == "sample" ? "Simulated case" : "Processing · " + j.seconds + "s"} · ${esc(j.ref)}</small>` +
      j.audit
        .map(
          (e) =>
            `<div class="note"><small>${new Date(e.at * 1000).toLocaleString("en-IN")}</small><p>${esc(e.message)}</p></div>`,
        )
        .join("");
}
function source() {
  let pages = cache[current].pages,
    p = pages[page];
  $("source").innerHTML =
    `<div class="row"><h2>Source documents</h2><button class="link mobile" id="hide">Close ×</button><button class="link" id="zoom">Zoom ＋</button></div><select id="docs" aria-label="Source page">${pages.map((pg, i) => `<option value="${i}">${i + 1} / ${pages.length} &nbsp; · &nbsp; ${{ id: "Member ID", bill: "Final bill", discharge: "Discharge summary", prescription: "Prescription", other: "Other" }[pg.type]} ${pg.file ? " · File " + pg.file + " p." + pg.page : ""}</option>`).join("")}</select>
 <div class="page" id="paper">${p.scan ? `<img alt="Scanned source page" src="/api/${casepath()}/pages/${page}">` : p.image ? `<img alt="Scanned source page" src="data:image/jpeg;base64,${p.image}">` : `<div class="paper"><h2>${esc(p.text.split("\n")[0])}</h2><hr><pre>${esc(p.text.split("\n").slice(1).join("\n"))}</pre><footer>Training document · ${page + 1}</footer></div>`}</div>
 ${p.scan || p.image ? `<details><summary>OCR transcript</summary>${p.scan ? `<a class="link" href="/api/${casepath()}/files/${p.file}" download>Download original file</a>` : ""}<div class="answer">${esc(p.text)}</div>${cache[current].local_vision ? '<button id="read">Read handwriting · Hindi / English</button><div class="answer" id="hand"></div>' : ""}</details>` : ""}
 <div class="evidence"><h3>Ask about this claim</h3><form id="ask"><input required minlength="2" maxlength="220" placeholder="Why was room rent reduced?" aria-label="Claim question"><button>Ask</button></form><div class="answer" id="answer"></div></div>`;
  $("docs").value = page;
  $("docs").onchange = (e) => {
    page = +e.target.value;
    source();
  };
  $("hide").onclick = () => $("source").classList.remove("open");
  $("zoom").onclick = (e) =>
    (e.target.textContent = $("paper").classList.toggle("zoom")
      ? "Fit page"
      : "Zoom ＋");
  if ($("read"))
    $("read").onclick = async (e) => {
      let el = $("hand");
      el.textContent = "Reading locally…";
      try {
        let x = await api(casepath() + "/transcribe/" + page, {});
        el.textContent =
          "Unverified transcript · excluded from calculations\n" + x.text;
      } catch {
        el.textContent = "Local vision model unavailable.";
      }
    };
  $("ask").onsubmit = async (e) => {
    e.preventDefault();
    let out = $("answer");
    out.textContent = "Checking sources…";
    let x = await api(casepath() + "/ask", { question: e.target[0].value });
    out.textContent = x.method + "\n" + x.answer;
    out.scrollIntoView({ block: "nearest" });
  };
}
$("work").onclick = (e) => {
  let el = e.target.closest("[data-page],[data-tab]");
  if (!el) return;
  if (el.dataset.tab !== undefined) {
    tab = +el.dataset.tab;
    document
      .querySelectorAll("nav button")
      .forEach((b) => b.classList.toggle("active", b === el));
    content();
  } else {
    page = +el.dataset.page;
    source();
    $("source").classList.add("open");
    $("source").scrollTop = 0;
    $("paper").animate(
      [{ outline: "2px solid #0e927d" }, { outline: "2px solid transparent" }],
      800,
    );
  }
};

function modal(title, html, submit) {
  let m = $("modal");
  m.innerHTML = `<div class="row"><h2>${title}</h2><button class="icon" aria-label="Close">✕</button></div><form>${html}<div role="alert" class="muted"></div></form>`;
  m.querySelector(".icon").onclick = () => m.close();
  m.querySelector("form").onsubmit = async (e) => {
    e.preventDefault();
    let form = e.target;
    form.querySelector("button").disabled = true;
    try {
      await submit(new FormData(form));
      m.close();
    } catch (err) {
      form.querySelector("[role=alert]").textContent = err.message;
    } finally {
      form.querySelector("button").disabled = false;
    }
  };
  m.showModal();
}
function remember() {
  localStorage.setItem("cw-keys", JSON.stringify(keys));
}
async function save(body) {
  let k = current,
    { key, job } = await api(casepath(), body);
  keys[keys.indexOf(k)] = key;
  cache[key] = job;
  remember();
  if (current === k) {
    current = key;
    if (job.closed) tab = 2;
    render();
  }
}
function action(edit) {
  let j = cache[current],
    r = j.analysis.result;
  if (j.network === null && j.analysis.version === "2027.1")
    return toast("Set the hospital network before recording a decision.");
  modal(
    edit ? "Override recommendation" : "Confirm recommendation",
    `<p>${esc(r.fields.patient_name)} · ${esc(j.ref)}</p>
 <label>Decision<select name="decision" ${edit ? "" : "disabled"}>${["approve", "partial", "query", "reject"].map((k) => `<option ${r.decision === k ? "selected" : ""} value="${k}">${labels[k]}</option>`).join("")}</select></label>
 <label>Amount in INR<input name="amount" type="number" min="0" max="${r.fields.total_billed}" value="${r.payable_amount}" required ${edit ? "" : "readonly"}></label>
 <label>Reason<textarea name="reason" required minlength="4" maxlength="450" rows="3">${edit ? "" : esc(j.analysis.reason)}</textarea></label>
 <small>${j.mode == "sample" ? "This training case stays in the demo." : "You can sync to the SOAP sandbox after saving."}</small><button class="primary">Save decision</button>`,
    (fd) =>
      save({
        decision: fd.get("decision") || r.decision,
        amount: +fd.get("amount"),
        reason: fd.get("reason"),
      }),
  );
  if (edit) {
    const form = $("modal").querySelector("form");
    const choice = form.elements.decision,
      amount = form.elements.amount;
    choice.onchange = () => {
      amount.value =
        choice.value === "reject"
          ? 0
          : choice.value === "approve"
            ? r.fields.total_billed
            : r.payable_amount;
      amount.readOnly = ["reject", "approve"].includes(choice.value);
    };
  }
}
$("new").onclick = () =>
  modal(
    "New claim",
    `<p>Use the synthetic Starr pack only. Do not upload real medical data.</p><label>Policy number<input name="number" placeholder="As printed on member ID" required></label><label>Hospital network<select name="network"><option value="">Read from documents</option><option value="true">In network</option><option value="false">Non-network</option></select></label><label>Claim documents<input name="files" type="file" multiple required accept=".jpg,.jpeg,.png,.pdf"></label><small>Include the final bill and discharge summary. Public demo limit 4 MB combined.</small><button class="primary">Queue claim</button>`,
    async (fd) => {
      if (!fd.get("network")) fd.delete("network");
      startJob(await api("upload", fd));
    },
  );
Promise.allSettled(keys.map(load)).then(() => {
  if (!current) {
    current = keys.find((k) => cache[k]);
    if (current) render();
    else $("work").textContent = "Could not load queue. Please refresh.";
  }
});

function startJob({ key }) {
  keys.unshift(key);
  remember();
  current = key;
  page = tab = 0;
  $("filter").value = $("search").value = "";
  $("work").innerHTML = "<h2>Claim queued…</h2>";
  $("work").scrollTop = 0;
  $("source").innerHTML = "";
  load(key);
}
$("training").onclick = async (e) => {
  let btn = e.target;
  btn.disabled = true;
  btn.textContent = "Queueing…";
  try {
    startJob(await api("training", {}));
  } finally {
    btn.disabled = false;
    btn.textContent = "Run sample";
  }
};
