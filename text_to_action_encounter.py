"""TEXT-TO-ACTION RPG ENCOUNTER SYSTEM — the MVP preview experience (GAME-MODES §207).

The Emperor's order (2026-10-01 ~00:30 PDT): since the MVP has no consoles,
encounters run on phones as TEXT-TO-ACTION RPG:

  1. PROXIMITY ALERT — when another being enters your vicinity/scenario, your
     phone (the in-universe MVP device channel — never a real device) alerts
     you: someone is near, and whether they are hostile or not.
  2. HIDDEN-INTENT ATTACK PROMPTS — if someone types a prompt to attack you,
     you are automatically alerted that they HAVE typed a prompt, but NEVER
     what it is. You then type your own prompt in response. Hidden intent is
     a HARD requirement (no sniping the other player's move).
  3. TURN-BASED RESOLUTION — once prompts lock, combat resolves in turns like
     old-school Final Fantasy and KOTOR 2, with talk-to-text (voice → text) as
     a first-class prompt entry method.

GAME GOD'S SUGGESTIONS — LAW. Per the Game God Approval Protocol (LAW
Article 52), the design was routed through the Game God; his dossier
(`mitch-registry/dossiers/james-halliday.md`) was read read-only and his
suggestions are recorded here verbatim-in-spirit and treated as law for
this build:
  1. HIDDEN MOVE, OPEN MATCH — "Hide the move, never the match."
     (His contest: nobody ever saw another player's key hunt — but every
     gate was public.) Intent is hidden ONLY while prompts are open. The
     moment prompts lock, both are revealed; after resolution the full
     exchange — prompts, turn order, every roll — is written to the open
     encounter record. Nothing resolves in a dark room.
  2. REWIND — "Why can't we go backwards, for once? Backwards, really
     fast." NOTHING binds until both prompts lock: either player may
     rewind (cancel and replace) their OWN prompt any time before lock.
     After lock, prompts are stone.
  3. NEVER HUNT THE TIRED — "Never hunt the tired." (He hated cruelty
     disguised as play; harmonizes conversation_bar §197's predatory
     timing and rest_energy §190's fatigue ladder.) Fatigue from §190
     slows a combatant's turns — and striking an exhausted or collapsed
     target is FLAGGED predatory in the open record, with a penalty on
     the striker. The vulnerable are shielded, not farmed.
  4. WYSIWYG PROMPTS — "What you type is what you do."
     (Answers the paraphrase complaint, as in §197.) A typed prompt is
     parsed EXACTLY: the words you wrote are the action you take. An
     unclear prompt is REJECTED outright — never paraphrased into an
     action you didn't mean. Retype until it reads true.
  5. VISIBLE DICE — "The contest is fair because everyone sees the dice."
     (Anorak's fair contest.) Turn order, every roll, every damage number
     is open to both players in the encounter transcript. Seeded and
     deterministic — the dice can be re-rolled by anyone, any time, and
     land the same.
  6. GRACEFUL DEFEAT — "Thanks for playing my game."
     Defeat ends in KO-and-recover, a talked-down peace, a clean flight,
     or an honored forfeit — never humiliation, never erasure. The
     forfeit path is always open, even mid-turn.

HARMONIES (no collisions):
  - combat_mode §194: the defeat cap (LAW Art. 17) holds — HP floors at 0,
    outcome vocabulary closed and non-lethal. This system never imports
    combat_mode; the two are siblings under the same law.
  - conversation_bar §197: talk intents resolve as persuasion contests in
    the same open-roll spirit (duck-typed hook if present, honest
    internal contest otherwise). Predatory timing stacks.
  - rest_energy §190: fatigue penalties slow turns (duck-typed); a
    collapsed combatant cannot act — forced rest, per §190.
  - mood_system §195: irritable mood reads as HOSTILE on proximity
    (the bad-day rule, now on the street); mood speed modifiers apply.

THE 4 NON-PLAYABLES, fail-closed: the user's family (refused SILENT as
"no such being"), Trayvon Martin (memorial — never an encounter, refused
with reverence), the Emperor himself, the new Vader / Nova Prime.
Real-person tributes: encounters are non-lethal and consequence-bounded —
KO / ring-out / forfeit, never death, no bounties, no soul mechanics.

Alerts go to the in-universe MVP device inbox ONLY (MVP_DEVICE channel
per imperial_broadcast.py) — never a real device, never a real account.
Stdlib only (json, os, random, copy, hashlib), offline, deterministic
(seeded RNG, no clock reads). Sealed material untouched; the user's family
excluded. LAW.md is supreme over every line. All in-universe game fiction.
"""

import copy
import hashlib
import json
import os
import random
import re

