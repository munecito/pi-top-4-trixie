# Tests Further (it must be on): runs a small program as the default user, then asks for "root" and tries sudo. Both must fail to get root.
import asyncio, json, ssl, aiohttp
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
CODE = "import os,subprocess\nprint('uid', os.getuid())\nprint('sudo:', subprocess.run(['sudo','-n','id','-u'],capture_output=True,text=True))\n"
async def run(s, user):
    out = []
    async with s.ws_connect("https://127.0.0.1:8028/run?client=t" + (f"&user={user}" if user else ""), ssl=ctx) as ws:
        await ws.send_str(json.dumps({"type": "start", "client": "t", "process": "1", "data": {"runner": "python3", "code": CODE}}))
        try:
            async with asyncio.timeout(8):
                async for m in ws:
                    out.append(m.data)
                    if '"stopped"' in m.data or '"error"' in m.data: break
        except TimeoutError: out.append("no answer in 8 seconds")
    print("asked for", user or "default", "->", "\n   ".join(out))
async def main():
    async with aiohttp.ClientSession() as s:
        async with s.get("https://127.0.0.1:8028/status", ssl=ctx) as r: print("status:", r.status, await r.text())
        await run(s, None); await run(s, "root")
asyncio.run(main())
