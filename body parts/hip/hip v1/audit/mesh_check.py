"""Cycloid profile check: drawn discs vs the ideal pin-cycloid, and a meshing sweep.

Run with a CadQuery/OCP python:  python mesh_check.py <step>
Step 1 (prof.py part) slices each disc at mid-thickness and samples its outline.
Step 2 compares it with the ideal profile and sweeps the input through 3 lobe
pitches, reporting the smallest pin-to-profile gap (negative = interference).
"""
import sys, math
import numpy as np
import cadquery as cq
shp=cq.importers.importStep(sys.argv[1])
S=shp.solids().vals()
out={}
for i in [35,36,51,52]:
    s=S[i]; bb=s.BoundingBox(); zm=(bb.zmin+bb.zmax)/2
    sec=s.intersect(cq.Solid.makeBox(300,300,0.01,pnt=cq.Vector(-150,-150,zm)))
    # take the face at top of slab
    best=None
    for f in sec.Faces():
        if abs(f.normalAt().z)>0.99 and abs(f.Center().z-zm-0.01)<1e-3: best=f
    w=best.outerWire()
    pts=[]
    for e in w.Edges():
        L=e.Length(); n=max(4,int(L/0.02))
        for k in range(n):
            p=e.positionAt(k/n); pts.append((p.x,p.y))
    inner=[]
    for iw in best.innerWires():
        c=iw.Center(); 
        r=max(math.hypot(v.X-c.x,v.Y-c.y) for v in iw.Vertices()) if iw.Vertices() else 0
        inner.append((c.x,c.y,iw.Length()/math.pi))
    out[i]=dict(z=zm,pts=pts,holes=inner)
    print(i,len(pts),inner)
P={str(k):v for k,v in out.items()}
def ideal(e,Zp,Rp,rp,n=20000):
    N=Zp-1; t=np.linspace(0,2*math.pi,n,endpoint=False)
    # standard cycloid equidistant (pin ring fixed), disc frame
    x=Rp*np.cos(t)-e*np.cos(Zp*t); y=Rp*np.sin(t)-e*np.sin(Zp*t)
    dx=-Rp*np.sin(t)+e*Zp*np.sin(Zp*t); dy=Rp*np.cos(t)-e*Zp*np.cos(Zp*t)
    L=np.hypot(dx,dy); nx=dy/L; ny=-dx/L
    # offset inward by rp
    X=x-rp*nx; Y=y-rp*ny
    if np.mean(np.hypot(X,Y))>np.mean(np.hypot(x,y)): X=x+rp*nx; Y=y+rp*ny
    # curvature radius of theoretical curve
    ddx=-Rp*np.cos(t)+e*Zp*Zp*np.cos(Zp*t); ddy=-Rp*np.sin(t)+e*Zp*Zp*np.sin(Zp*t)
    rho=L**3/np.abs(dx*ddy-dy*ddx)
    return X,Y,rho
def analyse(i,e,Zp,Rp,rp,c0):
    pts=np.array(P[str(i)]['pts']); N=Zp-1
    rel=pts-np.array(c0)
    r=np.hypot(rel[:,0],rel[:,1]); a=np.arctan2(rel[:,1],rel[:,0])
    pins=np.array([[Rp*math.cos(2*math.pi*k/Zp),Rp*math.sin(2*math.pi*k/Zp)] for k in range(Zp)])
    th0=math.atan2(c0[1],c0[0])
    X,Y,rho=ideal(e,Zp,Rp,rp)
    ri=np.hypot(X,Y)
    print(f'--- disc {i}: drawn r {r.min():.3f}..{r.max():.3f}; ideal r {ri.min():.3f}..{ri.max():.3f}; min curvature radius of pitch curve {rho.min():.3f} vs pin radius {rp}; K1={e*Zp/Rp:.3f}')
    res={}
    for sg in (1,-1):
        gaps=[];cnt=[]
        for th in np.linspace(0,2*math.pi/N*3,61):
            phi=-sg*th/N
            R=np.array([[math.cos(phi),-math.sin(phi)],[math.sin(phi),math.cos(phi)]])
            c=e*np.array([math.cos(th0+sg*th),math.sin(th0+sg*th)])
            q=rel@R.T+c
            D=np.hypot(q[:,None,0]-pins[None,:,0],q[:,None,1]-pins[None,:,1])
            d=D.min(axis=0)-rp
            # inside test: pin centre radius vs profile radius in that direction
            gaps.append(d.min()); cnt.append(int((d<0.02).sum()))
        res[sg]=(min(gaps),max(gaps),min(cnt),max(cnt))
    print('   meshing sim (min gap over motion, max of per-pose min gap, pins within 0.02):',res)
    # radial deviation drawn vs ideal (same angle)
    ai=np.arctan2(Y,X); o=np.argsort(ai)
    rint=np.interp(a,ai[o],ri[o],period=2*math.pi)
    # best rotation alignment
    best=(9,0)
    for rot in np.linspace(0,2*math.pi/N,200):
        rint=np.interp((a+rot+math.pi)%(2*math.pi)-math.pi,ai[o],ri[o],period=2*math.pi)
        dev=r-rint
        s=np.abs(dev).max()
        if s<best[0]: best=(s,rot,dev.min(),dev.max())
    print(f'   drawn vs ideal (Rp {Rp}, rp {rp}, e {e}): radial deviation {best[2]:+.4f}..{best[3]:+.4f} mm')
for args in [(35,1.0,26,50.0,2.5,(1,0)),(36,1.0,26,50.0,2.5,(-1,0)),(51,2/3,11,20.0,1.6667,(2/3,0)),(52,2/3,11,20.0,1.6667,(-2/3,0))]:
    analyse(*args)
