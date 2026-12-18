"""What goes into the booster. Only CHOICES here - every size is looked up automatically from the verified tables.
(There are deliberately no dimension fields: the program never asks you to type a product dimension.)"""
from __future__ import annotations
from dataclasses import dataclass, asdict
from boostercad.core import config

RHS_STANDARD_SIZES = [(60.0, 60.0, 3.0), (80.0, 80.0, 4.0), (100.0, 100.0, 5.0)]   # EN 10219 section sizes; no structural verification


@dataclass
class BoosterOptions:
    # Large booster - flanged branch train (GF 039 / flanged ball, ZETKAMA, SOCLA / KSB, TVN)
    suction_isolation_valve: bool = True
    delivery_isolation_valve: bool = True
    delivery_nrv: bool = False                       # flanged delivery NRV (SOCLA 402B/402 or KSB BOA-RVK, see nrv_type)
    suction_strainer: bool = False                   # ZETKAMA Fig.821 flanged Y-strainer on every pump suction branch
    strainer_model: str = "zetkama_821"               # single flanged Y-strainer design
    strainer_pressure_class: str = "PN16"             # PN pressure or AMCO ANSI150/ANSI300
    strainer_variant: str = "A-PN16"                  # ZETKAMA Fig.821 material/pressure option
    strainer_screen_code: str = "AUTO"                 # AUTO or manufacturer screen code
    flex_suction: bool = False                       # TVN V651 flanged rubber joint next to each pump
    flex_delivery: bool = False
    isolation_valve_type: str = "auto"               # auto | butterfly | ball   (auto: Large config -> butterfly, Small -> ball)
    nrv_type: str = "auto"                           # auto | socla | ksb   (auto: SOCLA DN40-400, else KSB BOA-RVK DN15-200)
    # Small booster - threaded branch train (DACOM DJV-2B, 192 brass Y-strainer, Honeywell, SYVECO 1504)
    small_suction_isolation_valve: bool = True
    small_delivery_isolation_valve: bool = True
    small_suction_strainer: bool = False             # 192 brass Y-strainer
    delivery_nrv_small: bool = False                 # Honeywell Brass PN16 check valve
    small_flex_suction: bool = False                 # SYVECO 1504 threaded rubber joint
    small_flex_delivery: bool = False
    gaskets: bool = True                             # EN 1514-1 gaskets in flange-to-flange joints (never on wafer valves / rubber joints)
    # manifolds
    header_connection_flange: bool = True
    header_blind_flange: bool = True
    drain_valves: bool = True                        # threaded ball valve under each manifold (drains at low points)
    vessel_litres: int = 24                          # 0 = none; sizes from the vessel table
    # valve detail
    butterfly_model: str = "gf039"               # GF039 coordination (retired built-ins migrate on load)
    butterfly_config: str = "lever"                  # lever | gear | disc | normal  (needs a complete valve record; otherwise the verified body envelope)
    valve_angle_deg: float = 90.0
    valve_record: str | None = None
    allow_unverified: bool = False                   # DRAFT: generic butterfly internals only
    # Per-port overrides.  The legacy global field remains for old saved projects.
    bolt_thread_override: str | None = None
    suction_bolt_thread_override: str | None = None
    delivery_bolt_thread_override: str | None = None
    # frame
    chassis: bool = True
    mock_panel: bool = True
    chassis_rhs: tuple = (80.0, 80.0, 4.0)
    # layout design constraints (project choices, not standards)
    pump_gap_mm: float = config.PUMP_GAP_MM
    branch_stub_mm: float = config.BRANCH_STUB_MM
    delivery_spool_mm: float = config.DELIVERY_SPOOL_MM
    header_overhang_mm: float = config.HEADER_END_OVERHANG_MM

    def validate(self, threaded_ports=False):
        errs = []
        if self.butterfly_config not in config.ALLOWED_BUTTERFLY: errs.append(f"unknown butterfly option {self.butterfly_config}")
        if not (0.0 <= self.valve_angle_deg <= 90.0): errs.append("valve angle must be 0..90 degrees")
        if self.butterfly_model != "gf039": errs.append("only GF039 is available; reload legacy options to migrate")
        if self.isolation_valve_type not in ("auto", "butterfly", "ball"): errs.append("isolation valve type must be auto, butterfly or ball")
        if self.nrv_type not in ("auto", "socla", "ksb"): errs.append("non-return valve type must be auto, socla or ksb")
        from boostercad.core import fitting_data
        if self.suction_strainer:
            if self.strainer_model != "zetkama_821":
                errs.append(f"Y-strainer family {self.strainer_model!r} is not available; ZETKAMA Fig.821 is the single flanged Y-strainer design")
            elif self.strainer_variant not in fitting_data.strainer_variants(): errs.append(f"unknown ZETKAMA Fig.821 variant {self.strainer_variant}")
            elif self.strainer_screen_code not in fitting_data.strainer_screen_codes(self.strainer_variant): errs.append(f"screen code {self.strainer_screen_code} is not available for ZETKAMA {self.strainer_variant}")
        if self.vessel_litres and self.vessel_litres not in fitting_data.vessel_sizes(): errs.append(f"vessel size must be one of {fitting_data.vessel_sizes()} litres")
        return errs

    @classmethod
    def from_design(cls, d):
        o = cls()
        for k, v in dict(d or {}).items():
            if k == "pump_gap": o.pump_gap_mm = v
            elif k == "branch_stub": o.branch_stub_mm = v
            elif k == "delivery_spool": o.delivery_spool_mm = v
            elif k == "header_overhang": o.header_overhang_mm = v
            elif hasattr(o, k): setattr(o, k, tuple(v) if k == "chassis_rhs" else v)
        # Prior releases saved the Honeywell default; switch it to the requested GF model.
        # Retired built-in models are never selected again.
        # Projects saved before the separate small-booster NRV switch used one flag for both.
        d = dict(d or {})
        if "delivery_nrv_small" not in d: o.delivery_nrv_small = bool(o.delivery_nrv)
        # Projects saved before the Small/Large split used one set of switches for both trains.
        for small, shared in (("small_suction_isolation_valve", "suction_isolation_valve"), ("small_delivery_isolation_valve", "delivery_isolation_valve"),
                              ("small_suction_strainer", "suction_strainer")):
            if small not in d: setattr(o, small, bool(getattr(o, shared)))
        # (small_flex_*: older releases had no threaded joint - a threaded branch with a joint ticked could not be generated - so they stay off.)
        # The generic wafer / swing check valves were removed (no manufacturer geometry); auto picks SOCLA or KSB.
        if o.nrv_type not in ("auto", "socla", "ksb"): o.nrv_type = "auto"
        # Alternative Y-strainer families were removed; ZETKAMA Fig.821 is the only flanged design.
        if o.strainer_model != "zetkama_821": o.strainer_model = "zetkama_821"
        if o.butterfly_model in ("honeywell", "honeywell_legacy", "envelope", "draft", "datasheet"): o.butterfly_model = "gf039"
        return o

    def to_dict(self): return asdict(self)
