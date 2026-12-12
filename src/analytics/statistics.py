"""Statistical investigations. Each test reports an effect size and a confidence interval,
not only a p-value, because with ~100K orders almost any difference is "significant".

1. Do late deliveries get lower review scores?          Mann-Whitney U + bootstrap CI + Cliff's delta
2. Does freight cost (share of order value) differ by region?  Kruskal-Wallis + epsilon-squared
3. Do lead channels convert to deals at different rates?     Chi-square + Cramer's V
4. How much more likely is a 1-2 star review when an order is late?   2x2 odds ratio + 95% CI
5. Simulated A/B test: priority handling for long-distance orders (SIMULATION, not real evidence)
"""
import json

import numpy as np
import pandas as pd
from scipy import stats

from src.config import RANDOM_STATE, REPORTS_DIR
from src.db import pipeline_step, query

rng = np.random.default_rng(RANDOM_STATE)


def bootstrap_diff(a, b, n=2000):
    diffs = [rng.choice(a, len(a)).mean() - rng.choice(b, len(b)).mean() for _ in range(n)]
    return float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5))


def cliffs_delta(a, b, sample=20000):
    a = rng.choice(a, min(sample, len(a)), replace=False)
    b = rng.choice(b, min(sample, len(b)), replace=False)
    u = stats.mannwhitneyu(a, b).statistic
    return float(2 * u / (len(a) * len(b)) - 1)


def late_vs_reviews():
    df = query("""SELECT d.is_late, r.review_score FROM mart.fact_deliveries d
                  JOIN mart.fact_reviews r USING (order_id)""")
    late = df[df.is_late].review_score.values.astype(float)
    on_time = df[~df.is_late].review_score.values.astype(float)
    u = stats.mannwhitneyu(late, on_time, alternative="less")
    lo, hi = bootstrap_diff(late, on_time)
    return {"n_late": len(late), "n_on_time": len(on_time),
            "mean_score_late": late.mean(), "mean_score_on_time": on_time.mean(),
            "difference": late.mean() - on_time.mean(), "ci95": [lo, hi],
            "share_1_2_stars_late": float((late <= 2).mean()), "share_1_2_stars_on_time": float((on_time <= 2).mean()),
            "mann_whitney_p": float(u.pvalue), "cliffs_delta": cliffs_delta(late, on_time)}


def freight_by_region():
    df = query("""SELECT customer_region, freight_value / NULLIF(items_value, 0) AS freight_ratio
                  FROM mart.fact_orders WHERE order_status = 'delivered' AND items_value > 0""").dropna()
    groups = [g.freight_ratio.values for _, g in df.groupby("customer_region")]
    h = stats.kruskal(*groups)
    n, k = len(df), len(groups)
    eps2 = (h.statistic - k + 1) / (n - k)
    med = df.groupby("customer_region").freight_ratio.median().round(3).to_dict()
    return {"kruskal_h": float(h.statistic), "p_value": float(h.pvalue), "epsilon_squared": float(eps2),
            "median_freight_ratio_by_region": med}


def channel_conversion():
    df = query("SELECT origin, is_won FROM mart.fact_marketing_leads")
    big = df.origin.value_counts()
    df = df[df.origin.isin(big[big >= 100].index)]
    table = pd.crosstab(df.origin, df.is_won)
    chi2, p, dof, _ = stats.chi2_contingency(table)
    v = np.sqrt(chi2 / (table.values.sum() * (min(table.shape) - 1)))
    rates = (table[True] / table.sum(axis=1)).sort_values(ascending=False)
    ci = {}
    for ch in rates.index:
        k, n = table.loc[ch, True], table.loc[ch].sum()
        ci[ch] = [round(x, 4) for x in stats.binomtest(int(k), int(n)).proportion_ci().__iter__()]
    return {"chi2": float(chi2), "p_value": float(p), "dof": int(dof), "cramers_v": float(v),
            "conversion_by_channel": rates.round(4).to_dict(), "ci95_by_channel": ci}


