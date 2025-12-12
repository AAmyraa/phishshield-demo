// Helper: call the Flask API and then notify the tab
function scanUrlWithBackend(tabId, url, sendResponse) {
  if (!url || !(url.startsWith("http://") || url.startsWith("https://"))) {
    if (sendResponse) sendResponse({ status: "Skipped (unsupported URL)" });
    return;
  }

  console.log("[BG] scanUrlWithBackend for", url);

  fetch("http://127.0.0.1:5000/predict", {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({ url: url })
  })
    .then((response) => {
      console.log("[BG] /predict status:", response.status);
      if (!response.ok) {
        throw new Error("Network response was not ok");
      }
      return response.json();
    })
    .then((data) => {
      console.log("[BG] /predict result for", url, "=>", data);

      const isPhishing = data.result === "phishing";

      // ✅ ALWAYS show popup (safe or phishing)
      chrome.tabs.sendMessage(
        tabId,
        {
          action: "showAlert",
          isPhishing: isPhishing,
          message: isPhishing
            ? "⚠️ Warning: This website may be a phishing site!"
            : "✅ This website is safe."
        },
        () => {
          if (chrome.runtime.lastError) {
            console.log(
              "[BG] No content script in this tab:",
              chrome.runtime.lastError.message
            );
          } else {
            console.log("[BG] Message sent to tab", tabId);
          }
        }
      );

      if (sendResponse) {
        sendResponse({
          status: isPhishing ? "Phishing detected" : "Safe"
        });
      }
    })
    .catch((error) => {
      console.error("[BG] Error calling backend:", error);
      if (sendResponse) {
        sendResponse({ status: "Error contacting backend" });
      }
    });
}

// Helper: send false-positive report data to Flask backend
function sendReportToBackend(url, modelResult, userMarked, sendResponse) {
  console.log("[BG] sendReportToBackend", url, modelResult, userMarked);

  fetch("http://127.0.0.1:5000/report", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      url: url,
      model_result: modelResult,
      user_marked: userMarked
    })
  })
    .then((response) => {
      console.log("[BG] /report status:", response.status);
      return response.json();
    })
    .then((data) => {
      console.log("[BG] Report stored:", data);
      if (sendResponse) {
        sendResponse({ status: "ok" });
      }
    })
    .catch((error) => {
      console.error("[BG] Report error:", error);
      if (sendResponse) {
        sendResponse({ status: "error", message: error.toString() });
      }
    });
}

// AUTO-SCAN on every completed page load
chrome.tabs.onUpdated.addListener((tabId, changeInfo, tab) => {
  if (
    changeInfo.status === "complete" &&
    tab.url &&
    (tab.url.startsWith("http://") || tab.url.startsWith("https://"))
  ) {
    console.log("[BG] onUpdated complete for", tab.url);
    scanUrlWithBackend(tabId, tab.url);
  }
});

// MANUAL SCAN + REPORT: messages from popup / content script
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  console.log("[BG] onMessage", request);

  if (request.action === "manualScan") {
    const tabId = request.tabId || (sender.tab && sender.tab.id);
    const url = request.url || (sender.tab && sender.tab.url);

    if (!tabId || !url) {
      if (sendResponse) sendResponse({ status: "No tab/url available" });
      return;
    }

    scanUrlWithBackend(tabId, url, sendResponse);
    return true; // keep sendResponse async
  }

  if (request.action === "reportFalsePositive") {
    const url = request.url || (sender.tab && sender.tab.url) || "";
    const modelResult = request.modelResult || "";
    const userMarked = request.userMarked || "false_positive";

    sendReportToBackend(url, modelResult, userMarked, sendResponse);
    return true; // async
  }
});
