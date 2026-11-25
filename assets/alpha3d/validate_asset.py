"""Validate GLB structure and render deterministic front/side/back QA from its triangles."""
from pathlib import Path
import hashlib
import json
import math
import struct
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent


def load():
    raw = (ROOT / 'alpha-avatar.glb').read_bytes()
    magic, version, total = struct.unpack_from('<III', raw)
    assert magic == 0x46546C67 and version == 2 and total == len(raw)
    p, document, binary = 12, None, None
    while p < len(raw):
        length, kind = struct.unpack_from('<II', raw, p)
        p += 8
        assert p + length <= len(raw) and length % 4 == 0
        data = raw[p:p + length]
        if kind == 0x4E4F534A:
            document = json.loads(data)
        elif kind == 0x004E4942:
            binary = data
        p += length
    assert document and binary and document['asset']['version'] == '2.0'
    assert len(document['buffers']) == 1 and not document['buffers'][0].get('uri')
    assert not document.get('images') and not document.get('textures')
    assert not document.get('animations') and not document.get('skins')
    widths = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
    dtypes = {5126: '<f4', 5125: '<u4', 5123: '<u2', 5121: '<u1'}

    def accessor(index):
        a = document['accessors'][index]
        v = document['bufferViews'][a['bufferView']]
        assert v.get('buffer', 0) == 0
        width, dtype = widths[a['type']], np.dtype(dtypes[a['componentType']])
        offset = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        stride = v.get('byteStride', width * dtype.itemsize)
        assert offset + (a['count'] - 1) * stride + width * dtype.itemsize <= len(binary)
        return np.ndarray((a['count'], width), dtype=dtype, buffer=binary,
                          offset=offset, strides=(stride, dtype.itemsize)).copy()

    parts, counts = [], []
    for node in document['nodes']:
        assert not any(k in node for k in ('matrix', 'translation', 'rotation', 'scale')), 'QA expects baked model coordinates'
    for mesh in document['meshes']:
        for primitive in mesh['primitives']:
            assert primitive.get('mode', 4) == 4
            positions = accessor(primitive['attributes']['POSITION'])
            normals = accessor(primitive['attributes']['NORMAL'])
            indices = (accessor(primitive['indices']).ravel().astype(int) if 'indices' in primitive
                       else np.arange(len(positions)))
            assert indices.size % 3 == 0 and len(positions) == len(normals)
            assert indices.min() >= 0 and indices.max() < len(positions)
            assert np.isfinite(positions).all() and np.isfinite(normals).all()
            assert np.max(np.abs(np.linalg.norm(normals, axis=1) - 1)) < .002
            faces = indices.reshape(-1, 3)
            triangles = positions[faces]
            cross = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
            areas = np.linalg.norm(cross, axis=1)
            assert (areas > 1e-10).all(), f'Degenerate faces: {mesh.get("name")}'
            face_normals = cross / areas[:, None]
            supplied = normals[faces].mean(axis=1)
            assert (np.sum(face_normals * supplied, axis=1) > .05).all(), f'Winding/normal mismatch: {mesh.get("name")}'
            material = document['materials'][primitive['material']]
            color = material['pbrMetallicRoughness']['baseColorFactor']
            assert len(color) == 4 and all(0 <= x <= 1 for x in color)
            parts.append(dict(triangles=triangles.astype(float), normals=face_normals,
                              color=np.array(color), double=material.get('doubleSided', False),
                              blend=material.get('alphaMode') == 'BLEND'))
            counts.append(dict(name=mesh.get('name'), vertices=len(positions), triangles=len(faces)))
    points = np.concatenate([p['triangles'].reshape(-1, 3) for p in parts])
    lo, hi = points.min(axis=0), points.max(axis=0)
    assert hi[2] - lo[2] > .15, 'Model is flat'
    assert abs(lo[1]) < .02 and .8 < hi[1] < 2.5
    return raw, parts, counts, lo, hi


