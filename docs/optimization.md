# Optimization

Test scene: mission 4-3 (Frostvoid), waves 21 to 23 called together, 132 enemies, 14 fully upgraded towers and 6 evolved Fusions  
Machine: desktop PC, Intel Core i7-14700F, NVIDIA GeForce RTX 4060, 32 GB RAM, Windows 11 Pro

| Change | Before (ms) | After (ms) | Gain (ms) | Why it helped |
|---|---|---|---|---|
| 1. Enemy particles drawn as reused sprites | 11.80 | 11.17 | 0.63 | About 400 small shapes were cut into triangles again every frame; now they are ready-made sprites that only move. |
| 2. Map snow, embers, bubbles and sparkles drawn as reused sprites | 11.17 | 10.43 | 0.74 | The same fix for about 220 map shapes, so there is less to rebuild and draw each frame. |
| 3. Faster "is this enemy dead?" check | 10.43 | 9.69 | 0.74 | The towers ask this over a thousand times per frame; it now reads the health value directly instead of running a full Health extension function. |
| Total | 11.80 | 9.69 | 2.11 | |

Tried, with no real gain: remembering which system controls each enemy type. It measured 10.43 ms before and 10.86 ms after, so it was removed.

Before clip: to be added  
After clip: to be added

## How it was measured

- GDevelop's own profiler, run by a script in Microsoft Edge instead of by hand in the GDevelop window: `python -B tools/perf-bench.py OUT.json --runs=7`.
- Each run records 600 frames of the same battle. Every version played 7 runs, taking turns, and the table shows the median.
- All versions ended with identical enemy positions and health, so the changes did not alter the gameplay.
- For the test only, enemies have 1000 times their health and lives are unlimited, so the crowd stays on the map.
- Times depend on what else the PC is doing. An earlier session measured 10.50 ms before and 8.19 ms after, a gain of 2.31 ms. That version still contained the removed change.
- FPS on screen: press F9 during a mission.
