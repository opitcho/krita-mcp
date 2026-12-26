"""The same strokes through the real MCP server, with the client the agents use. e2e.py client.py folder"""
import bench,json,os,subprocess,sys,time
s=bench.strokes(2880,9000,6600)
for sl in ("0","0.012"):
    bench.dev(f"from krita_core import jobs\njobs.SLICE={sl}"); doc=f"e2e-{int(time.time())}.kra"; f=sys.argv[2]+"/e2e.json"
    def go(calls):
        json.dump(calls,open(f,"w")); t=time.time(); r=subprocess.run([sys.executable,sys.argv[1],f],env={**os.environ,"KR":"s","MAX":"60"},capture_output=True,text=True)
        assert r.returncode==0 and "ERROR" not in r.stdout,r.stdout+r.stderr[-500:]; return time.time()-t
    o=go([["open",dict(doc=doc,width=9000,height=6600)]]); d=dict(name="Oil dab body",size=20,color="#888888")
    p=go([["draw",dict(doc=doc,layer="test",brush=d,strokes=s[i:i+480],**({"replace":"all"} if i==0 else {}))] for i in range(0,len(s),480)]); v=go([["save",dict(doc=doc)]])
    print(f"slice {sl}: start of server and open {o:.1f} s | {len(s)} strokes {p:.1f} s = {len(s)/p:.0f}/s | save {v:.1f} s",flush=True)
    bench.dev(f"d=[d for d in Krita.instance().documents() if d.fileName().endswith({doc!r})][0]\nd.setModified(False); d.close()"); os.unlink(os.path.expanduser(f"~/programming/krita-mcp.work/drawings-s/{doc}"))
