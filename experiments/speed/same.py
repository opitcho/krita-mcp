"""Do two builds paint the same pixels? Paints fixed strokes with every brush in a test Krita and prints one checksum for each step.
same.py > a.txt with one build, same.py > b.txt with the other, then diff a.txt b.txt. Never for the Kritas a and p."""
import hashlib,json,math,os,random,sys,time
import bench
W,H=1600,1200
def pixels(doc,layer): return bench.dev(f"d=[d for d in Krita.instance().documents() if d.fileName().endswith({doc!r})][0]\nimport hashlib\nd.waitForDone()\nn=d.nodeByName({layer!r})\nprint(hashlib.sha1(bytes(n.pixelData(0,0,{W},{H}))).hexdigest()[:16] if n else None)").strip()
def strokes(r,n,**more):
    out=[]
    for i in range(n):
        x,y=r.uniform(200,1400),r.uniform(200,1000); kind=i%4
        if kind==0: pts=[[x,y,r.uniform(.2,1)],[x+r.uniform(-.8,.8),y+r.uniform(-.8,.8),r.uniform(.2,1)]]          # one dab
        elif kind==1: pts=[[x+60*math.cos(a/3)+a*9,y+60*math.sin(a/3),.3+.05*a,5*a-20,10,a*30] for a in range(12)]     # a line with pressure, tilt and time
        else: pts=[[800+r.uniform(-150,150),600+r.uniform(-150,150),r.uniform(.3,1)] for _ in range(4)]            # all across each other
        out.append({"points":[[round(v,2) for v in p] for p in pts],"size":round(r.uniform(4,90),1),"color":"#%06x"%r.randrange(2**24),"seed":1+r.randrange(2**30),**more})
    return out
if __name__=="__main__":
    c=bench.Core(); doc=f"same-{int(time.time())}.kra"; c.call("open",path=doc,width=W,height=H)
    names=json.loads(bench.dev("import json\nprint(json.dumps(sorted(Krita.instance().resources('preset'))))")); only=sys.argv[1:]
    for k,name in enumerate(names):
        if only and not any(o in name for o in only): continue
        r=random.Random(k); L=f"b{k}"; say=lambda what: print(f"{name} | {what} | {pixels(doc,L)}",flush=True)
        def draw(s,**a):
            m={"id":f"s{os.getpid()}-{time.time()}","tool":"draw","args":dict(doc=doc,layer=L,strokes=s,**a)}; c.c.sendall(json.dumps(m).encode()+b"\n"); q=json.loads(c.f.readline())
            return q.get("error") or q["ok"]
        first=draw(strokes(r,12,brush=name),replace="all")
        if isinstance(first,str): print(f"{name} | refused | {first[:90]}",flush=True); continue
        say("12 strokes")
        q=draw(strokes(r,6,brush=name,opacity=.5)); say("half opacity" if not isinstance(q,str) else "half opacity refused")
        q=draw(strokes(r,5,brush=name,erase=True)); say("erase" if not isinstance(q,str) else "erase refused")
        q=draw(strokes(r,3,brush=name),replace=first["strokes"][2:5]); say("replace three" if not isinstance(q,str) else "replace refused: "+q[:60])
        q=c.call("undo",doc=doc,layer=L); say("undo")
        q=draw(strokes(r,8,brush=name),brush={"size":33,"color":"#335577"}); say("after undo")
        bench.dev(f"d=[d for d in Krita.instance().documents() if d.fileName().endswith({doc!r})][0]\nn=d.nodeByName({L!r})\nn.remove()")
    bench.dev(f"d=[d for d in Krita.instance().documents() if d.fileName().endswith({doc!r})][0]\nd.setModified(False); d.close()"); f=os.path.expanduser(f"~/programming/krita-mcp.work/drawings-{bench.N}/{doc}"); os.path.exists(f) and os.unlink(f)
