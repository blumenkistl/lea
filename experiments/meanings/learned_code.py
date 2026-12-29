# ruff: noqa
import os,sys,time; os.environ.update({k:"1" for k in("NUMBA_NUM_THREADS","OMP_NUM_THREADS","OPENBLAS_NUM_THREADS")}); sys.path[:0]=["../../vendor/cadence/src","."]
import numpy as np; from world import *; from cadence import Brain
arm,seed=sys.argv[1],int(sys.argv[2]); n=len(W); rng=np.random.default_rng([seed,1]); B=16
b=Brain.compose(n,4,modules=(64,),seed=seed,backend="cpu",learned_code=96)
if arm=="bottom_up": b.learned_code.top_down=0
t=time.time()
def inv(x,rng):
    if len(x)==5 and rng.random()<.6: return ["in",x[3],x[1],x[0],"."]
    return [x[2],x[1],x[0],"."] if len(x)==4 and rng.random()<.6 else x
def show(tag):
    X=np.eye(n)[[I[v] for v in VERBS]]; c=b.observation_code(X)[:,:96]; c=c/np.maximum(np.linalg.norm(c,axis=1,keepdims=True),1e-9); s=c@c.T; g=np.repeat(np.arange(6),3); same=g[:,None]==g; off=~np.eye(18,dtype=bool); np.fill_diagonal(s,-1)
    print(arm,seed,tag,"nearest is a synonym",f"{(g[s.argmax(1)]==g).sum()}/18","cos same",round(s[same&off].mean(),2),"other",round(s[~same].mean(),2),round(time.time()-t),"s",flush=True)
show(0)
for r in range(1,601):
    S=[]
    for _ in range(B): 
        x=inv(sent(rng,arm=="shuffled"),rng)
        while len(x)!=(5 if r%6==0 else 4): x=inv(sent(rng,arm=="shuffled"),rng)
        S.append(x)
    b.reset()
    for k in range(len(S[0])): b.act(np.eye(n)[[I[x[k]] for x in S]],greedy=True)
    if r in(75,150,300,600): show(r*B)
