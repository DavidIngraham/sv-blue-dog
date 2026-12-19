"""KiCad 10 engineering stack shared by PD1 and S1, pending supplier confirmation."""


def finish(file):
    """Set the six-layer stack, ENIG, via capping and mask in a new board file."""
    stack = '(stackup (layer "F.SilkS" (type "Top Silk Screen")(color "White"))(layer "F.Paste"(type "Top Solder Paste"))(layer "F.Mask"(type "Top Solder Mask")(color "#102D4AF7")(thickness 0.01))'
    for i, name in enumerate(("F", "In1", "In2", "In3", "In4", "B")):
        stack += f'(layer "{name}.Cu"(type "copper")(thickness 0.035))'
        if i < 5:
            thick = [0.12, 0.38, 0.37, 0.38, 0.12][i]
            stack += f'(layer "dielectric {i + 1}"(type "{"prepreg" if i % 2 == 0 else "core"}")(thickness {thick})(material "FR4")(epsilon_r 4.5)(loss_tangent 0.02))'
    stack += '(layer "B.Mask"(type "Bottom Solder Mask")(color "#102D4AF7")(thickness 0.01))(layer "B.Paste"(type "Bottom Solder Paste"))(layer "B.SilkS"(type "Bottom Silk Screen")(color "White"))(copper_finish "ENIG"))'
    data = file.read_text(encoding="utf-8")
    if "(stackup" in data:
        if "#102D4A" not in data:
            raise ValueError("Review the modified manufacturer stack first")
        return
    file.write_text(
        file.read_text(encoding="utf-8")
        .replace("(setup", "(setup " + stack, 1)
        .replace("(capping no)", "(capping yes)")
        .replace("(filling no)", "(filling yes)"),
        encoding="utf-8",
    )
