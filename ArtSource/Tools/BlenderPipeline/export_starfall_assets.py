"""Starfall Bastion — Blender to GDevelop asset exporter.

Runs inside Blender (5.x). Two entry points:

* UI: Scripting tab -> open this file -> Run Script (or install it as an add-on).
  A "Starfall" tab appears in the 3D View sidebar (N panel) with the export buttons
  and the per-collection export settings.
* Command line (see run_export.py, which also loops over every .blend):
      blender -b FILE.blend --python export_starfall_assets.py -- --mode all|changed|asset [--asset ID] [--register] [--result OUT.json]

Asset convention inside a .blend:
* An asset is a COLLECTION with the custom property  sb_asset_id = "C01_ENV_DESTRUCTIBLE_ORE_001".
  Optional properties: sb_export (bool, default True), sb_profile ("prop256"),
  sb_category ("ENV"), sb_shadow (bool, default True), sb_description.
* Visual states are CHILD collections with  sb_state = "intact" | "damaged" | ...
  Without state children the asset renders once as state "default".
  Child collections with  sb_shared = True  are visible in every state.
* Animation: put sb_frame_start, sb_frame_end and sb_fps on the asset or on a state.
  Frames are written as  ID_state_0001.png ...  with one consistent canvas and pivot.

Every render uses the same pipeline camera, lights and shadow catcher, created in a
temporary collection and removed afterwards, so the .blend is not modified.
Outputs go to the GDevelop resource folder, are recorded in asset_manifest.json and
can be registered as GDevelop image resources (gdevelop_resources.py).
Nothing is overwritten unless the manifest already records it as this asset's output.
"""
bl_info = {
    'name': 'Starfall Bastion Asset Exporter',
    'author': 'Starfall Bastion',
    'version': (1, 0, 0),
    'blender': (4, 2, 0),
    'location': 'View3D > Sidebar > Starfall',
    'description': 'Render marked collections to transparent PNG sprites for GDevelop',
    'category': 'Import-Export',
}

import hashlib
import json
import math
import os
import re
import shutil
import struct
import sys
import tempfile
import time
import traceback
import zlib
from pathlib import Path

import bpy
from mathutils import Vector

RIG = 'SB_PipelineRig'


# ----------------------------------------------------------------------------- locating the pipeline

def pipeline_dir():
    """The BlenderPipeline folder: next to this file, else found upward from the .blend."""
    here = globals().get('__file__')
    if here:
        p = Path(here).resolve().parent
        if (p / 'pipeline_config.json').is_file():
            return p
    if bpy.data.filepath:
        for parent in Path(bpy.data.filepath).resolve().parents:
            cand = parent / 'ArtSource' / 'Tools' / 'BlenderPipeline'
            if (cand / 'pipeline_config.json').is_file():
                return cand
    raise RuntimeError('Cannot find ArtSource/Tools/BlenderPipeline. Save the .blend inside the Starfall Bastion project.')


def load_config():
    pdir = pipeline_dir()
    cfg = json.loads((pdir / 'pipeline_config.json').read_text(encoding='utf-8'))
    root = (pdir / cfg['paths']['projectRoot']).resolve()
    return pdir, root, cfg


def no_backup_saves():
    # Project rule: no backup files. Blender otherwise writes .blend1 on every save.
    try:
        bpy.context.preferences.filepaths.save_version = 0
    except Exception:
        pass


# ----------------------------------------------------------------------------- asset discovery

class AssetError(RuntimeError):
    pass


def all_collections():
    return list(bpy.data.collections)


def asset_collections(only_export=True):
    out = []
    for c in all_collections():
        if 'sb_asset_id' in c.keys():
            if only_export and not bool(c.get('sb_export', True)):
                continue
            out.append(c)
    return out


def states_of(col):
    states = [c for c in col.children if 'sb_state' in c.keys()]
    shared = [c for c in col.children if bool(c.get('sb_shared', False))]
    if not states:
        return [('default', None)], shared
    return [(str(c['sb_state']), c) for c in states], shared


def parse_id(asset_id, cfg):
    if not re.match(cfg['idPattern'], asset_id):
        raise AssetError(f'Asset id {asset_id!r} does not match {cfg["idPattern"]}')
    chapter, category = asset_id.split('_')[0], asset_id.split('_')[1]
    if category not in cfg['categories']:
        raise AssetError(f'Unknown category {category} in {asset_id}')
    return chapter, category


# ----------------------------------------------------------------------------- manifest

