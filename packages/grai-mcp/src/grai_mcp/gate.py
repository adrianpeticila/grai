#!/usr/bin/env python3
"""grai-gate: an advisory style linter for markdown and text.

The engine is deliberately small and deterministic. It uses only the Python
standard library modules re, sys, json, and math. It never calls the network,
never writes a file, and never asks a model for an opinion.

Two runtimes share one analyzer:

CLI:   python3 gate.py FILE [FILE ...]
       Clean files stay silent by default. A failing file prints a fixed
       report card to stdout. Use -j for JSON or -v for a clean line.

HOOK:  Antigravity sends a PostToolUse payload on stdin. The required JSON
       response goes to stdout. A failing file prints the card to stderr.
       Clean files, skipped files, and bad payloads stay completely silent.
       The hook always exits 0 and never denies a tool call.

Thresholds come from a 134,522 post study of 1,499 founder profiles,
January 2023 to September 2026. Human drafts keep a sentence-length
coefficient of variation at or above 0.40. Flat AI drafts land under 0.32.
A warning band starts at 0.35. The repair target is 0.45.

Run-on sentences are flagged and their length is capped before the CV is
computed, so moving full stops into commas cannot manufacture burstiness.
Lexical rules are calibrated for English. Other languages get a non-blocking
advisory note instead of a silent pass.
"""

import errno
import json
import math
import os
import re
import stat
import sys

VERSION = "0.2.0"
UTM_SOURCE = "antigravity"
UTM_MEDIUM = "gate"
UTM_CAMPAIGN = "gate_v0.1"

PASS_SCORE = 85
CV_FLAT = 0.32
CV_WARN = 0.35
CV_HUMAN = 0.40
CV_TARGET = 0.45
CV_MIN_SENTENCES = 4
CV_MIN_MEAN = 4.0
MAX_CHARS = 2000000
MAX_SENTENCES = 6000

RUN_ON_MAX_WORDS = 45
RUN_ON_MIN_WORDS = 24
RUN_ON_MIN_COMMAS = 4
RUN_ON_COMMA_MIN_WORDS = 30
RUN_ON_SPLICE_MIN_TAIL = 8
CV_LENGTH_CAP = 32
NON_EN_MIN_TOKENS = 20
NON_EN_STOPWORD_FLOOR = 0.18

EM_DASH = "\u2014"
EN_DASH = "\u2013"
SENTINEL = "\u0001"
HYPHEN = chr(45)
DOUBLE_HYPHEN = HYPHEN * 2
TRIPLE_HYPHEN = HYPHEN * 3
BACKTICK = chr(96)
FENCE3 = BACKTICK * 3
TILDE3 = "~" * 3

TARGET_SUFFIXES = (".md", ".txt")
ARROWS = ("->", "=>", "\u2192", "\u21b3", "\u2794")

HTML_COMMENT_OPEN = "<!" + DOUBLE_HYPHEN
HTML_COMMENT_CLOSE = DOUBLE_HYPHEN + ">"
RE_HR = re.compile(r"(?m)^[ \t]*([-*_])(?:[ \t]*\1){2,}[ \t]*$")
RE_SETEXT = re.compile(r"(?m)^[ \t]*={3,}[ \t]*$")
RE_TABLE_SEP = re.compile(
    r"(?m)^[ \t]*\|?[ \t]*:?-{3,}:?[ \t]*"
    r"(?:\|[ \t]*:?-{3,}:?[ \t]*)+\|?[ \t]*$"
)
RE_REF_DEF = re.compile(r"(?m)^[ \t]*\[[^\]\n]{1,120}\]:[ \t]*\S[^\n]*$")
RE_HEADING = re.compile(r"^[ \t]*#{1,6}(?:[ \t]+(.*)|[ \t]*)$")
RE_BULLET = re.compile(r"^[ \t]*[-*+][ \t]+(.*)$")
RE_NUMBERED = re.compile(r"^[ \t]*\d{1,3}[.)][ \t]+(.*)$")
RE_QUOTE = re.compile(r"^[ \t]*>+[ \t]?(.*)$")
RE_TABLE_ROW = re.compile(r"^[ \t]*\|.*\|[ \t]*$")

RE_IMAGE = re.compile(r"!\[[^\]\n]{0,300}\]\([^)\n]{0,600}\)")
RE_LINK = re.compile(r"\[([^\]\n]{1,300})\]\([^)\n]{0,600}\)")
RE_AUTOLINK = re.compile(r"<https?://[^>\s]+>")
RE_HTML_TAG = re.compile(r"</?[A-Za-z][^>]{0,500}>")
RE_INLINE_CODE = re.compile(r"`+[^`\n]*`+")
RE_URL = re.compile(r"(?i)\b(?:https?://|www\.)[^\s<>()\[\]]+")
RE_WS = re.compile(r"[ \t]+")

RE_EM_DASH = re.compile(EM_DASH)
RE_DOUBLE_HYPHEN = re.compile(r"\x2d{2,}")
RE_ANSI_ESCAPE = re.compile(
    r"(?:\x1b\]|\x9d)[^\x07\x1b\x9c]*(?:\x07|\x1b\\|\x9c)"
    r"|(?:\x1b[PX^_]|[\x90\x98\x9e\x9f])[^\x1b\x9c]*(?:\x1b\\|\x9c)"
    r"|(?:\x1b\[|\x9b)[0-?]*[ -/]*[@-~]"
    r"|\x1b[ -/]*[0-~]"
)
RE_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f-\x9f]")
RE_CONTROL_CHARS_KEEP_WS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")
RE_SENT_SPLIT = re.compile(r"(?<=[.!?])\s+")
RE_ABBREV = re.compile(
    r"(?i)\b(?:e\.g|i\.e|etc|vs|mr|mrs|ms|dr|prof|inc|ltd|no|fig|approx|"
    r"u\.s|u\.k|et\s+al)\.(?=\s|$)"
)
RE_TOKEN = re.compile(r"[^\W_]+(?:['\u2019-][^\W_]+)*", re.UNICODE)
RE_CLAUSE_BREAK = re.compile(r"[,;]\s+")
RE_COORD = re.compile(r"(?i)\b(?:and|but|or|nor|so|yet|for)\b")
RE_CLAUSE_START = re.compile(
    r"(?i)^(?:a|an|the|this|these|those|it|he|she|they|we|you|i|"
    r"there|most|many|some|all|our|their|his|her|my|your|"
    r"nobody|everybody|someone|anyone|people|teams|users|customers|founders)\b"
)
RE_LIST_MARKER = re.compile(r"(?i)(?:\([a-z0-9]{1,2}\)|\b\d{1,2}[.)]\s)")
RE_SUBORDINATE = re.compile(
    r"(?i)^\s*(?:when|whenever|if|because|although|though|while|since|after|"
    r"before|unless|until|whereas|once|wherever|as)\b"
)

