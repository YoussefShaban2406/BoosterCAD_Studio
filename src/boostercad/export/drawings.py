"""Dimensioned coordination drawings from generated CAD, not certified fabrication drawings.
PDF A3 sheets plus individual millimetre DXFs with model-space 1:1 geometry.
Polygonal hidden-line removal uses actual BRep tessellation; curves are sampled.
Dimensions come from CAD bounds and the active generation parameters, not line sampling.
"""
from pathlib import Path
import math
import numpy as np
import cadquery as cq


def project(shapes, x, normal, origin=(0,0,0)):
    from OCP.HLRBRep import HLRBRep_PolyAlgo, HLRBRep_PolyHLRToShape
    from OCP.HLRAlgo import HLRAlgo_Projector
    from OCP.gp import gp_Ax2,gp_Pnt,gp_Dir
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.BRepLib import BRepLib
    # Move a copy into the drawing datum frame; output is in projector XY.
    comp=cq.Compound.makeCompound([s for s in shapes]).translate(tuple(-np.asarray(origin)))
    BRepMesh_IncrementalMesh(comp.wrapped,0.5,False,0.25,True)
    a=HLRBRep_PolyAlgo();a.Load(comp.wrapped)
    a.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(),gp_Dir(*normal),gp_Dir(*x))));a.Update()
    h=HLRBRep_PolyHLRToShape();h.Update(a)
    lines=[]
    for fn in ('VCompound','OutLineVCompound','Rg1LineVCompound'):
        obj=getattr(h,fn)()
        if obj.IsNull():continue
        BRepLib.BuildCurves3d_s(obj)
        for e in cq.Shape.cast(obj).Edges():
            p,q=e.startPoint(),e.endPoint();line=[(p.x,p.y),(q.x,q.y)]
            if math.dist(*line)>1e-7:lines.append(line)
    if not lines:raise ValueError('No visible projected geometry')
    # exact BRep bounding box in the view frame (not a mesh measurement)
    frame=cq.Plane(origin=(0,0,0),xDir=tuple(x),normal=tuple(normal))
    bb=comp.moved(cq.Location(frame).inverse).BoundingBox()
    return {'lines':lines,'bounds':(bb.xmin,bb.ymin,bb.xmax,bb.ymax)}


def view(shapes,title,x,normal,origin=(0,0,0),dims=True):
    return dict(project(shapes,x,normal,origin),title=title,dims=dims)


