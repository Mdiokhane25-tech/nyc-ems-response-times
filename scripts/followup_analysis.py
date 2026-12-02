"""Capstone follow-up analysis for the instructor's feedback.

Run in Terminal (after followup_queries.sh):
    pip3 install pandas statsmodels --break-system-packages   (once; drop the flag if pip complains about it)
    python3 ~/Desktop/followup_analysis.py

Reads from ~/Desktop:
    ems_equity_2019_2026.csv   acs_income_zcta.csv   ems_tail_zip.csv (optional)
    ems_followup/  (output of followup_queries.sh, optional)
Writes:
    ~/Desktop/ems_followup/results.txt   all numbers for the paper
    ~/Desktop/ems_followup/zip_map.csv   one row per ZIP, for a Tableau map
"""
import os, glob
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

DESK = os.path.expanduser("~/Desktop")
OUT = os.path.join(DESK, "ems_followup")
os.makedirs(OUT, exist_ok=True)
lines = []
def say(s=""):
    print(s); lines.append(s)

def zip5(s):
    s = s.astype(str).str.extract(r"(\d{5})")[0]
    return s

# ---------- load and prepare (same filters as Tableau) ----------
ems = pd.read_csv(os.path.join(DESK, "ems_equity_2019_2026.csv"))
ems["zipcode"] = zip5(ems["zipcode"])
acs = pd.read_csv(os.path.join(DESK, "acs_income_zcta.csv"))
zcol = [c for c in acs.columns if "zip" in c.lower()][0]
icol = [c for c in acs.columns if "B19013" in c][0]
acs = acs.rename(columns={zcol: "zipcode", icol: "median_income"})[["zipcode", "median_income"]]
acs["zipcode"] = zip5(acs["zipcode"])
acs["median_income"] = pd.to_numeric(acs["median_income"], errors="coerce")
acs = acs.dropna(subset=["zipcode"]).drop_duplicates("zipcode")

say("=== 1. INCIDENTS REPRESENTED ===")
say(f"Aggregated rows: {len(ems):,}")
say(f"EMS incidents represented by those rows (2019-2026): {ems['incidents'].sum():,.0f}")
win = ems[(ems["yr"] >= 2022) & (ems["severity"].astype(str).isin(["1", "2", "3"]))].copy()
say(f"Incidents in the 2022-2026 analysis window: {win['incidents'].sum():,.0f}")

nozip_rows = win[win["zipcode"].isna()]
say(f"Excluded, no ZIP code in the aggregated file: {nozip_rows['incidents'].sum():,.0f} incidents")
win = win.dropna(subset=["zipcode"])
m = win.merge(acs, on="zipcode", how="left")
no_census = m[m["median_income"].isna() | (m["median_income"] < 1)]
m = m[m["median_income"] >= 1]
ztot = m.groupby("zipcode")["incidents"].sum()
keep = ztot[ztot >= 500].index
small = m[~m["zipcode"].isin(keep)]
m = m[m["zipcode"].isin(keep)].copy()
say(f"Excluded, no Census income match: {no_census['incidents'].sum():,.0f} incidents in {no_census['zipcode'].nunique()} ZIPs")
say(f"Excluded, ZIP with under 500 calls: {small['incidents'].sum():,.0f} incidents in {small['zipcode'].nunique()} ZIPs")
say(f"Final: {m['incidents'].sum():,.0f} incidents in {m['zipcode'].nunique()} ZIP codes")

# ---------- exclusions from the queries ----------
def qcount(prefix):
    tot = 0; found = False
    for f in sorted(glob.glob(os.path.join(OUT, f"{prefix}_*.csv"))):
        try:
            tot += int(pd.read_csv(f)["calls"].iloc[0]); found = True
        except Exception:
            say(f"  (could not read {os.path.basename(f)})")
    return tot if found else None
a, v, nz = qcount("all_sev13"), qcount("valid"), qcount("nozip")
if a is not None and v is not None:
    say(f"Severity 1-3 calls 2022-2026, before filters: {a:,}")
    say(f"Excluded, invalid response time: {a - v:,} ({(a - v) / a:.1%})")
if nz is not None:
    say(f"Excluded, valid but no ZIP code: {nz:,}")

# ---------- ZIP level: simple regression with 95% CI ----------
say("\n=== 2. ZIP-LEVEL REGRESSION WITH 95% CONFIDENCE INTERVALS (n = ZIPs) ===")
m["d_w"] = m["avg_dispatch_sec"] * m["incidents"]
m["t_w"] = m["avg_travel_sec"] * m["incidents"]
z = m.groupby("zipcode").agg(calls=("incidents", "sum"), d_w=("d_w", "sum"), t_w=("t_w", "sum"),
                             income=("median_income", "first"),
                             borough=("borough", lambda s: s.mode().iloc[0])).reset_index()
z["dispatch_sec"] = z["d_w"] / z["calls"]
z["travel_sec"] = z["t_w"] / z["calls"]
z["income_100k"] = z["income"] / 100000
for y in ["dispatch_sec", "travel_sec"]:
    r = smf.ols(f"{y} ~ income_100k", data=z).fit()
    lo, hi = r.conf_int().loc["income_100k"]
    say(f"{y}: slope {r.params['income_100k']:+.1f} s per $100k (95% CI {lo:+.1f} to {hi:+.1f}), "
        f"R2 {r.rsquared:.4f}, p {r.pvalues['income_100k']:.3f}")

