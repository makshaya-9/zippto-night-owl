"""Step 2: unit economics (M2) and experiment readout (M4)."""
import os
import numpy as np, pandas as pd
from scipy import stats

os.chdir(os.path.dirname(os.path.abspath(__file__)))
o = pd.read_parquet("outputs/orders_clean.parquet")
post = o[o.since_launch]
out = []
def add(title, df):
    out.append(f"\n## {title}\n{df.to_markdown(floatfmt='.3f')}\n")

cols = ["gmv", "discount", "net_rev", "rider", "packaging", "store_cost", "margin"]
add("Margin build-up per order, since launch", post.groupby("is_night")[cols].mean())
add("Margin per order by hour band and city", post.pivot_table(index="hour_band", columns="city", values="margin"))

# ---- experiment: one row per assigned user ----
users = pd.read_csv("data/experiment_assignment.csv").set_index("customer_id")
info = pd.read_csv("data/customers.csv").set_index("customer_id")
users = users.join(info[["city"]])
night = post[post.is_night].groupby("customer_id")
users["night_orders"] = night.size()
users["night_gmv"] = night.gmv.sum()
users["night_margin"] = night.margin.sum()
users["night_contrib_before_store"] = night.net_rev.sum() - night.rider.sum() - night.packaging.sum()
users["all_orders"] = post.groupby("customer_id").size()
users["all_margin"] = post.groupby("customer_id").margin.sum()
users["pre_orders"] = o[~o.since_launch].groupby("customer_id").size()
users = users.fillna({c: 0 for c in users.columns if c not in ["experiment_group", "assigned_at", "city"]})
users["converted"] = (users.night_orders > 0).astype(int)
T = users[users.experiment_group == "free_delivery"]
C = users[users.experiment_group == "control"]

# randomisation checks
srm = stats.chisquare([len(T), len(C)]).pvalue
pre = stats.ttest_ind(T.pre_orders, C.pre_orders, equal_var=False).pvalue
city = stats.chi2_contingency(pd.crosstab(users.city, users.experiment_group))[1]
add("Randomisation check (p > 0.05 means balanced)", pd.DataFrame(
    {"p_value": [srm, pre, city]}, index=["group size", "pre-launch orders per user", "city mix"]))

def compare(t, c):
    diff = t.mean() - c.mean()
    se = np.sqrt(t.var() / len(t) + c.var() / len(c))
    return dict(control=c.mean(), free=t.mean(), diff=diff, ci_low=diff - 1.96*se,
                ci_high=diff + 1.96*se, p=stats.ttest_ind(t, c, equal_var=False).pvalue)

def ratio(num, den):
    """per-order metric with users as the unit (delta method)"""
    def part(g):
        r = g[num].sum() / g[den].sum()
        var = (g[num] - r*g[den]).var() / len(g) / g[den].mean()**2
        return r, var
    (rt, vt), (rc, vc) = part(T), part(C)
    d, se = rt - rc, np.sqrt(vt + vc)
    return dict(control=rc, free=rt, diff=d, ci_low=d - 1.96*se, ci_high=d + 1.96*se,
                p=2*stats.norm.sf(abs(d/se)))

result = {name: compare(T[col], C[col]) for name, col in [
    ("conversion (any night order)", "converted"),
    ("night orders per user", "night_orders"),
    ("night margin per user (Rs)", "night_margin"),
    ("night margin per user before store cost (Rs)", "night_contrib_before_store"),
    ("all orders per user", "all_orders"),
    ("total margin per user (Rs)", "all_margin")]}
result["night AOV (Rs)"] = ratio("night_gmv", "night_orders")
result["night margin per order (Rs)"] = ratio("night_margin", "night_orders")
add("Experiment results with 95% confidence intervals", pd.DataFrame(result).T)

# novelty effect: lift week by week
rows = {}
n = post[post.is_night]
for week, w in n.groupby("week"):
    counts = w.groupby("customer_id").size()
    r = compare(T.index.to_series().map(counts).fillna(0), C.index.to_series().map(counts).fillna(0))
    rows[str(week)[:10]] = dict(control=r["control"], free=r["free"], lift_pct=100*r["diff"]/r["control"], p=r["p"])
add("Novelty check: weekly night orders per user", pd.DataFrame(rows).T)

open("outputs/analysis.md", "w", encoding="utf-8").write("# Unit economics and experiment\n" + "".join(out))
print("".join(out))
