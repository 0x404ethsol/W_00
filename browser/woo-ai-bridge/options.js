const outputEl = document.getElementById("output");
const taskEl = document.getElementById("task");
const inputEl = document.getElementById("inputText");

function render(value) {
  outputEl.textContent = typeof value === "string" ? value : JSON.stringify(value, null, 2);
}

async function sendMessage(message) {
  const result = await chrome.runtime.sendMessage(message);
  if (!result || result.ok === false) {
    const err = result?.error?.message || "Unknown error";
    throw new Error(err);
  }
  return result;
}

document.getElementById("checkCaps").addEventListener("click", async () => {
  try {
    render("Checking capabilities...");
    const result = await sendMessage({ type: "WOO_GET_CAPABILITIES" });
    render(result);
  } catch (error) {
    render(`Capability check failed: ${error.message}`);
  }
});

document.getElementById("runTask").addEventListener("click", async () => {
  try {
    render("Running task...");
    const result = await sendMessage({
      type: "WOO_RUN_TASK",
      task: taskEl.value,
      payload: {
        text: inputEl.value,
        format: "plain-text",
        tone: "neutral"
      }
    });
    render(result);
  } catch (error) {
    render(`Task failed: ${error.message}`);
  }
});

document.getElementById("checkHealth").addEventListener("click", async () => {
  try {
    render("Loading health...");
    const result = await sendMessage({ type: "WOO_GET_HEALTH" });
    render(result);
  } catch (error) {
    render(`Health lookup failed: ${error.message}`);
  }
});
