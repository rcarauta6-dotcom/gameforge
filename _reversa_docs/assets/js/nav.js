/* Reversa Docs - Navegacao compartilhada (100% offline / file://) */
(function () {
  function highlightActiveLink() {
    var pageId = document.body ? document.body.getAttribute("data-page-id") : "";
    var links = document.querySelectorAll(".rv-nav a");
    var path = window.location.pathname || "";
    links.forEach(function (link) {
      var target = link.getAttribute("data-page") || "";
      var href = link.getAttribute("href") || "";
      var isMatch = (pageId && target && pageId === target) ||
        (pageId && pageId.indexOf("feature-") === 0 && target === "index") ||
        (!target && href && path.endsWith(href.replace(/^\.\.\//, "")));
      if (isMatch) {
        link.classList.add("active");
        link.setAttribute("aria-current", "page");
      } else {
        link.classList.remove("active");
        link.removeAttribute("aria-current");
      }
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", highlightActiveLink);
  } else {
    highlightActiveLink();
  }
})();
