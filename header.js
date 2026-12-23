/* Shared masthead and PWA bootstrap for the homepage and generated articles. */
(() => {
  const addHeadLink = (rel, href, extra = {}) => {
    if (document.head.querySelector(`link[rel="${rel}"]`)) return;
    const link = document.createElement("link");
    link.rel = rel;
    link.href = href;
    Object.entries(extra).forEach(([key, value]) => link.setAttribute(key, value));
    document.head.appendChild(link);
  };

  addHeadLink("manifest", "/manifest.webmanifest");
  addHeadLink("apple-touch-icon", "/spisoq-app-icon-180-v8.png", { sizes: "180x180" });
  addHeadLink("icon", "/spisoq-app-icon-192-v8.png", { type: "image/png", sizes: "192x192" });

  if (!document.querySelector('meta[name="apple-mobile-web-app-capable"]')) {
    const capable = document.createElement("meta");
    capable.name = "apple-mobile-web-app-capable";
    capable.content = "yes";
    document.head.appendChild(capable);
  }
  if (!document.querySelector('meta[name="apple-mobile-web-app-status-bar-style"]')) {
    const status = document.createElement("meta");
    status.name = "apple-mobile-web-app-status-bar-style";
    status.content = "default";
    document.head.appendChild(status);
  }
  if (!document.querySelector('meta[name="apple-mobile-web-app-title"]')) {
    const title = document.createElement("meta");
    title.name = "apple-mobile-web-app-title";
    title.content = "SPISOQ";
    document.head.appendChild(title);
  }

  if ("serviceWorker" in navigator) {
    window.addEventListener("load", () => {
      navigator.serviceWorker.register("/service-worker.js", {
        scope: "/",
        updateViaCache: "none"
      }).then(registration => {
        // Ask iOS PWA to check the worker script on every app launch.
        return registration.update().catch(error => {
          console.warn("SPISOQ service worker update check failed.", error);
        });
      }).catch(error => console.error("SPISOQ service worker registration failed.", error));
    }, { once: true });
  }

  const mount = document.getElementById("site-header");
  if (!mount) return;
  (async () => {
    try {
      const response = await fetch("/header.html", { cache: "no-cache" });
      if (!response.ok) throw new Error(`header.html: ${response.status}`);
      mount.innerHTML = await response.text();
    } catch (error) {
      console.error("SPISOQ shared header could not be loaded.", error);
    }
  })();
})();