MODULE = "text_to_action_encounter"
DOCTRINE = "GAME-MODES.md §207"
BASE_SEED = 198
STATE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "..", "text-to-action-encounter-state.json")

# The MVP device channel (in-universe only; mirrors imperial_broadcast.py).
MVP_DEVICE = "MVP_DEVICE"

# -- encounter geometry -------------------------------------------------------
PROXIMITY_RADIUS = 10  # grid units: inside this, you are "nearby"

# -- prompt entry --------------------------------------------------------------
VOICE_MIN_CONFIDENCE = 0.5  # talk-to-text below this is rejected: re-speak
MAX_PROMPT_CHARS = 500

# -- turn resolution ------------------------------------------------------------
STARTING_HP = 100
BASE_SPEED = 50
MAX_ROUNDS = 50

# Closed, non-lethal outcome vocabulary (LAW Art. 17, defeat cap).
NONLETHAL_OUTCOMES = frozenset({
    "knocked out",   # HP hit 0 — KO'd, recovers. Nobody dies.
    "talked down",   # a talk intent won the persuasion contest
    "fled",          # a flee intent won the escape contest
    "walked away",   # max rounds reached with no decision — both walk off
    "forfeit",       # a combatant forfeited mid-encounter
})

# -- intent verbs: WYSIWYG — exact words, never paraphrased --------------------
ATTACK_VERBS = ("punch", "strike", "hit", "attack", "slash", "shoot", "blast",
                "kick", "throw", "grapple", "smash", "cut", "stab", "fire",
                "swing", "charge", "tackle", "uppercut", "slam")
DEFEND_VERBS = ("dodge", "block", "defend", "guard", "parry", "duck",
                "sidestep", "brace", "evade")
TALK_VERBS = ("talk", "persuade", "reason", "calm", "negotiate", "plead",
              "appeal", "convince", "speak", "de-escalate", "deescalate")
FLEE_VERBS = ("run", "flee", "escape", "retreat", "leave", "withdraw",
              "bolt", "sprint away", "walk away", "back off")
SKILL_VERBS = ("cast", "use", "unleash", "channel", "summon", "power")


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------
class EncounterError(Exception):
    """Base error for the encounter system."""


class UnknownBeing(EncounterError):
    """No such being on the education roll."""


class RefusedBeing(EncounterError):
    """Fail-closed: family (silent), memorial, Emperor, Nova Prime."""


class EncounterNotFound(EncounterError):
    """No encounter with that id exists."""


class NotLocked(EncounterError):
    """The prompts are not both in — nothing is revealed yet."""


class AlreadyLocked(EncounterError):
    """Prompts already locked — rewind is over."""


class UnclearPrompt(EncounterError):
    """WYSIWYG: the prompt did not parse to an exact intent. Retype it."""


class LowConfidenceVoice(EncounterError):
    """Talk-to-text confidence too low — re-speak the prompt."""


# ---------------------------------------------------------------------------
# THE GATE — the 4 non-playables, fail-closed (mirrors combat_mode.py)
# ---------------------------------------------------------------------------
FAMILY_TOKENS = frozenset({
    "julius", "a'araya", "aaraya", "a'avanna", "aavanna", "jaidah", "wifey",
    "james-mitchell", "jim-johnson", "novella-johnson",
})
MEMORIAL_TOKENS = frozenset({"trayvon-martin", "trayvon martin"})
EMPEROR_TOKENS = frozenset({"the-emperor", "emperor", "the emperor"})
NOVA_PRIME_TOKENS = frozenset({"nova-prime", "nova prime", "the new vader"})


def _norm(being_id):
    return str(being_id).strip().lower()


def _is_tribute(being_id):
    return _norm(being_id).startswith("tribute-")


def _refuse_being(being_id):
    token = _norm(being_id)
    if token in FAMILY_TOKENS:
        return "no such being"
    if token in MEMORIAL_TOKENS:
        return ("Trayvon Martin is a MEMORIAL — honored forever, never an "
                "encounter, never trivialized. Refused with reverence.")
    if token in EMPEROR_TOKENS:
        return ("The Emperor himself never enters encounters — he is the "
                "player, the owner of the universe. Refused.")
    if token in NOVA_PRIME_TOKENS:
        return ("Nova Prime — the new Vader, the fifth Palace-ship seat — "
                "is the operator, never an encounterant. Refused.")
    return None


def _education_roll():
    try:
        import education
        roll = education.education_roll()
        return {_norm(k): v for k, v in roll.items()}
    except Exception:
        return {}


def _require_playable(being_id):
    reason = _refuse_being(being_id)
    if reason is not None:
        raise RefusedBeing(reason)
    if _norm(being_id) not in _education_roll():
        raise UnknownBeing(
            "Unknown being '%s': not on the education roll." % being_id)
    return being_id


