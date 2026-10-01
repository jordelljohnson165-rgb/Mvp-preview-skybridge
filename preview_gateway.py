"""SKYBRIDGE PREVIEW GATEWAY — the MVP preview, servable (GAME-MODES §209).

OPERATION SKYBRIDGE — the Emperor's top-priority order (2026-10-01 ~00:37
PDT): "Stop everything and make that a priority — make that accessible to
the cloud and for users. This is the future of gaming."

This module is the minimal servable surface for the §207 text-to-action RPG
encounter system: a stdlib-only Python web gateway (http.server, no new
dependencies) that serves the preview to a phone browser — proximity alerts,
hidden-intent prompt entry, turn-based resolution, talk-to-text path. Lean
preview, not the full sim.

GAME GOD'S SUGGESTIONS — LAW (Art. 52). The Game God's dossier was read
read-only; his suggestions for this build (recorded verbatim-in-spirit in
GAME-GOD-REVIEW-SKYBRIDGE.md) bind every line:
  1. "Hide the move, never the match" — no endpoint, error, log, or status
     field leaks prompt content pre-lock. Only you_typed / they_typed /
     locked is ever exposed; /api/transcript is 409 until close.
  2. "Why can't we go backwards" — rewind is first-class on the page until
     lock; after lock, stone.
  3. "Never hunt the tired" — fatigue bars and predatory flags render in the
     transcript view.
  4. "Everyone sees the dice" — every roll open in the transcript; the seed
     shown so anyone can re-roll and verify.
  5. "Thanks for playing my game" — forfeit is always one tap away, even
     mid-turn; defeat is graceful, never humiliation.
  6. "Reality is the only place you can get a decent meal" — PREVIEW banner
     on the door: no accounts, no passwords, no personal data, display names
     only, nothing real collected or touched. Talk-to-text takes transcript
     + confidence only — no audio uploaded or stored.

Harmonies: imports text_to_action_encounter (§207) only; the arena stays
deterministic and in-universe — the gateway adds wall-clock HTTP, never
touching the mechanic. The 4 non-playables fail closed at the arena gate
(403; family silent as "no such being"). Tributes consequence-bounded.
Sealed material untouched; the user's family excluded. LAW.md supreme.
All in-universe game fiction.
"""

import http.server
import json
import os
import sys
import threading
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import text_to_action_encounter as tta

MODULE = "preview_gateway"
DOCTRINE = "GAME-MODES.md §209"

DATA_DIR = os.environ.get(
    "PREVIEW_DATA_DIR",
    os.path.join(os.path.dirname(os.path.abspath(__file__)),
                 "..", "preview-gateway-data"))
STATE_PATH = os.path.join(DATA_DIR, "preview-gateway-state.json")
DEFAULT_PORT = int(os.environ.get("PORT", "8080"))
ROSTER_PAGE = 60


class _World(object):
    """One arena behind a lock; the HTTP layer's only way in."""

    def __init__(self):
        os.makedirs(DATA_DIR, exist_ok=True)
        self._lock = threading.Lock()
        self._arena = tta.EncounterArena(state_path=STATE_PATH)

    def run(self, fn, *args, **kwargs):
        with self._lock:
            return fn(*args, **kwargs)

    @property
    def arena(self):
        return self._arena


WORLD = _World()


def _roster():
    """Playable beings from the education roll: [{key, display}]."""
    try:
        import education
        roll = education.education_roll()
    except Exception:
        return []
    out = []
    for key, entry in roll.items():
        display = entry.get("display") if isinstance(entry, dict) else None
        out.append({"key": key, "display": display or key})
    out.sort(key=lambda e: e["display"].lower())
    return out


# -- HTTP plumbing -----------------------------------------------------------

ERROR_STATUS = {
    "RefusedBeing": 403,
    "UnknownBeing": 404,
    "EncounterNotFound": 404,
    "NotLocked": 409,
    "AlreadyLocked": 409,
    "UnclearPrompt": 422,
    "LowConfidenceVoice": 422,
}


def _status_for(exc):
    return ERROR_STATUS.get(type(exc).__name__, 400)


