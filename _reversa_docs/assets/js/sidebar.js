/* Reversa Docs - Sidebar com persistencia localStorage em [data-param] */
(function (global) {
  function initSidebar(pageKey, onChange) {
    var storageKey = "reversa_docs_params_" + pageKey;
    var controls = Array.prototype.slice.call(document.querySelectorAll("[data-param]"));
    var defaults = {};

    controls.forEach(function (el) {
      var key = el.getAttribute("data-param");
      defaults[key] = el.type === "checkbox" ? el.checked : el.value;
    });

    function loadSaved() {
      try {
        var raw = global.localStorage.getItem(storageKey);
        return raw ? JSON.parse(raw) : {};
      } catch (_err) {
        return {};
      }
    }

    function saveState(state) {
      try {
        global.localStorage.setItem(storageKey, JSON.stringify(state));
      } catch (_err) {
        // Ignora indisponibilidade de localStorage
      }
    }

    function readState() {
      var state = {};
      controls.forEach(function (el) {
        var key = el.getAttribute("data-param");
        if (el.type === "checkbox") {
          state[key] = el.checked;
        } else if (el.type === "range" || el.type === "number") {
          state[key] = parseFloat(el.value);
        } else {
          state[key] = el.value;
        }
        var out = document.querySelector('[data-output="' + key + '"]');
        if (out) {
          out.textContent = el.value;
        }
      });
      return state;
    }

    var saved = loadSaved();
    controls.forEach(function (el) {
      var key = el.getAttribute("data-param");
      if (Object.prototype.hasOwnProperty.call(saved, key)) {
        if (el.type === "checkbox") {
          el.checked = Boolean(saved[key]);
        } else {
          el.value = String(saved[key]);
        }
      }
    });

    function notify() {
      var state = readState();
      saveState(state);
      if (typeof onChange === "function") {
        onChange(state);
      }
      document.dispatchEvent(new CustomEvent("rv:param-change", { detail: state }));
    }

    controls.forEach(function (el) {
      el.addEventListener("input", notify);
      el.addEventListener("change", notify);
    });

    var resetBtn = document.getElementById("rv-reset-params");
    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        controls.forEach(function (el) {
          var key = el.getAttribute("data-param");
          if (el.type === "checkbox") {
            el.checked = Boolean(defaults[key]);
          } else {
            el.value = String(defaults[key]);
          }
        });
        notify();
      });
    }

    var initial = readState();
    return initial;
  }

  global.RVSidebar = { init: initSidebar };
})(window);
