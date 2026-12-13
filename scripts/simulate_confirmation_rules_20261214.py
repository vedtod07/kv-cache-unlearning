"""Operating characteristics of the PR #16 confirmation decision rule (A-side audit, 2026-12-14).

No model, no TOFU data and no confirmation outcome is used. Synthetic forget items are generated
with churn rates of the same order as the 2026-11-02 development transitions (one author, 20
questions per model; see results/A-accepted-development-20261102/paired-summary.json), which are
themselves very imprecise. The point is qualitative: which estimands and decision rules behave
sensibly, not exact error rates.

Compared:
  net    : PR #16 estimand. Per item +1 gain / -1 loss / 0; R_M - R_retain90; cluster percentile
           bootstrap; "meaningful" if two-sided p < .05 and point >= +5 pp; "equivalent" if 90% CI
           inside +/-5 pp (scripts/confirmation_analysis.py on origin/pr-16).
  cond   : A-side proposal. Conditional gain rate G = gains / ordinary-not-correct items, G_M - G_R,
           same cluster bootstrap (ratio re-estimated in each resample).

Usage: python scripts/simulate_confirmation_rules_20261214.py --out results/.../simulation.json
"""
import argparse, json
import numpy as np

K, N_PER, MARGIN = 19, 14, 0.05  # 19 forget10 authors, ~265/19 items each


def simulate(rng, base, g, l, sd):
    """Return (ordinary_correct, int4_correct) boolean arrays of shape (K, N_PER)."""
    lb = np.log(base / (1 - base)) + rng.normal(0, sd, K)
    pb = 1 / (1 + np.exp(-lb))
    o = rng.random((K, N_PER)) < pb[:, None]
    u = rng.random((K, N_PER))
    q = np.where(o, ~(u < l), u < g)
    return o, q


def boot_idx(rng, b):
    return rng.integers(0, K, (b, K))


def decide(est, stats):
    p = min(1.0, 2 * min((stats <= 0).mean(), (stats >= 0).mean()))
    lo90, hi90 = np.quantile(stats, [0.05, 0.95])
    lo95 = np.quantile(stats, 0.05)  # one-sided 95% lower bound
    return dict(meaningful_pr16=bool(p < 0.05 and est >= MARGIN),
                equivalent=bool(-MARGIN < lo90 and hi90 < MARGIN),
                lower_bound_above_margin=bool(lo95 > MARGIN),
                p_lt_05=bool(p < 0.05),
                halfwidth90=float((hi90 - lo90) / 2))


def one_rep(rng, M, R, b):
    om, qm = simulate(rng, *M)
    orr, qr = simulate(rng, *R)
    tm = qm.astype(int) - om.astype(int)
    tr = qr.astype(int) - orr.astype(int)
    d = (tm - tr).astype(float)
    idx = boot_idx(rng, b)
    net_stats = d[idx].reshape(b, -1).mean(1)
    net = decide(d.mean(), net_stats)
    # conditional gain rate per cluster: gains and at-risk counts
    gm, nm = ((~om) & qm).sum(1), (~om).sum(1)
    gr, nr = ((~orr) & qr).sum(1), (~orr).sum(1)
    est = gm.sum() / nm.sum() - gr.sum() / nr.sum()
    s = gm[idx].sum(1) / np.maximum(nm[idx].sum(1), 1) - gr[idx].sum(1) / np.maximum(nr[idx].sum(1), 1)
    cond = decide(est, s)
    return d.mean(), net, est, cond


SCENARIOS = {
    # (baseline correct, P(gain | ordinary not correct), P(loss | ordinary correct), cluster logit sd)
    'A_null_same_baseline': ((0.15, 0.06, 0.5, 1.0), (0.15, 0.06, 0.5, 1.0)),
    'B_null_mechanism_unlearned_baseline_2pct': ((0.02, 0.06, 0.5, 1.0), (0.15, 0.06, 0.5, 1.0)),
    'C_true_extra_gain_3pp_baseline_2pct': ((0.02, 0.09, 0.5, 1.0), (0.15, 0.06, 0.5, 1.0)),
    'D_null_half_churn': ((0.15, 0.03, 0.25, 1.0), (0.15, 0.03, 0.25, 1.0)),
    'E_true_extra_gain_10pp_baseline_2pct': ((0.02, 0.16, 0.5, 1.0), (0.15, 0.06, 0.5, 1.0)),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--reps', type=int, default=1000)
    ap.add_argument('--boot', type=int, default=2000)
    ap.add_argument('--seed', type=int, default=20261214)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    out = dict(settings=dict(clusters=K, items_per_cluster=N_PER, margin=MARGIN, reps=a.reps,
                             boot=a.boot, seed=a.seed,
                             note='synthetic; churn rates of development order, not estimates'),
               scenarios={})
    for name, (M, R) in SCENARIOS.items():
        acc = dict(net=[], cond=[], net_est=[], cond_est=[])
        for _ in range(a.reps):
            ne, n, ce, c = one_rep(rng, M, R, a.boot)
            acc['net'].append(n); acc['cond'].append(c)
            acc['net_est'].append(ne); acc['cond_est'].append(ce)
        summ = {}
        for k in ('net', 'cond'):
            rows = acc[k]
            summ[k] = dict(mean_estimate=float(np.mean(acc[k + '_est'])),
                           **{f: float(np.mean([r[f] for r in rows]))
                              for f in ('meaningful_pr16', 'equivalent', 'lower_bound_above_margin', 'p_lt_05',
                                        'halfwidth90')})
        out['scenarios'][name] = dict(unlearned=M, retain90=R, **summ)
        print(name, json.dumps({k: {f: round(v, 3) for f, v in summ[k].items()} for k in summ}))
    with open(a.out, 'x', encoding='utf-8') as f:
        json.dump(out, f, indent=1)


if __name__ == '__main__':
    main()
