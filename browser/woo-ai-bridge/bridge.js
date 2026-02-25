/* global Summarizer, Writer, Rewriter, Proofreader, LanguageModel */

function hasApi(name) {
  return typeof globalThis[name] !== "undefined";
}

function hasWebNN() {
  return typeof navigator !== "undefined" && typeof navigator.ml !== "undefined";
}

async function detectCapabilities() {
  const caps = {
    prompt: hasApi("LanguageModel"),
    writer: hasApi("Writer"),
    rewriter: hasApi("Rewriter"),
    proofreader: hasApi("Proofreader"),
    summarizer: hasApi("Summarizer"),
    webnn: hasWebNN()
  };

  const availability = {};
  if (caps.prompt && typeof LanguageModel.availability === "function") {
    availability.prompt = await LanguageModel.availability();
  }
  if (caps.writer && typeof Writer.availability === "function") {
    availability.writer = await Writer.availability();
  }
  if (caps.rewriter && typeof Rewriter.availability === "function") {
    availability.rewriter = await Rewriter.availability();
  }
  if (caps.proofreader && typeof Proofreader.availability === "function") {
    availability.proofreader = await Proofreader.availability();
  }
  if (caps.summarizer && typeof Summarizer.availability === "function") {
    availability.summarizer = await Summarizer.availability();
  }

  return { capabilities: caps, availability };
}

function normalizeText(payload) {
  const value = payload && typeof payload.text === "string" ? payload.text : "";
  return value.trim();
}

async function runPrompt(payload) {
  if (typeof LanguageModel === "undefined" || typeof LanguageModel.create !== "function") {
    throw new Error("Prompt API is not available");
  }
  const text = normalizeText(payload);
  const session = await LanguageModel.create();
  const result = await session.prompt(text);
  return { text: result };
}

async function runWriter(payload) {
  if (typeof Writer === "undefined" || typeof Writer.create !== "function") {
    throw new Error("Writer API is not available");
  }
  const writer = await Writer.create({
    tone: payload?.tone || "neutral",
    format: payload?.format || "plain-text"
  });
  const text = normalizeText(payload);
  const result = await writer.write(text);
  return { text: result };
}

async function runRewriter(payload) {
  if (typeof Rewriter === "undefined" || typeof Rewriter.create !== "function") {
    throw new Error("Rewriter API is not available");
  }
  const rewriter = await Rewriter.create({
    tone: payload?.tone || "neutral",
    format: payload?.format || "plain-text"
  });
  const text = normalizeText(payload);
  const result = await rewriter.rewrite(text);
  return { text: result };
}

async function runProofreader(payload) {
  if (typeof Proofreader === "undefined" || typeof Proofreader.create !== "function") {
    throw new Error("Proofreader API is not available");
  }
  const proofreader = await Proofreader.create();
  const text = normalizeText(payload);
  const result = await proofreader.proofread(text);
  return { text: result };
}

async function runSummarizer(payload) {
  if (typeof Summarizer === "undefined" || typeof Summarizer.create !== "function") {
    throw new Error("Summarizer API is not available");
  }
  const summarizer = await Summarizer.create({
    type: payload?.type || "key-points",
    format: payload?.format || "plain-text"
  });
  const text = normalizeText(payload);
  const result = await summarizer.summarize(text);
  return { text: result };
}

async function executeTask(task, payload) {
  if (task === "prompt") {
    return runPrompt(payload);
  }
  if (task === "writer") {
    return runWriter(payload);
  }
  if (task === "rewriter") {
    return runRewriter(payload);
  }
  if (task === "proofreader") {
    return runProofreader(payload);
  }
  if (task === "summarizer") {
    return runSummarizer(payload);
  }
  throw new Error(`Unsupported task: ${task}`);
}

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  (async () => {
    try {
      if (!message || typeof message !== "object") {
        throw new Error("Invalid bridge request");
      }

      if (message.type === "WOO_GET_CAPABILITIES") {
        const caps = await detectCapabilities();
        sendResponse({ ok: true, ...caps });
        return;
      }

      if (message.type === "WOO_AI_EXECUTE") {
        const caps = await detectCapabilities();
        const result = await executeTask(message.task, message.payload || {});
        sendResponse({
          ok: true,
          source: "chrome_built_in_ai",
          task: message.task,
          capabilities: caps,
          result
        });
        return;
      }

      throw new Error(`Unsupported bridge message: ${message.type}`);
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : String(error);
      sendResponse({ ok: false, error: { code: "task_failed", message: errorMessage } });
    }
  })();

  return true;
});
