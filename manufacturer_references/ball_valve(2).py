"""Reconstructed 1/4-18 NPT lever ball valve ENGINEERING STUDY.

This is not a production valve. External sizing is informed by user reference
STEP; all unverified internals and NPT crest/root truncation need engineering
review, calibration, and testing. No 'PN16 compliant' claim is made.
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import math
import json
import cadquery as cq

REFERENCE_FILE = '47865K21_Brass Body On-Off Valve.STEP'

@dataclass(frozen=True)
class BallValveParameters:
    nps_inch: float = .25
    target_design_pressure_bar: float = 16.0
    length_mm: float = 44.98  # observed STEP body Z bounding span, nominal
    outside_width_mm: float = 25.0  # observed overall STEP X bounding span
    npt_pitch_mm: float = 25.4/18
    npt_taper_diameter_per_length: float = 1/16
    npt_engagement_model_mm: float = 10.2  # approx useful thread length, needs gaging
    npt_minor_radius_at_face_mm: float = 6.1 # PROVISIONAL, not NPT gauge plane size
    valve_ball_diameter_mm: float = 15.6 # preliminary, unverified
    flow_bore_diameter_mm: float = 7.8 # preliminary, unverified
    valve_seat_outer_diameter_mm: float = 12.7 # preliminary, unverified

    def verify(self):
        if self.nps_inch != .25: raise ValueError('Only 1/4-18 NPT reference geometry is implemented.')
        if self.target_design_pressure_bar != 16.0: raise ValueError('Study presently scoped to a 16-bar target.')
        if self.npt_engagement_model_mm <= 0 or self.npt_engagement_model_mm >= self.length_mm / 3: raise ValueError('Unworkable thread length')
        if self.valve_ball_diameter_mm < self.flow_bore_diameter_mm+4: raise ValueError('Ball sphere diameter incompatible with bore')


def make_female_npt_thread_cut(params: BallValveParameters) -> cq.Shape:
    """True 3-D HELICAL, conically tapered thread CUTTER. Not ASME gage qualified.

    Local Z: 0 at the port face, +Z into the body. Diametral taper is 1:16.
    Truncated 60-degree *study* profile, not a production NPT profile.
    """
    pitch=params.npt_pitch_mm
    height=params.npt_engagement_model_mm
    r=params.npt_minor_radius_at_face_mm
    helix=cq.Wire.makeHelix(pitch,height,r,angle=-math.degrees(math.atan(1/32)))
    profile=(cq.Workplane('XZ').polyline([
        (r-0.08,-0.45*pitch),
        (r+1.0,-0.05*pitch),
        (r+1.0, 0.05*pitch),
        (r-0.08, 0.45*pitch),
    ]).close())
    return profile.sweep(helix,isFrenet=True).val()


def cylinder(radius,length,point,direction=(0,0,1)):
    return cq.Solid.makeCylinder(radius,length,cq.Vector(*point),cq.Vector(*direction))


def build_study(params: BallValveParameters = BallValveParameters()) -> dict[str,cq.Shape]:
    params.verify()
    h=params.length_mm/2
    # External ENVELOPE informed by reference STEP, not a cast tooling drawing.
    center=cylinder(params.outside_width_mm/2,24,(0,0,-12))
    left=cq.Workplane('XY').polygon(6,params.outside_width_mm).extrude(h-11).translate((0,0,-h)).val()
    right=cq.Workplane('XY').polygon(6,params.outside_width_mm).extrude(h-11).translate((0,0,11)).val()
    neck=cylinder(7.5,18,(0,9,0),(0,1,0))
    cap=cylinder(5.5,4,(0,27,0),(0,1,0))
    body=center.fuse(left).fuse(right).fuse(neck).fuse(cap)
    # Pressure cavity, seats and stem access: preliminary dimensions.
    body=body.cut(cq.Solid.makeSphere(8.25))
    body=body.cut(cylinder(3.95,params.length_mm+2,(0,0,-h-1)))
    for sign in (-1,1):
        # Sliding seat pocket, 4.1 mm long
        z=5.6 if sign>0 else -9.7
        body=body.cut(cylinder(6.45,4.1,(0,0,z)))
    body=body.cut(cylinder(2.65,28,(0,4.0,0),(0,1,0)))
    body=body.cut(cylinder(3.5,7,(0,24,0),(0,1,0)))
    # Two genuinely helical, tapering NPT CUTS plus matching conical pilot.
    thread=make_female_npt_thread_cut(params)
    depth=params.npt_engagement_model_mm
    cone=cq.Solid.makeCone(params.npt_minor_radius_at_face_mm,
        params.npt_minor_radius_at_face_mm-depth/32,depth)
    for sign in (-1,1):
        if sign<0:
            cutter=thread.translate((0,0,-h))
            pilot=cone.translate((0,0,-h))
        else:
            cutter=thread.rotate((0,0,0),(1,0,0),180).translate((0,0,h))
            pilot=cone.rotate((0,0,0),(1,0,0),180).translate((0,0,h))
        body=body.cut(pilot).cut(cutter)

    radius=params.valve_ball_diameter_mm/2
    ball=cq.Solid.makeSphere(radius)
    ball=ball.cut(cylinder(params.flow_bore_diameter_mm/2,22,(0,0,-11)))
    # Stem drive slot — rounded/torque fit NOT verified.
    slot=cq.Solid.makeBox(2.9,4,2.1,cq.Vector(-1.45,5.6,-1.05))
    ball=ball.cut(slot)
    seats=[]
    for i,z in enumerate((-9.7,5.6)):
        seat=cylinder(params.valve_seat_outer_diameter_mm/2,4.1,(0,0,z))
        seat=seat.cut(cylinder(3.95,5,(0,0,z-.4)))
        seat=seat.cut(cq.Solid.makeSphere(radius+0.04))
        seats.append(seat)
    stem=cylinder(2.50,25.9,(0,8.1,0),(0,1,0))
    # Small isolated tang located inside drive-slot clearance, not fused ball.
    tang=cq.Solid.makeBox(2.7,2.3,1.9,cq.Vector(-1.35,5.8,-.95))
    stem=stem.fuse(tang)
    packing=cylinder(3.4,3.8,(0,24,0),(0,1,0)).cut(cylinder(2.54,4,(0,23.9,0),(0,1,0)))
    # Lever above bonnet; actual grip shape in reference is proprietary.
    lever=cq.Solid.makeBox(12,2,57,cq.Vector(-6,33,-50))
    lever=lever.fuse(cq.Solid.makeBox(17,5,40,cq.Vector(-8.5,34,-81)))
    lever=lever.cut(cylinder(2.6,5,(0,32,0),(0,1,0)))

    parts={
        'Brass_body_with_two_modeled_NPT_threads':body,
        'Brass_ball_STUDY':ball,
        'PTFE_seat_inlet_STUDY':seats[0],
        'PTFE_seat_outlet_STUDY':seats[1],
        'Stem_STUDY':stem,
        'Stem_packing_STUDY':packing,
        'Handle_STUDY':lever,
    }
    for key,solid in parts.items():
        if not solid.isValid() or len(solid.Solids()) != 1:
            raise RuntimeError(f'Invalid generated component: {key}')
    return parts


def make_assembly(parts):
    assembly=cq.Assembly(name='PN16_Ball_Valve_UNQUALIFIED_STUDY')
    palette=[(0.79,0.53,0.17),(0.81,0.73,0.56),(0.86,0.86,0.82),(0.86,0.86,0.82),(0.67,0.69,0.72),(0.27,0.28,0.31),(0.16,0.39,0.72)]
    for i,(name,shape) in enumerate(parts.items()):
        assembly.add(shape,name=name,color=cq.Color(*palette[i]))
    return assembly


def export_study(folder,params=BallValveParameters()):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    parts=build_study(params)
    assembly=make_assembly(parts)
    assembly.save(str(folder/'PN16_Ball_Valve_UNQUALIFIED_STUDY.stp'),exportType='STEP')
    for name,part in parts.items():
        cq.exporters.export(part,str(folder/(name+'.stp')),exportType='STEP')
    review={
        'reference_file':REFERENCE_FILE,
        'pressure_target_bar':params.target_design_pressure_bar,
        'nominal_pipe_size':'1/4 in NPS; not a measured diameter',
        'reference_thread':'female 1/4-18 NPT on both ends',
        'cad_actual_threads': True,
        'cad_thread_qualified':False,
        'manufacturing_release_permitted':False,
        'reference_external_body_span_mm': {'x':25.0,'y':43.497,'z':44.983},
        'reference_overall_bbox_mm':{'x':25.0,'y':52.222361,'z':104.564620},
        'thread_profile_status':'Modeled conical 60 degree helical profile with provisional gauge-plane and crest/root dimensions. NOT ASME B1.20.1 compliant by verification.',
        'unresolved_holds':[
            'Specify controlled NPT gauge plane, ring/plug gauging, taper, root/crest truncation and engagement length.',
            'Reference CAD has only four solids; ball, individual seats, and stem seals cannot be reconstructed as manufacturer components from it.',
            'Complete body split, retention/joining and assembly access design; current study body is a monolithic envelope.',
            'Verify brass alloy, lead restrictions, material properties, structural loads and pressure-temperature curve.',
            'Engineering stress/torque/seat contact calculations, allowable stem torque, full/reduced bore confirmation.',
            'Define seating material, elastomer seal type, gland retention, tolerances, surface finishes and 2D controlled drawings.',
            'Hydrostatic shell/seat testing, corrosion/potable water suitability and traceable factory inspection.'
        ],
        'software_checks':['each component is one valid solid','reimport CAD recommended','helical cutter was subtracted from both pipe ends']
    }
    (folder/'DESIGN_REVIEW.json').write_text(json.dumps(review,indent=2))
    return folder,parts,review

if __name__=='__main__':
    from sys import argv
    export_study(argv[1] if len(argv)>1 else 'ball_valve_output')
