"""Shared pin identity checks for KiCad XML exports."""

import xml.etree.ElementTree as ET


def read_netlist(path):
    """Return pad nets and omitted references from a KiCad XML netlist."""
    root = ET.parse(path)
    pins = {}
    for net in root.findall("nets/net"):
        for pad in net.findall("node"):
            key = pad.get("ref"), int(pad.get("pin"))
            assert key not in pins, key
            pins[key] = net.get("name").lstrip("/")
    return pins, {
        p.get("ref")
        for p in root.findall("components/comp")
        if p.find("property[@name='dnp']") is not None
    }