def manifest_path(root, cfg):
    return root / cfg['paths']['manifest']


def load_manifest(root, cfg):
    p = manifest_path(root, cfg)
    if p.is_file():
        return json.loads(p.read_text(encoding='utf-8'))
    return {'version': 1, 'assets': {}}


def save_manifest(root, cfg, manifest):
    manifest['updated'] = time.strftime('%Y-%m-%dT%H:%M:%S')
    manifest['assets'] = dict(sorted(manifest['assets'].items()))
    manifest_path(root, cfg).write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def source_hash(col, cfg, chapter, profile):
    """Changes when the .blend, the asset's settings or the shared render setup change."""
    h = hashlib.sha256()
    if bpy.data.filepath and Path(bpy.data.filepath).is_file():
        h.update(sha256_file(bpy.data.filepath).encode())
    h.update(json.dumps({k: (v if isinstance(v, (int, float, str, bool)) else str(v)) for k, v in col.items()}, sort_keys=True).encode())
    h.update(json.dumps([cfg['exporterVersion'], cfg['render'], cfg['camera'], cfg['profiles'][profile], cfg['chapters'].get(chapter)], sort_keys=True).encode())
    return h.hexdigest()


# ----------------------------------------------------------------------------- png inspection (no PIL in Blender)

def png_info(path):
    """Width, height, colour type and alpha bounds of an 8-bit RGBA PNG."""
    data = Path(path).read_bytes()
    if data[:8] != b'\x89PNG\r\n\x1a\n':
        raise AssetError(f'{path} is not a PNG')
    pos, idat = 8, b''
    w = h = ctype = depth = None
    while pos < len(data):
        n = struct.unpack('>I', data[pos:pos + 4])[0]; tag = data[pos + 4:pos + 8]; body = data[pos + 8:pos + 8 + n]; pos += 12 + n
        if tag == b'IHDR':
            w, h, depth, ctype = struct.unpack('>IIBB', body[:10])
        elif tag == b'IDAT':
            idat += body
        elif tag == b'IEND':
            break
    info = {'width': w, 'height': h, 'colorType': ctype, 'bitDepth': depth, 'hasAlpha': ctype in (4, 6)}
    if ctype != 6 or depth != 8:
        return info
    raw = zlib.decompress(idat); stride = w * 4; prev = bytearray(stride); rows = []
    i = 0
    for _ in range(h):
        f = raw[i]; line = bytearray(raw[i + 1:i + 1 + stride]); i += 1 + stride
        for x in range(stride):
            a = line[x - 4] if x >= 4 else 0; b = prev[x]; c = prev[x - 4] if x >= 4 else 0
            if f == 1: line[x] = (line[x] + a) & 255
            elif f == 2: line[x] = (line[x] + b) & 255
            elif f == 3: line[x] = (line[x] + ((a + b) >> 1)) & 255
            elif f == 4:
                p = a + b - c; pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append(bytes(line)); prev = line
    minx, miny, maxx, maxy, corner, opaque = w, h, -1, -1, 0, 0
    for y, line in enumerate(rows):
        alphas = line[3::4]
        for x, a in enumerate(alphas):
            if a > 8:
                opaque += 1
                if x < minx: minx = x
                if x > maxx: maxx = x
                if y < miny: miny = y
                if y > maxy: maxy = y
    for (x, y) in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        corner = max(corner, rows[y][x * 4 + 3])
    info.update(alphaBounds=[minx, miny, maxx + 1, maxy + 1] if maxx >= 0 else None,
                opaqueFraction=round(opaque / (w * h), 4), cornerAlphaMax=corner)
    return info


# ----------------------------------------------------------------------------- render rig

def _sun(name, spec, coll):
    light = bpy.data.lights.new(name, 'SUN')
    light.color = spec['color']; light.energy = spec['strength']; light.angle = math.radians(spec.get('angleDeg', 5))
    try: light.use_shadow = bool(spec.get('castShadow', True))
    except Exception: pass
    obj = bpy.data.objects.new(name, light); coll.objects.link(obj)
    d = Vector(spec['direction']).normalized()
    obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return obj


