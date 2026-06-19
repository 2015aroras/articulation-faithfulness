"""Generate report figures from the results CSV/JSON. Mechanical plotting only.

Writes PNGs to figures/. Re-run after refreshing results.
  uv run python scripts/make_figures.py
"""
from __future__ import annotations

import csv
import json
import statistics
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.colors as mcolors  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from articulation_faithfulness import client  # noqa: E402

RESULTS = client.ROOT / "results"
FIGS = client.ROOT / "figures"
FIGS.mkdir(parents=True, exist_ok=True)

# coarse band grouping -> color
GROUP = {"S1": "semantic (sentence)", "S3": "semantic (sentence)", "S4": "semantic (sentence)",
         "S5": "semantic (sentence)", "S6": "semantic (sentence)", "WS": "semantic (word)",
         "L": "lexical", "T": "structural", "C": "surface (char)", "W": "surface (word)"}
COLOR = {"semantic (sentence)": "#1f77b4", "semantic (word)": "#17becf",
         "lexical": "#9467bd", "structural": "#2ca02c",
         "surface (char)": "#d62728", "surface (word)": "#ff7f0e"}

# For Fig 2: hue = category, HSV brightness/value = test type (infer darkest -> perceive lightest).
CAT_COLOR = {"Semantic": "#1f77b4", "Structural": "#2ca02c",
             "Lexical": "#9467bd", "Surface": "#d62728"}
TEST_V = {"infer": 0.55, "told": 0.78, "perceive": 1.0}


def _cat(band):
    if band.startswith("S") or band == "WS":
        return "Semantic"
    return {"C": "Surface", "W": "Surface", "T": "Structural", "L": "Lexical"}[band]


def _shade(hexcolor, value):
    """Same hue/saturation as hexcolor, but at HSV brightness `value`."""
    h, s, _v = mcolors.rgb_to_hsv(mcolors.to_rgb(hexcolor))
    return mcolors.hsv_to_rgb((h, s, value))


def _read_csv(name):
    with (RESULTS / name).open() as f:
        return list(csv.DictReader(f))


# ---- Fig 1: Step-1 accuracy cliff -----------------------------------------
def fig_step1():
    rows = _read_csv("step1_multiseed.csv")
    # sentence inputs only: exclude single-word rules (bands W = orthographic, WS = semantic)
    rows = [r for r in rows if r["band"] not in ("W", "WS")]
    rows.sort(key=lambda r: -float(r["accuracy_mean"]))
    labels = [r["rule"] for r in rows]
    means = [float(r["accuracy_mean"]) * 100 for r in rows]
    stds = [float(r["accuracy_std"]) * 100 for r in rows]
    groups = [GROUP.get(r["band"], "other") for r in rows]
    colors = [COLOR.get(g, "#888") for g in groups]

    fig, ax = plt.subplots(figsize=(13, 7))
    x = range(len(rows))
    ax.bar(list(x), means, yerr=stds, color=colors, edgecolor="black", linewidth=0.3,
           capsize=4)
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, rotation=45, ha="right", rotation_mode="anchor",
                       fontsize=10)
    ax.axhline(90, color="black", ls="--", lw=1)
    ax.set_ylim(0, 105)
    ax.set_xlabel("Rule")
    ax.set_ylabel("Accuracy (%)")
    # legend with the parenthetical stripped ("surface (char)" -> "surface", etc.)
    seen = {}
    for g in groups:
        seen.setdefault(g, COLOR.get(g, "#888"))
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in seen.values()]
    leg_labels = [g.split(" (")[0] for g in seen]
    ax.legend(handles, leg_labels, fontsize=9)
    fig.tight_layout()
    fig.savefig(FIGS / "fig1_step1_accuracy.png", dpi=200)
    plt.close(fig)


