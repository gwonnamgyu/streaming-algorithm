"""Streaming membership and frequency benchmarks. Python 3.11+, standard library."""
from array import array
import csv
import hashlib
import math
from pathlib import Path
import random
import re
import shutil
from statistics import median
import struct
import sys
from time import perf_counter
from urllib.request import urlopen

URL = 'https://raw.githubusercontent.com/karpathy/char-rnn/master/data/tinyshakespeare/input.txt'
SHA = '86c4e6aa9db7c042ec79f339dcb96d42b0075e16b8fc2e86bf0ca57e2dc565ed'
NEG = 100_000

def prepare():
    path = Path('input.txt')
    if not path.exists():
        with urlopen(URL, timeout=60) as src, path.open('wb') as dst:
            shutil.copyfileobj(src, dst)
    with path.open('rb') as f:
        assert hashlib.file_digest(f, 'sha256').hexdigest() == SHA
    pattern = re.compile(rb"[a-z]+(?:'[a-z]+)*")
    with path.open('rb') as src, open('events.txt','wb') as out:
        for line in src:
            for word in pattern.findall(line.lower()):
                out.write(word+b'\n')

def events():
    with open('events.txt','rb') as f:
        for line in f:
            yield line[:-1]

def hashes(key, count):
    # One SHAKE call, distinct 32-bit words for each probe/row.
    return struct.unpack(f'<{count}I', hashlib.shake_256(key).digest(4*count))

class Bloom:
    __slots__ = ('m','k','buf')
    def __init__(self,m,k):
        if min(m,k)<1:
            raise ValueError('positive dimensions required')
        self.m,self.k=m,k
        self.buf=bytearray((m+7)//8)

    def add(self,key):
        for h in hashes(key,self.k):
            i=h%self.m
            self.buf[i//8] |= 1 << (i%8)

    def contains(self,key):
        for h in hashes(key,self.k):
            i=h%self.m
            if not self.buf[i//8] & (1 << (i%8)):
                return False
        return True

class CMS:
    __slots__ = ('w','d','buf')
    def __init__(self,w,d):
        if min(w,d)<1:
            raise ValueError('positive dimensions required')
        self.w,self.d=w,d
        self.buf=array('I',[0])*(w*d)
        assert self.buf.itemsize==4

    def add(self,key):
        for row,h in enumerate(hashes(key,self.d)):
            self.buf[row*self.w+h%self.w]+=1

    def estimate(self,key):
        return min(self.buf[row*self.w+h%self.w]
                   for row,h in enumerate(hashes(key,self.d)))

def size(obj):
    # Reachable state counted once per identity, including shared small integers.
    if isinstance(obj,dict):
        parts=[obj,*obj.keys(),*obj.values()]
    elif isinstance(obj,set):
        parts=[obj,*obj]
    else:
        parts=[obj]+[getattr(obj,k) for k in obj.__slots__]
    return sum(sys.getsizeof(v) for v in {id(p):p for p in parts}.values())

def ingest(cls,args):
    start=perf_counter()
    obj=cls(*args)
    if cls is dict:
        for key in events():
            obj[key]=obj.get(key,0)+1
    else:
        for key in events():
            obj.add(key)
    return obj,perf_counter()-start

def evaluate(obj,truth,seen):
    if isinstance(obj,Bloom):
        fn=sum(not obj.contains(k) for k in seen)
        fp=0
        for i in range(NEG):
            k=f'absent:{i}'.encode()
            assert k not in seen
            fp+=obj.contains(k)
        assert fn==0
        expected=(1-math.exp(-obj.k*len(seen)/obj.m))**obj.k
        return dict(fp=fp,fn=fn,fpr=fp/NEG,theory=expected)
    if isinstance(obj,CMS):
        err={k:obj.estimate(k)-v for k,v in truth.items()}
        assert min(err.values())>=0
        def mre(keys):
            return sum(err[k]/truth[k] for k in keys)/len(keys)
        return dict(mae=sum(err.values())/len(err),mre=mre(truth),
                    singleton=mre([k for k,v in truth.items() if v==1]),
                    frequent=mre([k for k,v in truth.items() if v>=100]),
                    exact=sum(e==0 for e in err.values())/len(err))
    return {}

def main():
    prepare()
    truth,_=ingest(dict,())
    seen,_=ingest(set,())
    n=sum(truth.values())
    assert seen==truth.keys() and (n,len(seen))==(203836,12373)
    print('events, distinct, singleton, frequent:',n,len(seen),
          sum(v==1 for v in truth.values()),sum(v>=100 for v in truth.values()),flush=True)
    specs=[(set,()),(dict,())]
    specs += [(Bloom,(m,k)) for m,k in [(32768,4),(65536,4),(131072,4),
                                        (65536,2),(65536,8),(131072,7)]]
    specs += [(CMS,(w,d)) for w,d in [(1024,4),(2048,4),(4096,4),(8192,4),
                                       (4096,2),(4096,8),(8192,2)]]
    rows={}
    rng=random.Random(42)
    for rep in range(3):
        order=specs.copy()
        rng.shuffle(order)
        for cls,args in order:
            obj,seconds=ingest(cls,args)
            key=(cls,args)
            if rep==0:
                a,b=args or (0,0)
                rows[key]=dict(kind=cls.__name__,a=a,b=b,state_bytes=size(obj),
                               **evaluate(obj,truth,seen))
            rows[key][f't{rep+1}']=seconds
            del obj
    for r in rows.values():
        r['seconds']=median(r[f't{i}'] for i in (1,2,3))
        r['rate']=n/r['seconds']
    fields='kind a b state_bytes t1 t2 t3 seconds rate fp fn fpr theory mae mre singleton frequent exact'.split()
    with open('results.csv','w',newline='') as out:
        writer=csv.DictWriter(out,fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows[s] for s in specs)

if __name__=='__main__':
    main()
