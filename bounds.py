"""Compare observed CMS errors to the Week 06 point-query threshold."""
import csv
import math
from stream import CMS, ingest, prepare

def main():
    prepare()
    truth,_ = ingest(dict,())
    n = sum(truth.values())
    with open('results.csv',newline='') as src, open('bounds.csv','w',newline='') as dst:
        writer = csv.writer(dst)
        writer.writerow(['w','d','epsilon_N','delta','p99','max','exceedances'])
        for row in csv.DictReader(src):
            if row['kind'] != 'CMS':
                continue
            w,d = int(row['a']),int(row['b'])
            sketch,_ = ingest(CMS,(w,d))
            errors = sorted(sketch.estimate(k)-v for k,v in truth.items())
            assert errors[0]>=0 and math.isclose(sum(errors)/len(errors),float(row['mae']))
            threshold = math.e*n/w
            writer.writerow([w,d,threshold,math.exp(-d),errors[math.ceil(.99*len(errors))-1],
                             errors[-1],sum(x>threshold for x in errors)])

if __name__=='__main__':
    main()
