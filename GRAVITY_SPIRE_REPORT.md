# Gravity Spire: the fourth tower and its 13 Fusions (2026-12-16)

Status: **implemented**. Four base towers, 28 Fusions. Crowd-control role: slows, weakens and (Path 1) briefly holds enemies.

## Fusion audit and compatibility matrix

Only builds 5-2 and 2-5 can fuse. Two identical builds of one tower never fuse. Selection order does not matter.

| | Count |
| --- | ---: |
| Fusions before | 15 |
| New Gravity Spire Fusions | 13 (1 pure, 12 hybrid) |
| **Total** | **28** |
| Fusion forms | 45 (15 x 3) + 52 (13 x BASE, E1, E2, E3) = **97** |

Pure: 4 towers x 1 = 4. Hybrid: 6 tower pairs x 4 build pairs = 24.

**Left out on purpose:** *Absolute Horizon* (Spire 5-2 + 5-2) and *Paradox Core* (Spire 2-5 + 2-5). They need two identical
builds, which the recipe rules of this game refuse. They would also have been the only such exceptions.

| Fusion | Source A | Source B | Forms (BASE / E1 / E2 / E3) |
| --- | --- | --- | --- |
| Infinite Singularity | Gravity Spire 5-2 | Gravity Spire 2-5 | Infinite Singularity / Gravitational Nexus / Absolute Event Horizon / Infinite Dominion |
| Graviton Artillery | Star Cannon 5-2 | Gravity Spire 5-2 | Graviton Artillery / Compressed Ammunition / Gravitational Detonation / Stellar Mass Driver |
| Event Horizon Array | Star Cannon 2-5 | Gravity Spire 5-2 | Event Horizon Array / Orbital Battery / Gravitational Crossfire / Celestial Lockdown |
| Graviton Destroyer | Star Cannon 5-2 | Gravity Spire 2-5 | Graviton Destroyer / Pressure Rail / Rift Accelerator / Worldbreaker |
| Orbital Barrage | Star Cannon 2-5 | Gravity Spire 2-5 | Orbital Barrage / Orbital Fusillade / Ricochet Constellation / Endless Bombardment |
| Abyssal Plague | Nebula Bloom 2-5 | Gravity Spire 5-2 | Abyssal Plague / Compressed Toxins / Abyssal Contamination / Extinction Bloom |
| Entropy Vortex | Nebula Bloom 5-2 | Gravity Spire 5-2 | Entropy Vortex / Toxic Orbit / Corrupted Singularity / Entropic Dominion |
| Toxic Supernova | Nebula Bloom 2-5 | Gravity Spire 2-5 | Toxic Supernova / Volatile Core / Scattered Supernova / Poisoned Hypernova |
| Decay Horizon | Nebula Bloom 5-2 | Gravity Spire 2-5 | Decay Horizon / Triple Affliction / Contagious Ruin / Horizon of Ruin |
| Gravitational Eclipse | Solar Prism 5-2 | Gravity Spire 5-2 | Gravitational Eclipse / Focused Singularity / Gravitational Refraction / Total Eclipse |
| Singularity Lance | Solar Prism 5-2 | Gravity Spire 2-5 | Singularity Lance / Armor-Eater / Collapsing Focus / Needle of Eternity |
| Astral Lens | Solar Prism 2-5 | Gravity Spire 2-5 | Astral Lens / Orbital Refraction / Astral Convergence / Celestial Convergence |
| Prismatic Vortex | Solar Prism 2-5 | Gravity Spire 5-2 | Prismatic Vortex / Second Refraction / Spectrum Whirl / Prismatic Maelstrom |

## The base tower

Cost 650 Gold. The pulse has a 170 px range (the brief said 150), slows by 20% for 1.75 s.
One path can reach level 5, the other level 2. Full 5-2 costs 8,650 Gold and 2-5 costs 8,500 Gold, tower included.

**Path 1: SINGULARITY CONTROL**

| Level | Name | Cost | Effect |
| ---: | --- | ---: | --- |
| 1 | Gravity Amplifier | 250 | Reinforced rings tighten the pull: the pulse slows enemies by 27% instead of 20%. |
| 2 | Expanded Field | 420 | An outer ring widens the pulse: 18% more radius, up to 11 enemies and a 30% slow. |
| 3 | Gravity Well | 950 | Opens a gravity well for 3 seconds at a time. Enemies inside stay slowed by 36%. |
| 4 | Event Horizon | 1,900 | Stronger slow. Every 4th pulse collapses and holds up to 8 regular enemies in place for 0.7 s. Held enemies recover and resist the next hold. Bosses cannot be held. |
| 5 | Eternal Singularity | 3,800 | A permanent black hole. Its containment field slows by 60%, and every 3rd pulse locks down up to 12 regular enemies for 1.1 s. |

