"""Starfall Bastion: render one campaign level island per job (Blender 5.x, headless).

    blender -b --factory-startup --python level_terrain.py -- --jobs level_jobs.json [--only 1-1,2-3]
            [--scale 1.0] [--samples 96] [--no-glow] [--save-blend path.blend]

A job (written by tools/build-chapter-maps.py into ArtSource/Blender/Levels/level_jobs.json):
    id, kit, seed, surface [l,t,r,b], rect [x,y,w,h], width, points [[x,y]..], pads [[kind,x,y,rad]..],
    out (level PNG), glow (emission-only PNG)

Everything is generated from the job: a height-field island (1 unit = 100 game px) carved with
the enemy route, a sunken paved road with raised curbs, chapter ground/road/cliff materials,
scattered set-dressing and a floating-island cliff skirt that drops into the void. The camera is
orthographic, tilted 68 deg; ground Y is pre-stretched by 1/sin(68 deg) so ground at z=0 lands on
exactly the game pixel it came from, while the cliff skirt shows below the island's lower edge.
Two renders per job: the lit level (transparent outside the island) and an emission-only glow
pass the game pulses additively. Nothing is saved unless --save-blend is given (no .blend1).
"""
import json, math, random, sys, time
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector, noise

EL = math.radians(68.0)
SIN, COS = math.sin(EL), math.cos(EL)
PX = 0.01

