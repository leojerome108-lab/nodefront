import numpy as np
# Tiny SDF toolkit on numpy grids. Points P: (...,3)
def ell(P,c,r):
    q=(P-np.array(c))/np.array(r); k0=np.linalg.norm(q,axis=-1); k1=np.linalg.norm(q/np.array(r),axis=-1)
    return k0*(k0-1)/np.maximum(k1,1e-6)
def sph(P,c,r): return np.linalg.norm(P-np.array(c),axis=-1)-r
def cap(P,a,b,ra,rb=None):
    rb=ra if rb is None else rb; a=np.array(a);b=np.array(b); pa=P-a; ba=b-a
    h=np.clip((pa@ba)/(ba@ba),0,1); return np.linalg.norm(pa-h[...,None]*ba,axis=-1)-(ra+(rb-ra)*h)
def U(a,b,k):
    h=np.clip(0.5+0.5*(b-a)/k,0,1); return b*(1-h)+a*h-k*h*(1-h)
def S(a,b,k):  # a minus b
    h=np.clip(0.5-0.5*(a+b)/k,0,1); return a*(1-h)+(-b)*h+k*h*(1-h)
def I(a,b,k):
    h=np.clip(0.5-0.5*(b-a)/k,0,1); return b*(1-h)+a*h+k*h*(1-h)
