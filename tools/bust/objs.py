import numpy as np
from sdf import *
from head import noise3
def tor(P,c,R,r,axis='z'):
    Q=P-np.array(c)
    if axis=='z': a,b,h=Q[...,0],Q[...,1],Q[...,2]
    else: a,b,h=Q[...,0],Q[...,2],Q[...,1]
    return np.sqrt((np.sqrt(a*a+b*b)-R)**2+h*h)-r
def lathe(P,ys,rs):
    r=np.sqrt(P[...,0]**2+P[...,2]**2); y=P[...,1]
    f=np.interp(y,ys,rs); d=r-f
    return np.maximum(d,np.maximum(ys[0]-y,y-ys[-1]))*0.8
def cyl(P,c,r,hh):
    Q=P-np.array(c); d1=np.sqrt(Q[...,0]**2+Q[...,2]**2)-r; d2=np.abs(Q[...,1])-hh
    return np.minimum(np.maximum(d1,d2),0)+np.sqrt(np.maximum(d1,0)**2+np.maximum(d2,0)**2)
def tilt(P,a):  # lean the object toward the viewer a bit
    c,s=np.cos(a),np.sin(a); Q=P.copy(); Q[...,1]=P[...,1]*c-P[...,2]*s; Q[...,2]=P[...,1]*s+P[...,2]*c; return Q

def brush(P):   # barber: shaving brush
    P=tilt(P,-0.18)
    h=lathe(P,[-1.4,-1.3,-1.1,-0.6,-0.3,-0.1,0.0,0.05],[0.55,0.6,0.5,0.38,0.42,0.5,0.46,0.3])
    h=U(h,tor(P,(0,-0.75,0),0.42,0.05,'y'),0.03)      # ring groove bead
    k=ell(P,(0,0.65,0),(0.62,0.85,0.62))                # bristle knot
    k=I(k,-(P[...,1]-0.0),0.05)
    az=np.arctan2(P[...,0],P[...,2])
    k=k-0.025*np.sin(az*40+P[...,1]*3)-0.02*noise3(P,10,3)
    return U(h,k,0.06)
def mug(P):     # diner: coffee mug on a saucer, with steam
    P=tilt(P,-0.35)
    body=lathe(P,[-0.6,-0.55,0.6,0.7],[0.62,0.7,0.78,0.78])
    inner=lathe(P,[-0.4,0.75],[0.66,0.68])
    m=S(body,inner,0.03)
    m=U(m,tor(P,(0.86,0.05,0),0.32,0.08,'z'),0.05)      # handle
    sa=lathe(P,[-0.78,-0.7,-0.62,-0.58],[0.6,1.35,1.4,1.42])
    sa=S(sa,lathe(P,[-0.6,-0.5],[0.0,1.25]),0.05)
    m=U(m,sa,0.04)
    m=U(m,tor(P,(0,0.66,0),0.73,0.05,'y'),0.02)          # rim lip
    x=P[...,0]-0.12*np.sin(P[...,1]*5.5); Q=np.stack([x,P[...,1],P[...,2]],-1)
    st=cap(Q,(0,0.95,0),(0,1.65,0),0.09,0.03)
    Q2=np.stack([P[...,0]+0.3-0.1*np.sin(P[...,1]*5+1),P[...,1],P[...,2]],-1)
    st=np.minimum(st,cap(Q2,(0,0.95,0),(0,1.45,0),0.07,0.02))
    return np.minimum(m,st)
def molcajete(P): # taqueria: stone molcajete with tejolote
    P=tilt(P,-0.42)
    b=ell(P,(0,0,0),(1.15,0.7,1.15)); b=I(b,P[...,1]-0.35,0.08)
    b=S(b,ell(P,(0,0.45,0),(0.95,0.6,0.95)),0.06)
    for a in (0,2.09,4.19):
        b=U(b,cap(P,(0.6*np.cos(a),-0.4,0.6*np.sin(a)),(0.75*np.cos(a),-0.95,0.75*np.sin(a)),0.18,0.14),0.12)
    b=b+0.03*noise3(P,14,7)+0.015*noise3(P,40,8)                 # volcanic stone pits
    t=cap(P,(0.2,0.1,0.1),(0.75,1.25,-0.25),0.24,0.13)
    sal=ell(P,(-0.35,0.25,0.25),(0.18,0.12,0.15))              # a chile in the bowl
    return U(np.minimum(b,t),sal,0.02)
def acorn(P):   # lawn: acorn with a leaf
    P=tilt(P,-0.2)
    nut=ell(P,(0,-0.35,0),(0.62,0.85,0.62)); nut=U(nut,sph(P,(0,-1.18,0),0.06),0.08)
    cap_=ell(P,(0,0.3,0),(0.74,0.45,0.74)); cap_=I(cap_,-(P[...,1]-0.1),0.05)
    az=np.arctan2(P[...,0],P[...,2])
    cap_=cap_-0.035*np.abs(np.sin(az*9+P[...,1]*12))*np.abs(np.sin(az*9-P[...,1]*12))
    st=cap(P,(0,0.7,0),(0.12,1.05,0.05),0.07,0.05)
    Q=P-np.array((0.65,0.55,-0.25))
    leaf=ell(Q,(0,0,0),(0.55,0.5,0.08))+0.05*np.abs(np.sin(np.arctan2(Q[...,1],Q[...,0])*7))
    leaf=leaf-0.02*np.sin(Q[...,0]*18)
    return np.minimum(U(U(nut,cap_,0.03),st,0.05),leaf)