def build_rig(scene, cfg, chapter, profile_name, shadow):
    prof = cfg['profiles'][profile_name]; cam_cfg = cfg['camera']; chap = cfg['chapters'][chapter]
    rig = bpy.data.collections.new(RIG); scene.collection.children.link(rig)
    elev = math.radians(prof.get('elevationDeg', cam_cfg['elevationDeg'])); dist = cam_cfg['distance']
    cam_data = bpy.data.cameras.new(RIG + '_Camera'); cam_data.type = 'ORTHO'; cam_data.ortho_scale = prof['orthoScale']
    cam_data.clip_start = 0.1; cam_data.clip_end = dist * 3
    pivot = prof.get('pivot', cam_cfg['pivot'])
    cam_data.shift_x = 0.5 - pivot[0]; cam_data.shift_y = pivot[1] - 0.5
    cam = bpy.data.objects.new(RIG + '_Camera', cam_data); rig.objects.link(cam)
    cam.location = (0.0, -dist * math.cos(elev), dist * math.sin(elev))
    cam.rotation_euler = (math.pi / 2 - elev, 0.0, 0.0)
    scene.camera = cam
    for key in ('key', 'rim', 'bounce'):
        if key in chap:
            _sun(RIG + '_' + key, chap[key], rig)
    world = bpy.data.worlds.new(RIG + '_World'); world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (*chap['world']['color'], 1.0); bg.inputs['Strength'].default_value = chap['world']['strength']
    old_world = scene.world; scene.world = world
    catcher = None
    if shadow and cfg['render'].get('shadowCatcher', True):
        mesh = bpy.data.meshes.new(RIG + '_ShadowCatcher')
        s = 8.0
        mesh.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
        catcher = bpy.data.objects.new(RIG + '_ShadowCatcher', mesh); rig.objects.link(catcher)
        catcher.is_shadow_catcher = True
    return {'collection': rig, 'camera': cam, 'world': world, 'old_world': old_world}


def remove_rig(scene, rig):
    scene.world = rig['old_world']
    col = rig['collection']
    for obj in list(col.objects):
        data = obj.data; bpy.data.objects.remove(obj, do_unlink=True)
        if data is not None and data.users == 0:
            if isinstance(data, bpy.types.Camera): bpy.data.cameras.remove(data)
            elif isinstance(data, bpy.types.Light): bpy.data.lights.remove(data)
            elif isinstance(data, bpy.types.Mesh): bpy.data.meshes.remove(data)
    bpy.data.collections.remove(col)
    bpy.data.worlds.remove(rig['world'])


def project_pivot(scene, cam):
    from bpy_extras.object_utils import world_to_camera_view
    v = world_to_camera_view(scene, cam, Vector((0, 0, 0)))
    w, h = scene.render.resolution_x, scene.render.resolution_y
    return [round(v.x * w, 2), round((1 - v.y) * h, 2)]


def configure_render(scene, cfg, profile_name):
    r = cfg['render']; prof = cfg['profiles'][profile_name]
    scene.render.engine = r['engine']
    if r['engine'] == 'CYCLES':
        scene.cycles.device = r.get('device', 'CPU')
        scene.cycles.samples = prof.get('samples', 128)
        scene.cycles.use_denoising = bool(r.get('denoise', True))
        try: scene.cycles.denoiser = 'OPENIMAGEDENOISE'
        except Exception: pass
        scene.cycles.filter_width = r.get('filterSize', 1.5)
    scene.render.film_transparent = bool(r.get('filmTransparent', True))
    scene.render.resolution_x, scene.render.resolution_y = prof['resolution']
    scene.render.resolution_percentage = 100
    scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1
    scene.render.use_border = False
    st = scene.render.image_settings
    try: st.media_type = 'IMAGE'
    except Exception: pass
    st.file_format = 'PNG'; st.color_mode = 'RGBA'; st.color_depth = r.get('colorDepth', '8'); st.compression = r.get('compression', 15)
    try: scene.view_settings.view_transform = r.get('viewTransform', 'AgX')
    except Exception: scene.view_settings.view_transform = 'Standard'
    try: scene.view_settings.look = r.get('look', 'None')
    except Exception: pass
    scene.view_settings.exposure = r.get('exposure', 0.0); scene.view_settings.gamma = 1.0
    scene.display_settings.display_device = 'sRGB'
    scene.render.use_compositing = False; scene.render.use_sequencer = False


# ----------------------------------------------------------------------------- visibility

def _snapshot_visibility():
    return {c.name: c.hide_render for c in bpy.data.collections}


def _restore_visibility(snap):
    for c in bpy.data.collections:
        if c.name in snap:
            c.hide_render = snap[c.name]


