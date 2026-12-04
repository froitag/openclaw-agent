#!/usr/bin/env python3
"""Render the email task list as an OpenClaw dashboard widget HTML fragment.

Prints the fragment to stdout; pass it to show_widget(name="email-tasks", pin=true).
Data is embedded as JSON (escaped) and rendered with textContent only.
"""
import datetime as dt, json, os, sqlite3

DB = os.environ.get("EMAILTASKS_DB", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "emailtasks.db"))

def load():
    if not os.path.exists(DB):
        return []
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row
    out = []
    for r in c.execute("SELECT id,status,received_at,sender,customer,subject,summary,body FROM tasks ORDER BY id DESC"):
        notes = [dict(n) for n in c.execute("SELECT created_at,text FROM notes WHERE task_id=? ORDER BY id", (r["id"],))]
        d = dict(r); d["body"] = (d["body"] or "")[:1500]; d["notes"] = notes
        out.append(d)
    return out

TEMPLATE = r"""<div id="et">
<style>
#et{font-family:var(--font-body);color:var(--text)}
#et .bar{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-bottom:10px}
#et .bar button.on{background:var(--accent-fill);color:var(--accent-fg)}
#et .stamp{margin-left:auto;font-size:12px;color:var(--muted)}
#et .t{border:1px solid var(--border);border-radius:var(--radius);padding:10px 12px;margin-bottom:8px;background:var(--card)}
#et .h{display:flex;gap:8px;align-items:baseline;flex-wrap:wrap;cursor:pointer}
#et .id{font-family:var(--font-mono);color:var(--muted)}
#et .subj{font-weight:600;color:var(--text-strong)}
#et .meta{font-size:12px;color:var(--muted)}
#et .sum{margin:4px 0 0}
#et .more{display:none;margin-top:8px}
#et .t.open .more{display:block}
#et pre{white-space:pre-wrap;font-family:var(--font-mono);font-size:12px;max-height:240px;overflow:auto;background:var(--surface);padding:8px;border-radius:var(--radius)}
#et .acts{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}
#et .empty{color:var(--muted);padding:12px 0}
</style>
<div class="bar" role="group" aria-label="Filter">
 <button data-f="open" class="on">Open</button><button data-f="todo">To do</button><button data-f="doing">Doing</button><button data-f="done">Done</button><button data-f="wontdo">Won't do</button><button data-f="all">All</button>
 <span class="stamp"></span>
</div>
<div class="list"></div>
<script type="application/json" id="et-data">__DATA__</script>
<script>
(function(){
 var root=document.getElementById('et');
 var data=JSON.parse(document.getElementById('et-data').textContent);
 var filter='open';
 root.querySelector('.stamp').textContent='Snapshot __STAMP__ UTC';
 var badge={todo:'info',doing:'warn',done:'ok',wontdo:'danger'};
 var label={todo:'To do',doing:'Doing',done:'Done',wontdo:"Won't do"};
 function el(t,c,txt){var e=document.createElement(t);if(c)e.className=c;if(txt!=null)e.textContent=txt;return e;}
 function ask(text){if(window.openclaw&&openclaw.prompt&&openclaw.prompt.send)openclaw.prompt.send(text);}
 function sent(box,b){box.querySelectorAll('button,input').forEach(function(x){x.disabled=true;});b.textContent='Sent ✓ — updating…';}
 function render(){
  var list=root.querySelector('.list');list.textContent='';
  var rows=data.filter(function(t){return filter==='all'||(filter==='open'?(t.status==='todo'||t.status==='doing'):t.status===filter);});
  if(!rows.length){list.appendChild(el('div','empty','No tasks here.'));return;}
  rows.forEach(function(t){
   var card=el('div','t'),h=el('div','h');
   h.tabIndex=0;h.setAttribute('role','button');h.setAttribute('aria-expanded','false');
   h.appendChild(el('span','id','#'+t.id));
   h.appendChild(el('span','badge '+(badge[t.status]||''),label[t.status]||t.status));
   h.appendChild(el('span','subj',t.subject||'(no subject)'));
   card.appendChild(h);
   card.appendChild(el('div','meta',(t.customer||t.sender||'')+' · '+(t.received_at||'').slice(0,16).replace('T',' ')+(t.notes.length?' · '+t.notes.length+' note(s)':'')));
   if(t.summary)card.appendChild(el('p','sum',t.summary));
   var more=el('div','more');
   more.appendChild(el('div','meta','From: '+(t.sender||'')));
   more.appendChild(el('pre',null,t.body||''));
   if(t.notes.length){var ul=el('ul');t.notes.forEach(function(n){ul.appendChild(el('li',null,(n.created_at||'').slice(0,16).replace('T',' ')+' — '+n.text));});more.appendChild(ul);}
   card.appendChild(more);
   var acts=el('div','acts');
   [['doing','Start'],['done','Done'],['wontdo',"Won't do"],['todo','Reopen']].forEach(function(a){
    if(a[0]===t.status)return;
    var b=el('button',a[0]==='done'?'primary':null,a[1]);
    b.onclick=function(){ask('Email task #'+t.id+': set status to '+a[0]+', then refresh the email-tasks widget.');sent(acts,b);};
    acts.appendChild(b);
   });
   var ni=el('input');ni.type='text';ni.placeholder='Note…';ni.setAttribute('aria-label','Note for #'+t.id);ni.style.flex='1 1 160px';
   var nb=el('button',null,'Add note');
   nb.onclick=function(){var n=ni.value.trim();if(n){ask('Email task #'+t.id+': add note: '+n.slice(0,3000)+' — then refresh the email-tasks widget.');ni.value='';sent(acts,nb);}};
   acts.appendChild(ni);acts.appendChild(nb);
   card.appendChild(acts);
   function tog(){var o=card.classList.toggle('open');h.setAttribute('aria-expanded',o?'true':'false');}
   h.onclick=tog;h.onkeydown=function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();tog();}};
   list.appendChild(card);
  });
 }
 root.querySelectorAll('.bar button').forEach(function(b){b.onclick=function(){filter=b.dataset.f;root.querySelectorAll('.bar button').forEach(function(x){x.classList.toggle('on',x===b);});render();};});
 render();
})();
</script>
</div>"""

if __name__ == "__main__":
    data = json.dumps(load(), ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M")
    print(TEMPLATE.replace("__DATA__", data).replace("__STAMP__", stamp))
