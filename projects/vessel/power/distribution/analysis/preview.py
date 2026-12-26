"""Pair front and rear KiCad renders for each editable project using KiCad Python."""

from PIL import Image
from circuit import OUT, TMP


def main():
    """Write a 1300 by 650 pixel preview beside each full-size render pair."""
    for folder in (OUT, TMP / "12S8P/projects/vessel/power/distribution/cad"):
        pair = Image.new("RGB", (1300, 650), "white")
        for i, face in enumerate(("top", "bottom")):
            with Image.open(folder / (face + ".png")) as im:
                pair.paste(
                    im.resize((650, 650), Image.Resampling.LANCZOS), (650 * i, 0)
                )
        pair.save(folder / "Preview.png")


if __name__ == "__main__":
    main()
