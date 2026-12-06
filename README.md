# The mid-2026 denominator gap

A Bronze → Silver → Gold pipeline (Python, pandas, Parquet) I built to test a claim
*before* writing about it: that ONS's provisional mid-2026 UK population estimate is a strong
number published at the only level it could be, and that anyone computing a per-head rate for
the 2026 reference year below the UK has no matching denominator yet.

It is the companion to *Two Maps*: there, numerator and denominator sat on geographies that
don't join; here, the denominator exists in principle but not yet in time.

**Status:** complete. The write-up is on Medium:
[Good Enough for GDP, Not Good Enough for a Ward](https://medium.com/@yusufismail_91982/good-enough-for-gdp-not-good-enough-for-a-ward-eadf56ba14d7)
(December 2026). I re-ran the whole pipeline against fresh ONS snapshots on 4 December 2026,
before publishing; no number or quoted sentence had moved.

## What the data said (as at 3 December 2026)

1. **The quote holds verbatim.** Section 1 (Main points) of *Provisional population estimate for
   the UK: mid-2026* (26 Nov 2026): "This provisional estimate of the UK population is not
   available by subnational area, age or sex." It is a **UK** total: there is no England figure
   for mid-2026 either.
2. **The numbers rebuild.** 646,000 − 643,000 + 77,000 = 80,000; 69,484,000 + 80,000 =
   69,564,000. UKPOP shows 80,100 because its mid-2025 value is 69,483,900, not the rounded
   69,484,000. Net migration matches the migration bulletin exactly.
3. **The fairness point holds for the total, with a caveat.** Last year's provisional
   (69,487,000) was 3,061 above the final 69,483,939 (0.0044%). But it got there because a
   −24,700 revision to the mid-2024 base and a +21,639 revision to the year's change largely
   cancelled.
4. **The matrix is not "national only" across the board: it's a staircase.** For mid-2026, only
   the UK total exists. For mid-2025, England, region and local authority by single year of age
   and sex came on 29 July 2026; ICB and MSOA only on **1 December 2026**, five days after the
   national figure. On the day the mid-2026 figure was released, the newest ICB/MSOA denominator
   was mid-2024.
5. ONS plans mid-2026 local-authority estimates for summer 2027 ("aim" in the bulletin, "will
   publish" in the November quarterly update). There is **no announced date** for mid-2026 ICB or
   MSOA estimates; by precedent they followed LA estimates by 100 and 125 days.
6. **Adding LAs up into ICBs works for 29 of 36 ICBs.** Five LAs (Buckinghamshire, Cumberland,
   Westmorland and Furness, North Yorkshire, Vale of White Horse) straddle an ICB boundary, which
   affects seven ICBs. Before counting, I check that the lookup's geography vintage matches the
   estimates: Sheffield and Barnsley have new codes after a 2025 boundary change that ONS says the
   mid-2025 estimates don't reflect. Both sit in South Yorkshire ICB, so ICB totals are unaffected.
7. **Last year's close result isn't a guarantee for this year.** ONS's 90% revision interval for
   YE June 2026 net migration is 31,000 to 128,000. Holding births, deaths and the base fixed,
   that alone moves the UK total by −46,000 to +51,000 (about ±0.07%): still small for a national
   total. That's a forward-looking sensitivity, not a forecast, so I don't compare it directly
   with last year's observed 0.0044%. The migration component is "official statistics in
   development", and British nationals' figures rest on an extended 15-month projection.
8. Fourteen limits are in [docs/limits.md](docs/limits.md): the four in the brief, seven more
   ONS states in the sources, and three this pipeline found. Every ONS quote is checked
   verbatim against its snapshot in code.

## Run it

```bash
pip install -r requirements.txt
python src/pipeline/01_bronze_ingest.py           # snapshots every source with SHA-256
jupyter nbconvert --execute --inplace notebooks/01_national_figure.ipynb
jupyter nbconvert --execute --inplace notebooks/02_availability_matrix.ipynb
jupyter nbconvert --execute --inplace notebooks/03_ukpop_panel.ipynb
jupyter nbconvert --execute --inplace notebooks/04_limits.ipynb
```

Run them in order: 03 and 04 read what 01 and 02 write.

The notebooks refuse to run if any Bronze file no longer matches its recorded hash. A fresh
ingest saves new dated snapshots alongside the old ones; the notebooks read the newest.

## Layout

| Path | What |
|---|---|
| `src/pipeline/01_bronze_ingest.py` | Every source URL, fetched to `data/bronze/<source>/` with a dated name |
| `data/bronze/*/metadata.json` | URL, fetch time, HTTP status, bytes, SHA-256 per file (committed; payloads are not) |
| `notebooks/01_national_figure.ipynb` | Step 2: parse, reconcile, fairness split. National figures only |
| `notebooks/02_availability_matrix.ipynb` | Step 3: release dates, row counts, the matrix and chart. Subnational files only |
| `data/gold/01_national/` | Reconciliation checks, provisional-vs-final split |
| `notebooks/03_ukpop_panel.ipynb` | Step 4: UKPOP with both provisional points and last year's revision. National only |
| `notebooks/04_limits.ipynb` | Step 5: limits register; writes `docs/limits.md` |
| `data/gold/02_matrix/` | The matrix (CSV/Parquet/PNG), grain profile, lookup cross-check, LAs split across ICBs, which ICBs can be built from whole LAs |
| `data/gold/03_ukpop/` | UKPOP panel (PNG) and the plotted points |
| `data/gold/04_limits/` | Limits register, migration-interval arithmetic, last year's component revisions |

The national mid-2026 figure and the mid-2025 subnational estimates are kept in separate
notebooks and never combined.

## Sources

All ONS, Open Government Licence v3.0. Full list with URLs and hashes in
`data/bronze/*/metadata.json`. Geography lookups (ONS Open Geography Portal) reused unchanged
from my Two Maps repo; hashes match that record.
