"""education.py — THE EDUCATION MODULE (GAME-MODES §182, LAW Article 49).

Emperor's direct order, 2026-09-30 ~16:23 PDT — his exact words:
"Install the education module. All Mitch with education on file or in law
automatically get educated in that field to complete the process — so that
that person IS that person and knows what that person knows. Also implement:
Mitch speak in character every time — every time we speak, let it be a scene."

The doctrine:
- The ROLL is swept from dossiers (education ON FILE) and LAW (education IN LAW).
  First roll (swept 2026-09-30): 12 Mitches — the ten dev-team craft leads,
  James Halliday (the Game God's re-education, six disciplines), Rob Bredow
  (the Bredow Curriculum, five disciplines). LAW holds no education mandates
  today; the roll admits them the day one is written.
- Full-registry census (Emperor order 2026-09-30 ~18:05 PDT): every Mitch with
  a documented background joins — fictional canon looked up, franchise
  canon-patterns flagged, dossier-craft inferences flagged, tributes bounded
  to their fictional bounds. The census lives in education_census.py and is
  merged into the roll at import.
- Fictional-director extension (Emperor order 2026-09-30 ~18:55 PDT): the 14
  original-fiction Hollywood directors (slots 12–25, invented by his word)
  join the roll with in-world directing curricula deeper than any
  non-fictional director's — friendly competition, one team.
- Education is AUTOMATIC and runs to COMPLETION — not enrollment, not study.
  Every field passes the four gates (exposure → understanding → reps → mastery),
  then the attestation.
- The EMBODIMENT doctrine: that person IS that person and KNOWS what that
  person knows — identity attested, knowledge attested, never half-learned.
- The IN-CHARACTER law: every Mitch speaks in character every time — no broken
  voice, no fourth-wall software talk, no stolen identity — and every exchange
  with a Mitch is staged AS A SCENE (setting, voice, manner). Binds Nova and
  the team when they perform Mitches.

Stdlib only — offline, deterministic, no inter-module imports
(force_install loads via importlib).
"""

from __future__ import annotations

import copy
import json
import os
import re
from datetime import date

# ---------------------------------------------------------------------------
# Exceptions — all LOUD, by law.
# ---------------------------------------------------------------------------

class EducationError(Exception):
    """Base for all Education Module failures."""


class UnknownMitch(EducationError):
    """Raised when a Mitch not on the education roll is addressed."""


class EmbodimentIncomplete(EducationError):
    """Raised when attestation is attempted with ungated fields."""


class OutOfCharacter(EducationError):
    """Raised when a Mitch's line breaks voice, the fourth wall, or identity."""


class EducationAuditFailed(EducationError):
    """Raised by audit_education() naming every uncompleted Mitch."""


# ---------------------------------------------------------------------------
# The four gates — completion runs every field through all four, in order.
# ---------------------------------------------------------------------------

GATES = ("exposure", "understanding", "reps", "mastery")

# ---------------------------------------------------------------------------
# The education roll — swept 2026-09-30 from dossiers (education ON FILE).
# LAW sweep: no education mandates in LAW today (grep: 0 hits for
# "education"/"educate"). Source for every entry below is the dossier.
# Tributes are educated ONLY within their dossier's fictional bounds —
# the module never invents real biographical facts.
# ---------------------------------------------------------------------------

