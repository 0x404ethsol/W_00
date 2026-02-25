function toCanvasPoint(canvas, event) {
  const rect = canvas.getBoundingClientRect();
  const scaleX = canvas.width / rect.width;
  const scaleY = canvas.height / rect.height;
  return {
    x: (event.clientX - rect.left) * scaleX,
    y: (event.clientY - rect.top) * scaleY,
  };
}

function normalizeRect(a, b) {
  return {
    x1: Math.min(a.x, b.x),
    y1: Math.min(a.y, b.y),
    x2: Math.max(a.x, b.x),
    y2: Math.max(a.y, b.y),
  };
}

export function createInputController({
  canvas,
  simulation,
  onSelectionChanged,
  onQuickAction,
  onAbilityHotkey,
  onGeneralUnitHotkey,
}) {
  let dragStart = null;
  let dragCurrent = null;
  let dragActive = false;

  function emitSelectionChanged() {
    if (typeof onSelectionChanged === "function") {
      onSelectionChanged(simulation.getSelectedUnits());
    }
  }

  function emitQuickAction(action) {
    if (typeof onQuickAction === "function") {
      onQuickAction(action);
    }
  }

  function handleMouseDown(event) {
    if (event.button === 0) {
      const point = toCanvasPoint(canvas, event);
      dragStart = point;
      dragCurrent = point;
      dragActive = true;
      return;
    }

    if (event.button === 2) {
      event.preventDefault();
      const point = toCanvasPoint(canvas, event);
      const result = simulation.issueContextOrder(point.x, point.y, event.shiftKey);
      emitQuickAction(result?.type || null);
      emitSelectionChanged();
    }
  }

  function handleMouseMove(event) {
    if (!dragActive || !dragStart) return;
    dragCurrent = toCanvasPoint(canvas, event);
  }

  function handleMouseUp(event) {
    if (event.button !== 0 || !dragActive || !dragStart) return;

    const point = toCanvasPoint(canvas, event);
    const dragDistance = Math.hypot(point.x - dragStart.x, point.y - dragStart.y);

    if (dragDistance < 8) {
      simulation.selectAt(point.x, point.y, event.shiftKey);
    } else {
      const rect = normalizeRect(dragStart, point);
      simulation.selectInRectangle(rect, event.shiftKey);
    }

    dragStart = null;
    dragCurrent = null;
    dragActive = false;
    emitSelectionChanged();
  }

  function handleContextMenu(event) {
    event.preventDefault();
  }

  function handleKeyDown(event) {
    const key = event.key.toLowerCase();

    if (["w", "r", "t", "l", "u", "q", "e", "z", "x", "c", "v"].includes(key)) {
      event.preventDefault();
    }

    if (key === "w") {
      simulation.queueProductionForPlayer("worker");
      emitQuickAction("produce");
      return;
    }

    if (key === "r") {
      simulation.queueProductionForPlayer("rifle");
      emitQuickAction("produce");
      return;
    }

    if (key === "t") {
      simulation.queueProductionForPlayer("tank");
      emitQuickAction("produce");
      return;
    }

    if (key === "l") {
      simulation.requestLoanForPlayer();
      emitQuickAction("loan");
      return;
    }

    if (key === "u") {
      simulation.triggerPlayerSynergy();
      emitQuickAction("synergy");
      return;
    }

    if (key === "q" || key === "e") {
      if (typeof onAbilityHotkey === "function") {
        onAbilityHotkey(key === "q" ? "activeA" : "activeB");
      }
      emitQuickAction("power_arm");
      return;
    }

    if (["z", "x", "c", "v"].includes(key)) {
      if (typeof onGeneralUnitHotkey === "function") {
        const slot = { z: 0, x: 1, c: 2, v: 3 }[key];
        onGeneralUnitHotkey(slot);
      }
      emitQuickAction("produce_general");
      return;
    }

    if (/^[0-9]$/.test(key)) {
      const slot = Number(key);
      if (event.ctrlKey || event.metaKey) {
        event.preventDefault();
        simulation.saveControlGroup(slot);
      } else {
        event.preventDefault();
        simulation.recallControlGroup(slot);
        emitSelectionChanged();
      }
    }
  }

  canvas.addEventListener("mousedown", handleMouseDown);
  window.addEventListener("mousemove", handleMouseMove);
  window.addEventListener("mouseup", handleMouseUp);
  canvas.addEventListener("contextmenu", handleContextMenu);
  window.addEventListener("keydown", handleKeyDown);

  return {
    destroy() {
      canvas.removeEventListener("mousedown", handleMouseDown);
      window.removeEventListener("mousemove", handleMouseMove);
      window.removeEventListener("mouseup", handleMouseUp);
      canvas.removeEventListener("contextmenu", handleContextMenu);
      window.removeEventListener("keydown", handleKeyDown);
    },
    getSelectionRect() {
      if (!dragStart || !dragCurrent) return null;
      return normalizeRect(dragStart, dragCurrent);
    },
  };
}