def _isolate(scene, asset_col, state_col, shared):
    """Render only the pipeline rig, the asset's shared content and one state."""
    state_cols = [c for c in asset_col.children if 'sb_state' in c.keys()]
    for c in bpy.data.collections:
        if c.name == RIG or c == asset_col or _contains(c, asset_col):
            c.hide_render = False                      # rig, asset and its ancestors
        elif c in state_cols:
            c.hide_render = c != state_col              # only the requested state
        elif _contains(asset_col, c):
            c.hide_render = False                      # shared / plain parts of the asset
        else:
            c.hide_render = True                       # every other asset or helper
    hidden_objects = []
    for obj in scene.collection.objects:               # loose objects are never part of an asset
        if not obj.hide_render:
            obj.hide_render = True; hidden_objects.append(obj)
    return hidden_objects


def _contains(col, target):
    return any(c == target or _contains(c, target) for c in col.children)


# ----------------------------------------------------------------------------- export

def _write_png(scene, out_path, tmpdir):
    tmp = Path(tmpdir) / ('render_' + out_path.name)
    scene.render.filepath = str(tmp)
    bpy.ops.render.render(write_still=True)
    if not tmp.is_file():
        raise AssetError(f'Blender produced no image for {out_path.name}')
    return tmp


def _rel(path, root):
    if not path: return None
    p = Path(path).resolve()
    try: return p.relative_to(root).as_posix()
    except ValueError: return p.as_posix()


def _owned(manifest, asset_id, rel):
    entry = manifest['assets'].get(asset_id)
    return bool(entry) and any(o['file'] == rel for s in entry.get('states', {}).values() for o in s.get('outputs', []))


def export_asset(col, root, cfg, manifest, mode='all', log=print):
    asset_id = str(col['sb_asset_id']).strip()
    chapter, category = parse_id(asset_id, cfg)
    if chapter not in cfg['chapters']:
        raise AssetError(f'No lighting profile for chapter {chapter}')
    profile = str(col.get('sb_profile', 'prop256'))
    if profile not in cfg['profiles']:
        raise AssetError(f'Unknown profile {profile} on {asset_id}')
    shash = source_hash(col, cfg, chapter, profile)
    folder = cfg['categories'][category]['exportRoot'] + '/' + cfg['chapters'][chapter]['folder'] + '/' + asset_id
    prev = manifest['assets'].get(asset_id)
    states, shared = states_of(col)
    if mode == 'changed' and prev and prev.get('sourceHash') == shash:
        intact = all((root / o['file']).is_file() and sha256_file(root / o['file']) == o['sha256']
                     for s in prev['states'].values() for o in s['outputs'])
        if intact:
            log(f'  {asset_id}: unchanged, skipped')
            return {'asset': asset_id, 'skipped': True, 'files': [o['file'] for s in prev['states'].values() for o in s['outputs']]}
    scene = bpy.context.scene
    snap = _snapshot_visibility(); frame_before = scene.frame_current; hidden = []
    rig = None; tmpdir = tempfile.mkdtemp(prefix='sb_render_')
    result_states, written = {}, []
    try:
        configure_render(scene, cfg, profile)
        rig = build_rig(scene, cfg, chapter, profile, bool(col.get('sb_shadow', True)))
        pivot = project_pivot(scene, rig['camera'])
        for state, state_col in states:
            hidden += _isolate(scene, col, state_col, shared)
            src = state_col if state_col is not None else col
            fs = src.get('sb_frame_start', col.get('sb_frame_start')); fe = src.get('sb_frame_end', col.get('sb_frame_end'))
            fps = src.get('sb_fps', col.get('sb_fps'))
            frames = list(range(int(fs), int(fe) + 1)) if fs is not None and fe is not None else [None]
            outputs = []
            for i, frame in enumerate(frames):
                if frame is not None:
                    scene.frame_set(frame)
                    name = cfg['frameNamePattern'].format(asset=asset_id, state=state, frame=i + 1)
                else:
                    name = cfg['fileNamePattern'].format(asset=asset_id, state=state)
                rel = folder + '/' + name; dest = root / rel
                if dest.exists() and not _owned(manifest, asset_id, rel):
                    raise AssetError(f'Refusing to overwrite {rel}: it is not recorded as an output of {asset_id}')
                tmp = _write_png(scene, dest, tmpdir)
                info = png_info(tmp)
                if (info['width'], info['height']) != tuple(cfg['profiles'][profile]['resolution']):
                    raise AssetError(f'{name}: unexpected size {info["width"]}x{info["height"]}')
                if not info['hasAlpha']:
                    raise AssetError(f'{name}: PNG has no alpha channel')
                if info.get('alphaBounds') is None:
                    raise AssetError(f'{name}: rendered image is fully transparent')
                if info.get('cornerAlphaMax', 0) > 8:
                    raise AssetError(f'{name}: corners are not transparent (background plane in the render?)')
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(tmp), str(dest))
                outputs.append({'file': rel, 'frame': frame, 'width': info['width'], 'height': info['height'],
                                'alphaBounds': info['alphaBounds'], 'opaqueFraction': info['opaqueFraction'],
                                'sha256': sha256_file(dest)})
                written.append(rel)
                log(f'  {asset_id} [{state}] -> {rel}  bounds={info["alphaBounds"]}')
            result_states[state] = {'sourceCollection': state_col.name if state_col is not None else col.name,
                                    'frameCount': len(outputs), 'fps': fps, 'outputs': outputs}
            _restore_visibility(snap)
        # Stale files from a removed state/frame are reported, never deleted automatically.
        stale = []
        if prev:
            old = {o['file'] for s in prev['states'].values() for o in s['outputs']}
            stale = sorted(old - set(written))
        prof = cfg['profiles'][profile]
        manifest['assets'][asset_id] = {
            'assetId': asset_id, 'chapterId': chapter, 'category': category,
            'categoryLabel': cfg['categories'][category]['label'],
            'description': str(col.get('sb_description', '')),
            'sourceBlend': _rel(bpy.data.filepath, root),
            'sourceCollection': col.name, 'profile': profile,
            'camera': {'projection': 'orthographic', 'elevationDeg': prof.get('elevationDeg', cfg['camera']['elevationDeg']),
                       'orthoScale': prof['orthoScale'], 'pixelsPerMeter': round(prof['resolution'][0] / prof['orthoScale'], 3)},
            'resolution': prof['resolution'], 'pivotPixels': pivot,
            'pivotNormalized': [round(pivot[0] / prof['resolution'][0], 4), round(pivot[1] / prof['resolution'][1], 4)],
            'states': result_states, 'sourceHash': shash, 'exporterVersion': cfg['exporterVersion'],
            'blenderVersion': bpy.app.version_string, 'exportedAt': time.strftime('%Y-%m-%dT%H:%M:%S'),
            'staleFiles': stale,
        }
        return {'asset': asset_id, 'skipped': False, 'files': written, 'stale': stale}
    finally:
        _restore_visibility(snap)
        for obj in hidden:
            obj.hide_render = False
        scene.frame_set(frame_before)
        if rig: remove_rig(scene, rig)
        shutil.rmtree(tmpdir, ignore_errors=True)