def plug(P):    # auto: spark plug
    P=tilt(P,-0.2)
    r=np.sqrt(P[...,0]**2+P[...,2]**2); y=P[...,1]
    ins=lathe(P,[0.2,0.3,1.4,1.5,1.7,1.85],[0.32,0.3,0.24,0.18,0.16,0.12])
    ins=ins+0.02*np.clip(np.sin(y*40),0,1)*(y>0.9)*(y<1.4)           # ribs
    ins=U(ins,cyl(P,(0,1.95,0),0.16,0.12),0.03)
    a=np.arctan2(P[...,2],P[...,0]); hx=np.cos(np.mod(a+np.pi/6,np.pi/3)-np.pi/6)*r
    nut=np.maximum(hx-0.48,np.abs(y+0.0)-0.22)                       # hex nut
    sh=cyl(P,(0,-0.35,0),0.36,0.14)
    th=cyl(P,(0,-0.95,0),0.27,0.48)+0.025*np.sin(y*45+a)              # threads
    el=cap(P,(0,-1.45,0),(0,-1.6,0),0.05)
    g=cap(P,(0,-1.62,0.0),(0.18,-1.62,0),0.04)
    return np.minimum.reduce([ins,nut,sh,th,el,g])

def tin(P):     # barber: pomade tin
    P=tilt(P,-0.55)
    b=cyl(P,(0,-0.2,0),1.0,0.3)-0.03
    lid=cyl(P,(0,0.2,0),1.04,0.14)-0.03
    lid=U(lid,cyl(P,(0,0.36,0),0.75,0.03)-0.02,0.05)          # embossed disc
    lid=U(lid,tor(P,(0,0.36,0),0.62,0.03,'y'),0.02)
    return np.minimum(b,lid)
def oilbottle(P): # barber: beard oil dropper bottle
    P=tilt(P,-0.15)
    b=lathe(P,[-1.3,-1.25,0.3,0.55,0.7,0.75],[0.45,0.5,0.5,0.22,0.18,0.18])
    c=lathe(P,[0.7,0.75,1.05,1.1],[0.24,0.26,0.26,0.24])
    bulb=ell(P,(0,1.4,0),(0.17,0.32,0.17))
    lab=cyl(P,(0,-0.45,0),0.515,0.4)
    return np.minimum.reduce([U(b,lab,0.02),c,U(c,bulb,0.05)])
def syrup(P):   # diner: syrup bottle with handle
    P=tilt(P,-0.15)
    b=lathe(P,[-1.3,-1.25,0.2,0.75,1.0,1.25,1.3],[0.48,0.52,0.52,0.24,0.17,0.19,0.19])
    h=tor(P,(0.52,0.1,0),0.28,0.08,'z')
    cap_=cyl(P,(0,1.4,0),0.2,0.12)-0.02
    return np.minimum(U(b,h,0.06),cap_)
def pie(P):     # diner: whole pie with lattice and crimped edge
    P=tilt(P,-0.7)
    r=np.sqrt(P[...,0]**2+P[...,2]**2); az=np.arctan2(P[...,2],P[...,0])
    tin_=lathe(P,[-0.35,-0.3,0.05],[1.05,1.1,1.28])
    crust=tor(P,(0,0.08,0),1.2,0.13+0.03*np.sin(az*36),'y')
    fill=cyl(P,(0,0.02,0),1.12,0.1)
    lat=np.minimum(np.abs(np.mod(P[...,0]+0.15,0.38)-0.19)-0.055,np.abs(np.mod(P[...,2]+0.15,0.38)-0.19)-0.055)
    lat=np.maximum(np.maximum(lat,np.abs(P[...,1]-0.15)-0.05),r-1.15)
    return np.minimum.reduce([tin_,crust,U(fill,lat,0.03)])
def jar(P):     # taqueria: salsa jar
    P=tilt(P,-0.2)
    b=lathe(P,[-1.0,-0.95,0.6,0.75,0.8],[0.62,0.68,0.68,0.55,0.55])
    lid=cyl(P,(0,0.95,0),0.6,0.16)-0.03+0.012*np.sin(np.arctan2(P[...,2],P[...,0])*60)*(np.abs(P[...,1]-0.95)<0.1)
    lab=cyl(P,(0,-0.15,0),0.69,0.42)
    return np.minimum(U(b,lab,0.01),lid)
def soda(P):    # taqueria: glass soda bottle
    P=tilt(P,-0.1)
    b=lathe(P,[-1.6,-1.55,-0.4,-0.2,0.0,0.6,1.3,1.35,1.45],[0.38,0.42,0.42,0.36,0.4,0.2,0.14,0.17,0.15])
    b=b+0.015*np.clip(np.sin(P[...,1]*30),0,1)*(P[...,1]<-0.5)
    return b
def quart(P):   # auto: motor oil quart
    P=tilt(P,-0.15)
    Q=P.copy(); Q[...,2]*=1.6
    b=np.maximum(lathe(Q,[-1.2,-1.15,0.6,0.85],[0.62,0.66,0.66,0.35]),np.abs(P[...,0])-0.66)
    neck=cyl(P,(0.25,0.95,0),0.16,0.18)
    cap_=cyl(P,(0.25,1.17,0),0.19,0.07)
    h=cap(P,(-0.3,0.7,0),(-0.55,0.1,0),0.09)
    return np.minimum.reduce([U(b,neck,0.05),cap_,U(b,h,0.06)])
