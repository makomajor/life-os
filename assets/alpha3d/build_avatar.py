"""Build ALPHA's original, fully volumetric low-poly portrait bust as a self-contained GLB.

Python standard library only. Coordinates are metres, +Y up, +Z looking forward.
The model is authored geometry, not a photograph projected onto a plane.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import random
import struct

ROOT = Path(__file__).resolve().parent
RNG = random.Random(20261121)
MATERIALS = []
PARTS = []


def material(name, rgb, roughness=.94, metallic=0, alpha=1):
    result = dict(name=name, pbrMetallicRoughness=dict(
        baseColorFactor=[*rgb, alpha], metallicFactor=metallic, roughnessFactor=roughness))
    if alpha < 1:
        result.update(alphaMode='BLEND', doubleSided=True)
    MATERIALS.append(result)
    return len(MATERIALS)-1


SKIN = [material('skin_ochre', [.57,.315,.17]),
        material('skin_warm_plane', [.62,.365,.205]),
        material('skin_shadow_plane', [.515,.272,.147]),
        material('skin_high_plane', [.655,.388,.23])]
LEATHER = [material('oxblood_leather', [.33,.036,.024], .74),
           material('leather_light', [.43,.058,.034], .72),
           material('leather_dark', [.215,.021,.018], .84),
           material('leather_edge', [.51,.092,.047], .72)]
HAIR = [material('brown_hair', [.125,.057,.021]),
        material('hair_warm_plane', [.205,.098,.035]),
        material('hair_sun_plane', [.29,.15,.055]),
        material('hair_shadow', [.074,.032,.014])]
SHIRT = material('cream_vintage_shirt', [.70,.575,.36])
SHIRT_LIGHT = material('shirt_collar_plane', [.83,.70,.46])
PATTERN = material('shirt_rust_pattern', [.32,.115,.066])
LIPS = material('lips_muted', [.36,.14,.082])
STUBBLE = material('stubble', [.255,.15,.082])
EYE = material('eye_ivory', [.59,.54,.41])
IRIS = material('eye_brown', [.087,.058,.029])
FRAME = material('glasses_aged_metal', [.34,.285,.20], .48, .6)
LENS = material('red_tinted_lenses', [.32,.021,.018], .43, .12, .82)
SEAM = material('jacket_seam', [.135,.014,.013], .9)
BUTTON = material('aged_brass', [.28,.20,.10], .62, .4)


def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def normal(a,b,c):
    v = cross(sub(b,a),sub(c,a)); size=math.sqrt(dot(v,v))
    return tuple(n/size for n in v) if size>1e-12 else None
def mean(points): return tuple(sum(p[i] for p in points)/len(points) for i in range(3))


def triangulate(points):
    """Ear-clip a concave polygon in its dominant plane, retaining its winding."""
    n=[0.,0.,0.]
    for a,b in zip(points,points[1:]+points[:1]):
        n[0]+=(a[1]-b[1])*(a[2]+b[2]);n[1]+=(a[2]-b[2])*(a[0]+b[0]);n[2]+=(a[0]-b[0])*(a[1]+b[1])
    drop=max(range(3),key=lambda i:abs(n[i]));axes=[i for i in range(3) if i!=drop]
    p=[(v[axes[0]],v[axes[1]])for v in points]
    area=sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(p,p[1:]+p[:1]))
    if abs(area)<1e-14:return []
    direction=1 if area>0 else -1
    def turn(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    remaining=list(range(len(p)));result=[]
    while len(remaining)>3:
        found=False
        for i,b in enumerate(remaining):
            a=remaining[i-1];c=remaining[(i+1)%len(remaining)]
            if turn(p[a],p[b],p[c])*direction<=1e-13:continue
            inside=False
            for k in remaining:
                if k in (a,b,c):continue
                if all(turn(p[u],p[v],p[k])*direction>=-1e-13 for u,v in ((a,b),(b,c),(c,a))):
                    inside=True;break
            if inside:continue
            result.append((a,b,c));del remaining[i];found=True;break
        if not found:
            # Remove a genuinely collinear intermediate point, never cross a concave notch.
            for i,b in enumerate(remaining):
                a=remaining[i-1];c=remaining[(i+1)%len(remaining)]
                if abs(turn(p[a],p[b],p[c]))<1e-12:
                    del remaining[i];found=True;break
            if not found:raise ValueError('Self-intersecting polygon cannot be triangulated')
    if len(remaining)==3:result.append(tuple(remaining))
    return result


class Part:
    def __init__(self,name):
        self.name=name; self.groups={}; PARTS.append(self)

    def face(self, points, mat, outward=None):
        points=list(points)
        n=normal(*points[:3])
        if n is None: return
        if outward is not None and dot(n,outward)<0:
            points.reverse(); n=normal(*points[:3])
        pos,norm=self.groups.setdefault(mat,([],[]))
        for indices in triangulate(points):
            tri=[points[i] for i in indices]
            tri_normal=normal(*tri)
            if tri_normal is None: continue
            # Non-planar quads need their own triangle normals; a shared first-face
            # normal is invalid for concave cloth panels and subtly warped planes.
            pos.extend(tri);norm.extend([tri_normal]*3)


def ring_part(name, rings, palette, segments=16, cap=True):
    """Each ring = (y, x radius, z radius, z centre, optional x centre)."""
    p=Part(name); rows=[]
    for row in rings:
        y,rx,rz,cz,*cx=row; cx=cx[0] if cx else 0
        rows.append([(cx+rx*math.sin(2*math.pi*i/segments),y,cz+rz*math.cos(2*math.pi*i/segments)) for i in range(segments)])
    for j in range(len(rows)-1):
        for i in range(segments):
            verts=[rows[j][i],rows[j][(i+1)%segments],rows[j+1][(i+1)%segments],rows[j+1][i]]
            c=mean(verts);center=mean([mean(rows[j]),mean(rows[j+1])]);out=(c[0]-center[0],0,c[2]-center[2])
            mat=palette[(i*3+j)%len(palette)] if len(palette)>1 else palette[0]
            p.face(verts,mat,out)
    if cap:
        p.face(rows[0],palette[0],(0,-1,0));p.face(rows[-1],palette[0],(0,1,0))
    return p


def solid(name, vertices, faces, palette):
    p=Part(name);center=mean(vertices)
    for i,face in enumerate(faces):
        pts=[vertices[k] for k in face]
        p.face(pts,palette[i%len(palette)],sub(mean(pts),center))
    return p


def prism(name, front, thickness, palette):
    """Closed faceted polygon with actual thickness behind its front surface."""
    n=len(front);verts=list(front)+[(x,y,z-thickness) for x,y,z in front]
    faces=[list(range(n)),list(range(n,2*n))]+[[i,(i+1)%n,(i+1)%n+n,i+n] for i in range(n)]
    return solid(name,verts,faces,palette)


def beam(name,a,b,r,mat,segments=6):
    axis=sub(b,a);length=math.sqrt(dot(axis,axis));axis=tuple(v/length for v in axis)
    guide=(0,1,0) if abs(axis[1])<.8 else (1,0,0)
    u=cross(axis,guide);u=tuple(v/math.sqrt(dot(u,u)) for v in u);v=cross(axis,u)
    rings=[]
    for c in (a,b):
        rings.append([tuple(c[j]+r*(u[j]*math.cos(i*2*math.pi/segments)+v[j]*math.sin(i*2*math.pi/segments)) for j in range(3)) for i in range(segments)])
    p=Part(name)
    for i in range(segments):
        q=[rings[0][i],rings[0][(i+1)%segments],rings[1][(i+1)%segments],rings[1][i]]
        p.face(q,mat,sub(mean(q),mean((a,b))))
    p.face(rings[0],mat,tuple(-x for x in axis));p.face(rings[1],mat,axis)
    return p


def build():
    # A tailored, rounded torso; sleeves give a natural shoulder/upper-arm silhouette.
    ring_part('leather_jacket_torso',[(0,.225,.115,-.018),(.17,.245,.13,-.015),(.40,.268,.15,-.012),(.57,.294,.145,-.019),(.66,.269,.11,-.025),(.71,.15,.075,-.023)],LEATHER,20)
    for side in (-1,1):
        ring_part(('left' if side<0 else 'right')+'_jacket_sleeve',[(.015,.078,.09,-.027,side*.275),(.18,.092,.105,-.02,side*.297),(.37,.102,.12,-.028,side*.299),(.54,.112,.13,-.037,side*.282),(.635,.085,.10,-.036,side*.25)],LEATHER,12)
        # Shoulder seam and cuff edge are cylindrical geometry, not painted strips.
        beam('shoulder_stitch', (side*.20,.665,.065),(side*.315,.54,.073),.0021,SEAM,5)
    # Shirt front follows chest curvature. Native polygon panels remain volumetric.
    left=[(-.105,0,.112),(-.118,.32,.149),(-.105,.54,.148),(-.077,.69,.11),(-.043,.70,.125),(-.012,.44,.171),(-.005,0,.119)]
    right=[(-x,y,z+.002)for x,y,z in left]
    prism('left_patterned_shirt_panel',left,.009,[SHIRT]);prism('right_patterned_shirt_panel',right,.009,[SHIRT])
    # Open neck and visible sternum below the two collar leaves.
    prism('open_collar_chest',[(-.063,.69,.126),(.063,.69,.126),(.043,.565,.163),(0,.445,.17),(-.044,.565,.161)],.012,[SKIN[0],SKIN[2]])
    ring_part('neck',[(.66,.076,.07,-.005),(.76,.073,.069,.002),(.875,.081,.075,.008),(.915,.086,.072,.005)],SKIN,12)
    for side in (-1,1):
        collar=[(side*.054,.738,.075),(side*.12,.667,.131),(side*.159,.572,.179),(side*.067,.629,.178),(side*.036,.69,.14)]
        prism('shirt_collar_leaf',collar,.014,[SHIRT_LIGHT,SHIRT])
        lapel=[(side*.122,.686,.105),(side*.209,.584,.142),(side*.168,.548,.178),(side*.226,.506,.168),(side*.094,.247,.159),(side*.123,.481,.174),(side*.071,.637,.168)]
        prism('sculpted_leather_lapel',lapel,.018,[LEATHER[1],LEATHER[0],LEATHER[3],LEATHER[2]])
        # Notched front pocket and bound hem.
        prism('jacket_lower_pocket',[(side*.16,.19,.119),(side*.23,.213,.103),(side*.23,.19,.108),(side*.16,.168,.126)],.007,[LEATHER[2],LEATHER[0]])
        beam('jacket_hem',(side*.112,.025,.119),(side*.218,.024,.06),.004,LEATHER[2])
        # A restrained geometric shirt print, placed on the cream fabric only.
        for y in (.085,.18,.28,.38,.48):
            x=side*(.058+(.006 if int(y*100)%2 else 0)); z=.121+.07*min(y,.4)
            prism('shirt_print_diamond',[(x-.013,y,z+.004),(x,y+.02,z+.006),(x+.013,y,z+.004),(x,y-.02,z+.002)],.001,[PATTERN])
        for y in (.095,.245):
            beam('jacket_brass_button',(side*.12,y,.148),(side*.12,y,.153),.005,BUTTON,8)
    # Back leather yoke, central seam and raised rear collar ensure a modeled back view.
    beam('back_center_seam',(0,.02,-.136),(0,.59,-.161),.0025,SEAM,5)
    for side in (-1,1):
        beam('back_shoulder_yoke',(0,.535,-.162),(side*.24,.515,-.108),.0026,SEAM,5)
    ring_part('rear_jacket_collar',[(.647,.13,.074,-.022),(.702,.118,.075,-.023),(.737,.099,.073,-.022)],[LEATHER[2],LEATHER[0]],16)

    # Human head: narrowed angular jaw, cheek width, brow and rounded cranium.
    ring_part('faceted_adult_head',[(.858,.055,.057,.047),(.884,.091,.076,.021),(.925,.112,.095,.004),(.985,.134,.107,-.002),(1.045,.139,.113,-.010),(1.105,.136,.111,-.012),(1.168,.127,.104,-.014),(1.218,.111,.092,-.020),(1.256,.071,.060,-.024)],SKIN,20)
    for side in (-1,1):
        ring_part('ear',[(.969,.014,.026,-.013,side*.136),(1.0,.024,.035,-.017,side*.144),(1.052,.024,.033,-.017,side*.146),(1.076,.014,.026,-.018,side*.139)],[SKIN[0],SKIN[2]],10)
        prism('ear_inner_fold',[(side*.154,1.055,.003),(side*.163,1.029,.009),(side*.152,.994,.006),(side*.145,1.018,.011)],.005,[SKIN[2]])
    # Separate dimensional planes for cheekbone and brow, blended into the head silhouette.
    for side in (-1,1):
        prism('cheekbone_plane',[(side*.042,1.046,.111),(side*.103,1.04,.091),(side*.114,1.012,.086),(side*.073,.989,.112),(side*.029,1.01,.123)],.034,[SKIN[1],SKIN[0]])
        # Eyes exist underneath the red translucent lenses.
        eye=[(side*.029,1.089,.122),(side*.048,1.101,.127),(side*.084,1.096,.114),(side*.102,1.082,.10),(side*.069,1.078,.12),(side*.041,1.078,.127)]
        prism('eye_almond',eye,.032,[EYE])
        iris_x=side*.063
        prism('eye_iris',[(iris_x-.006,1.095,.13),(iris_x+.006,1.095,.13),(iris_x+.006,1.081,.13),(iris_x-.006,1.081,.13)],.033,[IRIS])
        brow=[(side*.026,1.124,.117),(side*.06,1.133,.117),(side*.108,1.112,.096),(side*.107,1.101,.101),(side*.06,1.119,.125),(side*.028,1.113,.125)]
        prism('brow',brow,.034,[HAIR[0]])
    # Root vertices intersect the head surface; the nose is attached in profile.
    solid('sculpted_nose',[(0,1.113,.097),(-.018,1.064,.099),(.018,1.064,.099),(-.024,1.024,.099),(.024,1.024,.099),(0,1.035,.163),(0,1.009,.101)],[[0,1,5],[0,5,2],[1,3,5],[2,5,4],[3,6,5],[4,5,6],[3,4,6],[0,2,4,3,1]],[SKIN[1],SKIN[0],SKIN[2]])
    for side in (-1,1):
        prism('nostril',[(side*.011,1.025,.139),(side*.022,1.021,.113),(side*.018,1.016,.111),(side*.008,1.019,.133)],.025,[SKIN[2]])
    # Mouth corners and a central chin shadow give the portrait its knowing expression.
    prism('upper_lip',[(-.044,.976,.111),(-.015,.978,.127),(0,.975,.132),(.019,.98,.127),(.044,.984,.111),(.024,.971,.126),(0,.968,.132),(-.023,.969,.124)],.038,[LIPS])
    prism('lower_lip',[(-.034,.969,.119),(0,.966,.134),(.033,.974,.119),(.018,.958,.127),(-.012,.957,.129)],.038,[SKIN[1]])
    prism('chin_stubble',[(-.035,.931,.105),(0,.922,.119),(.035,.935,.104),(.029,.9,.091),(0,.888,.098),(-.03,.902,.091)],.024,[STUBBLE])
    # Narrow red rectangular glasses with actual dimensional frames and temple arms.
    for side in (-1,1):
        frame=[(side*.022,1.119,.143),(side*.118,1.111,.117),(side*.114,1.064,.128),(side*.025,1.067,.151)]
        prism('red_sunglass_lens',frame,.005,[LENS])
        for i in range(4): beam('sunglass_frame',frame[i],frame[(i+1)%4],.0031,FRAME,6)
        beam('glasses_temple',(side*.118,1.105,.118),(side*.149,1.067,-.036),.0035,FRAME,6)
        beam('glasses_ear_hook',(side*.149,1.067,-.036),(side*.146,1.034,-.052),.003,FRAME,6)
    beam('glasses_bridge',(-.023,1.105,.147),(.023,1.105,.147),.0036,FRAME,6)

    # Scalp and individually modeled chunky locks: uneven, compact and swept up/back.
    scalp=Part('hair_scalp')
    scalp_rows=[]
    for j,(y,rx,rz,cz) in enumerate([(1.145,.132,.106,-.021),(1.224,.124,.103,-.022),(1.267,.093,.083,-.025),(1.291,.043,.047,-.028)]):
        # Hairline climbs above the forehead and recedes naturally into both temples.
        scalp_rows.append([(rx*math.sin(a),y+(.073*max(0,math.cos(a))**2-.105*max(0,-math.cos(a)) if j==0 else 0),cz+rz*math.cos(a)) for a in (i*2*math.pi/16 for i in range(16))])
    for j in range(3):
        for i in range(16):
            points=[scalp_rows[j][i],scalp_rows[j][(i+1)%16],scalp_rows[j+1][(i+1)%16],scalp_rows[j+1][i]]
            c=mean(points);scalp.face(points,HAIR[(i+j)%4],(c[0],0,c[2]+.023))
    scalp.face(scalp_rows[-1],HAIR[0],(0,1,0))
    # Recede at the temple; layered wedges overlap in depth around the complete cranium.
    for j in range(3):
        count=(11,9,7)[j]
        for i in range(count):
            angle=2*math.pi*i/count + (.18 if j%2 else 0)
            rad=(.11,.085,.048)[j]
            x=rad*math.sin(angle);z=-.018+rad*.88*math.cos(angle)
            base_y=(1.188,1.248,1.284)[j]+RNG.uniform(-.013,.013)+(.035*max(0,math.cos(angle)) if j==0 else 0)
            width=(.052,.052,.045)[j]
            dx=RNG.uniform(-.024,.024)+.02;dz=-.023+RNG.uniform(-.02,.02)
            height=(.075,.077,.055)[j]+RNG.uniform(-.014,.016)
            verts=[(x-width,base_y,z-.028),(x+width,base_y-.006,z-.023),(x+width*.75,base_y+.018,z+.031),(x-width*.8,base_y+.015,z+.036),(x+dx,base_y+height,z+dz),(x+dx+.018,base_y+height-.015,z+dz-.022)]
            solid('tousled_hair_lock',verts,[[0,1,5,4],[1,2,4,5],[2,3,4],[3,0,4],[0,3,2,1]],HAIR)
    for side in (-1,1):
        prism('sideburn',[(side*.119,1.154,.051),(side*.137,1.112,.014),(side*.137,1.046,.013),(side*.122,1.07,.042)],.012,[HAIR[0],HAIR[3]])


def write_glb():
    blob=bytearray();views=[];accessors=[];meshes=[];nodes=[]
    total_triangles=0; all_points=[]
    def accessor(values, type_name, target):
        flat=[v for point in values for v in point]
        while len(blob)%4:blob.append(0)
        offset=len(blob);blob.extend(struct.pack('<'+'f'*len(flat),*flat))
        views.append(dict(buffer=0,byteOffset=offset,byteLength=len(flat)*4,target=target))
        a=dict(bufferView=len(views)-1,componentType=5126,count=len(values),type=type_name)
        if type_name=='VEC3':
            a.update(min=[min(v[i]for v in values)for i in range(3)],max=[max(v[i]for v in values)for i in range(3)])
        accessors.append(a);return len(accessors)-1
    for part in PARTS:
        primitives=[]
        for mat,(pos,norm) in sorted(part.groups.items()):
            if not pos:continue
            assert all(math.isfinite(x) for v in pos+norm for x in v)
            assert all(abs(dot(n,n)-1)<1e-6 for n in norm)
            primitives.append(dict(attributes=dict(POSITION=accessor(pos,'VEC3',34962),NORMAL=accessor(norm,'VEC3',34962)),material=mat,mode=4))
            total_triangles+=len(pos)//3;all_points.extend(pos)
        if primitives:
            meshes.append(dict(name=part.name,primitives=primitives));nodes.append(dict(name=part.name,mesh=len(meshes)-1))
    bounds=dict(min=[min(v[i]for v in all_points)for i in range(3)],max=[max(v[i]for v in all_points)for i in range(3)])
    gltf=dict(asset=dict(version='2.0',generator='ALPHA original procedural low-poly bust 2026-11-21'),scene=0,scenes=[dict(name='ALPHA_Tyler_Bust',nodes=list(range(len(nodes))))],nodes=nodes,meshes=meshes,materials=MATERIALS,buffers=[dict(byteLength=len(blob))],bufferViews=views,accessors=accessors,extras=dict(license='Original geometry authored for Commander; no third-party 3D assets',axes='+Y up, +Z face, metres',reference='Crew/assets/alpha-avatar-retro-3d-v3.png',static=True))
    js=json.dumps(gltf,separators=(',',':')).encode();js+=b' '*((-len(js))%4)
    blob.extend(b'\0'*((-len(blob))%4))
    output=struct.pack('<4sII',b'glTF',2,12+8+len(js)+8+len(blob))+struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(blob),0x004e4942)+blob
    target=ROOT/'alpha-avatar.glb';target.write_bytes(output)
    metadata=dict(format='glTF 2.0 binary GLB',asset='alpha-avatar.glb',bytes=len(output),sha256=hashlib.sha256(output).hexdigest(),units='metres',upAxis='+Y',faceAxis='+Z',origin='base of bust, y=0',bounds=bounds,triangles=total_triangles,vertices=len(all_points),meshes=len(meshes),materials=len(MATERIALS),externalResources=0,animations=0,skin=False,reference='Crew/assets/alpha-avatar-retro-3d-v3.png',limitations=['Original stylized geometric interpretation, not a scan or exact likeness reconstruction.','Bust only: head, shoulders and torso to waist; no hands or legs.','No rig, phonemes, facial animation or live runtime linkage.'],build='python3 Projects/ALPHA/avatar3d/build_avatar.py')
    (ROOT/'asset-metadata.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(metadata,ensure_ascii=False,indent=2))


if __name__=='__main__':
    build();write_glb()
