# Sample separate dots on a shape's surface: python sample.py <module> <fn> <box> <count> <out.json>
import numpy as np, sys, json
sys.path.insert(0,'.')
from skimage import measure
mod=__import__(sys.argv[1]); fn=getattr(mod,sys.argv[2]); box=[float(v) for v in sys.argv[3].split(',')]; n=int(sys.argv[4])
N=90; xs=np.linspace(box[0],box[1],N); h=xs[1]-xs[0]; ys=np.arange(box[2],box[3]+h,h); zs=np.arange(box[4],box[5]+h,h)
X,Y,Z=np.meshgrid(xs,ys,zs,indexing='ij'); D=fn(np.stack([X,Y,Z],-1))
v,f,nr,_=measure.marching_cubes(D,0,spacing=(h,h,h)); v+=np.array([xs[0],ys[0],zs[0]])
t=v[f]; area=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)/2
rs=np.random.default_rng(1); idx=rs.choice(len(f),n,p=area/area.sum()); a,b=rs.random((2,n)); m=a+b>1; a[m],b[m]=1-a[m],1-b[m]
P=t[idx,0]+a[:,None]*(t[idx,1]-t[idx,0])+b[:,None]*(t[idx,2]-t[idx,0])
Nn=-(nr[f[idx,0]]); Nn/=np.linalg.norm(Nn,axis=1,keepdims=True)
sc=10/(box[1]-box[0])  # scale into the same ~20-unit space as the Nodefront mark
out=[[*(p*sc*1.3).round(3).tolist(), round(float(0.09+0.08*rs.random()),3), *q.round(3).tolist()] for p,q in zip(P,Nn)]
json.dump(out,open(sys.argv[5],'w'))
