"""The settings that one oil stroke can have for itself: do two builds paint the same, and does a setting stay with its own stroke?"""
import json,os,random,sys,time
import bench,same
if __name__=="__main__":
    c=bench.Core(); doc=f"oilmore-{int(time.time())}.kra"; c.call("open",path=doc,width=same.W,height=same.H); r=random.Random(4)
    own=[{},{"taper":.8,"round":1},{"load":.35},{"colors":["#aa3322","#22aa55"]},{"opacity":.5},{"grain":.7,"relief":1.5},{}]
    s=[{**one,"brush":"o) Oil","size":60,**own[i%len(own)]} for i,one in enumerate(same.strokes(r,21))]
    c.call("draw",doc=doc,layer="a",strokes=s,replace="all"); print("oil settings, one call |",same.pixels(doc,"a"))
    c.call("draw",doc=doc,layer="a",strokes=[{**one,"brush":"o) Oil","size":50} for one in same.strokes(r,5)]); print("second call on top |",same.pixels(doc,"a"))
    c.call("undo",doc=doc,layer="a"); print("undo |",same.pixels(doc,"a"))
    bench.dev(f"d=[d for d in Krita.instance().documents() if d.fileName().endswith({doc!r})][0]\nd.setModified(False); d.close()")
    f=os.path.expanduser(f"~/programming/krita-mcp.work/drawings-{bench.N}/{doc}"); os.path.exists(f) and os.unlink(f)
