"""End-to-end headless pipeline used by both the GUI and the CLI.
STATUS: written, NEVER EXECUTED in authoring session (needs CadQuery)."""
from __future__ import annotations
from pathlib import Path
import copy
import numpy as np
from boostercad.assembly.planner import PumpInfo, plan_booster, load_components
from boostercad.core.models import EngineeringError
from boostercad.engineering.pipe_catalogue import PipeCatalogue
from boostercad.assembly import orientation
from boostercad.interfaces.port_detection import detect_ports, load_flange_table


class PumpImport:
    def __init__(self, path):
        from boostercad.geometry import step_reader as sr
        self.path = Path(path)
        wp = sr.import_step(path)
        self.shape = wp.val()
        self.solids = sr.solids_of(wp)
        self.surface_only = len(self.solids) == 0
        bb = self.shape.BoundingBox()
        self.bbox = ((bb.xmin, bb.ymin, bb.zmin), (bb.xmax, bb.ymax, bb.zmax))
        self.size = (bb.xlen, bb.ylen, bb.zlen)
        self.cyls, self.planes = sr.extract_descriptors(self.solids or [self.shape])
        self.center = tuple((a + b) / 2 for a, b in zip(self.bbox[0], self.bbox[1]))
        self.debug = []
        self.import_note = sr.LAST_IMPORT_NOTE
        self.ports = detect_ports(self.cyls, self.planes, body_center=self.center, debug=self.debug)
        self._orig = (self.shape, self.bbox, self.center, copy.deepcopy(self.ports))
        self.rotation = None
        self.faces = None

    def orient(self, up):
        """Rotate the imported pump (and its ports) so `up` becomes +Z. Always starts from the as-imported state."""
        self.shape, self.bbox, self.center, ports = self._orig[0], self._orig[1], self._orig[2], copy.deepcopy(self._orig[3])
        rot = orientation.rotation_to_z(up)
        self.rotation = rot
        if rot:
            import cadquery as cq
            axis, deg = rot
            self.shape = self._orig[0].rotate(cq.Vector(0, 0, 0), cq.Vector(*axis), deg)
            orientation.orient_ports(ports, axis, deg)
            self.bbox = orientation.rotate_bbox(self._orig[1], axis, deg)
            self.center = tuple((a + b) / 2 for a, b in zip(*self.bbox))
        self.ports = ports
        self.faces = None
        return self.ports

    def guess_up(self, si, di):
        ports = self._orig[3]
        return orientation.guess_up(ports[si], ports[di], self._orig[1])

    def summary(self):
        lines = [self.import_note]
        lines += [f"Imported {self.path.name}: {len(self.solids)} solid(s)"
                 + (" (SURFACE-ONLY model: analytic port detection unreliable)" if self.surface_only else ""),
                 f"Overall size {self.size[0]:.1f} x {self.size[1]:.1f} x {self.size[2]:.1f} (file units)"]
        for i, p in enumerate(self.ports):
            kind = {"thread": f"USER-CONFIRMED THREAD {p.thread} ({p.thread_gender or 'gender unknown'})",
                    "thread_candidate": "POSSIBLE THREAD (diameter only)",
                    "plain_candidate": "POSSIBLE NOZZLE (OD only)",
                    "flange_candidate": "UNCLASSIFIED FLANGE-LIKE PATTERN",
                    "unclassified": "UNCLASSIFIED GEOMETRY",
                    "plain": "USER-CONFIRMED PLAIN END",
                    "flange": "STANDARD FLANGE DRILLING MATCH"}.get(p.kind, "UNCLASSIFIED GEOMETRY")
            recognised = ""
            if p.nominal_matches:
                m = p.nominal_matches[0]
                recognised = f"candidate={m.get('standard')} {m.get('pn')} {m.get('match_status')} issues={m.get('issues')}"
            lines.append(f"Port[{i}] {kind} centre={tuple(round(x,1) for x in p.center)} out={tuple(round(x,2) for x in p.outward_normal)} "
                         f"PCD={p.pcd_mm:.1f} {p.hole_count}xD{p.hole_dia_mm:.1f} bore={p.bore_dia_mm:.1f} OD={p.flange_od_mm} "
                         f"suggested DN={p.suggested_dn} {recognised} {p.notes}")
        lines += ["  detector: " + d for d in self.debug]
        lines.append(f"Detected {len(self.ports)} possible interface(s). Select suction and delivery from the detected ports.")
        if self.surface_only:
            lines.append("CAUTION: Surface-only STEP has no closed solids; interface detection may be limited.")
        if not self.ports:
            lines.append("No possible interfaces were detected in this STEP file.")
        return lines


