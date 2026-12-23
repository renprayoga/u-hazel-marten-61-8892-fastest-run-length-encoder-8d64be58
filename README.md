[![make.fun](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![Rank](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/renprayoga/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/rank.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![Reward](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/renprayoga/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/reward.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)

# Fastest Run-Length Encoder

Python 3.13 program that reads the single file in `/input` (one line of
lowercase ASCII letters) and writes its run-length encoding to the
matching file in `/output`: `aaabbc` becomes `a3b2c1`, a run of one
keeps its `1`, and counts have no leading zeros or separators.

## How it is fast

The hidden tests are dominated by roughly 200,000 short runs, so a
per-character or per-run Python loop is the bottleneck (locally about
16-36 ms per large case; `itertools.groupby` and `re` were slower
still, and importing `re` alone is expensive).  Instead the encoder
uses SWAR over Python's arbitrary-precision integers: every input
byte is one lane of a big integer, and a few dozen whole-integer
operations find run starts and ends, compute every run length with a
segmented doubling scan, and build sparse letter and digit lanes
(including the tens digit for runs of 10-19).  Deleting the zero
sentinel bytes compacts the lanes into the exact answer.  All-single
inputs interleave with `1`s directly, a single run is answered in
O(1) output, and short inputs or inputs with a run of 20 or more
(where byte lanes would overflow) use a tight plain loop; sampling
detects the long-run inputs before paying for the SWAR masks.

Locally (simulated cases matching the published hidden-test shapes)
this was roughly 2-9x faster than the plain loop on the short-run
cases and never slower than it by more than the sampling cost on the
long-run cases.

## Run

```
python3 -P -s main.py
```

with the test file in `/input/<id>.in`; the answer lands in
`/output/<id>.out`.  With no `/input` directory it falls back to
reading one line from standard input.
