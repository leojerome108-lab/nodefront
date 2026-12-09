import numpy as np
from sdf import *
rs=np.random.default_rng(3)
def noise3(P,f,seed=0):
    # cheap smooth-ish noise: sum of random sinusoids
    r=np.random.default_rng(seed); v=0
    for i in range(6):
        d=r.normal(size=3); d/=np.linalg.norm(d)
        v=v+np.sin((P@d)*f*(1+i*0.37)+r.uniform(0,6.28))/(1+i*0.5)
    return v/3
def rot(P,yaw,pitch,piv):
    Q=P-np.array(piv); c,s=np.cos(yaw),np.sin(yaw)
    x=Q[...,0]*c+Q[...,2]*s; z=-Q[...,0]*s+Q[...,2]*c; y=Q[...,1]
    c,s=np.cos(pitch),np.sin(pitch); y2=y*c-z*s; z2=y*s+z*c
    return np.stack([x,y2,z2],-1)+np.array(piv)
def bust(P0):
    P=rot(P0,-0.32,0.12,(0,-0.6,0))
    x,y,z=P[...,0],P[...,1],P[...,2]
    Pm=P.copy(); Pm[...,0]=np.abs(x)   # mirror for symmetric features
    d=ell(P,(0,0.28,-0.12),(0.74,0.84,0.92))                        # cranium
    d=U(d,ell(P,(0,-0.22,0.12),(0.6,0.72,0.72)),0.25)              # face mass
    d=U(d,ell(P,(0,-0.74,0.36),(0.3,0.22,0.28)),0.18)              # chin
    d=U(d,ell(Pm,(0.42,-0.42,0.22),(0.2,0.3,0.4)),0.2)             # jaw
    d=U(d,ell(Pm,(0.37,-0.06,0.46),(0.22,0.16,0.22)),0.12)         # cheekbones
    d=U(d,cap(Pm,(0.08,0.22,0.74),(0.46,0.2,0.56),0.075),0.1)      # brow ridge
    d=S(d,sph(Pm,(0.27,0.05,0.80),0.15),0.08)                      # eye sockets
    d=U(d,ell(Pm,(0.27,0.04,0.66),(0.13,0.1,0.1)),0.03)            # eyeballs
    d=U(d,ell(Pm,(0.27,0.12,0.69),(0.15,0.045,0.08)),0.03)         # upper lids
    d=U(d,cap(P,(0,0.17,0.80),(0,-0.27,1.0),0.06,0.1),0.06)        # nose bridge->tip
    d=U(d,ell(Pm,(0.09,-0.3,0.88),(0.075,0.06,0.07)),0.04)         # nostril wings
    d=S(d,sph(Pm,(0.055,-0.36,0.92),0.03),0.02)                    # nostrils
    d=U(d,ell(P,(0,-0.47,0.84),(0.2,0.055,0.08)),0.05)             # upper lip
    d=U(d,ell(P,(0,-0.585,0.8),(0.16,0.06,0.08)),0.05)             # lower lip
    d=S(d,ell(P,(0,-0.53,0.9),(0.17,0.012,0.08)),0.015)            # mouth line
    d=U(d,ell(Pm,(0.73,-0.02,-0.06),(0.09,0.22,0.15)),0.06)        # ears
    head=d
    y0=P0[...,1]; Q=P0.copy(); Q[...,0]=np.abs(Q[...,0])
    b=cap(P0,(0,-0.5,-0.08),(0,-1.4,-0.1),0.38,0.44)               # neck
    b=U(b,cap(Q,(0.14,-0.85,0.22),(0.04,-1.38,0.36),0.07),0.1)     # neck tendons
    b=U(b,ell(P0,(0,-1.62,-0.1),(1.1,0.34,0.56)),0.28)             # shoulders / bust
    b=U(b,ell(Q,(0.22,-1.42,0.3),(0.28,0.07,0.1)),0.08)            # collarbones
    d=U(head,b,0.12)
    d=I(d,-(y0+1.85),0.04)                                         # flat cut base
    # hair: wavy cap over cranium, above a hairline that dips toward the back
    hl=y-(0.44-0.55*np.clip(-z,0,2)-0.2*np.abs(x))                   # >0 where hair grows
    cap_=ell(P,(0,0.38,-0.16),(0.88,0.94,1.04))-0.05*noise3(P,9,1)
    hair=I(cap_,-hl,0.08)
    # curls / locks: spheres scattered on the hair surface, bigger at the crown and over the ears (sunburst look)
    n=260; i=np.arange(n)+0.5; yy=1-2*i/n; th=i*2.39996; rr=np.sqrt(1-yy**2)
    dirs=np.stack([np.cos(th)*rr,yy,np.sin(th)*rr],-1)
    cen=np.array((0,0.38,-0.16))+dirs*np.array((0.9,0.97,1.06))
    keep=(cen[:,1]-(0.44-0.55*np.clip(-cen[:,2],0,2)-0.2*np.abs(cen[:,0])))>0.02
    for c in cen[keep]:
        rad=0.14+0.08*rs.random()
        hair=U(hair,sph(P,c+dirs[0]*0,rad),0.07)
    hair=hair-0.02*noise3(P,22,2)
    d=U(d,hair,0.05)
    return d
