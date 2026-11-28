(function () {
  var GAP = "___";
  var DAY = 86400000;
  var ROLLOVER = 4 * 3600000;

  var root = document.getElementById("dg");
  var host = document.getElementById("dg-card");
  var payload = JSON.parse(document.getElementById("dg-questions").textContent);
  var questions = payload.q;
  document.getElementById("dg-instruction").textContent = payload.i;
  var key = root.getAttribute("data-key");
  var type = root.getAttribute("data-type");
  var back = root.getAttribute("data-side") === "back";
  var store = window.Persistence && Persistence.isAvailable() ? Persistence : null;

  function hash(text) {
    var value = 2166136261;
    for (var i = 0; i < text.length; i++) {
      value ^= text.charCodeAt(i);
      value = Math.imul(value, 16777619);
    }
    return value >>> 0;
  }

  function generator(seed) {
    return function () {
      seed = (seed + 0x6d2b79f5) | 0;
      var t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function today() {
    var now = new Date();
    return Math.floor((now.getTime() - now.getTimezoneOffset() * 60000 - ROLLOVER) / DAY);
  }

  function pick() {
    var order = questions.map(function (_, index) { return index; });
    var random = generator(hash(key));
    for (var i = order.length - 1; i > 0; i--) {
      var j = Math.floor(random() * (i + 1));
      var swap = order[i];
      order[i] = order[j];
      order[j] = swap;
    }
    return order[today() % order.length];
  }

  function element(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function normalized(text) {
    return text.toLowerCase().replace(/\s+/g, " ").replace(/[.!?,;:]+$/, "").trim();
  }

  function correct(response, question) {
    return question.a.some(function (answer) { return normalized(answer) === normalized(response); });
  }

  function sameWords(response, question) {
    if (!question.w) return false;
    var sorted = function (words) { return words.map(function (word) { return word.toLowerCase(); }).sort().join(" "); };
    return sorted(normalized(response).split(" ")) === sorted(question.w);
  }

  function line(text, start, end, middle) {
    var node = element("div", "sentence");
    node.appendChild(document.createTextNode(text.slice(0, start)));
    node.appendChild(middle);
    node.appendChild(document.createTextNode(text.slice(end)));
    return node;
  }

  function submit() {
    if (typeof pycmd === "function") pycmd("ans");
    else if (typeof showAnswer === "function") showAnswer();
    else if (document.activeElement) document.activeElement.blur();
  }

  function renderTyping(question, save) {
    host.appendChild(line(question.q, question.s[0], question.s[1], element("u", "target", question.q.slice(question.s[0], question.s[1]))));
    var input = element("input", "typed");
    input.id = "typeans";
    input.setAttribute("autocomplete", "off");
    input.setAttribute("autocapitalize", "off");
    input.setAttribute("spellcheck", "false");
    input.addEventListener("input", function () { save(input.value); });
    input.addEventListener("keydown", function (event) {
      if (event.key === "Enter") submit();
    });
    host.appendChild(input);
    setTimeout(function () { input.focus(); }, 0);
  }

  function renderChoice(question, save) {
    var gap = element("span", "gap", GAP);
    host.appendChild(line(question.q, question.s[0], question.s[1], gap));
    var options = element("div", "options");
    question.o.forEach(function (option) {
      var button = element("button", "option", option);
      button.addEventListener("click", function () {
        Array.prototype.forEach.call(options.children, function (other) { other.classList.remove("chosen"); });
        button.classList.add("chosen");
        gap.textContent = option;
        gap.classList.add("filled");
        save(option);
      });
      options.appendChild(button);
    });
    host.appendChild(options);
  }

  function renderOrder(question, save) {
    var slot = element("span", "slot");
    host.appendChild(line(question.q, question.s[0], question.s[1], slot));
    var pool = element("div", "pool");
    var placed = [];
    function update() {
      save(placed.map(function (chip) { return chip.textContent; }).join(" "));
      slot.classList.toggle("empty", placed.length === 0);
    }
    question.w.forEach(function (word) {
      var chip = element("button", "chip", word);
      chip.addEventListener("click", function () {
        var at = placed.indexOf(chip);
        if (at >= 0) {
          placed.splice(at, 1);
          pool.appendChild(chip);
        } else {
          placed.push(chip);
          slot.appendChild(chip);
        }
        update();
      });
      pool.appendChild(chip);
    });
    host.appendChild(pool);
    update();
  }

  function renderMistake(question, save) {
    host.appendChild(line(question.q, question.s[0], question.s[1], element("u", "target", question.q.slice(question.s[0], question.s[1]))));
    var options = element("div", "options");
    var fix = element("div", "fix");
    var input = element("input", "typed");
    input.id = "typeans";
    input.setAttribute("autocomplete", "off");
    input.setAttribute("autocapitalize", "off");
    input.setAttribute("spellcheck", "false");
    input.placeholder = "Correct form";
    fix.appendChild(input);
    fix.style.display = "none";
    var response = {choice: null, typed: ""};
    [["right", "Right"], ["wrong", "Wrong"]].forEach(function (option) {
      var button = element("button", "option", option[1]);
      button.addEventListener("click", function () {
        Array.prototype.forEach.call(options.children, function (other) { other.classList.remove("chosen"); });
        button.classList.add("chosen");
        response.choice = option[0];
        fix.style.display = option[0] === "wrong" ? "" : "none";
        if (option[0] === "wrong") input.focus();
        save(response);
      });
      options.appendChild(button);
    });
    input.addEventListener("input", function () { response.typed = input.value; save(response); });
    input.addEventListener("keydown", function (event) { if (event.key === "Enter") submit(); });
    host.appendChild(options);
    host.appendChild(fix);
  }

  function mistakeVerdict(question, response) {
    var isRight = question.q === question.t;
    if (isRight) return response.choice === "right";
    return response.choice === "wrong" && (!response.typed || correct(response.typed, question));
  }

  function mistakeResponse(question, response) {
    var verdict = mistakeVerdict(question, response);
    var node = element("div", "response " + (verdict ? "right" : "wrong"));
    node.appendChild(element("span", "mark", verdict ? "✓ " : "✗ "));
    var said = response.choice === "right" ? "Right" : "Wrong";
    node.appendChild(document.createTextNode(said + (response.choice === "wrong" && response.typed ? ": " + response.typed : "")));
    return node;
  }

  function renderFront(question, storageKey) {
    var save = function (value) { if (store) store.setItem(storageKey, value); };
    if (type === "change-form") renderTyping(question, save);
    else if (type === "choose") renderChoice(question, save);
    else if (type === "order") renderOrder(question, save);
    else if (type === "find-mistake") renderMistake(question, save);
  }

  function prompt(question) {
    var middle = question.q.slice(question.s[0], question.s[1]);
    var shown = middle === GAP ? element("span", "gap", type === "order" ? "…" : GAP) : element("u", "target", middle);
    return line(question.q, question.s[0], question.s[1], shown);
  }

  function renderBack(question, storageKey) {
    host.appendChild(prompt(question));
    var response = store ? store.getItem(storageKey) : null;
    if (type === "find-mistake") {
      if (response && response.choice) host.appendChild(mistakeResponse(question, response));
    } else if (response) {
      var verdict = correct(response, question) ? "right" : sameWords(response, question) ? "other" : "wrong";
      var yours = element("div", "response " + verdict);
      yours.appendChild(element("span", "mark", {right: "✓ ", other: "≈ ", wrong: "✗ "}[verdict]));
      yours.appendChild(document.createTextNode(response));
      host.appendChild(yours);
      if (verdict === "other") host.appendChild(element("div", "note", "A different order from the original sentence. Compare it with the sentence below."));
    }
    var divider = element("hr");
    divider.id = "answer";
    host.appendChild(divider);
    var start = question.s[0];
    var end = start + question.a[0].length;
    var answer = line(question.t, start, end, element("b", "", question.t.slice(start, end)));
    answer.classList.add("answer");
    if (question.au) {
      var sound = element("audio");
      sound.src = question.au;
      sound.preload = "none";
      var play = element("button", "play", "▶");
      play.addEventListener("click", function () { sound.currentTime = 0; sound.play(); });
      answer.insertBefore(sound, answer.firstChild);
      answer.insertBefore(play, sound);
    }
    host.appendChild(answer);
    if (type === "find-mistake") {
      var shown = question.q.slice(question.s[0], question.s[1]);
      host.appendChild(element("div", "also", shown === question.a[0] ? "The verb was right." : shown + " → " + question.a[0]));
    } else if (question.a.length > 1) {
      host.appendChild(element("div", "also", "Also correct: " + question.a.slice(1).join(" · ")));
    }
    host.appendChild(element("div", "translation", question.e));
    var source = document.getElementById("dg-source");
    if (question.src[0]) {
      var link = element("a", "", "Tatoeba");
      link.href = "https://tatoeba.org/en/sentences/show/" + question.src[0];
      source.insertBefore(link, source.firstChild);
    } else {
      source.insertBefore(document.createTextNode("Generated from the rule"), source.firstChild);
    }
  }

  if (!questions.length) return;
  var index = pick();
  var storageKey = "dg:" + key + ":" + today() + ":" + index;
  if (back) {
    renderBack(questions[index], storageKey);
  } else {
    if (store) store.clear();
    renderFront(questions[index], storageKey);
  }
})();
