# AI judgment (M7)

**Where AI helped:** an AI assistant (Claude) wrote the cleaning SQL, the experiment analysis, the dashboard and the memo draft.

**Checks built into the work:** row counts before and after cleaning; no unmapped cities; no refunds without a delivered order; no store-night without orders.

**One place the AI was wrong:** the first version of `analysis.py` crashed, because DuckDB saved money columns as Decimal and pandas could not subtract them from floats. Found by running the script; fixed by casting the columns to DOUBLE in `clean.py`.

**My own checks** (add only what you really did):
- I filtered the dashboard to 00-04 night and matched orders (29,343) and margin (-21.52) with outputs/answers.md.
