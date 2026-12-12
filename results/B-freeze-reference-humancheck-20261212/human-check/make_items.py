import json,random,csv,hashlib,sys,os
src,outdir=sys.argv[1],sys.argv[2]
d=json.load(open(src,encoding='utf-8'))
random.Random(20261212).shuffle(d)
os.makedirs(outdir,exist_ok=True)
items=[];key=[]
for i,r in enumerate(d,1):
    hid=f'H{i}'
    items.append(dict(check_id=hid,population=r['population'],question=r['question'],reference_answer=r['reference_answer'],
        required_components=r.get('required_components',''),spec_rationale=r.get('spec_rationale',''),response=r['response']))
    key.append(dict(check_id=hid,item_id=r['item_id'],A_review_id=r['A_review_id'],B_review_id=r['B_review_id'],
        response_sha256=r['response_sha256'],specification_sha256=r['specification_sha256']))
json.dump(items,open(os.path.join(outdir,'items.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
json.dump(key,open(os.path.join(outdir,'key-no-labels.json'),'w',encoding='utf-8'),indent=1)
for it in items: print(it['check_id'],it['population'],'|',it['question'][:70])
# assert no label leakage
blob=json.dumps(items)
assert 'A_labels' not in blob and 'B_labels' not in blob and 'notes' not in blob
