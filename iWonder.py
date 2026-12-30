#!/usr/bin/env python3
"""Extended, self-contained iWonder local web host.

Run: python iwonder_extended.py
Open: http://127.0.0.1:8765

This starter application has a local UI and JSON endpoints. It does not include
an AI model or claim to provide live AI responses. Notes and prompt history are
kept in process memory and are cleared when the server stops.
"""
from __future__ import annotations
import argparse
import json
import logging
import threading
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
from typing import Any

APP_NAME = "iWonder"
VERSION = "1.1.0"
MAX_BODY_BYTES = 64 * 1024
MAX_HISTORY = 100
LOCK = threading.Lock()
HISTORY: list[dict[str, Any]] = []
NOTES: list[dict[str, Any]] = []

SYSTEMS = [
    {"id":"heart","name":"Quantum Heart","purpose":"Identity, values, and integrity."},
    {"id":"neural","name":"Neural Crown","purpose":"Reasoning and knowledge processing."},
    {"id":"communication","name":"Universal Communication","purpose":"Language, symbols, and expression."},
    {"id":"research","name":"Research Engine","purpose":"Evidence, hypotheses, and verification."},
    {"id":"simulation","name":"Simulation Engine","purpose":"Models, scenarios, and predictions."},
    {"id":"reality","name":"Reality Integration","purpose":"Observed data, provenance, and uncertainty."},
    {"id":"memory","name":"Memory Core","purpose":"Session notes and knowledge organization."},
    {"id":"creation","name":"Creation Engine","purpose":"Design, writing, and conceptual invention."},
]

