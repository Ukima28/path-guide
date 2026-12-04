// Path Guide no longer uses a service worker (user decision 2026-12-04: no offline app).
// This file only removes the one installed earlier: it clears its caches, unregisters
// itself and reloads open pages so they come from the network again.
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (event) => {
  event.waitUntil(
    (async () => {
      const keys = await caches.keys();
      await Promise.all(keys.filter((k) => k.startsWith("pathguide-")).map((k) => caches.delete(k)));
      await self.registration.unregister();
      const pages = await self.clients.matchAll({ type: "window" });
      pages.forEach((p) => p.navigate(p.url));
    })(),
  );
});
