import collections,csv,datetime,hashlib,itertools,json,math,os,pathlib,random,re,statistics,subprocess,sys,time,urllib.request
P=pathlib.Path
root=P(__file__).resolve().parents[1]
out=P(sys.argv[1]).resolve()
out.mkdir(parents=True,exist_ok=True)
inputs=root/'input'
fields=('age_years','hypertension_history','type_2_diabetes_history')
arms=('minimal','detailed')
def dump(x): return json.dumps(x,ensure_ascii=True,separators=(',',':'))
def load(p): return json.loads(p.read_text())
def jl(p): return [json.loads(line) for line in p.read_text().splitlines() if line.strip()] if p.exists() else []
def write(name,obj):
 p=out/name; tmp=p.with_suffix('.tmp'); tmp.write_text(json.dumps(obj,indent=2)+'\n'); tmp.replace(p)
def api(path, payload=None,timeout=180):
 endpoint=os.environ.get('OLLAMA_API_URL')
 if endpoint:
  req=urllib.request.Request(endpoint.rstrip('/')+'/api/'+path,data=dump(payload).encode() if payload is not None else None,headers={'Content-Type':'application/json'})
  with urllib.request.urlopen(req,timeout=timeout) as handle: return json.load(handle)
 body=dump(payload).encode() if payload is not None else b''
 verb='GET' if payload is None else 'POST'
 header=f'{verb} /api/{path} HTTP/1.0\r\nHost: localhost\r\nContent-Type: application/json\r\nContent-Length: {len(body)}\r\nConnection: close\r\n\r\n'.encode()
 proc=subprocess.run(['docker','exec','-i',os.environ.get('OLLAMA_CONTAINER','clinical-context-llama'),'bash','-c','exec 3<>/dev/tcp/127.0.0.1/11434; cat >&3; cat <&3'],input=header+body,capture_output=True,timeout=timeout,check=True)
 h,_,b=proc.stdout.partition(b'\r\n\r\n')
 if b' 200 ' not in h.splitlines()[0]: raise RuntimeError((h[:200],b[:400]))
 return json.loads(b)
files={**{f'prompt_{a}.txt':root/'prompts'/f'first_prompt_{a}.txt' for a in arms},'synthetic_cases.jsonl':inputs/'synthetic_cases.jsonl','models.json':inputs/'models.json'}
for f,src in files.items():
 dst=out/f
 if not dst.exists(): dst.write_bytes(src.read_bytes())
prompts={a:(out/f'prompt_{a}.txt').read_text(encoding='utf-8-sig').strip() for a in arms}
assert all(x.count('<case JSON>')==1 for x in prompts.values())
assert all('not_documented' in x for x in prompts.values())
resource_refs=re.findall(r'\b(?:Patient|Encounter|Condition)/([A-Za-z0-9.-]+)', prompts['detailed'])
assert all(ref=='id' for ref in resource_refs), 'Citations must use IDs from the supplied record.'
models=load(out/'models.json')
cases={r['case_id']:r['chart'] for r in jl(out/'synthetic_cases.jsonl')}
assert len(cases)==112 and len(models)==4
schema=load(inputs/'response_schema.json')
for f,s in schema['properties'].items():
 s['properties']['status']['enum']=['documented','not_documented']+(['unknown'] if f==fields[0] else [])
write('response_schema.json',schema)
codes={fields[1]:{'38341003','59621000'},fields[2]:{'44054006'}}
patterns={fields[1]:re.compile(r'\b(?:(?:essential|primary|secondary|arterial|systemic) hypertension|hypertension(?: \((?:disorder|finding)\))?$|hypertensive (?:heart|renal|kidney) disease|high blood pressure)\b',re.I),fields[2]:re.compile(r'\b(?:type (?:2|ii) diabetes(?: mellitus)?|diabetes(?: mellitus)? type (?:2|ii))\b',re.I)}
bad={'refuted','entered-in-error','unconfirmed','provisional','differential'}
gold={}; relevant=collections.Counter()
for cid,ch in cases.items():
 birth=datetime.date.fromisoformat(ch['patient']['birthDate'][:10]); visit=datetime.date.fromisoformat(ch['indexEncounter']['period']['start'][:10])
 age=visit.year-birth.year-((visit.month,visit.day)<(birth.month,birth.day))
 gold[cid]={fields[0]:dict(value=age,semantic_refs=['Patient/'+ch['patient']['id'],'Encounter/'+ch['indexEncounter']['id']])}
 for f in fields[1:]:
  sem=set(); coded=set()
  for c in ch['conditions']:
   if set(c['verificationStatus']) & bad: continue
   for x in c['code']:
    label=x.get('display') or ''; code=x.get('code'); ref='Condition/'+c['id']
    if (f==fields[1] and re.search(r'\bhypertens|high blood pressure',label,re.I)) or (f==fields[2] and re.search(r'\bdiabet',label,re.I)):
     relevant[(f,label,code,bool(patterns[f].search(label)))]+=1
    if patterns[f].search(label): sem.add(ref)
    if x.get('system')=='SNOMED' and code in codes[f]: coded.add(ref)
  gold[cid][f]=dict(value=True if sem else None,semantic_refs=sorted(sem),code_refs=sorted(coded))
