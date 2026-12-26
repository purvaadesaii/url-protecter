const state = document.querySelector("#state");
const details = document.querySelector("#details");
const meter = document.querySelector(".meter");
const fill = document.querySelector("#meter-fill");

async function analyzeCurrentTab() {
  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (!tab || !tab.url || !/^https?:\/\//i.test(tab.url)) {
      throw new Error("This tab does not have a supported HTTP or HTTPS URL.");
    }
    const response = await fetch("http://127.0.0.1:5000/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: tab.url })
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "The detector could not analyze this page.");
    state.textContent = `${result.label} · ${result.risk_score}/100`;
    details.textContent = result.message;
    meter.classList.add(result.label.toLowerCase());
    fill.style.width = `${result.risk_score}%`;
  } catch (error) {
    state.textContent = "Unable to check this tab";
    details.textContent = error.message + " Make sure the local Flask app and MySQL are running.";
    fill.style.width = "0";
  }
}

document.querySelector("#dashboard").addEventListener("click", () => {
  chrome.tabs.create({ url: "http://127.0.0.1:5000/" });
});
analyzeCurrentTab();
