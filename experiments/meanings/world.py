# ruff: noqa
import numpy as np
R={"wohnen":("wohnt lebt haust","Ulm Graz Bern Linz Wien Kiel Bonn Jena"),"trinken":("trinkt schlürft süffelt","Tee Kaffee Saft Milch Wasser Kakao Bier Most"),
"essen":("isst futtert verspeist","Brot Käse Obst Suppe Reis Fisch Nudeln Kuchen"),"fahren":("fährt lenkt steuert","Autos Busse Züge Taxis Traktoren Boote Roller Lastwagen"),
"malen":("malt zeichnet pinselt","Bilder Bäume Blumen Häuser Pferde Berge Gesichter Vögel"),"pflegen":("mag liebt schätzt","Musik Sport Kunst Theater Tanz Kino Bücher Spiele")}
VERBS=[v for a,_ in R.values() for v in a.split()]; OBJ=[o for _,b in R.values() for o in b.split()]; NAMES=[f"N{i}" for i in range(60)]
W=[*VERBS,*OBJ,*NAMES,"in","Wo","Was","?","."]; I={w:i for i,w in enumerate(W)}; REL=list(R)
def sent(rng,shuffle=False,names=NAMES[:40]):
    k=int(rng.integers(6)); kk=int(rng.integers(6)) if shuffle else k
    v=rng.choice(R[REL[k]][0].split()); o=rng.choice(R[REL[kk]][1].split()); n=rng.choice(names)
    return [n,v,"in",o,"."] if kk==0 else [n,v,o,"."]
