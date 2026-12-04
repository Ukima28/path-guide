// Path Guide service worker: the installed app works offline (SPEC "Stack").
// precache.js lists every site file and a version made from their contents; a new version
// installs a fresh cache and removes the old one. Requests are answered from the cache first
// and from the network only for files that are not cached.
importScripts("precache.js");

const CACHE = `pathguide-${self.PRECACHE.version}`;

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE)
      .then((cache) => cache.addAll(self.PRECACHE.files.map((f) => new Request(f, { cache: "reload" }))))
      .then(() => self.skipWaiting()),
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k.startsWith("pathguide-") && k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET" || new URL(req.url).origin !== location.origin) return;
  event.respondWith(
    caches.open(CACHE).then(async (cache) => {
      // Page loads (any address of the app) get the cached start page.
      const hit = (await cache.match(req, { ignoreSearch: true })) ?? (req.mode === "navigate" ? await cache.match("./") : undefined);
      return hit ?? fetch(req);
    }),
  );
});
