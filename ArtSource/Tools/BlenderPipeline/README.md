# Starfall Bastion: Blender → GDevelop asset pipeline

Two Blender paths feed the game:

1. **Marked assets** (props, towers, projectiles, effects). They are rendered by
   `export_starfall_assets.py` from collections in `ArtSource/Blender/**/*.blend`.
2. **Level islands** (the 25 campaign maps). They are generated and rendered by
   `ArtSource/Blender/Tools/procedural/level_terrain.py` from the route data. That
   script is driven by `tools/build-chapter-maps.py`.

Blender 5.3 lives at `D:\blender.exe`. To use another install, set
`blenderExecutable` in `pipeline_config.json` or the `BLENDER` environment variable.

Neither path creates `.blend1` or any other backup. The exporter forces
`save_version = 0`, and the CLI never saves the `.blend`.

## Folders

| Path | What |
| --- | --- |
| `ArtSource/Blender/Environment/ChapterNN/*.blend` | Prop sources, for example `C01_ENV_DESTRUCTIBLE_ORE_001.blend`. |
| `ArtSource/Blender/Tools/procedural/` | Scripts that build sources from code: `c01_destructible_ore.py` and `level_terrain.py`. |
| `ArtSource/Blender/Levels/level_jobs.json` | Generated input for the level renders: route points, surface, prop pads and seed for each level. |
| `ArtSource/Tools/BlenderPipeline/` | `export_starfall_assets.py` (Blender add-on and CLI), `run_export.py` (batch driver), `gdevelop_resources.py` (safe resource registration), `pipeline_config.json`, `asset_manifest.json`. |
| `assets/environment/chapterNN/<ASSET_ID>/` | Exported prop PNGs: `<ASSET_ID>_<state>.png`. |
| `assets/map/campaign/<kit>/level_<id>.png`, `glow_<id>.png` | Level island renders and their emission-only glow passes. |

## Marked assets

### Conventions

**Asset**
- An asset is a collection with the custom property `sb_asset_id`.
- The ID must match `C0[1-8]_(ENV|TWR|PRJ|VFX)_NAME_NNN`, for example `C01_ENV_DESTRUCTIBLE_ORE_001`.
- The chapter and category come from the ID.

**Optional collection properties**

| Property | Meaning |
| --- | --- |
| `sb_export` | `0` skips the asset. |
| `sb_profile` | `prop256`, `prop512`, `tower256` or `fx128` (see `pipeline_config.json`). |
| `sb_shadow` | `0` turns off the shadow catcher. |
| `sb_category` | Category override. |
| `sb_description` | Description text. |

**States**
- A state is a child collection with `sb_state` (for example `intact`, `damaged`, `destroyed`).
- A child collection with `sb_shared` appears in every state.
- Without states, the asset exports one `default` state.

**Animation**
- Set `sb_frame_start`, `sb_frame_end` and `sb_fps` on the asset or the state.
- Frames export as `<ASSET>_<state>_0001.png`, and so on.

**Camera and lighting**
- Every asset uses the same camera and lighting, built for each export and removed afterwards:
  - orthographic camera, 60° above the ground, screen-up = world +Y;
  - the world origin lands on pivot (0.5, 0.64) of the canvas;
  - chapter key, rim and bounce suns;
  - Cycles, AgX "Medium High Contrast", transparent film and a shadow catcher.
- Model props with their ground contact at z = 0 and their footprint centred on the origin.

### Export from Blender (button)

1. Install `export_starfall_assets.py` as an add-on: Edit › Preferences › Add-ons › Install from Disk.
   Alternatively, run it once from the Text Editor.
2. In the 3D View sidebar (N), open the **Starfall** tab:
   - **Mark Asset** sets `sb_asset_id` on the active collection.
   - **Export Selected**, **Export All** and **Export Changed** render, validate, write the manifest and optionally register the PNGs in `Tower Defense.json`.

### Export from the command line