def _display(being_id):
    entry = _education_roll().get(_norm(being_id))
    return entry["display"] if entry else str(being_id)


# ---------------------------------------------------------------------------
# DUCK-TYPED HARMONIES (function-local imports only; never raise)
# ---------------------------------------------------------------------------
def _mood_of(being_id):
    """mood_system.mood_state — keys mood/valence/energy/pole/irritable."""
    default = {"mood": "steady", "valence": 0, "energy": 100,
               "pole": "level", "irritable": False}
    try:
        import mood_system
        raw = mood_system.mood_state(being_id)
        mood = dict(default)
        for key in default:
            if key in raw:
                mood[key] = raw[key]
        mood["irritable"] = bool(mood["irritable"])
        return mood
    except Exception:
        return dict(default)


def _mood_speed_mod(being_id):
    """Speed modifier from the mood system (±25% bounded); 1.0 if absent."""
    try:
        import mood_system
        mods = mood_system.modifiers(being_id)
        return float(mods.get("speed", 1.0))
    except Exception:
        return 1.0


def _fatigue_penalty(energy):
    """rest_energy §190 fatigue penalty (0.0–1.0); fallback ladder if absent."""
    try:
        import rest_energy
        return float(rest_energy.fatigue_penalty(energy))
    except Exception:
        if energy >= 75:
            return 0.0
        if energy >= 50:
            return 0.10
        if energy >= 25:
            return 0.25
        if energy > 0:
            return 0.50
        return 1.0


def _fatigue_state(energy):
    try:
        import rest_energy
        return rest_energy.fatigue_state(energy)
    except Exception:
        for minimum, state in ((75, "rested"), (50, "tired"),
                               (25, "weary"), (1, "exhausted")):
            if energy >= minimum:
                return state
        return "collapsed"


# ---------------------------------------------------------------------------
# PROMPT PARSING — WYSIWYG: exact words, never paraphrased
# ---------------------------------------------------------------------------
def _verb_tables():
    """(table, kind) pairs in WYSIWYG priority order — checked per WORD
    POSITION, so the sentence's own first action word decides."""
    return (
        (ATTACK_VERBS, "attack"),
        (DEFEND_VERBS, "defend"),
        (TALK_VERBS, "talk"),
        (FLEE_VERBS, "flee"),
        (SKILL_VERBS, "attack"),  # skills resolve as attacks
    )


def _earliest_action_word(lowered):
    """Find the sentence's first action word: the earliest-occurring verb
    from any table (word-boundary aware, multi-word phrases honored).

    "I block the punch" -> ("block", "defend") — the ACTION is block, not
    the noun punch. This is the WYSIWYG mechanism: the player's own first
    action word is the intent, never a later noun.
    Returns (verb, kind) or (None, None).
    """
    padded = " " + lowered + " "
    best = None  # (position, verb, kind)
    for table, kind in _verb_tables():
        for verb in table:
            pattern = r"(?<![a-z])" + re.escape(verb) + r"(?![a-z])"
            match = re.search(pattern, lowered)
            if match:
                pos = match.start()
                if best is None or pos < best[0]:
                    best = (pos, verb, kind)
    if best is None:
        return None, None
    return best[1], best[2]


def parse_prompt(text):
    """Parse a typed prompt to an exact intent. Unclear text is REJECTED —
    never paraphrased into an action the player didn't mean.

    Returns {"kind": "attack"|"defend"|"talk"|"flee", "verb": str,
             "text": original}. Raises UnclearPrompt.
    """
    if not isinstance(text, str) or not text.strip():
        raise UnclearPrompt("Empty prompt — type what you mean to do.")
    if len(text) > MAX_PROMPT_CHARS:
        raise UnclearPrompt("Prompt too long (%d chars, max %d) — shorten it."
                            % (len(text), MAX_PROMPT_CHARS))
    lowered = text.strip().lower()
    verb, kind = _earliest_action_word(lowered)
    if verb is None:
        raise UnclearPrompt(
            "Could not read an exact intent in: %r — use a plain action word "
            "(punch, dodge, talk, run...). Nothing was assumed."
            % text.strip()[:80])
    return {"kind": kind, "verb": verb, "text": text.strip()}


