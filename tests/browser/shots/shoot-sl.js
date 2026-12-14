const { chromium } = require("playwright"); const path=require("path"); const { serve } = require("../serve");
const OUT=process.argv[2]||"/tmp/shots";
require("fs").mkdirSync(OUT,{recursive:true});
(async()=>{ const {base,close}=await serve(); const url=base.replace("list.html","shots/sl.html");
 const b=await chromium.launch({executablePath:process.env.CHROME,args:["--no-sandbox"]});
 const shots=[
  ["card_list",async(c)=>{}],
  ["card_due",async(c)=>{ const it=c._data.items.find(i=>i.name==="Kartoffeln"); const row=[...c._listEl.querySelectorAll(".row")].find(r=>r.textContent.includes("Kartoffeln")); await c._openMenu(it,row,"due"); }],
  ["card_menu",async(c)=>{ const it=c._data.items.find(i=>i.name==="Milch"); const row=[...c._listEl.querySelectorAll(".row")].find(r=>r.textContent.includes("Milch")); await c._openMenu(it,row,"main"); }],
  ["card_shop",async(c)=>{ c._shopping=true; c._render(); }],
 ];
 const errs=[];
 for (const dark of [false,true]) for (const [name,fn] of shots) {
  const p=await b.newPage({viewport:{width:460,height:900},deviceScaleFactor:2,locale:"de-DE",colorScheme:dark?"dark":"light"});
  p.on("pageerror",e=>errs.push(name+": "+e.message));
  await p.goto(url+"?dark="+(dark?1:0)); await p.waitForTimeout(1500);
  await p.evaluate(async(n)=>{ const c=window.card; const f=window.__fn; }, name);
  await p.evaluate(`(${fn.toString()})(window.card)`); await p.waitForTimeout(500);
  const h=await p.evaluate(()=>Math.ceil(document.body.scrollHeight)); await p.setViewportSize({width:460,height:Math.min(Math.max(h,600),1400)}); await p.waitForTimeout(200);
  await p.screenshot({path:path.join(OUT,name+(dark?"_dark":"")+".png")}); await p.close(); }
 await b.close(); close(); console.log(errs.length?errs.join("\n"):"ok");
})();
