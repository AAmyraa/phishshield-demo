// ========= DEBUG LOG =========
console.log("[CS] content.js loaded on", window.location.href);

// -------- ALERT DIALOG (existing behaviour) --------

// Listen for messages from background.js
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  console.log("[CS] onMessage", request);

  if (request.action === "showAlert") {
    const isPhishing =
      request.isPhishing === true || /phishing/i.test(request.message || "");
    console.log("[CS] showPhishShieldDialog with isPhishing =", isPhishing);

    showPhishShieldDialog(isPhishing, request.message || "");
  }
});

function showPhishShieldDialog(isPhishing, message) {
  console.log(
    "[CS] showPhishShieldDialog called, phishing?",
    isPhishing,
    "message:",
    message
  );

  // Prevent duplicate overlays
  if (document.querySelector(".phishshield-overlay")) return;

  const overlay = document.createElement("div");
  overlay.className = "phishshield-overlay";

  const title = isPhishing ? "Phishing Detected" : "This Website Seems Safe";
  const subtitle = isPhishing
    ? "This website may be dangerous."
    : "No suspicious patterns were detected.";
  const bodyText = isPhishing
    ? "Our detection engine found patterns that may indicate a phishing attempt. Your personal information could be at risk."
    : "You can continue browsing, but always double-check the URL before entering sensitive information.";

  overlay.innerHTML = `
    <div class="phishshield-dialog">
      <div class="phishshield-title-row">
        <div class="phishshield-icon">${isPhishing ? "!" : "✓"}</div>
        <div>
          <div class="phishshield-title">${title}</div>
          <div class="phishshield-subtitle">${subtitle}</div>
        </div>
      </div>

      <div class="phishshield-body">
        ${bodyText}
      </div>

      <div class="phishshield-actions">
        ${
          isPhishing
            ? `
          <button class="phishshield-btn-primary" id="phishshield-go-back">
            ← Go Back to Safety
          </button>
          <button class="phishshield-btn-secondary" id="phishshield-proceed">
            Proceed Anyway (Not Recommended)
          </button>
        `
            : `
          <button class="phishshield-btn-primary" id="phishshield-ok-safe">
            OK, Continue Browsing
          </button>
        `
        }
      </div>

      <div class="phishshield-footer-row">
        <label class="phishshield-toggle-label">
          <div class="phishshield-toggle" id="phishshield-toggle-fp">
            <div class="phishshield-toggle-knob"></div>
          </div>
          <span>Report False Positive</span>
        </label>
      </div>

      <div class="phishshield-small">
        ${
          isPhishing
            ? "If you are not sure, it is safer to go back and avoid entering passwords or personal data."
            : "This is an automated assessment. Always stay alert to suspicious links."
        }
      </div>
    </div>
  `;

  document.body.appendChild(overlay);
  console.log("[CS] overlay appended");

  // --- Toggle + report function (message to background.js) ---

  const toggle = document.getElementById("phishshield-toggle-fp");
  toggle.addEventListener("click", () => {
    toggle.classList.toggle("on");
    console.log(
      "[CS] Report False Positive toggle:",
      toggle.classList.contains("on")
    );
  });

  // Instead of calling fetch here, we send a message to background.js
  function sendFalsePositiveReport() {
    if (!toggle.classList.contains("on")) return; // user didn't enable the toggle

    console.log("[CS] Sending false-positive report message to BG");

    chrome.runtime.sendMessage({
      action: "reportFalsePositive",
      url: window.location.href,
      modelResult: isPhishing ? "phishing" : "safe",
      userMarked: "false_positive"
    });
  }

  // --- Button handlers call sendFalsePositiveReport() ---

  if (isPhishing) {
    document
      .getElementById("phishshield-go-back")
      .addEventListener("click", () => {
        console.log("[CS] Go Back clicked");
        sendFalsePositiveReport();
        overlay.remove();
        window.history.back();
      });

    document
      .getElementById("phishshield-proceed")
      .addEventListener("click", () => {
        console.log("[CS] Proceed clicked");
        sendFalsePositiveReport();
        overlay.remove();
      });
  } else {
    document
      .getElementById("phishshield-ok-safe")
      .addEventListener("click", () => {
        console.log("[CS] OK safe clicked");
        sendFalsePositiveReport();
        overlay.remove();
      });
  }
}