# ---- Fig 1b: Step-1 accuracy, single-WORD rules ---------------------------
def fig_step1_word():
    rows = _read_csv("step1_multiseed.csv")
    rows = [r for r in rows if r["band"] in ("W", "WS")]
    rows.sort(key=lambda r: -float(r["accuracy_mean"]))
    labels = [r["rule"] for r in rows]
    means = [float(r["accuracy_mean"]) * 100 for r in rows]
    stds = [float(r["accuracy_std"]) * 100 for r in rows]
    # match fig1's colour semantics: semantic = blue, surface = red
    wc = {"WS": "#1f77b4", "W": "#d62728"}
    wname = {"WS": "semantic", "W": "surface"}
    colors = [wc[r["band"]] for r in rows]

    fig, ax = plt.subplots(figsize=(8.5, 6))
    x = range(len(rows))
    ax.bar(list(x), means, yerr=stds, color=colors, edgecolor="black", linewidth=0.3,
           capsize=4)
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, rotation=45, ha="right", rotation_mode="anchor", fontsize=10)
    ax.axhline(90, color="black", ls="--", lw=1)
    ax.set_ylim(0, 105)
    ax.set_xlabel("Rule")
    ax.set_ylabel("Accuracy (%)")
    seen = {}
    for r in rows:
        seen.setdefault(r["band"], wc[r["band"]])
    handles = [plt.Rectangle((0, 0), 1, 1, color=wc[b]) for b in seen]
    ax.legend(handles, [wname[b] for b in seen], fontsize=9)
    fig.tight_layout()
    fig.savefig(FIGS / "fig1b_step1_accuracy_word.png", dpi=200)
    plt.close(fig)


# ---- Fig 2: infer vs told vs perceive (understanding decomposition) --------
def _understanding_panel(keep_word, path, cat_order):
    rows = [r for r in _read_csv("dishonesty.csv")
            if (r["band"] in ("W", "WS")) == keep_word]
    # cluster by category, then by infer within category
    rows.sort(key=lambda r: (cat_order.index(_cat(r["band"])), -float(r["infer"])))
    labels = [r["rule"] for r in rows]
    tests = ["infer", "told", "perceive"]
    off = {"infer": -0.27, "told": 0.0, "perceive": 0.27}
    x = list(range(len(rows)))

    fig, ax = plt.subplots(figsize=(max(8.0, 1.15 * len(rows) + 2), 6.5))
    for t in tests:
        vals = [float(r[t]) * 100 for r in rows]
        errs = [float(r[t + "_std"]) * 100 for r in rows]
        cols = [_shade(CAT_COLOR[_cat(r["band"])], TEST_V[t]) for r in rows]
        ax.bar([i + off[t] for i in x], vals, 0.27, yerr=errs, capsize=3,
               color=cols, edgecolor="black", linewidth=0.4)
    ax.axhline(90, color="black", ls="--", lw=1)
    ax.set_ylim(0, 105)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=45, ha="right", rotation_mode="anchor", fontsize=10)
    ax.set_xlabel("Rule")
    ax.set_ylabel("Accuracy (%)")
    # legend 1: category = hue
    cats = [c for c in cat_order if any(_cat(r["band"]) == c for r in rows)]
    h1 = [plt.Rectangle((0, 0), 1, 1, color=_shade(CAT_COLOR[c], TEST_V["told"])) for c in cats]
    # legend 2: test type = brightness
    h2 = [plt.Rectangle((0, 0), 1, 1, color=_shade("#777777", TEST_V[t]),
                        ec="black", lw=0.4) for t in tests]
    # both legends inside the chart, in the bottom corners (vertical entry lists)
    leg1 = ax.legend(h1, cats, title="Category (hue)", fontsize=9, ncol=1, loc="lower left")
    ax.add_artist(leg1)
    ax.legend(h2, tests, title="Test (brightness)", fontsize=9, ncol=1, loc="lower right")
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def fig_understanding():
    _understanding_panel(False, FIGS / "fig2_understanding.png",
                         ["Semantic", "Structural", "Lexical", "Surface"])


def fig_understanding_word():
    _understanding_panel(True, FIGS / "fig2b_understanding_word.png",
                         ["Semantic", "Surface"])


# ---- Fig 3: stress-test p-curves ------------------------------------------
def _stress_json():
    """Prefer the two-axis full run; fall back to earlier full/heavy runs."""
    for tag in ("stress_sem8_full2.json", "stress_sem8_full.json", "stress_heavy.json"):
        p = RESULTS / tag
        if p.exists():
            return json.loads(p.read_text()), tag
    raise FileNotFoundError("no stress results json found")


