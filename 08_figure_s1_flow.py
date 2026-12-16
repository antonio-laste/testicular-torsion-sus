"""Supplementary Figure S1 (flow diagram). Counts are typed from results/flow.txt and the printed output of
script 07 (exclusion categories). Usage: python 08_figure_s1_flow.py (writes figures/figureS1_flow.png)
"""
import os, matplotlib; matplotlib.use("Agg")
os.makedirs("figures", exist_ok=True)
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
fig, ax = plt.subplots(figsize=(8, 9)); ax.set_xlim(0, 10); ax.set_ylim(0, 12); ax.axis("off")
def box(x, y, w, h, t, fs=10, bold=False):
    ax.add_patch(FancyBboxPatch((x - w/2, y - h/2), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc="white", ec="#333", lw=1))
    ax.text(x, y, t, ha="center", va="center", fontsize=fs, fontweight="bold" if bold else "normal", wrap=True)
def arrow(y1, y2, x=3.6): ax.annotate("", (x, y2), (x, y1), arrowprops=dict(arrowstyle="-|>", color="#333", lw=1))
def side(y, t, h=1.0):
    ax.annotate("", (6.0, y), (3.6, y), arrowprops=dict(arrowstyle="-|>", color="#333", lw=1)); box(8.0, y, 3.9, h, t, 9)
M = [(11.0, "Admissions extracted from SIH/SUS (RD files), 2008–2026\n(principal diagnosis N44 or procedure 04.09.04.022-3)\nn = 97,324 unique AIHs"),
     (8.4, "Principal diagnosis of testicular torsion (ICD-10 N44)\nn = 96,858\nLinked to SIH-SP professional services files: 96,858 (100%)"),
     (5.8, "Admissions with testicular salvage or orchiectomy\nn = 79,905"),
     (3.2, "Admissions analysed (admission date 2008–2025)\nn = 74,037 in 2,175 hospitals")]
for y, t in M: box(3.6, y, 6.6, 1.25, t, 9.5)
for (y1, _), (y2, _) in zip(M[:-1], M[1:]): arrow(y1 - 0.63, y2 + 0.63)
side(9.7, "Excluded: principal diagnosis\nother than N44\nn = 466", 1.0)
side(7.1, "Excluded: n = 16,953\n• Scrotal exploration only: 7,044*\n• Clinical treatment / other: 9,909", 1.25)
side(4.5, "Excluded: admission date\noutside 2008–2025\nn = 5,868", 1.0)
arrow(2.57, 1.65, 2.0); arrow(2.57, 1.65, 5.2)
box(2.0, 1.1, 3.0, 0.95, "Orchiectomy\nn = 43,653 (59.0%)", 9.5, True)
box(5.2, 1.1, 3.0, 0.95, "Testicular salvage\nn = 30,384 (41.0%)", 9.5, True)
ax.text(0.2, 0.1, "*Counted as salvage in a sensitivity analysis (6,540 within 2008–2025). AIH, hospital admission authorization.", fontsize=7.5)
fig.savefig("figures/figureS1_flow.png", dpi=300, bbox_inches="tight")
