import asyncio,subprocess,sys,json
from playwright.async_api import async_playwright
B="http://127.0.0.1:8765/"
async def main():
    srv=subprocess.Popen([sys.executable,"-m","http.server","8765","-d","/home/user/site"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    await asyncio.sleep(1)
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path=""+__import__("os").environ.get("CHROME","/usr/bin/google-chrome")+"",args=["--no-sandbox"])
        errs=[]
        c1=await b.new_context(accept_downloads=True);pg=await c1.new_page();pg.on("pageerror",lambda e:errs.append(str(e)))
        await pg.goto(B+"exam.html");await pg.wait_for_selector("#quick");await pg.click("#quick");await pg.wait_for_selector(".opt")
        for i in range(3):
            await pg.locator(".opt").first.click()
            if await pg.locator("#check").is_enabled(): await pg.click("#check")
            else:
                await pg.locator(".opt").nth(1).click(); await pg.click("#check")
            await pg.click("#nextq")
        await pg.goto(B+"index.html");await pg.wait_for_timeout(500)
        print("note:",await pg.locator("#saveNote").text_content())
        async with pg.expect_download() as d: await pg.click("#exportBtn")
        dl=await d.value; path="/home/user/tests/exp.json"; await dl.save_as(path)
        o=json.load(open(path)); print("export keys",list(o["data"]), dl.suggested_filename)
        c2=await b.new_context();pg2=await c2.new_page();pg2.on("pageerror",lambda e:errs.append(str(e)))
        await pg2.goto(B+"index.html");await pg2.wait_for_timeout(400)
        await pg2.set_input_files("#importFile",path);await pg2.wait_for_timeout(500)
        print("import:",await pg2.locator("#ioMsg").text_content(),"| today:",await pg2.locator("#todayList").text_content(),"| streak",await pg2.locator("#sNow").text_content())
        await pg2.set_input_files("#importFile",path);await pg2.wait_for_timeout(300)
        print("re-import:",await pg2.locator("#ioMsg").text_content())
        open("/home/user/tests/bad.json","w").write('{"x":1}')
        await pg2.set_input_files("#importFile","/home/user/tests/bad.json");await pg2.wait_for_timeout(300)
        print("bad:",await pg2.locator("#ioMsg").text_content())
        print("ERRS",errs)
    srv.terminate()
asyncio.run(main())
