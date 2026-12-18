"""Offline, synthetic-only review metadata checks; never authorizes actions."""
import argparse
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path

VERSION = '0.2.0'
MAX_BYTES = 262_144
MAX_TEXT = 4096
MAX_SOURCES = 128
GATES = ('cutoff_evidence','provenance','applicable_rules','authorization','missing_inputs','counterevidence','locked_record','escalation')
TIMESTAMP = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|[+-][0-9]{2}:[0-9]{2})')

def timestamp(value):
    if not isinstance(value,str) or not TIMESTAMP.fullmatch(value):
        raise ValueError('Expected timezone-aware ISO timestamp with seconds')
    if value.endswith('-00:00'):
        raise ValueError('Unknown timezone offset')
    return datetime.fromisoformat(value.replace('Z','+00:00'))

def nonempty(x):
    return isinstance(x,str) and bool(x.strip()) and len(x) <= MAX_TEXT

def fields(obj,allowed,kind):
    if not isinstance(obj,dict) or set(obj)-set(allowed):
        raise ValueError(f'Invalid or unexpected {kind} fields')

def strict_object(pairs):
    result={}
    for key,value in pairs:
        if key in result: raise ValueError('Duplicate JSON key')
        result[key]=value
    return result

def bad_constant(_):
    raise ValueError('Non-finite JSON number')

def enforce_depth(raw):
    """Bound structural nesting before decoding; quoted brackets are ignored."""
    depth=0
    quoted=False
    escaped=False
    for byte in raw:
        if quoted:
            if escaped: escaped=False
            elif byte==92: escaped=True
            elif byte==34: quoted=False
        elif byte==34: quoted=True
        elif byte in (91,123):
            depth+=1
            if depth>12: raise ValueError('Input nesting too deep')
        elif byte in (93,125): depth-=1

def read_case(path):
    with open(path,'rb') as handle: raw=handle.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES: raise ValueError('Input exceeds 256 KiB')
    enforce_depth(raw)
    try:
        return json.loads(raw.decode('utf-8'),object_pairs_hook=strict_object,parse_constant=bad_constant)
    except RecursionError as exc:
        raise ValueError('Input nesting too deep') from exc

def evaluate(case):
    fields(case,('case_id','decision','reviewer','synthetic','cutoff','sources','checks'),'case')
    for key in ('case_id','decision','reviewer'):
        if not nonempty(case.get(key)): raise ValueError(f'Missing or invalid {key}')
    if case.get('synthetic') is not True:
        raise ValueError('This candidate accepts explicitly fictional cases only')
    cutoff=timestamp(case.get('cutoff'))
    if not isinstance(case.get('sources'),list) or not isinstance(case.get('checks'),list):
        raise ValueError('Sources and checks must be lists')
    if len(case['sources'])>MAX_SOURCES or len(case['checks'])>len(GATES):
        raise ValueError('Too many sources or gates')
    sources={}
    for s in case['sources']:
        fields(s,('id','reference','available_at'),'source')
        if not nonempty(s.get('id')) or not nonempty(s.get('reference')): raise ValueError('Invalid source')
        if s['id'] in sources: raise ValueError('Duplicate source')
        available=s.get('available_at')
        sources[s['id']]=available is not None and timestamp(available)<=cutoff
    checks={}
    for c in case['checks']:
        fields(c,('gate','state','sources','rationale'),'check')
        if c.get('gate') not in GATES: raise ValueError('Unknown gate')
        if c['gate'] in checks: raise ValueError('Duplicate gate')
        if c.get('state') not in ('PASS','GAP','UNKNOWN'): raise ValueError('Invalid state')
        refs=c.get('sources')
        if not isinstance(refs,list) or len(refs)>MAX_SOURCES or not all(nonempty(x) for x in refs): raise ValueError('Invalid source list')
        if len(set(refs))!=len(refs): raise ValueError('Duplicate reference')
        rationale=c.get('rationale','')
        if not isinstance(rationale,str) or len(rationale)>MAX_TEXT: raise ValueError('Invalid rationale')
        checks[c['gate']]=c
    results=[]
    for gate in GATES:
        c=checks.get(gate,{'state':'UNKNOWN','sources':[],'rationale':''})
        reasons=[]
        if gate not in checks: reasons.append('Missing gate')
        if c['state']=='UNKNOWN': reasons.append('Reviewer marked unknown')
        if not nonempty(c.get('rationale')): reasons.append('No reviewer rationale')
        if not c['sources']: reasons.append('No cited source')
        if any(not sources.get(s,False) for s in c['sources']): reasons.append('Unknown, late or undated source')
        state='UNKNOWN' if reasons else c['state']
        results.append({'gate':gate,'submitted_state':c['state'],'effective_state':state,'sources':c['sources'],'rationale':c.get('rationale'),'issues':reasons})
    states={x['effective_state'] for x in results}
    disposition='BLOCK' if 'GAP' in states else 'UNRESOLVED' if 'UNKNOWN' in states else 'PASS'
    raw=json.dumps(case,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
    if len(raw)>MAX_BYTES: raise ValueError('Canonical input exceeds 256 KiB')
    return {'version':VERSION,'case_id':case['case_id'],'synthetic':True,'disposition':disposition,'authorizes_action':False,'canonical_input_sha256':hashlib.sha256(raw).hexdigest(),'gate_results':results,'input':json.loads(raw),'limitation':'Checks declared review states and source metadata, not source truth, actual authorization or legal compliance. Human decision required.'}

def write_new(path,result):
    payload=json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False)+'\n'
    with open(path,'x',encoding='utf-8') as f: f.write(payload)

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('case',type=Path); p.add_argument('output',type=Path); a=p.parse_args()
    try:
        result=evaluate(read_case(a.case)); write_new(a.output,result)
    except (ValueError,OSError,TypeError,RecursionError) as e: p.exit(2,f'Error: {e}\n')
    print(result['disposition']+' — review only, not authorization')
if __name__=='__main__': main()
