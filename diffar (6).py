#!/usr/bin/env python3
"""diffar - a word-level diff for Arabic that separates spelling from real edits.

An Arabic word can be written several ways without changing meaning:
alef as ا / أ / إ / آ / ٱ, ta marbuta as ة or ه, alef maqsura as ى or ي,
plus optional harakat and tatweel. A character- or word-level diff reports
every one of those as an edit, so a reviewer reads a wall of changes to find
the two that matter.

diffar diffs tokens after folding those variants, then puts every token pair
back into one of three buckets:

    same      identical in both versions
    variant   same word, different spelling (flagged, not hidden)
    replace / insert / delete   a real edit

The folding is lossy on purpose and the tool says so: على and علي fold to the
same key, and so do ة/ه pairs like جهة and جهه. That is why variant pairs are
reported instead of dropped.

Usage:
    python3 diffar.py old.txt new.txt [--show-variants]

Standard library only.
"""
import difflib
import re
import sys

# Harakat, tanwin, shadda, sukun, dagger alef and tatweel.
DIACRITICS = "\u064b-\u065f\u0670\u0640"
ALEF_FORMS = {"\u0622": "\u0627", "\u0623": "\u0627", "\u0625": "\u0627", "\u0671": "\u0627"}
TEH_MARBUTA = "\u0629"
HEH = "\u0647"
ALEF_MAQSURA = "\u0649"
YEH = "\u064a"

_DIACRITIC_RE = re.compile("[" + DIACRITICS + "]")
# A token is a run of letters/digits (any script) or a single other character.
_TOKEN_RE = re.compile("[\\w\\u064b-\\u065f\\u0670\\u0640]+|[^\\w\\s]", re.UNICODE)


def fold(word):
    """Fold orthographic variants to one key. Lossy: see module docstring."""
    w = _DIACRITIC_RE.sub("", word)
    w = "".join(ALEF_FORMS.get(ch, ch) for ch in w)
    w = w.replace(TEH_MARBUTA, HEH).replace(ALEF_MAQSURA, YEH)
    return w.lower()


def tokenize(text):
    """Split text into word and punctuation tokens, dropping whitespace."""
    return _TOKEN_RE.findall(text)


def _pair_variants(left, right, na, nb, ops, real_tag):
    """Classify two runs token by token.

    Inside a changed block the tokens are re-aligned on their folded forms, so a
    respelling that sits in the middle of a rewrite is still recognised as a
    variant instead of being counted as a real edit.
    """
    if not left or not right:
        ops.extend(("delete", t, "") for t in left)
        ops.extend(("insert", "", t) for t in right)
        return
    sm = difflib.SequenceMatcher(None, na, nb, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                if left[i1 + k] == right[j1 + k]:
                    ops.append(("same", left[i1 + k], right[j1 + k]))
                else:
                    ops.append(("variant", left[i1 + k], right[j1 + k]))
            continue
        sub_left, sub_right = left[i1:i2], right[j1:j2]
        n = min(len(sub_left), len(sub_right))
        for k in range(n):
            if sub_left[k] == sub_right[k]:
                ops.append(("same", sub_left[k], sub_right[k]))
            elif na[i1 + k] == nb[j1 + k]:
                ops.append(("variant", sub_left[k], sub_right[k]))
            else:
                ops.append((real_tag, sub_left[k], sub_right[k]))
        for k in range(n, len(sub_left)):
            ops.append(("delete", sub_left[k], ""))
        for k in range(n, len(sub_right)):
            ops.append(("insert", "", sub_right[k]))


def diff(old_text, new_text):
    """Return a list of (kind, old_token, new_token) in document order."""
    a, b = tokenize(old_text), tokenize(new_text)
    na, nb = [fold(t) for t in a], [fold(t) for t in b]
    sm = difflib.SequenceMatcher(None, na, nb, autojunk=False)
    ops = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        left, right = a[i1:i2], b[j1:j2]
        if tag == "equal":
            _pair_variants(left, right, na[i1:i2], nb[j1:j2], ops, "replace")
        elif tag == "replace":
            _pair_variants(left, right, na[i1:i2], nb[j1:j2], ops, "replace")
        elif tag == "delete":
            ops.extend(("delete", t, "") for t in left)
        elif tag == "insert":
            ops.extend(("insert", "", t) for t in right)
    return ops


def summarize(ops):
    counts = {"same": 0, "variant": 0, "replace": 0, "insert": 0, "delete": 0}
    for kind, _old, _new in ops:
        counts[kind] += 1
    counts["real"] = counts["replace"] + counts["insert"] + counts["delete"]
    return counts


def changed_tokens(ops):
    """Token instances touched by a real edit, both sides counted."""
    return sum(2 if kind == "replace" else 1
               for kind, _o, _n in ops if kind in ("replace", "insert", "delete"))


def report(old_text, new_text, show_variants=False):
    ops = diff(old_text, new_text)
    c = summarize(ops)
    lines = ["%d tokens compared" % len(ops),
             "same %d | spelling-only %d | real edits %d (replace %d, insert %d, delete %d)"
             % (c["same"], c["variant"], c["real"], c["replace"], c["insert"], c["delete"])]
    if c["real"]:
        lines.append("")
        lines.append("real edits:")
        for kind, old, new in ops:
            if kind in ("replace", "insert", "delete"):
                lines.append("  %-7s %s -> %s" % (kind, old or "-", new or "-"))
    if show_variants and c["variant"]:
        lines.append("")
        lines.append("spelling-only:")
        for kind, old, new in ops:
            if kind == "variant":
                lines.append("  %-7s %s -> %s" % (kind, old, new))
    return "\n".join(lines), ops, c


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    show_variants = "--show-variants" in argv
    if len(args) != 2:
        print(__doc__.strip().split("Usage:")[1].strip())
        return 2
    with open(args[0], encoding="utf-8") as f:
        old = f.read()
    with open(args[1], encoding="utf-8") as f:
        new = f.read()
    text, _ops, counts = report(old, new, show_variants)
    print(text)
    return 0 if counts["real"] or counts["variant"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
