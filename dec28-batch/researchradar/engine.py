"""Bounded, deterministic, local analysis; no network or external LLM."""

def rows(text, maximum=100):
    if not isinstance(text,str) or not text.strip() or len(text)>24000:
        raise ValueError('Provide nonempty text of at most 24,000 characters.')
    lines=[(i,line.strip()) for i,line in enumerate(text.splitlines(),1) if line.strip()]
    if len(lines)>maximum: raise ValueError(f'Use at most {maximum} nonblank lines.')
    return lines
def result(metrics,headers,table,notes):
    return {'metrics':[{'label':str(k),'value':str(v)} for k,v in metrics],
            'headers':headers,'rows':table,'notes':notes}
import math,re
from collections import Counter

STOP=set('a an the is are this that for of to and or in on with by from as use uses using be was were we our their it its can will at has have into through based'.split())
def words(s): return [w for w in re.findall(r"[a-z0-9][a-z0-9_-]{1,}",s.lower()) if w not in STOP]
def analyze(text):
    docs=[]
    names=set()
    for lineno,line in rows(text,60):
        name,sep,abstract=line.partition('|')
        name=name.strip(); abstract=abstract.strip()
        if not sep or not name or not words(abstract): raise ValueError(f'Line {lineno}: title | nonempty meaningful abstract required.')
        if name.casefold() in names: raise ValueError(f'Line {lineno}: duplicate title.')
        names.add(name.casefold()); docs.append((name,Counter(words(abstract))))
    if len(docs)<2: raise ValueError('Provide at least two abstracts.')
    n=len(docs)
    df=Counter()
    for _,c in docs: df.update(c.keys())
    vectors=[]
    for _,c in docs:
        raw={w:(1+math.log(k))*(math.log((1+n)/(1+df[w]))+1) for w,k in c.items()}
        norm=math.sqrt(sum(v*v for v in raw.values()))
        vectors.append({w:v/norm for w,v in raw.items()})
    parent=list(range(n))
    def find(i):
        while i!=parent[i]:
            parent[i]=parent[parent[i]]; i=parent[i]
        return i
    neighbors=[[] for _ in range(n)]
    links=0
    for i,a in enumerate(vectors):
        for j in range(i+1,n):
            b=vectors[j]
            cos=sum(v*b.get(w,0) for w,v in a.items())
            neighbors[i].append((cos,j)); neighbors[j].append((cos,i))
            if cos>=.28:
                parent[find(j)]=find(i); links+=1
    labels={}
    output=[]
    for i,(name,_) in enumerate(docs):
        root=find(i)
        if root not in labels: labels[root]=len(labels)+1
        sim,j=max(neighbors[i])
        terms=', '.join(w for w,_ in sorted(vectors[i].items(),key=lambda kv:(-kv[1],kv[0]))[:3])
        output.append([name,f'Cluster {labels[root]}',docs[j][0],f'{min(1,max(0,sim)):.0%}',terms])
    output.sort(key=lambda x:(int(x[1].split()[-1]),x[0]))
    return result([('Abstracts',n),('Topic clusters',len(labels)),('Pairs above 28%',links),('Threshold','0.28')],['Title','Group','Closest text','Similarity','Top weighted terms'],output,['Groups use connected components of pairwise cosine links. Transitive members may not be directly similar to one another.','Words are tokenized in English and weighted by TF-IDF. Similarity is lexical, not proof of related scientific findings. No papers were retrieved.'])
