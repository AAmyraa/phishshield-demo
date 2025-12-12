// Default settings (used if nothing stored yet)
const defaultSettings = {
  realTimeDetection: true,
  showSafeAlerts: false
};

function loadSettings() {
  chrome.storage.sync.get(defaultSettings, (items) => {
    document.getElementById("realTimeDetection").checked = items.realTimeDetection;
    document.getElementById("showSafeAlerts").checked = items.showSafeAlerts;
  });
}

function saveSettings() {
  const realTimeDetection = document.getElementById("realTimeDetection").checked;
  const showSafeAlerts = document.getElementById("showSafeAlerts").checked;

  chrome.storage.sync.set(
    {
      realTimeDetection,
      showSafeAlerts
    },
    () => {
      const status = document.getElementById("statusMsg");
      status.textContent = "Settings saved successfully.";
      setTimeout(() => {
        status.textContent = "";
      }, 2000);
    }
  );
}

document.addEventListener("DOMContentLoaded", () => {
  loadSettings();
  document.getElementById("saveBtn").addEventListener("click", saveSettings);
});
