"""Benchmark: real strokes with fixed seeds, sent to a test Krita. Never to the Kritas a and p.
bench.py [W H] [strokes] [extra layers] [batch]   prints strokes/s, time per phase, processor load and a checksum of the pixels"""
import glob,hashlib,json,os,socket,subprocess,sys,time
N=os.environ.get("BENCH_KRITA","s"); assert N not in "ap"
SRC=os.environ.get("BENCH_LAYERS","")      # a folder with stroke lists, "<layer name>.strokes.json"
def dev(code):
    c=socket.socket(socket.AF_UNIX); c.connect(f"/tmp/krita-core-dev-{N}.sock"); c.sendall(json.dumps(code).encode()+b"\n"); return json.loads(c.makefile().readline())
class Core:
    def __init__(s): s.c=socket.socket(socket.AF_UNIX); s.c.connect(f"/tmp/krita-core-{N}.sock"); s.f=s.c.makefile("rb"); s.n=0
    def call(s,tool,**a):
        s.n+=1; id=f"b{os.getpid()}-{s.n}"; m={"id":id,"tool":tool,"args":a}
        while 1:
            s.c.sendall(json.dumps(m).encode()+b"\n"); r=json.loads(s.f.readline())
            if "error" in r: raise SystemExit(f"{tool}: {r['error']}")
            if "ok" in r: return r["ok"]
            m={"id":id+"r","tool":"result","args":{"id":id}}; time.sleep(.2)
TIMERS=r'''
import time
from krita_core import loader,painting,store,history,changes,drawing,jobs
T={}
def gen(mod,name,key):
    f=getattr(mod,name); f=getattr(f,"_plain",f)
    def w(*a,**k):
        t=time.perf_counter(); 
        try: return (yield from f(*a,**k))
        finally: T[key]=T.get(key,0)+time.perf_counter()-t
    w._plain=f; setattr(mod,name,w)
def fun(mod,name,key):
    f=getattr(mod,name); f=getattr(f,"_plain",f)
    def w(*a,**k):
        t=time.perf_counter()
        try: return f(*a,**k)
        finally: T[key]=T.get(key,0)+time.perf_counter()-t
    w._plain=f; setattr(mod,name,w)
gen(painting,"items","1 strokes to items"); gen(loader,"paint","2 painting and placing"); gen(store,"digests","3 checksums (also inside 2)"); gen(changes,"painted","5 changes.painted")
fun(store,"put","4 store strokes"); fun(store,"content","6 read strokes (many)"); fun(painting,"complete","7 complete")
if not hasattr(jobs.Jobs,"_adv"): jobs.Jobs._adv=jobs.Jobs.advance
def adv(self,r):
    t=time.perf_counter(); c=time.thread_time(); jobs.Jobs._adv(self,r); T["0 working in main thread"]=T.get("0 working in main thread",0)+time.perf_counter()-t; T["0 ticks"]=T.get("0 ticks",0)+1
    T["0 processor time of that"]=T.get("0 processor time of that",0)+time.thread_time()-c
jobs.Jobs.advance=adv
'''
def cpu(p):
    t=subprocess.run(["ps","-o","cputime=","-p",str(p)],capture_output=True,text=True).stdout.strip().split(":"); return sum(float(x)*60**i for i,x in enumerate(reversed(t)))