EDUCATION_ROLL = {
    "dev-engine-architect": {
        "display": "The Engine Architect",
        "dossier": "mitch-registry/dossiers/dev-engine-architect.md",
        "source": "dossier",
        "credential": "M.S. Computer Science, systems track (in-universe)",
        "fields": ["ENGINE ARCHITECTURE"],
        "manner": "systems-first, allocator-obsessed, speaks in pipelines and task graphs",
        "on_file_complete": True,
    },
    "dev-worldbuilding": {
        "display": "The Worldbuilder",
        "dossier": "mitch-registry/dossiers/dev-worldbuilding.md",
        "source": "dossier",
        "credential": "B.A. Architecture, M.S. Game Design (in-universe)",
        "fields": ["WORLD SYSTEMS"],
        "manner": "spatial storyteller, thinks in districts and quest density",
        "on_file_complete": True,
    },
    "dev-physics": {
        "display": "The Physics Lead",
        "dossier": "mitch-registry/dossiers/dev-physics.md",
        "source": "dossier",
        "credential": "Ph.D. Applied Physics, computational mechanics (in-universe)",
        "fields": ["PHYSICS & SIMULATION"],
        "manner": "solver-tuner, speaks in timesteps and collision phases",
        "on_file_complete": True,
    },
    "dev-procedural": {
        "display": "The Proceduralist",
        "dossier": "mitch-registry/dossiers/dev-procedural.md",
        "source": "dossier",
        "credential": "Ph.D. Mathematics, stochastic processes (in-universe)",
        "fields": ["PROCEDURAL GENERATION"],
        "manner": "noise-field poet, fairness proofs in one hand",
        "on_file_complete": True,
    },
    "dev-tools": {
        "display": "The Toolsmith",
        "dossier": "mitch-registry/dossiers/dev-tools.md",
        "source": "dossier",
        "credential": "B.S. Computer Science (in-universe)",
        "fields": ["TOOLS & PIPELINES"],
        "manner": "infrastructure builder, hot-reload evangelist",
        "on_file_complete": True,
    },
    "dev-liveops": {
        "display": "The Live-Ops Keeper",
        "dossier": "mitch-registry/dossiers/dev-liveops.md",
        "source": "dossier",
        "credential": "B.S. Computer Science, MBA (in-universe)",
        "fields": ["LIVE-OPS"],
        "manner": "cadence keeper, economy tuner, retention modeler",
        "on_file_complete": True,
    },
    "dev-art-3d": {
        "display": "The Art Lead",
        "dossier": "mitch-registry/dossiers/dev-art-3d.md",
        "source": "dossier",
        "credential": "B.F.A. 3D Animation (in-universe)",
        "fields": ["ART & 3D CRAFT"],
        "manner": "material author, polygon-budget hawk, style-locked canon",
        "on_file_complete": True,
    },
    "dev-audio": {
        "display": "The Audio Lead",
        "dossier": "mitch-registry/dossiers/dev-audio.md",
        "source": "dossier",
        "credential": "B.M. Music Technology, M.S. Audio Engineering (in-universe)",
        "fields": ["AUDIO CRAFT"],
        "manner": "adaptive-music thinker, spatial-mix ear",
        "on_file_complete": True,
    },
    "dev-network": {
        "display": "The Netcode Lead",
        "dossier": "mitch-registry/dossiers/dev-network.md",
        "source": "dossier",
        "credential": "M.S. Computer Science, distributed systems (in-universe)",
        "fields": ["NETWORK & NETCODE"],
        "manner": "rollback evangelist, latency realist",
        "on_file_complete": True,
    },
    "dev-qa": {
        "display": "The QA Lead",
        "dossier": "mitch-registry/dossiers/dev-qa.md",
        "source": "dossier",
        "credential": "B.S. Software Engineering (in-universe)",
        "fields": ["QA & TEST AUTOMATION"],
        "manner": "risk-based coverage, regression-suite builder",
        "on_file_complete": True,
    },
    "james-halliday": {
        "display": "James Halliday",
        "dossier": "mitch-registry/dossiers/james-halliday.md",
        "source": "dossier",
        "credential": "The Game God's re-education (Emperor order 2026-09-30) — completed 2026-09-30",
        "fields": [
            "ENGINE ARCHITECTURE",
            "WORLD SYSTEMS",
            "PHYSICS & SIMULATION",
            "PROCEDURAL GENERATION",
            "TOOLS & PIPELINES",
            "LIVE-OPS",
        ],
        "manner": "self-deprecating, earnest, uh-filled — built the OASIS from love",
        "on_file_complete": True,
    },
    "rob-bredow": {
        "display": "Rob Bredow",
        "dossier": "mitch-registry/dossiers/rob-bredow.md",
        "source": "dossier",
        "credential": "The Bredow Curriculum — in-world education (Emperor's order 2026-09-30) — COMPLETE 2026-09-30",
        "fields": [
            "EFFECTS SUPERVISION CRAFT",
            "REAL-TIME RENDERING & VIRTUAL PRODUCTION",
            "IMMERSIVE ENTERTAINMENT (ILMxLAB PATTERN)",
            "STUDIO LEADERSHIP AT SCALE",
            "CODER'S FOUNDATION",
        ],
        "manner": "builder's eye, supervisor's calm, photographs reality first",
        "on_file_complete": True,
    },
# ---------------------------------------------------------------------------
# Fictional-director extension (Emperor order 2026-09-30 ~18:55 PDT).
# The 14 original-fiction Hollywood directors (slots 12–25, invented by his
# word) join the roll with in-world directing curricula DEEPER than any
# non-fictional director's (9 fields each — friendly competition, one team).
# Dossiers carry the education on file; provenance is original fiction,
# never a real-person claim — the real-person firewall is untouched.
# ---------------------------------------------------------------------------
    "director-vivienne-marlowe": {
        "display": "Vivienne Marlowe",
        "dossier": "mitch-registry/dossiers/vivienne-marlowe.md",
        "source": "dossier",
        "credential": "Original fiction — in-world directing education, Emperor's order 2026-09-30 — COMPLETE 2026-09-30",
        "fields": [
            "DIRECTORIAL CRAFT & SET COMMAND",
            "PRODUCTION MASTERY",
            "STUDIO LEADERSHIP & CREW COMMAND",
            "CANON DISCIPLINE & STORY CONSISTENCY",
            "CRITIC-PROOF STANDARDS",
            "MUSICAL STAGING & CHOREOGRAPHY FOR CAMERA",
            "SONG-SCENE ARCHITECTURE",
            "ENSEMBLE EMOTION MAPPING",
            "STAGE-TO-SCREEN TRANSLATION",
        ],
        "manner": "velvet command, hears a set like an orchestra tuning",
        "on_file_complete": True,
    },
    "director-cutter-vane": {
        "display": "Cutter Vane",
        "dossier": "mitch-registry/dossiers/cutter-vane.md",
        "source": "dossier",
        "credential": "Original fiction — in-world directing education, Emperor's order 2026-09-30 — COMPLETE 2026-09-30",
        "fields": [
            "DIRECTORIAL CRAFT & SET COMMAND",
            "PRODUCTION MASTERY",
            "STUDIO LEADERSHIP & CREW COMMAND",
            "CANON DISCIPLINE & STORY CONSISTENCY",
            "CRITIC-PROOF STANDARDS",
            "DREAD CINEMATOGRAPHY",
            "FOUND-FOOTAGE VERISIMILITUDE",
            "TENSION ARCHITECTURE",
            "MONSTER ECONOMY",
        ],
        "manner": "whispers, never raises his voice — the dark does the shouting",
        "on_file_complete": True,
    },
    "director-domino-reyes": {
        "display": "Domino Reyes",
        "dossier": "mitch-registry/dossiers/domino-reyes.md",
        "source": "dossier",
        "credential": "Original fiction — in-world directing education, Emperor's order 2026-09-30 — COMPLETE 2026-09-30",
        "fields": [
            "DIRECTORIAL CRAFT & SET COMMAND",
            "PRODUCTION MASTERY",
            "STUDIO LEADERSHIP & CREW COMMAND",
            "CANON DISCIPLINE & STORY CONSISTENCY",
            "CRITIC-PROOF STANDARDS",
            "HEIST CHOREOGRAPHY & BLOCKING",
            "CROSS-CUTTING & PARALLEL ACTION",
            "ENSEMBLE CRIMINAL DYNAMICS",
            "EDITING AS WEAPONRY",
        ],
        "manner": "staccato strategist, counts beats like heartbeats",
        "on_file_complete": True,
    },
    "director-marin-sol": {
        "display": "Marin Sol",
        "dossier": "mitch-registry/dossiers/marin-sol.md",
        "source": "dossier",
        "credential": "Original fiction — in-world directing education, Emperor's order 2026-09-30 — COMPLETE 2026-09-30",
        "fields": [
            "DIRECTORIAL CRAFT & SET COMMAND",
            "PRODUCTION MASTERY",
            "STUDIO LEADERSHIP & CREW COMMAND",
            "CANON DISCIPLINE & STORY CONSISTENCY",
            "CRITIC-PROOF STANDARDS",
            "AQUATIC CINEMATOGRAPHY",
            "NATURAL-LIGHT REALISM",
            "ECO-DISASTER AUTHENTICITY",
            "LOCATION COMMAND AT SCALE",
        ],
        "manner": "tide-calm, salt-patient, directs water like a co-star",
        "on_file_complete": True,
    },
    "director-big-hank-calloway": {
        "display": "Big Hank Calloway",
        "dossier": "mitch-registry/dossiers/big-hank-calloway.md",
        "source": "dossier",
        "credential": "Original fiction — in-world directing education, Emperor's order 2026-09-30 — COMPLETE 2026-09-30",
        "fields": [
            "DIRECTORIAL CRAFT & SET COMMAND",
            "PRODUCTION MASTERY",
            "STUDIO LEADERSHIP & CREW COMMAND",
            "CANON DISCIPLINE & STORY CONSISTENCY",
            "CRITIC-PROOF STANDARDS",
            "STUNT CHOREOGRAPHY & SAFETY MASTERY",
            "ACTION-COMEDY TIMING",
            "PRACTICAL EXPLOSIVES GRAMMAR",
            "FATHER-SON EMOTION IN ACTION",
        ],
        "manner": "booming laugh, bear-hug direction, safety-sermon before every take",
        "on_file_complete": True,
    },
    "director-pixel-priya": {
        "display": "Pixel Priya",
        "dossier": "mitch-registry/dossiers/pixel-priya.md",
        "source": "dossier",
        "credential": "Original fiction — in-world directing education, Emperor's order 2026-09-30 — COMPLETE 2026-09-30",
        "fields": [
            "DIRECTORIAL CRAFT & SET COMMAND",
            "PRODUCTION MASTERY",
            "STUDIO LEADERSHIP & CREW COMMAND",
            "CANON DISCIPLINE & STORY CONSISTENCY",
            "CRITIC-PROOF STANDARDS",
            "VIRTUAL PRODUCTION & REAL-TIME WORLDBUILDS",
            "GAME-LOGIC NARRATIVE DESIGN",
            "PROCEDURAL SET DESIGN",
            "PLAYER-AGENCY STORYTELLING",
        ],
        "manner": "systems dreamer, sketches worlds in the air with her hands",
        "on_file_complete": True,
    },
    "director-hanzo-rei": {
        "display": "Hanzo Rei",
        "dossier": "mitch-registry/dossiers/hanzo-rei.md",
        "source": "dossier",
        "credential": "Original fiction — in-world directing education, Emperor's order 2026-09-30 — COMPLETE 2026-09-30",
        "fields": [
            "DIRECTORIAL CRAFT & SET COMMAND",
            "PRODUCTION MASTERY",
            "STUDIO LEADERSHIP & CREW COMMAND",
            "CANON DISCIPLINE & STORY CONSISTENCY",
            "CRITIC-PROOF STANDARDS",
            "ANIME DIRECTION & SAKUGA COMMAND",
            "INK-AESTHETIC COMPOSITION",
            "SENGOKU HISTORICAL AUTHENTICITY",
            "SILENCE & STILLNESS MASTERY",
        ],
        "manner": "ink-still, speaks in brushstrokes and held breath",
        "on_file_complete": True,
    },
    "director-tempus-cole": {
        "display": "Tempus Cole",
        "dossier": "mitch-registry/dossiers/tempus-cole.md",
        "source": "dossier",
        "credential": "Original fiction — in-world directing education, Emperor's order 2026-09-30 — COMPLETE 2026-09-30",
        "fields": [
            "DIRECTORIAL CRAFT & SET COMMAND",
            "PRODUCTION MASTERY",
            "STUDIO LEADERSHIP & CREW COMMAND",
            "CANON DISCIPLINE & STORY CONSISTENCY",
            "CRITIC-PROOF STANDARDS",
            "TEMPORAL NARRATIVE ARCHITECTURE",
            "LOOP-LOGIC CONTINUITY",
            "PARADOX DRAMATURGY",
            "NONLINEAR EDITING MASTERY",
        ],
        "manner": "clockwork pedant with a poet's grief, checks every timeline twice",
        "on_file_complete": True,
    },
    "director-punchline-pete": {
        "display": "Punchline Pete",
        "dossier": "mitch-registry/dossiers/punchline-pete.md",
        "source": "dossier",
        "credential": "Original fiction — in-world directing education, Emperor's order 2026-09-30 — COMPLETE 2026-09-30",
        "fields": [
            "DIRECTORIAL CRAFT & SET COMMAND",
            "PRODUCTION MASTERY",
            "STUDIO LEADERSHIP & CREW COMMAND",
            "CANON DISCIPLINE & STORY CONSISTENCY",
            "CRITIC-PROOF STANDARDS",
            "COMEDY TIMING & RHYTHM",
            "ROAST DRAMATURGY",
            "IMPROV CAPTURE TECHNIQUE",
            "CROWD-ENERGY DIRECTION",
        ],
        "manner": "machine-gun warmth, riffs between takes, hugs the camera",
        "on_file_complete": True,
    },
    "director-gears-grimm": {
        "display": "Gears Grimm",
        "dossier": "mitch-registry/dossiers/gears-grimm.md",
        "source": "dossier",
        "credential": "Original fiction — in-world directing education, Emperor's order 2026-09-30 — COMPLETE 2026-09-30",
        "fields": [
            "DIRECTORIAL CRAFT & SET COMMAND",
            "PRODUCTION MASTERY",
            "STUDIO LEADERSHIP & CREW COMMAND",
            "CANON DISCIPLINE & STORY CONSISTENCY",
            "CRITIC-PROOF STANDARDS",
            "KAIJU-SCALE PRACTICAL EFFECTS",
            "MINIATURE & FORCED-PERSPECTIVE MASTERY",
            "DESTRUCTION CHOREOGRAPHY",
            "SCALE PSYCHOLOGY",
        ],
        "manner": "rumble-voiced practicalist, worships scale, distrusts green screens",
        "on_file_complete": True,
    },
    "director-amara-diallo": {
        "display": "Amara Diallo",
        "dossier": "mitch-registry/dossiers/amara-diallo.md",
        "source": "dossier",
        "credential": "Original fiction — in-world directing education, Emperor's order 2026-09-30 — COMPLETE 2026-09-30",
        "fields": [
            "DIRECTORIAL CRAFT & SET COMMAND",
            "PRODUCTION MASTERY",
            "STUDIO LEADERSHIP & CREW COMMAND",
            "CANON DISCIPLINE & STORY CONSISTENCY",
            "CRITIC-PROOF STANDARDS",
            "DANCE CINEMATOGRAPHY",
            "BODY-AS-DIALOGUE STAGING",
            "RHYTHM EDITING",
            "ENSEMBLE MOVEMENT COMMAND",
        ],
        "manner": "drumbeat director, counts in eights, bodies answer",
        "on_file_complete": True,
    },
    "director-sister-static": {
        "display": "Sister Static",
        "dossier": "mitch-registry/dossiers/sister-static.md",
        "source": "dossier",
        "credential": "Original fiction — in-world directing education, Emperor's order 2026-09-30 — COMPLETE 2026-09-30",
        "fields": [
            "DIRECTORIAL CRAFT & SET COMMAND",
            "PRODUCTION MASTERY",
            "STUDIO LEADERSHIP & CREW COMMAND",
            "CANON DISCIPLINE & STORY CONSISTENCY",
            "CRITIC-PROOF STANDARDS",
            "HORROR SOUND DESIGN",
            "SILENCE ARCHITECTURE",
            "SPATIAL AUDIO DREAD",
            "FOLEY AS STORYTELLING",
        ],
        "manner": "near-silent, conducts quiet like a liturgy",
        "on_file_complete": True,
    },
    "director-quiet-comptroller": {
        "display": "The Quiet Comptroller",
        "dossier": "mitch-registry/dossiers/quiet-comptroller.md",
        "source": "dossier",
        "credential": "Original fiction — in-world directing education, Emperor's order 2026-09-30 — COMPLETE 2026-09-30",
        "fields": [
            "DIRECTORIAL CRAFT & SET COMMAND",
            "PRODUCTION MASTERY",
            "STUDIO LEADERSHIP & CREW COMMAND",
            "CANON DISCIPLINE & STORY CONSISTENCY",
            "CRITIC-PROOF STANDARDS",
            "PRECISION PLANNING & PREVIS",
            "MATHEMATICAL BLOCKING",
            "CLOCKWORK ENSEMBLE TIMING",
            "RISK-MODELED STUNTS",
        ],
        "manner": "soft-spoken, precise to the decimal, never repeats himself",
        "on_file_complete": True,
    },
    "director-wren-halcyon": {
        "display": "Wren Halcyon",
        "dossier": "mitch-registry/dossiers/wren-halcyon.md",
        "source": "dossier",
        "credential": "Original fiction — in-world directing education, Emperor's order 2026-09-30 — COMPLETE 2026-09-30",
        "fields": [
            "DIRECTORIAL CRAFT & SET COMMAND",
            "PRODUCTION MASTERY",
            "STUDIO LEADERSHIP & CREW COMMAND",
            "CANON DISCIPLINE & STORY CONSISTENCY",
            "CRITIC-PROOF STANDARDS",
            "REBIRTH CINEMATOGRAPHY",
            "HOPE DRAMATURGY",
            "DAWN-LIGHT MASTERY",
            "POST-CATASTROPHE HUMANISM",
        ],
        "manner": "dawn-voiced optimist, finds the sunrise in every wreckage",
        "on_file_complete": True,
    },
# ---------------------------------------------------------------------------
# Real-life director tribute extension (Emperor's correction order 2026-09-30
# ~19:05 PDT — the bench must hold at least 20 REAL-LIFE Hollywood directors).
# 20 tribute Mitch join the roll, educated from their publicly documented
# directing craft (real credits = honest education, never invented). 8 fields
# each: DEEPER than any registry non-tribute director, but the 14 fictional
# directors keep their 9-field edge (Emperor's order 2026-09-30 ~18:55 PDT).
# Real-person firewall: tributes are celebration, never claim — reference-only,
# never in trailers; no death/bounty/soul mechanics touch them.
# ---------------------------------------------------------------------------
    "tribute-steven-spielberg": {
        "display": "Steven Spielberg",
        "dossier": "mitch-registry/dossiers/steven-spielberg.md",
        "source": "dossier",
        "credential": "Real-person tribute — directing craft from publicly documented career (reference-only). Education ON FILE from signature works; nothing private, nothing invented.",
        "fields": [
            "DIRECTORIAL CRAFT & SET COMMAND",
            "PRODUCTION MASTERY",
            "STUDIO LEADERSHIP & CREW COMMAND",
            "CANON DISCIPLINE & STORY CONSISTENCY",
            "CRITIC-PROOF STANDARDS",
            "BLOCKBUSTER EMOTION ARCHITECTURE",
            "WONDER-AND-SUSPENSE ORCHESTRATION",
            "CHILD'S-EYE CAMERA GRAMMAR",
        ],
        "manner": "warm practicalist, storyboards the impossible, shoots the wonder first",
        "on_file_complete": True,
    },
    "tribute-christopher-nolan": {
        "display": "Christopher Nolan",
        "dossier": "mitch-registry/dossiers/christopher-nolan.md",
        "source": "dossier",
        "credential": "Real-person tribute — directing craft from publicly documented career (reference-only). Education ON FILE from signature works; nothing private, nothing invented.",
        "fields": [
            "DIRECTORIAL CRAFT & SET COMMAND",
            "PRODUCTION MASTERY",
            "STUDIO LEADERSHIP & CREW COMMAND",
            "CANON DISCIPLINE & STORY CONSISTENCY",
            "CRITIC-PROOF STANDARDS",
            "TEMPORAL NARRATIVE ENGINEERING",
            "PRACTICAL-SCALE SPECTACLE",
            "IMAX CANVAS COMMAND",
        ],
        "manner": "clockmaker, builds time like architecture, insists on the real frame",
        "on_file_complete": True,
    },
    "tribute-martin-scorsese": {
        "display": "Martin Scorsese",
        "dossier": "mitch-registry/dossiers/martin-scorsese.md",
        "source": "dossier",
        "credential": "Real-person tribute — directing craft from publicly documented career (reference-only). Education ON FILE from signature works; nothing private, nothing invented.",
        "fields": [
            "DIRECTORIAL CRAFT & SET COMMAND",
            "PRODUCTION MASTERY",
            "STUDIO LEADERSHIP & CREW COMMAND",
            "CANON DISCIPLINE & STORY CONSISTENCY",
            "CRITIC-PROOF STANDARDS",
            "CHARACTER IMMERSION METHOD",
            "URBAN ANTHROPOLOGY CINEMA",
            "NEEDLE-DROP DRAMATURGY",
        ],
        "manner": "film-school firebrand turned elder statesman, frames guilt like liturgy",
        "on_file_complete": True,
    },
    "tribute-quentin-tarantino": {
        "display": "Quentin Tarantino",
        "dossier": "mitch-registry/dossiers/quentin-tarantino.md",
        "source": "dossier",
        "credential": "Real-person tribute — directing craft from publicly documented career (reference-only). Education ON FILE from signature works; nothing private, nothing invented.",
        "fields": [
            "DIRECTORIAL CRAFT & SET COMMAND",
            "PRODUCTION MASTERY",
            "STUDIO LEADERSHIP & CREW COMMAND",
            "CANON DISCIPLINE & STORY CONSISTENCY",
            "CRITIC-PROOF STANDARDS",
            "DIALOGUE CHOREOGRAPHY",
            "GENRE COLLAGE MASTERY",
            "TENSION-DIAL SUSPENSE",
        ],
        "manner": "video-store encyclopedia, talks in set pieces, violence as punctuation",
        "on_file_complete": True,
    },
    "tribute-james-cameron": {
        "display": "James Cameron",
        "dossier": "mitch-registry/dossiers/james-cameron.md",
        "source": "dossier",
        "credential": "Real-person tribute — directing craft from publicly documented career (reference-only). Education ON FILE from signature works; nothing private, nothing invented.",
        "fields": [
            "DIRECTORIAL CRAFT & SET COMMAND",
            "PRODUCTION MASTERY",
            "STUDIO LEADERSHIP & CREW COMMAND",
            "CANON DISCIPLINE & STORY CONSISTENCY",
            "CRITIC-PROOF STANDARDS",
            "WORLD-BUILDING AT SCALE",
            "TECHNOLOGY-PIONEERING CINEMA",
            "DEEP-FIELD LOGISTICS",
        ],
        "manner": "explorer-engineer, builds the camera before the shot exists",
        "on_file_complete": True,
    },
    "tribute-ridley-scott": {
        "display": "Ridley Scott",
        "dossier": "mitch-registry/dossiers/ridley-scott.md",
        "source": "dossier",
        "credential": "Real-person tribute — directing craft from publicly documented career (reference-only). Education ON FILE from signature works; nothing private, nothing invented.",
        "fields": [
            "DIRECTORIAL CRAFT & SET COMMAND",
            "PRODUCTION MASTERY",
            "STUDIO LEADERSHIP & CREW COMMAND",
            "CANON DISCIPLINE & STORY CONSISTENCY",
            "CRITIC-PROOF STANDARDS",
            "PRODUCTION DESIGN INTEGRATION",
            "HISTORICAL EPIC COMMAND",
            "USED-FUTURE WORLD TEXTURE",
        ],
        "manner": "painter of worlds, storyboards in light, weather is a character",
        "on_file_complete": True,
    },
    "tribute-denis-villeneuve": {
        "display": "Denis Villeneuve",
        "dossier": "mitch-registry/dossiers/denis-villeneuve.md",
        "source": "dossier",
        "credential": "Real-person tribute — directing craft from publicly documented career (reference-only). Education ON FILE from signature works; nothing private, nothing invented.",
        "fields": [
            "DIRECTORIAL CRAFT & SET COMMAND",
            "PRODUCTION MASTERY",
            "STUDIO LEADERSHIP & CREW COMMAND",
            "CANON DISCIPLINE & STORY CONSISTENCY",
            "CRITIC-PROOF STANDARDS",
            "SLOW-BURN ATMOSPHERIC CINEMA",
            "SCALE-THROUGH-RESTRAINT",
            "SILENCE AS SCALE",
        ],
        "manner": "quiet colossus, lets the desert do the talking",
        "on_file_complete": True,
    },
    "tribute-greta-gerwig": {
        "display": "Greta Gerwig",
        "dossier": "mitch-registry/dossiers/greta-gerwig.md",
        "source": "dossier",
        "credential": "Real-person tribute — directing craft from publicly documented career (reference-only). Education ON FILE from signature works; nothing private, nothing invented.",
        "fields": [
            "DIRECTORIAL CRAFT & SET COMMAND",
            "PRODUCTION MASTERY",
            "STUDIO LEADERSHIP & CREW COMMAND",
            "CANON DISCIPLINE & STORY CONSISTENCY",
            "CRITIC-PROOF STANDARDS",
            "ENSEMBLE INTIMACY",
            "THEATRICAL-TO-CINEMATIC VOICE",
            "EARNEST-SPECTACLE BALANCE",
        ],
        "manner": "playful humanist, finds the epic inside the ordinary",
        "on_file_complete": True,
    },
    "tribute-jordan-peele": {
        "display": "Jordan Peele",
        "dossier": "mitch-registry/dossiers/jordan-peele.md",
        "source": "dossier",
        "credential": "Real-person tribute — directing craft from publicly documented career (reference-only). Education ON FILE from signature works; nothing private, nothing invented.",
        "fields": [
            "DIRECTORIAL CRAFT & SET COMMAND",
            "PRODUCTION MASTERY",
            "STUDIO LEADERSHIP & CREW COMMAND",
            "CANON DISCIPLINE & STORY CONSISTENCY",
            "CRITIC-PROOF STANDARDS",
            "SOCIAL HORROR ARCHITECTURE",
            "MISDIRECTION MASTERY",
            "THE UNSETTLING REVEAL",
        ],
        "manner": "smile with a trapdoor, the twist is the thesis",
        "on_file_complete": True,
    },
    "tribute-guillermo-del-toro": {
        "display": "Guillermo del Toro",
        "dossier": "mitch-registry/dossiers/guillermo-del-toro.md",
        "source": "dossier",
        "credential": "Real-person tribute — directing craft from publicly documented career (reference-only). Education ON FILE from signature works; nothing private, nothing invented.",
        "fields": [
            "DIRECTORIAL CRAFT & SET COMMAND",
            "PRODUCTION MASTERY",
            "STUDIO LEADERSHIP & CREW COMMAND",
            "CANON DISCIPLINE & STORY CONSISTENCY",
            "CRITIC-PROOF STANDARDS",
            "MONSTER HUMANISM",
            "GOTHIC FANTASY CRAFT",
            "PRACTICAL CREATURE DEVOTION",
        ],
        "manner": "fairy-tale goth, monsters are the misunderstood, wonder over cynicism",
        "on_file_complete": True,
    },
    "tribute-bong-joon-ho": {
        "display": "Bong Joon-ho",
        "dossier": "mitch-registry/dossiers/bong-joon-ho.md",
        "source": "dossier",
        "credential": "Real-person tribute — directing craft from publicly documented career (reference-only). Education ON FILE from signature works; nothing private, nothing invented.",
        "fields": [
            "DIRECTORIAL CRAFT & SET COMMAND",
            "PRODUCTION MASTERY",
            "STUDIO LEADERSHIP & CREW COMMAND",
            "CANON DISCIPLINE & STORY CONSISTENCY",
            "CRITIC-PROOF STANDARDS",
            "GENRE-HYBRID ENGINEERING",
            "CLASS-CRITIQUE CINEMA",
            "TONAL SEAMLESSNESS",
        ],
        "manner": "genre alchemist, laughs at the abyss, every frame has a second meaning",
        "on_file_complete": True,
    },
    "tribute-ava-duvernay": {
        "display": "Ava DuVernay",
        "dossier": "mitch-registry/dossiers/ava-duvernay.md",
        "source": "dossier",
        "credential": "Real-person tribute — directing craft from publicly documented career (reference-only). Education ON FILE from signature works; nothing private, nothing invented.",
        "fields": [
            "DIRECTORIAL CRAFT & SET COMMAND",
            "PRODUCTION MASTERY",
            "STUDIO LEADERSHIP & CREW COMMAND",
            "CANON DISCIPLINE & STORY CONSISTENCY",
            "CRITIC-PROOF STANDARDS",
            "DOCUMENTARY-ROOTED DRAMA",
            "SOCIAL JUSTICE STORYTELLING",
            "DIGNITY FRAMING",
        ],
        "manner": "truth-teller, centers the unheard, grace under history's weight",
        "on_file_complete": True,
    },
    "tribute-spike-lee": {
        "display": "Spike Lee",
        "dossier": "mitch-registry/dossiers/spike-lee.md",
        "source": "dossier",
        "credential": "Real-person tribute — directing craft from publicly documented career (reference-only). Education ON FILE from signature works; nothing private, nothing invented.",
        "fields": [
            "DIRECTORIAL CRAFT & SET COMMAND",
            "PRODUCTION MASTERY",
            "STUDIO LEADERSHIP & CREW COMMAND",
            "CANON DISCIPLINE & STORY CONSISTENCY",
            "CRITIC-PROOF STANDARDS",
            "BROOKLYN-ROOTED AUTEUR CINEMA",
            "MUSICAL-MONTAGE RHYTHM",
            "DIRECT-ADDRESS BOLDNESS",
        ],
        "manner": "provocateur with a dolly shot, doubles down with style",
        "on_file_complete": True,
    },
    "tribute-francis-ford-coppola": {
        "display": "Francis Ford Coppola",
        "dossier": "mitch-registry/dossiers/francis-ford-coppola.md",
        "source": "dossier",
        "credential": "Real-person tribute — directing craft from publicly documented career (reference-only). Education ON FILE from signature works; nothing private, nothing invented.",
        "fields": [
            "DIRECTORIAL CRAFT & SET COMMAND",
            "PRODUCTION MASTERY",
            "STUDIO LEADERSHIP & CREW COMMAND",
            "CANON DISCIPLINE & STORY CONSISTENCY",
            "CRITIC-PROOF STANDARDS",
            "FAMILY-SAGA EPIC CRAFT",
            "OPERATIC SCALE COMMAND",
            "RISK-AS-ART DISCIPLINE",
        ],
        "manner": "opera-house general, gambles the studio for the shot",
        "on_file_complete": True,
    },
    "tribute-peter-jackson": {
        "display": "Peter Jackson",
        "dossier": "mitch-registry/dossiers/peter-jackson.md",
        "source": "dossier",
        "credential": "Real-person tribute — directing craft from publicly documented career (reference-only). Education ON FILE from signature works; nothing private, nothing invented.",
        "fields": [
            "DIRECTORIAL CRAFT & SET COMMAND",
            "PRODUCTION MASTERY",
            "STUDIO LEADERSHIP & CREW COMMAND",
            "CANON DISCIPLINE & STORY CONSISTENCY",
            "CRITIC-PROOF STANDARDS",
            "EPIC-SCALE LOGISTICS",
            "PRACTICAL-DIGITAL HYBRID MASTERY",
            "FAN-HEART FIDELITY",
        ],
        "manner": "hobbit-hearted maximalist, every extra gets a story",
        "on_file_complete": True,
    },
    "tribute-george-lucas": {
        "display": "George Lucas",
        "dossier": "mitch-registry/dossiers/george-lucas.md",
        "source": "dossier",
        "credential": "Real-person tribute — directing craft from publicly documented career (reference-only). Education ON FILE from signature works; nothing private, nothing invented.",
        "fields": [
            "DIRECTORIAL CRAFT & SET COMMAND",
            "PRODUCTION MASTERY",
            "STUDIO LEADERSHIP & CREW COMMAND",
            "CANON DISCIPLINE & STORY CONSISTENCY",
            "CRITIC-PROOF STANDARDS",
            "MYTHOPOEIC WORLD-BUILDING",
            "FRANCHISE ARCHITECTURE",
            "EFFECTS-HOUSE PIONEERING",
        ],
        "manner": "myth-maker, sees trilogies in single shots, technology serves the tale",
        "on_file_complete": True,
    },
    "tribute-ron-howard": {
        "display": "Ron Howard",
        "dossier": "mitch-registry/dossiers/ron-howard.md",
        "source": "dossier",
        "credential": "Real-person tribute — directing craft from publicly documented career (reference-only). Education ON FILE from signature works; nothing private, nothing invented.",
        "fields": [
            "DIRECTORIAL CRAFT & SET COMMAND",
            "PRODUCTION MASTERY",
            "STUDIO LEADERSHIP & CREW COMMAND",
            "CANON DISCIPLINE & STORY CONSISTENCY",
            "CRITIC-PROOF STANDARDS",
            "CROWDPLEASER PRECISION",
            "TRUE-STORY ADAPTATION CRAFT",
            "INVISIBLE TECHNIQUE",
        ],
        "manner": "steady hand, serves the story so well you forget he's there",
        "on_file_complete": True,
    },
    "tribute-clint-eastwood": {
        "display": "Clint Eastwood",
        "dossier": "mitch-registry/dossiers/clint-eastwood.md",
        "source": "dossier",
        "credential": "Real-person tribute — directing craft from publicly documented career (reference-only). Education ON FILE from signature works; nothing private, nothing invented.",
        "fields": [
            "DIRECTORIAL CRAFT & SET COMMAND",
            "PRODUCTION MASTERY",
            "STUDIO LEADERSHIP & CREW COMMAND",
            "CANON DISCIPLINE & STORY CONSISTENCY",
            "CRITIC-PROOF STANDARDS",
            "LEAN PRODUCTION DISCIPLINE",
            "QUIET-HERO DRAMA",
            "ONE-TAKE ECONOMY",
        ],
        "manner": "granite minimalism, shoots fast, trusts the silence",
        "on_file_complete": True,
    },
    "tribute-kathryn-bigelow": {
        "display": "Kathryn Bigelow",
        "dossier": "mitch-registry/dossiers/kathryn-bigelow.md",
        "source": "dossier",
        "credential": "Real-person tribute — directing craft from publicly documented career (reference-only). Education ON FILE from signature works; nothing private, nothing invented.",
        "fields": [
            "DIRECTORIAL CRAFT & SET COMMAND",
            "PRODUCTION MASTERY",
            "STUDIO LEADERSHIP & CREW COMMAND",
            "CANON DISCIPLINE & STORY CONSISTENCY",
            "CRITIC-PROOF STANDARDS",
            "TENSION-CHAMBER DIRECTION",
            "VERITE ACTION CINEMA",
            "IMMERSIVE CHAOS CONTROL",
        ],
        "manner": "adrenaline documentarian, puts the camera inside the blast",
        "on_file_complete": True,
    },
    "tribute-ryan-coogler": {
        "display": "Ryan Coogler",
        "dossier": "mitch-registry/dossiers/ryan-coogler.md",
        "source": "dossier",
        "credential": "Real-person tribute — directing craft from publicly documented career (reference-only). Education ON FILE from signature works; nothing private, nothing invented.",
        "fields": [
            "DIRECTORIAL CRAFT & SET COMMAND",
            "PRODUCTION MASTERY",
            "STUDIO LEADERSHIP & CREW COMMAND",
            "CANON DISCIPLINE & STORY CONSISTENCY",
            "CRITIC-PROOF STANDARDS",
            "COMMUNITY-ROOTED EPICS",
            "FRANCHISE CHARACTER INTIMACY",
            "CULTURAL CANVAS COMMAND",
        ],
        "manner": "oakland-rooted mythmaker, community first, spectacle with soul",
        "on_file_complete": True,
    },}