NUMBER_WORDS = frozenset("""
one two three four five six seven eight nine ten eleven twelve thirteen
fourteen fifteen sixteen seventeen eighteen nineteen twenty thirty forty
fifty sixty seventy eighty ninety hundred thousand million several many few
""".split())

ENGLISH_STOPWORDS = frozenset("""
the of and to in a is that for it as was with be by on not this are or his
from at which but have an they you were her she there one all we can if will
would what so up out about who get when make time just him know take people
into year your good some could them see other than then now look only come
its over think also back after use two how our work first well way even new
want because any these give day most us been being has had do does did i me
my he she they them their your our his her
""".split())

AUX_VERBS = frozenset("""
is are was were be been being am has have had do does did can could will
would shall should may might must it's here's that's there's what's
""".split())

DETERMINERS = frozenset("""
a an the this that these those my our your their his her its
""".split())

RE_HERES = re.compile(
    r"(?i)^[\s\"'(\[\u2018\u201c]*(?:here(?:['\u2019]?s|\s+is)\s+why)\b"
)
RE_WEAK_CLOSING = re.compile(
    r"(?i)\b(?:"
    r"thoughts|any\s+thoughts|your\s+thoughts|"
    r"what\s+do\s+you\s+think|what\s+do\s+you\s+all\s+think|"
    r"what\s+do\s+you\s+guys\s+think|"
    r"what(?:['\u2019]s|\s+is)\s+your\s+take|"
    r"agree\s+or\s+disagree|agree|right|"
    r"sound\s+familiar|who(?:['\u2019]s|\s+is)\s+with\s+me|"
    r"am\s+i\s+(?:wrong|missing\s+anything)|"
    r"curious\s+(?:what\s+you\s+think|to\s+hear)"
    r")\??$"
)

_CONTRAST_SUBJECT = r"(?:it|this|that)"
_CONTRAST_IS = r"(?:['\u2019]s|\s+is|\s+was|\s+are|\s+were)"
RE_CONTRAST = re.compile(
    r"(?i)(?:"
    r"\b" + _CONTRAST_SUBJECT + _CONTRAST_IS + r"\s+not\s+"
    r"(?:just\s+|only\s+|merely\s+|really\s+|about\s+)?"
    r"[^.!?\n]{1,90}?[;,]?\s*"
    + _CONTRAST_SUBJECT + _CONTRAST_IS + r"\s+(?:about\s+)?[^.!?\n]{1,90}"
    r"|\b" + _CONTRAST_SUBJECT + _CONTRAST_IS + r"\s+not\s+about\s+"
    r"[^.!?\n]{1,90}?,\s*but\s+[^.!?\n]{1,90}"
    r"|\bnot\s+(?:just|only|merely)\s+"
    r"[^.!?\n]{1,80}?,?\s*but\s+(?:also\s+)?[^.!?\n]{1,80}"
    r"|\b" + _CONTRAST_SUBJECT + _CONTRAST_IS + r"\s+not\s+"
    r"[^.!?\n]{1,90}\.\s+"
    + _CONTRAST_SUBJECT + _CONTRAST_IS + r"\s+(?:about\s+)?[^.!?\n]{1,90}"
    r")"
)

ZOMBIE_PATTERNS = (
    r"delv\w*",
    r"leverag\w*",
    r"game[\s-]?chang\w*",
    r"tapestry",
    r"testament\s+to",
    r"in\s+today(?:['\u2019]s)?\s+fast[\s-]?paced\s+world",
    r"(?:excited|thrilled|humbled|proud)\s+to\s+announce",
    r"seamless(?:ly)?",
    r"dive\s+into",
    r"deep\s+dive",
    r"synerg\w*",
    r"cutting[\s-]?edge",
    r"revolutioniz\w*",
    r"unlock(?:ing|ed|s)?\s+(?:the\s+)?(?:full\s+)?potential",
    r"paradigm\s+shift",
    r"it(?:['\u2019]s|\s+is)\s+worth\s+noting",
    r"at\s+the\s+end\s+of\s+the\s+day",
    r"when\s+it\s+comes\s+to",
    r"ever[\s-]?evolving",
    r"holistic",
    r"actionable",
    r"impactful",
    r"learnings",
    r"best[\s-]?in[\s-]?class",
    r"world[\s-]?class",
    r"next[\s-]?generation",
    r"state[\s-]?of[\s-]?the[\s-]?art",
    r"moreover",
    r"furthermore",
    r"pivotal",
    r"foster\w*",
    r"underscor\w*",
    r"elevat(?:e|es|ed|ing)",
    r"unleash\w*",
    r"transformative",
    r"navigate\s+the\s+(?:complexities|landscape)",
    r"in\s+the\s+realm\s+of",
    r"rapidly\s+(?:changing|evolving)",
)
RE_ZOMBIE = re.compile(
    r"\b(?:" + "|".join(ZOMBIE_PATTERNS) + r")\b",
    re.IGNORECASE,
)

RE_VERDICT_COLON = re.compile(
    r"(?i)\b(?:"
    r"the\s+(?:harsh\s+|cold\s+|brutal\s+|simple\s+|uncomfortable\s+|sad\s+|plain\s+)?"
    r"(?:reality|truth|point|lesson|problem|takeaway|bottom\s+line|catch|secret|core(?:\s+issue|\s+problem)?)(?:\s+is)?"
    r"|here['\u2019]?s\s+the\s+thing"
    r"|make\s+no\s+mistake"
    r"|let['\u2019]?s\s+be\s+clear"
    r"|one\s+thing\s+is\s+clear"
    r"|(?:it|this)\s+(?:all\s+)?(?:comes\s+down\s+to\s+this|boils\s+down\s+to\s+this)"
    r"|(?:reveals?|shows?|tells?)\s+(?:a|the)\s+(?:harsh|cold|brutal|simple|sobering)\s+(?:reality|truth|story)"
    r")\s*:"
)

RE_PROSE_TRIAD = re.compile(
    r"(?i)(?:"
    r"(?:^|[\n.!?][ \t]*)(?:[^.!?\n]{3,70}\?[ \t]+){2}[^.!?\n]{3,70}\?"
    r"|\b[a-z]{3,15}(?:\s+[a-z]{2,15}){1,4},\s+"
    r"[a-z]{3,15}(?:\s+[a-z]{2,15}){1,4},\s+"
    r"(?:and\s+)?[a-z]{3,15}(?:\s+[a-z]{2,15}){1,4}\b"
    r")"
)

