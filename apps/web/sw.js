// QuantiCalc works offline after the first visit: the page, the
// calculators and Pyodide are kept in this browser's cache. A new
// version (its own cache name) replaces the old one.
const CACHE = "quanticalc-__VERSION__";
const FILES = ["./", "index.html", "app.js?v=__VERSION__", "app.css?v=__VERSION__",
  "manifest.webmanifest", "icon-192.png", "icon-512.png", "icon-maskable-512.png",
  "py/quanticalc.zip?v=__VERSION__", "pyodide/pyodide.js", "pyodide/pyodide.asm.js",
  "pyodide/pyodide.asm.wasm", "pyodide/python_stdlib.zip", "pyodide/pyodide-lock.json"];
self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(FILES)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener("fetch", (e) => {
  if (e.request.method !== "GET") return;
  e.respondWith(caches.match(e.request).then((hit) => hit || fetch(e.request)));
});
