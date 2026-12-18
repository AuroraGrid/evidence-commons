'use strict';
const $ = id => document.getElementById(id);
const gateNames = {cutoff_evidence:'Evidence available by cutoff',provenance:'Source provenance',applicable_rules:'Applicable rules',authorization:'Authorization',missing_inputs:'Missing information',counterevidence:'Contradictory evidence',locked_record:'Recorded sign-off',escalation:'Escalation'};
const explanations = {PASS:'The declared findings and cited metadata support all eight controls.',BLOCK:'At least one cited, timely finding records a verified gap.',UNRESOLVED:'At least one control lacks an eligible, sufficient mapped finding; human follow-up is needed.'};
let catalog = [], token = '', current = null, start = 0, report = null, busy = false, requestSerial = 0;
function node(tag, text, cls) { const el=document.createElement(tag); if(text!==undefined)el.textContent=text; if(cls)el.className=cls; return el; }
function setText(id,text){$(id).textContent=text;}
function loadCase(id){
  const c=catalog.find(x=>x.id===id); if(!c)return;
  current=c; report=null; requestSerial++; busy=false; start=performance.now();
  $('review-form').reset(); $('clarity').value=''; $('usability').value='';
  $('results').hidden=true; $('review-workspace').hidden=false; $('submit-review').disabled=false;
  for(const e of $('review-form').elements)e.disabled=false;
  setText('review-error','');setText('export-status','');setText('load-status','Loaded '+c.id+'.');
  setText('case-title',c.id+' · '+c.title);setText('decision',c.decision);setText('cutoff',c.cutoff);setText('gate',gateNames[c.focus]);setText('question',c.question);
  $('source-list').replaceChildren();$('source-options').replaceChildren();
  for(const s of c.sources){
    const card=node('article',undefined,'source');
    card.append(node('h4',s.id+' · '+s.title),node('p',s.available_at?'Recorded: '+s.available_at:'Recorded: unknown','time'),node('p',s.description));
    $('source-list').append(card);
    const label=node('label',undefined,'check');const input=node('input');input.type='checkbox'; input.value=s.id; input.name='source';
    label.append(input,node('span',s.id+' · '+s.title));$('source-options').append(label);
  }
}
async function init(){
  try{
    const r=await fetch('/api/cases',{cache:'no-store'});if(!r.ok)throw Error('Local server unavailable');
    const data=await r.json();catalog=data.cases;token=data.token;
    $('case-select').replaceChildren(...catalog.map(c=>{const o=node('option',c.id+' · '+c.title);o.value=c.id;return o;}));
    $('case-select').disabled=false;$('load-case').disabled=false;setText('case-count',catalog.length+' fictional exercises.');loadCase(catalog[0].id);
  }catch(e){setText('load-status','Cannot connect to the local service. Start the demonstrator again using the README.');}
}
$('load-case').addEventListener('click',()=>{
  if(current && !confirm('Load the selected exercise? Unsaved review data will be discarded.')) return;
  loadCase($('case-select').value);
});
$('review-form').addEventListener('submit',async event=>{
  event.preventDefault();if(busy||report||!current)return;
  const serial=++requestSerial;busy=true;$('submit-review').disabled=true;setText('review-error','');
  const payload={case_id:current.id,finding:$('finding').value,sources:[...$('source-options').querySelectorAll('input:checked')].map(x=>x.value),rationale:$('rationale').value,manual_disposition:$('manual').value,evidence_flag:$('flag').value,elapsed_ms:Math.round(Math.min(86400000,performance.now()-start))};
  try{
    const response=await fetch('/api/review',{method:'POST',headers:{'Content-Type':'application/json','X-Review-Token':token},body:JSON.stringify(payload)});
    if(!response.ok)throw Error('The review was not accepted. Check the form and try again.');
    const result=await response.json();
    if(serial!==requestSerial)return;
    report=result;
    for(const e of $('review-form').elements)e.disabled=true;
    const disposition=report.engine.disposition;
    setText('disposition',disposition);$('disposition').dataset.state=disposition;
    setText('manual-result','Your recorded decision: '+report.manual.disposition);
    setText('result-explanation',explanations[disposition]);
    $('gate-results').replaceChildren();
    for(const g of report.engine.gate_results){
      const item=node('div',undefined,'gate-row');
      item.append(node('strong',gateNames[g.gate]+' — '+g.effective_state),node('p','Cited sources: '+(g.sources.join(', ')||'none')),node('p',g.rationale||'No rationale supplied'));
      if(g.issues.length)item.append(node('p','Issues: '+g.issues.join('; ')));
      $('gate-results').append(item);
    }
    $('results').hidden=false;$('result-heading').focus();
  }catch(e){if(serial===requestSerial)setText('review-error',e.message);}
  finally{if(serial===requestSerial){busy=false;$('submit-review').disabled=!!report;}}
});
$('download').addEventListener('click',()=>{
  if(!report)return;
  const artifact={...report,feedback:{explanation_clarity:$('clarity').value?Number($('clarity').value):null,task_usability:$('usability').value?Number($('usability').value):null},exported_at:new Date().toISOString(),feedback_note:'Self-reported; no transmission. First attempt and actual evaluation status must be checked by an independent evaluator.'};
  const blob=new Blob([JSON.stringify(artifact,null,2)+'\n'],{type:'application/json'});
  const url=URL.createObjectURL(blob);const a=node('a');a.href=url;a.download=report.engine.case_id+'-review.json';document.body.append(a);a.click();a.remove();
  setTimeout(()=>URL.revokeObjectURL(url),1000);setText('export-status','Download requested. Check your browser’s downloads.');
});
$('restart').addEventListener('click',()=>{if(confirm('Start a new attempt? Save your first report before discarding it.')){loadCase(current.id);$('finding').focus();}});
init();
