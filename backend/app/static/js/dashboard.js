const form = document.querySelector("#scan-form");
const input = document.querySelector("#url-input");
const button = document.querySelector("#scan-button");
const resultBox = document.querySelector("#result");
const signalList = document.querySelector("#signal-list");
const historyBody = document.querySelector("#history-body");

function showResult(result) {
  const label = String(result.label);
  document.querySelector("#result-label").textContent = label.toUpperCase();
  document.querySelector("#result-score").textContent = `${result.risk_score}/100`;
  document.querySelector("#result-message").textContent = result.message;
  document.querySelector("#result-url").textContent = result.url;
  resultBox.className = `result-card ${label.toLowerCase()}`;

  signalList.replaceChildren();
  for (const signal of result.signals || []) {
    const item = document.createElement("li");
    const name = document.createElement("span");
    const value = document.createElement("strong");
    name.textContent = signal.name;
    value.textContent = signal.value;
    value.className = `signal-value ${signal.status}`;
    item.append(name, value);
    signalList.append(item);
  }
  resultBox.classList.remove("hidden");
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, char => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  })[char]);
}

function renderHistory(rows) {
  if (!rows.length) {
    historyBody.innerHTML = '<tr><td class="empty" colspan="4">No scans saved yet.</td></tr>';
    return;
  }
  historyBody.innerHTML = rows.map(row => {
    const label = String(row.label);
    return `<tr><td title="${escapeHtml(row.url)}">${escapeHtml(row.url)}</td>
      <td><span class="badge ${label.toLowerCase()}">${escapeHtml(label)}</span></td>
      <td>${Number(row.risk_score)}/100</td><td>${escapeHtml(row.created_at)}</td></tr>`;
  }).join("");
}

async function loadDashboard() {
  const response = await fetch("/api/dashboard");
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Could not load detection history.");
  document.querySelector("#total-count").textContent = data.summary.total || 0;
  document.querySelector("#phishing-count").textContent = data.summary.phishing || 0;
  document.querySelector("#suspicious-count").textContent = data.summary.suspicious || 0;
  document.querySelector("#safe-count").textContent = data.summary.safe || 0;
  document.querySelector("#history-note").textContent = "";
  renderHistory(data.history);
}

document.querySelectorAll(".tab").forEach(tab => {
  tab.addEventListener("click", () => {
    const selected = tab.dataset.tab;
    document.querySelectorAll(".tab").forEach(item => {
      const active = item === tab;
      item.classList.toggle("active", active);
      item.setAttribute("aria-selected", String(active));
    });
    document.querySelectorAll(".panel").forEach(panel => {
      const active = panel.dataset.panel === selected;
      panel.hidden = !active;
      panel.classList.toggle("active", active);
    });
    if (selected === "history") {
      loadDashboard().catch(error => {
        historyBody.innerHTML = `<tr><td class="empty" colspan="4">${escapeHtml(error.message)}</td></tr>`;
        document.querySelector("#history-note").textContent =
          "Start MySQL and apply backend/database/schema.sql to enable saved history.";
      });
    }
  });
});

form.addEventListener("submit", async event => {
  event.preventDefault();
  button.disabled = true;
  button.textContent = "SCANNING…";
  resultBox.classList.add("hidden");
  try {
    const response = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: input.value })
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Analysis failed.");
    showResult(data);
  } catch (error) {
    resultBox.className = "result-card error";
    document.querySelector("#result-label").textContent = "SCAN UNAVAILABLE";
    document.querySelector("#result-score").textContent = "—";
    document.querySelector("#result-message").textContent = error.message;
    document.querySelector("#result-url").textContent = "";
    signalList.replaceChildren();
    resultBox.classList.remove("hidden");
  } finally {
    button.disabled = false;
    button.textContent = "SCAN URL";
  }
});
