---
name: game-modding-shared-knowledge
description: Use this skill when creating, repairing, auditing, packaging, or validating a game character or resource Mod for the games documented in this repository.
metadata:
  short-description: Reproducible game Modding workflows and evidence contracts
---

# Game Modding Shared Knowledge Dispatcher

This is a compact dispatcher for systems that recognize `SKILL.md`. For a
multi-session project, use [`PLAYBOOK.md`](PLAYBOOK.md) as the primary guide;
it allows staged progress, pauses and resumption instead of forcing a single
rigid checklist. This folder contains no game binaries or private models.

## First Routing Step

Before editing anything, read:

1. [`references/AGENT_START.md`](references/AGENT_START.md)
2. The target game's [`README.md`](games/)
3. [`references/CORE_WORKFLOW.md`](references/CORE_WORKFLOW.md)
4. [`references/TOOLCHAIN_AND_SCRIPTS.md`](references/TOOLCHAIN_AND_SCRIPTS.md)
5. [`PLAYBOOK.md`](PLAYBOOK.md)
6. The target game's detailed SOP, validation and troubleshooting documents

Copy [`templates/PROJECT_STATE.md`](templates/PROJECT_STATE.md) and
[`templates/source-lock.json`](templates/source-lock.json) into the new project
before authoring. Never use this root document as a live candidate state file.

## Routing

- Mortal Kombat 1 -> `games/mortal-kombat-1/`
- Monster Hunter Wilds -> `games/monster-hunter-wilds/`
- Onimusha: Way of the Sword -> `games/onimusha-way-of-the-sword/`
- Ghost of Tsushima DIRECTOR'S CUT (PC) -> `games/ghost-of-tsushima/`
- Horizon Forbidden West (PC) -> `games/horizon-forbidden-west/`
- God of War Ragnarök (PC) -> `games/god-of-war-ragnarok/`
- Devil May Cry 5 -> `games/devil-may-cry-5/`
- Dynasty Warriors: Origins -> `games/dynasty-warriors-origins/`
- Rise of the Ronin -> `games/rise-of-the-ronin/`
- Dragon's Dogma 2 -> `games/dragons-dogma-2/`
- Stellar Blade -> `games/stellar-blade/`
- Sifu -> `games/sifu/`
- Palworld -> `games/palworld/`
- Marvel's Spider-Man 2 (PC) -> `games/marvels-spider-man-2/`
- Days Gone (PC, `days_gone_classic` branch) -> `games/days-gone/`
- The Witcher 3: Wild Hunt — Remastered (PC 5.x) -> `games/the-witcher-3/`
- Assassin's Creed Odyssey (PC, Ubisoft Connect v1.5.6) -> `games/assassins-creed-odyssey/`
- Assassin's Creed Unity (PC, Steam build 21970519, v1.5.1) -> `games/assassins-creed-unity/`
- Assassin's Creed Syndicate (PC, ACS.exe 2016-08-16, forge v27) -> `games/assassins-creed-syndicate/`
- Assassin's Creed Shadows (PC, Steam BuildID 24716659, forge v42) -> `games/assassins-creed-shadows/`
- Death Stranding 2: On the Beach (PC, DS2.exe 1.0.48.0; release ported to Steam 1.10.89.0) -> `games/death-stranding-2/`
- Hogwarts Legacy (PC, game version 1613387) -> `games/hogwarts-legacy/`
- Phantom Blade Zero (PC, Steam buildid 26266538; 26367565 since 2026-11-04) -> `games/phantom-blade-zero/`
- Nioh 3 (PC, Nioh3.exe v2.0.0.2) -> `games/nioh-3/`
- The Legend of Zelda: Tears of the Kingdom (1.2.0, yuzu-family emulators) -> `games/zelda-tears-of-the-kingdom/`
- Nioh 2 Complete Edition (PC 1.25, 3DMigoto / Nioh 2 Mod Enabler) -> `games/nioh-2/`
- Batman: Arkham Knight (PC, Steam build 13250859, UE3 UPK) -> `games/batman-arkham-knight/`
- Koikatsu (PC, Unity 5.6.2f1, BepInEx + Sideloader zipmods; character cards, CharaStudio) -> `games/koikatsu/`

- Hitman: World of Assassination -> `games/hitman-world-of-assassination/`
- Watch Dogs -> `games/watch-dogs/`
- Assassin's Creed IV: Black Flag Resynced -> `games/assassins-creed-black-flag/`
- Resident Evil 4 Remake -> `games/resident-evil-4-remake/`
- Left 4 Dead 2 -> `games/left-4-dead-2/`
- Helldivers 2 -> `games/helldivers-2/`
- PRAGMATA -> `games/pragmata/`
- Resident Evil Requiem -> `games/resident-evil-requiem/`

RE Engine titles (Onimusha, DMC5, MHWs, DD2, PRAGMATA, RE4R, RE9): before
changing a character's proportions or rest, read
[`references/RE_ENGINE_SKELETON_PROPORTIONS.md`](references/RE_ENGINE_SKELETON_PROPORTIONS.md)
(who writes each joint's local translation, two equivalent routes, gates).

Cross-game references (read the one that matches the task):
[`references/LILTOON_ACROSS_ENGINES.md`](references/LILTOON_ACROSS_ENGINES.md)
for porting a Unity lilToon look or emission into another engine,
[`references/SECONDARY_PHYSICS_DIAGNOSTICS.md`](references/SECONDARY_PHYSICS_DIAGNOSTICS.md)
when chains feel stiff, float, jitter or ignore running, and
[`references/TESTING_AND_PACKAGING_HYGIENE.md`](references/TESTING_AND_PACKAGING_HYGIENE.md)
before driving a game on a shared or remote desktop or packaging a release.

Use a game's detailed documents only after routing. Do not transfer a resource
path, bone count, threshold, archive index, material ID, or transform from one
game or build to another without fresh evidence.

## Minimum Invariants

- Record user scope, current build, tools, source/reference identity and hashes
  before any irreversible transformation.
- Keep geometry, bind/rest, weights, materials, resource references, packaging
  and runtime behavior distinguishable in the project state.
- Prefer attributable candidates and preserve rejected evidence.
- Re-import/decode outputs before release and state evidence as
  `reference-inferred`, `offline-accepted`, `runtime-load-pass`,
  `runtime-rejected`, or `runtime-confirmed`.
- Do not publish private models, reference Mod payloads, game assets, absolute
  paths, credentials, or a release ZIP. Run the public-tree validator before a
  commit.

## Tools

Use [`references/TOOLCHAIN_AND_SCRIPTS.md`](references/TOOLCHAIN_AND_SCRIPTS.md)
to choose tools by game and responsibility. Use the included scripts for
project initialization, hashes, and publication checks. Game-specific converters
and GUI tools must be installed or supplied by the user; this skill does not
pretend that a generic script can replace them.

Read [`references/CAPABILITY_GAPS.md`](references/CAPABILITY_GAPS.md) before
claiming that a task is buildable or runtime-ready.
