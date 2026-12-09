// Chrome only offers "Install" with a service worker that has a fetch handler.
// Only same-origin requests go through it, straight to the network (live data, no cache);
// the direct ESP read is left alone so its Local Network Access option is kept.
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));
self.addEventListener("fetch", (e) => {
  if (new URL(e.request.url).origin === location.origin) e.respondWith(fetch(e.request));
});