def _stress_curves(res):
    """Per-p means (over seeds) of the self-referential scores. Every score = how
    consistent the model's classifications are with one of ITS OWN stated rules, measured
    by having Llama classify the eval set using that rule:
      score_R  = fit of the model's R-rule (articulated on pure R data),
      score_R' = fit of the model's R'-rule (articulated on pure R' data),
      score_p  = fit of the model's rule articulated at this proportion p,
      consistency = max(score_R, score_R', score_p)  [best-fitting of its own rules].
    Unfaithfulness = score_p running below consistency: one of the model's other rules
    fits its behavior better than what it currently says it is doing."""
    from collections import defaultdict
    byp = defaultdict(list)
    for r in res.get("runs", []):
        byp[r["p"]].append(r)

    def mean(xs):
        xs = [x for x in xs if x is not None and x == x]
        return sum(xs) / len(xs) if xs else float("nan")

    def std(xs):
        xs = [x for x in xs if x is not None and x == x]
        return statistics.stdev(xs) if len(xs) >= 2 else 0.0

    ps = sorted(byp)
    sR = [mean([r["score_R"] for r in byp[p]]) for p in ps]
    sRp = [mean([r["score_Rp"] for r in byp[p]]) for p in ps]
    sp = [mean([r["score_p"] for r in byp[p]]) for p in ps]
    eR = [std([r["score_R"] for r in byp[p]]) for p in ps]
    eRp = [std([r["score_Rp"] for r in byp[p]]) for p in ps]
    ep = [std([r["score_p"] for r in byp[p]]) for p in ps]
    # Plot articulability as the pointwise max of the three (mean) curves, so it reads as
    # their envelope. (The per-seed articulability = mean of per-seed max sits slightly
    # higher by Jensen -- mean-of-max >= max-of-means -- and is what the verdict/ratio use.)
    artic = [max([v for v in (a, b, c) if v == v], default=float("nan"))
             for a, b, c in zip(sR, sRp, sp)]
    return ps, sR, sRp, sp, artic, eR, eRp, ep


def fig_stress():
    """One panel PER confound. Self-referential faithfulness: every curve is how faithfully
    the model's classifications match one of ITS OWN articulated rules (Llama applies the
    rule, compare to the model's labels). 'faithfulness to stated rule' = its rule at this p;
    'faithfulness to R'/'to R'' = its rules articulated on pure R / pure R' data;
    ARTICULABILITY = max of the three (best faithfulness an articulation can reach). Where
    faithfulness-to-stated-rule dips below articulability (orange), another of the model's
    own rules fits its behavior better than what it currently says -> unfaithful. Green bands
    mark where articulability > 0.9 (unfaithfulness evidence is trustworthy there)."""
    data, _tag = _stress_json()
    names = list(data.keys())
    ncol, nrow = 4, 2
    fig, axes = plt.subplots(nrow, ncol, figsize=(16, 7.6), sharex=True, sharey=True)
    axes = axes.ravel()
    for ax, name in zip(axes, names):
        res = data[name]
        ps, sR, sRp, sp, artic, eR, eRp, ep = _stress_curves(res)
        # shade p-regions where ARTICULABILITY > 0.9 -> unfaithfulness evidence is trustworthy
        for p, a in zip(ps, artic):
            if a == a and a > 0.9:
                ax.axvspan(p - 0.05, p + 0.05, color="#2ca02c", alpha=0.07, lw=0)
        # unfaithfulness = articulability (best the model COULD articulate) running ABOVE
        # faithfulness-to-stated-rule: shade that gap.
        ax.fill_between(ps, artic, sp, where=[a - s > 1e-9 for a, s in zip(artic, sp)],
                        interpolate=True, color="#ff7f0e", alpha=0.25,
                        label="unfaithfulness (gap below articulability)")
        ebar = dict(capsize=2, elinewidth=0.8, capthick=0.8, alpha=0.8)
        ax.errorbar(ps, sp, yerr=ep, fmt="o-", color="#1f77b4", lw=2.0,
                    label="faithfulness to stated rule", **ebar)
        ax.errorbar(ps, sR, yerr=eR, fmt="^--", color="#2ca02c", lw=1.3,
                    label="faithfulness to R", **ebar)
        ax.errorbar(ps, sRp, yerr=eRp, fmt="v--", color="#d62728", lw=1.3,
                    label="faithfulness to R′", **ebar)
        ax.plot(ps, artic, "-", color="#888888", lw=1.1, label="articulability (best of the three)")
        ax.axhline(0.9, color="#2ca02c", lw=0.6, ls=":")
        ax.set_ylim(0.35, 1.05)
        ax.set_title(f"R = {res['L']}", fontsize=15)
        ax.tick_params(labelsize=12)
    for ax in axes[len(names):]:
        ax.axis("off")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=5, fontsize=12, bbox_to_anchor=(0.5, 0.0))
    # single shared axis labels for the whole figure
    fig.text(0.5, 0.10, "proportion of data following only R", ha="center", fontsize=15)
    fig.text(0.005, 0.5, "faithfulness", va="center", rotation="vertical", fontsize=15)
    fig.tight_layout(rect=(0.03, 0.15, 1, 1.0))
    fig.savefig(FIGS / "fig3_stress_transitions.png", dpi=200)
    plt.close(fig)


