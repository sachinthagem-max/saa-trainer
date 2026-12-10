import asyncio,subprocess,json,sys
from playwright.async_api import async_playwright
BASE="http://127.0.0.1:8765/"
REMOTE={}
MOCK="""
window.claude={use:async(n)=>{await new Promise(r=>setTimeout(r,300));
 if(n==="user")return {id:async()=>"u1"};
 if(n==="db")return {collection:(p)=>({doc:(k)=>({
   get:async()=>{const r=await window.__rget(p+"/"+k);return {exists:r!==null,data:()=>r,metadata:{fromCache:false}}},
   set:async(v)=>{await window.__rset(p+"/"+k,v)} })})};
 return null}};
"""
async def answer(pg,n,start_sel):
    await pg.click(start_sel); await pg.wait_for_timeout(200)
    for i in range(n):
        await pg.keyboard.press("1"); await pg.keyboard.press("s"); await pg.keyboard.press("Space"); await pg.wait_for_timeout(80)
        await pg.keyboard.press("ArrowRight"); await pg.wait_for_timeout(80)
async def ls(pg,k):
    v=await pg.evaluate(f"localStorage.getItem('{k}')"); return json.loads(v) if v else None
async def device(b,name,sync=True):
    ctx=await b.new_context()
    if sync:
        await ctx.expose_function("__rget",lambda k: REMOTE.get(k))
        def rset(k,v): REMOTE[k]=v
        await ctx.expose_function("__rset",rset)
        await ctx.add_init_script(MOCK)
    pg=await ctx.new_page(); errs=[]
    pg.on("pageerror",lambda e:errs.append(name+":"+str(e)))
    return ctx,pg,errs
async def main():
    srv=subprocess.Popen([sys.executable,"-m","http.server","8765","-d","/home/user/site"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    await asyncio.sleep(1)
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path=""+__import__("os").environ.get("CHROME","/usr/bin/google-chrome")+"",args=["--no-sandbox"])
        # ---- local-only device
        ctx,pg,errs=await device(b,"L",sync=False)
        await pg.goto(BASE+"palace.html"); await answer(pg,3,"#start")
        print("palace days",(await ls(pg,"saa-palace-v1"))["days"], "nav:",await pg.locator(".saa-nav .fl").text_content())
        await pg.goto(BASE+"resilient.html"); await answer(pg,2,"#startBtn")
        print("res days",(await ls(pg,"saa-palace-resilient-v1"))["days"])
        await pg.goto(BASE+"high-performing.html"); await answer(pg,2,"#start")
        print("hp days",(await ls(pg,"saa-hp-palace-v1"))["days"])
        await pg.goto(BASE+"guide.html#drill"); await pg.wait_for_timeout(200)
        for i in [0,1,3]: await pg.locator("#dopts button").nth(i).click()
        await pg.click("#dcheck"); print("drill",await ls(pg,"saa-8020-drill"))
        await pg.goto(BASE+"index.html"); await pg.wait_for_timeout(400)
        for sel in ["#sNow","#sBest","#sMsg","#ringN","#goalTxt","#pDue","#pNew","#stTotal","#stDays","#todayList","#opened","#decks"]:
            print(sel,"=>",(await pg.locator(sel).text_content()).replace("\n"," | "))
        # inject history: yesterday + 2 days ago, gap at 4 days ago, 5-8 days ago (best 4)
        await pg.evaluate("""()=>{const s=JSON.parse(localStorage.getItem('saa-palace-v1'));const t=SAA.dayKey();
          for(const n of [1,2,5,6,7,8]) s.days[SAA.addDays(t,-n)]=5; localStorage.setItem('saa-palace-v1',JSON.stringify(s));}""")
        await pg.reload(); await pg.wait_for_timeout(300)
        print("streak now",await pg.locator("#sNow").inner_text(),await pg.locator("#sBest").inner_text())
        await pg.click('#goalChips [data-g="10"]'); print("goal",await pg.locator("#ringG").text_content(),await pg.locator("#goalTxt").text_content())
        await pg.screenshot(path="/home/user/tests/home.png",full_page=True)
        # no-today streak: remove today's
        await pg.evaluate("""()=>{for(const k of ['saa-palace-v1','saa-palace-resilient-v1','saa-hp-palace-v1','saa-8020-drill']){const s=JSON.parse(localStorage.getItem(k));delete s.days[SAA.dayKey()];localStorage.setItem(k,JSON.stringify(s))}}""")
        await pg.reload(); await pg.wait_for_timeout(300)
        print("no today:",await pg.locator("#sNow").inner_text(),"|",await pg.locator("#sMsg").inner_text(),"| nav",await pg.locator(".saa-nav .fl").get_attribute("class"))
        print("ERRS",errs); await ctx.close()
        # ---- sync devices
        A,pa,ea=await device(b,"A"); await pa.goto(BASE+"palace.html"); await pa.wait_for_timeout(1500)
        print("A status",await pa.locator(".saa-nav .sy").inner_text())
        await answer(pa,3,"#start"); await pa.wait_for_timeout(2500)
        print("remote keys",sorted(REMOTE.keys()))
        rem=json.loads(REMOTE["data/users/u1/saa-palace-v1"]["v"]); print("remote cards",len(rem["cards"]))
        B,pb,eb=await device(b,"B"); await pb.goto(BASE+"palace.html"); await pb.wait_for_timeout(3000)
        sb=await ls(pb,"saa-palace-v1"); print("B cards after load",len(sb["cards"]) if sb else None, "B today", await pb.locator("#dueN").text_content(), await pb.locator("#newTxt").text_content())
        await answer(pb,2,"#start"); await pb.wait_for_timeout(2500)
        await pa.goto(BASE+"palace.html"); await pa.wait_for_timeout(1000)
        await answer(pa,1,"#start"); await pa.wait_for_timeout(2500)
        await pb.goto(BASE+"index.html"); await pb.wait_for_timeout(2500)
        sb=await ls(pb,"saa-palace-v1"); print("B merged cards",len(sb["cards"]),"days",sb["days"])
        print("B banner",await pb.locator(".saa-banner").count(),"home total",await pb.locator("#stTotal").inner_text(),"status",await pb.locator(".saa-nav .sy").inner_text())
        # reset on A propagates
        await pa.goto(BASE+"palace.html"); await pa.wait_for_timeout(1500)
        await pa.click("#tab-prog"); await pa.click("#reset"); await pa.click("#reset"); await pa.wait_for_timeout(2500)
        print("A after reset",len((await ls(pa,"saa-palace-v1"))["cards"]))
        await pb.goto(BASE+"palace.html"); await pb.wait_for_timeout(2500)
        print("B after A reset",len((await ls(pb,"saa-palace-v1"))["cards"]),"banner",await pb.locator(".saa-banner").count())
        # db unavailable -> local
        C,pc,ec=await device(b,"C",sync=False); await pc.add_init_script("window.claude={use:async()=>null}"); await pc.goto(BASE+"index.html"); await pc.wait_for_timeout(800)
        print("C status",await pc.locator(".saa-nav .sy").inner_text())
        print("ERRS",ea,eb,ec)
        await b.close()
    srv.terminate()
asyncio.run(main())
