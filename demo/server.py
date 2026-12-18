"""Local-only demonstration wrapper around the unchanged Python review engine."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import secrets
import socket
from pathlib import Path
import webbrowser
from demo.cases import get_cases
from prototype.review import evaluate, GATES, enforce_depth, strict_object, bad_constant

APP_VERSION = '0.3.0'
ROOT = Path(__file__).resolve().parent / 'static'
MAX_REQUEST = 16_384
MAX_REASON = 500
STATIC = {'/':('index.html','text/html; charset=utf-8'),
          '/project':('project.html','text/html; charset=utf-8'),
          '/app.css':('app.css','text/css; charset=utf-8'),
          '/app.js':('app.js','text/javascript; charset=utf-8')}
CASES = {c['id']:c for c in get_cases()}
FINDINGS = ('PASS','GAP','UNKNOWN')
DISPOSITIONS = ('PASS','BLOCK','UNRESOLVED')
FLAGS = ('NONE','MISSING','CONFLICT','LATE','VIOLATION','UNSURE')

def parse_body(raw):
    if len(raw) > MAX_REQUEST: raise ValueError('Request too large')
    enforce_depth(raw)
    return json.loads(raw.decode('utf-8'),object_pairs_hook=strict_object,parse_constant=bad_constant)

def review_exercise(data):
    keys={'case_id','finding','sources','rationale','manual_disposition','evidence_flag','elapsed_ms'}
    if not isinstance(data,dict) or set(data)!=keys: raise ValueError('Unexpected or missing fields')
    if not isinstance(data['case_id'],str) or data['case_id'] not in CASES: raise ValueError('Unknown exercise')
    if data['finding'] not in FINDINGS or data['manual_disposition'] not in DISPOSITIONS or data['evidence_flag'] not in FLAGS:
        raise ValueError('Choose a finding, disposition and evidence condition')
    reason=data['rationale']
    if not isinstance(reason,str) or not reason.strip() or len(reason)>MAX_REASON: raise ValueError('Provide a fictional explanation of 1–500 characters')
    elapsed=data['elapsed_ms']
    if type(elapsed) is not int or not 0<=elapsed<=86_400_000: raise ValueError('Invalid elapsed time')
    exercise=CASES[data['case_id']]
    known={s['id'] for s in exercise['sources']}
    refs=data['sources']
    if not isinstance(refs,list) or len(refs)>len(known) or any(not isinstance(x,str) or x not in known for x in refs) or len(set(refs))!=len(refs):
        raise ValueError('Choose valid, distinct exercise sources')
    engine_input={'case_id':exercise['id'],'decision':exercise['decision'],'reviewer':'fictional participant',
        'synthetic':True,'cutoff':exercise['cutoff'],
        'sources':[{'id':s['id'],'reference':s['title']+': '+s['description'],'available_at':s['available_at']} for s in exercise['sources']],
        'checks':[{'gate':g,'state':data['finding'] if g==exercise['focus'] else 'PASS',
            'sources':refs if g==exercise['focus'] else ['C0'],
            'rationale':reason if g==exercise['focus'] else 'Fictional premise: seven non-focus controls supported.'} for g in GATES]}
    result=evaluate(engine_input)
    return {'app_version':APP_VERSION,'review_type':'synthetic exercise, not actual audit',
        'manual':{'disposition':data['manual_disposition'],'evidence_flag':data['evidence_flag'],
                  'finding':data['finding'],'sources':refs,'rationale':reason,'elapsed_ms':elapsed},
        'focus_gate':exercise['focus'],'engine':result,
        'limitation':'No independent source truth check; result reflects declared human findings and metadata. First-party exercise, not an authorization.'}

class LocalServer(ThreadingHTTPServer):
    daemon_threads=True
    allow_reuse_address=False
    def __init__(self):
        super().__init__(('127.0.0.1',0),Handler)
        self.origin=f'http://127.0.0.1:{self.server_address[1]}'
        self.token=secrets.token_urlsafe(32)

class Handler(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.0'
    server_version='EvidenceCommons'
    sys_version=''
    def setup(self):
        super().setup()
        self.connection.settimeout(5)
    def log_message(self,*args):
        pass  # no participant text recorded
    def reply(self,status,content,content_type):
        self.send_response(status)
        for k,v in {
            'Content-Type':content_type,'Content-Length':str(len(content)),
            'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY',
            'Referrer-Policy':'no-referrer','Permissions-Policy':'camera=(), microphone=(), geolocation=()',
            'Content-Security-Policy':"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'; object-src 'none'"
        }.items(): self.send_header(k,v)
        self.end_headers()
        try: self.wfile.write(content)
        except (BrokenPipeError,ConnectionResetError): pass
    def respond_json(self,status,data):
        self.reply(status,json.dumps(data,ensure_ascii=True,allow_nan=False).encode(), 'application/json; charset=utf-8')
    def valid_host(self):
        return self.headers.get_all('Host')==[self.server.origin.removeprefix('http://')]
    def reject(self,status,message):
        self.respond_json(status,{'error':message})
    def do_GET(self):
        if not self.valid_host(): return self.reject(403,'Local host required')
        if self.path == '/api/cases':
            if self.headers.get('Sec-Fetch-Site') not in (None,'same-origin','none'):
                return self.reject(403,'Same-origin request required')
            return self.respond_json(200,{'cases':get_cases(),'token':self.server.token,'version':APP_VERSION})
        if self.path not in STATIC: return self.reject(404,'Not found')
        filename,typ=STATIC[self.path]
        return self.reply(200,(ROOT/filename).read_bytes(),typ)
    def do_POST(self):
        if not self.valid_host(): return self.reject(403,'Local host required')
        if self.path != '/api/review': return self.reject(404,'Not found')
        if self.headers.get_all('Origin')!=[self.server.origin] or self.headers.get_all('X-Review-Token')!=[self.server.token]:
            return self.reject(403,'Same-origin session token required')
        if self.headers.get_all('Content-Type')!=['application/json'] or self.headers.get_all('Transfer-Encoding'):
            return self.reject(415,'JSON request required')
        sizes=self.headers.get_all('Content-Length')
        if not sizes or len(sizes)!=1 or not sizes[0].isascii() or not sizes[0].isdigit() or len(sizes[0])>6:
            return self.reject(400,'Invalid content length')
        size=int(sizes[0])
        if not 0<size<=MAX_REQUEST: return self.reject(413,'Request too large or empty')
        try:
            raw=self.rfile.read(size)
            if len(raw)!=size: raise ValueError('Incomplete request')
            result=review_exercise(parse_body(raw))
        except (ValueError,TypeError,RecursionError,UnicodeError,socket.timeout):
            return self.reject(400,'Invalid exercise submission; use the form and fictional text only')
        self.respond_json(200,result)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--open',action='store_true',help='Open the local browser automatically')
    args=parser.parse_args()
    with LocalServer() as server:
        print(f'Evidence Commons: {server.origin}/ (Ctrl+C to stop)',flush=True)
        if args.open: webbrowser.open(server.origin+'/')
        try: server.serve_forever()
        except KeyboardInterrupt: pass

if __name__=='__main__': main()