def generate(imp: PumpImport, suction, delivery, flow, duty, standby, design=None):
    cat, fl, comp = PipeCatalogue.load(), load_flange_table(), load_components()
    from boostercad.assembly.connections import mounting_faces
    bb=imp.shape.BoundingBox()
    lo,hi=(bb.xmin,bb.ymin,bb.zmin),(bb.xmax,bb.ymax,bb.zmax)
    from boostercad.assembly.folded_chassis import mounting_holes
    pump = PumpInfo(imp.path.stem, lo,hi,mounting_faces(imp.shape,lo[2]),mounting_holes(imp.shape,lo[2]))
    # Saved automatic port records from earlier releases may still contain the
    # shoulder datum. Re-match against current oriented geometry. Manual user
    # picks remain untouched; never substitute another ambiguous port.
    from boostercad.geometry.step_reader import extract_descriptors
    cyls, planes = extract_descriptors(imp.shape.Solids() or [imp.shape])
    measured = detect_ports(cyls,planes,body_center=imp.center)
    def refresh(port):
        if port.source != 'holes' or port.kind not in ('flange', 'flange_candidate'): return port
        n=np.array(port.outward_normal); old=np.array(port.center)
        matches=[]
        for q in measured:
            delta=np.array(q.center)-old
            if q.kind in ('flange', 'flange_candidate') and q.source=='holes' and np.dot(q.outward_normal,n)>.999 and abs(q.pcd_mm-port.pcd_mm)<.5 and q.hole_count==port.hole_count and np.linalg.norm(delta-n*np.dot(delta,n))<1 and abs(delta@n)<40:
                matches.append(q)
        if len(matches)!=1:
            raise EngineeringError('Saved automatic flange no longer uniquely matches current pump geometry; confirm port again.')
        q=matches[0]; q.confirmed_dn=port.confirmed_dn; q.detected_dn=getattr(port, "detected_dn", None); q.role=port.role
        # Keep user-selected frame and bolt-hole phase consistent by using the
        # detector's own complete frame, not mixing axes from different records.
        port.__dict__.update(q.__dict__)
        return port
    suction, delivery = refresh(suction),refresh(delivery)
    record = None
    if getattr(design, "valve_record", None):
        from boostercad.assembly.valve_records import load_record
        record = load_record(design.valve_record)
    plan = plan_booster(pump, suction, delivery, flow, duty, standby, cat, fl, comp, design, record)
    from boostercad.interfaces.workflow import grundfos_outlet_dn
    odn = grundfos_outlet_dn(imp.path.stem)
    if odn is not None:
        if odn == delivery.confirmed_dn:
            plan.notes.append(f"Pump file name '{imp.path.stem}': Grundfos type key gives outlet DN{odn}, matching the delivery DN{delivery.confirmed_dn}.")
        else:
            plan.warnings.append(f"Pump file name '{imp.path.stem}': Grundfos type key gives outlet DN{odn}, but the delivery is DN{delivery.confirmed_dn}. "
                                 "Check the port selection and DN against the pump datasheet.")
    from boostercad.assembly.fitup import resolve
    asm, built = resolve(plan, imp.shape)   # build + fit-up moves (bolts turned round, levers turned away)
    from boostercad.validation.checks import audit_bolted_joints, BOLT_AUDIT
    for f in audit_bolted_joints(plan):
        (plan.warnings.append(BOLT_AUDIT + f.text) if f.severity == "ERROR" else plan.notes.append(f.text))
    return plan, asm, built