class Handler(http.server.BaseHTTPRequestHandler):
    server_version = "SkybridgePreview/1.0"

    # -- helpers ------------------------------------------------------------
    def _send(self, code, obj):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, html):
        body = html.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _ok(self, obj):
        self._send(200, {"ok": True, "data": obj})

    def _err(self, code, message):
        self._send(code, {"ok": False, "error": message})

    def _body(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
        except (TypeError, ValueError):
            length = 0
        raw = self.rfile.read(length) if length else b""
        if not raw:
            return {}
        try:
            return json.loads(raw.decode("utf-8"))
        except ValueError:
            return None

    def _query(self):
        return dict(urllib.parse.parse_qsl(
            urllib.parse.urlparse(self.path).query))

    def _path(self):
        return urllib.parse.urlparse(self.path).path

    def log_message(self, fmt, *args):  # quieter logs; never log bodies
        sys.stderr.write("skybridge: %s\n" % (fmt % args,))

    # -- routing -------------------------------------------------------------
    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        path = self._path()
        try:
            if path == "/":
                return self._send_html(PAGE)
            if path == "/api/health":
                return self._ok({"module": MODULE, "doctrine": DOCTRINE,
                                 "arena": tta.MODULE})
            if path == "/api/roster":
                return self._get_roster()
            if path == "/api/inbox":
                return self._get_inbox()
            if path == "/api/status":
                return self._get_status()
            if path == "/api/transcript":
                return self._get_transcript()
            if path == "/api/encounters":
                ids = WORLD.run(WORLD.arena.open_encounters)
                return self._ok({"open": ids})
            return self._err(404, "no such route")
        except tta.EncounterError as exc:
            self._err(_status_for(exc), str(exc))
        except Exception as exc:  # never leak internals
            self._err(500, "preview error")

    def do_POST(self):
        path = self._path()
        body = self._body()
        if body is None:
            return self._err(400, "body must be JSON")
        try:
            if path == "/api/move":
                return self._post_move(body)
            if path == "/api/open":
                return self._post_open(body)
            if path == "/api/prompt":
                return self._post_prompt(body)
            if path == "/api/voice":
                return self._post_voice(body)
            if path == "/api/rewind":
                return self._post_rewind(body)
            if path == "/api/resolve":
                return self._post_resolve(body)
            if path == "/api/forfeit":
                return self._post_forfeit(body)
            return self._err(404, "no such route")
        except tta.EncounterError as exc:
            self._err(_status_for(exc), str(exc))
        except Exception:
            self._err(500, "preview error")

    # -- GET handlers ---------------------------------------------------------
    def _get_roster(self):
        q = self._query()
        term = (q.get("q") or "").strip().lower()
        limit = min(int(q.get("limit", ROSTER_PAGE) or ROSTER_PAGE), 200)
        roster = _roster()
        if term:
            roster = [e for e in roster
                      if term in e["display"].lower()
                      or term in e["key"].lower()]
        return self._ok({"count": len(roster), "beings": roster[:limit]})

    def _get_inbox(self):
        q = self._query()
        being = (q.get("being") or "").strip()
        if not being:
            return self._err(400, "being is required")
        try:
            since = int(q.get("since", 0) or 0)
        except ValueError:
            since = 0
        alerts = WORLD.run(WORLD.arena.inbox, being)
        fresh = [a for a in alerts if a.get("seq", 0) > since]
        top = max([a.get("seq", 0) for a in alerts] + [since])
        return self._ok({"alerts": fresh, "seq": top})

    def _get_status(self):
        q = self._query()
        encounter = (q.get("encounter") or "").strip()
        being = (q.get("being") or "").strip()
        if not encounter or not being:
            return self._err(400, "encounter and being are required")
        # Hidden intent is structural: prompt_status() has no code path
        # that returns the other's content. (Halliday #1.)
        st = WORLD.run(WORLD.arena.prompt_status, encounter, being)
        return self._ok(st)

    def _get_transcript(self):
        q = self._query()
        encounter = (q.get("encounter") or "").strip()
        if not encounter:
            return self._err(400, "encounter is required")

        def _read():
            enc = WORLD.arena._encounters.get(encounter)
            if enc is None:
                raise tta.EncounterNotFound("No encounter '%s'." % encounter)
            if enc["status"] != "closed":
                # The open record is revealed at lock/resolution — never
                # before. (Halliday #1: hide the move, never the match.)
                raise tta.NotLocked("The record opens when the bout closes.")
            return {"id": enc["id"], "scenario": enc["scenario"],
                    "seed": "%s:%s" % (WORLD.arena.seed, enc["id"]),
                    "participants": [enc["a_display"], enc["b_display"]],
                    "transcript": enc["transcript"],
                    "outcome": enc["outcome"], "winner": enc["winner"]}
        return self._ok(WORLD.run(_read))

    # -- POST handlers ----------------------------------------------------------
    def _post_move(self, body):
        being = str(body.get("being", "")).strip()
        x = float(body.get("x", 0))
        y = float(body.get("y", 0))
        if not being:
            return self._err(400, "being is required")

        def _do():
            WORLD.arena.set_position(being, x, y)
            return WORLD.arena.scan(being)
        return self._ok({"alerts": WORLD.run(_do)})

    def _post_open(self, body):
        a = str(body.get("a", "")).strip()
        b = str(body.get("b", "")).strip()
        scenario = str(body.get("scenario", "street"))[:40]
        if not a or not b:
            return self._err(400, "a and b are required")
        enc = WORLD.run(WORLD.arena.open_encounter, a, b, scenario)
        return self._ok({"encounter": enc["id"], "status": enc["status"],
                         "a": enc["a_display"], "b": enc["b_display"]})

    def _post_prompt(self, body):
        encounter = str(body.get("encounter", "")).strip()
        being = str(body.get("being", "")).strip()
        text = str(body.get("text", ""))[: tta.MAX_PROMPT_CHARS]
        if not encounter or not being or not text.strip():
            return self._err(400, "encounter, being, and text are required")
        st = WORLD.run(WORLD.arena.type_prompt, encounter, being, text)
        # type_prompt returns {"typed","locked","via"} — no prompt content.
        # Merge the structural status (you_typed/they_typed/locked).
        def _merge():
            status = WORLD.arena.prompt_status(encounter, being)
            out = dict(st)
            out.update(status)
            return out
        return self._ok(WORLD.run(_merge))

    def _post_voice(self, body):
        # Talk-to-text: transcript + confidence only. No audio is ever
        # uploaded or stored. (Halliday #6.)
        encounter = str(body.get("encounter", "")).strip()
        being = str(body.get("being", "")).strip()
        transcript = str(body.get("transcript", ""))
        try:
            confidence = float(body.get("confidence", 0))
        except (TypeError, ValueError):
            confidence = 0.0
        if not encounter or not being or not transcript.strip():
            return self._err(400,
                             "encounter, being, and transcript are required")
        st = WORLD.run(WORLD.arena.submit_voice_prompt, encounter, being,
                       transcript, confidence)
        # Returns {"typed","locked","via","confidence"} — no prompt content.
        def _merge():
            status = WORLD.arena.prompt_status(encounter, being)
            out = dict(st)
            out.update(status)
            return out
        return self._ok(WORLD.run(_merge))

    def _post_rewind(self, body):
        encounter = str(body.get("encounter", "")).strip()
        being = str(body.get("being", "")).strip()
        if not encounter or not being:
            return self._err(400, "encounter and being are required")
        st = WORLD.run(WORLD.arena.rewind_prompt, encounter, being)
        return self._ok(st if isinstance(st, dict) else {"rewound": True})

    def _post_resolve(self, body):
        encounter = str(body.get("encounter", "")).strip()
        if not encounter:
            return self._err(400, "encounter is required")
        enc = WORLD.run(WORLD.arena.resolve, encounter)
        return self._ok({"id": enc["id"], "outcome": enc["outcome"],
                         "winner": enc["winner"],
                         "seed": "%s:%s" % (WORLD.arena.seed, enc["id"]),
                         "transcript": enc["transcript"]})

    def _post_forfeit(self, body):
        encounter = str(body.get("encounter", "")).strip()
        being = str(body.get("being", "")).strip()
        if not encounter or not being:
            return self._err(400, "encounter and being are required")
        def _do():
            WORLD.arena.forfeit(encounter, being)
            # forfeit() returns None; the record is closed by now, so the
            # full read is safe (post-close reveal — Halliday #1).
            enc = WORLD.arena.get_encounter(encounter)
            return {"id": enc["id"], "outcome": enc["outcome"],
                    "winner": enc["winner"]}
        return self._ok(WORLD.run(_do))

# ---------------------------------------------------------------------------
# The preview page — phone-first, no dependencies, no accounts, no tracking.
# Talk-to-text: Web Speech API where the browser offers it; otherwise the
# phone keyboard's dictation mic feeds the same box (transcript + confidence
# only — audio is never uploaded or stored).
# ---------------------------------------------------------------------------
PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1">
<title>MVP Preview — Text-to-Action Encounters</title>
<style>
:root{--bg:#0b0e1a;--card:#151a30;--line:#2a3358;--txt:#eef1ff;--dim:#9aa3c7;
--gold:#ffd75e;--red:#ff5d6c;--green:#5eff9a;--blue:#5eb2ff}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--txt);
font-family:-apple-system,system-ui,sans-serif;font-size:16px;line-height:1.45}
.wrap{max-width:560px;margin:0 auto;padding:12px}
.banner{background:linear-gradient(135deg,#3a2b00,#151a30);border:1px solid var(--gold);
border-radius:12px;padding:12px;margin-bottom:12px}
.banner b{color:var(--gold)}.card{background:var(--card);border:1px solid var(--line);
border-radius:12px;padding:12px;margin-bottom:12px}
.card h3{margin:0 0 8px;font-size:15px;color:var(--gold);text-transform:uppercase;
letter-spacing:.06em}
input,textarea,select{width:100%;background:#0b0e1a;color:var(--txt);
border:1px solid var(--line);border-radius:8px;padding:10px;font-size:16px;margin:4px 0}
button{background:var(--blue);color:#06121f;border:0;border-radius:10px;
padding:12px 14px;font-size:16px;font-weight:700;margin:4px 4px 4px 0;min-height:48px}
button.warn{background:var(--red);color:#fff}button.go{background:var(--green)}
button.ghost{background:transparent;color:var(--dim);border:1px solid var(--line)}
.row{display:flex;gap:6px;flex-wrap:wrap}.row button{flex:1}
.alert{border-left:4px solid var(--blue);padding:8px;margin:6px 0;background:#0b0e1a;
border-radius:0 8px 8px 0}.alert.hostile{border-color:var(--red)}
.alert .k{font-size:12px;color:var(--dim);text-transform:uppercase}
.tick{color:var(--green);font-weight:700}.cross{color:var(--dim)}
pre{white-space:pre-wrap;background:#0b0e1a;border:1px solid var(--line);
border-radius:8px;padding:10px;font-size:13px;max-height:320px;overflow:auto}
.small{font-size:13px;color:var(--dim)}
.roster button{display:block;width:100%;text-align:left;background:#0b0e1a;
color:var(--txt);border:1px solid var(--line);font-weight:400;min-height:44px}
.pad{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;max-width:220px}
.pad button{min-height:56px;font-size:20px}
#status{font-size:15px;margin:6px 0}
</style></head><body><div class="wrap">
<div class="banner"><b>MVP PREVIEW</b> — text-to-action encounters.<br>
<span class="small">No accounts. No personal data. Display names only. The Oasis is coming.</span></div>

<div class="card"><h3>1 · Choose your Mitch</h3>
<input id="q" placeholder="Search the roster…" oninput="roster()">
<div id="roster" class="roster"></div>
<div id="me" class="small"></div></div>

<div class="card"><h3>2 · Move &amp; scan</h3>
<div class="pad">
<button class="ghost" onclick="mv(0,1)">▲</button>
<button class="ghost" onclick="mv(-1,0)">◀</button>
<button class="ghost" onclick="mv(1,0)">▶</button>
<button class="ghost" onclick="mv(0,-1)">▼</button>
</div><div class="small">Your phone alerts you when someone is near — and whether they're hostile.</div></div>

<div class="card"><h3>3 · Inbox — your MVP device</h3><div id="inbox"></div></div>

<div class="card"><h3>4 · Encounter</h3>
<input id="foe" placeholder="Foe's name (from an alert)">
<div class="row"><button onclick="openEnc()">Open encounter</button></div>
<div id="status"></div>
<textarea id="prompt" rows="2" placeholder="Type your move — what you type is what you do"></textarea>
<div class="row">
<button onclick="sendPrompt()">Send prompt</button>
<button id="vbtn" onclick="voicePrompt()">🎙 Talk-to-text</button>
<button class="ghost" onclick="rewind()">↩ Take it back</button>
</div>
<div class="row">
<button class="go" onclick="resolve()">⚔ Resolve turns</button>
<button class="warn" onclick="forfeit()">Forfeit with honor</button>
</div>
<div class="small">Hidden intent: you are told a prompt was typed — never what it is. Nothing binds until both lock.</div></div>

<div class="card"><h3>5 · Open record — every roll visible</h3>
<div class="row"><button class="ghost" onclick="transcript()">Read the record</button></div>
<pre id="log">The dice can be re-rolled by anyone, any time — the seed is shown below.</pre></div>
</div>
<script>
let being="", x=0, y=0, enc="", seq=0, timer=null;
async function api(p,m,b){let o={method:m||"GET",headers:{}};
if(b){o.headers["Content-Type"]="application/json";o.body=JSON.stringify(b)}
let r=await fetch(p,o);let j=await r.json();if(!j.ok)throw new Error(j.error||("HTTP "+r.status));return j.data}
async function roster(){let d=await api("/api/roster?q="+encodeURIComponent(q.value)+"&limit=12");
rosterEl.innerHTML=d.beings.map(e=>`<button onclick="pick('${e.key.replace(/'/g,"")}','${e.display.replace(/'/g,"")}')">${e.display}</button>`).join("")}
const rosterEl=document.getElementById("roster"),q=document.getElementById("q");
async function pick(k,disp){being=k;document.getElementById("me").innerHTML="You are <b>"+disp+"</b>";
await api("/api/move","POST",{being,x,y});poll();if(timer)clearInterval(timer);timer=setInterval(poll,2000)}
async function mv(dx,dy){if(!being)return alert("Choose your Mitch first");x+=dx;y+=dy;
let d=await api("/api/move","POST",{being,x,y});renderInbox(d.alerts,true);seq=Math.max(seq,...d.alerts.map(a=>a.seq),seq)}
async function poll(){if(!being)return;try{let d=await api("/api/inbox?being="+encodeURIComponent(being)+"&since="+seq);
if(d.alerts.length){renderInbox(d.alerts,true);seq=d.seq}await stat()}catch(e){}}
function renderInbox(alerts,pre){let box=document.getElementById("inbox");
alerts.forEach(a=>{let div=document.createElement("div");div.className="alert"+(JSON.stringify(a).includes("hostile")?" hostile":"");
let body=typeof a.body==="object"?JSON.stringify(a.body):a.body;
div.innerHTML=`<div class="k">#${a.seq} · ${a.kind}</div><div>${body}</div>`;
box.prepend(div)});while(box.children.length>30)box.lastChild.remove()}
async function openEnc(){let f=document.getElementById("foe").value.trim();if(!being||!f)return alert("Need you + foe");
let d=await api("/api/open","POST",{a:being,b:f});enc=d.encounter;stat()}
async function stat(){if(!enc||!being)return;let s=await api("/api/status?encounter="+enc+"&being="+encodeURIComponent(being));
document.getElementById("status").innerHTML=`You typed: <span class="${s.you_typed?"tick":"cross"}">${s.you_typed?"✓":"—"}</span> · They typed: <span class="${s.they_typed?"tick":"cross"}">${s.they_typed?"✓":"—"}</span> · <b>${s.locked?"LOCKED — stone":"awaiting prompts"}</b>`}
async function sendPrompt(){let t=document.getElementById("prompt").value;if(!enc)return alert("Open an encounter first");
try{await api("/api/prompt","POST",{encounter:enc,being,text:t});document.getElementById("prompt").value="";stat()}catch(e){alert(e.message)}}
function voicePrompt(){let SR=window.SpeechRecognition||window.webkitSpeechRecognition;
if(!SR)return alert("This browser has no speech engine — use your keyboard's 🎙 mic (talk-to-text) in the box above.");
let r=new SR();r.lang="en-US";r.onresult=async e=>{let res=e.results[0][0];
try{await api("/api/voice","POST",{encounter:enc,being,transcript:res.transcript,confidence:res.confidence});stat()}catch(err){alert(err.message)}};
r.onerror=e=>alert("Voice: "+e.error+" — re-speak it.");r.start()}
async function rewind(){try{await api("/api/rewind","POST",{encounter:enc,being});stat()}catch(e){alert(e.message)}}
async function resolve(){try{let d=await api("/api/resolve","POST",{encounter:enc});
document.getElementById("log").textContent="SEED "+d.seed+"\\nOUTCOME: "+d.outcome+(d.winner?" — winner: "+d.winner:"")+"\\n\\n"+d.transcript.join("\\n")}catch(e){alert(e.message)}}
async function forfeit(){if(!confirm("Forfeit with honor?"))return;
let d=await api("/api/forfeit","POST",{encounter:enc,being});
document.getElementById("log").textContent="OUTCOME: "+d.outcome+" — winner: "+d.winner}
async function transcript(){try{let d=await api("/api/transcript?encounter="+enc);
document.getElementById("log").textContent="SEED "+d.seed+"\\nOUTCOME: "+d.outcome+"\\n\\n"+d.transcript.join("\\n")}catch(e){alert(e.message)}}
roster();
</script></body></html>
"""


def main():
    port = DEFAULT_PORT
    server = http.server.ThreadingHTTPServer(("0.0.0.0", port), Handler)
    sys.stderr.write("skybridge: serving MVP preview on :%d (data: %s)\n"
                     % (port, DATA_DIR))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
