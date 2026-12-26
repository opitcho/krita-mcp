"""Washes, wet in wet, waiting, drying, tilting and lifting: do two builds paint the same?"""
import os,time
import bench,same
if __name__=="__main__":
    c=bench.Core(); doc=f"watermore-{int(time.time())}.kra"; c.call("open",path=doc,width=same.W,height=same.H); W={"name":"w) Watercolour","size":70}
    sky=dict(points=[[100,100],[1500,100],[1500,800],[100,800]],straight=True,fill="#86abcf",pigment=1,seed=5)
    s=[sky,dict(points=[[200,300,.8],[800,240],[1400,320,.7]],color="#2a4a9a",seed=6),{"wait":60},dict(points=[[600,500],[608,504]],pigment=0,wet=3,seed=8),{"tilt":[0,8]},{"wait":40},
       dict(points=[[300,650],[1200,700]],color="#c0392b",wet=.3,seed=7),{"dry":True},dict(points=[[400,900],[1300,420]],color="#3f7a4a",seed=9)]
    say=lambda what: print(what,"|",same.pixels(doc,"a"),flush=True)
    c.call("draw",doc=doc,layer="a",brush=W,strokes=s,replace="all"); say("wash, wet in wet, wait, tilt, dry")
    c.call("draw",doc=doc,layer="a",brush=W,strokes=[dict(points=[[500,300],[900,600]],erase=True,seed=10)]); say("lifting, second call")
    c.call("undo",doc=doc,layer="a"); say("undo")
    bench.dev(f"d=[d for d in Krita.instance().documents() if d.fileName().endswith({doc!r})][0]\nd.setModified(False); d.close()")
    f=os.path.expanduser(f"~/programming/krita-mcp.work/drawings-{bench.N}/{doc}"); os.path.exists(f) and os.unlink(f)
