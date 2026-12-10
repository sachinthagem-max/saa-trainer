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
async def _answer(pg,n,start_sel):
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
Q=json.load(open("/home/user/site/questions.json"));QI={q["id"]:q for q in Q}
def ok(c): print(("PASS " if c[1] else "FAIL ")+c[0])
async def cur(pg):
    return await pg.evaluate("()=>{const a=JSON.parse(localStorage.getItem('saa-exam-active'));return a?{id:a.qs[a.i].id,ord:a.qs[a.i].ord,i:a.i,n:a.qs.length}:null}")
async def pick(pg,right=True):
    c=await cur(pg);q=QI[c["id"]]
    want=q["a"] if right else [i for i in range(len(q["o"])) if i not in q["a"]][:len(q["a"])]
    for oi in want: await pg.click(f'.opt[data-oi="{oi}"]')
    return c
async def main():
    srv=subprocess.Popen([sys.executable,"-m","http.server","8765","-d","/home/user/site"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    await asyncio.sleep(1)
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path=""+__import__("os").environ.get("CHROME","/usr/bin/google-chrome")+"",args=["--no-sandbox"])
        ctx,pg,errs=await device(b,"A")
        pg.on("console",lambda m:print("CON",m.text))
        await pg.goto(BASE+"exam.html"); await pg.wait_for_timeout(5000); print("APP",(await pg.locator("#app").text_content())[:200],errs); await pg.wait_for_selector("#mock")
        ok(("nav has Exam mode current", await pg.locator('.saa-nav a[aria-current="page"]').text_content()=="Exam mode"))
        # quick 10: SEC domain
        await pg.click('#qd [data-d="SEC"]'); await pg.click("#quick"); await pg.wait_for_selector(".opt")
        doms=set();multi_seen=False
        for k in range(10):
            c=await cur(pg);q=QI[c["id"]];doms.add(q["d"])
            right = k%3!=0
            await pick(pg,right)
            if len(q["a"])>1: multi_seen=True
            await pg.click("#check"); await pg.wait_for_selector(".feedback")
            fb=await pg.locator(".feedback h3").text_content()
            if fb!=("Right" if right else "Not quite"): print("feedback mismatch",c["id"],fb,right)
            await pg.click("#nextq")
        ok(("quick 10 all SEC",doms=={"SEC"}))
        st=await ls(pg,"saa-exam-v1")
        ok(("10 cards recorded",len(st["cards"])==10)); ok(("days=10",list(st["days"].values())==[10]))
        nm=len([m for m in st["missed"].values() if not m["g"]])
        ok(("4 missed",nm==4)); print("lobby back:",await pg.locator("#mock").count())
        # mistake deck: graduate one question after 3 rights
        target=[k for k,m in st["missed"].items()][0]
        for rnd in range(3):
            await pg.click("#missed"); await pg.wait_for_selector(".opt")
            while True:
                c=await cur(pg)
                await pick(pg, True if c["id"]==target else (rnd!=1))   # round 2: miss others
                await pg.click("#check"); await pg.wait_for_selector(".feedback")
                if c["i"]+1>=c["n"]: await pg.click("#nextq"); break
                await pg.click("#nextq")
            m=(await ls(pg,"saa-exam-v1"))["missed"]
            print("round",rnd+1,"target",m[target], "open",len([x for x in m.values() if not x["g"]]))
        m=(await ls(pg,"saa-exam-v1"))["missed"]
        ok(("target graduated",m[target]["g"]>0 and m[target]["s"]==3))
        # hub
        await pg.goto(BASE+"index.html"); await pg.wait_for_timeout(500)
        for sel in ["#mOpen","#rScore","#rNote","#rGateTxt","#goMissed","#rDoms","#todayList","#sNow"]:
            print(sel,"=>",(await pg.locator(sel).text_content()).strip()[:200])
        await pg.screenshot(path="hub_exam.png",full_page=True)
        # #d- link starts quick
        await pg.click('#rDoms a[href="exam.html#d-COST"]'); await pg.wait_for_selector(".opt")
        c=await cur(pg); ok(("#d-COST starts COST quick",QI[c["id"]]["d"]=="COST" and await pg.evaluate("location.hash")==""))
        await pg.click("#finish"); await pg.wait_for_selector("#mock")
        # mock
        await pg.click("#mock"); await pg.click("#dlgR .btn.pri"); await pg.wait_for_selector("#time")
        a=await pg.evaluate("JSON.parse(localStorage.getItem('saa-exam-active'))")
        from collections import Counter
        cnt=Counter(QI[x["id"]]["d"] for x in a["qs"])
        ok(("65 qs quota",len(a["qs"])==65 and cnt=={"SEC":20,"RES":17,"HP":15,"COST":13}))
        ok(("unique",len(set(x["id"] for x in a["qs"]))==65))
        ok(("fresh first (65 fresh)",a["fresh"]==65))
        print("time",await pg.locator("#time").text_content(),"|",await pg.locator("#pace").text_content())
        # answer 50 right, 5 wrong, leave 10 blank; flag 2
        for i in range(55):
            await pick(pg,i<50)
            if i in (3,7): await pg.keyboard.press("f")
            await pg.keyboard.press("ArrowRight")
        ok(("grid flags",await pg.locator(".g.flag").count()==2))
        await pg.click("#toFlag"); c=await cur(pg); ok(("next flagged goes to 3/7",c["i"] in (3,7)))
        await pg.click("#toBlank"); c=await cur(pg); ok(("next blank >=55",c["i"]>=55))
        # pause
        await pg.click("#pause"); t1=await pg.locator("#time").text_content(); await pg.wait_for_timeout(2200); t2=await pg.locator("#time").text_content()
        ok(("paused clock frozen",t1==t2)); await pg.click("#pause")
        # reload -> lobby with resume
        await pg.reload(); await pg.wait_for_selector("#resume")
        print("resume card:",await pg.locator(".mode").first.text_content())
        ok(("mock disabled during active",await pg.locator("#mock").is_disabled()))
        await pg.click("#resume"); await pg.wait_for_selector("#time")
        # slow nudge
        await pg.evaluate("()=>{}")
        await pg.click("#finish"); print("dlg:",await pg.locator("#dlgP").text_content()); await pg.click("#dlgR .btn.pri")
        await pg.wait_for_selector(".score")
        print("score:",(await pg.locator(".score").text_content()))
        st=await ls(pg,"saa-exam-v1"); att=list(st["attempts"].values())[-1]
        ok(("mock 50/65",att["correct"]==50 and att["pct"]==77 and att["scaled"]==round(100+900*50/65)))
        await pg.click('#rf [data-f="wrong"]'); ok(("wrong filter 15",await pg.locator("details.rv").count()==15))
        await pg.click('#rf [data-f="flag"]'); ok(("flag filter 2",await pg.locator("details.rv").count()==2))
        await pg.locator("details.rv summary").first.click(); await pg.screenshot(path="result.png",full_page=False)
        # timer expiry: start mock, set endsAt in past, reload
        await pg.click("#toLobby"); await pg.click("#mock"); await pg.click("#dlgR .btn.pri"); await pg.wait_for_selector("#time")
        a=await pg.evaluate("JSON.parse(localStorage.getItem('saa-exam-active'))")
        ok(("second mock prefers fresh",a["fresh"]==65))
        await pick(pg,True)
        await pg.goto(BASE+"mapping.html"); await pg.wait_for_timeout(300)
        await pg.evaluate("()=>{const a=JSON.parse(localStorage.getItem('saa-exam-active'));a.endsAt=Date.now()+1500;localStorage.setItem('saa-exam-active',JSON.stringify(a))}")
        await pg.goto(BASE+"exam.html"); await pg.wait_for_selector("#resume"); await pg.click("#resume"); await pg.wait_for_timeout(3000)
        ok(("time-up auto submit", await pg.locator(".score").count()==1))
        await pg.click("#toLobby"); await pg.click("#mock"); await pg.click("#dlgR .btn.pri"); await pg.wait_for_selector("#time")
        await pg.goto(BASE+"mapping.html"); await pg.wait_for_timeout(300)
        await pg.evaluate("()=>{const a=JSON.parse(localStorage.getItem('saa-exam-active'));a.endsAt=Date.now()-5000;localStorage.setItem('saa-exam-active',JSON.stringify(a))}")
        await pg.goto(BASE+"exam.html"); await pg.wait_for_timeout(1500)
        ok(("expired while away -> results on load", await pg.locator(".score").count()==1))
        print("timeup text:",(await pg.locator("#app").text_content())[:160])
        st=await ls(pg,"saa-exam-v1"); print("mocks",len(st["attempts"]),"days",st["days"],"open",len([x for x in st["missed"].values() if not x["g"]]))
        await pg.wait_for_timeout(2500)
        ok(("remote has exam key", any(k.endswith("saa-exam-v1") for k in REMOTE)))
        # device B merges
        ctx2,pg2,errs2=await device(b,"B")
        await pg2.goto(BASE+"index.html"); await pg2.wait_for_timeout(1500)
        print("B hub mOpen",await pg2.locator("#mOpen").text_content(),"score",await pg2.locator("#rScore").text_content(),"today",await pg2.locator("#todayList").text_content())
        # B answers a quick 10; A meanwhile had data; merge
        await pg2.goto(BASE+"exam.html"); await pg2.wait_for_selector("#quick"); await pg2.click("#quick"); await pg2.wait_for_selector(".opt")
        await pick(pg2,True); await pg2.click("#check"); await pg2.wait_for_timeout(2500)
        stB=await ls(pg2,"saa-exam-v1"); stA=await ls(pg,"saa-exam-v1")
        await pg.goto(BASE+"index.html"); await pg.wait_for_timeout(1500); stA2=await ls(pg,"saa-exam-v1")
        ok(("A sees B's answer",sum(stA2["days"].values())==sum(stB["days"].values()) and len(stA2["cards"])==len(stB["cards"])))
        print("A days",stA["days"],"->",stA2["days"],"B",stB["days"])
        # mobile + dark
        for w in (390,):
            await pg2.set_viewport_size({"width":w,"height":800})
            for u in ["exam.html","index.html"]:
                await pg2.goto(BASE+u); await pg2.wait_for_timeout(800)
                ov=await pg2.evaluate("document.documentElement.scrollWidth-innerWidth"); ok((f"{u} no overflow @390 ({ov})",ov<=0))
            await pg2.goto(BASE+"exam.html"); await pg2.wait_for_selector("#resume"); await pg2.click("#resume"); await pg2.wait_for_selector(".opt")
            ov=await pg2.evaluate("document.documentElement.scrollWidth-innerWidth"); ok((f"run no overflow ({ov})",ov<=0))
            await pg2.screenshot(path="run_mobile.png",full_page=True)
        ctx3=await b.new_context(color_scheme="dark");pg3=await ctx3.new_page();e3=[];pg3.on("pageerror",lambda e:e3.append(str(e)))
        await pg3.goto(BASE+"exam.html"); await pg3.wait_for_selector("#mock"); await pg3.screenshot(path="exam_dark.png",full_page=True)
        print("ERRS",errs,errs2,e3)
    srv.terminate()
asyncio.run(main())
