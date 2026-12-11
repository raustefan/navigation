"""Plots how well one participant did in the 6 trials (3 routes x 2 views):
top: the route walked while learning, per trial in the order played (with the pointing error of that trial);
bottom: pointing error per trial in order (practice effect?) and per view and route.
From the project folder:  python maze/plot_results.py  [pointing csv]   (default: newest complete run in maze/results)
Saves a PNG next to the csv (…_summary.png)."""
import csv
import sys
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from game.config import BIRD, FIRST_PERSON, ROUTES
from game.maze import NAMES, Maze, load_layout

HERE = Path(__file__).parent
RESULTS = HERE / "results"
CHANCE = 90.0  # mean absolute error when pointing at random

INK, INK2, GRID = "#191919", "#666666", "#e4e4e4"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
COLORS = {FIRST_PERSON: BLUE, BIRD: ORANGE}
LABELS = {FIRST_PERSON: "first person", BIRD: "bird's-eye"}


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return rows


def newest_complete():
    runs = sorted(RESULTS.glob("*_pointing.csv"), key=lambda p: p.stat().st_mtime, reverse=True)
    for p in runs:
        if any(r["event"] == "end" for r in read(p.with_name(p.name.replace("_pointing", "_path")))):
            return p
    sys.exit("No complete run found in " + str(RESULTS))


def draw_maze(ax, maze):
    for x0, y0, x1, y1 in maze.wall_rects:
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, color="#9a9a9a", lw=0))
    for kind, (x, y), _ in maze.landmarks():
        ax.plot(x, y, "s", ms=9, color=INK, zorder=4)
        ax.annotate(NAMES[kind], (x, y), xytext=(0, 8), textcoords="offset points",
                    ha="center", fontsize=7.5, color=INK, zorder=5)
    ax.set_aspect("equal")
    ax.set_xlim(-maze.width / 2 - 0.5, maze.width / 2 + 0.5)
    ax.set_ylim(-maze.depth / 2 - 0.5, maze.depth / 2 + 0.5)
    ax.axis("off")


def mean(values):
    return sum(values) / len(values) if values else float("nan")