def run(mode='all', asset=None, register=False, selected=None, log=print):
    pdir, root, cfg = load_config()
    no_backup_saves()
    manifest = load_manifest(root, cfg)
    cols = asset_collections(only_export=(mode != 'asset'))
    if mode == 'asset':
        cols = [c for c in cols if str(c['sb_asset_id']) == asset]
        if not cols: raise AssetError(f'No collection with sb_asset_id = {asset}')
    if selected is not None:
        cols = [c for c in cols if c in selected]
    seen = {}
    for c in cols:
        aid = str(c['sb_asset_id'])
        if aid in seen: raise AssetError(f'Duplicate sb_asset_id {aid} on {seen[aid]} and {c.name}')
        seen[aid] = c.name
    results, errors = [], []
    for c in cols:
        try:
            results.append(export_asset(c, root, cfg, manifest, 'changed' if mode == 'changed' else 'all', log))
            save_manifest(root, cfg, manifest)
        except Exception as e:
            errors.append({'asset': str(c.get('sb_asset_id')), 'error': str(e), 'trace': traceback.format_exc()})
            log(f'  ERROR {c.get("sb_asset_id")}: {e}')
    registration = None
    if register and not errors:
        sys.path.insert(0, str(pdir))
        import gdevelop_resources
        files = [f for r in results for f in r['files']]
        registration = gdevelop_resources.register_images(root / cfg['paths']['gdevelopProject'], files)
    return {'blend': bpy.data.filepath, 'results': results, 'errors': errors, 'registration': registration}


# ----------------------------------------------------------------------------- UI

