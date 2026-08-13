(function () {
  var KEYS = {
    desktop: "localkeep.theme.desktop",
    title: "localkeep.theme.title",
    window: "localkeep.theme.window",
    canvas: "localkeep.theme.canvas",
  };

  var DEFAULTS = {
    desktop: "#008080",
    title: "#000080",
    window: "#c0c0c0",
    canvas: "#ffffff",
  };

  function setVar(name, value) {
    document.documentElement.style.setProperty(name, value);
  }

  function applyTheme(colors) {
    setVar("--bg-desktop", colors.desktop);
    setVar("--accent-title", colors.title);
    setVar("--bg-window", colors.window);
    setVar("--status-bg", colors.window);
    setVar("--bg-canvas", colors.canvas);

    var map = {
      "color-desktop": colors.desktop,
      "color-title": colors.title,
      "color-window": colors.window,
      "color-canvas": colors.canvas,
    };
    Object.keys(map).forEach(function (id) {
      var el = document.getElementById(id);
      if (el) el.value = map[id];
    });
  }

  function readStored() {
    return {
      desktop: localStorage.getItem(KEYS.desktop) || DEFAULTS.desktop,
      title: localStorage.getItem(KEYS.title) || DEFAULTS.title,
      window: localStorage.getItem(KEYS.window) || DEFAULTS.window,
      canvas: localStorage.getItem(KEYS.canvas) || DEFAULTS.canvas,
    };
  }

  function bindPicker(id, cssVars, storageKey) {
    var el = document.getElementById(id);
    if (!el) return;
    el.addEventListener("input", function () {
      cssVars.forEach(function (name) {
        setVar(name, el.value);
      });
      localStorage.setItem(storageKey, el.value);
    });
  }

  function resetTheme(event) {
    if (event) {
      event.preventDefault();
      event.stopPropagation();
    }
    Object.keys(KEYS).forEach(function (key) {
      localStorage.removeItem(KEYS[key]);
    });
    // Clear any leftover inline overrides, then re-apply defaults.
    [
      "--bg-desktop",
      "--accent-title",
      "--bg-window",
      "--status-bg",
      "--bg-canvas",
    ].forEach(function (name) {
      document.documentElement.style.removeProperty(name);
    });
    applyTheme(DEFAULTS);
  }

  function markActiveTool() {
    var path = window.location.pathname;
    document.querySelectorAll(".tool-btn[data-match]").forEach(function (btn) {
      var match = btn.getAttribute("data-match");
      if (path === match || (match !== "/" && path.indexOf(match) === 0)) {
        btn.classList.add("is-active");
      }
    });
  }

  applyTheme(readStored());
  bindPicker("color-desktop", ["--bg-desktop"], KEYS.desktop);
  bindPicker("color-title", ["--accent-title"], KEYS.title);
  bindPicker("color-window", ["--bg-window", "--status-bg"], KEYS.window);
  bindPicker("color-canvas", ["--bg-canvas"], KEYS.canvas);

  var resetBtn = document.getElementById("theme-reset");
  if (resetBtn) {
    resetBtn.addEventListener("click", resetTheme);
  }

  markActiveTool();
})();
