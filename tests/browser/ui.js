// Klickt sich in einem echten Browser durch die Oberfläche der SmartLists-Karte: jeder Bereich der Einstellungen,
// das Menü eines Eintrags mit allen Unteransichten, die Listen-Einstellungen und die Merkliste. Fehler auf der Seite,
// leere Ansichten oder ausgelöste Ausnahmen lassen den Test scheitern.
//   npm i playwright && node tests/browser/ui.js        (CHROME=/pfad/zu/chrome wählt einen vorhandenen Browser)
const { chromium } = require("playwright");
const { serve } = require("./serve");

(async () => {
  const { base, close } = await serve();
  const b = await chromium.launch({ ...(process.env.CHROME ? { executablePath: process.env.CHROME } : {}), args: ["--no-sandbox"] });
  let failed = 0;
  for (const q of ["", "?mode=combined", "?mode=notes"]) {
    const p = await b.newPage({ viewport: { width: 400, height: 850 } });
    const errors = [];
    p.on("pageerror", (e) => errors.push(e.stack.split("\n").slice(0, 3).join(" ← ").slice(0, 400)));
    await p.goto(base + q);
    await p.waitForTimeout(1500);
    const r = await p.evaluate(async () => {
      const c = window.card; const wait = (ms) => new Promise((res) => setTimeout(res, ms)); const bad = [];
      const text = (el) => (el ? el.textContent.replace(/\s+/g, " ").trim() : "");
      // 1. Einstellungen: jeder Bereich muss sich öffnen lassen und etwas zeigen
      c._showSettings = true;
      const areas = c._areas();
      for (const a of areas) {
        try {
          c._setArea = a.id; c._setChosen = true; await c._renderSettings(); await wait(80);
          if (text(c._settingsEl).length < 20) bad.push("Einstellungen leer: " + a.id);
        } catch (e) { bad.push("Einstellungen " + a.id + ": " + e.message); }
      }
      // Suche in den Einstellungen findet einen Bereich
      c._showSettings = false; await c._renderSettings();
      // 2. Menü eines Eintrags: jede Ansicht
      const row = c._listEl.querySelector(".row"); const it = row && c._data.items.find((i) => text(row).includes(i.name));
      const note = c._listEl.querySelector(".notecard");
      if (note) {  // Notizliste: Karte antippen öffnet die Notiz
        note.click(); await wait(80);
        const dlg = c.shadowRoot.querySelector(".dlg-back:last-of-type");
        if (!dlg || !text(dlg).includes("Notiz")) bad.push("Notiz öffnet nicht");
        else dlg.remove();
      } else if (!row || !it) bad.push("keine Zeile gefunden");
      else for (const view of ["main", "move", "copy", "due", "history", "category"]) {
        try {
          await c._openMenu(it, row, view); await wait(60);
          const n = c._menuEl.querySelectorAll("button").length;
          if (n < 1) bad.push("Menü leer: " + view);
          if (view === "main" && c._menu.more === undefined) {
            const more = [...c._menuEl.querySelectorAll("button")].find((x) => x.textContent.includes(c._t.m_more));
            if (more) { more.click(); await wait(30); if (c._menuEl.querySelectorAll("button").length <= n) bad.push("Menü „Mehr“ zeigt nichts zusätzlich"); }
          }
          c._closeMenu();
          if (c._menuEl.querySelector("button")) bad.push("Menü schließt nicht: " + view);
        } catch (e) { bad.push("Menü " + view + ": " + e.message); }
      }
      // 2b. Menü im Einkaufsmodus (4.2): eigener Aufbau, „Menge ändern“ oben mit −/＋
      if (row && it) try {
        c._ui = { ...c._ui, shop_press_result: "menu" }; c._shopping = true; c._render(); await wait(100);
        const r2 = c._listEl.querySelector(".row"); const it2 = c._data.items.find((i) => text(r2).includes(i.name) && !i.checked);
        await c._openMenu(it2, r2, "main"); await wait(60);
        const first = c._menuEl.querySelector(".mi");
        if (!first || !first.classList.contains("mq")) bad.push("Einkaufsmodus: „Menge ändern“ steht nicht oben");
        else {
          const before = c._menuEl.querySelector(".mq-v").textContent;
          first.querySelector(".mq-s button:last-child").click(); await wait(30);
          if (c._menuEl.querySelector(".mq-v").textContent === before) bad.push("Einkaufsmodus: ＋ im Menü ändert die Menge nicht");
        }
        c._closeMenu(); c._shopping = false; c._render();
        // Einstellung: Aufbau speichern
        const sent = []; const call = c._call.bind(c); c._call = (type, data, ...rest) => { if (type === "set_user_settings") sent.push(data.settings); return call(type, data, ...rest); };
        c._mlTab = "shop"; c._showSettings = true; c._setArea = "controls"; c._setChosen = true; await c._renderSettings(); await wait(60);
        const selQty = c._settingsEl.querySelector('.mlrow select');
        selQty.value = "off"; selQty.dispatchEvent(new Event("change")); await wait(80);
        const last = sent[sent.length - 1] || {};
        if (!Array.isArray(last.shop_menu_layout) || last.shop_menu_layout[0][1] !== "off") bad.push("Einstellung: Menü des Einkaufsmodus nicht gespeichert: " + JSON.stringify(last).slice(0, 120));
        c._call = call; c._showSettings = false; await c._renderSettings();
      } catch (e) { bad.push("Einkaufsmodus-Menü: " + e.message); }
      // 3. Einstellungen der Liste (Zahnrad an der Liste)
      try {
        c._listDialog(); await wait(60);
        const dlg = c.shadowRoot.querySelector(".lsd");
        if (!dlg || text(dlg).length < 20) bad.push("Listen-Einstellungen leer");
        else { dlg.querySelector("button.ok").click(); await wait(30); if (c.shadowRoot.querySelector(".lsd")) bad.push("Listen-Einstellungen schließen nicht"); }
      } catch (e) { bad.push("Listen-Einstellungen: " + e.message); }
      // 4. Merkliste: zeigt die gemerkten Namen
      try {
        const box = document.createElement("div"); box.append(c._watchSection()); await wait(120);
        if (!text(box).includes("Lachs")) bad.push("Merkliste zeigt „Lachs“ nicht: " + text(box).slice(0, 120));
      } catch (e) { bad.push("Merkliste: " + e.message); }
      // 5. Einkaufsmodus an und aus
      try {
        c._shopping = true; c._render(); await wait(60); c._shopping = false; c._render(); await wait(60);
        if (!c._listEl.querySelector(".row, .notecard")) bad.push("nach dem Einkaufsmodus keine Zeilen");
      } catch (e) { bad.push("Einkaufsmodus: " + e.message); }
      // 6. Alles abgehakt, Summe im Wagen offen (4.4.1): Rückfrage auch ohne Einkaufsmodus, „Beenden“ ohne zweiten Dialog
      if (c._listEl.querySelector(".row")) try {
        const box = () => c._listEl.querySelector(".tripbox"); const sent = []; const call = c._call.bind(c); const items = c._data.items;
        c._call = (type, data, ...rest) => { if (type === "finish_shopping") { sent.push(data); return Promise.resolve({}); } return type === "get_list" ? Promise.resolve(JSON.parse(JSON.stringify(c._data))) : call(type, data, ...rest); };
        const set = (open) => { c._data = { ...c._data, trip_start: null, items: items.slice(0, 3).map((i, n) => ({ ...i, checked: !(open && n === 0), checked_at: Math.floor(Date.now() / 1000), offer: null, price: { total: 2, unit_price: 2 } })) }; c._renderList(); };
        set(true); if (box()) bad.push("Rückfrage erscheint, obwohl noch etwas offen ist");
        set(false); if (!box() || !text(box()).includes("6,00")) bad.push("Rückfrage fehlt: " + text(box()));
        box().querySelector(".btn2").click(); if (box()) bad.push("„Später“ blendet die Rückfrage nicht aus");
        set(true); set(false); if (!box()) bad.push("Rückfrage kommt beim nächsten Einkauf nicht wieder");
        box().querySelector(".primary").click(); await wait(80);
        if (sent.length !== 1 || sent[0].reopen !== false || c.shadowRoot.querySelector(".dlg-back")) bad.push("„Beenden“ beendet nicht direkt: " + JSON.stringify(sent));
        // alter Einkauf (gestern), inzwischen steht Neues auf der Liste: nachfragen – bei einem von heute nicht
        try { localStorage.removeItem(`smartlists-triplater:${c._config.entity}`); } catch (e) { /* */ }
        const mixed = (at, done) => { c._data = { ...c._data, trip_start: 5, items: items.slice(0, 3).map((i, n) => ({ ...i, checked: n > 0, checked_at: at, trip_done: done, offer: null, price: { total: 2, unit_price: 2 } })) }; c._renderList(); };
        const now = Math.floor(Date.now() / 1000);
        mixed(now, false); if (box()) bad.push("Rückfrage erscheint mitten im heutigen Einkauf");
        mixed(now - 2 * 86400, true); if (box()) bad.push("Rückfrage, obwohl der Einkauf in der Quell-Liste beendet ist");
        mixed(now - 2 * 86400, false); if (!text(box()).includes(c._t.trip_ask_old) || !text(box()).includes("4,00")) bad.push("Rückfrage zum alten Einkauf fehlt: " + text(box()));
        box().querySelector(".btn2").click(); if (box()) bad.push("„Später“ gilt beim alten Einkauf nicht");
        c._call = call; c._data = { ...c._data, items }; c._render();
      } catch (e) { bad.push("Rückfrage Einkauf: " + e.stack); }
      // 6. Angebote beim Eintippen (4.5): nie automatisch, nur durch Antippen
      if (!c._listEl.querySelector(".notecard")) try {
        const offers = [["Markt A", "Buttertoast", 0.89, 1.78], ["Markt B", "Sandwichtoast", 1.49, 1.99], ["Markt C", "Vollkorntoast", 1.19, 2.38], ["Markt D", "Toast", 1.99, 3.98]]
          .map(([store, name, price, v]) => ({ store, name, price, unit: { value: v, unit: "kg" }, until: "2099-01-02", color: "#1565c0" }));
        window.SmartDiscounts = { offers: () => offers, dealsFor: (list, name) => (name === "Toast" ? list : []) };
        const added = []; const call = c._call.bind(c);
        c._call = (type, data, ...rest) => { if (type === "add_item") added.push(data); return call(type, data, ...rest); };
        c._render();
        const type = async (v) => { c._focused = true; c._input.value = v; c._onInput(); await wait(300); };
        const key = (k) => c._input.dispatchEvent(new KeyboardEvent("keydown", { key: k, bubbles: true, cancelable: true }));
        await type("Toast");
        const rows = c._suggEl.querySelectorAll("li.ddeal");
        if (rows.length !== 3 || !text(rows[0]).includes("Markt A")) bad.push("Angebote: drei günstigste erwartet, gezeigt " + rows.length);
        key("Enter"); await wait(60);
        if (added.length !== 1 || added[0].note || added[0].text !== "Toast") bad.push("Enter muss ohne Angebot hinzufügen: " + JSON.stringify(added));
        await type("Toast"); key("Tab"); await wait(60);
        if (added.length !== 1) bad.push("Tab darf kein Angebot nehmen");
        await type("Toast"); c._goBtn.click(); await wait(60);
        if (added.length !== 2 || added[1].note) bad.push("＋ muss ohne Angebot hinzufügen");
        await type("2 Toast"); c._suggEl.querySelectorAll("li.ddeal")[1].dispatchEvent(new MouseEvent("mousedown", { bubbles: true, cancelable: true })); await wait(60);
        const o = added[2] && JSON.parse(String(added[2].note).replace("⚙OFFER:", ""));
        if (!o || o.s !== "Markt B" || o.p !== 1.49 || o.e !== "2099-01-02" || !added[2].text.includes("Toast")) bad.push("Angetipptes Angebot fehlt: " + JSON.stringify(added[2]));
        // Hinweis am Artikel: nur die Anzahl, kein Markt, kein Preis; der Standard-Markt schränkt nicht ein
        const tags = [{ kind: "store", value: "Markt C", label: "Markt C", derived: "default" }];
        const line = text(c._row({ ...c._data.items[0], uid: "x", name: "Toast", offer: null, price: null, checked: false, tags }, c._data, false).querySelector(".dealhint"));
        if (!line.includes("4") || line.includes("Markt") || line.includes("€")) bad.push("Hinweis am Artikel: " + line);
        c._call = call;
      } catch (e) { bad.push("Angebote beim Eintippen: " + e.stack); }
      return { bereiche: areas.length, fehler: bad };
    });
    const all = [...r.fehler, ...errors.map((e) => "Seitenfehler: " + e)];
    console.log((q || "(Standard)").padEnd(18), `${r.bereiche} Bereiche geprüft`, all.length ? "\n  " + all.join("\n  ") : "OK");
    if (all.length) failed = 1;
    await p.close();
  }
  await b.close(); close(); process.exit(failed);
})();