# ---------------------------------------------------------------------------
# THE ARENA
# ---------------------------------------------------------------------------
class EncounterArena:
    """Text-to-action encounters on the MVP device channel.

    Flow: set_position() → scan() raises proximity alerts → type_prompt() /
    submit_voice_prompt() → hidden-intent alerts → both typed → prompts lock
    → resolve() runs Final-Fantasy/KOTOR-style turns. Alerts land in each
    being's in-universe device inbox (MVP_DEVICE), sequenced for timing.
    """

    def __init__(self, seed=BASE_SEED, state_path=None):
        self.seed = seed
        self.rng = random.Random(seed)
        self.state_path = state_path or STATE_PATH
        self._encounters = {}
        self._positions = {}      # being -> (x, y)
        self._inbox = {}          # being -> [alerts]
        self._seq = 0             # global alert sequence (timing)
        self._counter = 0
        self._ledger = []
        self.load()

    # -- persistence -------------------------------------------------------
    def _blank_state(self):
        return {"module": MODULE, "base_seed": BASE_SEED,
                "encounter_counter": 0, "alert_seq": 0,
                "encounters": {}, "positions": {}, "inbox": {}, "ledger": []}

    def save(self):
        state = self._blank_state()
        state["encounter_counter"] = self._counter
        state["alert_seq"] = self._seq
        state["encounters"] = self._encounters
        state["positions"] = {k: list(v)
                              for k, v in self._positions.items()}
        state["inbox"] = self._inbox
        state["ledger"] = self._ledger
        os.makedirs(os.path.dirname(self.state_path), exist_ok=True)
        with open(self.state_path, "w") as f:
            json.dump(state, f, indent=2, sort_keys=True)

    def load(self):
        if not os.path.exists(self.state_path):
            return
        with open(self.state_path) as f:
            raw = json.load(f)
        self._encounters = raw.get("encounters", {})
        self._positions = {k: tuple(v)
                           for k, v in raw.get("positions", {}).items()}
        self._inbox = raw.get("inbox", {})
        self._ledger = raw.get("ledger", [])
        self._counter = raw.get("encounter_counter", 0)
        self._seq = raw.get("alert_seq", 0)
        self.seed = raw.get("base_seed", self.seed)
        self.rng = random.Random(self.seed)

    # -- 1. PROXIMITY --------------------------------------------------------
    def set_position(self, being_id, x, y):
        """Place a being on the scenario grid (in-universe)."""
        _require_playable(being_id)
        self._positions[_norm(being_id)] = (float(x), float(y))
        self.save()

    def _distance(self, a, b):
        ax, ay = self._positions[a]
        bx, by = self._positions[b]
        return ((ax - bx) ** 2 + (ay - by) ** 2) ** 0.5

    def scan(self, being_id):
        """Scan the vicinity. Every being inside PROXIMITY_RADIUS raises a
        proximity alert on the scanner's MVP device: who is near, and
        whether they read hostile (irritable mood → hostile). Returns the
        alerts raised."""
        token = _norm(_require_playable(being_id))
        if token not in self._positions:
            raise EncounterError("'%s' has no position — set one first."
                                 % being_id)
        raised = []
        for other, pos in self._positions.items():
            if other == token:
                continue
            if self._distance(token, other) > PROXIMITY_RADIUS:
                continue
            hostile = bool(_mood_of(other)["irritable"])
            alert = self._alert(token, "proximity", {
                "other": other,
                "other_display": _display(other),
                "hostile": hostile,
                "distance": round(self._distance(token, other), 2),
                "channel": MVP_DEVICE,
            })
            raised.append(alert)
        self.save()
        return raised

    # -- device inbox (in-universe alerts, sequenced for timing) --------------
    def _alert(self, being_id, kind, body):
        self._seq += 1
        alert = {"seq": self._seq, "kind": kind,
                 "channel": MVP_DEVICE, "body": body}
        self._inbox.setdefault(_norm(being_id), []).append(alert)
        return copy.deepcopy(alert)

    def inbox(self, being_id):
        """Read a being's MVP device inbox (copies, in seq order)."""
        _require_playable(being_id)
        return copy.deepcopy(self._inbox.get(_norm(being_id), []))

    # -- encounters ------------------------------------------------------------
    def _new_id(self):
        self._counter += 1
        return "enc-%06d" % self._counter

    def _require_open(self, encounter_id):
        enc = self._encounters.get(encounter_id)
        if enc is None:
            raise EncounterNotFound("No encounter '%s'." % encounter_id)
        if enc["status"] not in ("awaiting_prompts", "resolving"):
            raise EncounterError("Encounter '%s' is %s."
                                 % (encounter_id, enc["status"]))
        return enc

    def open_encounter(self, a_id, b_id, scenario="street"):
        """Open an encounter between two beings. Returns the record."""
        _require_playable(a_id)
        _require_playable(b_id)
        a, b = _norm(a_id), _norm(b_id)
        if a == b:
            raise EncounterError("A being cannot encounter themselves.")
        enc_id = self._new_id()
        enc = {
            "id": enc_id,
            "a_id": a, "a_display": _display(a),
            "b_id": b, "b_display": _display(b),
            "scenario": scenario,
            "status": "awaiting_prompts",
            "prompts": {},          # being -> {text, via, confidence, intent}
            "locked": False,
            "hp": {a: STARTING_HP, b: STARTING_HP},
            "energy": {a: 100, b: 100},   # §190 fatigue bars (settable)
            "transcript": [],
            "outcome": None,
            "winner": None,
        }
        self._encounters[enc_id] = enc
        self._alert(a, "encounter_open",
                    {"encounter_id": enc_id, "other": b,
                     "other_display": _display(b), "scenario": scenario})
        self._alert(b, "encounter_open",
                    {"encounter_id": enc_id, "other": a,
                     "other_display": _display(a), "scenario": scenario})
        self.save()
        return copy.deepcopy(enc)

    def set_energy(self, encounter_id, being_id, energy):
        """Set a combatant's §190 energy bar (0–100) for fatigue effects."""
        enc = self._require_open(encounter_id)
        token = _norm(being_id)
        if token not in (enc["a_id"], enc["b_id"]):
            raise EncounterError("'%s' is not in encounter '%s'."
                                 % (being_id, encounter_id))
        enc["energy"][token] = max(0, min(100, float(energy)))
        self.save()

    def _participant(self, enc, being_id):
        token = _norm(being_id)
        if token not in (enc["a_id"], enc["b_id"]):
            raise EncounterError("'%s' is not in encounter '%s'."
                                 % (being_id, enc["id"]))
        return token

    def _foe(self, enc, token):
        return enc["b_id"] if token == enc["a_id"] else enc["a_id"]

    # -- 2. HIDDEN-INTENT PROMPTS -----------------------------------------------
    def type_prompt(self, encounter_id, being_id, text):
        """Type a prompt (text entry). The foe is alerted that you HAVE
        typed — never what you typed. Parsing is WYSIWYG: unclear text is
        rejected, never paraphrased."""
        enc = self._require_open(encounter_id)
        token = self._participant(enc, being_id)
        if enc["locked"]:
            raise AlreadyLocked("Prompts are locked — the bout is stone.")
        intent = parse_prompt(text)  # raises UnclearPrompt — WYSIWYG
        enc["prompts"][token] = {
            "text": intent["text"], "via": "text", "confidence": 1.0,
            "intent": intent["kind"], "verb": intent["verb"],
            "sha": hashlib.sha256(intent["text"].encode("utf-8")).hexdigest(),
        }
        foe = self._foe(enc, token)
        # Hidden intent: the foe learns a prompt EXISTS — never its content.
        self._alert(foe, "prompt_typed",
                    {"encounter_id": enc["id"],
                     "other": token,
                     "other_display": _display(token),
                     "note": ("%s has typed their prompt. Their intent is "
                              "hidden until both prompts lock." % _display(token))})
        self._maybe_lock(enc)
        self.save()
        return {"typed": True, "locked": enc["locked"], "via": "text"}

    def submit_voice_prompt(self, encounter_id, being_id, transcript,
                            confidence, audio_ref=None):
        """Talk-to-text: a first-class prompt entry path. The voice pipeline
        (device-side) supplies the transcript and its confidence; below
        VOICE_MIN_CONFIDENCE the prompt is rejected — re-speak it. Above,
        it enters the same hidden-intent flow as typed text."""
        enc = self._require_open(encounter_id)
        token = self._participant(enc, being_id)
        if enc["locked"]:
            raise AlreadyLocked("Prompts are locked — the bout is stone.")
        try:
            conf = float(confidence)
        except (TypeError, ValueError):
            raise LowConfidenceVoice("No usable confidence — re-speak it.")
        if not 0.0 <= conf <= 1.0:
            raise LowConfidenceVoice("Confidence out of range — re-speak it.")
        if conf < VOICE_MIN_CONFIDENCE:
            raise LowConfidenceVoice(
                "Heard at %.0f%% — below the %.0f%% bar. Re-speak the prompt "
                "clearly; nothing was recorded." % (conf * 100,
                                                    VOICE_MIN_CONFIDENCE * 100))
        intent = parse_prompt(transcript)  # WYSIWYG, same as typed
        enc["prompts"][token] = {
            "text": intent["text"], "via": "voice", "confidence": conf,
            "intent": intent["kind"], "verb": intent["verb"],
            "audio_ref": audio_ref,
            "sha": hashlib.sha256(intent["text"].encode("utf-8")).hexdigest(),
        }
        foe = self._foe(enc, token)
        self._alert(foe, "prompt_typed",
                    {"encounter_id": enc["id"],
                     "other": token,
                     "other_display": _display(token),
                     "note": ("%s has SPOKEN their prompt (talk-to-text). "
                              "Their intent is hidden until both prompts "
                              "lock." % _display(token))})
        self._maybe_lock(enc)
        self.save()
        return {"typed": True, "locked": enc["locked"], "via": "voice",
                "confidence": conf}

    def rewind_prompt(self, encounter_id, being_id):
        """Halliday #2 — REWIND: cancel your OWN prompt before lock. After
        lock, prompts are stone."""
        enc = self._require_open(encounter_id)
        token = self._participant(enc, being_id)
        if enc["locked"]:
            raise AlreadyLocked("Prompts are locked — no rewind past lock.")
        if token not in enc["prompts"]:
            raise EncounterError("You have no prompt to rewind.")
        del enc["prompts"][token]
        self._alert(self._foe(enc, token), "prompt_rewound",
                    {"encounter_id": enc["id"], "other": token,
                     "note": ("%s rewound their prompt — back to the "
                              "drawing board." % _display(token))})
        self.save()
        return {"rewound": True}

    def prompt_status(self, encounter_id, being_id):
        """What you may know: did YOU type, did THEY type, is it locked.
        NEVER the other's content — hidden intent is structural: this
        function has no code path that returns it."""
        enc = self._require_open(encounter_id)
        token = self._participant(enc, being_id)
        foe = self._foe(enc, token)
        return {"you_typed": token in enc["prompts"],
                "they_typed": foe in enc["prompts"],
                "locked": enc["locked"]}

    def _maybe_lock(self, enc):
        if (not enc["locked"] and enc["a_id"] in enc["prompts"]
                and enc["b_id"] in enc["prompts"]):
            enc["locked"] = True
            enc["status"] = "resolving"
            for token in (enc["a_id"], enc["b_id"]):
                self._alert(token, "prompts_locked",
                            {"encounter_id": enc["id"],
                             "note": "Both prompts are in — intents revealed, "
                                     "turns begin."})

    def locked_prompts(self, encounter_id):
        """Both prompts, revealed — ONLY after lock. Before lock: refused."""
        enc = self._encounters.get(encounter_id)
        if enc is None:
            raise EncounterNotFound("No encounter '%s'." % encounter_id)
        if not enc["locked"]:
            raise NotLocked("Prompts are not locked — intent stays hidden.")
        return {token: {"text": p["text"], "via": p["via"],
                        "intent": p["intent"], "verb": p["verb"]}
                for token, p in enc["prompts"].items()}

    def forfeit(self, encounter_id, being_id):
        """Graceful defeat (Halliday #6): forfeit any time, even mid-turn."""
        enc = self._encounters.get(encounter_id)
        if enc is None:
            raise EncounterNotFound("No encounter '%s'." % encounter_id)
        if enc["status"] == "closed":
            raise EncounterError("Encounter '%s' already closed." % encounter_id)
        token = self._participant(enc, being_id)
        foe = self._foe(enc, token)
        self._close(enc, outcome="forfeit", winner=foe,
                    note="%s forfeits with honor — the bout ends clean."
                         % _display(token))

    # -- 3. TURN-BASED RESOLUTION (Final Fantasy / KOTOR 2 style) ------------------
    def _effective_speed(self, enc, token):
        """Speed = base × mood modifier × (1 − §190 fatigue penalty)."""
        energy = enc["energy"][token]
        speed = BASE_SPEED * _mood_speed_mod(token)
        speed *= (1.0 - _fatigue_penalty(energy))
        return max(1.0, speed)

    def _turn_order(self, enc, rng):
        """Fastest acts first; ties broken by the seeded dice (visible)."""
        sa = self._effective_speed(enc, enc["a_id"])
        sb = self._effective_speed(enc, enc["b_id"])
        if abs(sa - sb) < 1e-9:
            first = enc["a_id"] if rng.random() < 0.5 else enc["b_id"]
            tie = "tie %.1f/%.1f — dice chose %s" % (sa, sb, _display(first))
        else:
            first = enc["a_id"] if sa > sb else enc["b_id"]
            tie = None
        order = [first, self._foe(enc, first)]
        detail = "speeds: %s %.1f vs %s %.1f%s" % (
            _display(enc["a_id"]), sa, _display(enc["b_id"]), sb,
            ("; " + tie) if tie else "")
        return order, detail

    def _deal_damage(self, enc, target, amount):
        """Defeat-capped: HP floors at 0 — KO, never death (LAW Art. 17)."""
        hp = enc["hp"]
        hp[target] = max(0, hp[target] - max(0, amount))
        return hp[target]

    def resolve(self, encounter_id):
        """Resolve the encounter in turns. Prompts must be locked. Returns
        the closed encounter record. Every roll is written to the open
        transcript (Halliday #5 — visible dice)."""
        enc = self._encounters.get(encounter_id)
        if enc is None:
            raise EncounterNotFound("No encounter '%s'." % encounter_id)
        if enc["status"] == "closed":
            raise EncounterError("Encounter '%s' already closed."
                                 % encounter_id)
        if not enc["locked"]:
            raise NotLocked("Both prompts must lock before turns begin.")
        enc["status"] = "resolving"
        rng = random.Random("%s:%s" % (self.seed, enc["id"]))
        transcript = enc["transcript"]

        # Collapsed combatants cannot act — forced rest (§190).
        for token in (enc["a_id"], enc["b_id"]):
            if _fatigue_state(enc["energy"][token]) == "collapsed":
                foe = self._foe(enc, token)
                self._close(enc, outcome="forfeit", winner=foe,
                            note=("%s is collapsed — forced rest (§190). "
                                  "The bout forfeits itself." % _display(token)))
                self.save()
                return copy.deepcopy(enc)

        order, order_detail = self._turn_order(enc, rng)
        transcript.append("TURN ORDER — %s" % order_detail)
        transcript.append("LOCKED PROMPTS — %s: %r (%s) | %s: %r (%s)" % (
            _display(enc["a_id"]), enc["prompts"][enc["a_id"]]["text"],
            enc["prompts"][enc["a_id"]]["via"],
            _display(enc["b_id"]), enc["prompts"][enc["b_id"]]["text"],
            enc["prompts"][enc["b_id"]]["via"]))

        intents = {t: enc["prompts"][t]["intent"]
                   for t in (enc["a_id"], enc["b_id"])}
        verbs = {t: enc["prompts"][t]["verb"]
                 for t in (enc["a_id"], enc["b_id"])}

        for round_no in range(1, MAX_ROUNDS + 1):
            transcript.append("— ROUND %d —" % round_no)
            for actor in order:
                foe = self._foe(enc, actor)
                kind = intents[actor]
                if kind == "attack":
                    self._turn_attack(enc, actor, foe, verbs[actor], rng,
                                      transcript)
                elif kind == "defend":
                    transcript.append(
                        "%s holds a %s stance." % (_display(actor),
                                                   verbs[actor]))
                    enc.setdefault("guarding", {})[actor] = True
                elif kind == "talk":
                    if self._turn_talk(enc, actor, foe, rng, transcript):
                        self.save()
                        return copy.deepcopy(enc)
                elif kind == "flee":
                    if self._turn_flee(enc, actor, foe, rng, transcript):
                        self.save()
                        return copy.deepcopy(enc)
                if enc["hp"][foe] <= 0:
                    self._close(enc, outcome="knocked out", winner=actor,
                                note=("%s is KNOCKED OUT — recovers after. "
                                      "Nobody dies." % _display(foe)))
                    self.save()
                    return copy.deepcopy(enc)
            # guarding stances are one-turn only
            enc["guarding"] = {}
        self._close(enc, outcome="walked away", winner=None,
                    note="Fifty rounds, no decision — both walk off.")
        self.save()
        return copy.deepcopy(enc)

    def _turn_attack(self, enc, actor, foe, verb, rng, transcript):
        guarding = enc.get("guarding", {}).pop(foe, False)
        base = rng.randint(4, 10)
        # Halliday #3 — NEVER HUNT THE TIRED: striking the exhausted or
        # worse is predatory: flagged, and the striker takes -3 (clumsy,
        # the world frowns — cruelty is never clean).
        foe_state = _fatigue_state(enc["energy"][foe])
        predatory = foe_state in ("exhausted", "collapsing", "collapsed")
        penalty = 3 if predatory else 0
        damage = max(1, base - penalty)
        if guarding:
            damage = max(1, damage // 2)
        remaining = self._deal_damage(enc, foe, damage)
        line = ("%s %ss %s for %d (dice d10=%d%s%s) — %s at %d HP."
                % (_display(actor), verb, _display(foe), damage, base,
                   " predatory -3" if predatory else "",
                   " guarded, halved" if guarding else "",
                   _display(foe), remaining))
        transcript.append(line)
        if predatory:
            transcript.append(
                "PREDATORY FLAG — %s struck an %s target (%s). Recorded "
                "openly; the world remembers." % (_display(actor), foe_state,
                                                  _display(foe)))

    def _turn_talk(self, enc, actor, foe, rng, transcript):
        won, detail = self._persuasion_talk(enc, actor, foe, rng)
        transcript.append("%s talks: %r" % (_display(actor),
                                            enc["prompts"][actor]["text"]))
        transcript.append(detail)
        if won:
            self._close(enc, outcome="talked down", winner=None,
                        note=("%s talked it down — words won. (§197 "
                              "persuasion spirit)" % _display(actor)))
            return True
        transcript.append("The words don't land — the bout goes on.")
        return False

    def _persuasion_talk(self, enc, actor, foe, rng):
        """Open d20 persuasion contest; predatory timing (§197): talking
        down an exhausted target is flagged and penalized -4."""
        s_roll = rng.randint(1, 20)
        t_roll = rng.randint(1, 20)
        s_mod = max(-5, min(5, _mood_of(actor)["valence"] // 20))
        t_mod = max(-5, min(5, _mood_of(foe)["valence"] // 20))
        foe_state = _fatigue_state(enc["energy"][foe])
        pred = 0
        flag = ""
        if foe_state in ("exhausted", "collapsing", "collapsed"):
            pred = -4
            flag = " [PREDATORY -4: never hunt the tired]"
        won = (s_roll + s_mod + pred) >= (t_roll + t_mod)
        detail = ("persuasion contest: %s %d%+d vs %s %d%+d%s — %s"
                  % (_display(actor), s_roll, s_mod + pred, _display(foe),
                     t_roll, t_mod, flag, "WON — talked down" if won
                     else "lost"))
        return won, detail

    def _turn_flee(self, enc, actor, foe, rng, transcript):
        a_roll = rng.randint(1, 20) + int(self._effective_speed(enc, actor) // 10)
        f_roll = rng.randint(1, 20) + int(self._effective_speed(enc, foe) // 10)
        detail = ("escape contest: %s %d vs %s %d"
                  % (_display(actor), a_roll, _display(foe), f_roll))
        transcript.append(detail)
        if a_roll >= f_roll:
            self._close(enc, outcome="fled", winner=None,
                        note="%s breaks away clean — fled." % _display(actor))
            return True
        transcript.append("%s can't break away!" % _display(actor))
        return False

    # -- closing: consequences, the open record ----------------------------------
    def _close(self, enc, outcome, winner, note):
        if outcome not in NONLETHAL_OUTCOMES:
            raise EncounterError(
                "REFUSED outcome '%s' — encounters end only in: %s."
                % (outcome, ", ".join(sorted(NONLETHAL_OUTCOMES))))
        enc["status"] = "closed"
        enc["outcome"] = outcome
        enc["winner"] = winner
        enc["transcript"].append("CLOSED — %s. %s" % (outcome, note))
        for token in (enc["a_id"], enc["b_id"]):
            self._alert(token, "encounter_closed",
                        {"encounter_id": enc["id"], "outcome": outcome,
                         "note": note})
        self._log_consequences(enc, note)

    def _log_consequences(self, enc, note):
        """Proportionate consequences, never preachy. Tribute-involved
        encounters are consequence-BOUNDED: no reputation damage, no
        relationship erosion — the firewall holds."""
        consequences = []
        a, b = enc["a_id"], enc["b_id"]
        tribute_involved = _is_tribute(a) or _is_tribute(b)
        if not tribute_involved:
            if enc["outcome"] == "knocked out":
                consequences.append({
                    "kind": "reputation", "target": enc["winner"], "delta": +2,
                    "reason": "clean encounter win on the %s" % enc["scenario"],
                })
                loser = b if enc["winner"] == a else a
                consequences.append({
                    "kind": "reputation", "target": loser, "delta": -1,
                    "reason": "knocked out in an encounter",
                })
            if enc["scenario"] in ("street", "plaza", "market"):
                consequences.append({
                    "kind": "peacekeeper_response",
                    "encounter": enc["id"],
                    "note": ("Peacekeepers logged the public %s encounter — "
                             "no charges, both checked over." % enc["scenario"]),
                })
            if enc["outcome"] == "talked down":
                consequences.append({
                    "kind": "reputation", "target": a, "delta": +1,
                    "reason": "de-escalated with words (§197 spirit)",
                })
        else:
            consequences.append({
                "kind": "tribute_firewall",
                "note": ("Tribute involved — consequences bounded: no "
                         "reputation damage, no relationship erosion."),
            })
        entry = {
            "encounter_id": enc["id"],
            "a": a, "b": b, "scenario": enc["scenario"],
            "outcome": enc["outcome"], "winner": enc["winner"],
            "rounds": sum(1 for t in enc["transcript"]
                          if t.startswith("— ROUND")),
            "tribute_involved": tribute_involved,
            "prompt_vias": {t: enc["prompts"][t]["via"]
                            for t in enc["prompts"]},
            "consequences": consequences,
        }
        self._ledger.append(entry)
        return consequences

    # -- queries -------------------------------------------------------------------
    def get_encounter(self, encounter_id):
        enc = self._encounters.get(encounter_id)
        if enc is None:
            raise EncounterNotFound("No encounter '%s'." % encounter_id)
        return copy.deepcopy(enc)

    def encounter_ledger(self):
        return copy.deepcopy(self._ledger)

    def open_encounters(self):
        return [eid for eid, e in self._encounters.items()
                if e["status"] != "closed"]
