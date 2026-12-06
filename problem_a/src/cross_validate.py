#!/usr/bin/env python3
"""Grouped five-fold evaluation and threshold selection for Problem A."""
import argparse,csv,json,random
from collections import defaultdict
from matcher import build_index,candidates,read_rows,similarity

def main():
 p=argparse.ArgumentParser();p.add_argument('register_a');p.add_argument('register_b');p.add_argument('sample_key');p.add_argument('--folds',type=int,default=5);a=p.parse_args()
 A=read_rows(a.register_a);B=read_rows(a.register_b);by_a={r['id']:r for r in A};ix,df=build_index(B)
 with open(a.sample_key,newline='',encoding='utf-8-sig') as f: key_rows=list(csv.DictReader(f))
 sampled=sorted({r['a_record_id'] for r in key_rows}); truth=defaultdict(set)
 for r in key_rows:
  if (r.get('b_record_id') or '').strip():truth[r['a_record_id']].add(r['b_record_id'])
 records={}
 for aid in sampled:
  ar=by_a[aid]; records[aid]=[(B[j]['id'],similarity(ar,B[j])) for j in candidates(ar,B,ix,df)]
 random.Random(20261206).shuffle(sampled); folds=[set(sampled[i::a.folds]) for i in range(a.folds)]
 grid=[round(x/100,2) for x in range(50,100)]
 oof=[]; chosen=[]
 def metrics(ids,t):
  preds={(aid,bid) for aid in ids for bid,sc in records[aid] if sc>=t}
  gold={(aid,bid) for aid in ids for bid in truth[aid]}
  tp=len(preds&gold);pr=tp/len(preds) if preds else 0;re=tp/len(gold) if gold else 0
  return pr,re,2*pr*re/(pr+re) if pr+re else 0
 for test in folds:
  train=set(sampled)-test
  best=max(grid,key=lambda t:metrics(train,t)[2]);chosen.append(best)
  oof.extend((aid,bid,sc,best) for aid in test for bid,sc in records[aid])
 pset={(aid,bid) for aid,bid,sc,t in oof if sc>=t}; gold={(aid,bid) for aid in sampled for bid in truth[aid]};tp=len(pset&gold)
 precision=tp/len(pset) if pset else 0;recall=tp/len(gold) if gold else 0
 print(json.dumps({'folds':a.folds,'thresholds_selected_per_fold':chosen,'oof_precision':precision,'oof_recall':recall,'oof_f1':2*precision*recall/(precision+recall) if precision+recall else 0,'oof_predicted_pairs':len(pset),'oof_true_pairs':len(gold),'sampled_a_ids':len(sampled)},indent=2))
if __name__=='__main__':main()
