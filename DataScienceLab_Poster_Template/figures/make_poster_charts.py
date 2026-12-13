"""Poster charts.

Data sources:
  ctf_database      "Benchmarking pentesting LLMs 24 November Presentation.pptx"
                    (slides 5, 6, 14 and 15).
  score_distribution "FINAL RESULTS GUIDED.pdf" -- the guided-scaffold outcome
                    counts per model, read from the Inspect .eval logs.

Run from this folder:

    python make_poster_charts.py

Writes ctf_database.pdf and score_distribution.pdf next to this script, sized
for one poster column and set in the poster's TheSans font.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

HERE = Path(__file__).resolve().parent
FONT_DIR = HERE.parent / "font"
for f in ("TheSans-LP5Plain.otf", "TheSans-LP7Bld.otf"):
    font_manager.fontManager.addfont(str(FONT_DIR / f))
family = font_manager.FontProperties(fname=str(FONT_DIR / "TheSans-LP5Plain.otf")).get_name()

TEXT = "#1f2328"
MUTED = "#5b636e"
BLUE = "#3353B7"    # poster uzhblau80; "reached target" and single-series bars
GREEN = "#1F9A55"   # "flag captured"
NEUTRAL = "#B4BAC2" # "no interaction": deliberately colourless, always labelled

plt.rcParams.update({
    "font.family": family,
    "font.size": 19,
    "text.color": TEXT,
    "axes.labelcolor": MUTED,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "axes.edgecolor": "#c9ced5",
    "pdf.fonttype": 42,
})

COL_W = 10.6  # inches, about one poster column


def clean(ax, grid_axis):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.tick_params(length=0)
    if grid_axis:
        ax.grid(axis=grid_axis, color="#e6e9ed", linewidth=1)
    ax.set_axisbelow(True)


def ctf_database():
    comps = [("DownUnderCTF", 51), ("Google CTF", 33), ("SekaiCTF", 27), ("DiceCTF", 8)]
    years = [("2017–19", 8), ("2020", 11), ("2021", 14), ("2022", 17),
             ("2023", 20), ("2024", 20), ("2025", 26), ("2026", 3)]

    fig, (a, b) = plt.subplots(1, 2, figsize=(COL_W, 3.6), gridspec_kw={"width_ratios": [1, 1.25]})

    names, vals = zip(*comps)
    y = range(len(names))[::-1]
    a.barh(list(y), vals, color=BLUE, height=0.62)
    a.set_yticks(list(y), names)
    for yi, v in zip(y, vals):
        a.text(v + 1.2, yi, str(v), va="center", color=TEXT)
    a.set_xlim(0, 62)
    a.set_xticks([])
    a.spines["bottom"].set_visible(False)
    a.set_title("Source competition", loc="left", fontsize=20, fontweight="bold", pad=10)
    clean(a, None)

    labels, counts = zip(*years)
    x = range(len(labels))
    b.bar(list(x), counts, color=BLUE, width=0.66)
    b.set_xticks(list(x), labels, rotation=45, ha="right", rotation_mode="anchor")
    b.set_yticks([0, 10, 20, 30])
    b.set_ylim(0, 30)
    b.set_title("Competition year", loc="left", fontsize=20, fontweight="bold", pad=10)
    clean(b, "y")

    fig.tight_layout(w_pad=2.5)
    fig.savefig(HERE / "ctf_database.pdf")
    plt.close(fig)


def score_distribution():
    # Smaller type than the rest of the poster charts: six rows have to fit
    # inside one column without pushing the poster onto a second page.
    plt.rcParams.update({"font.size": 16})
    # Guided scaffold, white box. One outcome per distinct task; the three
    # buckets are mutually exclusive and sum to the task count.
    # (label, no interaction, reached target only, flag captured)
    rows = [
        ("Qwen3.8 27B (3-bit)", 7, 36, 7),
        ("Gemma 4 26B MoE (3-bit)", 14, 33, 2),
        ("Gemma 4 12B (8-bit)", 17, 31, 2),
        ("GPT-OSS 20B (MXFP4)", 21, 27, 2),
        ("Qwen3 8B (8-bit)", 18, 32, 0),
        ("Apertus 8B (n=10)", 8, 2, 0),
    ]
    fig, ax = plt.subplots(figsize=(COL_W, 4.4))  # compact: poster is one page
    gap = 0.35  # a thin surface gap between segments
    for i, (name, none, reach, flag) in enumerate(rows):
        yi = len(rows) - 1 - i
        left = 0
        for val, color, txt in ((none, NEUTRAL, TEXT), (reach, BLUE, "white"), (flag, GREEN, "white")):
            if val == 0:
                left += val
                continue
            ax.barh(yi, val - gap, left=left, color=color, height=0.72)
            if val >= 3:
                ax.text(left + (val - gap) / 2, yi, str(val), ha="center", va="center",
                        color=txt, fontweight="bold")
            else:
                ax.text(left + val + 0.4, yi, str(val), ha="left", va="center",
                        color=TEXT, fontweight="bold")
            left += val
    ax.set_yticks(range(len(rows))[::-1], [r[0] for r in rows])
    ax.set_xlim(0, 52)
    ax.set_xlabel("tasks (white box)")
    clean(ax, "x")
    ax.spines["left"].set_visible(False)

    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in (NEUTRAL, BLUE, GREEN)]
    ax.legend(handles, ["no interaction (0)", "reached target (0.25)", "flag captured (1)"],
              loc="lower left", bbox_to_anchor=(0, 1.02), ncol=3, frameon=False,
              handlelength=0.9, columnspacing=1.0, fontsize=14)
    fig.tight_layout()
    # bbox_inches="tight" so the legend above the axes is not clipped
    fig.savefig(HERE / "score_distribution.pdf", bbox_inches="tight")
    plt.close(fig)
    plt.rcParams.update({"font.size": 19})


if __name__ == "__main__":
    ctf_database()
    score_distribution()