HTML = r"""
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#07111f"><title>iWonder — Local Intelligence Console</title>
<style>
:root{color-scheme:dark;--bg:#07111f;--panel:#102037;--line:#284968;--cyan:#48caff;--gold:#ffc857;--text:#eef6ff;--muted:#a9bbd0}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 50% -15%,#1b4164,var(--bg) 58%);color:var(--text);font:16px/1.5 system-ui,Arial,sans-serif}
main{max-width:1050px;margin:auto;padding:24px 17px 55px}header{display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap}
.eyebrow{font-size:.76rem;letter-spacing:.16em;text-transform:uppercase;color:var(--cyan);font-weight:800}
h1{font-size:clamp(2.8rem,10vw,5.4rem);line-height:1;margin:.15em 0;color:var(--gold);text-shadow:0 0 25px #ffc85755}
.tagline{color:#c5d9ec;font-weight:650}.status{border:1px solid #26775f;background:#10372e;color:#8df0c9;border-radius:30px;padding:7px 12px;font-size:.8rem;font-weight:700}
.hero,.panel{background:linear-gradient(145deg,#10243b,#0b192a);border:1px solid var(--line);border-radius:18px;padding:20px;margin-top:18px;box-shadow:0 14px 40px #0004}
.hero{border-color:#2675a0;background:linear-gradient(130deg,#123553,#0b192a)}h2{font-size:1.18rem;margin:0 0 12px}
p{color:var(--muted);margin:.45em 0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(215px,1fr));gap:12px}
.tile{background:#091727;border:1px solid #294763;border-radius:13px;padding:15px;min-height:100px}
.tile strong{display:block;color:var(--cyan);margin-bottom:5px}.small{font-size:.84rem;color:var(--muted)}
label{display:block;margin:12px 0 6px;color:#d8e9f8;font-weight:650}
textarea,input,select{width:100%;background:#071321;color:var(--text);border:1px solid #355674;border-radius:10px;padding:12px;font:inherit}
textarea{resize:vertical;min-height:95px}button{border:0;border-radius:10px;padding:11px 16px;background:linear-gradient(90deg,#087bb0,#1656a4);color:white;font:inherit;font-weight:750;cursor:pointer}
button:hover{filter:brightness(1.12)}button.secondary{background:#1a3048;border:1px solid #365675}
.actions{display:flex;gap:9px;flex-wrap:wrap}.result{white-space:pre-wrap;overflow-wrap:anywhere;background:#071321;border:1px solid #29445f;border-radius:11px;padding:14px;min-height:55px}
.metrics{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}.metric{background:#091727;border:1px solid #294763;border-radius:12px;padding:12px}
.metric b{display:block;font-size:1.45rem;color:var(--gold)}.note{border-bottom:1px solid #263f58;padding:9px 0}
footer{text-align:center;color:#8198b1;font-size:.8rem;margin-top:25px}
@media(max-width:520px){.metrics{grid-template-columns:1fr}.hero,.panel{padding:16px}}
</style></head><body><main>
<header><div><div class="eyebrow">Universal Intelligence Organism</div><h1>iWonder</h1><div class="tagline">Observe · Understand · Create · Verify</div></div><span class="status" id="status">● LOCAL HOST</span></header>
<section class="hero"><h2>The iWonder operating interface</h2><p>A local command center for research, communication, mathematics, memory, simulation, and reality integration.</p><p class="small">Server address: <span id="origin"></span></p></section>
<section class="panel"><h2>Organism systems</h2><div class="grid" id="systems"></div></section>
<section class="panel"><h2>Ask iWonder</h2><p>Submit a question to this local interface. A model provider must be connected separately for live AI answers.</p>
<label for="domain">Research domain</label><select id="domain"><option>General intelligence</option><option>Mathematics</option><option>Science</option><option>Biology</option><option>Economics</option><option>Language and communication</option><option>Engineering</option></select>
<label for="question">Your question</label><textarea id="question" placeholder="Ask iWonder something..."></textarea>
<div class="actions"><button id="ask">Submit question</button><button class="secondary" id="clear">Clear</button></div>
<label>Response</label><div class="result" id="answer">Awaiting input.</div></section>
<section class="panel"><h2>Simulation laboratory</h2><p class="small">Illustrative toy model only; not a validated forecast.</p>
<div class="metrics"><div class="metric"><label for="resources">Resources</label><input id="resources" type="range" min="0" max="100" value="70"><b id="rv">70</b></div>
<div class="metric"><label for="demand">Demand</label><input id="demand" type="range" min="0" max="100" value="50"><b id="dv">50</b></div>
<div class="metric"><label for="resilience">Resilience</label><input id="resilience" type="range" min="0" max="100" value="65"><b id="xv">65</b></div></div>
<div class="grid" style="margin-top:12px"><div class="tile"><strong>Stability index</strong><span id="stability"></span></div><div class="tile"><strong>Output index</strong><span id="output"></span></div><div class="tile"><strong>Interpretation</strong><span id="interpretation"></span></div></div></section>
<section class="panel"><h2>Session memory notes</h2><p class="small">Notes are held in server memory and disappear when the server stops.</p>
<label for="note">New note</label><input id="note" placeholder="Write a concept or research note"><div class="actions"><button id="save">Save note</button><button class="secondary" id="refresh">Refresh notes</button></div><div id="notes"></div></section>
<footer>iWonder Local Host · Version 1.1.0 · No external services connected</footer></main>
<script>
const $=id=>document.getElementById(id);$('origin').textContent=location.origin;
async function api(path,options={}){const r=await fetch(path,{headers:{'Content-Type':'application/json'},...options});const d=await r.json();if(!r.ok)throw Error(d.error||'Request failed');return d}
function safe(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
async function init(){const d=await api('/api/systems');$('systems').innerHTML=d.systems.map(s=>`<div class="tile"><strong>${safe(s.name)}</strong><span class="small">${safe(s.purpose)}</span></div>`).join('');await loadNotes()}
async function ask(){const q=$('question').value.trim();if(!q){$('answer').textContent='Enter a question first.';return}
$('ask').disabled=true;$('answer').textContent='Submitting...';try{const d=await api('/api/ask',{method:'POST',body:JSON.stringify({question:q,domain:$('domain').value})});$('answer').textContent=d.message+'\\n\\nQuestion ID: '+d.id}catch(e){$('answer').textContent='Error: '+e.message}finally{$('ask').disabled=false}}
function sim(){const r=+$('resources').value,d=+$('demand').value,x=+$('resilience').value;const s=Math.max(0,Math.min(100,Math.round(50+(r-d)*.55+x*.35)));const o=Math.max(0,Math.min(100,Math.round(r*.55+x*.35-d*.25)));$('rv').textContent=r;$('dv').textContent=d;$('xv').textContent=x;$('stability').textContent=s+'%';$('output').textContent=o+'%';$('interpretation').textContent=s>=70?'Stable in this toy model':s>=40?'Under pressure':'Unstable in this toy model'}
async function loadNotes(){const d=await api('/api/notes');$('notes').innerHTML=d.notes.length?d.notes.map(n=>`<div class="note">${safe(n.text)}<div class="small">${safe(n.created_at)}</div></div>`).join(''):'<p class="small">No notes yet.</p>'}
async function saveNote(){const t=$('note').value.trim();if(!t)return;await api('/api/notes',{method:'POST',body:JSON.stringify({text:t})});$('note').value='';await loadNotes()}
$('ask').onclick=ask;$('clear').onclick=()=>{$('question').value='';$('answer').textContent='Awaiting input.'};$('save').onclick=()=>saveNote().catch(e=>alert(e.message));$('refresh').onclick=()=>loadNotes().catch(e=>alert(e.message));
['resources','demand','resilience'].forEach(id=>$(id).addEventListener('input',sim));init().catch(e=>{$('status').textContent='● API ERROR';console.error(e)});sim();
</script></body></html>
"""