def main(pointing_path):
    answers = [t for t in read(pointing_path) if t["abs_error"] != ""]  # skipped questions have no answer
    path = read(pointing_path.with_name(pointing_path.name.replace("_pointing", "_path")))
    mazes = {str(n): Maze(load_layout(p)) for n, p in ROUTES.items()}
    who = path[0]["participant"]
    trials = []  # (trial number, mode, route) in the order played
    for r in path:
        key = (int(r["trial"]), r["mode"], r["route"])
        if key not in trials:
            trials.append(key)

    fig = plt.figure(figsize=(18, 8), facecolor="white")
    gs = fig.add_gridspec(2, 6, height_ratios=[1, 0.85], hspace=0.45, wspace=0.12)

    # Top: learning route per trial
    for i, (number, mode, route) in enumerate(trials):
        ax = fig.add_subplot(gs[0, i])
        draw_maze(ax, mazes[route])
        learn = [r for r in path if int(r["trial"]) == number and r["phase"] == "learning"]
        if learn:
            xs, ys = [float(r["x"]) for r in learn], [float(r["y"]) for r in learn]
            ax.plot(xs, ys, color=COLORS[mode], lw=1.6, alpha=0.85, zorder=3)
            ax.plot(xs[0], ys[0], "o", ms=7, color=AQUA, mec="white", mew=1.5, zorder=6)
            t0 = float(learn[0]["time"])
            done = next((float(r["time"]) for r in learn if r["event"] == "learning_complete"), None)
            total = float(learn[-1]["time"]) - t0
            explored = f"all explored after {done - t0:.0f} s" if done else f"{float(learn[-1]['explored']):.0%} explored"
        else:
            total, explored = 0, "no learning data"
        err = mean([float(t["abs_error"]) for t in answers if int(t["trial"]) == number])
        ax.set_title(f"Trial {number}: {LABELS[mode]}, route {route}\n{explored}, learning {total:.0f} s\n"
                     f"mean pointing error {err:.0f}°", fontsize=9, color=INK, loc="left")

    # Bottom left: error per trial in the order played
    ax = fig.add_subplot(gs[1, :3])
    for number, mode, route in trials:
        errs = [float(t["abs_error"]) for t in answers if int(t["trial"]) == number]
        ax.scatter([number] * len(errs), errs, s=14, color=COLORS[mode], alpha=0.35, zorder=3, lw=0)
        m = mean(errs)
        ax.plot(number, m, "o", ms=10, color=COLORS[mode], zorder=4)
        ax.annotate(f"{m:.0f}°", (number, m), xytext=(10, 0), textcoords="offset points", va="center",
                    fontsize=9, color=INK)
    ax.plot([n for n, _, _ in trials],
            [mean([float(t["abs_error"]) for t in answers if int(t["trial"]) == n]) for n, _, _ in trials],
            color=INK2, lw=1, zorder=2)
    ax.axhline(CHANCE, color=INK2, lw=1, ls="--", zorder=1)
    ax.text(len(trials) + 0.4, CHANCE + 3, "chance (90°)", ha="right", fontsize=8, color=INK2)
    ax.set_xticks([n for n, _, _ in trials])
    ax.set_xticklabels([f"{n}\n{LABELS[m]}\nroute {r}" for n, m, r in trials], fontsize=8)
    ax.set_xlim(0.5, len(trials) + 0.5)
    ax.set_ylim(0, 185)
    ax.set_ylabel("absolute pointing error (°)", color=INK2, fontsize=9)
    style(ax)
    ax.set_title("Pointing error per trial, in the order played (dots: single questions, big dot: mean)",
                 fontsize=10, color=INK, loc="left")

    # Bottom right: mean error per view and route
    ax = fig.add_subplot(gs[1, 3:])
    routes = sorted({r for _, _, r in trials})
    width = 0.38
    for k, mode in enumerate((FIRST_PERSON, BIRD)):
        for j, route in enumerate(routes):
            m = mean([float(t["abs_error"]) for t in answers if t["mode"] == mode and t["route"] == route])
            x = j + (k - 0.5) * width
            ax.bar(x, m, width=width * 0.9, color=COLORS[mode], zorder=3, label=LABELS[mode] if j == 0 else None)
            ax.text(x, m + 3, f"{m:.0f}°", ha="center", fontsize=8, color=INK)
    overall = {mode: mean([float(t["abs_error"]) for t in answers if t["mode"] == mode]) for mode in COLORS}
    ax.axhline(CHANCE, color=INK2, lw=1, ls="--", zorder=1)
    ax.set_xticks(range(len(routes)))
    ax.set_xticklabels([f"route {r}" for r in routes], fontsize=9)
    ax.set_ylim(0, 185)
    style(ax)
    ax.legend(loc="upper right", fontsize=8, frameon=False)
    ax.set_title("Mean error per view and route — overall: "
                 + ", ".join(f"{LABELS[m]} {e:.1f}°" for m, e in overall.items()),
                 fontsize=10, color=INK, loc="left")

    fig.suptitle(f"Participant '{who}' — {pointing_path.stem.replace('_pointing', '')}",
                 fontsize=12, color=INK, x=0.06, ha="left")
    out = pointing_path.with_name(pointing_path.name.replace("_pointing.csv", "_summary.png"))
    fig.savefig(out, dpi=130, bbox_inches="tight")
    print("Saved", out)
    if "--show" in sys.argv:
        plt.show()


def style(ax):
    ax.yaxis.grid(True, color=GRID, lw=0.8, zorder=0)
    for side in ("top", "right", "bottom"):
        ax.spines[side].set_visible(False)
    ax.spines["left"].set_color(GRID)
    ax.tick_params(colors=INK2, labelsize=8)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    main(Path(args[0]) if args else newest_complete())
