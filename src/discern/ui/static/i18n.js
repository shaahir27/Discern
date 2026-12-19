/* Texts for the page scripts. The server puts them in <script id="i18n-data"> (the "js." keys of the catalogue). */
(function () {
  "use strict";
  var data = {};
  var holder = document.getElementById("i18n-data");
  if (holder) {
    try { data = JSON.parse(holder.textContent) || {}; } catch (error) { data = {}; }
  }
  window.T = function (key, vars) {
    var text = Object.prototype.hasOwnProperty.call(data, key) ? String(data[key]) : key;
    if (!vars) return text;
    return text.replace(/\{(\w+)\}/g, function (whole, name) {
      return Object.prototype.hasOwnProperty.call(vars, name) ? String(vars[name]) : whole;
    });
  };
})();
