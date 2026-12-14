// Prüft die SmartLists-Karte in einem echten Browser: 120 zufällige Änderungen (abhaken, umbenennen, Menge, neu, löschen,
// Kategorie, Fälligkeit, Favorit, Angebot, Notiz, Badge, Klick, Sortierung) je Variante. Nach jedem Schritt muss die
// Anzeige genauso aussehen wie eine komplett frisch gezeichnete – sonst zeigt eine gemerkte Zeile einen alten Stand.
//   npm i playwright && node tests/browser/fuzz.js        (CHROME=/pfad/zu/chrome wählt einen vorhandenen Browser)
const { chromium } = require("playwright");
const path = require("path");
const http = require("http");
const fs = require("fs");
let failed = 0;
// kleiner Webserver: Seite und Karte wie in Home Assistant, /smartlists-files/ = www/ der Integration (Sprachdateien)
const ROOT = path.join(__dirname, "..", "..");
const server = http.createServer((req, res) => {
  const u = decodeURIComponent(req.url.split("?")[0]);
  const file = u.startsWith("/smartlists-files/") ? path.join(ROOT, "custom_components/smartlists/www", u.slice(18)) : path.join(ROOT, u);
  if (!file.startsWith(ROOT) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { "content-type": file.endsWith(".js") ? "text/javascript" : file.endsWith(".json") ? "application/json" : "text/html; charset=utf-8" });
  fs.createReadStream(file).pipe(res);
});
(async()=>{ await new Promise((r) => server.listen(0, "127.0.0.1", r)); const base = `http://127.0.0.1:${server.address().port}/tests/browser/list.html`;
 const b=await chromium.launch({ ...(process.env.CHROME ? { executablePath: process.env.CHROME } : {}), args: ["--no-sandbox"] });
 for (const q of ["", "?mode=combined", '?cfg={"sort":"alpha","show_completed":true}', '?mode=combined&cfg={"sort":"list","show_source":true}']) {
 const p=await b.newPage({viewport:{width:400,height:850}}); let err=0; p.on("pageerror",e=>{err++;console.log("PAGEERR",e.message.slice(0,250))});
 await p.goto(base + q); await p.waitForTimeout(1500);
 // Sprache wird nachgeladen (www/lang/de.json): danach muss die Karte Deutsch zeigen
 const lang = await p.evaluate(() => ({ de: !!TEXTS.de, title: window.card._t.w_title, shown: window.card._t === TEXTS.de }));
 if (!lang.de || !lang.shown || lang.title !== "SmartLists einrichten") { failed++; console.log("SPRACHE nicht geladen", JSON.stringify(lang)); }
 const r=await p.evaluate(async()=>{ const c=window.card; const wait=(ms)=>new Promise(r=>setTimeout(r,ms)); let seed=7; const rnd=(n)=>{ seed=(seed*1103515245+12345)&0x7fffffff; return seed%n; };
  const snap=()=>[...c._listEl.querySelectorAll(".row,.group-title,.done-head,.sumbar")].map(e=>e.className.replace(/\s+/g," ").trim()+"§"+e.textContent.replace(/\s+/g," ")).join("\n");
  const cmp=()=>{ const inc=snap(); const keep=[c._rowCache,c._itemsEl,c._doneEl]; c._rowCache=null; c._itemsEl=null; c._doneEl=null; c._renderList(); const full=snap(); [c._rowCache,c._itemsEl,c._doneEl]=keep; c._renderList(); const back=snap();
    if (inc!==full){ const a=inc.split("\n"),f=full.split("\n"); const i=a.findIndex((x,k)=>x!==f[k]); return "ANDERS bei "+i+": »"+String(a[i]).slice(0,110)+"« statt »"+String(f[i]).slice(0,110)+"«"; } return back===full?"":"nach Zurücksetzen anders"; };
  const bad=[]; let reused=0, total=0; const L=DATA.list;
  for (let step=0; step<120; step++) {
    const it=L.items[rnd(L.items.length)], k=rnd(13); let what="";
    if(k===0){ it.checked=!it.checked; what="abhaken"; } else if(k===1){ it.name=it.name+"x"; it.text=it.text+"x"; what="umbenennen"; } else if(k===2){ it.quantity=(it.quantity||1)+1; what="menge"; }
    else if(k===3){ L.items.push({...JSON.parse(JSON.stringify(it)),uid:"new"+step,name:"Neu "+step,text:"Neu "+step,checked:false}); what="neu"; } else if(k===4){ L.items.splice(L.items.indexOf(it),1); what="löschen"; }
    else if(k===5){ it.category=L.categories[rnd(L.categories.length)].id; what="kategorie"; } else if(k===6){ it.due=it.due?null:new Date(Date.now()+(rnd(3)-1)*864e5).toISOString().slice(0,10); what="fällig"; }
    else if(k===7){ it.favorite=!it.favorite; what="favorit"; } else if(k===8){ it.offer=it.offer?null:{store:"REWE",store_label:"REWE",price:1+rnd(5),color:"#cc0000",expired:!!rnd(2)}; what="angebot"; }
    else if(k===9){ it.note=it.note?"":"Notiz "+step; what="notiz"; } else if(k===10){ it.tags=it.tags.length?[]:[{kind:"store",value:"Lidl",prefix:"@",label:"Lidl",color:"#0050aa"}]; what="badge"; }
    else if(k===11){ // Klick in der Karte (sofort gezeigt, dann geladen)
      const boxes=[...c._listEl.querySelectorAll(".row .box")]; if(boxes.length){ boxes[rnd(boxes.length)].click(); what="klick-haken"; const m=cmp(); if(m) bad.push(step+" "+what+" (sofort): "+m); await wait(60); } }
    else { c._sortMode=["category","alpha","added"][rnd(3)]; what="sortierung"; }
    const before=new Set(c._listEl.querySelectorAll(".row")); await c._load(); const after=[...c._listEl.querySelectorAll(".row")]; total+=after.length; reused+=after.filter(x=>before.has(x)).length;
    const m=cmp(); if(m) bad.push(step+" "+what+": "+m);
  }
  return {abweichungen:bad.length, erste:bad.slice(0,3), zeilen_wiederverwendet:Math.round(reused/total*100)+" %"}; });
 console.log((q||"(Standard)").padEnd(52), JSON.stringify(r), "Fehler:", err); if (r.abweichungen || err) failed = 1; await p.close(); }
 await b.close(); process.exit(failed ? 1 : 0); })();