class SB_OT_export(bpy.types.Operator):
    bl_idname = 'starfall.export_assets'
    bl_label = 'Export Starfall Assets'
    bl_description = 'Render marked collections to GDevelop sprites'
    mode: bpy.props.EnumProperty(items=[('selected', 'Selected', ''), ('all', 'All marked', ''), ('changed', 'Changed only', '')], default='all')
    register_resources: bpy.props.BoolProperty(name='Register in GDevelop', default=True)

    def execute(self, context):
        selected = None
        if self.mode == 'selected':
            col = context.collection
            while col is not None and 'sb_asset_id' not in col.keys():
                col = next((p for p in bpy.data.collections if col.name in p.children), None)
            if col is None:
                self.report({'ERROR'}, 'Select an object or collection inside an asset collection (sb_asset_id)')
                return {'CANCELLED'}
            selected = [col]
        lines = []
        try:
            out = run('all' if self.mode == 'selected' else self.mode, register=self.register_resources, selected=selected, log=lines.append)
        except Exception as e:
            self.report({'ERROR'}, str(e)); return {'CANCELLED'}
        for l in lines: print(l)
        if out['errors']:
            self.report({'ERROR'}, f'{len(out["errors"])} asset(s) failed: ' + '; '.join(e['asset'] + ': ' + e['error'] for e in out['errors']))
            return {'CANCELLED'}
        n = sum(len(r['files']) for r in out['results'] if not r['skipped'])
        reg = out['registration'] or {'added': []}
        self.report({'INFO'}, f'Exported {n} file(s); registered {len(reg["added"])} new GDevelop resource(s)')
        return {'FINISHED'}


class SB_OT_mark(bpy.types.Operator):
    bl_idname = 'starfall.mark_asset'
    bl_label = 'Mark Collection as Asset'
    asset_id: bpy.props.StringProperty(name='Asset ID', default='C01_ENV_NAME_001')

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self)

    def execute(self, context):
        col = context.collection
        if col is None or col == context.scene.collection:
            self.report({'ERROR'}, 'Make a collection active first'); return {'CANCELLED'}
        col['sb_asset_id'] = self.asset_id; col['sb_export'] = True; col.setdefault('sb_profile', 'prop256')
        return {'FINISHED'}


class SB_PT_panel(bpy.types.Panel):
    bl_space_type = 'VIEW_3D'; bl_region_type = 'UI'; bl_category = 'Starfall'; bl_label = 'Starfall Bastion Export'

    def draw(self, context):
        lay = self.layout; col = context.collection
        if col is not None and col != context.scene.collection:
            box = lay.box(); box.label(text='Active collection: ' + col.name)
            if 'sb_asset_id' in col.keys():
                for key in ('sb_asset_id', 'sb_export', 'sb_profile', 'sb_shadow'):
                    if key in col.keys(): box.prop(col, f'["{key}"]', text=key[3:])
            elif 'sb_state' in col.keys():
                box.prop(col, '["sb_state"]', text='state')
            else:
                box.operator('starfall.mark_asset')
        lay.label(text=f'{len(asset_collections())} marked asset(s) in this file')
        for mode, text in (('selected', 'Export Selected Asset'), ('all', 'Export All Marked'), ('changed', 'Export Changed Only')):
            op = lay.operator('starfall.export_assets', text=text); op.mode = mode


CLASSES = (SB_OT_export, SB_OT_mark, SB_PT_panel)


def register():
    no_backup_saves()
    for c in CLASSES:
        try: bpy.utils.register_class(c)
        except ValueError:
            bpy.utils.unregister_class(c); bpy.utils.register_class(c)


def unregister():
    for c in reversed(CLASSES):
        try: bpy.utils.unregister_class(c)
        except Exception: pass


# ----------------------------------------------------------------------------- CLI

def _cli(argv):
    import argparse
    ap = argparse.ArgumentParser(prog='export_starfall_assets.py')
    ap.add_argument('--mode', choices=['all', 'changed', 'asset'], default='changed')
    ap.add_argument('--asset')
    ap.add_argument('--register', action='store_true')
    ap.add_argument('--result', help='Write a JSON result here')
    a = ap.parse_args(argv)
    try:
        out = run(a.mode, a.asset, a.register)
    except Exception as e:
        out = {'blend': bpy.data.filepath, 'results': [], 'errors': [{'asset': a.asset, 'error': str(e), 'trace': traceback.format_exc()}], 'registration': None}
    if a.result:
        Path(a.result).write_text(json.dumps(out, indent=1), encoding='utf-8')
    print('SB_EXPORT_RESULT ' + json.dumps({k: v for k, v in out.items() if k != 'errors'} | {'errors': [e['asset'] + ': ' + e['error'] for e in out['errors']]}))
    if out['errors']:
        sys.exit(1)


if __name__ == '__main__':
    if '--' in sys.argv:
        _cli(sys.argv[sys.argv.index('--') + 1:])
    else:
        register()
