"""Print two overlapping US Letter root templates and full-size W1G alignment views."""

import json
import numpy as np
from scipy.interpolate import make_interp_spline
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.figure import Figure
from matplotlib.patches import Circle
from .dfm import DEST
from .masthead import FIT, terminals

INK = "#12364a"
GREEN = "#008078"
RED = "#b2431d"


def main(dest=DEST, ribbed=False):
    """Plot in millimetres without page scaling. Only the comb view mirrors X."""
    fit = json.loads(FIT.read_text())
    data = fit["stations"]
    root = np.asarray(data[0]["points"])
    t = (
        np.arccos(
            np.clip(
                -np.asarray(data[-1]["points"])[:, 0]
                / (fit["dimensions"]["windMirrorM"] / 2),
                -1,
                1,
            )
        )
        / np.pi
    )
    edge = make_interp_spline(t, root)(np.linspace(0, 1, 1201))
    with PdfPages(dest / "Bench.pdf", metadata={"CreationDate": None}) as pdf:
        for i, offset in enumerate((181.5, 34.4)):
            fig = Figure(figsize=(8.5, 11))
            ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 215.9), ylim=(0, 279.4))
            ax.axis("off")

            def label(x, y, s, size=9, color=INK):
                ax.text(x, y, s, color=color, fontsize=size, ha="center", va="center")

            def line(x, y, u, v, c=INK, w=0.55):
                ax.plot([x, u], [y, v], lw=w, color=c)

            def ring(x, y, r, color=INK, fill="none"):
                ax.add_patch(Circle((x, y), r, edgecolor=color, facecolor=fill, lw=0.6))

            label(
                108,
                262,
                (
                    "W1G    /    RIBBED                                        "
                    if ribbed
                    else "W1G    /    STOCK TUBE                                        "
                )
                + ("01   LEFT" if not i else "02   RIGHT"),
                13,
            )
            label(
                108,
                251,
                "US Letter    •    Print actual size    •    Verify 100 mm on both sheets",
                10,
                GREEN,
            )
            line(58, 242, 158, 242)
            for x in (58, 158):
                line(x, 240, x, 244)
            label(
                108,
                231,
                "Align the two crosses under glass. View from above with A toward the scale.",
            )
            for dy in (-34, 61):
                line(offset - 3, dy + 153, offset + 3, dy + 153, GREEN)
                line(offset, dy + 150, offset, dy + 156, GREEN)
            # Overlap contains a full copy of the pilot circle on both sheets.
            for k in (1, 2):
                pts = edge[(edge[:, 0] + offset >= 13) & (edge[:, 0] + offset <= 203)]
                ax.plot(pts[:, 0] + offset, pts[:, k] + 153, color=INK, lw=0.75)
            ring(offset, 153, 11.3, GREEN)
            if ribbed:
                seam = offset + (26 if i else -26)
                line(seam, 123, seam, 209, RED)
                label(seam, 214, "0.20 seam", 9, RED)
            elif not i:
                line(offset - 45, 123, offset - 45, 209, RED)
                label(offset - 45, 214, "0.20 seam", 9, RED)
            label(
                108,
                108,
                "H1 root    /    keep all three base edges flat and the tube square"
                if ribbed
                else "H1 root    /    keep the two root faces flat and the tube square",
                10,
                GREEN,
            )
            line(15, 100, 201, 100, GREEN)
            x, y = 62, 57
            ring(x, y, 24)
            ring(x, y, 2.1)
            if not i:
                ring(x, y, 32)
                for a, b, r in [(27, 0, 1.55), (-26, 6, 1.55), (0, 28, 2.4)]:
                    ring(x + a, y + b, r)
                for ref, (a, b) in terminals().items():
                    if not ref.startswith("J1"):
                        ring(
                            x - a,
                            y + b,
                            0.8,
                            RED,
                            RED if ref.endswith(".1") else "none",
                        )
            else:
                ring(x, y, 28)
                r = 17 / 2**0.5
                for a in (-r, r):
                    for b in (-r, r):
                        ring(x + a, y + b, 5, GREEN)
                        ring(x + a * 0.84, y + b * 0.84, 0.6, RED, RED)
            for name, (a, b) in zip(
                "ACBD", [(0, 15), (15, 0), (0, -15), (-15, 0)], strict=True
            ):
                a = a if i else -a
                ring(x + a, y + b, 5)
                label(x + 1.46 * a, y + 1.46 * b, name, 8)
            lines = (
                [
                    "Comb • leads facing you",
                    "Large witness hole toward A.",
                    "Solid dot is P (counterbore).",
                    "Open dot is M.",
                    "Keep the two key pins in place.",
                    "Clear the centre before lift-off.",
                ],
                [
                    "Gap • face side up",
                    "Centre shoes on the green rings.",
                    "Red dots mark the short sides.",
                    "Put flats against the reflector.",
                    "Check 29 mm at all four rims.",
                    "Withdraw shoes radially.",
                ],
            )[i]
            for j, s in enumerate(lines):
                label(149, 80 - 9 * j, s, 10 if j == 0 else 9, GREEN if not j else INK)
            label(
                108,
                15,
                "W1G    /    assembly aid only    •    verify dimensions with gauges",
                8,
            )
            pdf.savefig(fig)


if __name__ == "__main__":
    main()
