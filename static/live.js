// Fetch this page again every few minutes and swap in the new list.
(() => {
  const box = document.getElementById("live");
  if (!box) return;
  const links = el => [...el.querySelectorAll(".story h3 a")].map(a => a.getAttribute("href"));
  let waiting = null, button = null, last = Date.now();

  function show() {
    box.innerHTML = waiting.innerHTML;
    waiting = button = null;
  }

  async function refresh() {
    if (document.hidden || Date.now() - last < 240000) return;
    last = Date.now();
    try {
      const response = await fetch(location.href, { cache: "no-store" });
      if (!response.ok) return;
      const next = new DOMParser().parseFromString(await response.text(), "text/html").getElementById("live");
      if (!next) return;
      const seen = new Set(links(box));
      const fresh = links(next).filter(href => !seen.has(href)).length;
      waiting = next;
      // Never move the list under someone who is reading further down.
      if (!fresh || window.scrollY < 200) return show();
      if (!button) {
        button = document.createElement("button");
        button.className = "new-items";
        button.addEventListener("click", () => {
          button.remove();
          show();
          box.scrollIntoView();
        });
        document.body.append(button);
      }
      button.textContent = fresh === 1 ? "Show 1 new story" : `Show ${fresh} new stories`;
    } catch (error) {
      // Offline: try again on the next turn.
    }
  }

  setInterval(refresh, 300000);
  document.addEventListener("visibilitychange", refresh);
})();
