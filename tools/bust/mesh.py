# Volume -> marching cubes -> GLB (positions + indices)
import numpy as np, sys, json, struct
sys.path.insert(0,'.')
from skimage import measure
mod=__import__(sys.argv[1]); fn=getattr(mod,sys.argv[2]); N=int(sys.argv[3]); out=sys.argv[4]
box=[float(v) for v in sys.argv[5].split(',')]  # x0,x1,y0,y1,z0,z1
xs=np.linspace(box[0],box[1],N); h=xs[1]-xs[0]
ys=np.arange(box[2],box[3]+h,h); zs=np.arange(box[4],box[5]+h,h)
X,Y,Z=np.meshgrid(xs,ys,zs,indexing='ij'); P=np.stack([X,Y,Z],-1)
D=np.concatenate([fn(P[i:i+6]) for i in range(0,N,6)])
v,f,_,_=measure.marching_cubes(D,0,spacing=(h,h,h)); v=(v+np.array([xs[0],ys[0],zs[0]])).astype(np.float32)
f=f.astype(np.uint32)  # outward winding
print(out,len(v),len(f))
pb=v.tobytes(); ib=f.tobytes()
gl={"asset":{"version":"2.0"},"scene":0,"scenes":[{"nodes":[0]}],"nodes":[{"mesh":0}],
 "meshes":[{"primitives":[{"attributes":{"POSITION":0},"indices":1}]}],
 "buffers":[{"byteLength":len(pb)+len(ib)}],
 "bufferViews":[{"buffer":0,"byteOffset":0,"byteLength":len(pb),"target":34962},{"buffer":0,"byteOffset":len(pb),"byteLength":len(ib),"target":34963}],
 "accessors":[{"bufferView":0,"componentType":5126,"count":len(v),"type":"VEC3","min":v.min(0).tolist(),"max":v.max(0).tolist()},
              {"bufferView":1,"componentType":5125,"count":f.size,"type":"SCALAR"}]}
js=json.dumps(gl).encode(); js+=b' '*((4-len(js)%4)%4); bin_=pb+ib
open(out,'wb').write(struct.pack('<III',0x46546C67,2,12+8+len(js)+8+len(bin_))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(bin_),0x004E4942)+bin_)