# ---------- multiple regression with controls ----------
say("\n=== 3. MULTIPLE REGRESSION: income + borough + severity + year + time of day ===")
say("(weighted by calls; standard errors clustered by ZIP)")
def tod(h):
    return "rush" if h in (7, 8, 9, 16, 17, 18) else ("overnight" if h <= 5 else "other")
m["tod"] = m["hr"].astype(int).map(tod)
m["income_100k"] = m["median_income"] / 100000
m["severity"] = m["severity"].astype(str)
m["yr"] = m["yr"].astype(str)
m = m.dropna(subset=["avg_dispatch_sec", "avg_travel_sec"])
codes = pd.factorize(m["zipcode"])[0]
for y in ["avg_dispatch_sec", "avg_travel_sec"]:
    r = smf.wls(f"{y} ~ income_100k + C(borough) + C(severity) + C(yr) + C(tod, Treatment('other'))",
                data=m, weights=m["incidents"]).fit(cov_type="cluster", cov_kwds={"groups": codes})
    lo, hi = r.conf_int().loc["income_100k"]
    say(f"{y}: income {r.params['income_100k']:+.1f} s per $100k (95% CI {lo:+.1f} to {hi:+.1f}), "
        f"p {r.pvalues['income_100k']:.3f}")
    for k in r.params.index:
        if k.startswith("C(borough)") or k.startswith("C(tod"):
            lo, hi = r.conf_int().loc[k]
            say(f"    {k}: {r.params[k]:+.1f} s (95% CI {lo:+.1f} to {hi:+.1f})")

# ---------- equity gap with bootstrap CI ----------
tail_path = os.path.join(DESK, "ems_tail_zip.csv")
if os.path.exists(tail_path):
    say("\n=== 4. SHARE OF CALLS OVER 10 MINUTES: UNDER $50K vs OVER $100K ===")
    t = pd.read_csv(tail_path)
    cols = {c.lower(): c for c in t.columns}
    zc = next(cols[c] for c in cols if "zip" in c)
    o10 = next(cols[c] for c in cols if "10" in c)
    tc = next((cols[c] for c in cols if "total" in c or c in ("calls", "n", "incidents")), None)
    if tc is None:
        say(f"  Could not find the total-calls column. Columns are: {list(t.columns)}")
    else:
        t["zipcode"] = zip5(t[zc])
        t = t.merge(z[["zipcode", "income"]], on="zipcode")
        lo_g = t[t["income"] < 50000]; hi_g = t[t["income"] >= 100000]
        def share(d): return d[o10].sum() / d[tc].sum()
        gap = share(lo_g) - share(hi_g)
        rng = np.random.default_rng(1)
        boots = [share(lo_g.sample(len(lo_g), replace=True, random_state=rng.integers(1e9))) -
                 share(hi_g.sample(len(hi_g), replace=True, random_state=rng.integers(1e9))) for _ in range(2000)]
        b_lo, b_hi = np.percentile(boots, [2.5, 97.5])
        say(f"Under $50k: {share(lo_g):.1%} ({len(lo_g)} ZIPs)   Over $100k: {share(hi_g):.1%} ({len(hi_g)} ZIPs)")
        say(f"Gap: {gap * 100:+.1f} points (95% bootstrap CI {b_lo * 100:+.1f} to {b_hi * 100:+.1f}, resampling ZIPs)")
        z = z.merge(t[["zipcode", o10, tc]], on="zipcode", how="left")
        z["pct_over10"] = z[o10] / z[tc]

# ---------- January-September comparison ----------
files = sorted(glob.glob(os.path.join(OUT, "jan_sep_*.csv")))
if files:
    say("\n=== 5. JANUARY-SEPTEMBER ONLY, ALL YEARS (citywide, all valid severity 1-3 calls) ===")
    rows = []
    for f in files:
        y = os.path.basename(f)[8:12]
        d = pd.read_csv(f)
        d["yr"] = y
        rows.append(d)
    js = pd.concat(rows)
    for c in ["calls", "dispatch_sec", "travel_sec"]:
        js[c] = pd.to_numeric(js[c], errors="coerce")
    js["dw"] = js["dispatch_sec"] * js["calls"]; js["tw"] = js["travel_sec"] * js["calls"]
    city = js.groupby("yr")[["calls", "dw", "tw"]].sum()
    city["dispatch"] = city["dw"] / city["calls"]; city["travel"] = city["tw"] / city["calls"]
    for y, r in city.iterrows():
        say(f"{y}: dispatch {r['dispatch']:.0f} s, travel {r['travel'] / 60:.2f} min, {r['calls']:,.0f} calls")
    first, last = city["dispatch"].iloc[0], city["dispatch"].iloc[-1]
    say(f"Dispatch change {city.index[0]} to {city.index[-1]} (Jan-Sep vs Jan-Sep): {(last / first - 1):+.0%}")
    bx = js[js["borough"].astype(str).str.upper().str.contains("BRONX")]
    if len(bx):
        say("Bronx dispatch, Jan-Sep: " + ", ".join(f"{r['yr']}: {r['dispatch_sec']:.0f} s" for _, r in bx.iterrows()))

# ---------- outputs ----------
z.drop(columns=["d_w", "t_w"], errors="ignore").to_csv(os.path.join(OUT, "zip_map.csv"), index=False)
with open(os.path.join(OUT, "results.txt"), "w") as f:
    f.write("\n".join(lines))
say(f"\nSaved: {os.path.join(OUT, 'results.txt')} and zip_map.csv")
