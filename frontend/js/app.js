const API = (window.location.port === "5500" || window.location.protocol === "file:")
  ? "http://127.0.0.1:8000/api"
  : "/api";

const els = {
  statusBox: document.getElementById("statusBox"),
  statusDot: document.getElementById("statusDot"),
  statusText: document.getElementById("statusText"),
  fileInput: document.getElementById("fileInput"),
  uploadZone: document.getElementById("uploadZone"),
  docList: document.getElementById("docList"),
  chat: document.getElementById("chat"),
  composer: document.getElementById("composer"),
  input: document.getElementById("input"),
  sendBtn: document.getElementById("sendBtn"),
  citations: document.getElementById("citations"),
  citeBody: document.getElementById("citeBody"),
  graphMini: document.getElementById("graphMini"),
  refreshGraph: document.getElementById("refreshGraph"),
};

let history = [];

function setStatus(ok, text) {
  els.statusBox.classList.toggle("ok", !!ok);
  els.statusBox.classList.toggle("bad", !ok);
  els.statusText.textContent = text;
}

async function api(path, opts = {}) {
  const res = await fetch(`${API}${path}`, opts);
  if (!res.ok) {
    let msg = res.statusText;
    try {
      const j = await res.json();
      msg = j.detail || JSON.stringify(j);
    } catch (_) {}
    throw new Error(msg);
  }
  return res.json();
}

async function refreshHealth() {
  try {
    const h = await api("/health");
    if (h.ollama) {
      setStatus(true, `Ollama ready · ${h.models?.chat || "model"}`);
    } else {
      setStatus(false, "API up · Ollama offline (chat still returns passages)");
    }
  } catch (e) {
    setStatus(false, "Backend offline — start FastAPI");
  }
}

async function refreshDocs() {
  try {
    const docs = await api("/documents");
    els.docList.innerHTML = "";
    if (!docs.length) {
      els.docList.innerHTML = '<li class="muted">No documents yet</li>';
      return;
    }
    for (const d of docs) {
      const li = document.createElement("li");
      li.innerHTML = `<span title="${d.filename}">${d.filename}<br><small>${d.chunks} chunks</small></span>`;
      const btn = document.createElement("button");
      btn.type = "button";
      btn.textContent = "×";
      btn.title = "Delete";
      btn.onclick = async () => {
        if (!confirm(`Delete ${d.filename}?`)) return;
        await api(`/documents/${d.id}`, { method: "DELETE" });
        refreshDocs();
        refreshGraph();
      };
      li.appendChild(btn);
      els.docList.appendChild(li);
    }
  } catch (e) {
    console.error(e);
  }
}

async function refreshGraph() {
  try {
    const g = await api("/graph?limit=40");
    if (!g.nodes?.length) {
      els.graphMini.textContent = "No data yet";
      return;
    }
    const byType = {};
    for (const n of g.nodes) {
      byType[n.type] = (byType[n.type] || 0) + 1;
    }
    els.graphMini.innerHTML =
      Object.entries(byType).map(([t, c]) => `<div><strong>${t}</strong>: ${c}</div>`).join("") +
      `<div style="margin-top:6px">${g.edges?.length || 0} edges</div>`;
  } catch (e) {
    els.graphMini.textContent = "Graph unavailable";
  }
}

function addMessage(role, content) {
  const div = document.createElement("div");
  div.className = `msg ${role}`;
  div.innerHTML = `<div class="role">${role === "user" ? "You" : "Assistant"}</div>`;
  const body = document.createElement("div");
  body.textContent = content;
  div.appendChild(body);
  els.chat.appendChild(div);
  els.chat.scrollTop = els.chat.scrollHeight;
}

function showCitations(cites) {
  if (!cites?.length) {
    els.citations.hidden = true;
    return;
  }
  els.citations.hidden = false;
  els.citeBody.innerHTML = cites
    .map(
      (c, i) =>
        `<div class="cite"><strong>[${i + 1}] ${c.filename}</strong> (score ${c.score.toFixed(1)})<br>${escapeHtml(
          c.text.slice(0, 280)
        )}…</div>`
    )
    .join("");
}

function escapeHtml(s) {
  return s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

els.composer.addEventListener("submit", async (e) => {
  e.preventDefault();
  const message = els.input.value.trim();
  if (!message) return;
  els.input.value = "";
  addMessage("user", message);
  history.push({ role: "user", content: message });
  els.sendBtn.disabled = true;
  try {
    const res = await api("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message, history, top_k: 5 }),
    });
    addMessage("assistant", res.answer);
    history.push({ role: "assistant", content: res.answer });
    showCitations(res.citations || []);
  } catch (err) {
    addMessage("assistant", `Error: ${err.message}`);
  } finally {
    els.sendBtn.disabled = false;
  }
});

els.input.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    els.composer.requestSubmit();
  }
});

async function uploadFile(file) {
  const fd = new FormData();
  fd.append("file", file);
  els.uploadZone.querySelector("span").textContent = "Uploading…";
  try {
    await api("/documents/upload", { method: "POST", body: fd });
    await refreshDocs();
    await refreshGraph();
  } catch (e) {
    alert("Upload failed: " + e.message);
  } finally {
    els.uploadZone.querySelector("span").textContent = "Drop file or click to upload";
  }
}

els.fileInput.addEventListener("change", () => {
  if (els.fileInput.files[0]) uploadFile(els.fileInput.files[0]);
});

["dragenter", "dragover"].forEach((ev) => {
  els.uploadZone.addEventListener(ev, (e) => {
    e.preventDefault();
    els.uploadZone.classList.add("drag");
  });
});
["dragleave", "drop"].forEach((ev) => {
  els.uploadZone.addEventListener(ev, (e) => {
    e.preventDefault();
    els.uploadZone.classList.remove("drag");
  });
});
els.uploadZone.addEventListener("drop", (e) => {
  const f = e.dataTransfer.files[0];
  if (f) uploadFile(f);
});

els.refreshGraph.addEventListener("click", refreshGraph);

refreshHealth();
refreshDocs();
refreshGraph();
setInterval(refreshHealth, 15000);
