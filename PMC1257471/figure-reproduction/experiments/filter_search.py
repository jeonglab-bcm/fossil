import sys,re
import numpy as np
def load(p):
    nodes=[];cases=[];inc=False
    for l in open(p,errors='replace'):
        if l.startswith('node '): nodes.append(re.match(r'node\s+(\S+?)\s*\(',l).group(1))
        elif l.startswith('cases'): inc=True
        elif inc and l.startswith('['): cases.append([t.strip() for t in l.strip().strip('[],').split(',')])
    lab=[c[0] for c in cases]; X=np.array([[float(v) for v in c[1:]] for c in cases])
    return nodes[1:],lab,X
p,keepl=sys.argv[1],sys.argv[2].split(',')
probes,lab,X=load(p)
print(X.shape, X.min(), X.max(), sorted(set(lab)))
for subset in ('all','two'):
    Z=X if subset=='all' else X[[l in keepl for l in lab]]
    for lo,hi in ((100,16000),(20,16000),(100,45000),(10,16000),(1,1e9)):
        T=np.clip(Z,lo,hi); mx=T.max(0); mn=T.min(0)
        for r,dd in ((5,500),(3,100),(5,100),(3,500),(10,1000)):
            print(subset,lo,hi,'ratio',r,'diff',dd,'->',int(((mx/mn>r)&(mx-mn>dd)).sum()), end=' ; ')
        print()