**Path 2: ORBITAL DISRUPTION**

| Level | Name | Cost | Effect |
| ---: | --- | ---: | --- |
| 1 | Resonance Pulse | 260 | The pulse resonates: enemies it hits take 5% more damage from every tower for 2 s. |
| 2 | Unstable Orbit | 420 | Orbiting nodes keep the effect going: 7% more damage taken for 3 s, and a slightly faster pulse. |
| 3 | Molecular Fracture | 950 | Crystal emitters fracture armor and matter: enemies hit take 12% more damage from every tower. |
| 4 | Dimensional Collapse | 1,850 | Extra suspended cores: 17% more damage taken, larger groups, more radius and faster pulses. |
| 5 | Cosmic Anomaly | 3,700 | Space itself breaks. A weakening field makes enemies take 22% more damage, and every 4th pulse is a major disruption: 28% more damage taken and four times the pulse damage. |

## Fusion statistics

Fees: fusion 1,250 (Infinite Singularity 1,400), E1 1,700, E2 2,850, E3 4,400. Damage is HP really removed per second from the
developer test targets (`tools/tower-dps-bench.js`, modes fusionD and fusionE). Total Gold includes both source towers.

| Fusion | Form | What it does | Range | Total Gold | One target | Armored | Pack of 9 |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| Infinite Singularity | BASE | A vast field slows every enemy around it, and each pulse damages and weakens them. | 225 | 18,550 | 106 | 97 | 796 |
|  | E1 | Nexus: every pulse opens a second one where the enemies are most crowded. | 240 | 20,250 | 221 | 203 | 1,779 |
|  | E2 | Event Horizon: an inner ring slows enemies by 75%. | 255 | 23,100 | 311 | 308 | 2,697 |
|  | E3 | Dominion: every 4th pulse hits much harder and holds enemies in place. | 270 | 27,500 | 468 | 471 | 4,275 |
| Graviton Artillery | BASE | Fires heavy gravity shells at the toughest enemy. The impact hurts and slows everything close by. | 290 | 16,250 | 350 | 340 | 1,610 |
|  | E1 | Denser shells ignore 35% of armor and burst wider. | 300 | 17,950 | 472 | 406 | 2,065 |
|  | E2 | Each impact collapses a moment later for a second blast. | 312 | 20,800 | 608 | 634 | 3,537 |
|  | E3 | Every 4th shot is a mass driver round: double damage, straight through the whole line. | 325 | 25,200 | 787 | 777 | 4,457 |
| Event Horizon Array | BASE | A wide field slows every enemy inside it while three orbiting guns pick them off. | 230 | 15,900 | 294 | 242 | 294 |
|  | E1 | A fourth gun joins the orbit and the field grips harder. | 242 | 17,600 | 376 | 306 | 396 |
|  | E2 | Crossfire: an enemy hit by two guns in a row takes 30% more. | 255 | 20,450 | 536 | 424 | 526 |
|  | E3 | Lockdown: every 9 s the field holds up to 8 enemies while all six guns open fire. | 268 | 24,850 | 702 | 524 | 664 |
| Graviton Destroyer | BASE | Charges one immensely dense slug for the toughest enemy. Enemies on the line are hit too, and all of them take more damage. | 310 | 16,100 | 438 | 435 | 788 |
|  | E1 | Pressure: shots on the same target hit 12% harder each time. | 322 | 17,800 | 623 | 751 | 1,017 |
|  | E2 | The slug tears a rift that keeps cutting along its path. | 336 | 20,650 | 825 | 820 | 2,046 |
|  | E3 | Worldbreaker: every 3rd slug ends in a huge shockwave. | 350 | 25,050 | 1,330 | 1,255 | 3,968 |
| Orbital Barrage | BASE | A ring of spinning guns sprays fast bolts. It hunts weakened enemies first and hits them 20% harder. | 265 | 15,750 | 419 | 300 | 414 |
|  | E1 | Every 4th shot is a twin bolt, and bolts weaken more. | 275 | 17,450 | 629 | 478 | 629 |
|  | E2 | Bolts ricochet to another enemy nearby. | 288 | 20,300 | 737 | 561 | 1,045 |
|  | E3 | Bombardment: every 10 s the guns fire 70% faster for 3 s. | 300 | 24,700 | 1,073 | 840 | 1,605 |
| Abyssal Plague | BASE | Lobs poison shells that leave a sticky zone. Enemies inside are slowed and poisoned. | 290 | 17,820 | 268 | 244 | 2,412 |
|  | E1 | Compressed toxins stay in the body for 6 s and bite harder. | 300 | 19,520 | 306 | 282 | 2,754 |
|  | E2 | Contaminated ground also makes enemies take 12% more damage. | 312 | 22,370 | 380 | 356 | 3,417 |
|  | E3 | Extinction Bloom: every zone erupts when it ends. | 325 | 26,770 | 582 | 622 | 5,920 |
| Entropy Vortex | BASE | A toxic whirlpool turns around the tower: every enemy in it is slowed, worn down and poisoned. | 215 | 17,470 | 178 | 133 | 1,602 |
|  | E1 | Toxic pods leave their orbit to strike the enemy furthest ahead. | 228 | 19,170 | 320 | 264 | 2,208 |
|  | E2 | Enemies inside also take 12% more damage from every tower. | 240 | 22,020 | 452 | 396 | 2,983 |
|  | E3 | Entropic Tide: every 8 s the vortex snaps shut, hurting and holding everyone inside. | 255 | 26,420 | 678 | 687 | 4,414 |
| Toxic Supernova | BASE | A huge mortar. Its shell first pulls space tight and slows enemies, then explodes, poisons and weakens them. | 300 | 17,670 | 375 | 353 | 3,377 |
|  | E1 | Volatile cores keep burning where the shell exploded. | 310 | 19,370 | 552 | 456 | 4,938 |
|  | E2 | The explosion throws out 3 smaller cores. | 322 | 22,220 | 611 | 514 | 5,626 |
|  | E3 | Hypernova: every 3rd shell is far bigger and stronger. | 335 | 26,620 | 758 | 614 | 6,894 |
| Decay Horizon | BASE | Two toxic cores each latch on to an enemy. The longer they hold, the more it suffers and the more damage it takes. | 260 | 17,320 | 658 | 614 | 763 |
|  | E1 | A third core joins and the decay grows further. | 272 | 19,020 | 812 | 752 | 1,069 |
|  | E2 | When a victim dies, the decay bursts onto its neighbours. | 285 | 21,870 | 941 | 865 | 1,402 |
|  | E3 | Ruin: every 7 s all five cores strike everything around their victims. | 298 | 26,270 | 1,090 | 999 | 2,088 |
| Gravitational Eclipse | BASE | A lasting beam, focused through the void, on the enemy furthest ahead. It grows stronger while it holds and slows its target. | 275 | 17,490 | 539 | 528 | 540 |
|  | E1 | Focus builds faster and reaches 70%. | 288 | 19,190 | 714 | 702 | 714 |
|  | E2 | The beam bends around its target to burn another enemy. | 300 | 22,040 | 822 | 810 | 1,234 |
|  | E3 | Total Eclipse: every 9 s a giant beam burns everything in its path for 2.5 s. | 315 | 26,440 | 1,100 | 1,088 | 4,240 |
| Singularity Lance | BASE | A needle-thin beam that stays on the toughest enemy. It doubles in strength over 5 s and weakens its target. | 305 | 17,340 | 731 | 734 | 746 |
|  | E1 | The beam eats through 60% of armor. | 318 | 19,040 | 904 | 899 | 903 |
|  | E2 | Once fully focused, the target collapses inward every 3 s for heavy damage. | 332 | 21,890 | 1,125 | 1,182 | 1,186 |
|  | E3 | The needle runs on through every enemy behind its target. | 345 | 26,290 | 1,456 | 1,375 | 2,395 |
| Astral Lens | BASE | Enemies inside its lensing field take 16% more damage from every tower. Three floating lenses add thin beams. | 240 | 17,020 | 313 | 277 | 313 |
|  | E1 | A fourth lens joins and the field weakens more. | 254 | 18,720 | 381 | 333 | 381 |
|  | E2 | Lenses that share a target strengthen each other. | 268 | 21,570 | 637 | 577 | 430 |
|  | E3 | Convergence: every 8 s all six lenses focus on the toughest enemy for 2.5 s. | 282 | 25,970 | 800 | 835 | 586 |
| Prismatic Vortex | BASE | Turning prisms aim beams at several enemies at once while gravity drags everyone nearby. | 245 | 17,170 | 420 | 396 | 420 |
|  | E1 | A third prism, and each beam refracts on to one more enemy. | 257 | 18,870 | 630 | 594 | 914 |
|  | E2 | A fourth prism, and beams refract twice. | 270 | 21,720 | 800 | 752 | 1,400 |
|  | E3 | Maelstrom: every 9 s the six beams sweep around the tower like a wheel for 3 s. | 284 | 26,120 | 852 | 804 | 2,299 |

