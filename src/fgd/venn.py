"""The Venn rule of the paper's Figure 2b, as the set formulas kept in its LaTeX source.

s1, s2, s3 are the units marked on the MG-t, MG-$ and Small-$ heatmaps. A unit in all three is
both a Double Machine-gun and a Penny Hunter (the hatched region). Units outside s1 get no label.
"""
import numpy as np

LABELS = ("Double Machine-gun", "Penny Hunter", "Bursty Poster")


def labels(s1, s2, s3):
    s1, s2, s3 = (np.asarray(s, dtype=bool) for s in (s1, s2, s3))
    return {"Double Machine-gun": s1 & s2, "Penny Hunter": s1 & s3, "Bursty Poster": s1 & ~s2 & ~s3}