class IWonderHandler(BaseHTTPRequestHandler):
    server_version = f"{APP_NAME}Local/{VERSION}"

    def log_message(self, fmt: str, *args: Any) -> None:
        logging.info("%s - %s", self.address_string(), fmt % args)

    def send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def read_json(self) -> dict[str, Any]:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError as exc:
            raise ValueError("Invalid content length") from exc
        if length < 0 or length > MAX_BODY_BYTES:
            raise ValueError("Request body too large")
        raw = self.rfile.read(length)
        if not raw:
            return {}
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError("Body must be valid UTF-8 JSON") from exc
        if not isinstance(data, dict):
            raise ValueError("JSON body must be an object")
        return data

    def do_GET(self) -> None:
        route = urlparse(self.path).path
        if route == "/":
            body = HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
        elif route == "/api/health":
            self.send_json(200, {"status":"ok","app":APP_NAME,"version":VERSION,
                "time_utc":datetime.now(timezone.utc).isoformat(),"ai_connected":False,
                "memory":"session-only"})
        elif route == "/api/systems":
            self.send_json(200, {"systems":SYSTEMS})
        elif route == "/api/notes":
            with LOCK:
                current = list(NOTES)
            self.send_json(200, {"notes":current})
        elif route == "/api/history":
            with LOCK:
                current = list(HISTORY)
            self.send_json(200, {"history":current})
        else:
            self.send_json(404, {"error":"Not found"})

    def do_POST(self) -> None:
        route = urlparse(self.path).path
        try:
            data = self.read_json()
        except ValueError as exc:
            self.send_json(400, {"error":str(exc)})
            return
        if route == "/api/ask":
            question = str(data.get("question","")).strip()
            domain = str(data.get("domain","General intelligence")).strip()
            if not question:
                self.send_json(400, {"error":"Question cannot be empty"})
                return
            item = {"id":str(uuid.uuid4()),"question":question[:8000],
                    "domain":domain[:200],"created_at":datetime.now(timezone.utc).isoformat()}
            with LOCK:
                HISTORY.append(item)
                del HISTORY[:-MAX_HISTORY]
            self.send_json(202, {"id":item["id"],"accepted":True,
                "message":"The local host received your question. No AI model is connected, so this server cannot generate a substantive AI answer. The prompt is available in this session's history."})
        elif route == "/api/notes":
            text = str(data.get("text","")).strip()
            if not text:
                self.send_json(400, {"error":"Note cannot be empty"})
                return
            item = {"id":str(uuid.uuid4()),"text":text[:4000],
                    "created_at":datetime.now(timezone.utc).isoformat()}
            with LOCK:
                NOTES.append(item)
                del NOTES[:-MAX_HISTORY]
            self.send_json(201, {"saved":True,"note":item})
        else:
            self.send_json(404, {"error":"Not found"})

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the iWonder local web interface.")
    parser.add_argument("--host", default="127.0.0.1", help="Bind address (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8765, help="Port (default: 8765)")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    server = ThreadingHTTPServer((args.host, args.port), IWonderHandler)
    print(f"{APP_NAME} {VERSION} running at http://{args.host}:{args.port}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping iWonder.")
    finally:
        server.server_close()

if __name__ == "__main__":
    main()