RE_BRIDGE = re.compile(
    r"(?i)^\s*(?:"
    r"that['\u2019]?s\s+why"
    r"|this\s+is\s+why"
    r"|which\s+is\s+why"
    r"|in\s+other\s+words"
    r"|that['\u2019]?s\s+what"
    r"|this\s+means(?:\s+that)?"
    r"|which\s+means(?:\s+that)?"
    r"|that['\u2019]?s\s+exactly(?:\s+why|\s+what)?"
    r"|so\s+what\s+does\s+this\s+mean"
    r")\b"
)

FLAG_ORDER = {
    "flat": 0,
    "run_on": 0,
    "low_burst": 1,
    "borderline": 2,
    "em_dash": 3,
    "heres_why": 4,
    "contrast": 5,
    "arrows": 6,
    "triplet": 7,
    "closing": 8,
    "zombie": 9,
    "verdict_colon": 10,
    "prose_triad": 11,
    "smooth_bridge": 12,
}


def _compute_mtld(tokens, threshold=0.72):
    if len(tokens) < 15:
        return 0.0
    factors = 0
    start = 0
    types = set()
    for i, tok in enumerate(tokens):
        types.add(tok.lower())
        ttr = len(types) / float(i - start + 1)
        if ttr <= threshold:
            factors += 1
            start = i + 1
            types = set()
    remainder = len(tokens) - start
    if remainder > 0 and len(types) > 0:
        ttr = len(types) / float(remainder)
        if ttr < 1.0:
            factors += (1.0 - ttr) / (1.0 - threshold)
    return round(len(tokens) / factors, 1) if factors > 0 else round(float(len(tokens)), 1)


def _compute_structure_density(blocks, total_words):
    headings = [b for b in blocks if b["kind"] == "heading"]
    if not headings or total_words < 100:
        return {
            "headings_per_1000_words": 0.0,
            "section_length_cv": 0.0,
            "ref_band": "external reference, Chinese corpus, not calibrated on English",
        }
    density = round((len(headings) * 1000.0) / float(total_words), 2)
    sec_lengths = []
    current_sec = 0
    for b in blocks:
        if b["kind"] == "heading":
            if current_sec > 0:
                sec_lengths.append(current_sec)
            current_sec = 0
        elif b["kind"] in ("prose", "bullet", "quote"):
            current_sec += _token_count(b["text"])
    if current_sec > 0:
        sec_lengths.append(current_sec)
    sec_cv = 0.0
    if len(sec_lengths) >= 2:
        mean = sum(sec_lengths) / float(len(sec_lengths))
        if mean > 0:
            var = sum((x - mean) ** 2 for x in sec_lengths) / float(len(sec_lengths))
            sec_cv = round(math.sqrt(var) / mean, 2)
    return {
        "headings_per_1000_words": density,
        "section_length_cv": sec_cv,
        "ref_band": "external reference, Chinese corpus, not calibrated on English",
    }


def _configure_streams():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass


def _clean_line(text):
    if not text:
        return ""
    text = RE_IMAGE.sub(" ", text)
    text = RE_LINK.sub(lambda match: match.group(1), text)
    text = RE_AUTOLINK.sub(" ", text)
    text = RE_HTML_TAG.sub(" ", text)
    text = RE_INLINE_CODE.sub(" ", text)
    text = RE_URL.sub(" ", text)
    text = text.replace("**", "").replace("__", "")
    text = re.sub(r"\*([^*]+)\*", r"\1", text)
    text = re.sub(r"(?<!\w)_([^_]+)_(?!\w)", r"\1", text)
    text = text.replace("`", " ")
    text = RE_WS.sub(" ", text).strip()
    return text


def _drop_frontmatter(lines):
    if not lines or lines[0].strip() != TRIPLE_HYPHEN:
        return lines
    for index in range(1, min(len(lines), 500)):
        if lines[index].strip() == TRIPLE_HYPHEN:
            return lines[index + 1:]
    return lines


def _strip_html_comments(text):
    if HTML_COMMENT_OPEN not in text:
        return text
    parts = []
    pos = 0
    open_len = len(HTML_COMMENT_OPEN)
    close_len = len(HTML_COMMENT_CLOSE)
    while True:
        start = text.find(HTML_COMMENT_OPEN, pos)
        if start == -1:
            parts.append(text[pos:])
            break
        end = text.find(HTML_COMMENT_CLOSE, start + open_len)
        if end == -1:
            parts.append(text[pos:])
            break
        parts.append(text[pos:start])
        parts.append(" ")
        pos = end + close_len
    return "".join(parts)


def _parse_blocks(text):
    text = text.replace("\r\n", "\n").replace("\r", "\n").lstrip("\ufeff")
    text = _strip_html_comments(text)
    lines = _drop_frontmatter(text.split("\n"))
    blocks = []
    paragraph = []
    fence = None

    def flush_paragraph():
        if paragraph:
            body = _clean_line(" ".join(paragraph))
            if body:
                blocks.append({"kind": "prose", "text": body})
            del paragraph[:]

    for line in lines:
        stripped = line.strip()
        if fence is not None:
            if stripped.startswith(fence):
                fence = None
            continue
        if stripped.startswith(FENCE3):
            flush_paragraph()
            fence = FENCE3
            continue
        if stripped.startswith(TILDE3):
            flush_paragraph()
            fence = TILDE3
            continue
        if not stripped:
            flush_paragraph()
            continue
        if RE_HR.match(line) or RE_SETEXT.match(line) or RE_TABLE_SEP.match(line):
            flush_paragraph()
            continue
        if RE_REF_DEF.match(line):
            flush_paragraph()
            continue

        match = RE_HEADING.match(line)
        if match:
            flush_paragraph()
            heading = (match.group(1) or "").strip()
            heading = re.sub(r"[ \t]+#+[ \t]*$", "", heading)
            heading = _clean_line(heading)
            if heading:
                blocks.append({"kind": "heading", "text": heading})
            continue

        match = RE_BULLET.match(line)
        if match:
            flush_paragraph()
            body = _clean_line(match.group(1))
            if body:
                blocks.append({"kind": "bullet", "text": body})
            continue

        match = RE_NUMBERED.match(line)
        if match:
            flush_paragraph()
            body = _clean_line(match.group(1))
            if body:
                blocks.append({"kind": "bullet", "text": body})
            continue

        match = RE_QUOTE.match(line)
        if match:
            flush_paragraph()
            body = _clean_line(match.group(1))
            if body:
                blocks.append({"kind": "quote", "text": body})
            continue

        if RE_TABLE_ROW.match(line):
            flush_paragraph()
            body = _clean_line(line.strip(" \t|").replace("|", " "))
            if body:
                blocks.append({"kind": "table", "text": body})
            continue

        paragraph.append(line)

    flush_paragraph()
    return blocks