## Status effects (`tools/gravity-status-runtime.js`)

- Slow: base 20%, upgraded tower at most 65%, Fusions at most 75%, bosses at most 18%. The strongest one counts; slows never add up.
- Weakening (more damage taken): at most 30%, on bosses at most 15%, applied once per hit, strongest one counts. Damage cannot multiply without end.
- Hold: 0.5 to 1.5 s with shrinking duration and a resistance period. Bosses are never held.
- Everything stops during pause and is cleared on restart, sale, Fusion and death.

## Bosses

Jack, Queen, King, Ace and Joker were each fought in the game with gravity Fusions at E3 (developer Gold, boss HP raised).
Slow stayed at or under 18%, weakening at or under 15%, no boss was held. Towers rooted by King or frozen by Ace stop working and recover.
On 5-5 only two of the three test Fusions fitted on the map.

## Assets

- Blender sources: `ArtSource/Blender/Tools/procedural/gravity_spire.py` and `gravity_fusion.py` (13 separate machines, 4 forms each).
- Sprites: `assets/towers/gravity_spire/` (all legal builds, layered for animation) and one folder per Fusion. Each form has its own base, moving layers, panel picture and Archive portrait.
- Animation: turning rings, charge, recoil, module motion and evolution are played in real time from the layers.
- Effects and sounds: pulse, field, hold, weaken mark, beams, impacts, specials, ascension; 10 tower sounds and 5 per Fusion (65).
- Shop icon, panel icons for 10 upgrades, Archive entries and Fusion hints, all in English and Indonesian.