```powershell
python ArtSource/Tools/BlenderPipeline/run_export.py                 # changed assets only, then register
python ArtSource/Tools/BlenderPipeline/run_export.py --all           # re-render everything
python ArtSource/Tools/BlenderPipeline/run_export.py --asset C01_ENV_DESTRUCTIBLE_ORE_001
python ArtSource/Tools/BlenderPipeline/run_export.py --no-register   # render only
```

**"Changed"** compares a source hash with the manifest. The hash covers:
- the `.blend` bytes;
- the collection properties;
- the relevant config;
- the exporter version.

**Every render is validated before anything is moved into `assets/`:**
- size;
- non-empty alpha;
- transparent corners.

**Refusals, never silent overwrites:**
- The exporter refuses to overwrite a file the manifest does not record as belonging to the same asset.
- The CLI exits non-zero and prints the reason on any failure.
- Files from older exports that are no longer produced are listed as `staleFiles` and never deleted.

### Registration in GDevelop

`gdevelop_resources.register_images()` adds image resources to
`Tower Defense.json`. It uses the project's exact existing entry shape:
`file`, `kind: image`, `metadata`, `name`, `smoothed`, `userAdded`.

| Situation | What it does |
| --- | --- |
| The resource is already registered with the same name and file | Reuses it |
| A name points at a different file | Refuses |
| Names differ only by case | Refuses |
| The file is missing or not a PNG | Refuses |
| Nothing new to add | Leaves the project file untouched |

Registration never touches objects, scenes or events. Wiring an asset into gameplay is a
separate, deliberate step. For example, `tools/chapter-maps.json › BlenderProps`
maps a chapter's prop kind to an asset ID, and `tools/build-chapter-maps.py`
then adds one object animation per exported state.

## Level islands

`python tools/build-chapter-maps.py` does the following in order:

1. Compiles the 25 routes from `tools/chapter-maps.json`.
2. Writes `ArtSource/Blender/Levels/level_jobs.json`.
3. Runs Blender headless once per level whose job or generator changed.
   The hash is kept in `tools/map-art-manifest.json`.
4. Wires the scene.

To refresh only the job file without rendering:

```powershell
python tools/build-chapter-maps.py --jobs-only
```

To render one level yourself, for example for a preview:

```powershell
D:\blender.exe -b --factory-startup --python ArtSource/Blender/Tools/procedural/level_terrain.py -- --jobs ArtSource/Blender/Levels/level_jobs.json --only 2-3 --scale .5 --samples 48
```

Note that the job's `out` and `glow` paths are relative to the project root.
`build-chapter-maps.py` makes them absolute. When you run the generator directly,
use a copy of the job with your own output paths.

### What each render contains

**Island**
- A height-field island, 1 Blender unit = 100 game px.
- A sunken paved road with curbs follows the exact enemy route.
- The ground is flattened under prop pads, the spawn and the base.

**Chapter materials**

| Chapter | Ground | Road |
| --- | --- | --- |
| 1 | Ash basalt with lava fissures | Flagstones |
| 2 | Wet slate with tide pools and bioluminescence | Flagstones |
| 3 | Grass blades and moss | Flagstones |
| 4 | Snow with glassy ice | Flagstones |
| 5 | Astral slabs with eclipse cracks | Gold-seamed tiles |

**Set dressing**
- Scattered rocks and crystals.
- A floating cliff skirt that drops into transparency, so the game's void backdrop shows below the island.

**Camera**
- Orthographic, tilted 68°.
- Ground Y is pre-stretched so ground at z = 0 lands on its exact game pixel.
- The image covers the play surface plus the margins in `RECT_MARGIN`.
- The runtime draws it at `ImageRect`.

**Glow pass**
- A second, lights-off render of the same scene, so only emission remains.
- `tools/environment-runtime.js` pulses it additively.

Chapter looks are the `KITS` table at the top of `level_terrain.py`.