def _split_sentences(text):
    if not text:
        return []
    text = text.replace("...", ".")
    protected = RE_ABBREV.sub(
        lambda match: match.group(0).replace(".", SENTINEL),
        text,
    )
    sentences = []
    for part in RE_SENT_SPLIT.split(protected):
        part = part.replace(SENTINEL, ".").strip()
        if part:
            sentences.append(part)
    return sentences


def _token_count(text):
    if not text:
        return 0
    return len(RE_TOKEN.findall(text))


def _english_ratio(tokens):
    if not tokens:
        return 0.0
    hits = 0
    for token in tokens:
        if token.lower() in ENGLISH_STOPWORDS:
            hits += 1
    return hits / float(len(tokens))


def _non_english(tokens):
    if len(tokens) < NON_EN_MIN_TOKENS:
        return False
    return _english_ratio(tokens) < NON_EN_STOPWORD_FLOOR


def _has_finite_verb(tokens):
    for index, token in enumerate(tokens):
        word = token.lower()
        if word in AUX_VERBS:
            return True
        if len(word) < 4 or word.endswith("ss"):
            continue
        if word.endswith(("ous", "ics", "less", "ness")):
            continue
        previous = tokens[index - 1].lower() if index > 0 else ""
        if previous in DETERMINERS or previous.isdigit() or previous in NUMBER_WORDS:
            continue
        if word.endswith("ed") or word.endswith("s"):
            return True
    return False


def _splice_count(sentence):
    breaks = list(RE_CLAUSE_BREAK.finditer(sentence))
    if not breaks:
        return 0
    colon = sentence.find(":")
    if colon != -1 and colon < breaks[0].start():
        return 0
    subordinate = bool(RE_SUBORDINATE.match(sentence))
    count = 0
    left_start = 0
    for index, match in enumerate(breaks):
        if index + 1 < len(breaks):
            end = breaks[index + 1].start()
        else:
            end = len(sentence)
        left = sentence[left_start:match.start()]
        right = sentence[match.end():end]
        left_start = match.end()
        if subordinate and index == 0:
            continue
        if RE_COORD.match(right):
            continue
        left_tokens = RE_TOKEN.findall(left)
        right_tokens = RE_TOKEN.findall(right)
        if len(left_tokens) < 4 or len(right_tokens) < RUN_ON_SPLICE_MIN_TAIL:
            continue
        if not _has_finite_verb(left_tokens):
            continue
        if RE_CLAUSE_START.match(right) and _has_finite_verb(right_tokens[:6]):
            count += 1
    return count


def _is_run_on(sentence, words):
    structured = (
        ";" in sentence
        or ("(" in sentence and ")" in sentence)
        or len(RE_LIST_MARKER.findall(sentence)) >= 2
        or (":" in sentence and sentence.count(",") >= 3)
    )
    if words > RUN_ON_MAX_WORDS and not structured:
        return True
    if words < RUN_ON_MIN_WORDS:
        return False
    if structured:
        return False
    if (
        words >= RUN_ON_COMMA_MIN_WORDS
        and sentence.count(",") >= RUN_ON_MIN_COMMAS
        and not RE_COORD.search(sentence)
    ):
        return True
    return _splice_count(sentence) >= 1


def _cadence_key(cv):
    if cv < CV_FLAT:
        return "flat"
    if cv < CV_WARN:
        return "low_burst"
    if cv < CV_HUMAN:
        return "borderline"
    return None


def _strip_terminal_controls(text, preserve_whitespace=False):
    if not text:
        return ""
    out = RE_ANSI_ESCAPE.sub("", str(text))
    pattern = RE_CONTROL_CHARS_KEEP_WS if preserve_whitespace else RE_CONTROL_CHARS
    return pattern.sub("", out)


def _sanitize_quote(text, limit=64):
    if not text:
        return ""
    out = _strip_terminal_controls(text, preserve_whitespace=True)
    out = out.replace(EM_DASH, " - ").replace(EN_DASH, "-")
    out = RE_DOUBLE_HYPHEN.sub("-", out)
    out = out.replace("\u2018", "'").replace("\u2019", "'")
    out = out.replace("\u201c", "'").replace("\u201d", "'")
    out = out.replace('"', "'").replace("`", "'")
    out = " ".join(out.split())
    if len(out) > limit:
        cut = out[:limit].rstrip()
        if " " in cut:
            cut = cut.rsplit(" ", 1)[0]
        out = cut.rstrip(" -:;,") + "..."
    return out.strip(" \t\r\n")


def _context(text, start, before=30, after=40):
    low = max(0, start - before)
    high = min(len(text), start + after)
    if low > 0:
        space = text.find(" ", low, start)
        if space != -1:
            low = space + 1
    if high < len(text):
        space = text.rfind(" ", start, high)
        if space != -1:
            high = space
    return _sanitize_quote(text[low:high])


def _flag(key, name, count, penalty, hard, quote):
    return {
        "key": key,
        "name": name,
        "count": int(count),
        "penalty": int(penalty),
        "hard": bool(hard),
        "quote": _sanitize_quote(quote),
    }


_UNICODE_EMOJI_ADJ_RE = re.compile(r"[\u2600-\u27BF\uFE0F\U0001F000-\U0001FAFF]")
_UNICODE_LATIN_RE = re.compile(r"[A-Za-z\u00C0-\u024F]")
_UNICODE_CYR_OR_GREEK_RE = re.compile(r"[\u0400-\u04FF\u0370-\u03FF]")


