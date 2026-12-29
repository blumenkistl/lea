# ruff: noqa
import os,sys,time,tempfile; os.environ.update({k:"1" for k in("NUMBA_NUM_THREADS","OMP_NUM_THREADS","OPENBLAS_NUM_THREADS")})
import lea,numpy as np; lea.MIDDLE=128; seed=int(sys.argv[1]); WIN=int(sys.argv[2]); rng=np.random.default_rng([seed,4]); t=time.time(); L=lea.Lea(tempfile.mkdtemp(dir="."),seed=seed); R=L.brain.longterm
W="Anna Maria Eva Lena Ida Rosa Clara Greta Marta Nina".split(); M="Paul Otto Hans Karl Emil Fritz Bruno Hugo Anton Felix".split()
SUR=[a+b for a in "Gru Hu Mo Wag Le Ko Pich Bau Stei Ber Rei Schu".split() for b in "ber linger ser mann hofer egger".split()]; SUR+=[a+b for a in 'Zan Fal Dor Win Rot Nus Tal Hol Kir Lin'.split() for b in 'bauer müller wieser hauser graber lechner'.split()]; SUR=[SUR[i] for i in rng.permutation(len(SUR))]
F={"wohnt":("Wo","in","Linz Graz Bern Kiel Bonn Ulm Jena Köln Wien Rom"),"spielt":("Was","","Geige Tuba Flöte Schach Karten Fußball Tennis Harfe"),"trinkt":("Was","","Tee Milch Kaffee Saft Wasser Kakao Bier Most"),"sammelt":("Was","","Münzen Steine Bücher Karten Muscheln Uhren Puppen Hüte"),"kocht":("Was","","Suppe Reis Nudeln Fisch Gulasch Eintopf Knödel Pudding"),"lernt":("Was","","Spanisch Englisch Physik Latein Chemie Russisch Geografie Musik")}
def fact(v): q,p,o=F[v]; return [v,*([p] if p else []),str(rng.choice(o.split())),"."]
def tell(S):
    before=[]
    for s in S:
        ctx=tuple(dict.fromkeys(w.lower() for x in before[-WIN:] for w in x if w!=".")); L.hear_sentence(s,"user",ctx); before.append(s)
one,two=[],[]
def story1(ask):
    f=bool(rng.integers(2)); n=[str(rng.choice(W if f else M)),SUR.pop()]; vs=[str(v) for v in rng.permutation(list(F))[:4]]; S=[]
    for i,v in enumerate(vs):
        s=[*(n if i==0 else ["Sie" if f else "Er"]),*fact(v)]; S.append(s)
        if ask: one.append((i,[F[v][0],v,*n,"?"],s))
    tell(S)
def story2(ask):
    a,b=[str(rng.choice(W)),SUR.pop()],[str(rng.choice(M)),SUR.pop()]; ab=[a,b] if rng.integers(2) else [b,a]; S=[[*ab[0],"trifft",*ab[1],"."]]
    for v in rng.permutation(list(F))[:2]:
        o=set()
        for f in rng.permutation([True,False]):
            x=fact(str(v))
            while x[-2] in o: x=fact(str(v))
            o.add(x[-2]); s=["Sie" if f else "Er",*x]; S.append(s)
            if ask: two.append((1,[F[str(v)][0],str(v),*(a if f else b),"?"],s))
    tell(S)
for _ in range(int(sys.argv[3])): story1(False)
for _ in range(6): story1(True); story2(True)
w=lambda s:L.state["sentences"][L._sentence_of(s)]["words"] if s>=0 else []
def got(q): L._listen(q,[]); return w(R._turn_slots(0,R._cues[0])[0])
for told,veto,sure in ((.9,1.,1.5),(.9,.8,1.5),(.9,.5,1.5),(.9,.5,2.)):
    R.told,R.veto,R.SURE=told,veto,sure; R._after={}; a=[(i,got(q)==s) for i,q,s in one]; b=[(q,got(q),s) for i,q,s in two if i==1]
    print(seed,"stories",sys.argv[3],"told",told,"veto",veto,sure,"named",sum(x for i,x in a if i==0),"/6 he-she",sum(x for i,x in a if i),"/18 two people",sum(g==s for q,g,s in b),"/",len(b),round(time.time()-t),"s",flush=True)
    if veto==.5 and sure<2 and seed==0: [print("   "," ".join(q),"->"," ".join(g),"| right:"," ".join(s)) for q,g,s in [x for x in [*((q,got(q),s) for i,q,s in one),*b] if x[1]!=x[2]][:14]]
