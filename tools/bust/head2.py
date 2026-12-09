import numpy as np
from sdf import *
from head import noise3, rot
rs=np.random.default_rng(5)
def bust(P0):
    P=rot(P0,-0.32,0.1,(0,-0.6,0))
    x,y,z=P[...,0],P[...,1],P[...,2]
    Pm=P.copy(); Pm[...,0]=np.abs(x)
    d=ell(P,(0,0.3,-0.12),(0.68,0.84,0.9))                         # cranium
    d=U(d,ell(P,(0,-0.24,0.14),(0.5,0.78,0.68)),0.22)              # face mass, long and narrow
    d=U(d,ell(P,(0,-0.8,0.38),(0.24,0.17,0.24)),0.14)              # chin
    d=U(d,ell(Pm,(0.34,-0.5,0.18),(0.17,0.27,0.36)),0.14)          # jaw
    d=U(d,ell(Pm,(0.35,-0.02,0.44),(0.18,0.13,0.18)),0.1)          # cheekbones
    d=U(d,cap(Pm,(0.1,0.24,0.75),(0.44,0.22,0.56),0.08),0.09)      # brow ridge
    d=S(d,sph(Pm,(0.25,0.05,0.86),0.18),0.06)                      # eye sockets
    d=U(d,ell(Pm,(0.25,0.03,0.66),(0.125,0.1,0.11)),0.02)          # eyeballs
    d=U(d,ell(Pm,(0.25,0.085,0.715),(0.13,0.03,0.07)),0.02)          # upper lids
    d=U(d,ell(Pm,(0.25,-0.05,0.7),(0.1,0.018,0.05)),0.02)       # lower lids
    d=U(d,cap(P,(0,0.27,0.79),(0,-0.27,1.0),0.065,0.1),0.05)       # straight Greek nose
    d=U(d,ell(Pm,(0.085,-0.3,0.88),(0.07,0.055,0.07)),0.035)       # nostril wings
    d=S(d,sph(Pm,(0.05,-0.355,0.92),0.028),0.02)                   # nostrils
    d=U(d,ell(P,(0,-0.47,0.85),(0.19,0.05,0.08)),0.05)             # upper lip
    d=U(d,ell(P,(0,-0.585,0.81),(0.15,0.065,0.085)),0.05)          # lower lip
    d=S(d,ell(P,(0,-0.525,0.91),(0.16,0.011,0.08)),0.012)          # mouth line
    d=S(d,sph(Pm,(0.19,-0.53,0.8),0.035),0.03)                     # mouth corners
    d=U(d,ell(Pm,(0.67,-0.02,-0.04),(0.07,0.2,0.13)),0.05)         # ears
    head=d
    y0=P0[...,1]; Q=P0.copy(); Q[...,0]=np.abs(Q[...,0])
    b=cap(P0,(0,-0.5,-0.06),(0,-1.35,-0.08),0.44,0.5)              # neck
    b=U(b,cap(Q,(0.2,-0.75,0.2),(0.05,-1.36,0.4),0.08),0.12)       # neck tendons
    b=U(b,ell(P0,(0,-1.6,-0.1),(1.15,0.36,0.58)),0.3)              # shoulders / bust
    b=U(b,ell(Q,(0.25,-1.4,0.32),(0.3,0.07,0.1)),0.08)             # collarbones
    d=U(head,b,0.12)
    # hair: big wavy mass from the brow back and down to the nape, with grooves for strands
    hl=y-(0.47-0.9*x**2-0.75*np.clip(-z+0.15,0,2))
    cap_=ell(P,(0,0.33,-0.16),(0.76,0.92,0.98))
    hair=I(cap_,-hl,0.16)
    az=np.arctan2(x,z+0.2)
    hair=hair-0.035*np.sin(az*16+y*5+noise3(P,3,4)*2)-0.04*noise3(P,8,1)
    n=300; i=np.arange(n)+0.5; yy=1-2*i/n; th=i*2.39996; rr=np.sqrt(1-yy**2)
    dirs=np.stack([np.cos(th)*rr,yy,np.sin(th)*rr],-1)
    cen=np.array((0,0.33,-0.16))+dirs*np.array((0.8,0.98,1.04))
    keep=(cen[:,1]-(0.47-0.9*cen[:,0]**2-0.75*np.clip(-cen[:,2]+0.15,0,2)))>0.05
    for c in cen[keep]:
        hair=U(hair,sph(P,c,0.13+0.08*rs.random()),0.08)
    for sx in (-1,1):                                              # anastole: locks lifting off the forehead
        hair=U(hair,cap(P,(sx*0.08,0.62,0.66),(sx*0.32,0.86,0.5),0.13,0.09),0.1)
    hair=U(hair,cap(P,(0,0.58,0.7),(0,0.9,0.55),0.12),0.1)
    d=U(d,hair,0.05)
    return d