# ------------------------------------------------------------------------------------ chapters
# Colours are linear RGB. 'road' kind: flag = irregular flagstones, tile = cut square tiles.
KITS = {
    'emberfall': dict(
        world=(.05, .03, .045), sun=(1.0, .86, .72), sun_strength=3.6,
        relief=(13, 5), ground=((.016, .014, .015), (.07, .06, .058)), patch=(.11, .055, .03), patch_amt=.3,
        grain=(.13, .12, .115), rough=.82,
        crack=dict(scale=.5, width=.007, color=(1.0, .22, .03), strength=4.5, cover=.42),
        specks=dict(scale=7.0, size=.03, color=(1.0, .42, .08), strength=3.0, cover=.35),
        road=dict(kind='flag', scale=3.1, a=(.075, .06, .055), b=(.16, .13, .115), seam=(.012, .008, .006), seam_w=.035,
                  seam_emit=(1.0, .3, .05), seam_strength=2.2, seam_cover=.35, rough=.7, curb=(.05, .04, .038)),
        cliff=dict(a=(.014, .012, .012), b=(.09, .075, .068), emit=(1.0, .25, .03), emit_strength=6.0, rough=.75, columns=5.5),
        scatter=dict(rocks=.9, rock=((.02, .016, .016), (.08, .062, .055)), shards=.32, shard=(.006, .005, .008), shard_emit=(1.0, .3, .05)),
    ),
    'tidelands': dict(
        world=(.02, .05, .07), sun=(.86, .95, 1.0), sun_strength=3.4,
        relief=(11, 4), ground=((.012, .022, .028), (.06, .08, .085)), patch=(.26, .23, .17), patch_amt=.5,
        grain=(.09, .1, .1), rough=.42,
        pools=dict(level=-3.0, color=(.004, .014, .02), emit=(.05, .55, .6), strength=.04),
        specks=dict(scale=9.0, size=.03, color=(.15, .95, 1.0), strength=6.0, cover=.55),
        road=dict(kind='flag', scale=2.8, a=(.16, .17, .165), b=(.32, .32, .29), seam=(.02, .035, .035), seam_w=.03,
                  seam_emit=(.1, .8, .9), seam_strength=.8, seam_cover=.2, rough=.38, curb=(.09, .1, .1)),
        cliff=dict(a=(.01, .02, .026), b=(.07, .09, .095), emit=(.1, .85, 1.0), emit_strength=4.0, rough=.4),
        scatter=dict(rocks=.75, rock=((.015, .025, .03), (.08, .1, .1)), shards=.25, shard=(.05, .5, .6), shard_emit=(.1, .9, 1.0)),
    ),
    'verdant': dict(
        world=(.03, .045, .035), sun=(1.0, .95, .82), sun_strength=3.6,
        grass=dict(density=900, length=7.0, a=(.03, .06, .01), b=(.12, .17, .03), dry=(.17, .14, .06)),
        relief=(10, 5), ground=((.012, .03, .008), (.07, .13, .025)), patch=(.06, .04, .022), patch_amt=.4,
        grain=(.1, .16, .04), rough=.9,
        specks=dict(scale=8.0, size=.02, color=(.75, .35, 1.0), strength=1.2, cover=.45),
        road=dict(kind='flag', scale=3.0, a=(.13, .115, .08), b=(.27, .235, .16), seam=(.03, .07, .012), seam_w=.06,
                  seam_emit=(.3, 1.0, .4), seam_strength=.0, seam_cover=0, rough=.8, curb=(.08, .085, .05), moss=.55),
        cliff=dict(a=(.03, .022, .014), b=(.11, .085, .055), emit=(.5, 1.0, .4), emit_strength=0.0, rough=.9, top=(.03, .08, .012)),
        scatter=dict(rocks=.6, rock=((.04, .045, .03), (.12, .12, .09)), moss=.7, shards=.2, shard=(.4, .2, .7), shard_emit=(.6, .3, 1.0)),
    ),
    # >>> map-specific kits (tools/build-chapter-maps.py leaves this block out of the re-render hash of the other levels)
    # Stage 1-2 The Whispering Ruins (2026-12-08): the forested edge of the Emberfall caldera. Dark loam and leaf litter,
    # sparse dry undergrowth, faint violet spore-light; an ancient pale-stone walkway with moss in the seams; the island
    # cliffs stay Emberfall basalt (faint ember) under a mossy lip, so the chapter identity holds.
    'emberwood': dict(
        world=(.035, .035, .04), sun=(1.0, .9, .78), sun_strength=3.4,
        grass=dict(density=1500, length=10.0, a=(.03, .055, .012), b=(.09, .13, .03), dry=(.13, .1, .045)),
        relief=(11, 5), ground=((.012, .014, .007), (.055, .062, .03)), patch=(.028, .05, .014), patch_amt=.55,
        grain=(.09, .085, .055), rough=.92,
        specks=dict(scale=7.0, size=.018, color=(.62, .32, 1.0), strength=.9, cover=.4),
        road=dict(kind='flag', scale=2.9, a=(.11, .1, .085), b=(.24, .22, .18), seam=(.025, .045, .015), seam_w=.05,
                  seam_emit=(.6, .3, 1.0), seam_strength=.0, seam_cover=0, rough=.82, curb=(.07, .065, .055), moss=.45),
        cliff=dict(a=(.014, .012, .012), b=(.085, .07, .064), emit=(1.0, .25, .03), emit_strength=1.4, rough=.8, columns=5.5, top=(.025, .045, .012)),
        scatter=dict(rocks=.55, rock=((.04, .038, .032), (.13, .12, .1)), moss=.65, shards=.16, shard=(.35, .18, .65), shard_emit=(.6, .3, 1.0)),
    ),
    # Stage 1-3 The Broken Frequency (2026-12-09): Ashen Divide, a volcanic canyon floor under a fall of fine grey ash.
    # Ash-dusted basalt ground with a few thin amber magma fissures and embers; the road is the old transport way of the
    # transmission station: dark basalt-and-iron plates with weathered seams and small amber energy markings, so it
    # reads clearly against the pale ash; obsidian-black columnar cliffs with a faint amber glow below.
    'ashen': dict(
        world=(.04, .03, .04), sun=(1.0, .88, .76), sun_strength=3.2,
        relief=(12, 5), ground=((.03, .028, .029), (.1, .092, .09)), patch=(.075, .068, .066), patch_amt=.3,
        grain=(.1, .094, .092), rough=.95,
        crack=dict(scale=.45, width=.006, color=(1.0, .3, .04), strength=3.4, cover=.38),
        specks=dict(scale=7.0, size=.022, color=(1.0, .45, .1), strength=1.6, cover=.22),
        road=dict(kind='tile', scale=1.7, a=(.022, .02, .022), b=(.07, .065, .068), seam=(.35, .22, .1), seam_w=.012,
                  seam_emit=(1.0, .5, .12), seam_strength=.45, seam_cover=.14, rough=.48, curb=(.1, .09, .085)),
        cliff=dict(a=(.008, .007, .008), b=(.06, .05, .05), emit=(1.0, .3, .04), emit_strength=2.4, rough=.6, columns=5.5, top=(.13, .125, .12)),
        scatter=dict(rocks=.55, rock=((.025, .022, .022), (.09, .08, .078)), shards=.05, shard=(.006, .005, .008), shard_emit=(1.0, .35, .05), relics=.35),
    ),
    # Chapter 3 (2026-12-15): one ground per map. Root-crossed forest floor, overgrown town paving, tended garden, blighted soil, violet root court.
    'grovegate': dict(
        world=(0.028, 0.042, 0.04),
        sun=(1, 0.94, 0.8),
        sun_strength=3.5,
        grass=dict(density=1000, length=8, a=(0.025, 0.05, 0.012), b=(0.09, 0.14, 0.03), dry=(0.16, 0.12, 0.05)),
        relief=(13, 6),
        ground=((0.014, 0.02, 0.008), (0.065, 0.085, 0.025)),
        patch=(0.06, 0.042, 0.022),
        patch_amt=0.6,
        grain=(0.09, 0.12, 0.04),
        rough=0.92,
        specks=dict(scale=8, size=0.02, color=(0.55, 0.9, 0.5), strength=1, cover=0.35),
        road=dict(kind='flag', scale=2.5, a=(0.15, 0.14, 0.11), b=(0.31, 0.29, 0.22), seam=(0.03, 0.06, 0.015), seam_w=0.07, seam_emit=(0.3, 1, 0.4), seam_strength=0, seam_cover=0, rough=0.8, curb=(0.09, 0.075, 0.045), moss=0.7),
        cliff=dict(a=(0.03, 0.022, 0.014), b=(0.12, 0.09, 0.055), emit=(0.5, 1, 0.4), emit_strength=0, rough=0.9, top=(0.03, 0.07, 0.012)),
        scatter=dict(rocks=0.55, rock=((0.04, 0.045, 0.03), (0.13, 0.13, 0.1)), moss=0.8, shards=0.05, shard=(0.2, 0.4, 0.2), shard_emit=(0.4, 1, 0.5)),
    ),
    'grovetown': dict(
        world=(0.04, 0.042, 0.035),
        sun=(1, 0.9, 0.72),
        sun_strength=3.7,
        grass=dict(density=600, length=6, a=(0.045, 0.06, 0.015), b=(0.14, 0.15, 0.045), dry=(0.2, 0.15, 0.06)),
        relief=(9, 4),
        ground=((0.035, 0.034, 0.02), (0.13, 0.125, 0.075)),
        patch=(0.04, 0.07, 0.018),
        patch_amt=0.6,
        grain=(0.15, 0.15, 0.09),
        rough=0.88,
        slabs=dict(scale=1.9, seam=0.035),
        road=dict(kind='flag', scale=2, a=(0.21, 0.185, 0.14), b=(0.38, 0.34, 0.26), seam=(0.05, 0.07, 0.02), seam_w=0.05, seam_emit=(0.3, 1, 0.4), seam_strength=0, seam_cover=0, rough=0.78, curb=(0.16, 0.14, 0.1), moss=0.4),
        cliff=dict(a=(0.04, 0.032, 0.02), b=(0.16, 0.13, 0.085), emit=(0.5, 1, 0.4), emit_strength=0, rough=0.9, top=(0.05, 0.075, 0.018)),
        scatter=dict(rocks=0.7, rock=((0.07, 0.065, 0.05), (0.2, 0.19, 0.15)), moss=0.5, shards=0, shard=(0.2, 0.4, 0.2), shard_emit=(0.4, 1, 0.5)),
    ),
    'grovegarden': dict(
        world=(0.03, 0.045, 0.055),
        sun=(0.98, 0.96, 0.9),
        sun_strength=3.5,
        grass=dict(density=1150, length=5, a=(0.018, 0.055, 0.028), b=(0.06, 0.15, 0.07), dry=(0.1, 0.15, 0.08)),
        relief=(6, 3),
        ground=((0.01, 0.032, 0.018), (0.045, 0.11, 0.055)),
        patch=(0.06, 0.04, 0.09),
        patch_amt=0.35,
        grain=(0.07, 0.15, 0.08),
        rough=0.85,
        specks=dict(scale=9, size=0.026, color=(0.45, 0.8, 1), strength=2.2, cover=0.5),
        road=dict(kind='tile', scale=1.8, a=(0.26, 0.25, 0.21), b=(0.45, 0.44, 0.37), seam=(0.42, 0.32, 0.14), seam_w=0.02, seam_emit=(0.5, 0.9, 1), seam_strength=0.35, seam_cover=0.3, rough=0.5, curb=(0.4, 0.31, 0.14), gold=True, moss=0.25),
        cliff=dict(a=(0.02, 0.028, 0.022), b=(0.1, 0.12, 0.09), emit=(0.4, 0.8, 1), emit_strength=1.5, rough=0.85, top=(0.02, 0.08, 0.03)),
        scatter=dict(rocks=0.3, rock=((0.07, 0.08, 0.07), (0.2, 0.21, 0.18)), moss=0.6, shards=0.2, shard=(0.2, 0.4, 0.6), shard_emit=(0.4, 0.8, 1)),
    ),
    'groveblight': dict(
        world=(0.04, 0.025, 0.05),
        sun=(0.95, 0.86, 0.92),
        sun_strength=3.1,
        grass=dict(density=450, length=7, a=(0.035, 0.025, 0.03), b=(0.1, 0.075, 0.07), dry=(0.14, 0.09, 0.1)),
        relief=(12, 5),
        ground=((0.018, 0.014, 0.016), (0.075, 0.06, 0.055)),
        patch=(0.07, 0.015, 0.085),
        patch_amt=0.65,
        grain=(0.1, 0.085, 0.08),
        rough=0.8,
        crack=dict(scale=0.48, width=0.0075, color=(0.5, 0.1, 0.85), strength=1.3, cover=0.36),
        specks=dict(scale=8, size=0.03, color=(0.8, 0.25, 1), strength=2, cover=0.5),
        road=dict(kind='flag', scale=2.7, a=(0.16, 0.14, 0.145), b=(0.3, 0.27, 0.265), seam=(0.05, 0.015, 0.07), seam_w=0.055, seam_emit=(0.6, 0.15, 1), seam_strength=0.35, seam_cover=0.28, rough=0.72, curb=(0.09, 0.07, 0.075)),
        cliff=dict(a=(0.02, 0.014, 0.018), b=(0.09, 0.065, 0.07), emit=(0.65, 0.15, 1), emit_strength=3, rough=0.85, top=(0.05, 0.03, 0.05)),
        scatter=dict(rocks=0.6, rock=((0.035, 0.03, 0.034), (0.12, 0.1, 0.11)), moss=0.15, shards=0.4, shard=(0.35, 0.1, 0.6), shard_emit=(0.6, 0.15, 1)),
    ),
    'grovethrone': dict(
        world=(0.034, 0.03, 0.055),
        sun=(1, 0.88, 0.74),
        sun_strength=3.4,
        grass=dict(density=500, length=6, a=(0.02, 0.04, 0.015), b=(0.07, 0.1, 0.03), dry=(0.11, 0.07, 0.05)),
        relief=(10, 5),
        ground=((0.022, 0.014, 0.01), (0.085, 0.055, 0.035)),
        patch=(0.025, 0.055, 0.02),
        patch_amt=0.6,
        grain=(0.11, 0.075, 0.05),
        rough=0.82,
        slabs=dict(scale=1.2, seam=0.02),
        specks=dict(scale=7, size=0.026, color=(0.7, 0.3, 1), strength=2.4, cover=0.45),
        road=dict(kind='tile', scale=1.5, a=(0.12, 0.105, 0.085), b=(0.24, 0.21, 0.165), seam=(0.52, 0.36, 0.13), seam_w=0.02, seam_emit=(0.65, 0.25, 1), seam_strength=0.5, seam_cover=0.35, rough=0.5, curb=(0.42, 0.28, 0.1), gold=True, moss=0.3),
        cliff=dict(a=(0.02, 0.013, 0.01), b=(0.1, 0.065, 0.04), emit=(0.65, 0.2, 1), emit_strength=2.5, rough=0.88, top=(0.03, 0.055, 0.02)),
        scatter=dict(rocks=0.4, rock=((0.04, 0.03, 0.026), (0.13, 0.1, 0.08)), moss=0.5, shards=0.4, shard=(0.4, 0.15, 0.7), shard_emit=(0.65, 0.2, 1)),
    ),
    # Chapter 5 (2026-12-15): one ground per map. Broken gate plaza, astral city paving, engraved ring floor, machine deck, black and gold court.
    'nexusgate': dict(
        world=(0.04, 0.028, 0.075),
        sun=(1, 0.9, 0.82),
        sun_strength=3.3,
        relief=(13, 5),
        ground=((0.026, 0.022, 0.038), (0.1, 0.088, 0.13)),
        patch=(0.1, 0.05, 0.16),
        patch_amt=0.5,
        grain=(0.13, 0.115, 0.16),
        rough=0.62,
        crack=dict(scale=0.42, width=0.008, color=(0.42, 0.13, 0.9), strength=1.2, cover=0.36),
        specks=dict(scale=6, size=0.024, color=(1, 0.75, 0.4), strength=3, cover=0.3),
        road=dict(kind='flag', scale=1.8, a=(0.13, 0.115, 0.16), b=(0.27, 0.24, 0.3), seam=(0.5, 0.34, 0.13), seam_w=0.03, seam_emit=(0.6, 0.25, 1), seam_strength=0.5, seam_cover=0.3, rough=0.45, curb=(0.5, 0.34, 0.13), gold=True),
        cliff=dict(a=(0.015, 0.012, 0.025), b=(0.085, 0.07, 0.11), emit=(0.6, 0.2, 1), emit_strength=6, rough=0.55),
        scatter=dict(rocks=0.8, rock=((0.03, 0.026, 0.042), (0.11, 0.095, 0.14)), shards=0.4, shard=(0.4, 0.15, 0.8), shard_emit=(0.6, 0.2, 1), relics=0.2),
    ),
    'nexuscity': dict(
        world=(0.04, 0.035, 0.07),
        sun=(1, 0.92, 0.8),
        sun_strength=3.5,
        relief=(6, 2.5),
        ground=((0.055, 0.05, 0.07), (0.175, 0.16, 0.195)),
        patch=(0.06, 0.045, 0.12),
        patch_amt=0.45,
        grain=(0.2, 0.185, 0.21),
        rough=0.45,
        slabs=dict(scale=2.1, seam=0.022),
        specks=dict(scale=8, size=0.026, color=(1, 0.72, 0.3), strength=3, cover=0.4),
        road=dict(kind='tile', scale=1.7, a=(0.3, 0.27, 0.25), b=(0.46, 0.42, 0.375), seam=(0.65, 0.44, 0.16), seam_w=0.022, seam_emit=(1, 0.6, 0.2), seam_strength=0.6, seam_cover=0.4, rough=0.35, curb=(0.6, 0.41, 0.15), gold=True),
        cliff=dict(a=(0.025, 0.02, 0.035), b=(0.12, 0.1, 0.14), emit=(1, 0.55, 0.2), emit_strength=2.5, rough=0.5),
        scatter=dict(rocks=0.4, rock=((0.06, 0.055, 0.07), (0.2, 0.18, 0.2)), shards=0.15, shard=(0.5, 0.35, 0.15), shard_emit=(1, 0.6, 0.2), relics=0.35),
    ),
    'nexusrings': dict(
        world=(0.03, 0.03, 0.085),
        sun=(0.92, 0.9, 1),
        sun_strength=3.2,
        relief=(6, 2),
        ground=((0.012, 0.014, 0.036), (0.05, 0.055, 0.11)),
        patch=(0.085, 0.05, 0.14),
        patch_amt=0.4,
        grain=(0.07, 0.075, 0.14),
        rough=0.4,
        inlay=dict(every=1.9, width=0.011, color=(0.5, 0.35, 0.14)),
        specks=dict(scale=11, size=0.024, color=(0.8, 0.85, 1), strength=4, cover=0.6),
        road=dict(kind='tile', scale=2.2, a=(0.09, 0.085, 0.14), b=(0.19, 0.18, 0.26), seam=(0.7, 0.48, 0.18), seam_w=0.022, seam_emit=(1, 0.65, 0.25), seam_strength=0.7, seam_cover=0.4, rough=0.28, curb=(0.62, 0.43, 0.16), gold=True),
        cliff=dict(a=(0.01, 0.01, 0.03), b=(0.055, 0.055, 0.12), emit=(0.4, 0.35, 1), emit_strength=5, rough=0.45),
        scatter=dict(rocks=0.4, rock=((0.02, 0.02, 0.045), (0.075, 0.075, 0.14)), shards=0.2, shard=(0.3, 0.25, 0.8), shard_emit=(0.45, 0.35, 1), relics=0.45),
    ),
    'nexusheart': dict(
        world=(0.045, 0.024, 0.07),
        sun=(1, 0.87, 0.82),
        sun_strength=3.1,
        relief=(5, 2),
        ground=((0.016, 0.014, 0.02), (0.06, 0.055, 0.07)),
        patch=(0.11, 0.035, 0.06),
        patch_amt=0.4,
        grain=(0.08, 0.07, 0.085),
        rough=0.38,
        slabs=dict(scale=1, seam=0.018),
        crack=dict(scale=0.55, width=0.0075, color=(0.6, 0.1, 0.8), strength=1.2, cover=0.36),
        road=dict(kind='tile', scale=1.4, a=(0.13, 0.12, 0.14), b=(0.25, 0.23, 0.255), seam=(0.55, 0.12, 0.75), seam_w=0.02, seam_emit=(0.75, 0.2, 1), seam_strength=1, seam_cover=0.45, rough=0.35, curb=(0.36, 0.25, 0.11), gold=True),
        cliff=dict(a=(0.012, 0.009, 0.016), b=(0.06, 0.048, 0.065), emit=(0.8, 0.15, 0.9), emit_strength=7, rough=0.45),
        scatter=dict(rocks=0.45, rock=((0.022, 0.019, 0.026), (0.085, 0.075, 0.09)), shards=0.35, shard=(0.55, 0.12, 0.7), shard_emit=(0.8, 0.15, 1), relics=0.4),
    ),
    'nexusthrone': dict(
        world=(0.045, 0.03, 0.065),
        sun=(1, 0.88, 0.72),
        sun_strength=3.4,
        relief=(4, 1.5),
        ground=((0.007, 0.005, 0.012), (0.032, 0.024, 0.045)),
        patch=(0.075, 0.02, 0.12),
        patch_amt=0.5,
        grain=(0.045, 0.035, 0.06),
        rough=0.2,
        slabs=dict(scale=0.75, seam=0.01),
        inlay=dict(every=2.4, width=0.013, color=(0.7, 0.47, 0.17)),
        specks=dict(scale=6, size=0.026, color=(1, 0.68, 0.25), strength=3.5, cover=0.4),
        road=dict(kind='tile', scale=1.1, a=(0.16, 0.05, 0.22), b=(0.26, 0.095, 0.33), seam=(0.85, 0.6, 0.24), seam_w=0.022, seam_emit=(1, 0.65, 0.2), seam_strength=0.7, seam_cover=0.5, rough=0.24, curb=(0.75, 0.52, 0.2), gold=True),
        cliff=dict(a=(0.008, 0.005, 0.014), b=(0.05, 0.035, 0.07), emit=(0.65, 0.15, 1), emit_strength=6, rough=0.35),
        scatter=dict(rocks=0.25, rock=((0.014, 0.01, 0.022), (0.06, 0.045, 0.08)), shards=0.3, shard=(0.5, 0.12, 0.8), shard_emit=(0.7, 0.2, 1), relics=0.5),
    ),
    # Chapter 2 (2026-12-15): one ground per map. Silt flats, laboratory deck, drowned street paving, temple stone, palace floor.
    'tideflats': dict(
        world=(.025, .05, .065), sun=(.92, .96, 1.0), sun_strength=3.3,
        relief=(13, 5), ground=((.03, .034, .03), (.105, .105, .085)), patch=(.2, .175, .12), patch_amt=.5,
        grain=(.13, .13, .11), rough=.72,
        pools=dict(level=-1.5, color=(.005, .03, .04), emit=(.05, .5, .55), strength=.05),
        specks=dict(scale=8.0, size=.022, color=(.2, .9, 1.0), strength=2.0, cover=.3),
        road=dict(kind='flag', scale=2.5, a=(.17, .165, .14), b=(.35, .33, .27), seam=(.035, .05, .045), seam_w=.05,
                  seam_emit=(.1, .8, .9), seam_strength=.0, seam_cover=0, rough=.5, curb=(.085, .075, .055), moss=.3),
        cliff=dict(a=(.015, .02, .02), b=(.1, .1, .085), emit=(.1, .75, .9), emit_strength=2.0, rough=.5),
        scatter=dict(rocks=.75, rock=((.025, .03, .03), (.11, .12, .105)), shards=.1, shard=(.05, .4, .5), shard_emit=(.1, .8, .9)),
    ),
    'tidelab': dict(
        world=(.02, .05, .06), sun=(.85, .95, 1.0), sun_strength=3.2,
        relief=(7, 2.5), ground=((.014, .022, .026), (.055, .075, .08)), patch=(.1, .045, .025), patch_amt=.3,
        grain=(.07, .09, .095), rough=.6, slabs=dict(scale=1.1, seam=.016),
        pools=dict(level=-3.0, color=(.004, .03, .032), emit=(.04, .75, .6), strength=.1),
        crack=dict(scale=.5, width=.005, color=(.08, .9, .8), strength=2.2, cover=.3),
        road=dict(kind='tile', scale=1.9, a=(.07, .085, .09), b=(.17, .2, .205), seam=(.02, .05, .055), seam_w=.02,
                  seam_emit=(.1, .9, 1.0), seam_strength=.7, seam_cover=.25, rough=.34, curb=(.2, .15, .07)),
        cliff=dict(a=(.008, .016, .02), b=(.055, .08, .085), emit=(.08, .95, .8), emit_strength=4.5, rough=.45),
        scatter=dict(rocks=.6, rock=((.015, .024, .028), (.07, .09, .095)), shards=.3, shard=(.05, .5, .5), shard_emit=(.1, .9, .85)),
    ),
    'tidecity': dict(
        world=(.02, .045, .07), sun=(.88, .95, 1.0), sun_strength=3.4,
        relief=(10, 4), ground=((.032, .046, .05), (.12, .145, .14)), patch=(.04, .075, .06), patch_amt=.6,
        grain=(.14, .16, .155), rough=.74, slabs=dict(scale=1.7, seam=.03),
        pools=dict(level=-2.6, color=(.003, .018, .035), emit=(.03, .3, .65), strength=.06),
        road=dict(kind='flag', scale=2.1, a=(.24, .25, .225), b=(.42, .42, .37), seam=(.03, .06, .055), seam_w=.045,
                  seam_emit=(.1, .8, .9), seam_strength=.0, seam_cover=0, rough=.5, curb=(.15, .16, .145), moss=.35),
        cliff=dict(a=(.015, .025, .03), b=(.11, .13, .13), emit=(.08, .5, 1.0), emit_strength=2.0, rough=.5),
        scatter=dict(rocks=.6, rock=((.03, .045, .05), (.14, .165, .16)), shards=.1, shard=(.05, .4, .6), shard_emit=(.1, .7, 1.0)),
    ),
    'tidetemple': dict(
        world=(.018, .04, .075), sun=(.84, .93, 1.0), sun_strength=3.3,
        relief=(8, 3), ground=((.01, .02, .035), (.04, .065, .095)), patch=(.02, .085, .1), patch_amt=.45,
        grain=(.06, .085, .115), rough=.56, slabs=dict(scale=.8, seam=.012),
        crack=dict(scale=.42, width=.0065, color=(.06, .6, .85), strength=1.3, cover=.36),
        specks=dict(scale=9.0, size=.022, color=(.2, .9, 1.0), strength=3.0, cover=.35),
        road=dict(kind='tile', scale=2.3, a=(.2, .23, .25), b=(.38, .42, .43), seam=(.5, .38, .18), seam_w=.02,
                  seam_emit=(.15, .85, 1.0), seam_strength=.8, seam_cover=.3, rough=.32, curb=(.35, .26, .12), gold=True),
        cliff=dict(a=(.006, .013, .025), b=(.045, .07, .1), emit=(.1, .8, 1.0), emit_strength=5.5, rough=.4),
        scatter=dict(rocks=.55, rock=((.012, .022, .035), (.06, .085, .115)), shards=.35, shard=(.05, .5, .7), shard_emit=(.1, .85, 1.0)),
    ),
    'tidepalace': dict(
        world=(.035, .03, .075), sun=(.95, .92, 1.0), sun_strength=3.3,
        relief=(8, 3), ground=((.018, .02, .036), (.07, .07, .1)), patch=(.15, .05, .075), patch_amt=.5,
        grain=(.1, .09, .12), rough=.6, slabs=dict(scale=1.0, seam=.016),
        pools=dict(level=-2.9, color=(.006, .022, .05), emit=(.05, .6, .9), strength=.09),
        specks=dict(scale=8.0, size=.03, color=(1.0, .45, .6), strength=2.4, cover=.35),
        road=dict(kind='tile', scale=1.6, a=(.11, .15, .19), b=(.23, .29, .33), seam=(.75, .52, .22), seam_w=.02,
                  seam_emit=(1.0, .7, .3), seam_strength=.35, seam_cover=.4, rough=.28, curb=(.6, .42, .18), gold=True),
        cliff=dict(a=(.012, .014, .03), b=(.08, .07, .11), emit=(.15, .7, 1.0), emit_strength=5.0, rough=.4),
        scatter=dict(rocks=.6, rock=((.03, .025, .04), (.14, .1, .13)), shards=.3, shard=(.6, .2, .35), shard_emit=(1.0, .4, .6)),
    ),
    # Chapter 4 (2026-12-15): one ground per map. Trodden village snow, scraped mine floor, clear ice over a city, polished observatory frost, black citadel stone.
    'frosttown': dict(
        world=(0.055, 0.065, 0.1),
        sun=(1, 0.94, 0.88),
        sun_strength=2.8,
        relief=(13, 5),
        ground=((0.24, 0.27, 0.34), (0.5, 0.54, 0.62)),
        patch=(0.1, 0.085, 0.07),
        patch_amt=0.5,
        grain=(0.6, 0.64, 0.72),
        rough=0.75,
        road=dict(kind='flag', scale=2.3, a=(0.1, 0.1, 0.11), b=(0.22, 0.22, 0.23), seam=(0.6, 0.65, 0.74), seam_w=0.06, seam_emit=(0.3, 0.5, 1), seam_strength=0, seam_cover=0, rough=0.65, curb=(0.12, 0.1, 0.085)),
        cliff=dict(a=(0.04, 0.055, 0.08), b=(0.2, 0.25, 0.33), emit=(0.2, 0.5, 1), emit_strength=0.6, rough=0.5, top=(0.55, 0.6, 0.7)),
        scatter=dict(rocks=0.6, rock=((0.06, 0.065, 0.08), (0.17, 0.18, 0.21)), snow=0.9, shards=0.15, shard=(0.25, 0.5, 0.8), shard_emit=(0.2, 0.55, 1)),
    ),
    'frostpit': dict(
        world=(0.045, 0.055, 0.08),
        sun=(1, 0.93, 0.84),
        sun_strength=3.1,
        relief=(14, 7),
        ground=((0.07, 0.08, 0.1), (0.22, 0.245, 0.29)),
        patch=(0.5, 0.55, 0.64),
        patch_amt=0.75,
        grain=(0.28, 0.31, 0.37),
        rough=0.7,
        pools=dict(level=-3.2, color=(0.02, 0.1, 0.2), emit=(0.05, 0.35, 0.9), strength=0.06, ice=True),
        crack=dict(scale=0.5, width=0.006, color=(0.15, 0.55, 1), strength=2.4, cover=0.35),
        road=dict(kind='tile', scale=1.5, a=(0.08, 0.085, 0.095), b=(0.17, 0.18, 0.2), seam=(0.3, 0.22, 0.12), seam_w=0.03, seam_emit=(1, 0.55, 0.15), seam_strength=0.25, seam_cover=0.15, rough=0.5, curb=(0.2, 0.15, 0.08)),
        cliff=dict(a=(0.03, 0.045, 0.07), b=(0.17, 0.23, 0.32), emit=(0.1, 0.5, 1), emit_strength=3, rough=0.35),
        scatter=dict(rocks=0.9, rock=((0.04, 0.048, 0.062), (0.15, 0.17, 0.21)), snow=0.5, shards=0.6, shard=(0.1, 0.35, 0.7), shard_emit=(0.1, 0.5, 1)),
    ),
    'frostcity': dict(
        world=(0.035, 0.06, 0.1),
        sun=(0.9, 0.96, 1),
        sun_strength=3,
        relief=(6, 2.5),
        ground=((0.035, 0.085, 0.125), (0.12, 0.23, 0.31)),
        patch=(0.48, 0.56, 0.66),
        patch_amt=0.85,
        grain=(0.16, 0.28, 0.37),
        rough=0.14,
        slabs=dict(scale=0.6, seam=0.008),
        specks=dict(scale=6, size=0.04, color=(1, 0.65, 0.3), strength=1.6, cover=0.3),
        road=dict(kind='flag', scale=1.9, a=(0.24, 0.27, 0.31), b=(0.42, 0.46, 0.51), seam=(0.06, 0.16, 0.25), seam_w=0.04, seam_emit=(0.2, 0.6, 1), seam_strength=0.3, seam_cover=0.2, rough=0.45, curb=(0.5, 0.56, 0.65)),
        cliff=dict(a=(0.015, 0.07, 0.13), b=(0.12, 0.3, 0.45), emit=(0.1, 0.5, 1), emit_strength=3, rough=0.1, ice=True),
        scatter=dict(rocks=0.35, rock=((0.1, 0.12, 0.15), (0.24, 0.28, 0.33)), snow=0.7, shards=0.7, shard=(0.2, 0.45, 0.65), shard_emit=(0.1, 0.45, 1)),
    ),
    'frostdome': dict(
        world=(0.04, 0.045, 0.1),
        sun=(0.88, 0.92, 1),
        sun_strength=2.7,
        relief=(7, 3),
        ground=((0.1, 0.115, 0.17), (0.26, 0.29, 0.38)),
        patch=(0.55, 0.6, 0.7),
        patch_amt=0.65,
        grain=(0.3, 0.335, 0.43),
        rough=0.5,
        slabs=dict(scale=0.95, seam=0.015),
        specks=dict(scale=10, size=0.022, color=(0.75, 0.85, 1), strength=3, cover=0.5),
        road=dict(kind='tile', scale=2.1, a=(0.23, 0.25, 0.32), b=(0.38, 0.41, 0.49), seam=(0.6, 0.66, 0.78), seam_w=0.028, seam_emit=(0.3, 0.55, 1), seam_strength=0.7, seam_cover=0.3, rough=0.35, curb=(0.45, 0.36, 0.18), gold=True),
        cliff=dict(a=(0.025, 0.035, 0.075), b=(0.14, 0.18, 0.3), emit=(0.2, 0.45, 1), emit_strength=2.5, rough=0.3),
        scatter=dict(rocks=0.4, rock=((0.06, 0.07, 0.1), (0.17, 0.19, 0.25)), snow=0.8, shards=0.3, shard=(0.25, 0.4, 0.8), shard_emit=(0.2, 0.45, 1)),
    ),
    'frostkeep': dict(
        world=(0.04, 0.04, 0.075),
        sun=(0.94, 0.93, 1),
        sun_strength=3.1,
        relief=(11, 5),
        ground=((0.03, 0.034, 0.05), (0.1, 0.115, 0.15)),
        patch=(0.46, 0.51, 0.61),
        patch_amt=0.7,
        grain=(0.14, 0.155, 0.2),
        rough=0.45,
        slabs=dict(scale=1.15, seam=0.02),
        crack=dict(scale=0.45, width=0.007, color=(0.15, 0.5, 1), strength=3, cover=0.32),
        road=dict(kind='tile', scale=1.3, a=(0.2, 0.215, 0.25), b=(0.36, 0.385, 0.43), seam=(0.16, 0.035, 0.05), seam_w=0.025, seam_emit=(0.3, 0.6, 1), seam_strength=0.4, seam_cover=0.2, rough=0.4, curb=(0.55, 0.6, 0.7), gold=True),
        cliff=dict(a=(0.015, 0.02, 0.035), b=(0.08, 0.1, 0.15), emit=(0.12, 0.5, 1), emit_strength=4.5, rough=0.3),
        scatter=dict(rocks=0.5, rock=((0.025, 0.03, 0.045), (0.1, 0.115, 0.15)), snow=0.5, shards=0.8, shard=(0.12, 0.35, 0.75), shard_emit=(0.1, 0.45, 1)),
    ),
    # <<< map-specific kits
    'frostvoid': dict(
        world=(.06, .075, .12), sun=(.95, .97, 1.0), sun_strength=3.0,
        relief=(12, 4), ground=((.3, .35, .45), (.62, .67, .76)), patch=(.05, .06, .08), patch_amt=.35,
        grain=(.72, .77, .86), rough=.55,
        pools=dict(level=-2.0, color=(.07, .17, .27), emit=(.1, .35, .9), strength=.02, ice=True),
        specks=dict(scale=12.0, size=.02, color=(.7, .85, 1.0), strength=3.0, cover=.5),
        road=dict(kind='flag', scale=2.9, a=(.12, .14, .17), b=(.25, .28, .32), seam=(.7, .76, .85), seam_w=.05,
                  seam_emit=(.3, .5, 1.0), seam_strength=0.0, seam_cover=0, rough=.55, curb=(.1, .115, .14)),
        cliff=dict(a=(.05, .12, .22), b=(.3, .5, .7), emit=(.2, .5, 1.0), emit_strength=1.5, rough=.15, ice=True),
        scatter=dict(rocks=.6, rock=((.06, .07, .09), (.16, .18, .22)), snow=.8, shards=.35, shard=(.25, .5, .8), shard_emit=(.2, .55, 1.0)),
    ),
    'nexus': dict(
        world=(.045, .028, .08), sun=(1.0, .9, .8), sun_strength=3.3,
        relief=(8, 3), ground=((.012, .01, .02), (.06, .05, .08)), patch=(.09, .04, .14), patch_amt=.35,
        grain=(.08, .07, .1), rough=.55,
        crack=dict(scale=.5, width=.006, color=(.55, .18, 1.0), strength=4.0, cover=.38),
        slabs=dict(scale=1.4, seam=.02),
        specks=dict(scale=6.0, size=.025, color=(1.0, .7, .3), strength=4.0, cover=.35),
        road=dict(kind='tile', scale=2.4, a=(.03, .026, .045), b=(.085, .07, .105), seam=(1.0, .62, .18), seam_w=.022,
                  seam_emit=(1.0, .55, .15), seam_strength=1.4, seam_cover=.6, rough=.3, curb=(.6, .4, .15), gold=True),
        cliff=dict(a=(.012, .01, .02), b=(.07, .055, .09), emit=(.65, .2, 1.0), emit_strength=6.0, rough=.5),
        scatter=dict(rocks=.45, rock=((.02, .018, .03), (.08, .065, .1)), shards=.3, shard=(.4, .15, .8), shard_emit=(.7, .25, 1.0), relics=.25),
    ),
}