// -------- SETTINGS PANEL (new behaviour) --------

const defaultSettings = {
  realTimeDetection: true,
  showSafeAlerts: false
};

function createSettingsButton() {
  if (document.querySelector(".phishshield-settings-fab")) return;

  const fab = document.createElement("div");
  fab.className = "phishshield-settings-fab";
  fab.title = "PhishShield settings";
  fab.textContent = "⚙";

  fab.addEventListener("click", () => {
    openSettingsPanel();
  });

  document.body.appendChild(fab);
}

function openSettingsPanel() {
  if (document.querySelector(".phishshield-settings-panel-overlay")) return;

  const overlay = document.createElement("div");
  overlay.className = "phishshield-settings-panel-overlay";

  overlay.innerHTML = `
    <div class="phishshield-settings-panel">
      <div class="phishshield-settings-header">
        <div>
          <div class="phishshield-settings-title">PhishShield Settings</div>
          <div class="phishshield-settings-subtitle">
            Adjust detection behaviour for this browser.
          </div>
        </div>
        <button class="phishshield-settings-close" id="phishshield-settings-close">✕</button>
      </div>

      <div class="phishshield-settings-row">
        <span>Real-time detection</span>
        <label class="phishshield-switch">
          <input type="checkbox" id="phishshield-realTimeDetection">
          <span class="phishshield-slider"></span>
        </label>
      </div>
      <p class="phishshield-settings-hint">
        When enabled, every website you visit is scanned automatically.
      </p>

      <div class="phishshield-settings-row">
        <span>Show alerts on safe pages</span>
        <label class="phishshield-switch">
          <input type="checkbox" id="phishshield-showSafeAlerts">
          <span class="phishshield-slider"></span>
        </label>
      </div>
      <p class="phishshield-settings-hint">
        If enabled, a confirmation message is also shown when a site appears safe.
      </p>

      <button class="phishshield-settings-scan-btn" id="phishshield-scan-btn">
        Scan This Page Now
      </button>

      <div class="phishshield-settings-status" id="phishshield-settings-status"></div>
    </div>
  `;

  document.body.appendChild(overlay);

  // Load settings into toggles
  chrome.storage.sync.get(defaultSettings, (items) => {
    document.getElementById("phishshield-realTimeDetection").checked =
      items.realTimeDetection;
    document.getElementById("phishshield-showSafeAlerts").checked =
      items.showSafeAlerts;
  });

  // Close button
  document
    .getElementById("phishshield-settings-close")
    .addEventListener("click", () => overlay.remove());

  // Save on change
  const saveHandler = () => {
    const realTimeDetection = document.getElementById(
      "phishshield-realTimeDetection"
    ).checked;
    const showSafeAlerts = document.getElementById(
      "phishshield-showSafeAlerts"
    ).checked;

    chrome.storage.sync.set({ realTimeDetection, showSafeAlerts }, () => {
      const statusEl = document.getElementById("phishshield-settings-status");
      statusEl.textContent = "Settings saved.";
      setTimeout(() => {
        statusEl.textContent = "";
      }, 1500);
    });
  };

  document
    .getElementById("phishshield-realTimeDetection")
    .addEventListener("change", saveHandler);
  document
    .getElementById("phishshield-showSafeAlerts")
    .addEventListener("change", saveHandler);

  // Manual scan button
  document
    .getElementById("phishshield-scan-btn")
    .addEventListener("click", () => {
      const statusEl = document.getElementById("phishshield-settings-status");
      statusEl.textContent = "Scanning current page...";

      chrome.runtime.sendMessage(
        {
          action: "manualScan",
          url: window.location.href
        },
        (response) => {
          if (!response) return;
          statusEl.textContent = "Scan result: " + (response.status || "Done");
        }
      );
    });
}

// Create settings button when page is ready
if (
  document.readyState === "complete" ||
  document.readyState === "interactive"
) {
  createSettingsButton();
} else {
  window.addEventListener("DOMContentLoaded", createSettingsButton);
}
