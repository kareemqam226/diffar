# diffar

A word-level diff for Arabic text that separates a spelling change from a real edit.

An Arabic word can be written several ways without changing meaning: alef as ا / أ / إ / آ / ٱ,
ta marbuta as ة or ه, alef maqsura as ى or ي, plus optional harakat and tatweel.
A plain diff reports every one of those as a change.

diffar diffs tokens after folding those variants, then puts each token pair in one of three buckets:

| bucket | meaning |
| --- | --- |
| `same` | identical in both versions |
| `variant` | same word, different spelling (flagged, never hidden) |
| `replace` / `insert` / `delete` | a real edit |

## Usage

```
python3 diffar.py old.txt new.txt [--show-variants]
```

Output:

```
9 tokens compared
same 6 | spelling-only 3 | real edits 0 (replace 0, insert 0, delete 0)
```

`variant` pairs are reported instead of dropped because the folding is lossy on purpose:
على (on) and علي (Ali) fold to the same key, and so do ة/ه pairs. The tool shows you the pair
and lets you decide; it does not decide for you.

## What I measured

Corpus: 18 Arabic Wikipedia articles (CC BY-SA). Each pair is the revision from 2024-06-01
against the current revision, truncated to the first 1,200 tokens. Rebuild with
`python3 fetch_corpus.py && python3 measure_diff.py`; every number below is written to
`results.json` by that script.

| measure | value |
| --- | --- |
| tokens compared across 18 pairs | 43,200 |
| changed token instances a plain word diff reports | 15,378 in 541 hunks |
| of those, real edits | 15,342 |
| of those, spelling-only pairs | 18 (0.23%) |
| distinct folded words in the current revisions | 77,322 |
| words written more than one way inside the same article | 3,755 (4.86%) |
| token instances using a minority spelling | 8,756 (3.25%) |

Timing, same text at four sizes: 300 tokens 2 ms, 600 tokens 5 ms, 1,200 tokens 30 ms,
2,400 tokens 127 ms. Each doubling costs about four times the time, so this is a paragraph
and page tool, not a whole-book tool.

## What the measurement changed

I built this expecting spelling variants to be most of the noise in an Arabic diff. On real
revision pairs they are 0.23% of the reported changes. The inconsistency is real but it sits in
the vocabulary, not in the edits: 4.9% of the words in these articles are spelled more than one
way somewhere in the same article, and 3.2% of all tokens use the minority spelling. Editors
mostly add and remove content, and they rarely respell a word they did not touch.

So the tool is useful for the case it was built for, but the case is rarer than I assumed. The
honest version of the claim is: it removes 0.2% of the noise on Wikipedia-style edits, and it
tells you when a spelling difference is a spelling difference.

## Limits

- Folding is lossy: على/علي and ة/ه pairs collapse. Variants are shown, not dropped, for that reason.
- Each revision is truncated to 1,200 tokens; the tool was not run on full articles.
- Pairing inside a changed block is a heuristic. A respelling inside a large rewrite can still be
  counted as a real edit.
- Time is quadratic in document length.

## Tests

```
python3 -m unittest -q test_diffar
```

17 tests: folding (alef forms, ta marbuta, alef maqsura, diacritics, tatweel, Latin case,
digits, the known lossy pair), tokenisation (punctuation, Arabic comma and question mark,
diacritics inside a word, whitespace), and diff classification (identical, variant, replace,
insert, delete, changed-token counting, report line).

Standard library only.