# ------------------------------------------------------------------------------------ helpers
def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def fbm(xs, ys, scale, octaves, seed, z=0.0):
    out = np.empty(len(xs))
    off = Vector((seed * 17.3 % 97, seed * 7.1 % 89, z))
    for i in range(len(xs)):
        out[i] = noise.fractal(Vector((xs[i] / scale, ys[i] / scale, 0)) + off, 1.0, 2.0, octaves)
    return out


def route_distance(px, py, points):
    pts = np.asarray(points, float)
    a, b = pts[:-1], pts[1:]
    ab = b - a; ll = np.maximum((ab ** 2).sum(1), 1e-9)
    best = np.full(len(px), 1e9)
    for k in range(0, len(px), 4096):
        x = px[k:k + 4096, None]; y = py[k:k + 4096, None]
        t = np.clip(((x - a[:, 0]) * ab[:, 0] + (y - a[:, 1]) * ab[:, 1]) / ll, 0, 1)
        dx = x - (a[:, 0] + t * ab[:, 0]); dy = y - (a[:, 1] + t * ab[:, 1])
        best[k:k + 4096] = np.sqrt(dx * dx + dy * dy).min(1)
    return best


def rounded_rect_sdf(x, y, l, t, r, b, rad):
    cx, cy, hx, hy = (l + r) / 2, (t + b) / 2, (r - l) / 2 - rad, (b - t) / 2 - rad
    qx = np.abs(x - cx) - hx; qy = np.abs(y - cy) - hy
    return np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2) + np.minimum(np.maximum(qx, qy), 0) - rad


