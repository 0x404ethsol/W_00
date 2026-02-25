const STORAGE_HEALTH_KEY = "woo_ai_health";

async function getActiveTabId() {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab || typeof tab.id !== "number") {
    throw new Error("No active tab available");
  }
  return tab.id;
}

async function sendToBridge(message, tabId) {
  const targetTabId = typeof tabId === "number" ? tabId : await getActiveTabId();
  return chrome.tabs.sendMessage(targetTabId, message);
}

async function updateHealth(payload) {
  const now = new Date().toISOString();
  const current = (await chrome.storage.local.get(STORAGE_HEALTH_KEY))[STORAGE_HEALTH_KEY] || [];
  const next = [...current, { ts: now, ...payload }].slice(-100);
  await chrome.storage.local.set({ [STORAGE_HEALTH_KEY]: next });
}

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  (async () => {
    try {
      if (!message || typeof message !== "object") {
        throw new Error("Invalid message");
      }

      if (message.type === "WOO_GET_CAPABILITIES") {
        const result = await sendToBridge({ type: "WOO_GET_CAPABILITIES" }, message.tabId);
        await updateHealth({ event: "capabilities", ok: true, result });
        sendResponse({ ok: true, ...result });
        return;
      }

      if (message.type === "WOO_RUN_TASK") {
        const result = await sendToBridge(
          {
            type: "WOO_AI_EXECUTE",
            task: message.task,
            payload: message.payload || {}
          },
          message.tabId
        );
        await updateHealth({ event: "task", task: message.task, ok: !!result?.ok, error: result?.error || null });
        sendResponse(result);
        return;
      }

      if (message.type === "WOO_GET_HEALTH") {
        const health = (await chrome.storage.local.get(STORAGE_HEALTH_KEY))[STORAGE_HEALTH_KEY] || [];
        sendResponse({ ok: true, health });
        return;
      }

      throw new Error(`Unsupported message type: ${message.type}`);
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : String(error);
      await updateHealth({ event: "error", ok: false, error: errorMessage });
      sendResponse({ ok: false, error: { code: "bridge_error", message: errorMessage } });
    }
  })();

  return true;
});