def render(parts, lo, hi, yaw, filename, label):
    width, height = 780, 860
    pixels = np.zeros((height, width, 3), dtype=np.uint8)
    pixels[:] = [2, 5, 3]
    pixels[::36, :] = [6, 29, 13]
    pixels[:, ::36] = [6, 29, 13]
    depth = np.full((height, width), np.inf)
    c, s = math.cos(yaw), math.sin(yaw)
    rotation = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    center = (lo + hi) / 2
    radius = np.linalg.norm((hi - lo) / 2)
    distance = radius / math.sin(math.radians(18)) * 1.06
    focal = height / (2 * math.tan(math.radians(18)))
    light = np.array([-.6, .85, 1.0]); light /= np.linalg.norm(light)
    fill = np.array([.7, .2, -.7]); fill /= np.linalg.norm(fill)
    # Render opaque first; the translucent glasses blend over opaque eyes/skin.
    for part in sorted(parts, key=lambda p: p['blend']):
        triangles = (part['triangles'] - center) @ rotation.T
        normals = part['normals'] @ rotation.T
        for triangle, normal in zip(triangles, normals):
            if not part['double'] and normal[2] <= 0:
                continue
            if normal[2] < 0:
                normal = -normal
            d = distance - triangle[:, 2]
            screen = np.stack((width / 2 + triangle[:, 0] * focal / d,
                               height / 2 - triangle[:, 1] * focal / d), axis=1)
            x0 = max(0, int(np.floor(screen[:, 0].min())))
            x1 = min(width - 1, int(np.ceil(screen[:, 0].max())))
            y0 = max(0, int(np.floor(screen[:, 1].min())))
            y1 = min(height - 1, int(np.ceil(screen[:, 1].max())))
            if x0 > x1 or y0 > y1:
                continue
            a, b, c2 = screen
            denom = (b[1] - c2[1]) * (a[0] - c2[0]) + (c2[0] - b[0]) * (a[1] - c2[1])
            if abs(denom) < 1e-10:
                continue
            yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1]
            u = ((b[1] - c2[1]) * (xx + .5 - c2[0]) + (c2[0] - b[0]) * (yy + .5 - c2[1])) / denom
            v = ((c2[1] - a[1]) * (xx + .5 - c2[0]) + (a[0] - c2[0]) * (yy + .5 - c2[1])) / denom
            w = 1 - u - v
            dist = 1 / (u / d[0] + v / d[1] + w / d[2])
            region = depth[y0:y1 + 1, x0:x1 + 1]
            mask = (u >= 0) & (v >= 0) & (w >= 0) & (dist < region)
            shade = .34 + .74 * max(0, normal @ light)
            rgb = part['color'][:3] * (shade + np.array([.14, .19, .17]) * max(0, normal @ fill))
            rgb = np.clip(rgb * 255, 0, 255)
            target = pixels[y0:y1 + 1, x0:x1 + 1]
            alpha = part['color'][3] if part['blend'] else 1
            target[mask] = (rgb * alpha + target[mask] * (1 - alpha)).astype(np.uint8)
            if not part['blend']:
                region[mask] = dist[mask]
    image = Image.fromarray(pixels)
    draw = ImageDraw.Draw(image)
    draw.text((24, 24), label, fill=(142, 184, 151))
    image.save(ROOT / filename)
    return image


if __name__ == '__main__':
    raw, parts, counts, lo, hi = load()
    report = dict(status='passed', format='glTF 2.0 GLB', bytes=len(raw),
                  sha256=hashlib.sha256(raw).hexdigest(),
                  bounds=dict(min=lo.tolist(), max=hi.tolist()),
                  vertices=sum(c['vertices'] for c in counts), triangles=sum(c['triangles'] for c in counts),
                  meshes=counts, checks=['container and embedded buffer', 'finite positions and unit normals',
                  'valid indices', 'non-degenerate triangles', 'winding matches normals',
                  'finite PBR colors', 'real depth', 'Y-up base', 'no external textures or URIs'])
    (ROOT / 'validation.json').write_text(json.dumps(report, indent=2) + '\n')
    views = [render(parts, lo, hi, yaw, name, label) for yaw, name, label in [
        (0, 'preview-front.png', 'ALPHA / FRONT'),
        (-math.pi / 2, 'preview-side.png', 'ALPHA / SIDE'),
        (math.pi, 'preview-back.png', 'ALPHA / BACK')]]
    sheet = Image.new('RGB', (780 * 3, 860))
    for index, view in enumerate(views):
        sheet.paste(view, (780 * index, 0))
    sheet.save(ROOT / 'preview-turnaround.png')
    print(json.dumps({k: v for k, v in report.items() if k != 'meshes'}, indent=2))
