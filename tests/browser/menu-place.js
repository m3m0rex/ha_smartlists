// 4.3.1: Menü am Listenende bleibt im sichtbaren Bereich (#11) und Zeilen bleiben nach dem Menü nicht blass (#12).
//   npm i playwright && node tests/browser/menu-place.js
const { chromium } = require("playwright");
const { serve } = require("./serve");

(async () => {
  const { base, close } = await serve();
  const b = await chromium.launch({ ...(process.env.CHROME ? { executablePath: process.env.CHROME } : {}), args: ["--no-sandbox"] });
  const p = await b.newPage({ viewport: { width: 390, height: 640 }, hasTouch: true, isMobile: true });
  const errors = [];
  p.on("pageerror", (e) => errors.push(e.message));
  await p.goto(base);
  await p.waitForTimeout(1500);
  const r = await p.evaluate(async () => {
    const c = window.card; const wait = (ms) => new Promise((res) => setTimeout(res, ms)); const bad = [];
    const rows = [...c._listEl.querySelectorAll(".row")];
    if (rows.length < 2) return ["zu wenige Zeilen"];
    const check = async (row, label) => {
      row.scrollIntoView({ block: "end" }); await wait(50);
      const it = c._data.items.find((i) => row.textContent.includes(i.name));
      await c._openMenu(it, row, "main"); await wait(120);
      const m = c.shadowRoot.querySelector(".menu.fix");
      if (!m) { bad.push(label + ": kein Menü"); return; }
      const mr = m.getBoundingClientRect();
      if (mr.top < 0 || mr.bottom > innerHeight - 8) bad.push(`${label}: Menü außerhalb (${Math.round(mr.top)}–${Math.round(mr.bottom)} von ${innerHeight})`);
      // Ansicht wechseln (länger) – bleibt im Bild
      await c._openMenu(it, row, "history"); await wait(200);
      const m2 = c.shadowRoot.querySelector(".menu.fix").getBoundingClientRect();
      if (m2.bottom > innerHeight - 8) bad.push(label + ": Verlauf ragt raus");
      c._closeMenu();
    };
    await check(rows[rows.length - 1], "letzte Zeile");
    await check(rows[0], "erste Zeile");
    // #12: hängengebliebenes Ziehen wird beim Schließen aufgeräumt
    rows[1].classList.add("dragging");
    const it = c._data.items.find((i) => rows[1].textContent.includes(i.name));
    await c._openMenu(it, rows[1], "main"); c._closeMenu();
    if (c._listEl.querySelector(".row.dragging")) bad.push("Zeile bleibt blass");
    return bad;
  });
  // Ziehen per Finger startet nicht (dragstart wird abgebrochen)
  const touchDrag = await p.evaluate(() => {
    const row = window.card._listEl.querySelector(".row[draggable=true]");
    if (!row) return "keine ziehbare Zeile";
    row.dispatchEvent(new PointerEvent("pointerdown", { pointerType: "touch", bubbles: true, composed: true }));
    const ev = new DragEvent("dragstart", { bubbles: true, cancelable: true, composed: true });
    row.dispatchEvent(ev);
    return ev.defaultPrevented && !row.classList.contains("dragging") ? "" : "Ziehen per Finger startet";
  });
  if (touchDrag) r.push(touchDrag);
  const all = [...r, ...errors];
  console.log(all.length ? "FEHLER:\n" + all.join("\n") : "Menü-Platz OK");
  await b.close(); close();
  process.exit(all.length ? 1 : 0);
})();
