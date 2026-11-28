(function () {
  var root = document.getElementById("dgc");
  var cells = JSON.parse(document.getElementById("dgc-cells").textContent);
  var key = "dgc:" + root.getAttribute("data-key");
  var back = root.getAttribute("data-side") === "back";
  var store = window.Persistence && Persistence.isAvailable() ? Persistence : null;
  var grid = document.getElementById("dgc-grid");

  function element(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function normalized(text) {
    return text.toLowerCase().replace(/\s+/g, " ").trim();
  }

  function submit() {
    if (typeof pycmd === "function") pycmd("ans");
    else if (typeof showAnswer === "function") showAnswer();
    else if (document.activeElement) document.activeElement.blur();
  }

  var answers = back ? (store && store.getItem(key)) || {} : {};

  cells.forEach(function (cell, index) {
    var row = element("div", "conj-row");
    row.appendChild(element("span", "conj-person", cell[0]));
    if (back) {
      var given = answers[index] || "";
      var right = cell[1].some(function (form) { return normalized(form) === normalized(given); });
      var result = element("span", "conj-form");
      if (given) {
        result.appendChild(element("span", right ? "right" : "wrong", (right ? "✓ " : "✗ ") + given));
        if (!right) result.appendChild(element("span", "conj-correct", " → " + cell[1].join(" / ")));
      } else {
        result.appendChild(element("span", "conj-correct", cell[1].join(" / ")));
      }
      row.appendChild(result);
    } else {
      var input = element("input", "conj-input");
      input.setAttribute("autocomplete", "off");
      input.setAttribute("autocapitalize", "off");
      input.setAttribute("spellcheck", "false");
      input.addEventListener("input", function () {
        answers[index] = input.value;
        if (store) store.setItem(key, answers);
      });
      input.addEventListener("keydown", function (event) {
        if (event.key !== "Enter") return;
        var next = grid.querySelectorAll("input")[index + 1];
        if (next) next.focus();
        else submit();
      });
      row.appendChild(input);
      if (index === 0) setTimeout(function () { input.focus(); }, 0);
    }
    grid.appendChild(row);
  });

  if (!back && store) store.clear();
})();
