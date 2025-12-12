// Default settings (used if nothing stored yet)
const defaultSettings = {
  realTimeDetection: true,
  showSafeAlerts: false
};

function loadSettingsIntoPopup() {
  chrome.storage.sync.get(defaultSettings, (items) => {
    document.getElementById("realTimeDetection").checked = items.realTimeDetection;
    document.getElementById("showSafeAlerts").checked = items.showSafeAlerts;
  });
}

function saveSettingsFromPopup() {
  const realTimeDetection = document.getElementById("realTimeDetection").checked;
  const showSafeAlerts = document.getElementById("showSafeAlerts").checked;

  chrome.storage.sync.set(
    {
      realTimeDetection,
      showSafeAlerts
    },
    () => {
      const status = document.getElementById("popup-settings-status");
      status.textContent = "Settings saved.";
      setTimeout(() => {
        status.textContent = "";
      }, 1500);
    }
  );
}

// When popup opens
document.addEventListener("DOMContentLoaded", () => {
  const statusLabel = document.getElementById("popup-status-label");
  const lastUrlEl = document.getElementById("popup-last-url");
  const scanBtn = document.getElementById("scanBtn");

  // Load settings into toggles
  loadSettingsIntoPopup();

  // Show current tab URL
  chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
    const tab = tabs[0];
    if (!tab) return;
    lastUrlEl.textContent = "Current page: " + tab.url;
  });

  // Manual scan button
  scanBtn.addEventListener("click", () => {
    statusLabel.textContent = "Status: Scanning...";

    chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
      const tab = tabs[0];
      if (!tab) return;

      chrome.runtime.sendMessage(
        { action: "manualScan", tabId: tab.id, url: tab.url },
        (response) => {
          if (!response) return;
          statusLabel.textContent = "Status: " + (response.status || "Done");
        }
      );
    });
  });

  // Save settings whenever toggles change
  document
    .getElementById("realTimeDetection")
    .addEventListener("change", saveSettingsFromPopup);

  document
    .getElementById("showSafeAlerts")
    .addEventListener("change", saveSettingsFromPopup);
});