def make_sheets(plan,built):
    """Three orthographic views and isometric; separate actual header and formed base sheets."""
    if not built:raise ValueError('Generate booster first')
    row=np.array(plan.row_dir,float);up=np.array([0.,0.,1.]);cross=np.cross(up,row)
    if abs(row@up)>1e-6:raise ValueError('Horizontal pump row required for drawing datums')
    shapes=[s for _,_,s in built]
    iso=row-cross+up;iso=iso/np.linalg.norm(iso);ix=np.cross(up,iso);ix=ix/np.linalg.norm(ix)
    # Front looks from -cross, giving row horizontal and up vertical.
    yield ('GA','General arrangement',[view(shapes,'FRONT / row elevation',row,-cross),view(shapes,'TOP / plan',row,up),view(shapes,'END / cross elevation',cross,row),view(shapes,'ISOMETRIC',ix,iso,dims=False)],['Overall dimensions are CAD extents. Orthographic views individually scaled; view directions labelled.','Pump pitch: %.2f mm | Pumps: %d | All dimensions in mm.'%(plan.pitch_mm,len(plan.pump_offsets)),'Visible lines: polygonal HLR (0.5 mm mesh setting); no hidden lines. Not a manufacturing release.'],[])
    for part in plan.parts:
        if part.kind not in ('header','folded_base'):continue
        ss=[s for p,_,s in built if p.name==part.name]
        if not ss:raise ValueError('Missing generated geometry: '+part.name)
        p=part.params;origin=part.origin
        if part.kind=='header':
            axis=np.array(part.axis);ex=np.array(part.xdir);ey=np.cross(axis,ex)
            rows=[]
            for i,(pt,d,dia) in enumerate(p['cuts'],1):
                station=float((np.array(pt)-origin)@axis); direction=-np.array(d); angle=math.degrees(math.atan2(direction@ey,direction@ex))%360
                rows.append((str(i),f'{station:.2f}',f'{dia:.2f}',f'{angle:.2f}'))
            yield (part.name,part.name.replace('_',' '),[view(ss,'ELEVATION / local +X outward',axis,ex,origin),view(ss,'ELEVATION / local +Y outward',axis,ey,origin),view(ss,'END / local axis',ex,axis,origin)], [f"Pipe OD {p['od']:.2f} | wall {p['wall']:.2f} | straight length {p['length']:.2f} mm",'Station zero = connection-end centre; station increases along header axis.', 'Clock angle: entry side from local +X toward +Y, viewed along the negative header axis. Confirm weld/branch details; no cutting release.',f"Local +X={tuple(round(float(v),3) for v in ex)}; +Y={tuple(round(float(v),3) for v in ey)}; axis={part.axis}"], [('Opening','Station mm','Cutter dia mm','Entry angle deg')]+rows)
        else:
            x=np.array(part.xdir);z=np.array(part.axis);y=np.cross(z,x)
            rows=[(str(i),f'{a:.2f}',f'{b:.2f}',f'{d:.2f}') for i,(a,b,d) in enumerate(p['holes'],1)]
            yield ('Chassis','Folded chassis - formed condition',[view(ss,'TOP / deck drilling',x,z,origin),view(ss,'SIDE / fold depth',x,-y,origin),view(ss,'END / formed section',y,x,origin)], [f"Formed L {p['length']:.2f} | W {p['width']:.2f} | depth {p['depth']:.2f} mm",f"Sheet {p['thickness']:.2f} | inside radius {p['bend_radius']:.2f} mm | {p['material']}",'Hole coordinates relative to deck origin: X along row; Y across deck.','No flat pattern: bend allowance, material and tooling not verified. No weld or load approval.'], [('Hole','X mm','Y mm','Dia mm')]+rows)


def _safe(s):return ''.join(c if c.isalnum() or c in '-_' else '_' for c in s)


def _dim_segments(v,offset):
    a,b,c,d=v['bounds'];o=offset
    return [([(a,b),(a,b-o*1.3)],None), ([(c,b),(c,b-o*1.3)],None), ([(a,b-o),(c,b-o)],( (a+c)/2,b-o*1.25,f'{c-a:.2f}')), ([(a,b),(a-o*1.3,b)],None), ([(a,d),(a-o*1.3,d)],None), ([(a-o,b),(a-o,d)],(a-o*1.2,(b+d)/2,f'{d-b:.2f}'))]


def _pdf_view(c,v,x,y,w,h):
    a,b,e,f=v['bounds']; scale=min((w-35)/max(e-a,1),(h-28)/max(f-b,1)); ox=x+23-a*scale;oy=y+17-b*scale
    c.setFillColorRGB(.1,.15,.22);c.setFont('Helvetica-Bold',8);c.drawString(x+3,y+h-10,v['title']);c.setFont('Helvetica',7);c.drawRightString(x+w-3,y+h-10,f'1:{2.834645669/scale:.2f} (approx.)')
    c.setStrokeColorRGB(.15,.2,.25);c.setLineWidth(.35);path=c.beginPath()
    for line in v['lines']:
        path.moveTo(ox+line[0][0]*scale,oy+line[0][1]*scale);path.lineTo(ox+line[1][0]*scale,oy+line[1][1]*scale)
    c.drawPath(path)
    if v['dims']:
        c.setStrokeColorRGB(.12,.35,.55);c.setFillColorRGB(.12,.35,.55);c.setLineWidth(.45);c.setFont('Helvetica',7)
        for line,label in _dim_segments(v,9/scale):
            (x1,y1),(x2,y2)=line;c.line(ox+x1*scale,oy+y1*scale,ox+x2*scale,oy+y2*scale)
            if label:
                tx,ty,t=label
                if abs(x2-x1)<1e-9:
                    c.saveState();c.translate(ox+tx*scale-2,oy+ty*scale);c.rotate(90);c.drawCentredString(0,0,t);c.restoreState()
                else:c.drawCentredString(ox+tx*scale,oy+ty*scale-4,t)
                for px,py in line:c.line(ox+px*scale-2,oy+py*scale-2,ox+px*scale+2,oy+py*scale+2)