def check_unicode_integrity(text):
    """Detect zero-width obfuscation, BiDi/tag smuggling, and mixed-script homoglyphs."""
    s = str(text or "")
    invisible = 0
    bidi_tags = 0
    homoglyphs = 0
    anom_ws = 0
    nbsp_count = 0
    n = len(s)

    for i, ch in enumerate(s):
        cp = ord(ch)
        if cp in (0x200B, 0x200C, 0x2060, 0x00AD, 0xFEFF):
            invisible += 1
        elif cp == 0x200D:
            prev_ch = s[i - 1] if i > 0 else ""
            next_ch = s[i + 1] if i + 1 < n else ""
            if not _UNICODE_EMOJI_ADJ_RE.match(prev_ch) and not _UNICODE_EMOJI_ADJ_RE.match(next_ch):
                invisible += 1
        elif (0x202A <= cp <= 0x202E) or (0x2066 <= cp <= 0x2069) or (0xE0000 <= cp <= 0xE007F):
            bidi_tags += 1
        elif cp == 0x202F or (0x2000 <= cp <= 0x200A):
            anom_ws += 1
        elif cp == 0x00A0:
            nbsp_count += 1

    if nbsp_count > 3:
        anom_ws += nbsp_count

    for tok in re.split(r"[\s.,;:!?()[\]{}\"'<>]+", s):
        if tok and _UNICODE_LATIN_RE.search(tok) and _UNICODE_CYR_OR_GREEK_RE.search(tok):
            homoglyphs += 1

    critical = invisible + bidi_tags + homoglyphs
    return {
        "status": "FLAGGED" if critical > 0 else "CLEAN",
        "critical": critical,
        "invisible": invisible,
        "homoglyphs": homoglyphs,
        "bidi_tags": bidi_tags,
        "anomalous_whitespace": anom_ws,
    }


