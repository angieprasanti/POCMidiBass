import numpy as np
def render(parts, W=1600, H=900, elev=30, azim=-60, margin=30, bg=(1,1,1), outline=True, Lv=(0.35,-0.45,0.82)):
    a,e=np.radians(azim),np.radians(elev)
    # camera basis: view dir from camera to scene
    d=np.array([np.cos(e)*np.cos(a),np.cos(e)*np.sin(a),np.sin(e)])  # towards camera
    right=np.array([-np.sin(a),np.cos(a),0.]); up=np.cross(d,right)
    allv=np.concatenate([t.reshape(-1,3) for t,_ in parts])
    P=lambda v: np.stack([v@right, v@up, v@d],-1)
    pv=P(allv); mn,mx=pv.min(0),pv.max(0)
    s=min((W-2*margin)/(mx[0]-mn[0]),(H-2*margin)/(mx[1]-mn[1]))
    ox=(W-(mx[0]-mn[0])*s)/2; oy=(H-(mx[1]-mn[1])*s)/2
    img=np.ones((H,W,3))*np.array(bg); zb=np.full((H,W),-1e9); idb=np.full((H,W),-1)
    L=np.array(Lv,float); L/=np.linalg.norm(L)
    tid=0
    for tris,col in parts:
        n=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0]); nn=np.linalg.norm(n,axis=1); ok=nn>1e-12
        tris=tris[ok]; n=n[ok]/nn[ok,None]
        sh=0.35+0.45*np.clip(n@L,0,1)+0.2*np.abs(n@d)
        q=P(tris.reshape(-1,3)).reshape(-1,3,3)
        X=(q[...,0]-mn[0])*s+ox; Y=H-((q[...,1]-mn[1])*s+oy); Z=q[...,2]
        c=np.clip(np.array(col)[None]*sh[:,None],0,1)
        for k in range(len(tris)):
            x,y,z=X[k],Y[k],Z[k]
            x0,x1=int(max(0,np.floor(x.min()))),int(min(W-1,np.ceil(x.max())))
            y0,y1=int(max(0,np.floor(y.min()))),int(min(H-1,np.ceil(y.max())))
            if x1<x0 or y1<y0: continue
            den=(y[1]-y[2])*(x[0]-x[2])+(x[2]-x[1])*(y[0]-y[2])
            if abs(den)<1e-9: continue
            gx,gy=np.meshgrid(np.arange(x0,x1+1)+0.5,np.arange(y0,y1+1)+0.5)
            w0=((y[1]-y[2])*(gx-x[2])+(x[2]-x[1])*(gy-y[2]))/den
            w1=((y[2]-y[0])*(gx-x[2])+(x[0]-x[2])*(gy-y[2]))/den
            w2=1-w0-w1
            m=(w0>=-1e-6)&(w1>=-1e-6)&(w2>=-1e-6)
            if not m.any(): continue
            zz=w0*z[0]+w1*z[1]+w2*z[2]
            sub=zb[y0:y1+1,x0:x1+1]; upd=m&(zz>sub)
            sub[upd]=zz[upd]; img[y0:y1+1,x0:x1+1][upd]=c[k]; idb[y0:y1+1,x0:x1+1][upd]=tid
        tid+=1
    if outline:
        # darken part silhouettes and depth discontinuities
        edge=np.zeros((H,W),bool)
        for sh_ in [(0,1),(1,0)]:
            a_=idb; b_=np.roll(idb,sh_,axis=(0,1)); edge|=(a_!=b_)
            za=zb; zb2=np.roll(zb,sh_,axis=(0,1)); edge|=(np.abs(za-zb2)>1.2)&(a_>=0)
        img[edge]=img[edge]*0.35
    return img