def strokes(n,W,H):
    """Real strokes at real size: from each layer the first ones that lie in a window of the test page."""
    if not SRC: raise SystemExit("Set BENCH_LAYERS to the folder with the stroke lists.")
    out=[]
    for f in ("08 city - far roofs","16 lawn - light","21 trees - crown orange"):
        a=json.load(open(os.path.join(SRC,f+".strokes.json"))); xs=sorted(s["points"][0][0] for s in a); ys=sorted(s["points"][0][1] for s in a)
        x0=max(0,xs[len(xs)//2]-W/2); y0=max(0,ys[len(ys)//2]-H/2)
        inside=[s for s in a if all(0<=p[0]-x0<W and 0<=p[1]-y0<H for p in s["points"])][:n//3]
        out+=[{**s,"points":[[round(p[0]-x0,2),round(p[1]-y0,2),*p[2:]] for p in s["points"]]} for s in inside]
    return [{**s,"seed":1000+i} for i,s in enumerate(out)]
if __name__=="__main__":
    a=[int(x) for x in sys.argv[1:]]; W,H=(a+[4500,3300])[:2] if len(a)>1 else (4500,3300); n=a[2] if len(a)>2 else 1440; extra=a[3] if len(a)>3 else 0; batch=a[4] if len(a)>4 else 480
    doc=f"bench-{int(time.time())}.kra"; c=Core(); e=dev(TIMERS+"\nprint('timers')"); assert "timers" in e,e
    dev(f"import gc\nfrom krita_core import listen\n[o.timer.setInterval({os.environ.get('TICK','5')}) for o in gc.get_objects() if type(o) is listen.Core]")
    dev(f"jobs.SLICE={os.environ.get('SLICE','0.012')}")
    c.call("open",path=doc,width=W,height=H); g="#d8c8a8"
    for i in range(extra+1): c.call("draw",doc=doc,layer=f"ground {i}",strokes=[dict(points=[[0,0],[W,0],[W,H],[0,H]],fill=g)],replace="all")
    s=strokes(n,W,H); dev("T.clear()\nif 'L' in globals(): L['d']=[]; L['last']=None"); pid=int(open(os.path.expanduser(f"~/programming/krita-mcp.work/logs/krita-{N}.pid")).read()); t=time.time(); u=cpu(pid)
    if os.environ.get("SAMPLE"): subprocess.Popen(["sample",str(pid),os.environ.get("SAMPLE_SECONDS","3"),"1","-file",os.environ["SAMPLE"]],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)     # where the time goes, in all threads
    for i in range(0,len(s),batch): c.call("draw",doc=doc,layer="test",brush=dict(name="Oil dab body",size=20,color="#888888"),strokes=s[i:i+batch],**({"replace":"all"} if i==0 else {}))
    t=time.time()-t; u=cpu(pid)-u; dev("if 'L' in globals(): LD=list(L['d'])")      # lat.py: how long the window had to wait
    print(f"{W}x{H}, {extra+2} layers, {len(s)} strokes, batches of {batch}: {t:.1f} s, {len(s)/t:.0f} strokes/s, load {100*u/t:.0f} % of one core, {u:.2f} s of processor")
    print(dev("for k in sorted(T): print('   ',k,round(T[k],2))"),end="")
    print("    pixels",dev(f"d=[d for d in Krita.instance().documents() if d.fileName().endswith({doc!r})][0]\nimport hashlib\nd.waitForDone()\nprint(hashlib.sha1(d.nodeByName('test').pixelData(0,0,{W},{H})).hexdigest()[:16])"),end="")
    # what the user sees must be up to date as well: the picture as Krita has it, and after Krita mixed all layers again
    print("    picture",dev(f"a=hashlib.sha1(d.pixelData(0,0,{W},{H})).hexdigest()[:16]\nd.refreshProjection()\nb=hashlib.sha1(d.pixelData(0,0,{W},{H})).hexdigest()[:16]\nprint(a,'and the same when mixed again' if a==b else 'BUT '+b+' WHEN MIXED AGAIN')"),end="")
    print("    painted area",dev("b=d.nodeByName('test').bounds(); print(b.x(),b.y(),b.width(),b.height())"),end="")
    if os.environ.get("PNG"): dev(f"d.setBatchmode(True); d.refreshProjection(); d.thumbnail({W//3},{H//3}).save({os.environ['PNG']!r})")
    dev("d.setModified(False); d.close()"); f=os.path.expanduser(f"~/programming/krita-mcp.work/drawings-{N}/{doc}"); os.path.exists(f) and os.unlink(f)