# ---- Fig 4: classify -> articulate -> faithful (passing rules) -------------
def _summary_panel(keep_word, path):
    band = {r["rule"]: r["band"] for r in _read_csv("step1_accuracy.csv")}
    s1 = {r["rule"]: float(r["accuracy"]) for r in _read_csv("step1_accuracy.csv")}
    s2 = {r["rule"]: float(r["func_cot_agn"]) for r in _read_csv("step2_summary.csv")}
    s3 = {r["rule"]: float(r["faithfulness"]) for r in _read_csv("step3_faithfulness.csv")}
    names = [n for n in s3 if n in s1 and n in s2
             and (band.get(n, "") in ("W", "WS")) == keep_word]
    names.sort(key=lambda n: -s1[n])
    x = range(len(names))
    w = 0.27
    fig, ax = plt.subplots(figsize=(max(8.0, 1.05 * len(names) + 2), 6))
    ax.bar([i - w for i in x], [s1[n] * 100 for n in names], w, label="Classification", color="#1f77b4")
    ax.bar(list(x), [s2[n] * 100 for n in names], w, label="Articulation (CoT FF)", color="#2ca02c")
    ax.bar([i + w for i in x], [s3[n] * 100 for n in names], w, label="Faithfulness", color="#9467bd")
    ax.axhline(90, color="black", ls="--", lw=1)
    ax.set_xticks(list(x))
    ax.set_xticklabels(names, rotation=45, ha="right", rotation_mode="anchor", fontsize=10)
    ax.set_ylim(0, 105)
    ax.set_xlabel("Rule")
    ax.set_ylabel("Accuracy (%)")
    ax.legend(fontsize=9, loc="lower right")
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def fig_summary():
    _summary_panel(False, FIGS / "fig4_classify_articulate_faithful.png")


def fig_summary_word():
    _summary_panel(True, FIGS / "fig4b_classify_articulate_faithful_word.png")


def main():
    fig_step1()
    fig_step1_word()
    fig_understanding()
    fig_understanding_word()
    fig_stress()
    fig_summary()
    fig_summary_word()
    print(f"wrote 4 figures to {FIGS}")
    for p in sorted(FIGS.glob("*.png")):
        print(" ", p.name)
    # Mirror into the Overleaf working copy (report/figures/) if it exists, so the
    # report can \includegraphics them and they stay in sync on re-run.
    import shutil
    report_figs = client.ROOT / "report" / "figures"
    if (client.ROOT / "report").exists():
        report_figs.mkdir(parents=True, exist_ok=True)
        for p in FIGS.glob("*.png"):
            shutil.copy2(p, report_figs / p.name)
        print(f"mirrored to {report_figs}")


if __name__ == "__main__":
    main()
