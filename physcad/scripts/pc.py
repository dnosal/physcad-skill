"""Call PhysCAD MCP tools over HTTP when this session has no mcp__physcad__ tools
(server registered after the session started). Same tool names and arguments as the MCP tools.
Usage: pc.py TOOL 'JSON_ARGS' [TOOL 'JSON_ARGS' ...]   ('@file.json' reads args from a file)
Env: PC_URL (default http://127.0.0.1:47173/mcp; headless instance e.g. :47174), PC_MAX (chars printed per result, default 3000), PC_IMG (path prefix for images from view_capture).
Long calls (save, export, drawings): run with a Bash timeout of ~300 s."""
import json, os, sys, urllib.request
URL = os.environ.get("PC_URL", "http://127.0.0.1:47173/mcp"); sid = None; MAX = int(os.environ.get("PC_MAX", "3000"))
def rpc(body, timeout=600):
    global sid
    h = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    if sid: h["Mcp-Session-Id"] = sid
    r = urllib.request.urlopen(urllib.request.Request(URL, json.dumps(body).encode(), h), timeout=timeout)
    sid = r.headers.get("Mcp-Session-Id") or sid
    t = r.read().decode()
    if not t.strip(): return None
    if t.lstrip().startswith("{"): return json.loads(t)
    for line in t.splitlines():
        if line.startswith("data:"):
            m = json.loads(line[5:])
            if "id" in m: return m
rpc({"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"claude-code-http","version":"0"}}})
rpc({"jsonrpc":"2.0","method":"notifications/initialized"})
a = sys.argv[1:]; i = 0; n = 10
while i < len(a):
    name = a[i]; arg = a[i+1] if i+1 < len(a) else "{}"; i += 2
    if arg.startswith("@"): arg = open(arg[1:]).read()
    r = rpc({"jsonrpc":"2.0","id":n,"method":"tools/call","params":{"name":name,"arguments":json.loads(arg)}}); n += 1
    if "error" in r: print(f"## {name} RPC-ERROR {r['error']}"); continue
    res = r["result"]; txt = "\n".join(c.get("text","") for c in res.get("content",[]) if c.get("type")=="text")
    imgs = [c for c in res.get("content",[]) if c.get("type")=="image"]
    for k, im in enumerate(imgs):
        import base64; p = os.environ.get("PC_IMG", os.path.join(os.getcwd(), "physcad_view")) + f"_{k}.png"
        open(p, "wb").write(base64.b64decode(im["data"])); txt += f"\n[image saved {p}]"
    print(f"## {name}{' ERROR' if res.get('isError') else ''}\n{txt[:MAX]}")