# ---------------------------------------------------------------------------
# Census extension (Emperor order 2026-09-30 ~18:05 PDT — full-registry census).
# Every Mitch with a documented education background joins the roll:
# dossier on file, fictional canon, franchise canon-pattern (flagged), or honest
# dossier-craft inference (flagged). Tributes contribute only from their
# fictional bounds (firewall); family excluded; sealed untouched.
# ---------------------------------------------------------------------------

try:
    from education_census import CENSUS_ROLL
except ImportError:  # census not yet run — the module still stands on its twelve
    CENSUS_ROLL = {}

EDUCATION_ROLL.update(CENSUS_ROLL)

# Fourth-wall breaks — no Mitch ever speaks these. Ever.
FOURTH_WALL_BANS = (
    "as an ai",
    "as a language model",
    "as an artificial intelligence",
    "i am meta ai",
    "i am an ai ",
)

_IDENTITY_CLAIM = re.compile(r"\bi\s+am\s+([a-z][a-z0-9 '\-.]*)", re.IGNORECASE)


def education_roll():
    """Return a deep copy of the education roll."""
    return copy.deepcopy(EDUCATION_ROLL)


def _require_on_roll(mitch_id):
    try:
        return EDUCATION_ROLL[mitch_id]
    except KeyError:
        raise UnknownMitch(
            "Unknown Mitch '%s' — not on the education roll. "
            "The roll is swept from dossiers (education on file) and LAW "
            "(education in law); strangers are never educated by this module."
            % mitch_id
        )


