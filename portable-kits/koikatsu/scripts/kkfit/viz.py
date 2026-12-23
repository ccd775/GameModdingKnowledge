"""Quick orthographic scatter views (front: x-y, side: z-y) of point sets, Unity space."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def views(path, sets, xlim=None, ylim=None, zlim=None, size=7, s=0.3):
    """sets: list of (points, color, label)"""
    fig, ax = plt.subplots(1, 2, figsize=(size * 2, size))
    for P, c, lab in sets:
        ax[0].scatter(-P[:, 0], P[:, 1], s=s, c=c, label=lab, linewidths=0)
        ax[1].scatter(P[:, 2], P[:, 1], s=s, c=c, linewidths=0)
    for a, t in zip(ax, ("front (character left on the right)", "side (face to the right)")):
        a.set_aspect("equal"); a.set_title(t); a.grid(alpha=.3)
        if ylim: a.set_ylim(*ylim)
    if xlim: ax[0].set_xlim(*xlim)
    if zlim: ax[1].set_xlim(*zlim)
    ax[0].legend(markerscale=20, loc="upper right")
    fig.tight_layout(); fig.savefig(path, dpi=80); plt.close(fig)
