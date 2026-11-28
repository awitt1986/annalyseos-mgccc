"""Progress insights: a chart of wins by course (IST 2734 Data Visualization skills)."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

NAVY, CYAN = "#1E3A8A", "#22D3EE"


def wins_chart(rows):
    """rows: [(course, count)] -> matplotlib Figure (horizontal bars, biggest on top)."""
    fig, ax = plt.subplots(figsize=(6, 3.2))
    if not rows:
        ax.text(0.5, 0.5, "No wins logged yet. Log your first one!", ha="center", va="center", color=NAVY)
        ax.axis("off")
        return fig
    courses = [r[0] for r in rows][::-1]
    counts = [r[1] for r in rows][::-1]
    ax.barh(courses, counts, color=CYAN, edgecolor=NAVY)
    for y, c in enumerate(counts):
        ax.text(c, y, f" {c}", va="center", color=NAVY)
    ax.set_xlabel("Completed items")
    ax.set_title("Wins by course: progress worth recognizing", color=NAVY)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.tight_layout()
    return fig