## Balance findings

- Against the developer targets the new Fusions land in the same range as the old ones (E3, one target: old about 520-1,220, new about 470-1,460; pack of 9: old about 1,260-6,070, new about 590-6,890).
- Simulated missions with real Gold (`tools/campaign-sim.js`, 2-3 / 3-3 / 3-5 / 4-3 / 5-3): a full mixed defense with one Spire won all five without losing a life, the same as without a Spire. So it does not break the economy, but these runs do not show that it makes winning easier.
- A small, weak defense did not profit: with one Spire as the third tower it lost earlier on 3-3, 3-5, 4-3 and 5-3 than with another damage tower (on 5-3 in wave 7 instead of 14). Only Spires lost every Chapter 2-5 mission tried. Star + Spire + Prism in equal parts lost four of eight.
- No simulated run earned enough Gold to reach a Gravity Fusion naturally. Their balance is measured on test targets only.
- Upgrading Decay Horizon did not help against armor at first (armor was subtracted ten times a second). Fixed; it now counts per second like other beams.

## Tests run in the game (Edge, exported build)

| Test | Result |
| --- | --- |
| `gravity-spire-qa` core (placement, levels, pulse, slow, weaken, hold, pause, restart, sale) | pass, 138 checks |
| `gravity-fusion-qa` recipes (all 28, both orders, identical builds refused, cancel, no Gold) | pass, 110 checks |
| `gravity-fusion-qa` kits (52 forms: damage, caps, special abilities, evolution, sale) | pass, 845 checks |
| `gravity-fusion-qa` boss on 1-5, 2-5, 3-5, 4-5, 5-5 | pass |
| `gravity-fusion-qa` panel and panel-id (English and Indonesian) | pass, 77 checks each |
| `gravity-fusion-qa` load: all 13 Fusions at E3 firing at 18 enemies | pass; 11.9 ms per frame typical, 19.2 ms at the 95th percentile, one 137 ms spike |
| `light-fusion-qa` recipes, helios, halo, corona (old Fusions) | pass |
| `wave-controls-qa` normal and special (overlapping waves, speed, Auto) | pass |
| Campaign regression suite | 30 of 33 pass |

The three failing suite tests also failed before this work: `chapter-boss-runtime`, `hit-feedback-qa`, `creatures-nova`.
Static checks: project validation 0 failed; Nova Wisp lock and Chapter 1 lock unchanged.
Pictures from the game: `validation/Gravity_Spire_27_States.png`, `validation/Gravity_Spire_Fusions_In_Game.png`.

## Open points

- Nobody has listened to the sounds in the game yet; only their playback was tested.
- No human playtest. Frame times come from an automated browser on one PC, not from a phone or a weak PC.
- Fusion names stay English in the Indonesian version, like the older Fusions.
- On tight maps (seen on 5-5) there may be no room for three large Fusions close to their source towers.

## Files

New: `tools/gravity-spire-*.js`, `tools/gravity-status-runtime.js`, `tools/gravity-fusion-runtime.js`, `tools/gravity-*-config.json`,
`tools/build-gravity-spire.py`, `tools/build-gravity-fusions.py`, `tools/gravity-spire-vfx.py`, `tools/gravity-spire-audio.py`, the two Blender scripts and the two QA scripts.

Changed so the new tower is known everywhere: enemy movement, Star Cannon / Nebula Bloom / Solar Prism / King / creature runtimes, Fusion evolution (four
forms), selected-tower panel, Archive, developer panel, audio, map scaling, texts, `build-tower-balance.py`, the DPS bench and the campaign simulator.

To change numbers: edit `tools/gravity-spire-config.json` or `tools/gravity-fusion-config.json`, run `python tools/build-gravity-spire.py` or
`python tools/build-gravity-fusions.py --register`, then embed as usual.
