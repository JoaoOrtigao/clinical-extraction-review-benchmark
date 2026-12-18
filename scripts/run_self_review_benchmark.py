"""Replay independent generic and detailed self-reviews of both first-pass arms."""
import collections,csv,datetime,itertools,hashlib,json,math,os,pathlib,random,shutil,statistics,subprocess,sys,time,urllib.request
P=pathlib.Path
root=P(__file__).resolve().parents[1]
source=P(sys.argv[1]).resolve()
out=P(sys.argv[2]).resolve()
assert out!=source
out.mkdir(parents=True,exist_ok=True)
fields=('age_years','hypertension_history','type_2_diabetes_history')
baselines=('minimal','detailed')
reviews=('generic','detailed')
def enc(x):return json.dumps(x,ensure_ascii=True,separators=(',',':'))
def jl(p):return [json.loads(s) for s in p.read_text(encoding='utf-8').splitlines() if s.strip()] if p.exists() else []
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def write(n,v):
 q=out/n;t=q.with_suffix('.tmp');t.write_text(json.dumps(v,indent=2)+'\n');t.replace(q)
def csvwrite(p,rows):
 with p.open('w',encoding='utf-8',newline='') as h:
  w=csv.DictWriter(h,list(rows[0]));w.writeheader();w.writerows(rows)
def snapshot(src,dst):
 if not dst.exists():shutil.copyfile(src,dst)
 assert hashlib.sha256(src.read_bytes()).digest()==hashlib.sha256(dst.read_bytes()).digest(),dst
def api(path,payload=None,timeout=210):
 body=enc(payload).encode() if payload is not None else b''
 method='GET' if payload is None else 'POST'
 req=f'{method} /api/{path} HTTP/1.0\r\nHost: localhost\r\nContent-Type: application/json\r\nContent-Length: {len(body)}\r\nConnection: close\r\n\r\n'.encode()+body
 cmd=['docker','exec','-i',os.environ.get('OLLAMA_CONTAINER','clinical-context-llama'),'bash','-c','exec 3<>/dev/tcp/127.0.0.1/11434; cat >&3; cat <&3']
 res=subprocess.run(cmd,input=req,capture_output=True,timeout=timeout,check=True)
 head,sep,b=res.stdout.partition(b'\r\n\r\n')
 if not sep or b' 200 ' not in head.splitlines()[0]:raise RuntimeError(repr((head[:200],b[:500])))
 return json.loads(b)
for n in ('synthetic_cases.jsonl','models.json','response_schema.json','gold.json','field_scores.csv','responses.jsonl','prompt_minimal.txt','prompt_detailed.txt'):
 snapshot(source/n,out/('baseline_'+n))
for a in reviews:snapshot(root/'prompts'/f'review_prompt_{a}.txt',out/f'review_prompt_{a}.txt')
write('input_hashes.json',{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in out.iterdir() if p.name.startswith(('baseline_','review_prompt_'))})
models=load(out/'baseline_models.json')
schema=load(out/'baseline_response_schema.json')
gold=load(out/'baseline_gold.json')
cases={r['case_id']:r['chart'] for r in jl(out/'baseline_synthetic_cases.jsonl')}
assert len(cases)==112 and len(models)==4
original_records=jl(out/'baseline_responses.jsonl')
original={(r['model'],r['case_id'],r['arm']):r['response']['response'] for r in original_records}
assert len(original_records)==len(original)==896 and set(original)==set(itertools.product(models,cases,baselines))
assert all(r['response']['done_reason']=='stop' and set(json.loads(r['response']['response']))==set(fields) for r in original_records)
base_fields={(r['model'],r['case_id'],r['arm'],r['field']):r for r in csv.DictReader((out/'baseline_field_scores.csv').open(encoding='utf-8'))}
assert len(base_fields)==2688
texts={a:(out/f'review_prompt_{a}.txt').read_text(encoding='utf-8-sig').strip() for a in reviews}
assert all(t.count('<case JSON>')==1 and t.count('<previous JSON>')==1 for t in texts.values())
if len(sys.argv)>3 and sys.argv[3]=='--preflight-only':
 print('Verified 112 cases, four configurations, 896 archived initial answers, both prompt snapshots. No GPU call made.')
 sys.exit(0)
