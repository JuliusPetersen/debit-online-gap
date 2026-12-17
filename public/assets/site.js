// Hover layer for the charts and the open state of the issuer tiles. The page works without it.
(function () {
  "use strict";

  document.querySelectorAll(".panel").forEach(function (panel) {
    var tip = document.createElement("div");
    tip.className = "tip";
    tip.setAttribute("aria-hidden", "true");
    panel.appendChild(tip);

    function show(target, evt) {
      var text = target.getAttribute("data-tip");
      if (!text) return;
      tip.textContent = text;
      var box = panel.getBoundingClientRect();
      var x = evt.clientX - box.left;
      var y = evt.clientY - box.top;
      x = Math.max(80, Math.min(box.width - 80, x));
      tip.style.left = x + "px";
      tip.style.top = y + "px";
      tip.classList.add("show");

      var svg = target.ownerSVGElement;
      if (target.classList.contains("hit") && svg) {
        var line = svg.querySelector(".crosshair");
        if (line) {
          var cx = target.getAttribute("data-x");
          line.setAttribute("x1", cx);
          line.setAttribute("x2", cx);
          line.classList.add("show");
        }
      }
      if (target.classList.contains("mark") && svg) {
        svg.querySelectorAll(".mark").forEach(function (m) {
          if (m !== target) m.classList.add("dim");
        });
      }
    }

    function hide(svg) {
      tip.classList.remove("show");
      if (!svg) return;
      var line = svg.querySelector(".crosshair");
      if (line) line.classList.remove("show");
      svg.querySelectorAll(".dim").forEach(function (m) { m.classList.remove("dim"); });
    }

    panel.addEventListener("pointermove", function (evt) {
      var target = evt.target.closest ? evt.target.closest("[data-tip]") : null;
      var svg = evt.target.closest ? evt.target.closest("svg") : null;
      hide(svg);
      if (target) show(target, evt);
    });
    panel.addEventListener("pointerleave", function () {
      panel.querySelectorAll("svg.chart").forEach(function (svg) { hide(svg); });
    });
  });

  // An open issuer tile spans the full row so its details stay readable.
  document.querySelectorAll(".issuers details").forEach(function (d) {
    d.addEventListener("toggle", function () {
      d.parentElement.classList.toggle("open", d.open);
    });
  });
})();