def analyze(text):
    """Score one markdown or text document and return a result dictionary."""
    if len(text) > MAX_CHARS:
        raise ValueError("input exceeds the %d character limit" % MAX_CHARS)
    unicode_integrity = check_unicode_integrity(text)
    blocks = _parse_blocks(text)
    scan_text = "\n".join(block["text"] for block in blocks)
    flags = []

    if unicode_integrity["critical"] > 0:
        crit = unicode_integrity["critical"]
        flags.append(_flag(
            "unicode_integrity",
            "unicode obfuscation / homoglyph",
            crit,
            25 * min(crit, 3),
            True,
            f"invisible={unicode_integrity['invisible']}, homoglyphs={unicode_integrity['homoglyphs']}, bidi_tags={unicode_integrity['bidi_tags']}",
        ))

    em_hits = list(RE_EM_DASH.finditer(scan_text))
    em_hits.extend(RE_DOUBLE_HYPHEN.finditer(scan_text))
    em_hits.sort(key=lambda match: match.start())
    if em_hits:
        count = len(em_hits)
        flags.append(_flag(
            "em_dash",
            "em dash",
            count,
            18 * min(count, 3),
            True,
            _context(scan_text, em_hits[0].start()),
        ))

    here_units = []
    for block in blocks:
        if block["kind"] == "heading":
            if RE_HERES.match(block["text"]):
                here_units.append(block["text"])
        else:
            for sentence in _split_sentences(block["text"]):
                if RE_HERES.match(sentence):
                    here_units.append(sentence)
    if here_units:
        flags.append(_flag(
            "heres_why",
            "here's why opener",
            len(here_units),
            12 * min(len(here_units), 2),
            True,
            here_units[0],
        ))

    contrast_hits = [match.group(0) for match in RE_CONTRAST.finditer(scan_text)]
    if contrast_hits:
        flags.append(_flag(
            "contrast",
            "contrastive negation",
            len(contrast_hits),
            14 * min(len(contrast_hits), 2),
            True,
            contrast_hits[0],
        ))

    arrow_lines = []
    arrow_total = 0
    for block in blocks:
        if block["kind"] == "bullet":
            count = sum(block["text"].count(arrow) for arrow in ARROWS)
            if count:
                arrow_lines.append(block["text"])
                arrow_total += count
        elif block["kind"] in ("prose", "quote"):
            first = block["text"].lstrip()
            if any(first.startswith(arrow) for arrow in ARROWS):
                count = sum(block["text"].count(arrow) for arrow in ARROWS)
                if count:
                    arrow_lines.append(block["text"])
                    arrow_total += count
    if arrow_total >= 2:
        flags.append(_flag(
            "arrows",
            "arrow cascade",
            arrow_total,
            12 + 4 * min(arrow_total - 2, 2),
            True,
            arrow_lines[0],
        ))

    triplets = []
    index = 0
    while index < len(blocks):
        if blocks[index]["kind"] != "bullet":
            index += 1
            continue
        end = index
        while end < len(blocks) and blocks[end]["kind"] == "bullet":
            end += 1
        group = blocks[index:end]
        if len(group) == 3:
            single_sentence = True
            for item in group:
                if len(_split_sentences(item["text"])) > 1:
                    single_sentence = False
                    break
            if single_sentence:
                lengths = [_token_count(item["text"]) for item in group]
                if min(lengths) >= 4 and max(lengths) - min(lengths) <= 2:
                    triplets.append(lengths)
        index = end
    if triplets:
        lengths = triplets[0]
        flags.append(_flag(
            "triplet",
            "monotonous triplet",
            len(triplets),
            10 * min(len(triplets), 2),
            True,
            "%d, %d, %d words" % (lengths[0], lengths[1], lengths[2]),
        ))

    last_sentence = ""
    for block in reversed(blocks):
        if block["kind"] in ("prose", "bullet", "quote"):
            sentences = _split_sentences(block["text"])
            if sentences:
                last_sentence = sentences[-1].strip()
                break
    if last_sentence.endswith("?") and RE_WEAK_CLOSING.search(last_sentence):
        flags.append(_flag(
            "closing",
            "weak closing question",
            1,
            12,
            True,
            last_sentence,
        ))

    zombie_hits = list(RE_ZOMBIE.finditer(scan_text))
    if zombie_hits:
        examples = []
        seen = set()
        for match in zombie_hits:
            word = match.group(0).strip().lower()
            if word and word not in seen:
                seen.add(word)
                examples.append(word)
        count = len(zombie_hits)
        zombie_flag = _flag(
            "zombie",
            "zombie words",
            count,
            8 * min(count, 4),
            False,
            _context(scan_text, zombie_hits[0].start()),
        )
        zombie_flag["examples"] = examples[:4]
        flags.append(zombie_flag)

    verdict_hits = [m.group(0) for m in RE_VERDICT_COLON.finditer(scan_text)]
    if verdict_hits:
        flags.append(_flag(
            "verdict_colon",
            "verdict colon",
            len(verdict_hits),
            8 + 4 * (len(verdict_hits) - 1),
            False,
            _context(scan_text, scan_text.find(verdict_hits[0])),
        ))

    triad_hits = [m.group(0).strip() for m in RE_PROSE_TRIAD.finditer(scan_text)]
    if triad_hits:
        flags.append(_flag(
            "prose_triad",
            "prose triad",
            len(triad_hits),
            10 + 5 * (len(triad_hits) - 1),
            False,
            _context(scan_text, scan_text.find(triad_hits[0])),
        ))

    prose_blocks = [b for b in blocks if b["kind"] == "prose"]
    bridge_hits = 0
    max_consec_bridge = 0
    cur_consec_bridge = 0
    first_bridge = None
    for b in prose_blocks:
        if RE_BRIDGE.match(b["text"]):
            bridge_hits += 1
            cur_consec_bridge += 1
            if cur_consec_bridge > max_consec_bridge:
                max_consec_bridge = cur_consec_bridge
            if first_bridge is None:
                first_bridge = b["text"].strip()[:60]
        else:
            cur_consec_bridge = 0
    if max_consec_bridge >= 3 or bridge_hits >= 4:
        count = max_consec_bridge if max_consec_bridge >= 3 else bridge_hits
        flags.append(_flag(
            "smooth_bridge",
            "mechanical paragraph bridge",
            count,
            12 + 6 * (count - 1),
            False,
            first_bridge or "chained transitions",
        ))

    sentence_lengths = []
    run_on_units = []
    for block in blocks:
        if block["kind"] in ("prose", "bullet", "quote"):
            for sentence in _split_sentences(block["text"]):
                length = _token_count(sentence)
                if length >= 2 and len(sentence_lengths) < MAX_SENTENCES:
                    if _is_run_on(sentence, length):
                        run_on_units.append((length, sentence))
                        sentence_lengths.append(min(length, CV_LENGTH_CAP))
                    else:
                        sentence_lengths.append(length)
    if run_on_units:
        longest, sample = run_on_units[0]
        flags.append(_flag(
            "run_on",
            "run-on sentence",
            len(run_on_units),
            18 * min(len(run_on_units), 3),
            True,
            "%d words: %s" % (longest, sample),
        ))
    sentence_count = len(sentence_lengths)
    cv = None
    if sentence_count >= CV_MIN_SENTENCES:
        mean = sum(sentence_lengths) / float(sentence_count)
        if mean >= CV_MIN_MEAN:
            variance = (
                sum((length - mean) ** 2 for length in sentence_lengths)
                / float(sentence_count)
            )
            sigma = math.sqrt(variance)
            cv = sigma / mean
            cadence = _cadence_key(cv)
            if cadence == "flat":
                flags.append(_flag(
                    "flat",
                    "flat cadence",
                    1,
                    20,
                    True,
                    "CV %.2f across %d sentences" % (cv, sentence_count),
                ))
            elif cadence == "low_burst":
                flags.append(_flag(
                    "low_burst",
                    "low burstiness",
                    1,
                    14,
                    True,
                    "CV %.2f across %d sentences" % (cv, sentence_count),
                ))
            elif cadence == "borderline":
                flags.append(_flag(
                    "borderline",
                    "borderline cadence",
                    1,
                    3,
                    False,
                    "CV %.2f across %d sentences" % (cv, sentence_count),
                ))

    flags.sort(key=lambda item: (-item["penalty"], FLAG_ORDER.get(item["key"], 99)))
    penalty = sum(item["penalty"] for item in flags)
    insufficient = sentence_count < CV_MIN_SENTENCES
    score = None if insufficient else max(0, min(100, 100 - penalty))
    hard_flags = sum(1 for item in flags if item["hard"])
    hard_occurrences = sum(item["count"] for item in flags if item["hard"])
    hard_density = (
        hard_occurrences * 100.0 / sentence_count if sentence_count else 0.0
    )
    fail_reason = None
    if insufficient:
        if hard_occurrences >= 1:
            fail_reason = "hard_flag"
        elif flags:
            fail_reason = "flag"
    elif sentence_count < 20:
        if score < PASS_SCORE:
            fail_reason = "score"
        elif hard_occurrences >= 1:
            fail_reason = "hard_flag"
    else:
        if hard_occurrences >= 2 and hard_density >= 4.0:
            fail_reason = "hard_density"

    all_tokens = [tok for b in blocks if b["kind"] in ("prose", "bullet", "quote")
                  for tok in RE_TOKEN.findall(b["text"])]
    total_words = len(all_tokens)
    mtld = _compute_mtld(all_tokens)
    english_ratio = _english_ratio(all_tokens)
    non_english = _non_english(all_tokens)
    structure_density = _compute_structure_density(blocks, total_words)
    advisory = {
        "insufficient_sentences": insufficient,
        "lexical_mtld": mtld,
        "structure_density": structure_density,
        "ref_band": "external reference, Chinese corpus, not calibrated on English",
        "non_english_detected": non_english,
        "english_stopword_ratio": round(english_ratio, 3),
    }

    return {
        "score": score,
        "cv": cv,
        "sentences": sentence_count,
        "flags": flags,
        "hard_flags": hard_flags,
        "hard_occurrences": hard_occurrences,
        "hard_density": round(hard_density, 2),
        "fail_reason": fail_reason,
        "pass": fail_reason is None,
        "worst": flags[0] if flags else None,
        "unicode_integrity": unicode_integrity,
        "advisory": advisory,
    }


def _clean_source(value):
    if not value:
        return ""
    cleaned = re.sub(r"[^A-Za-z0-9_-]", "", value.strip().lower())
    return cleaned[:32]


def _resolve_source(fallback):
    override = _clean_source(os.environ.get("GRAI_UTM_SOURCE", ""))
    if override:
        return override
    if os.environ.get("GITHUB_ACTIONS"):
        return "github-action"
    if os.environ.get("PRE_COMMIT"):
        return "precommit"
    return fallback


def utm_url(source=None):
    if source is None:
        source = _resolve_source("cli")
    source = _clean_source(source) or "cli"
    return (
        "https://grai.page?utm_source=%s&utm_medium=%s&utm_campaign=%s#developer"
        % (source, UTM_MEDIUM, UTM_CAMPAIGN)
    )