path=out/'review_responses.jsonl'
rows=jl(path)
expected=set(itertools.product(models,cases,baselines,reviews))
done={(r['model'],r['case_id'],r['baseline'],r['review']):r for r in rows}
assert set(done)<=expected
# A later attempt may supersede an earlier transport error in the append-only log.
def mark(status,**extra):
 write('progress.json',dict(status=status,completed=sum('request_error' not in r['response'] for r in done.values()),expected=len(expected),**extra))
def score():
 detail=[]
 for (m,c,b,a),r in sorted(done.items()):
  try: ans=json.loads(r['response']['response'])
  except (ValueError,TypeError,KeyError): ans={}
  if r['response'].get('done_reason')!='stop' or not isinstance(ans,dict) or set(ans)!=set(fields):ans={}
  for f in fields:
   g=gold[c][f]; want=g['value']; expected_status='documented' if want is not None else 'not_documented'
   v=ans.get(f,{})
   if not isinstance(v,dict):v={}
   refs=v.get('evidence_refs')
   rs=set(refs) if isinstance(refs,list) and all(isinstance(x,str) for x in refs) else set()
   sem=set(g['semantic_refs']); exact=set(g.get('code_refs',[]))
   core=v.get('status')==expected_status and 'value' in v and type(v['value']) is type(want) and v['value']==want
   strict=core and ((rs==sem if f==fields[0] else bool(rs) and rs<=sem) if sem else refs==[])
   grounded=core and (bool(rs&sem) if sem else refs==[])
   initial=base_fields[m,c,b,f]
   bf=lambda key:initial[key]=='True'
   pos=f!=fields[0] and v.get('status')=='documented' and v.get('value') is True
   detail.append(dict(model=m,case_id=c,baseline=b,review=a,field=f,initial_value_status_ok=bf('value_status_ok'),review_value_status_ok=core,initial_fully_correct=bf('strict_semantic_ok'),review_fully_correct=strict,initial_grounded=bf('grounded_ok'),review_grounded=grounded,semantic_positive=bf('semantic_positive'),initial_false_positive=bf('false_positive'),review_false_positive=bool(pos and not sem),initial_exact_code_cited=bf('exact_code_grounded'),review_exact_code_cited=bool(pos and rs&exact),initial_output=enc(json.loads(original[m,c,b])[f]),review_output=enc(v)))
 if not detail:return
 csvwrite(out/'paired_field_results.csv',detail)
 summary=[]
 for (m,b,a) in itertools.product(models,baselines,reviews):
  for f in ('all',*fields):
   sub=[r for r in detail if (r['model'],r['baseline'],r['review'])==(m,b,a) and (f=='all' or f==r['field'])]
   rrs=[r for r in done.values() if (r['model'],r['baseline'],r['review'])==(m,b,a)]
   valid=0
   for r in rrs:
    try:
     vals=json.loads(r['response']['response'])
     valid+=r['response'].get('done_reason')=='stop' and isinstance(vals,dict) and set(vals)==set(fields)
    except (KeyError,TypeError,ValueError):pass
   row=dict(model=m,model_name=models[m]['name'],baseline=b,review=a,field=f,fields=len(sub),requests=len(rrs),valid_json=valid)
   for short,k0,k1 in [('value','initial_value_status_ok','review_value_status_ok'),('strict','initial_fully_correct','review_fully_correct'),('grounded','initial_grounded','review_grounded')]:
    wins=sum(not x[k0] and x[k1] for x in sub); losses=sum(x[k0] and not x[k1] for x in sub)
    row.update({f'{short}_before':sum(r[k0] for r in sub),f'{short}_after':sum(r[k1] for r in sub),f'{short}_fixed':wins,f'{short}_broke':losses})
    if f!='all':
     n=wins+losses
     row[f'{short}_exact_p']=min(1,2*sum(math.comb(n,i) for i in range(min(wins,losses)+1))/2**n) if n else 1.
    else:row[f'{short}_exact_p']=''
   for prefix in ('initial','review'):
    for metric in ('false_positive','exact_code_cited'):row[prefix+'_'+metric]=sum(x[prefix+'_'+metric] for x in sub)
    row[prefix+'_supported_positive']=sum(x['semantic_positive'] and x[prefix+'_grounded'] for x in sub)
   summary.append(row)
 csvwrite(out/'review_summary.csv',summary)
 cols=['# Semantic extraction benchmark: independent self-review','',
       f'{len(done)}/{len(expected)} review combinations recorded. Each review saw the same original synthetic record and the unchanged model answer from its assigned first-pass prompt. The generic and detailed reviews never saw each other.', '',
       '| Model | First-pass prompt | Review prompt | Fully correct fields before | After | Fixed | Broke |',
       '|---|---|---|---:|---:|---:|---:|']
 for r in summary:
  if r['field']=='all':
   cols.append('| {model_name} | {baseline} | {review} | {strict_before} / {fields} | {strict_after} / {fields} | {strict_fixed} | {strict_broke} |'.format(**r))
 cols+=['','The same semantic reference and citation rules were used before and after review. Diagnosis documentation, cited evidence, and exact-code agreement are separate outcomes. Per-field paired exact tests are exploratory and not adjusted for multiple comparisons. These are synthetic records, not real-world clinical evidence.','']
 (out/'REPORT.md').write_text('\n'.join(cols),encoding='utf-8')
