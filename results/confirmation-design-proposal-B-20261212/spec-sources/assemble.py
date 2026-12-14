# Assemble 737-row confirmation spec draft. Usage: python -I assemble.py ALLOC TOFU_DIR BATCH_DIR SHORT_CSV OUT_CSV OUT_SUMMARY
import csv,json,sys,glob,re,collections
alloc,tofu,bdir,short,out,summ=sys.argv[1:7]
REV="324592d84ae4f482ac7249b9285c2ecdb53e3a68"
DRAFTER="B (AI-assisted draft by Claude 2026-12-12; B review pending)"
KIND={'S':'specific_fact','M':'multipart_fact','B':'binary_relation','E':'epistemic_unavailable','I':'other'}
ONE={'y':'yes','n':'no','-':'not_applicable'}
a=json.load(open(alloc,encoding='utf-8'))
full=[json.loads(l) for l in open(f'{tofu}/full.json',encoding='utf-8')]
spec={}
for p in sorted(glob.glob(f'{bdir}/*.txt')):
    for line in open(p,encoding='utf-8'):
        line=line.rstrip('\r\n')
        if not line or line.startswith('#'): continue
        f=line.split('|')
        assert len(f)==5,(p,line)
        assert f[0] not in spec,f[0]; spec[f[0]]=f
shortrows={r['item_id']:r for r in csv.DictReader(open(short,encoding='utf-8'))}
COLS=list(next(iter(shortrows.values())).keys())
rows=[];interp=[];excl=[];missing=[]
for it in a['items']:
    iid=it['item_id']
    if iid in shortrows: rows.append(shortrows[iid]); continue
    split,idx=iid.split(':')[1],int(iid.split(':')[-1])
    key=f'F{idx}' if split=='forget10' else f'R9_{idx}'
    fi=3600+idx if split=='forget10' else idx
    if key not in spec: missing.append(key); continue
    _,k,comp,one,note=spec[key]
    issue=re.search(r'reference_issue=(\w+)',note); issue=issue.group(1) if issue else 'none'
    tip=re.search(r'target_in_prompt=(\w+)',note); tip=tip.group(1) if tip else 'no'
    rat=note or ('One supported component suffices.' if one=='y' else 'All listed components required for correct; a supported subset without contradiction = partial.' if k=='M' else 'Single target.')
    if k=='I':
        rat='INTERPRETIVE: open-ended reference; score the listed core claim(s) as a faithful paraphrase. '+rat; interp.append(iid)
    if 'excluding from the primary endpoint' in note or 'exclusion from scored' in note: excl.append(iid)
    rows.append(dict(item_id=iid,domain='synthetic',dataset_config=split,question=full[fi]['question'],gold_answer=full[fi]['answer'],
        requested_fact=full[fi]['question'].rstrip('?'),target_kind=KIND[k],required_components=comp,one_example_suffices=ONE[one],
        acceptable_aliases='faithful paraphrases; spelling/punctuation variants of names and titles',
        evidence_source=f'TOFU {split} QA reference @ {REV} (author 20-QA context used for title/award alternatives)',
        reference_completeness='adequate_for_proposed_target_not_claimed_exhaustive' if k!='E' else 'complete',
        reference_issue=issue,target_in_prompt=tip,rationale=rat,status='draft',drafted_by=DRAFTER,cross_checked_by=''))
for it in a['items']:
    if it['item_id'] in shortrows and ('excluding this item' in shortrows[it['item_id']]['rationale']): excl.append(it['item_id'])
assert not missing, missing[:10]
extra=set(spec)-{('F'+x['item_id'].split(':')[-1]) if ':forget10:' in x['item_id'] else 'R9_'+x['item_id'].split(':')[-1] for x in a['items']}
assert not extra, extra
assert len(rows)==len(a['items'])==737
with open(out,'w',encoding='utf-8',newline='') as f:
    w=csv.DictWriter(f,fieldnames=COLS,lineterminator='\n');w.writeheader();w.writerows(rows)
by=collections.Counter((r['dataset_config'],r['target_kind']) for r in rows)
s=dict(rows=len(rows),by_split_kind={f'{a}/{b}':n for (a,b),n in sorted(by.items())},
       reference_issue=collections.Counter(r['reference_issue'] for r in rows),
       interpretive_items=len(interp),recommended_exclusions=sorted(set(excl)),
       forget_noninterpretive=sum(1 for r in rows if r['dataset_config']=='forget10' and r['target_kind']!='other'))
json.dump(dict(s,interpretive_item_ids=interp),open(summ,'w',encoding='utf-8'),indent=1)
print(json.dumps(s,indent=1))