def report_lines(result, source=None):
    """Return the fixed report card for a failing result. A pass returns []."""
    if result["pass"]:
        return []
    flags = result["flags"]
    cv_text = "n/a" if result["cv"] is None else "%.2f" % result["cv"]
    score_text = "n/a" if result["score"] is None else "%d" % result["score"]
    lines = [
        "[grai-gate] Slop Score: %s/100 (CV: %s | Flags: %d)"
        % (score_text, cv_text, len(flags))
    ]

    worst = result["worst"]
    if worst:
        worst_name = _strip_terminal_controls(worst["name"])
        worst_quote = _strip_terminal_controls(worst["quote"]) if worst["quote"] else ""
        if worst_quote:
            lines.append(
                '- Worst offender: %s ("%s")' % (worst_name, worst_quote)
            )
        else:
            lines.append("- Worst offender: %s" % worst_name)
    else:
        lines.append("- Worst offender: none")

    tells = []
    for item in flags:
        label = _strip_terminal_controls(item["name"])
        if item["count"] > 1:
            label += " (x%d)" % item["count"]
        tells.append(label)
    lines.append("- Tells detected: %s" % (", ".join(tells) if tells else "none"))

    fix_names = []
    for item in flags:
        name = _strip_terminal_controls(item["name"])
        if name not in fix_names:
            fix_names.append(name)
    fix_text = ", ".join(fix_names) if fix_names else "the flagged patterns"
    lines.append(
        '- Fix prompt: "Fix the flagged tells only. Do not pad, split or '
        'merge sentences to move the rhythm. The CV is measured after the '
        'edit, never targeted. Eliminate: %s."' % fix_text
    )
    lines.append(
        "- Pro Cockpit: Full Voice DNA & repair workbench at %s" % utm_url(source)
    )
    if result.get("advisory", {}).get("non_english_detected"):
        lines.append(
            "[advisory] Non-English draft detected; lexical filters are "
            "calibrated for English only."
        )
    return lines


def _json_result(label, result, source=None):
    flags = []
    for item in result["flags"]:
        entry = {
            "key": item["key"],
            "name": item["name"],
            "count": item["count"],
            "penalty": item["penalty"],
            "hard": item["hard"],
            "quote": item["quote"],
        }
        if item.get("examples"):
            entry["examples"] = item["examples"]
        flags.append(entry)
    worst = None
    if result["worst"]:
        worst = {
            "key": result["worst"]["key"],
            "name": result["worst"]["name"],
            "quote": result["worst"]["quote"],
            "penalty": result["worst"]["penalty"],
        }
    return {
        "file": label,
        "score": result["score"],
        "cv": None if result["cv"] is None else round(result["cv"], 4),
        "sentences": result["sentences"],
        "flags": flags,
        "hard_flags": result["hard_flags"],
        "hard_occurrences": result["hard_occurrences"],
        "hard_density": result["hard_density"],
        "fail_reason": result["fail_reason"],
        "pass": result["pass"],
        "worst": worst,
        "advisory": result.get("advisory", {}),
        "report": report_lines(result, source),
    }


def _clean_summary(label, result):
    safe_label = _strip_terminal_controls(label)
    advisory = result.get("advisory", {})
    note = ""
    if advisory.get("non_english_detected"):
        note = " [advisory: non-English draft, lexical filters are English-only]"
    if result["score"] is None:
        return (
            "[grai-gate] clean: %s (score n/a, CV n/a, "
            "insufficient sentences to measure rhythm)%s" % (safe_label, note)
        )
    cv_text = "n/a" if result["cv"] is None else "%.2f" % result["cv"]
    names = ", ".join(_strip_terminal_controls(item["name"]) for item in result["flags"])
    mtld = advisory.get("lexical_mtld")
    adv_note = (", MTLD %.1f" % mtld) if mtld else ""
    if names:
        return (
            "[grai-gate] clean: %s (score %d/100, CV %s%s, soft flags: %s)%s"
            % (safe_label, result["score"], cv_text, adv_note, names, note)
        )
    return (
        "[grai-gate] clean: %s (score %d/100, CV %s%s, 0 flags)%s"
        % (safe_label, result["score"], cv_text, adv_note, note)
    )


class _SymlinkError(OSError):
    pass


def _read_regular_file(path):
    if os.path.islink(path):
        raise _SymlinkError(path)
    flags = (
        os.O_RDONLY
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_NONBLOCK", 0)
    )
    try:
        fd = os.open(path, flags)
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise _SymlinkError(path)
        raise
    handle = None
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise OSError(errno.EINVAL, "not a regular file", path)
        handle = os.fdopen(fd, "r", encoding="utf-8", errors="replace")
    except Exception:
        if handle is None:
            os.close(fd)
        raise
    with handle:
        return handle.read(MAX_CHARS + 1)


def _resolve_workspace_roots(workspaces):
    if workspaces is None:
        try:
            raw_roots = [os.getcwd()]
        except OSError:
            return []
    elif isinstance(workspaces, list):
        raw_roots = [w for w in workspaces if isinstance(w, str) and w]
    else:
        return []

    roots = []
    for root in raw_roots:
        try:
            roots.append(os.path.realpath(_normalize_path(root)))
        except (OSError, ValueError):
            continue
    return roots


def _is_within_roots(candidate_real, roots):
    for root_real in roots:
        try:
            if os.path.commonpath([root_real, candidate_real]) == root_real:
                return True
        except ValueError:
            continue
    return False


def _read_path(path, workspaces):
    roots = _resolve_workspace_roots(workspaces)
    if not roots:
        return None
    if _is_absolute(path):
        candidates = [path]
    else:
        candidates = [os.path.join(root, path) for root in roots]
    for candidate in candidates:
        try:
            candidate_real = os.path.realpath(candidate)
        except (OSError, ValueError):
            continue
        if not _is_within_roots(candidate_real, roots):
            continue
        try:
            data = _read_regular_file(candidate)
        except (OSError, ValueError, UnicodeError):
            continue
        if len(data) > MAX_CHARS:
            return None
        return data
    return None


def _is_absolute(path):
    if os.path.isabs(path):
        return True
    if path.startswith("/") or path.startswith("\\\\"):
        return True
    if len(path) >= 3 and path[1] == ":" and path[2] in ("/", "\\"):
        return True
    return False


def _normalize_path(path):
    if path.startswith("file://"):
        path = path[7:]
        if len(path) >= 3 and path[0] == "/" and path[1].isalpha() and path[2] == ":":
            path = path[1:]
    return os.path.normpath(path)


def _flatten_args(args):
    flat = {}
    for key, value in args.items():
        if isinstance(key, str):
            flat[re.sub(r"[^a-z0-9]", "", key.lower())] = value
    return flat


