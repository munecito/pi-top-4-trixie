# Tests Further (it must be on): runs a small program as the default user, then asks for "root" and for "pi".
# Expected: the program runs as "further", cannot read /home, the boot partition or the hotspot password and cannot sudo; "root" and "pi" do not run.
import asyncio, json, ssl, aiohttp
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
CODE = """import os, pwd, subprocess
print('user', pwd.getpwuid(os.getuid()).pw_name, 'in', os.getcwd())
for p in ['/home/pi', '/home/pi/.ssh', '/boot/firmware', '/etc/default/wifi-ap-sta']:
    try: os.listdir(p) if os.path.isdir(p) else open(p).close(); print(p, 'READABLE')
    except OSError as e: print(p, 'blocked', type(e).__name__)
print('sudo:', subprocess.run(['sudo','-n','id','-u'],capture_output=True,text=True))
"""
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
        for user in [None, "root", "pi"]:
            await run(s, user)
asyncio.run(main())
