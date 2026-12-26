# SV Blue Dog

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="ink/blue-dog-white.svg">
  <img src="blue-dog.svg" width="184" alt="Ozzy under the North Star, above two waves.">
</picture>

[Brand guide and print proof](Blue-Dog-Brand-Guide.pdf) · [Sticker designs and ordering notes](stickers/README.md) · [Ozzy’s story](../docs/restarting-sv-blue-dog.md)

Ozzy has a **light coat, dark eye patch, light eye and dark nose**. The paper drawing adds a blue outline around the coat and tongue. The silhouette on blue lets the background supply his markings. Changing the ink color of a single drawing would reverse them.

## Pick the artwork

| Design | Suggested print width | White paper | Blue panel included | White ink on blue material |
| --- | --- | --- | --- | --- |
| Primary | 18 mm or wider | [SVG](blue-dog.svg) · [PDF](print/blue-dog.pdf) | [SVG](blue-dog-on-blue.svg) · [PDF](print/blue-dog-on-blue.pdf) | [SVG](ink/blue-dog-white.svg) |
| Small | 10 mm to under 18 mm | [SVG](blue-dog-small.svg) · [PDF](print/blue-dog-small.pdf) | [SVG](blue-dog-small-on-blue.svg) · [PDF](print/blue-dog-small-on-blue.pdf) | [SVG](ink/blue-dog-small-white.svg) |
| Extended PD1 | 80 mm or wider | [SVG](blue-dog-wide.svg) · [PDF](print/blue-dog-wide.pdf) | [SVG](blue-dog-wide-on-blue.svg) · [PDF](print/blue-dog-wide-on-blue.pdf) | [SVG](ink/blue-dog-wide-white.svg) |

![Extended Blue Dog logo on blue with the solar bearing scale and four waves on each side](blue-dog-wide-on-blue.svg)

For a normal printer and white stock, choose the paper artwork or the version with a blue panel. The files in `ink/` have white shapes on transparency. On blue stock, ask the printer to assign those shapes to opaque white ink. Confirm the white plate on a proof.

The PDFs contain vector paths. Their default artwork widths are 36 mm, 12 mm and 120 mm respectively. The blue panels add a margin on each side. Page 4 of the guide has smaller samples and a 50 mm scale check. Print that page at 100% to set a practical minimum for a particular printer and stock.

## Set the name beside the mark

Write **SV Blue Dog** in Georgia Bold with body copy in Segoe UI or the system sans serif. Use the drawn capitals on the extended mark and stickers. For spacing, divide the width of the central symbol by eight. Leave that much space between the mark and name and around the complete design. Keep the proportions, direction of the gaze and relative placement of the star and waves.

Use River blue `#145B90` for the primary mark, Navy `#163B5A` for headings and white `#FFFFFF` for the light coat. These are sRGB references. Proof the actual ink on the intended stock. The sticker series uses a deeper blue `#0A3555` and small gold accents `#FFB534`.

## Hardware references

The [original W1 Rev F artwork](reference/board.svg) shows the silkscreen geometry on a dark field. The [shared KiCad footprint](../libraries/kicad/BlueDog.pretty/BlueDog_18mm.kicad_mod) and [W1G footprint](../projects/vessel/sensors/wind/cad/up/Wind.pretty/BlueDog_W1G.kicad_mod) remain the sources for fabrication.

The [PD1 rear silkscreen](../projects/vessel/power/distribution/cad/bottom.png) adds a solar bearing scale with 61 ticks and four mirrored river lines. The extended drawing follows the [board layout](../projects/vessel/power/distribution/analysis/board.py) and preserves its long tick every 15 degrees. The lettering uses paths so the printer needs no font. Part numbers, revision and service text belong on the hardware.

The site build copies the primary paper SVG for the masthead and the small blue panel for the browser icon. When editing, keep the white and paper drawings paired, update their extended versions, and check the PDF and sticker proofs at actual size.