class NB:
    """Tiny node-building helper."""
    def __init__(self, mat):
        mat.use_nodes = True
        self.nt = mat.node_tree; self.nt.nodes.clear(); self.x = 0

    def n(self, kind, **inputs):
        node = self.nt.nodes.new(kind); node.location = (self.x, 0); self.x += 30
        for k, v in inputs.items():
            if k.startswith('_'):
                setattr(node, k[1:], v); continue
            self.set(node.inputs[k], v)
        return node

    def set(self, sock, v):
        if hasattr(v, 'is_output') or (hasattr(v, 'bl_idname') and hasattr(v, 'links')):
            self.nt.links.new(v, sock)
        elif isinstance(v, (tuple, list)) and len(v) == 3 and sock.type == 'RGBA':
            sock.default_value = (*v, 1.0)
        else:
            sock.default_value = v

    def link(self, a, b): self.nt.links.new(a, b)

    def math(self, op, a, b=0.0, clamp=False):
        m = self.n('ShaderNodeMath', _operation=op, _use_clamp=clamp)
        self.set(m.inputs[0], a); self.set(m.inputs[1], b)
        return m.outputs[0]

    def mrange(self, v, a, b, c=0.0, d=1.0, smooth=True):
        m = self.n('ShaderNodeMapRange', _interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR')
        self.set(m.inputs['Value'], v); m.inputs['From Min'].default_value = a; m.inputs['From Max'].default_value = b
        m.inputs['To Min'].default_value = c; m.inputs['To Max'].default_value = d
        return m.outputs['Result']

    def mix(self, fac, a, b):
        m = self.n('ShaderNodeMix', _data_type='RGBA')
        self.set(m.inputs[0], fac); self.set(m.inputs[6], a); self.set(m.inputs[7], b)
        return m.outputs[2]

    def attr(self, name):
        return self.n('ShaderNodeAttribute', _attribute_name=name, _attribute_type='GEOMETRY').outputs['Fac']

    def noise(self, co, scale, detail=6.0, rough=.55, dist=0.0):
        t = self.n('ShaderNodeTexNoise', Scale=scale, Detail=detail, Roughness=rough, Distortion=dist)
        self.link(co, t.inputs['Vector']); return t

    def voronoi(self, co, scale, feature='F1', rand=1.0):
        t = self.n('ShaderNodeTexVoronoi', _feature=feature, Scale=scale, Randomness=rand)
        self.link(co, t.inputs['Vector']); return t

    def bsdf(self, color, rough, metal=0.0, emit=None, emit_strength=0.0, normal=None, coat=0.0):
        b = self.n('ShaderNodeBsdfPrincipled')
        self.set(b.inputs['Base Color'], color); self.set(b.inputs['Roughness'], rough); self.set(b.inputs['Metallic'], metal)
        if emit is not None:
            self.set(b.inputs['Emission Color'], emit); self.set(b.inputs['Emission Strength'], emit_strength)
        if normal is not None: self.link(normal, b.inputs['Normal'])
        if coat: b.inputs['Coat Weight'].default_value = coat
        return b.outputs[0]

    def bump(self, height, strength, distance=.01, normal=None):
        b = self.n('ShaderNodeBump', Strength=strength, Distance=distance)
        self.set(b.inputs['Height'], height)
        if normal is not None: self.link(normal, b.inputs['Normal'])
        return b.outputs['Normal']

    def mixshader(self, fac, a, b):
        m = self.n('ShaderNodeMixShader'); self.set(m.inputs[0], fac); self.link(a, m.inputs[1]); self.link(b, m.inputs[2])
        return m.outputs[0]


def masked_emission(nb, co, spec, salt):
    """Return (mask socket) for sparse glowing cracks/specks that only appear in some zones."""
    zone = nb.mrange(nb.noise(co, .35 + salt * .01, 3).outputs['Fac'], 1 - spec['cover'] - .05, 1 - spec['cover'] + .1)
    return zone


# ------------------------------------------------------------------------------------ materials
def terrain_material(kit, K, width):
    mat = bpy.data.materials.new('SB_Terrain_' + kit); nb = NB(mat)
    co = nb.n('ShaderNodeTexCoord').outputs['Object']
    d = nb.attr('road'); hgt = nb.attr('hgt'); edge = nb.attr('edge')
    warp = nb.noise(co, 9.0, 4).outputs['Fac']
    # ---- ground
    g1 = nb.noise(co, .9, 8, .6).outputs['Fac']
    g2 = nb.noise(co, 4.5, 6, .55).outputs['Fac']
    gcol = nb.mix(nb.mrange(g1, .25, .8), nb.mix(.35, K['ground'][0], K['ground'][1]), K['ground'][1])
    gcol = nb.mix(nb.math('MULTIPLY', nb.mrange(g2, .4, .75), .35), gcol, K['grain'])
    patch = nb.math('MULTIPLY', nb.mrange(nb.noise(co, .38, 5, .5, .3).outputs['Fac'], .52, .66), K['patch_amt'])
    gcol = nb.mix(patch, gcol, K['patch'])
    pebble = nb.voronoi(co, 22.0)
    peb = nb.mrange(pebble.outputs['Distance'], .0, .35, 1.0, 0.0)
    gravel = nb.math('MULTIPLY', nb.mrange(pebble.outputs['Distance'], .18, .3, 1, 0), nb.mrange(pebble.outputs['Color'], .5, .55, 0, 1, False))
    gcol = nb.mix(nb.math('MULTIPLY', gravel, .55), gcol, nb.mix(.6, K['grain'], K['ground'][1]))
    gcol = nb.mix(nb.math('MULTIPLY', nb.mrange(pebble.outputs['Distance'], .3, .45), .25), gcol, K['ground'][0])
    gheight = nb.math('ADD', nb.math('MULTIPLY', g2, .6), nb.math('MULTIPLY', peb, .35))
    gem_col, gem_str = (0, 0, 0), None
    gem = None
    if 'crack' in K:
        c = K['crack']
        rid = nb.math('ABSOLUTE', nb.math('SUBTRACT', nb.noise(co, c['scale'], 6, .5, .4).outputs['Fac'], .5))
        line = nb.mrange(rid, c['width'] * .4, c['width'], 1, 0)
        crust = nb.mrange(rid, c['width'], c['width'] * 3, 1, 0)
        zone = masked_emission(nb, co, c, 1)
        cm = nb.math('MULTIPLY', line, zone)
        gcol = nb.mix(nb.math('MULTIPLY', crust, zone), gcol, (.008, .006, .006))
        gcol = nb.mix(cm, gcol, (.05, .01, .002))
        gheight = nb.math('SUBTRACT', gheight, nb.math('MULTIPLY', nb.math('MULTIPLY', crust, zone), 1.2))
        halo = nb.math('MULTIPLY', nb.math('MULTIPLY', crust, zone), .025)
        gem = nb.math('MULTIPLY', nb.math('ADD', cm, halo), c['strength']); gem_col = c['color']
    if 'specks' in K:
        s = K['specks']
        sv = nb.voronoi(co, s['scale'] * 3)
        dot = nb.math('MULTIPLY', nb.mrange(sv.outputs['Distance'], 0, s['size'], 1, 0),
                      nb.mrange(sv.outputs['Color'], .82, .86, 0, 1, False))
        dot = nb.math('MULTIPLY', dot, masked_emission(nb, co, s, 2))
        se = nb.math('MULTIPLY', dot, s['strength'])
        if gem is None:
            gem, gem_col = se, s['color']
        else:
            col = nb.mix(dot, gem_col, s['color']); gem = nb.math('ADD', gem, se); gem_col = col
    if 'inlay' in K:
        ins = K['inlay']
        sep = nb.n('ShaderNodeSeparateXYZ'); nb.link(co, sep.inputs[0])
        ring = nb.math('LENGTH' if False else 'ADD', 0, 0)
        vl = nb.n('ShaderNodeVectorMath', _operation='LENGTH'); nb.link(co, vl.inputs[0])
        fr = nb.math('FRACT', nb.math('DIVIDE', vl.outputs['Value'], ins['every']))
        lines = nb.mrange(nb.math('ABSOLUTE', nb.math('SUBTRACT', fr, .5)), .5 - ins['width'] * 2, .5 - ins['width'], 0, 1)
        lines2 = nb.mrange(nb.math('ABSOLUTE', nb.math('SUBTRACT', nb.math('FRACT', nb.math('DIVIDE', sep.outputs['X'], ins['every'] * .5)), .5)), .5 - ins['width'] * 1.5, .5 - ins['width'] * .7, 0, 1)
        broken = nb.mrange(nb.noise(co, .6, 3).outputs['Fac'], .5, .56)
        inlay = nb.math('MULTIPLY', nb.math('MAXIMUM', lines, nb.math('MULTIPLY', lines2, .0)), broken)
        gcol = nb.mix(inlay, gcol, ins['color'])
        gheight = nb.math('ADD', gheight, nb.math('MULTIPLY', inlay, .3))
        ground_metal = nb.math('MULTIPLY', inlay, 1.0)
    else:
        ground_metal = 0.0
    if 'slabs' in K:
        sl = nb.n('ShaderNodeTexVoronoi', _feature='DISTANCE_TO_EDGE', Scale=K['slabs']['scale'], Randomness=.6); nb.link(co, sl.inputs['Vector'])
        slc = nb.voronoi(co, K['slabs']['scale'], 'F1', .6)
        sline = nb.mrange(sl.outputs['Distance'], K['slabs']['seam'] * .4, K['slabs']['seam'], 1, 0)
        ssep = nb.n('ShaderNodeSeparateColor'); nb.link(slc.outputs['Color'], ssep.inputs[0])
        gcol = nb.mix(nb.math('MULTIPLY', ssep.outputs[0], .5), gcol, K['ground'][1])
        gcol = nb.mix(sline, gcol, (.004, .003, .008))
        gheight = nb.math('SUBTRACT', nb.math('ADD', gheight, nb.math('MULTIPLY', ssep.outputs[1], .4)), nb.math('MULTIPLY', sline, 1.0))
    gnorm = nb.bump(gheight, .55, .012)
    ground = nb.bsdf(gcol, K['rough'], ground_metal, gem_col, gem if gem is not None else 0.0, gnorm)
    if 'pools' in K:
        p = K['pools']
        pm = nb.mrange(nb.math('ADD', hgt, nb.math('MULTIPLY', warp, 2.0)), p['level'] + .6, p['level'] - .8)
        pm = nb.math('MULTIPLY', pm, nb.mrange(d, width / 2 + 10, width / 2 + 30))
        pn = nb.bump(nb.noise(co, 6.0, 3).outputs['Fac'], .08 if not p.get('ice') else .25, .01)
        pool = nb.bsdf(p['color'], .03 if not p.get('ice') else .12, 0.0, p['emit'], p['strength'], pn, coat=1.0)
        ground = nb.mixshader(pm, ground, pool)
    # ---- road
    R = K['road']
    if R['kind'] == 'tile':
        sxy = nb.n('ShaderNodeSeparateXYZ'); nb.link(co, sxy.inputs[0])
        def tline(axis):
            f = nb.math('FRACT', nb.math('MULTIPLY', sxy.outputs[axis], R['scale']))
            return nb.mrange(nb.math('ABSOLUTE', nb.math('SUBTRACT', f, .5)), .5 - R['seam_w'], .5 - R['seam_w'] * .4)
        seam = nb.math('MAXIMUM', tline('X'), tline('Y'))
        cellv = nb.n('ShaderNodeVectorMath', _operation='SNAP'); nb.link(co, cellv.inputs[0]); cellv.inputs[1].default_value = (1 / R['scale'],) * 3
        cr = nb.n('ShaderNodeTexWhiteNoise', _noise_dimensions='3D'); nb.link(cellv.outputs[0], cr.inputs['Vector'])
        crand = cr.outputs['Color']
    else:
        vo = nb.n('ShaderNodeTexVoronoi', Scale=R['scale'], Randomness=.85)
        ve = nb.n('ShaderNodeTexVoronoi', _feature='DISTANCE_TO_EDGE', Scale=R['scale'], Randomness=.85)
        wv = nb.n('ShaderNodeVectorMath', _operation='ADD'); nb.link(co, wv.inputs[0])
        sc = nb.n('ShaderNodeVectorMath', _operation='SCALE'); nb.link(nb.noise(co, 3.0, 3).outputs['Color'], sc.inputs[0]); sc.inputs['Scale'].default_value = .025
        nb.link(sc.outputs[0], wv.inputs[1]); nb.link(wv.outputs[0], vo.inputs['Vector']); nb.link(wv.outputs[0], ve.inputs['Vector'])
        crand = vo.outputs['Color']
        seam = nb.mrange(ve.outputs['Distance'], R['seam_w'] * .45, R['seam_w'], 1, 0)
    wear = nb.noise(co, 7.0, 8, .65).outputs['Fac']
    sep = nb.n('ShaderNodeSeparateColor'); nb.link(crand, sep.inputs[0])
    stone = nb.mix(sep.outputs[0], R['a'], R['b'])
    stone = nb.mix(nb.math('MULTIPLY', nb.mrange(wear, .3, .75), .45), stone, nb.mix(.5, R['a'], (0, 0, 0)))
    if R.get('moss'):
        mz = nb.math('MULTIPLY', nb.mrange(nb.noise(co, 1.1, 5).outputs['Fac'], .45, .62), R['moss'])
        stone = nb.mix(nb.math('MULTIPLY', mz, nb.mrange(wear, .45, .6)), stone, (.035, .075, .014))
    edge_dirt = nb.mrange(d, width / 2 - 16, width / 2 - 1)
    stone = nb.mix(nb.math('MULTIPLY', edge_dirt, .6), stone, K['ground'][0])
    rcol = nb.mix(seam, stone, R['seam'])
    rheight = nb.math('ADD', nb.math('MULTIPLY', sep.outputs[1], .5), nb.math('MULTIPLY', wear, .4))
    rheight = nb.math('SUBTRACT', rheight, nb.math('MULTIPLY', seam, 1.2))
    rnorm = nb.bump(rheight, .7, .01)
    rem = nb.math('MULTIPLY', nb.math('MULTIPLY', seam, R['seam_strength']), masked_emission(nb, co, dict(cover=R['seam_cover']), 3)) if R['seam_strength'] else 0.0
    rmetal = nb.math('MULTIPLY', seam, 1.0) if R.get('gold') else 0.0
    rrough = nb.mix(seam, (R['rough'],) * 3, (.25,) * 3) if R.get('gold') else R['rough']
    road = nb.bsdf(rcol, rrough if not isinstance(rrough, float) else R['rough'], rmetal, R['seam_emit'], rem, rnorm)
    # curb: a ring of larger stones along the road edge
    curb_band = nb.math('MULTIPLY', nb.mrange(d, width / 2 - 7, width / 2 - 3), nb.mrange(d, width / 2 + 7, width / 2 + 11, 1, 0))
    cv = nb.voronoi(co, R['scale'] * 1.3)
    cve = nb.n('ShaderNodeTexVoronoi', _feature='DISTANCE_TO_EDGE', Scale=R['scale'] * 1.3); nb.link(co, cve.inputs['Vector'])
    cseam = nb.mrange(cve.outputs['Distance'], .012, .03, 1, 0)
    ccol = nb.mix(nb.n('ShaderNodeSeparateColor', Color=cv.outputs['Color']).outputs[0], nb.mix(.35, R['curb'], (0, 0, 0)), nb.mix(.25, R['curb'], R['b']))
    ccol = nb.mix(cseam, ccol, (.01, .008, .008))
    curb = nb.bsdf(ccol, .62 if not R.get('gold') else .3, .9 if R.get('gold') else 0.0, None, 0.0,
                   nb.bump(nb.math('SUBTRACT', nb.math('MULTIPLY', wear, .5), cseam), .6, .01))
    road_mask = nb.mrange(nb.math('ADD', d, nb.math('MULTIPLY', warp, 4.0)), width / 2 - 1, width / 2 + 2, 1, 0)
    surface = nb.mixshader(nb.math('MULTIPLY', curb_band, .92), ground, curb)
    surface = nb.mixshader(road_mask, surface, road)
    # ---- cliff skirt (by slope) and island lip
    C = K['cliff']
    geo = nb.n('ShaderNodeNewGeometry')
    nz = nb.n('ShaderNodeSeparateXYZ'); nb.link(geo.outputs['Normal'], nz.inputs[0])
    steep = nb.mrange(nz.outputs['Z'], .78, .55)
    steep = nb.math('MAXIMUM', steep, nb.mrange(edge, 2.0, 8.0))
    stretch = nb.n('ShaderNodeVectorMath', _operation='MULTIPLY'); nb.link(co, stretch.inputs[0]); stretch.inputs[1].default_value = (1.2, 1.2, 9.0)
    strata = nb.noise(stretch.outputs[0], 1.4, 6, .6, .6)
    cn = nb.noise(co, 3.0, 8, .6).outputs['Fac']
    joints = nb.n('ShaderNodeTexVoronoi', _feature='DISTANCE_TO_EDGE', Scale=C.get('columns', 1.6))
    if C.get('columns'):
        flat = nb.n('ShaderNodeVectorMath', _operation='MULTIPLY'); nb.link(co, flat.inputs[0]); flat.inputs[1].default_value = (1, 1, .05)
        nb.link(flat.outputs[0], joints.inputs['Vector'])
    else:
        nb.link(co, joints.inputs['Vector'])
    jl = nb.mrange(joints.outputs['Distance'], .0, .035, 1, 0)
    ccol2 = nb.mix(nb.mrange(nb.math('ADD', nb.math('MULTIPLY', strata.outputs['Fac'], .7), nb.math('MULTIPLY', cn, .5)), .4, .9), C['a'], C['b'])
    ccol2 = nb.mix(nb.math('MULTIPLY', jl, .45), ccol2, (.004, .003, .003))
    strata = nb.n('ShaderNodeMath', _operation='SUBTRACT'); nb.set(strata.inputs[0], strata.inputs[0].default_value); strata.inputs[0].default_value = 0
    nb.link(jl, strata.inputs[1])
    strata = type('S', (), {'outputs': {'Fac': strata.outputs[0]}})
    depth = nb.mrange(hgt, -110, -200)
    cemit = nb.math('MULTIPLY', nb.math('MULTIPLY', depth, nb.mrange(cn, .6, .72)), C['emit_strength'] * .5)
    cnorm = nb.bump(nb.math('ADD', strata.outputs['Fac'], cn), .9, .03)
    cliff = nb.bsdf(ccol2, C['rough'], 0.0, C['emit'], cemit, cnorm, coat=.6 if C.get('ice') else 0.0)
    if C.get('top'):
        topmask = nb.math('MULTIPLY', nb.mrange(hgt, -25, -5), nb.mrange(cn, .4, .55))
        cliff = nb.mixshader(topmask, cliff, nb.bsdf(C['top'], .9, normal=cnorm))
    out = nb.n('ShaderNodeOutputMaterial')
    nb.link(nb.mixshader(steep, surface, cliff), out.inputs['Surface'])
    return mat


def rock_material(name, K, kind):
    mat = bpy.data.materials.new(name); nb = NB(mat)
    co = nb.n('ShaderNodeTexCoord').outputs['Object']
    S = K['scatter']
    n1 = nb.noise(co, 2.5, 8, .6).outputs['Fac']; n2 = nb.noise(co, 14.0, 6).outputs['Fac']
    col = nb.mix(nb.mrange(nb.math('ADD', n1, nb.math('MULTIPLY', n2, .4)), .5, .95), S['rock'][0], S['rock'][1])
    geo = nb.n('ShaderNodeNewGeometry'); nz = nb.n('ShaderNodeSeparateXYZ'); nb.link(geo.outputs['Normal'], nz.inputs[0])
    up = nb.mrange(nz.outputs['Z'], .35, .75)
    rough = .7
    if S.get('moss'):
        col = nb.mix(nb.math('MULTIPLY', up, nb.mrange(n1, .35, .5)), col, (.03, .075, .012))
    if S.get('snow'):
        col = nb.mix(nb.math('MULTIPLY', up, nb.mrange(n2, .3, .45)), col, (.75, .8, .9))
    bsdf = nb.bsdf(col, rough, normal=nb.bump(nb.math('ADD', n1, n2), .6, .02))
    out = nb.n('ShaderNodeOutputMaterial'); nb.link(bsdf, out.inputs['Surface'])
    return mat


def shard_material(name, K):
    mat = bpy.data.materials.new(name); nb = NB(mat)
    S = K['scatter']
    co = nb.n('ShaderNodeTexCoord').outputs['Object']
    sep = nb.n('ShaderNodeSeparateXYZ'); nb.link(co, sep.inputs[0])
    tip = nb.mrange(sep.outputs['Z'], .0, .25)
    b = nb.bsdf(S['shard'], .08, 0.0, S['shard_emit'], nb.math('MULTIPLY', tip, 2.5), coat=1.0)
    b2 = nb.n('ShaderNodeBsdfPrincipled');
    out = nb.n('ShaderNodeOutputMaterial'); nb.link(b, out.inputs['Surface'])
    nb.nt.nodes.remove(b2)
    mat.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = .35
    return mat


def gold_material(name):
    mat = bpy.data.materials.new(name); nb = NB(mat)
    co = nb.n('ShaderNodeTexCoord').outputs['Object']
    n = nb.noise(co, 30.0, 6).outputs['Fac']
    b = nb.bsdf((1.0, .64, .2), nb.mrange(n, .3, .7, .18, .4), 1.0, normal=nb.bump(n, .15, .01))
    out = nb.n('ShaderNodeOutputMaterial'); nb.link(b, out.inputs['Surface'])
    return mat


# ------------------------------------------------------------------------------------ geometry
def to_world(x, y, cx, cy):
    return (x - cx) * PX, -(y - cy) * PX / SIN


def build_island(job, K, coll, mat, rng):
    l, t, r, b = job['surface']; rx, ry, rw, rh = job['rect']; width = job['width']
    cx, cy = rx + rw / 2, ry + rh / 2
    step = 4.0
    xs = np.arange(rx - 8, rx + rw + 8.01, step); ys = np.arange(ry - 8, ry + rh + 8.01, step)
    nx, ny = len(xs), len(ys)
    gx, gy = np.meshgrid(xs, ys); px = gx.ravel(); py = gy.ravel()
    seed = job['seed']
    t0 = time.time()
    d = route_distance(px, py, job['points'])
    # Astral Refinery sites: a round paved foundation in the chapter's road stone, edged by the road curb, so the
    # ruin (and every restored tier) stands on a plaza that was built into the island. rad = paved radius.
    for kind, x, y, rad in job['pads']:
        if kind == 'Refinery':
            d = np.minimum(d, width / 2 + np.hypot(px - x, py - y) - rad)
    lo1 = fbm(px, py, 260, 5, seed); lo2 = fbm(px, py, 60, 4, seed + 3)
    # island outline: surface grown by 14 px, broken by noise
    edge_noise = fbm(px, py, 320, 3, seed + 9) * 30 + fbm(px, py, 90, 3, seed + 10) * 12 + fbm(px, py, 30, 2, seed + 11) * 4
    sdf = rounded_rect_sdf(px, py, l - 20, t - 20, r + 20, b + 20, 90) + edge_noise
    sdf = np.minimum(sdf, rounded_rect_sdf(px, py, l + 6, t + 6, r - 6, b - 6, 24))
    a1, a2 = K['relief']
    h = a1 * lo1 + a2 * lo2
    ridge = np.maximum(0, 1 - np.abs(fbm(px, py, 150, 4, seed + 41)) * 3.2) ** 3
    outcrop = smoothstep(.15, .45, fbm(px, py, 220, 3, seed + 43)) * ridge * K.get('outcrop', 26)
    h = h + outcrop * smoothstep(width / 2 + 30, width / 2 + 90, d)
    # flatten towards the road, flat sunken road bed, low curbs
    w2 = width / 2
    blend = smoothstep(w2 + 8, w2 + 60, d)
    road_h = -1.5 + 3.2 * np.exp(-((d - w2 - 2) / 6.0) ** 2)
    h = road_h * (1 - blend) + h * blend
    # flat clearings under props and at spawn/base so sprites sit naturally
    for kind, x, y, rad in job['pads']:
        k = smoothstep(rad * .9, rad * 1.5, np.hypot(px - x, py - y))
        h = h * k + (h * .25) * (1 - k)
    for (x, y) in (job['points'][0], job['points'][-1]):
        k = smoothstep(70, 130, np.hypot(px - x, py - y)); h = h * k + (-1.0) * (1 - k)
    # island lip and cliff skirt
    lip = np.exp(-((sdf + 9) / 7.0) ** 2) * 5 * (fbm(px, py, 30, 2, seed + 21) + .6)
    h = h + lip * (d > w2 + 4)
    depth = 130 + 70 * (fbm(px, py, 90, 3, seed + 31) + .5)
    outside = np.maximum(sdf, 0)
    drop = depth * smoothstep(0, 34, outside) ** .8
    h = np.where(sdf > 0, h * (1 - smoothstep(0, 10, outside)) - drop, h)
    deep = (sdf > 0) & (outside >= 34)
    print(f'  field {nx}x{ny} in {time.time() - t0:.1f}s', flush=True)
    wx = (px - cx) * PX; wy = -(py - cy) * PX / SIN; wz = h * PX
    me = bpy.data.meshes.new('Island_' + job['id'])
    me.vertices.add(nx * ny); me.vertices.foreach_set('co', np.column_stack([wx, wy, wz]).ravel().astype(np.float32))
    i = np.arange(nx * ny).reshape(ny, nx)
    quads = np.stack([i[1:, :-1], i[1:, 1:], i[:-1, 1:], i[:-1, :-1]], -1).reshape(-1, 4)
    keep = ~deep.ravel()[quads].all(1)
    quads = quads[keep]
    me.loops.add(len(quads) * 4); me.loops.foreach_set('vertex_index', quads.ravel().astype(np.int32))
    me.polygons.add(len(quads)); me.polygons.foreach_set('loop_start', (np.arange(len(quads)) * 4).astype(np.int32))
    me.polygons.foreach_set('use_smooth', np.ones(len(quads), bool))
    me.update(calc_edges=True); me.validate(clean_customdata=False)
    for name, vals in (('road', d), ('hgt', h), ('edge', sdf)):
        a = me.attributes.new(name, 'FLOAT', 'POINT'); a.data.foreach_set('value', vals.astype(np.float32))
    me.materials.append(mat)
    ob = bpy.data.objects.new('Island_' + job['id'], me); coll.objects.link(ob)
    if K.get('grass'):
        patch = smoothstep(-.15, .25, fbm(px, py, 120, 3, seed + 51))
        wgt = smoothstep(w2 + 6, w2 + 22, d) * (sdf < -6) * (h > -20) * (.25 + .75 * patch)
        for kind, x, y, rad in job['pads']:
            wgt = wgt * smoothstep(rad * .7, rad * 1.1, np.hypot(px - x, py - y))
        nblades = add_grass(coll, px, py, h, wgt, K['grass'], cx, cy, seed)
        print(f'  grass blades {nblades}', flush=True)
    field = dict(xs=xs, ys=ys, h=h.reshape(ny, nx), d=d.reshape(ny, nx), sdf=sdf.reshape(ny, nx))
    return ob, field


def add_grass(coll, px, py, h, weights, G, cx, cy, seed):
    """Grass as real blade triangles: 3 verts each, random lean, length and tint; shadows itself."""
    rng = np.random.default_rng(seed)
    w = weights / max(weights.max(), 1e-6)
    per = w * G['density'] * 16 / 1e4  # vertex spacing 4 px -> 16 px^2 cell
    n = rng.poisson(per)
    idx = np.repeat(np.arange(len(px)), n)
    m = len(idx)
    bx = px[idx] + rng.uniform(-2, 2, m); by = py[idx] + rng.uniform(-2, 2, m); bz = h[idx]
    L = G['length'] * rng.uniform(.5, 1.25, m) * (.55 + .45 * w[idx])
    ang = rng.uniform(0, 2 * np.pi, m); lean = rng.uniform(.15, .75, m)
    wid = rng.uniform(.6, 1.1, m)
    ox, oy = np.cos(ang + np.pi / 2) * wid * .5, np.sin(ang + np.pi / 2) * wid * .5
    tx, ty, tz = bx + np.cos(ang) * L * lean, by + np.sin(ang) * L * lean, bz + L * np.sqrt(1 - lean ** 2)
    def W(x, y, z): return np.column_stack([(x - cx) * PX, -(y - cy) * PX / SIN, z * PX])
    verts = np.stack([W(bx - ox, by - oy, bz - .3), W(bx + ox, by + oy, bz - .3), W(tx, ty, tz)], 1).reshape(-1, 3)
    me = bpy.data.meshes.new('Grass')
    me.vertices.add(len(verts)); me.vertices.foreach_set('co', verts.ravel().astype(np.float32))
    me.loops.add(m * 3); me.loops.foreach_set('vertex_index', np.arange(m * 3, dtype=np.int32))
    me.polygons.add(m); me.polygons.foreach_set('loop_start', (np.arange(m) * 3).astype(np.int32))
    me.update(calc_edges=True)
    tip = np.tile(np.array([0, 0, 1], np.float32), m)
    a = me.attributes.new('tip', 'FLOAT', 'POINT'); a.data.foreach_set('value', tip)
    r = me.attributes.new('rnd', 'FLOAT', 'FACE'); r.data.foreach_set('value', rng.random(m).astype(np.float32))
    mat = bpy.data.materials.new('SB_Grass'); nb = NB(mat)
    rnd = nb.attr('rnd'); tipa = nb.attr('tip')
    col = nb.mix(rnd, G['a'], G['b'])
    col = nb.mix(nb.mrange(rnd, .86, .92, 0, 1, False), col, G['dry'])
    col = nb.mix(nb.math('SUBTRACT', 1.0, tipa), col, nb.mix(.7, col, (0, 0, 0)))
    bs = nb.bsdf(col, .55)
    tr = nb.n('ShaderNodeBsdfTranslucent', Color=G['b'])
    out = nb.n('ShaderNodeOutputMaterial'); nb.link(nb.mixshader(.3, bs, tr.outputs[0]), out.inputs['Surface'])
    me.materials.append(mat)
    ob = bpy.data.objects.new('Grass', me); coll.objects.link(ob)
    return m


def sample_field(field, x, y, key):
    xs, ys = field['xs'], field['ys']
    i = int(np.clip(round((x - xs[0]) / (xs[1] - xs[0])), 0, len(xs) - 1)); j = int(np.clip(round((y - ys[0]) / (ys[1] - ys[0])), 0, len(ys) - 1))
    return field[key][j, i]


def rock_mesh(name, rng, subdiv=4, planes=14):
    cuts = [(Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1) + .4)).normalized(), rng.uniform(.6, .95)) for _ in range(planes)]
    off = Vector((rng.uniform(-50, 50), rng.uniform(-50, 50), rng.uniform(-50, 50)))
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    for v in bm.verts:
        dd = v.co.normalized(); rr = 1.1
        for n, dist in cuts:
            k = dd.dot(n)
            if k > 1e-4: rr = min(rr, dist / k)
        p = dd * rr * (1 + .06 * noise.fractal(dd * 2.5 + off, 1.0, 2.0, 4))
        if p.z < -.25: p.z = -.25 + (p.z + .25) * .2
        v.co = p
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for poly in me.polygons: poly.use_smooth = True
    return me


