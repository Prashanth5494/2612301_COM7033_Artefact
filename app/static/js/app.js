/* PRASHANTH NENAVATH
   STUDENT ID-2612301 */
/* Small progressive enhancements. The site works fully without JavaScript;
   this file only adds a mobile menu toggle and live character counters.
   It is loaded as an external file so the CSP can forbid inline scripts. */
(function () {
  "use strict";

  document.addEventListener("DOMContentLoaded", function () {
    // Mobile navigation toggle with the correct aria-expanded state.
    var toggle = document.querySelector(".nav-toggle");
    var nav = document.getElementById("primary-nav");
    if (toggle && nav) {
      toggle.addEventListener("click", function () {
        var open = nav.classList.toggle("open");
        toggle.setAttribute("aria-expanded", open ? "true" : "false");
      });
    }

    // Character counters for text areas that have a maxlength.
    // textContent is used (never innerHTML), so nothing typed is treated as HTML.
    var areas = document.querySelectorAll("textarea[maxlength]");
    Array.prototype.forEach.call(areas, function (area) {
      var max = parseInt(area.getAttribute("maxlength"), 10);
      var counter = document.createElement("span");
      counter.className = "char-count";
      counter.setAttribute("aria-live", "polite");
      area.insertAdjacentElement("afterend", counter);
      var update = function () {
        counter.textContent = area.value.length + " of " + max + " characters";
      };
      area.addEventListener("input", update);
      update();
    });
  });
})();
