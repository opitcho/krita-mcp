"""Is the picture that the user sees up to date after every call, also below a blur, a multiply layer and inside a folder?
stack.py prints one line for each step: the checksum of the picture as Krita has it, and whether it is the same after Krita
mixed all layers again. Run it with two builds and compare the lines. Never for the Kritas a and p."""
import json,os,random,sys,time
import bench,same
W,H=same.W,same.H
SETUP=r'''
import hashlib
from krita import Krita, InfoObject, Selection
d=[d for d in Krita.instance().documents() if d.fileName().endswith(%r)][0]
root=d.rootNode()
g=d.createGroupLayer("folder"); root.addChildNode(g,None)
p=d.createNode("in folder","paintlayer"); g.addChildNode(p,None)
f=Krita.instance().filter("gaussian blur"); c=f.configuration(); c.setProperty("horizRadius",12); c.setProperty("vertRadius",12); f.setConfiguration(c)
s=Selection(); s.select(0,0,%d,%d,255)
fl=d.createFilterLayer("blur",f,s); root.addChildNode(fl,None)
m=d.createNode("multiply","paintlayer"); m.setBlendingMode("multiply"); root.addChildNode(m,None)
m.setPixelData(bytes([200,180,255,255])*(300*300),500,300,300,300)
d.refreshProjection(); d.waitForDone()
def pic():
    d.waitForDone(); a=hashlib.sha1(bytes(d.pixelData(0,0,%d,%d))).hexdigest()[:16]; d.refreshProjection(); d.waitForDone(); b=hashlib.sha1(bytes(d.pixelData(0,0,%d,%d))).hexdigest()[:16]
    return a+(" same when mixed again" if a==b else " BUT "+b+" WHEN MIXED AGAIN")
print("made")
'''
if __name__=="__main__":
    c=bench.Core(); doc=f"stack-{int(time.time())}.kra"; c.call("open",path=doc,width=W,height=H); r=random.Random(5)
    c.call("draw",doc=doc,layer="ground",strokes=[dict(points=[[0,0],[W,0],[W,H],[0,H]],fill="#d8c8a8")])
    assert "made" in bench.dev(SETUP%(doc,W,H,W,H,W,H))
    def draw(layer,s,**a):
        m={"id":f"k{os.getpid()}-{time.time()}","tool":"draw","args":dict(doc=doc,layer=layer,strokes=s,**a)}; c.c.sendall(json.dumps(m).encode()+b"\n"); q=json.loads(c.f.readline()); return q.get("error") or q["ok"]
    say=lambda what: print(what,"|",bench.dev("print(pic())").strip(),flush=True)
    for layer,brush in (("folder/in folder","b) Basic-5 Size"),("ground","Oil dab body"),("under","c) Pencil-3 Large 4B")):
        first=draw(layer,same.strokes(r,40,brush=brush)); say(f"{layer}: 40 strokes")
        draw(layer,same.strokes(r,10,brush=brush,erase=True)); say(f"{layer}: erase")
        q=draw(layer,same.strokes(r,3,brush=brush),replace=first["strokes"][-5:-2]); say(f"{layer}: replace three" if not isinstance(q,str) else f"{layer}: replace refused")
        c.call("undo",doc=doc,layer=layer); say(f"{layer}: undo")
        draw(layer,[{"points":[[300,300],[900,320],[800,800]],"fill":"#aa3322","soften":8}]+same.strokes(r,5,brush=brush)); say(f"{layer}: a fill and strokes")
        draw(layer,same.strokes(r,6,brush=brush),replace="all"); say(f"{layer}: replace all")
    bench.dev("d.setModified(False); d.close()"); f=os.path.expanduser(f"~/programming/krita-mcp.work/drawings-{bench.N}/{doc}"); os.path.exists(f) and os.unlink(f)
