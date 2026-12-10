import asyncio,subprocess,json,sys
from playwright.async_api import async_playwright
BASE="http://127.0.0.1:8765/"
async def main():
    srv=subprocess.Popen([sys.executable,"-m","http.server","8765","-d","/home/user/site"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    await asyncio.sleep(1)
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path=""+__import__("os").environ.get("CHROME","/usr/bin/google-chrome")+"",args=["--no-sandbox"])
        ctx=await b.new_context()
        pg=await ctx.new_page(); errs=[]
        pg.on("pageerror",lambda e:errs.append(str(e)))
        pg.on("console",lambda m:errs.append("console:"+m.text) if m.type=="error" else None)
        for f in ["index.html","palace.html","guide.html","mapping.html","resilient.html","high-performing.html"]:
            await pg.goto(BASE+f); await pg.wait_for_timeout(500)
            nav=await pg.locator(".saa-nav nav a").count()
            cur=await pg.locator('.saa-nav [aria-current=page]').all_text_contents()
            st=await pg.locator(".saa-nav .st").text_content()
            print(f,"nav",nav,cur,st)
        # resilient + hp: list buttons
        for f in ["resilient.html","high-performing.html"]:
            await pg.goto(BASE+f); await pg.wait_for_timeout(300)
            print(f, [ (await x.get_attribute("id"), (await x.text_content()).strip()[:30]) for x in await pg.locator("button").all()][:25])
        print("ERRS",errs)
        await b.close()
    srv.terminate()
asyncio.run(main())