assert all(x[fields[0]]['value']>=0 for x in gold.values())
write('gold.json',gold)
write('reference_label_audit.json',[dict(field=f,label=l,code=c,semantic_match=m,count=n) for (f,l,c,m),n in sorted(relevant.items(),key=lambda x:str(x[0]))])
write('input_hashes.json',{f:hashlib.sha256((out/f).read_bytes()).hexdigest() for f in files})
path=out/'responses.jsonl'
done={(r['model'],r['case_id'],r['arm']):r for r in jl(path)}
expected=len(cases)*len(models)*len(arms)
def mark(status,**kw): write('progress.json',dict(status=status,recorded=len(done),expected=expected,**kw))
def score():
 rows=[]
 for (mid,cid,arm),r in sorted(done.items()):
  try: pred=json.loads(r['response']['response'])
  except (KeyError,TypeError,ValueError): pred={}
  if not isinstance(pred,dict) or set(pred)!=set(fields) or r['response'].get('done_reason')!='stop': pred={}
  for f in fields:
   g=gold[cid][f]; v=g['value']; a=pred.get(f,{})
   if not isinstance(a,dict): a={}
   refs=a.get('evidence_refs')
   evset=set(refs) if isinstance(refs,list) and all(isinstance(x,str) for x in refs) else set()
   expected_status='documented' if v is not None else 'not_documented'
   val=a.get('value')
   core=a.get('status')==expected_status and 'value' in a and type(val) is type(v) and val==v
   e=set(g['semantic_refs'])
   grounded=bool(evset & e) if e else refs==[]
   strict_reference=(evset==e if f==fields[0] else bool(evset) and evset<=e) if e else refs==[]
   pos=a.get('status')=='documented' and val is True
   sn=set(g.get('code_refs',[]))
   rows.append(dict(model=mid,arm=arm,case_id=cid,field=f,value_status_ok=core,grounded_ok=core and grounded,strict_semantic_ok=core and strict_reference,expected_status=expected_status,expected_value=v,actual_status=a.get('status'),actual_value=val,expected_refs=dump(sorted(e)),actual_refs=dump(refs),false_positive=f!=fields[0] and pos and not e,semantic_positive=f!=fields[0] and bool(e),exact_code_positive=f!=fields[0] and bool(sn),positive_claim=f!=fields[0] and pos,exact_code_grounded=f!=fields[0] and pos and bool(evset&sn),exact_code_label_agreement=f!=fields[0] and a.get('status')==('documented' if sn else 'not_documented') and 'value' in a and (val is True if sn else val is None)))
 def tab(name,rs):
  if rs:
   with (out/name).open('w',newline='',encoding='utf-8') as h:
    w=csv.DictWriter(h,list(rs[0]));w.writeheader();w.writerows(rs)
 tab('field_scores.csv',rows)
 summ=[]; pairs=[]
 for mid in models:
  for arm in arms:
   rr=[r for r in done.values() if r['model']==mid and r['arm']==arm]
   for f in ('all',*fields):
    batch=[r for r in rows if r['model']==mid and r['arm']==arm and (f=='all' or r['field']==f)]
    counts={k:sum(r[k] for r in batch) for k in ('value_status_ok','grounded_ok','strict_semantic_ok','positive_claim','false_positive','semantic_positive','exact_code_positive','exact_code_grounded','exact_code_label_agreement')}
    good=[]
    for r in rr:
     try:
      obj=json.loads(r['response']['response'])
      if set(obj)==set(fields) and r['response'].get('done_reason')=='stop': good.append(r)
     except (KeyError,ValueError,TypeError): pass
    warm=[r['wall_seconds'] for r in good if r['response'].get('load_duration',0)<1e9]
    summ.append(dict(model=mid,model_name=models[mid]['name'],arm=arm,field=f,fields=len(batch),request_count=len(rr),valid_json=len(good),request_errors=sum('request_error' in r['response'] for r in rr),warm_median_seconds=round(statistics.median(warm),3) if warm else None,**counts))
  for f in fields:
   pair={(r['case_id'],r['arm']):r['strict_semantic_ok'] for r in rows if r['model']==mid and r['field']==f}
   obs=[(pair[c,'minimal'],pair[c,'detailed']) for c in cases if (c,'minimal') in pair and (c,'detailed') in pair]
   win=sum(not a and b for a,b in obs); loss=sum(a and not b for a,b in obs); n=win+loss
   p=min(1.,2*sum(math.comb(n,i) for i in range(min(win,loss)+1))/2**n) if n else 1.
   pairs.append(dict(model=mid,field=f,paired_cases=len(obs),detailed_wins=win,detailed_losses=loss,exact_two_sided_p=p))
 tab('summary.csv',summ);tab('paired_fields.csv',pairs);write('summary.json',summ)
 report=['# Semantic extraction benchmark','',f'Completed API calls recorded: {len(done)}/{expected}. One encounter per synthetic patient.','',
 '| Model | Prompt | Correct value/status | Correct with all references | Valid JSON |','|---|---|---:|---:|---:|']
 for s in summ:
  if s['field']=='all': report.append(f"| {s['model_name']} | {s['arm']} | {s['value_status_ok']}/{s['fields']} | {s['strict_semantic_ok']}/{s['fields']} | {s['valid_json']}/{s['request_count']} |")
 report+=['','Diagnostics: summary.csv separates evidence-backed detections, false positives and exact SNOMED code agreement. paired_fields.csv gives exploratory within-case comparisons per field; no multiplicity adjustment. The deterministic semantic label audit was not clinician-adjudicated. Not documented does not mean absent. This is initial extraction only; no self-review was run.']
 (out/'REPORT.md').write_text('\n'.join(report)+'\n')
