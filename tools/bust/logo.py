import numpy as np
from sdf import *
from head import noise3
# Nodefront node-dots mark from the 24x24 SVG: nodes (6,6) (6,18) (18,12), links between all three. Centered, y up.
S=0.16
N=[np.array(((6-12)*S,(12-6)*S,0)),np.array(((6-12)*S,(12-18)*S,0)),np.array(((18-12)*S,0,0))]
R=[3*S,3*S,3.4*S]
def mark(P):
    d=np.minimum.reduce([sph(P,N[i],R[i]) for i in range(3)])
    for a,b in ((0,2),(1,2),(0,1)): d=U(d,cap(P,N[a],N[b],0.17),0.12)
    # rough cast-metal / stone surface so the engraving lines wobble
    return d+0.035*noise3(P,7,11)+0.012*noise3(P,25,12)
from objs import tor, cyl
def rough(P,d): return d+0.03*noise3(P,7,11)+0.01*noise3(P,25,12)
def diner(P):   # the diner's ring logo
    return rough(P,tor(P,(0,0,0),1.0,0.32,'z'))
def auto(P):    # wheel: rim, hub, one spoke
    S=0.09; d=tor(P,(0,0,0),14*S,1.6*S,'z'); d=np.minimum(d,sph(P,(0,0,0),3.2*S)); d=U(d,cap(P,(0,0,0),(7*S,7*S,0),1.6*S),0.05)
    return rough(P,d)
def lawn(P):    # pointed leaf/hill: two arcs meeting at a tip, flat bottom, extruded
    x,y,z=P[...,0],P[...,1],P[...,2]
    a=np.sqrt((x-0.9)**2+(y+1.0)**2)-1.9; b=np.sqrt((x+0.9)**2+(y+1.0)**2)-1.9
    d2=np.maximum(np.maximum(a,b),-(y+0.95))
    return rough(P,np.maximum(d2,np.abs(z)-0.22)-0.04)
def taco(P):    # half disc shell with three dots of filling
    x,y,z=P[...,0],P[...,1],P[...,2]
    d=np.maximum(np.sqrt(x**2+y**2)-1.3,-(y+0.5)); d=np.maximum(d,np.abs(z)-0.3)-0.05
    for c in ((-0.5,-0.05,0.3),(0.1,0.15,0.3),(0.6,-0.1,0.3)): d=U(d,sph(P,c,0.24),0.06)
    return rough(P,d)