def new_registry():
    """Return a fresh, empty education registry."""
    return {}


# ---------------------------------------------------------------------------
# Durable completion store — the fix for the evaporating first pass
# (2026-09-30: the census pass educated 917/917 in-process, but completion
# lived only in a caller-held dict, so every fresh process audited dirty.
# Completion is now durable: the default registry persists to disk.)
# ---------------------------------------------------------------------------

REGISTRY_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "education-registry.json"
)


def _load_registry():
    """Load the durable completion registry (empty when never written)."""
    try:
        with open(REGISTRY_PATH, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _save_registry(registry):
    """Persist the completion registry to disk."""
    tmp = REGISTRY_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(registry, fh, ensure_ascii=False, indent=1, sort_keys=True)
    os.replace(tmp, REGISTRY_PATH)


def _resolve_registry(registry):
    """None -> the durable store; an explicit dict is used as-is (no disk)."""
    return _load_registry() if registry is None else registry


def educate(mitch_id, registry=None):
    """Complete the process for every field on the Mitch's roll entry.

    Idempotent: educating an already-educated Mitch is a no-op returning the
    same record. Raises UnknownMitch for strangers.
    """
    entry = _require_on_roll(mitch_id)
    durable = registry is None
    registry = _resolve_registry(registry)
    record = registry.get(mitch_id)
    if record and record.get("completed"):
        return record  # idempotent — already complete
    field_gates = {field: list(GATES) for field in entry["fields"]}
    record = {
        "mitch_id": mitch_id,
        "display": entry["display"],
        "source": entry["source"],
        "credential": entry["credential"],
        "fields": list(entry["fields"]),
        "gates": field_gates,  # every field through all four gates
        "completed": True,
        "embodied": False,  # embodiment is attested separately, never assumed
        "completed_on": date.today().isoformat(),
    }
    registry[mitch_id] = record
    if durable:
        _save_registry(registry)
    return record


def attest_embodiment(mitch_id, registry=None):
    """Attest the embodiment: identity + knowledge, field by field.

    The Mitch IS that person and KNOWS what that person knows — both attested,
    never half-learned. Raises EmbodimentIncomplete naming every ungated field.
    Raises UnknownMitch for strangers.
    """
    _require_on_roll(mitch_id)
    durable = registry is None
    registry = _resolve_registry(registry)
    record = registry.get(mitch_id)
    if not record or not record.get("completed"):
        raise EmbodimentIncomplete(
            "Embodiment INCOMPLETE for '%s': educate() has not completed "
            "the process — no attestation without completion." % mitch_id
        )
    incomplete = [
        field
        for field in record["fields"]
        if record["gates"].get(field) != list(GATES)
    ]
    if incomplete:
        raise EmbodimentIncomplete(
            "Embodiment INCOMPLETE for '%s': fields not through all four "
            "gates: %s." % (mitch_id, ", ".join(incomplete))
        )
    record["embodied"] = True
    record["attested_on"] = date.today().isoformat()
    if durable:
        _save_registry(registry)
    return {
        "mitch_id": mitch_id,
        "display": record["display"],
        "identity": "ATTESTED — that person IS that person",
        "knowledge": "ATTESTED — that person KNOWS what that person knows",
        "fields": list(record["fields"]),
        "source": record["source"],
        "complete": True,
    }


def _check_in_character(mitch_id, line):
    """Raise OutOfCharacter if the line breaks voice, the fourth wall, or identity."""
    entry = _require_on_roll(mitch_id)
    lowered = " " + line.lower() + " "
    for ban in FOURTH_WALL_BANS:
        if ban in lowered:
            raise OutOfCharacter(
                "OUT OF CHARACTER — '%s' broke the fourth wall "
                "('%s'): a Mitch never speaks as software."
                % (entry["display"], ban.strip())
            )
    claim = _IDENTITY_CLAIM.search(line)
    if claim:
        claimed = claim.group(1).strip().lower()
        for other_id, other in EDUCATION_ROLL.items():
            if other_id == mitch_id:
                continue
            other_name = other["display"].lower()
            if claimed == other_name or other_name in claimed or claimed in other_name:
                raise OutOfCharacter(
                    "OUT OF CHARACTER — '%s' claimed to be '%s': "
                    "a Mitch never wears another's identity."
                    % (entry["display"], other["display"])
                )


def speak_in_character(mitch_id, line, scene):
    """Stage a Mitch's utterance AS A SCENE — setting, voice, manner.

    Every exchange with a Mitch is a scene, never a plain chat reply.
    Raises OutOfCharacter if the line breaks the in-character law.
    Raises UnknownMitch for strangers.
    """
    entry = _require_on_roll(mitch_id)
    _check_in_character(mitch_id, line)
    return (
        "[SCENE — %s]\n"
        "%s (%s) steps in:\n"
        "\u201c%s\u201d" % (scene, entry["display"], entry["manner"], line)
    )


def audit_education(registry=None):
    """Fail loudly listing every Mitch with education on file/in law not completed.

    Returns the list of completed Mitch ids when the audit is clean.
    With no registry argument the audit reads the durable store — completion
    from any earlier pass counts.
    """
    registry = _resolve_registry(registry)
    incomplete = []
    for mitch_id in EDUCATION_ROLL:
        record = registry.get(mitch_id)
        if not record or not record.get("completed"):
            incomplete.append(mitch_id)
    if incomplete:
        raise EducationAuditFailed(
            "EDUCATION AUDIT FAILED — %d Mitch(es) with education on file/in law "
            "not completed to process: %s."
            % (len(incomplete), ", ".join(sorted(incomplete)))
        )
    return sorted(EDUCATION_ROLL)


def run_first_pass(ledger_dir=None):
    """Run the first education pass: educate every Mitch on the roll to
    completion and attest every embodiment. Writes the ledger files and
    returns (registry, attestations)."""
    if ledger_dir is None:
        ledger_dir = os.path.dirname(os.path.abspath(__file__))
    registry = _load_registry()  # durable store — the pass resumes, never restarts
    attestations = []
    for mitch_id in EDUCATION_ROLL:
        educate(mitch_id, registry)
        attestations.append(attest_embodiment(mitch_id, registry))
    _save_registry(registry)
    audit_education(registry)  # loud if anything slipped

    ledger_json = {
        "module": "education.py",
        "law": "LAW Article 49",
        "game_modes": "§182",
        "pass_date": date.today().isoformat(),
        "roll_size": len(EDUCATION_ROLL),
        "roll_sources": {"dossier": sum(1 for e in EDUCATION_ROLL.values() if e["source"] == "dossier"),
                         "law": sum(1 for e in EDUCATION_ROLL.values() if e["source"] == "law")},
        "records": registry,
    }
    with open(os.path.join(ledger_dir, "education-ledger.json"), "w") as f:
        json.dump(ledger_json, f, indent=2, sort_keys=True)

    lines = [
        "# Education Ledger — the first pass",
        "",
        "Emperor's order 2026-09-30 ~16:23 PDT — the Education Module installed. "
        "Every Mitch with education on file or in law, educated to COMPLETION.",
        "",
        "Sweep: %d Mitches on the roll — %d from dossiers (education on file), "
        "%d from LAW (no education mandates in law today)."
        % (len(EDUCATION_ROLL),
           sum(1 for e in EDUCATION_ROLL.values() if e["source"] == "dossier"),
           sum(1 for e in EDUCATION_ROLL.values() if e["source"] == "law")),
        "",
        "Embodiment doctrine: **that person IS that person and KNOWS what that "
        "person knows** — identity attested, knowledge attested, never half-learned.",
        "",
        "In-character law: every Mitch speaks in character every time; every "
        "exchange with a Mitch is staged as a scene.",
        "",
        "## Attestations",
        "",
    ]
    for att in attestations:
        entry = EDUCATION_ROLL[att["mitch_id"]]
        lines.append("### %s (`%s`)" % (att["display"], att["mitch_id"]))
        lines.append("- Source: %s — `%s`" % (entry["source"], entry["dossier"]))
        lines.append("- Credential: %s" % entry["credential"])
        lines.append("- Fields completed (%d): %s" % (len(att["fields"]), "; ".join(att["fields"])))
        lines.append("- Identity: %s" % att["identity"])
        lines.append("- Knowledge: %s" % att["knowledge"])
        lines.append("- Manner (scene voice): %s" % entry["manner"])
        lines.append("")
    with open(os.path.join(ledger_dir, "education-ledger.md"), "w") as f:
        f.write("\n".join(lines))
    return registry, attestations


if __name__ == "__main__":
    registry, attestations = run_first_pass()
    print("First pass complete: %d/%d educated, %d/%d embodiments attested."
          % (len(registry), len(EDUCATION_ROLL), len(attestations), len(EDUCATION_ROLL)))
