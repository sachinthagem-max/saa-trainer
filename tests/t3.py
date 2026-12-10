import asyncio,subprocess,json,sys
from playwright.async_api import async_playwright
BASE="http://127.0.0.1:8765/"
async def main():
    srv=subprocess.Popen([sys.executable,"-m","http.server","8765","-d","/home/user/site"],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    await asyncio.sleep(1)
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path=""+__import__("os").environ.get("CHROME","/usr/bin/google-chrome")+"",args=["--no-sandbox"])
        ctx=await b.new_context(); pg=await ctx.new_page(); errs=[]; bad=[]
        pg.on("pageerror",lambda e:errs.append(str(e)))
        pg.on("response",lambda r: bad.append(r.url) if r.status>=400 else None)
        await pg.goto(BASE+"mapping.html"); await pg.wait_for_timeout(400)
        print("mapping rows",await pg.locator("tbody tr").count(), "visible text sample", (await pg.locator("main, body").first.inner_text())[:0])
        inp=pg.locator("input[type=search], input").first; await inp.fill("Glacier"); await pg.wait_for_timeout(300)
        print("mapping after search visible rows",await pg.locator("tbody tr:not([hidden])").count())
        await pg.goto(BASE+"guide.html"); await pg.wait_for_timeout(300)
        await pg.click("#next"); await pg.click("#next"); print("guide pass",await pg.locator("#pn").text_content(),"x",await pg.locator(".popt li.x").count())
        await pg.fill("#q","UDP"); print("guide map",await pg.locator("#mapN").text_content())
        await pg.goto(BASE+"palace.html"); await pg.wait_for_timeout(300)
        for t in ["tab-walk","tab-drill","tab-mech","tab-prog"]:
            await pg.click("#"+t); await pg.wait_for_timeout(150)
        print("palace mech buttons",await pg.locator(".mech .ctl button").count(),"pairs",await pg.locator("#psel option").count())
        await pg.click("#tab-mech"); await pg.locator('.mech[data-m="dr"] [data-a=play]').click(); await pg.wait_for_timeout(2600)
        print("dr quiz visible",await pg.locator('.mech[data-m="dr"] .qz').is_visible())
        for f,tabs in [("resilient.html",["tab-walk","tab-drill","tab-mechanisms","tab-progress"]),("high-performing.html",["t-walk","t-con","t-mech","t-prog"])]:
            await pg.goto(BASE+f); await pg.wait_for_timeout(300)
            for t in tabs: await pg.click("#"+t); await pg.wait_for_timeout(150)
            print(f,"tabs ok")
        for w,f in [(390,"index.html"),(390,"palace.html"),(390,"mapping.html"),(1280,"palace.html")]:
            await pg.set_viewport_size({"width":w,"height":900}); await pg.goto(BASE+f); await pg.wait_for_timeout(400)
            sw=await pg.evaluate("document.documentElement.scrollWidth"); print(f,w,"scrollWidth",sw)
            await pg.screenshot(path=f"/home/user/tests/{w}-{f}.png")
        # dark theme
        await pg.set_viewport_size({"width":1280,"height":1000}); await pg.goto(BASE+"index.html"); await pg.evaluate("document.documentElement.dataset.theme='dark'"); await pg.wait_for_timeout(200); await pg.screenshot(path="/home/user/tests/dark-index.png")
        print("ERRS",errs,"BAD",bad)
        # slow db: data arrives after timeout
        ctx2=await b.new_context(); 
        REM={"data/users/u1/saa-palace-v1":{"v":json.dumps({"v":1,"cards":{"SEC-0":{"box":2,"due":"2026-12-11","n":1,"ok":1,"last":"2026-12-10"}},"days":{"2026-12-09":4},"walk":{}}),"r":0,"t":1}}
        await ctx2.expose_function("__rget",lambda k: REM.get(k))
        await ctx2.expose_function("__rset",lambda k,v: REM.__setitem__(k,v))
        await ctx2.add_init_script("""window.claude={use:async(n)=>{await new Promise(r=>setTimeout(r,4500));
 if(n==="user")return {id:async()=>"u1"};
 if(n==="db")return {collection:(p)=>({doc:(k)=>({get:async()=>{const r=await window.__rget(p+"/"+k);return {exists:r!==null,data:()=>r,metadata:{fromCache:false}}},set:async(v)=>{await window.__rset(p+"/"+k,v)}})})};return null}};""")
        p2=await ctx2.new_page(); e2=[]; p2.on("pageerror",lambda e:e2.append(str(e)))
        await p2.goto(BASE+"palace.html"); await p2.wait_for_timeout(3500); print("slow: booted before sync, new:",await p2.locator("#newTxt").text_content())
        await p2.wait_for_timeout(4000); print("slow: after sync, new:",await p2.locator("#newTxt").text_content(),"status",await p2.locator(".saa-nav .sy").inner_text())
        await p2.goto(BASE+"index.html"); await p2.wait_for_timeout(6000); print("slow home streak",await p2.locator("#sNow").text_content(),"best",await p2.locator("#sBest").text_content())
        # failing set
        ctx3=await b.new_context(); await ctx3.add_init_script("""window.claude={use:async(n)=>{if(n==="user")return {id:async()=>"u9"};
 if(n==="db")return {collection:(p)=>({doc:(k)=>({get:async()=>({exists:false,data:()=>null,metadata:{fromCache:false}}),set:async(v)=>{throw new Error('denied')}})})};return null}};""")
        p3=await ctx3.new_page(); e3=[]; p3.on("pageerror",lambda e:e3.append(str(e)))
        await p3.goto(BASE+"palace.html"); await p3.wait_for_timeout(2500); print("fail-set status",await p3.locator(".saa-nav .sy").inner_text(),"rooms",await p3.locator(".room").count())
        print("ERRS2",e2,e3)
        await b.close()
    srv.terminate()
asyncio.run(main())