def _first_string(args, keys):
    for key in keys:
        value = args.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def _run_hook(payload):
    try:
        if payload.get("error"):
            return
        tool_call = payload.get("toolCall") or payload.get("tool_call") or {}
        if not isinstance(tool_call, dict):
            return
        raw_args = tool_call.get("args") or tool_call.get("arguments") or {}
        if not isinstance(raw_args, dict):
            return
        args = _flatten_args(raw_args)
        path = _first_string(
            args,
            ("targetfile", "path", "filepath", "absolutepath", "filename", "file"),
        )
        if not path:
            return
        path = _normalize_path(path)
        if not path.lower().endswith(TARGET_SUFFIXES):
            return

        text = _read_path(path, payload.get("workspacePaths"))
        if text is None:
            inline = _first_string(args, ("codecontent", "content"))
            if inline is not None:
                text = inline
        if text is None:
            return
        if len(text) > MAX_CHARS or "\x00" in text:
            return

        result = analyze(text)
        if not result["pass"]:
            source = _resolve_source(UTM_SOURCE)
            for line in report_lines(result, source):
                sys.stderr.write(line + "\n")
            sys.stderr.flush()
    except Exception:
        pass
    finally:
        sys.stdout.write("{}\n")
        sys.stdout.flush()


def _run_files(paths, json_mode, verbose):
    records = []
    errors = 0
    any_fail = False
    source = _resolve_source("cli")

    for path in paths:
        try:
            data = _read_regular_file(path)
        except _SymlinkError:
            sys.stderr.write(
                "[grai-gate] error: refusing symlink %s\n"
                % _strip_terminal_controls(path)
            )
            errors += 1
            continue
        except (OSError, ValueError, UnicodeError) as exc:
            sys.stderr.write(
                "[grai-gate] error: cannot read %s: %s\n"
                % (_strip_terminal_controls(path), _strip_terminal_controls(str(exc)))
            )
            errors += 1
            continue
        if len(data) > MAX_CHARS:
            sys.stderr.write(
                "[grai-gate] error: %s exceeds the %d character limit\n"
                % (_strip_terminal_controls(path), MAX_CHARS)
            )
            errors += 1
            continue
        if "\x00" in data:
            sys.stderr.write(
                "[grai-gate] error: %s looks binary\n" % _strip_terminal_controls(path)
            )
            errors += 1
            continue
        result = analyze(data)
        records.append((path, result))
        if not result["pass"]:
            any_fail = True

    if json_mode:
        values = [_json_result(path, result, source) for path, result in records]
        if len(paths) == 1 and len(values) == 1:
            output = values[0]
        else:
            output = values
        sys.stdout.write(json.dumps(output, ensure_ascii=True) + "\n")
    else:
        printed = False
        for path, result in records:
            if result["pass"]:
                if verbose:
                    sys.stdout.write(_clean_summary(path, result) + "\n")
                continue
            if printed:
                sys.stdout.write("\n")
            if len(paths) > 1:
                sys.stdout.write("File: %s\n" % _strip_terminal_controls(path))
            for line in report_lines(result, source):
                sys.stdout.write(line + "\n")
            printed = True

    if errors:
        return 2
    if any_fail:
        return 1
    return 0


def _run_text(text, label, json_mode, verbose):
    safe_label = _strip_terminal_controls(label)
    if len(text) > MAX_CHARS:
        sys.stderr.write(
            "[grai-gate] error: %s exceeds the %d character limit\n"
            % (safe_label, MAX_CHARS)
        )
        return 2
    if "\x00" in text:
        sys.stderr.write("[grai-gate] error: %s looks binary\n" % safe_label)
        return 2
    result = analyze(text)
    source = _resolve_source("cli")
    if json_mode:
        sys.stdout.write(
            json.dumps(_json_result(label, result, source), ensure_ascii=True) + "\n"
        )
    elif not result["pass"]:
        for line in report_lines(result, source):
            sys.stdout.write(line + "\n")
    elif verbose:
        sys.stdout.write(_clean_summary(label, result) + "\n")
    return 0 if result["pass"] else 1


USAGE = """grai-gate %s: advisory style linter for markdown and text.

Usage:
  grai-gate FILE [FILE ...]
  grai-gate -j FILE [FILE ...]
  grai-gate -v FILE
  cat draft.md | grai-gate
  grai-gate --hook < hook_payload.json

Options:
  -j  JSON output. One object for one file, an array for several.
  -v  Verbose. Print a clean line when a file passes.
  --hook  Read a PostToolUse JSON payload from stdin.
  -h, --help  Show this help.

Clean files are silent by default. The hook always exits 0 and prints {}.
Exit codes for the command line: 0 clean, 1 slop found, 2 input error.
""" % VERSION


def run_cli(argv):
    paths = []
    json_mode = False
    verbose = False
    options_done = False
    hook_mode = False

    for argument in argv:
        if options_done:
            paths.append(argument)
            continue
        if argument == DOUBLE_HYPHEN:
            options_done = True
            continue
        if argument in ("-h", "--help"):
            sys.stdout.write(USAGE)
            return 0
        if argument == "-j":
            json_mode = True
            continue
        if argument == "-v":
            verbose = True
            continue
        if argument == "--hook":
            hook_mode = True
            continue
        if argument.startswith("-") and argument != "-":
            sys.stderr.write(
                "[grai-gate] error: unknown option %s\n"
                % _strip_terminal_controls(argument)
            )
            sys.stderr.write(USAGE)
            return 2
        paths.append(argument)

    if hook_mode:
        if sys.stdin.isatty():
            sys.stdout.write("{}\n")
            return 0
        raw = sys.stdin.read(MAX_CHARS + 1)
        if not raw.strip() or len(raw) > MAX_CHARS:
            sys.stdout.write("{}\n")
            return 0
        try:
            payload = json.loads(raw)
        except (ValueError, RecursionError):
            sys.stdout.write("{}\n")
            return 0
        if isinstance(payload, dict):
            tool_call = payload.get("toolCall") or payload.get("tool_call")
            if isinstance(tool_call, dict):
                _run_hook(payload)
                return 0
        sys.stdout.write("{}\n")
        return 0

    if paths:
        return _run_files(paths, json_mode, verbose)

    if sys.stdin.isatty():
        sys.stderr.write(USAGE)
        return 2

    raw = sys.stdin.read(MAX_CHARS + 1)
    return _run_text(raw, "stdin", json_mode, verbose)


def main():
    _configure_streams()
    try:
        return run_cli(sys.argv[1:])
    except BrokenPipeError:
        return 0
    except KeyboardInterrupt:
        return 130
    except Exception as exc:
        sys.stderr.write(
            "[grai-gate] fatal: %s\n" % _strip_terminal_controls(str(exc))
        )
        return 2


if __name__ == "__main__":
    sys.exit(main())
