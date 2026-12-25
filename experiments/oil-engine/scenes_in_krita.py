# SPDX-License-Identifier: GPL-3.0-or-later
# Runs inside a test Krita. Set OUT first. Paints the scenes with Krita's Thickpaint and with our engine, and measures the time.
call(lib.core_oil_engine)
def dense(p, given):
    s=[0]; [s.append(s[-1]+math.dist(a,b)) for a,b in zip(p,p[1:])]; n=max(2,int(s[-1]/2)); out=[]; i=0
    for k in range(n+1):
        t=s[-1]*k/n
        while i<len(p)-2 and s[i+1]<t: i+=1
        f=(t-s[i])/max(1e-6,s[i+1]-s[i]); u=k/n
        if given: g=u*(len(given)-1); j=min(int(g),len(given)-2); pr=given[j]+(given[j+1]-given[j])*(g-j)
        else: pr=.78 if u<.62 else .78-.68*((u-.62)/.38)**1.3
        out.append([p[i][0]+(p[i+1][0]-p[i][0])*f,p[i][1]+(p[i+1][1]-p[i][1])*f,pr,0,0,t*4])
    return out
for name,w,h in (("five",1536,1024),("pear",1800,490),("field",1100,760)):
    scene=json.load(open(f"{OUT}/{name}.json"))
    for way,preset in (("thickpaint","m) RGBA 02 Thickpaint"),("oil","Oil paint experiment")):
        d,l=newdoc(w,h); t=time.time()
        for n in dict.fromkeys(s.get("layer") for s in scene):          # the ground has a layer of its own
            l=d.createNode(str(n),"paintlayer"); d.rootNode().addChildNode(l,None); d.waitForDone()
            r=paint(d,l,[stroke(dense(s["path"],s.get("pressure")),preset=preset,size=s["size"],color=s["color"],seed=s["seed"]) for s in scene if s.get("layer")==n]); d.waitForDone()
        print(name,way,len(scene),"strokes",f"{(time.time()-t)/len(scene)*1000:.0f} ms each",r.get("error","")); d.refreshProjection(); d.waitForDone(); d.exportImage(f"{OUT}/{name}-{way}.png",InfoObject()); d.setModified(False); d.close()