def _write_dxf(path,v):
    import ezdxf
    doc=ezdxf.new('R2013');doc.units=4;doc.header['$MEASUREMENT']=1
    doc.layers.new('VISIBLE',dxfattribs={'color':7});doc.layers.new('DIMENSIONS',dxfattribs={'color':4});doc.layers.new('NOTES',dxfattribs={'color':2})
    m=doc.modelspace();a,b,c,d=v['bounds'];o=max(c-a,d-b,1)*.035;th=max(o*.45,1)
    for line in v['lines']:m.add_line(*line,dxfattribs={'layer':'VISIBLE'})
    if v['dims']:
        for line,label in _dim_segments(v,o):
            m.add_line(*line,dxfattribs={'layer':'DIMENSIONS'})
            if label:
                x,y,t=label;m.add_text(t,dxfattribs={'layer':'DIMENSIONS','height':th,'insert':(x,y),'rotation':90 if abs(line[0][0]-line[1][0])<1e-9 else 0})
    m.add_text('DRAFT - coordination only | mm | '+v['title'],dxfattribs={'layer':'NOTES','height':th,'insert':(a,d+o)})
    doc.set_modelspace_vport(max(d-b,1)*1.4,center=((a+c)/2,(b+d)/2));doc.saveas(path)


def export_drawings(plan,built,directory,validation_status='NOT VALIDATED'):
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A3,landscape
    import csv
    out=Path(directory);out.mkdir(parents=True,exist_ok=True)
    pdf=out/'Booster_Drawings_DRAFT.pdf';c=canvas.Canvas(str(pdf),pagesize=landscape(A3));c.setTitle('BoosterCAD - Coordination Drawings');c.setAuthor('BoosterCAD Studio');W,H=landscape(A3);pages=0
    def header(title,sub=''):
        c.setStrokeColorRGB(.22,.29,.38);c.rect(22,22,W-44,H-44);c.setFont('Helvetica-Bold',18);c.setFillColorRGB(.12,.18,.26);c.drawString(36,H-49,title);c.setFont('Helvetica',9);c.drawString(36,H-64,sub);c.setFillColorRGB(.65,.12,.12);c.setFont('Helvetica-Bold',10);c.drawRightString(W-36,H-48,'DRAFT - NOT FOR FABRICATION');c.setFillColorRGB(.12,.18,.26);c.setFont('Helvetica',8);c.drawString(36,35,'BoosterCAD Studio | Generated CAD coordination | mm | Validation: '+validation_status);c.drawRightString(W-36,35,f'Sheet {pages+1}')
    for key,title,views,notes,table in make_sheets(plan,built):
        header(title,'Model-derived views | visible outlines only | not a controlled manufacturer drawing')
        for i,v in enumerate(views):
            _pdf_view(c,v,35+(i%2)*(W-70)/2,155+(1-i//2)*(H-240)/2,(W-70)/2-8,(H-240)/2-10)
            _write_dxf(out/f'{_safe(key)}_{i+1}.dxf',v)
        c.setFont('Helvetica',9);c.setFillColorRGB(.12,.18,.26)
        for i,n in enumerate(notes):c.drawString(36,130-13*i,n)
        if table:c.drawString(36,65,'Coordinate schedule on following sheet and in accompanying CSV.')
        c.showPage();pages+=1
        if table:
            with open(out/f'{_safe(key)}_coordinates.csv','w',newline='',encoding='utf-8') as f:csv.writer(f).writerows(table)
            for start in range(1,len(table),32):
                header(title+' - coordinate schedule','Coordinates from active CAD generation parameters; verify before manufacture.')
                for i,r in enumerate([table[0]]+table[start:start+32]):
                    y=H-95-i*19;c.setFont('Helvetica-Bold' if i==0 else 'Helvetica',10);c.setFillColorRGB(.12,.18,.26)
                    if i==0:c.setStrokeColorRGB(.5,.6,.7);c.line(36,y-5,W-36,y-5)
                    for j,t in enumerate(r):c.drawString(45+j*(W-90)/len(r),y,str(t))
                c.showPage();pages+=1
    c.save();return pdf
