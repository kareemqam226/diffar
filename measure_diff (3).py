"""Measure the spelling-noise problem on real Arabic Wikipedia revision pairs.

Writes results.json. Every number in the README and in the post comes from here.

Definitions
  raw diff        difflib.SequenceMatcher over raw tokens, no folding
  raw changed     token instances inside non-equal blocks, both sides counted
  diffar real     token instances in replace/insert/delete blocks, both sides
  spelling-only   token pairs whose folded forms match but surfaces differ
"""
import difflib
import json
import os
import time

import diffar

TOKEN_CAP = 1200  # each revision is truncated to its first N tokens

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data", "revisions.json")
OUT = os.path.join(HERE, "results.json")


def truncate(text):
    toks = diffar.tokenize(text)[:TOKEN_CAP]
    return " ".join(toks)


def words(text):
    return [t for t in diffar.tokenize(text) if any(ch.isalpha() for ch in t)]


def raw_diff(old, new):
    a, b = diffar.tokenize(old), diffar.tokenize(new)
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    hunks = tokens = 0
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        hunks += 1
        tokens += (i2 - i1) + (j2 - j1)
    return {"tokens": len(a) + len(b), "hunks": hunks, "changed_tokens": tokens}


def spelling_spread(text):
    """How often a word is spelled more than one way inside the same article."""
    ws = words(text)
    counts = {}
    for w in ws:
        counts.setdefault(diffar.fold(w), {}).setdefault(w, 0)
        counts[diffar.fold(w)][w] += 1
    affected_keys = 0
    affected_tokens = 0
    minority_tokens = 0
    for key, forms in counts.items():
        if len(forms) > 1:
            affected_keys += 1
            total = sum(forms.values())
            affected_tokens += total
            minority_tokens += total - max(forms.values())
    return {"keys": len(counts), "keys_with_variants": affected_keys,
            "tokens": len(ws), "tokens_with_variants": affected_tokens,
            "minority_spelling_tokens": minority_tokens}


def main():
    with open(DATA, encoding="utf-8") as f:
        pairs = json.load(f)

    totals = {"pairs": 0, "raw_hunks": 0, "raw_changed": 0,
              "real": 0, "spelling_only": 0, "tokens": 0}
    spread = {"keys": 0, "keys_with_variants": 0, "tokens": 0,
              "tokens_with_variants": 0, "minority_spelling_tokens": 0}
    per_pair = []
    timings = {}

    for pair in pairs:
        old_text = truncate(pair["old"]["text"])
        new_text = truncate(pair["new"]["text"])
        raw = raw_diff(old_text, new_text)
        ops = diffar.diff(old_text, new_text)
        counts = diffar.summarize(ops)
        real = diffar.changed_tokens(ops)
        spelling = 2 * counts["variant"]

        per_pair.append({
            "title": pair["title"], "old_revid": pair["old"]["revid"],
            "new_revid": pair["new"]["revid"],
            "raw_changed_tokens": raw["changed_tokens"], "raw_hunks": raw["hunks"],
            "diffar_real_tokens": real, "diffar_spelling_only_pairs": counts["variant"],
        })
        totals["pairs"] += 1
        totals["raw_hunks"] += raw["hunks"]
        totals["raw_changed"] += raw["changed_tokens"]
        totals["real"] += real
        totals["spelling_only"] += spelling
        totals["tokens"] += raw["tokens"]

        s = spelling_spread(pair["new"]["text"])
        for k in spread:
            spread[k] += s[k]

    # Scaling: same text pair at 300, 600, 1200, 2400 tokens.
    base = words(max(pairs, key=lambda p: len(diffar.tokenize(p["new"]["text"])))["new"]["text"])
    for n in (300, 600, 1200, 2400):
        left = (base * (n // len(base) + 1))[:n]
        right = list(left)
        for i in range(0, n, 25):
            right[i] = "كلمة" + str(i)
        t0 = time.perf_counter()
        diffar.diff(" ".join(left), " ".join(right))
        timings["%d_tokens" % n] = round(time.perf_counter() - t0, 3)

    results = {
        "corpus": {"source": "Arabic Wikipedia, CC BY-SA",
                   "pair": "revision of 2024-06-01 vs current", "articles": totals["pairs"]},
        "revision_pairs": {
            "tokens_compared": totals["tokens"],
            "raw_diff_changed_tokens": totals["raw_changed"],
            "raw_diff_hunks": totals["raw_hunks"],
            "diffar_real_edit_tokens": totals["real"],
            "spelling_only_token_pairs": totals["spelling_only"] // 2,
            "spelling_share_of_raw_changes": round(totals["spelling_only"] / totals["raw_changed"], 4)
            if totals["raw_changed"] else None,
        },
        "spelling_spread_in_current_revisions": {
            "distinct_folded_words": spread["keys"],
            "words_with_more_than_one_spelling": spread["keys_with_variants"],
            "share_of_vocabulary": round(spread["keys_with_variants"] / spread["keys"], 4)
            if spread["keys"] else None,
            "token_instances": spread["tokens"],
            "token_instances_affected": spread["tokens_with_variants"],
            "share_of_tokens": round(spread["tokens_with_variants"] / spread["tokens"], 4)
            if spread["tokens"] else None,
            "token_instances_in_minority_spelling": spread["minority_spelling_tokens"],
            "share_of_tokens_in_minority_spelling":
                round(spread["minority_spelling_tokens"] / spread["tokens"], 4)
                if spread["tokens"] else None,
        },
        "timing": timings,
        "token_cap_per_revision": TOKEN_CAP,
        "per_pair": per_pair,
        "tests": "17 tests: python3 -m unittest -q test_diffar",
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: v for k, v in results.items() if k != "per_pair"},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
