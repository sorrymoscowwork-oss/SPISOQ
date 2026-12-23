const CACHE_NAME = "spisoq-shell-v10";
const OFFLINE_URL = "/offline.html";
const APP_SHELL = [
  "/",
  "/offline.html",
  "/style.css?v=seo-20261221",
  "/header.js?v=pwa-update-20261223",
  "/header.html",
  "/pwa-icon.svg",
  "/pwa-icon-192.svg",
  "/pwa-icon-512.svg",
  "/spisoq-app-icon-180-v8.png",
  "/spisoq-app-icon-192-v8.png",
  "/spisoq-app-icon-512-v8.png",
  "/spisoq-launch-logo.svg",
  "/manifest.webmanifest"
];

self.addEventListener("install", event => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then(cache => cache.addAll(APP_SHELL))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", event => {
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(key => key.startsWith("spisoq-shell-") && key !== CACHE_NAME).map(key => caches.delete(key))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", event => {
  const request = event.request;
  const url = new URL(request.url);

  if (request.method !== "GET" || url.origin !== self.location.origin) return;

  const isNavigation = request.mode === "navigate";
  const isStaticAsset = ["style", "script", "image", "font"].includes(request.destination);
  if (!isNavigation && !isStaticAsset) return;

  event.respondWith((async () => {
    try {
      // Bypass the browser HTTP cache so installed PWAs cannot keep an old
      // homepage or shell asset after a new edition has been deployed.
      const response = await fetch(request, { cache: "no-store" });
      if (response.ok) {
        const cache = await caches.open(CACHE_NAME);
        await cache.put(request, response.clone());
      }
      return response;
    } catch (error) {
      const cached = await caches.match(request);
      return cached || (isNavigation ? await caches.match(OFFLINE_URL) : Response.error());
    }
  })());
});
