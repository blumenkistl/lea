# ruff: noqa
# ruff: noqa
import os,sys,time,tempfile; os.environ.update({k:"1" for k in("NUMBA_NUM_THREADS","OMP_NUM_THREADS","OPENBLAS_NUM_THREADS")}); sys.path[:0]=["../..","."]
import numpy as np, lea; from world import R,REL; from cadence.longterm import LongTermRecords as K
lea.MIDDLE=128; arm,seed=sys.argv[1],int(sys.argv[2]); rng=np.random.default_rng([seed,3]); t=time.time()
POOL="Anna Paul Eva Otto Maria Hans Lena Karl Ida Emil Rosa Fritz Clara Bruno Greta Hugo Marta Anton Nina Felix Olga Max Vera Kurt Petra Leo Doris Jan Sofia Tim Helga Ralf Ute Sven Inge Uwe Berta Nils Edith Gerd".split()
NEW="Zacharias Yvonne Xaver Quirin Wendelin Ottilie Balduin Kunigunde Theobald Mechthild Ignaz Philomena".split()
def sent(k,v,o,n): return [n,v,*(["in"] if k==0 else []),o,"."]
V=lambda k:R[REL[k]][0].split(); O=lambda k:R[REL[k]][1].split()
L=lea.Lea(tempfile.mkdtemp(dir="."),seed=seed)
def hear(w): 
    if not L.holds(w): L.hear_sentence(w,"training")
facts=[]
for n in NEW:
    for k in rng.permutation(6): facts.append((int(k),str(rng.choice(V(k))),str(rng.choice(O(k))),n))
def experience(m):
    for _ in range(m):
        k=int(rng.integers(6)); kk=int(rng.integers(6)) if arm=="shuffled" else k; hear(sent(kk,str(rng.choice(V(k))),str(rng.choice(O(kk))),str(rng.choice(POOL))))
def test():
    out={}
    for lam in (0.,.9):
        L.brain.longterm.alike=lam; r={"same":0,"synonym":0}; nn=0
        for k,v,o,n in facts[::2]:
            for name,u in (("same",v),("synonym",str(rng.choice([x for x in V(k) if x!=v])))):
                L.found=None; L._listen(["Wo" if k==0 else "Was",u,n,"?"],[]); s=L.brain.longterm._turn_slots(0,L.brain.longterm._cues[0])[0]
                w=L.state["sentences"][L._sentence_of(s)]["words"] if s>=0 else []; r[name]+=w==sent(k,v,o,n)
        out[lam]=r
    L.brain.longterm.alike=0.; 
    return out
done=0
for f in facts: hear(sent(*f))
for m in (0,150,450): experience(m); done+=m; print(arm,seed,done,"of",len(facts[::2]),test(),round(time.time()-t),"s",flush=True)