def shard_mesh(name, rng, count):
    bm = bmesh.new()
    for c in range(count):
        ax = Vector((rng.gauss(0, .45), rng.gauss(0, .45), 1)).normalized()
        q = ax.to_track_quat('Z', 'Y'); L = rng.uniform(.6, 1.0) * (1 if c == 0 else .7); R = rng.uniform(.12, .2) * L
        base = Vector((rng.uniform(-.25, .25), rng.uniform(-.25, .25), -.1)) if c else Vector((0, 0, -.1))
        pts = []
        for z, rr in ((-.2 * L, R), (.65 * L, R * .9)):
            for k in range(6):
                a = k * math.pi / 3 + rng.uniform(-.2, .2)
                pts.append(Vector((math.cos(a) * rr, math.sin(a) * rr, z)))
        pts.append(Vector((0, 0, L)))
        sub = bmesh.new(); vs = [sub.verts.new(base + q @ p) for p in pts]; bmesh.ops.convex_hull(sub, input=vs)
        tmp = bpy.data.meshes.new('tmp'); sub.to_mesh(tmp); sub.free(); bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return me


def relic_mesh(name, rng):
    """Broken slab of eclipse masonry with a gold band."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(rng.uniform(.8, 1.3), rng.uniform(.5, .8), rng.uniform(.25, .45)), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=.04, segments=2, affect='EDGES')
    for v in bm.verts:
        if v.co.x > .2: v.co.z -= rng.uniform(0, .25) * (v.co.x - .2) * 3
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return me


def scatter(job, K, coll, field, rng):
    S = K['scatter']; width = job['width']; cx = job['rect'][0] + job['rect'][2] / 2; cy = job['rect'][1] + job['rect'][3] / 2
    rmat = rock_material('SB_Rock_' + job['kit'], K, 'rock')
    rocks = [rock_mesh(f'rock{k}', rng) for k in range(6)]
    for me in rocks: me.materials.append(rmat)
    pads = job['pads']; ends = (job['points'][0], job['points'][-1])
    l, t, r, b = job['surface']
    placed = []

    def free(x, y, rad, from_road):
        if sample_field(field, x, y, 'sdf') > -rad * .4: return False
        if sample_field(field, x, y, 'd') < width / 2 + from_road + rad: return False
        if any(math.hypot(x - px, y - py) < prad + rad + 6 for _, px, py, prad in pads): return False
        if any(math.hypot(x - ex, y - ey) < 110 + rad for ex, ey in ends): return False
        return all(math.hypot(x - qx, y - qy) > rad + qr + 2 for qx, qy, qr in placed)

    def put(me, x, y, size, squash=1.0, sink=.25, tilt=.2):
        z = sample_field(field, x, y, 'h')
        ob = bpy.data.objects.new(me.name, me); coll.objects.link(ob)
        wx, wy = to_world(x, y, cx, cy)
        s = size * PX
        ob.location = (wx, wy, (z - size * sink) * PX); ob.scale = (s, s * rng.uniform(.8, 1.2), s * squash)
        ob.rotation_euler = (rng.uniform(-tilt, tilt), rng.uniform(-tilt, tilt), rng.uniform(0, 6.283))
        return ob

    area = (r - l) * (b - t) / 1e4
    # rim boulders along the island edge break up the silhouette
    for _ in range(int(area * .5)):
        side = rng.random()
        if side < .4: x, y = rng.uniform(l, r), b + rng.uniform(-4, 14)
        elif side < .6: x, y = rng.uniform(l, r), t + rng.uniform(-10, 6)
        elif side < .8: x, y = l + rng.uniform(-10, 8), rng.uniform(t, b)
        else: x, y = r + rng.uniform(-8, 10), rng.uniform(t, b)
        size = rng.uniform(10, 26)
        if sample_field(field, x, y, 'sdf') > -2 or not free(x, y, size * .6, 10): continue
        placed.append((x, y, size * .6)); put(rng.choice(rocks), x, y, size, rng.uniform(.55, .9))
    # No stones, shards or relics on the playable ground (2026-12-06, user): baked stones read as obstacles that
    # cannot be clicked or removed. Only the rim boulders above (on the unbuildable island edge) remain.
    return len(placed)


# ------------------------------------------------------------------------------------ scene
def setup_scene(job, K, scale, samples):
    sc = bpy.context.scene
    rx, ry, rw, rh = job['rect']
    sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
        for dv in prefs.devices: dv.use = dv.type == 'OPTIX'
        sc.cycles.device = 'GPU'
    except Exception:
        sc.cycles.device = 'CPU'
    sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces = 6; sc.cycles.glossy_bounces = 3; sc.cycles.transparent_max_bounces = 4
    sc.render.film_transparent = True; sc.render.filter_size = 1.2
    sc.render.resolution_x = round(rw * scale); sc.render.resolution_y = round(rh * scale); sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.color_depth = '8'
    sc.render.image_settings.compression = 15
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = 0.0
    cam_data = bpy.data.cameras.new('Cam'); cam_data.type = 'ORTHO'; cam_data.ortho_scale = rw * PX
    cam_data.clip_start = .1; cam_data.clip_end = 200
    cam = bpy.data.objects.new('Cam', cam_data); sc.collection.objects.link(cam); sc.camera = cam
    dist = 50.0
    cam.location = (0, -dist * COS, dist * SIN); cam.rotation_euler = (math.pi / 2 - EL, 0, 0)
    world = bpy.data.worlds.new('W'); sc.world = world; world.use_nodes = True
    bg = world.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (*K['world'], 1); bg.inputs['Strength'].default_value = 1.0
    sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN')); sc.collection.objects.link(sun)
    sun.data.energy = K['sun_strength']; sun.data.color = K['sun']; sun.data.angle = math.radians(3.0)
    sun.rotation_euler = Vector((.55, -.62, -.56)).normalized().to_track_quat('-Z', 'Y').to_euler()
    fill = bpy.data.objects.new('Fill', bpy.data.lights.new('Fill', 'SUN')); sc.collection.objects.link(fill)
    fill.data.energy = .35; fill.data.color = K['world']; fill.data.angle = math.radians(20)
    fill.data.color = tuple(min(1, c * 8) for c in K['world']); fill.data.use_shadow = False
    fill.rotation_euler = Vector((-.4, .5, -.75)).normalized().to_track_quat('-Z', 'Y').to_euler()
    under = bpy.data.objects.new('Under', bpy.data.lights.new('Under', 'SUN')); sc.collection.objects.link(under)
    under.data.energy = 1.6; under.data.angle = math.radians(25); under.data.use_shadow = False
    under.data.color = tuple(.35 + .65 * c for c in K['cliff']['emit']) if K['cliff']['emit_strength'] else (.6, .65, .8)
    under.rotation_euler = Vector((0.0, .85, .35)).normalized().to_track_quat('-Z', 'Y').to_euler()
    return sc, [sun, fill, under], bg


def render_job(job, scale, samples, glow, save_blend):
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    K = KITS[job['kit']]; rng = random.Random(job['seed'])
    sc, lights, bg = setup_scene(job, K, scale, samples)
    coll = bpy.data.collections.new('Level_' + job['id']); sc.collection.children.link(coll)
    mat = terrain_material(job['kit'], K, job['width'])
    island, field = build_island(job, K, coll, mat, rng)
    n = scatter(job, K, coll, field, rng)
    print(f'  {job["id"]}: scene built ({n} scattered) in {time.time() - t0:.1f}s', flush=True)
    out = Path(job['out']); out.parent.mkdir(parents=True, exist_ok=True)
    sc.render.filepath = str(out); bpy.ops.render.render(write_still=True)
    print(f'  {job["id"]}: level rendered in {time.time() - t0:.1f}s', flush=True)
    if glow and job.get('glow'):
        for L in lights: L.hide_render = True
        bg.inputs['Strength'].default_value = 0.0
        sc.render.resolution_percentage = 50; sc.cycles.samples = max(16, samples // 3)
        sc.render.filepath = str(Path(job['glow'])); bpy.ops.render.render(write_still=True)
        for L in lights: L.hide_render = False
        bg.inputs['Strength'].default_value = 1.0; sc.render.resolution_percentage = 100
    if save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(save_blend)), compress=True)
    print(f'SB_LEVEL_DONE {job["id"]} {time.time() - t0:.1f}s', flush=True)


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    opts = dict(jobs=None, only=None, scale=1.0, samples=96, glow=True, save_blend=None)
    k = 0
    while k < len(argv):
        a = argv[k]
        if a == '--jobs': opts['jobs'] = argv[k + 1]; k += 2
        elif a == '--only': opts['only'] = set(argv[k + 1].split(',')); k += 2
        elif a == '--scale': opts['scale'] = float(argv[k + 1]); k += 2
        elif a == '--samples': opts['samples'] = int(argv[k + 1]); k += 2
        elif a == '--no-glow': opts['glow'] = False; k += 1
        elif a == '--save-blend': opts['save_blend'] = argv[k + 1]; k += 2
        else: raise SystemExit('unknown argument ' + a)
    jobs = json.loads(Path(opts['jobs']).read_text(encoding='utf-8'))
    jobs = [j for j in jobs if not opts['only'] or j['id'] in opts['only']]
    for job in jobs:
        render_job(job, opts['scale'], opts['samples'], opts['glow'], opts['save_blend'])


if __name__ == '__main__':
    main()
