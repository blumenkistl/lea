# Aufruf: im geklonten cadence-Repo, nach  pip install -e ".[fast]" :  python mini_leser.py
import sys,time,json,numpy as np
sys.path.insert(0,"vendor/cadence/benchmarks/encyclopedia")
import encyclopedia_facts as fx, encyclopedia_chamber as ch
fx.TELL="{r} von {s} ist {o} ."
fx.ASK=("was ist {r} von {s} ?","{r} von {s} ist was ?")
fx.ASK_HELD=("welchen {r} hat {s} ?","{s} hat welchen {r} ?","sag mir {r} bei {s} ?")
fx.ASK_TWO="was ist {r2} von {r1} von {s} ?"
fx.SYNONYM={"beruf":"job","wohnort":"zuhause","sprache":"zunge","land":"staat"}
fx.CHAINS=(("wohnort","land"),)
rng=np.random.default_rng(1)
A={"beruf":"arzt lehrer koch maler pilot richter bauer schneider".split(),
 "wohnort":[f"stadt{i}" for i in range(12)],"sprache":"deutsch englisch italienisch spanisch polnisch dänisch".split(),
 "land":"österreich italien spanien polen dänemark".split()}
rows=["subject\tname\tarticles\trelation\tobject\tanswer"]
for i in range(700):
    for r in("beruf","wohnort","sprache"):
        a=str(rng.choice(A[r])); rows.append(f"Q{i}\tperson{i}\t1\t{r}\tX\t{a}")
for j,c in enumerate(A["wohnort"]): rows.append(f"Q{9000+j}\t{c}\t1\tland\tX\t{rng.choice(A['land'])}")
open("facts.tsv","w").write("\n".join(rows)+"\n")
c=fx.Corpus("facts.tsv"); print("lessons",len(c.lessons),"reading",len(c.reading),"answers",c.lexicon.actions,flush=True)
for s in (100,):
    t=time.time()
    r=ch.run_cell(dict(data="facts.tsv",founder=0,arm="records",size=len(c.reading),sessions=s,facts=6,two=.2,questions=200,small=100,module=64,slack=200))[0]
    print(s,"sessions",round(time.time()-t),"s params",r["parameters"],"nursery_s",r["nursery_seconds"],"ms/answer",r["answer_ms"],{k:v["right"] for k,v in r["scores"].items() if k in("trained","held","two","synonym","revised","erased","found trained","found held")},flush=True)
