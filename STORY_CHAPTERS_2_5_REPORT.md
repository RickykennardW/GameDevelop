# The Last Starlight: story of Chapters 2 to 5

Date: 2026-12-16. Tests below were run in headless Edge on the native GDevelop preview build. Nothing is marked as passed that was not run.

## 1–5. Status

| Part | Status |
| --- | --- |
| Chapter 2, Tidelands (2-1 to 2-5) | Implemented, all 5 stages pass |
| Chapter 3, Aethergrove (3-1 to 3-5) | Implemented, all 5 stages pass. Fusion is discovered in the 3-2 scene; existing Fusion access is unchanged. Nebula Bloom promise in 3-3 |
| Chapter 4, Frostvoid (4-1 to 4-5) | Implemented, all 5 stages pass. Joker appears for the first time in the 4-5 ending, which unlocks Chapter 5 |
| Chapter 5, Celestial Nexus (5-1 to 5-5) | Implemented, all 5 stages pass. Hidden in Levels and Archives until the 4-5 ending |
| Epilogue | Plays after 5-5: sacrifice, the garden years later, the grave, THE LAST STARLIGHT, THE END |

Chapter 1 story and cutscenes were not remade. Only the start of Jack's soundtrack changed.

## 6. Cinematics

Every stage has an opening and an ending. Lines advance only with NEXT; SKIP is always available.

- Chapter 2: 2-1 Stranded Beyond the Rift, 2-2 The Drowned Passage, 2-3 Echoes Beneath the Waves, 2-4 The Queen's Pursuit, 2-5 Throne of the Tides
- Chapter 3: 3-1 The Forgotten Grove, 3-2 The Lost Research (with the mid-stage Fusion scene), 3-3 The Nebula Bloom Promise, 3-4 The Celestial Bloodline, 3-5 The Verdant Crown
- Chapter 4: 4-1 Into the Frozen Silence, 4-2 The Frozen Archives, 4-3 The Broken Sanctuary, 4-4 The Ace's Gambit, 4-5 The False Sovereign (Joker reveal)
- Chapter 5: 5-1 Beyond the Last Gate, 5-2 The Shattered Constellation, 5-3 The Last Sanctuary, 5-4 The Joker's Masquerade, 5-5 The Last Starlight (ending and epilogue)

## 7. Character animations

Pixel art on the Warden/Astra grid, 18 poses of 4 frames for Warden, Astra and the older Warden: Reach, ReachUp, Kneel, KneelReach, Lie, Fall, Guard, Hold, HoldUp, Shiver, Cast, CastUp, Cry, HandHold, Laugh, Stow, Sad, Hurt. Also a walk sheet for the older Warden, 13 new portraits, and cutscene poses for Queen, King, Ace and Joker in two views.

## 8. Character interactions

Walking together, holding hands, hugging, helping each other up, shielding, working at terminals and books, giving and stowing the seed, the goodbye, and the bouquet at the grave. In 5-4, waves 6, 12, 18 and 24 bring Rift echoes of Jack, Queen, King and Ace. They are only a look on a normal monster: stats, Gold and waves are unchanged.

## 9. Voices and sound effects

- `assets/audio/voices/`: 53 nonverbal cues (Joker 17, King 8, Queen 7, Ace 7, Warden 7, Astra 7). Boss cues react to the entrance, casts, rage, pain, leaks and defeat, with cooldowns.
- `assets/audio/story/`: 20 new story effects.
- All are synthesised by `tools/compose-saga-audio.py`.

## 10. Boss soundtracks

| Boss | Track | Loop |
| --- | --- | --- |
| Jack | The Fallen Commander (track already in the project; new trigger) | 140 s |
| Queen | Crown of the Abyss (new) | 137 s |
| King | Throne of the Ancients (new) | 136 s |
| Ace | The Frozen Gambit (new) | 131 s |
| Joker | The Last Laugh (new) | 149 s |

Three story pieces are also new: Starlight Promise, Last Goodbye, Garden of Starlight.

## 11. Boss music trigger tests

`tools/boss-music-qa.js`: 1-5, 2-5, 3-5, 4-5 and 5-5 pass, both won (23 checks each) and lost (20 checks each).

| Boss | Theme starts after the spawn |
| --- | --- |
| Jack | 5.2 s |
| Queen | 3.6 s |
| King | 3.8 s |
| Ace | 3.8 s |
| Joker | 4.8 s |

Checked: silent at stage start, in the opening, after SKIP, at the boss wave call and during the entrance; never two themes; no restart or pitch change at x5 and x10, on damage, or through the pause menu; follows Mute and the Music slider; the fade starts as soon as the boss falls; on a loss it is gone and Game Over takes over; SKIP in the ending leaves none behind.

Two faults were found and fixed here: the theme used to hold at full volume during the boss's death animation, and the fading tail froze while the ending track loaded.

## 12. Localization

All story text exists in English and Indonesian (0 strings missing). All 20 stages were played through in both languages.

## 13. Nebula Bloom flags

`nebulaBloomSeedObtained` and `nebulaBloomPromiseMade` are set in the 3-3 ending; the 3-3 test checks this.

## 14. Changed files

- New: `tools/build-saga-story.py` (the only source of the scenes), `tools/chapter-story-runtime.js` (plays them), `tools/boss-voice-runtime.js`, `tools/build-saga-art.py`, `tools/compose-saga-audio.py`, and the tests `tools/chapter-story-qa.js`, `tools/boss-music-qa.js`, `tools/rift-echo-qa.js`.
- New assets: `assets/story/`, `assets/audio/voices/`, 7 music tracks, 20 story effects, 13 portraits.
- Changed runtimes: audio, campaign game and story, Jack story, unit index, monster discovery.
- Scenes: `layouts/game-scene.json`, `layouts/levels.json`; resources in `Tower Defense.json` (2742 to 2850, none removed).
- Stage names and the chapter result screens follow the story.

## 15. Test results

| Test | Result |
| --- | --- |
| Project validation (static) | 0 failed |
| 20 story stages, English, final build | 20 of 20 pass |
| 20 story stages, Indonesian | 20 of 20 pass (before the last small fixes) |
| 20 story stages with SKIP | 20 of 20 pass; 3-2, 4-5 and 5-5 repeated on the final build |
| Boss music, won and lost | 10 of 10 pass |
| Rift echoes in 5-4 | Pass |
| Campaign 1-1 to 5-5 in one run | Pass, 123 checks |
| Jack scenes in 1-4 and 1-5 | 5 of 5 pass |
| 1366x768, 1280x720, 1024x768 (3-5 and 5-5) | 6 of 6 pass |
| Chapter 1 and Nova Wisp locks (static) | Unchanged |
| Regression suite, 33 runs | 30 pass, 3 fail |

The 3 failures (`chapter-boss-runtime`, `hit-feedback-qa`, `creatures-nova`) also failed before this work. Four other runs failed at first and pass now. In three, the test expected the old behaviour (old result title, chapter results, all Archive records visible). The 25-stage run also exposed a real fault: the 3-2 scene waited for every discovery notice, which could block NEXT WAVE. That is fixed.

## 16. Not verified

- How the music, voices and effects sound. The test browser has no audio output; only timing, volume values and loops were checked.
- Frame rate during the new scenes was not measured.
- The story was tested in the preview build, not by pressing Preview inside the GDevelop editor.
- Balance was not changed or retested. The tests clear waves with test damage.
