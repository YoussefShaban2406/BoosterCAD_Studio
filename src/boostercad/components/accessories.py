"""Accessory envelopes built only from datasheet values."""
from boostercad.geometry.cadutil import cylinder


def vessel(p):
    """Vessel ENVELOPE: a plain cylinder of the datasheet diameter D and overall height H (z=0 at the bottom).
    Domes, legs and the air valve are not modelled because the datasheet table gives only D and H."""
    if p.get("family") == "GWS PressureWave":
        from boostercad.components.gws_vessel import build
        return build(p)
    return [("Legacy_Zilmet_Envelope", cylinder(p["D"] / 2, p["H"], 0.0))]