def bad_review_odds():
    """Odds of a 1-2 star review for late vs on-time orders, straight from the 2x2 table.
    CI uses Woolf's method (log odds ratio +/- 1.96 standard errors)."""
    df = query("""SELECT d.is_late, (r.review_score <= 2) AS bad_review
                  FROM mart.fact_deliveries d JOIN mart.fact_reviews r USING (order_id)""")
    t = pd.crosstab(df.is_late, df.bad_review)
    a, b = t.loc[True, True], t.loc[True, False]      # late: bad, not bad
    c, d = t.loc[False, True], t.loc[False, False]    # on time: bad, not bad
    odds_ratio = (a * d) / (b * c)
    se = np.sqrt(1 / a + 1 / b + 1 / c + 1 / d)
    chi2, p, _, _ = stats.chi2_contingency(t)
    return {"odds_ratio_late": float(odds_ratio),
            "ci95": [float(np.exp(np.log(odds_ratio) - 1.96 * se)), float(np.exp(np.log(odds_ratio) + 1.96 * se))],
            "bad_review_rate_late": float(a / (a + b)), "bad_review_rate_on_time": float(c / (c + d)),
            "chi2": float(chi2), "p_value": float(p), "n": int(t.values.sum())}


def simulated_ab_test(base_late=None, assumed_reduction=0.25):
    """SIMULATION ONLY. Long-distance orders (2,000+ km) split 50/50: control = normal handling,
    treatment = priority handling. The effect size is an ASSUMPTION, used to show how
    the experiment would be analysed and how many orders it would need."""
    if base_late is None:   # observed late rate of 2,000+ km orders
        base_late = float(query("SELECT AVG(is_late::int) r FROM mart.fact_deliveries WHERE distance_km >= 2000").r[0])
    # sample size per arm for 80% power, alpha 0.05 (two-proportion z-test), then simulate at that size
    p1, p2 = base_late, base_late * (1 - assumed_reduction)
    pbar = (p1 + p2) / 2
    n_needed = ((1.96 * np.sqrt(2 * pbar * (1 - pbar)) + 0.8416 * np.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2) / (p1 - p2) ** 2
    n_per_arm = int(np.ceil(n_needed))
    control = rng.binomial(1, base_late, n_per_arm)
    treat = rng.binomial(1, base_late * (1 - assumed_reduction), n_per_arm)
    table = np.array([[control.sum(), n_per_arm - control.sum()], [treat.sum(), n_per_arm - treat.sum()]])
    chi2, p, _, _ = stats.chi2_contingency(table)
    diff = treat.mean() - control.mean()
    se = np.sqrt(control.mean() * (1 - control.mean()) / n_per_arm + treat.mean() * (1 - treat.mean()) / n_per_arm)
    return {"label": "SIMULATED experiment - assumptions, not observed data",
            "base_late_rate_long_distance": base_late, "assumed_relative_reduction": assumed_reduction,
            "control_late_rate": float(control.mean()), "treatment_late_rate": float(treat.mean()),
            "difference": float(diff), "ci95": [float(diff - 1.96 * se), float(diff + 1.96 * se)],
            "p_value": float(p), "orders_needed_per_arm_80pct_power": n_per_arm}


def run():
    with pipeline_step("statistics") as info:
        out = {"late_vs_reviews": late_vs_reviews(), "freight_by_region": freight_by_region(),
               "channel_conversion": channel_conversion(), "bad_review_odds": bad_review_odds(),
               "simulated_ab_test": simulated_ab_test()}
        (REPORTS_DIR / "statistics.json").write_text(json.dumps(out, indent=2, default=float))
        info["rows"] = out["late_vs_reviews"]["n_late"] + out["late_vs_reviews"]["n_on_time"]
        r = out["late_vs_reviews"]
        print(f"  late orders: {r['mean_score_late']:.2f} stars vs {r['mean_score_on_time']:.2f} on time; "
              f"odds of a 1-2 star review x{out['bad_review_odds']['odds_ratio_late']:.1f} when late")
    return out


if __name__ == "__main__":
    run()