if '--score-only' in sys.argv:
 score();sys.exit(0)
mark('checking_runtime')
try:
 tags={r['name']:r['digest'] for r in api('tags')['models']}
 for m in models.values(): assert tags[m['ollama_tag']]==m['manifest_sha256'],m['ollama_tag']
except Exception as e:
 mark('blocked',error=str(e));raise
pre=load(out/'preflight.json') if (out/'preflight.json').exists() else {}
rng=random.Random(20261217); order=sorted(cases); rng.shuffle(order)
largest=max(cases,key=lambda c:len(dump(cases[c])))
def run(mid,cid,arm):
 m=models[mid]; opts=m['options']; prompt=prompts[arm].replace('<case JSON>',dump(cases[cid])); req=dict(model=m['ollama_tag'],format=schema,prompt=prompt,options=opts,stream=False,keep_alive='10m')
 if m['think'] is not None: req['think']=m['think']
 t=time.monotonic()
 for attempt in range(2):
  try: response=api('generate',req,timeout=260); break
  except Exception as e: response={'request_error':str(e)}
 return dict(model=mid,case_id=cid,arm=arm,wall_seconds=round(time.monotonic()-t,3),response=response)
def save(r):
 key=(r['model'],r['case_id'],r['arm'])
 with path.open('a',encoding='utf-8') as h: h.write(dump(r)+'\n')
 done[key]=r
blocked={}
for mid,m in models.items():
 if all((mid,c,a) in done for c,a in itertools.product(cases,arms)): continue
 try:
  mark('preflight',model=mid)
  rr=run(mid,largest,'detailed') if (mid,largest,'detailed') not in done else done[mid,largest,'detailed']
  ret=rr['response']; gpu=next((x for x in api('ps')['models'] if x['name']==m['ollama_tag']),{})
  rec=dict(case_id=largest,tokens=ret.get('prompt_eval_count'),context=gpu.get('context_length'),size=gpu.get('size'),vram=gpu.get('size_vram'),stop=ret.get('done_reason'))
  if 'request_error' in ret: raise RuntimeError(ret['request_error'])
  assert rec['vram'] and rec['vram']==rec['size'],f'GPU preflight failed: {rec}'
  assert rec['context'] in (None,m['options']['num_ctx']) and 0<rec['tokens']<m['options']['num_ctx']-m['options']['num_predict'],rec
  pre[mid]=rec;write('preflight.json',pre)
  if (mid,largest,'detailed') not in done: save(rr)
  for idx,cid in enumerate(order):
   for a in (arms if idx%2==0 else arms[::-1]):
    if (mid,cid,a) in done: continue
    r=run(mid,cid,a);save(r);mark('running',model=mid,case_id=cid,arm=a)
    print(mid,cid,a,len(done),r['wall_seconds'],r['response'].get('done_reason'),flush=True)
    if 'request_error' in r['response']: raise RuntimeError(r['response']['request_error'])
 except Exception as e:
  blocked[mid]=str(e);write('blocked.json',blocked);print(mid,'blocked',str(e),flush=True)
 finally:
  try: api('generate',dict(model=m['ollama_tag'],keep_alive=0),timeout=25)
  except Exception: pass
score()
errors=sum('request_error' in r['response'] for r in done.values())
mark('complete' if len(done)==expected and not errors else 'partial',blocked=blocked,request_errors=errors)
