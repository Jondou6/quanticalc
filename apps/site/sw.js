// calc.quantisheet.com used to be the working QuantiCalc, kept in each
// visitor's browser by a service worker at this address. This one replaces
// it: it clears that copy, removes itself and reloads the open pages, so
// returning visitors get the examples page too.
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => {
  e.waitUntil((async () => {
    for (const k of await caches.keys()) if (k.startsWith("quanticalc-")) await caches.delete(k);
    await self.registration.unregister();
    for (const c of await self.clients.matchAll({ type: "window" })) c.navigate(c.url).catch(() => null);
  })());
});