if len(sys.argv)>3 and sys.argv[3]=='--score-only':
 score();sys.exit(0)
mark('checking_runtime')
try:
 installed={r['name']:r['digest'] for r in api('tags')['models']}
 assert all(installed.get(v['ollama_tag'])==v['manifest_sha256'] for v in models.values())
except Exception as e:
 mark('blocked',error=str(e));raise
pre=load(out/'preflight.json') if (out/'preflight.json').exists() else {}
blocked={}
order=sorted(cases);random.Random(20261217).shuffle(order)
def compose(m,c,b,a):
 return texts[a].replace('<case JSON>',enc(cases[c])).replace('<previous JSON>',original[m,c,b])
def run(m,c,b,a):
 v=models[m]; req=dict(model=v['ollama_tag'],format=schema,prompt=compose(m,c,b,a),options=v['options'],stream=False,keep_alive='10m')
 if v['think'] is not None:req['think']=v['think']
 t=time.monotonic()
 for attempt in range(2):
  try:
   ret=api('generate',req,timeout=260)
   break
  except Exception as e:ret={'request_error':str(e)}
 return dict(model=m,case_id=c,baseline=b,review=a,wall_seconds=round(time.monotonic()-t,3),response=ret)
def save(r):
 with path.open('a',encoding='utf-8') as h:h.write(enc(r)+'\n')
 done[r['model'],r['case_id'],r['baseline'],r['review']]=r
def ok(key):return key in done and 'request_error' not in done[key]['response']
for m,v in models.items():
 if all(ok((m,c,b,a)) for c,b,a in itertools.product(cases,baselines,reviews)):continue
 try:
  mark('preflight',model=m)
  largest=max(itertools.product(cases,baselines,reviews),key=lambda x:len(compose(m,*x).encode()))
  key=(m,*largest)
  check=done[key] if ok(key) else run(*key)
  ans=check['response']
  if 'request_error' in ans:raise RuntimeError(ans['request_error'])
  gpu=next((z for z in api('ps')['models'] if z['name']==v['ollama_tag']),{})
  assert gpu.get('size_vram') and gpu['size_vram']==gpu.get('size'),gpu
  assert gpu.get('context_length') in (None,v['options']['num_ctx']),gpu
  limit=v['options']['num_ctx']-v['options']['num_predict']
  assert 0<ans.get('prompt_eval_count',0)<limit,ans.get('prompt_eval_count')
  pre[m]=dict(case_id=largest[0],baseline=largest[1],review=largest[2],prompt_tokens=ans['prompt_eval_count'],context=gpu.get('context_length'),gpu_memory=gpu.get('size_vram'))
  write('preflight.json',pre)
  if not ok(key):save(check)
  for i,c in enumerate(order):
   seq=list(itertools.product(baselines,reviews))
   shift=i%4;seq=seq[shift:]+seq[:shift]
   for b,a in seq:
    key=(m,c,b,a)
    if ok(key):continue
    result=run(*key);save(result)
    mark('running',model=m,case_id=c,baseline=b,review=a)
    z=result['response']
    print(m,c,b,a,len(done),result['wall_seconds'],z.get('done_reason'),flush=True)
    if 'request_error' in z:raise RuntimeError(z['request_error'])
    if not 0<z.get('prompt_eval_count',0)<limit:raise RuntimeError('Review prompt exceeded the safe input token bound.')
 except Exception as e:
  blocked[m]=str(e);write('blocked.json',blocked);print(m,'blocked',str(e),flush=True)
 finally:
  try:api('generate',dict(model=v['ollama_tag'],keep_alive=0),timeout=25)
  except Exception:pass
score()
errors=sum('request_error' in r['response'] for r in done.values())
mark('complete' if not blocked and not errors and set(done)==expected else 'partial',blocked=blocked,request_errors=errors)
