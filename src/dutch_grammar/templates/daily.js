var DutchGrammarDaily = (function () {
  var DAY = 86400000;
  var ROLLOVER = 4 * 3600000;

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

  function clock() {
    var now = new Date();
    return Math.floor((now.getTime() - now.getTimezoneOffset() * 60000 - ROLLOVER) / DAY);
  }

  function today(key, back) {
    var store = window.Persistence && Persistence.isAvailable() ? Persistence : null;
    var day = clock();
    if (!store || key === undefined) return day;
    var name = "dg-day:" + key;
    if (!back) {
      store.setItem(name, day);
      return day;
    }
    var shown = store.getItem(name);
    return typeof shown === "number" && Math.abs(shown - day) <= 1 ? shown : day;
  }

  function pick(count, key, back) {
    var order = [];
    for (var index = 0; index < count; index++) order.push(index);
    var random = generator(hash(key));
    for (var i = order.length - 1; i > 0; i--) {
      var j = Math.floor(random() * (i + 1));
      var swap = order[i];
      order[i] = order[j];
      order[j] = swap;
    }
    return order[today(key, back) % order.length];
  }

  return {today: today, pick: pick};
})();
