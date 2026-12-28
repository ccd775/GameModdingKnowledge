# Core Workflow

The game workflows use different formats, but the same engineering loop.

| Gate | Required output | Typical failure caught |
| --- | --- | --- |
| G0 Scope and lock | `PROJECT_STATE.md`, `source-lock.json` | wrong build, wrong donor, unauthorized deployment |
| G1 Consumer inventory | target/owner matrix | missing LOD, hidden consumer, wrong archive/slot |
| G2 Source audit | mesh/rig/material/UV report | unweighted vertices, stale shape state, wrong units |
| G3 Authoring contract | source-to-target map and one candidate | mixed bind spaces, palette overflow, accidental topology changes |
| G4 Serialized validation | decoded binary report | compiler accepted malformed or incomplete output |
| G5 Package validation | deterministic manifest and hash | missing companion, stale resource, nondeterministic archive |
| G6 Runtime validation | candidate-bound test report | wrong route, animation deformation, physics, lighting, or conflict |

## Evidence vocabulary

- `reference-inferred`: useful hypothesis from a donor, documentation, or an
  earlier case.
- `offline-accepted`: declared offline gates pass for the named candidate.
- `runtime-load-pass`: the candidate loads in a named scenario; visual and
  animation coverage may still be incomplete.
- `runtime-rejected`: a named candidate has a blocking runtime defect and must
  not be promoted.
- `runtime-confirmed`: the user confirms the named scenario matrix. Unreported
  maps, actions, conflicts, lighting, cold starts, and rollback remain unknown.

## Universal invariants

- Keep source, donor, build, tool and output identity immutable and hash-bound.
- Treat geometry, bind/rest, weights, materials, UV semantics, resource
  references and runtime behavior as separate contracts.
- Use full 3D mirrored and asymmetric poses to expose wrong axes and seams.
- Validate the final serialized data, not only the authoring scene or compiler
  exit code.
- Preserve negative controls and rejected hypotheses as first-class evidence.
- When a runtime failure survives several content changes, test the environment
  before the next content change: a positive control (framework only), a loader
  negative control (vanilla bytes re-installed at their own vanilla path) and a
  previously working reference Mod. If the negative control fails, stop editing
  the Mod (case: `games/monster-hunter-wilds/cases/KARIN_ORIGINAL_CH03_060.md`).
- Bisect along references, not only along files: a file tested alone still
  carries what it points to (an MDF still references its textures). Give each
  isolated file either its referenced assets or vanilla references.
- Hidden or placeholder parts keep the engine joints that the game attaches to
  (weapon mounts, gadget joints). Find them by sampling several vanilla assets
  of the same slot and keeping the names every one of them has.
- Fit for the pose players see most. When a target joint pivot differs from the source joint (Ghost of
  Tsushima: the hero upper-arm pivot sits about 8 cm outside the source character's shoulder joint),
  any T-pose fit moves the mismatch into the idle pose; solve bind positions from that pose instead of
  tuning T-pose offsets.
- A spatial warp driven by bone and skin-radius control points does not control loose cloth far from the
  bone (leg warmers, platform soles). Apply explicit per-region transforms where the scale must change,
  and compare renders with the source model at the same scale, not only with the previous candidate.
- When an importer only swaps vertex buffers, look for per-asset values derived from the vanilla vertex count
  (Horizon Forbidden West: the `VertexComputeNbtCount` of GPU normal-regeneration SkinInfo parts). A stale count
  hangs the game on load; diff a working reference Mod's metadata against vanilla before guessing.
- Pick the material of a replaced part by its shader, not by free texture-page space: a face-skin shader's
  subsurface scattering tinted hair red-brown in shadow, which no offline render showed.
- Confirm which asset the game actually loads before editing it. God of War Ragnarök ships a complete Freya in
  `r_freya00.wad` that nothing references; the companion loads `r_freyavalkyrie00.wad`. Search the game's
  dependency manifest for who references the asset instead of trusting the file name.
- Validate serialized skinning per vertex (joint set and weights against the source), not by index range. A
  joint layout chosen from the wrong component combination (u16 slots written as packed 11-bit indices) passed
  a range check and bound a whole mesh to the wrong bones in game.
- When weights are copied from the target body by nearest skin point, keep the source's sides: inner faces of
  shoes and stockings on a feet-together model sit under 1 cm from the midline, their nearest skin point lands on
  the other leg, and a bar stretches between the feet as soon as the legs part (Koikatsu: 363 / 863 cross-side
  triangles in two pairs of shoes, none in the source). Restrict each sided vertex to same-side body triangles,
  blend midline vertices, and fail the build when a part has more cross-side triangles than the source
  (`games/koikatsu/BUILD_PIPELINE.md` §6). Check in a legs-apart pose; a default feet-together pose hides it.
- Keep body-fit scales on the body. A segment map measured from the two bodies follows the local body shape (Koikatsu:
  the KK waist is as wide as the source's while KK is 1.36x taller, so the Hips map is 0.84 wide, 1.46 tall, 0.99
  deep). Fitted clothes are moved onto the target skin afterwards and hide it; a tail, pouch or bow riding that map is
  squashed (the tail came out 0.69x as wide as a third-party port of the same model). Give hanging parts one
  whole-body scale pinned at their own root bone, and measure them against a reference on the same target body
  (`games/koikatsu/BUILD_PIPELINE.md` §2).
- Bind only to bones that carry skin in the vanilla meshes. Rigs can stack non-deforming FK controls on the same
  joints, and a position-based role or mirror search will happily pick them (the skirt and tail then flip).
- Read the cooked or packed asset back before tuning its look. Sifu: UE editor Python hands out struct copies, so
  material slots edited through them stayed `null` in the cooked mesh; four in-game tests chased dark lighting until a
  CUE4Parse read-back of the pak showed the empty slots.
- Re-posing a source model (T to A) also rotates the pieces hanging from the limb (sleeves, strings): they end up in
  the legs at rest. Turn their hang bones back to their source world direction after aligning the limb.
- Tune joint drives from the source model's own physics parameters and the engine's drive formula, not by trial.
  PhysX body angular damping acts only on the inertia about the centre of mass, a small fraction of a slender chain's
  inertia about its root, so it barely damps a pendulum swing. UE 4.26 PhysX drives are acceleration drives: for a
  sub-chain of inertia I_sub about the joint and mode frequency w, stiffness = w^2 * I_sub / I_com and damping =
  2 * zeta * w * I_sub / I_com (`games/sifu/PHYSICS.md`).
- Reproduce a cloth clipping report offline with the game's own animation of that move before changing parameters.
  A coarse time-stepped stand-in is enough to rank candidates when only conclusions that hold at two solver settings
  are trusted (Sifu `skirt_sim.py`).
- Read the skeleton's translation retargeting mode before deciding where proportions change. Palworld's human
  skeleton uses `Skeleton` mode for almost every bone, so the mesh's own bind pose sets the proportions (only bone
  orientations must match vanilla); Stellar Blade uses `Animation` mode, so proportions can only change in a
  post-process AnimBP.
- Replace the narrowest runtime hook the game already links. Palworld links each outfit's physics through an anim
  layer interface (`ALI_HumanCloth` / `ClothLayer`) chosen by a data table; a new implementation blueprint at the
  vanilla path runs on the replaced mesh without touching the player AnimBP.
- Turn "too stiff" into a measurement. Port the engine's secondary-physics step offline and drive it with the game's
  locomotion animation (Palworld `kawaii_sim.py`, KawaiiPhysics 1.17.1). Chains that sit at their angle limit most of
  the time read as stiff: steady-state lag is about (1 - WorldDampingLocation) x per-frame travel / Stiffness, and in
  KawaiiPhysics the angle limit runs after collisions, so a tight limit also drags cloth back into a lifted thigh.
- Check for a built-in cosmetic override before building a workaround for gear that hides a replaced outfit.
  Palworld's dresser (since v0.5.0) can show the starting outfit over any armour.
- When secondary physics only moves for about a second after a reset (outfit change, menu close, pause), stop
  tuning parameters and find the engine's per-frame gate. In Marvel's Spider-Man 2 the AnimDynamics job skips an
  instance whose model has no owner actor with an animation controller, or whose runtime bounding sphere (rebuilt every
  frame from the per-joint spheres, not from the built header) is too small for the camera distance; outfit parts
  built by the skin manager have no owner, so no data change could keep their chains alive
  (`games/marvels-spider-man-2/PHYSICS.md`).
- Host physics on an object the engine already spawns for every target outfit and drives on its own. Spider-Man 2's
  masked suits all spawn the same placeholder head actor; moving the chains there (never-cull on, joint spheres
  enlarged, hip joints added to the head-to-body joint map) gave continuous physics on 91 suits, where adding one
  more attachment component per suit failed because the engine keeps only the first component of a type.
- Before editing a container format, make the codec re-encode every shipped file byte-exactly (Spider-Man 2: all
  11,477 actors) and regenerate vanilla physics sections word for word; compare denormal-looking words bit by bit,
  because small integer pairs read as floats compare equal and hid a wrong field for two in-game rounds.
- Shared source model: since 2026-10-02 Karin_Original's FBX and VRM have body_2's `kisekae_Knee` shape key baked
  into the base mesh (key zeroed, name kept; originals beside them as `*.orig`; VRM `971a150d…` → `8f930404…`,
  FBX `0b6e268d…` → `18f00e1a…`). Projects built before that date used the unbaked source. The first copy into
  the synced folder came out with a 384 KiB zero block in each file (VRM `32dd84b5…`, FBX `c8b90bc2…`; replaced
  the same day): re-hash files after copying them into a sync drive. Pipelines that drop shape keys lose these
  "dressing" keys that pull skin in under clothing; bake the needed key at the source
  (`portable-kits/god-of-war-ragnarok`, `bake_knee.py`) rather than adding per-game culls, and use the
  `.orig` files for outfits that expose the knee.
- When a rig or physics mechanism shows no visible effect, run a binary probe (a constant 15 cm bone offset, a locked
  joint) before tuning parameters. Days Gone spent eight builds tuning PhysX constraints on extra player-mesh bodies
  that the engine ignored; one constant-offset probe ruled out BoneDrivenController in a single round
  (`games/days-gone/PHYSICS.md`, `games/days-gone/FACE_AND_LIPSYNC.md`).
- Nearest-surface weight transfer from a realistic face misses narrow features: Karin's eyelids and both lips landed on
  the same side of Deacon's 0.1-0.7 cm lip seam, so blinks moved only the brows and dialogue barely opened the mouth.
  Simulate the game's own face animation (decoded, with its additive rules) on the build before shipping, and solve
  per-vertex weights (non-negative, sum 1, influence cap) so the game's poses reproduce the source model's own shape keys.
- Small realistic joint deltas can drive anime-scale deformation through mesh-only bones: give a parent bone a cooked
  ref-pose rotation and non-uniform scale (UE rebuilds inverse bind matrices at load) and copy the source joint's local
  translation onto the child with a CopyBone node (Days Gone: 0.8 cm lid travel -> 3.9 cm VRM blink).
- Adding nodes to a cooked UE4 AnimBlueprint: pose LinkIDs index AnimNodeProperties forward while the root, state
  machines and ubergraph calls index it from the end. Insert new node properties at the head of the class field chain
  and add M to every pose link, including those inside BlendPose arrays (`games/days-gone/TECHNICAL_CONTRACTS.md` §8).
- A secondary-physics node with no gravity barely returns inside its allowed deviation: it rests wherever motion left
  it, so the resting error is the cap, and neighbours resting off in different directions fold or twist the chain.
  Raising stiffness or mass did not fix it in The Witcher 3; small caps plus rigid skip links at the bind length did.
  Apply the fix to every shape-keeping chain at once, not only the one the user named (the twin tails needed another
  round after only the tail was fixed) (`games/the-witcher-3/PHYSICS.md` §5).
- Judge a resting shape from the side and from the user's camera, next to an offline render of the target pose with
  every node on its stiffness target. Front and back shots hid a twisted tail for two rounds, and the agent once read a
  tail sticking out in a burst as its modelled shape (`games/the-witcher-3/cases/KARIN_ORIGINAL.md`).
- In offline clipping checks, propagate aim constraints: a pinned segment that looks at a drifting simulated node turns
  with it. The Witcher 3 skirt poke only reproduced once the waist segment turned with the drifted hip ring. On pleated
  cloth use ray casts along the skin normal, not nearest-face signed distances (`games/the-witcher-3/PHYSICS.md` §7).
- Do not fit fingers with a body-wide spatial warp. Control points on neighbouring finger segments fight each other,
  and in Horizon Forbidden West they pushed Karin's fingers up to 0.94 cm off Beta's finger axes, always toward the
  neighbouring finger. Running looked fine, but cutscene finger curls crossed the middle and ring fingers. Map the hand
  per bone instead and blend the maps by the source's own skin weights: align the whole palm frame including its roll,
  then turn each segment onto its target axis. Gate the result offline on the segment-centre offset from the bone axis
  and on an interpenetration count with every finger curled into a fist
  (`games/horizon-forbidden-west/BUILD_PIPELINE.md` §3).
- Rig an anime face to a joint-driven realistic face with guards on top of the nearest-surface transfer:
  - Split the lips by topology. Karin's mouth slit rims are 0.04 cm apart, so take each rim vertex's side from the
    direction its triangles extend in, not from its height.
  - Average the weights of coincident vertices (mirror centre line, UV seams), or the face cracks open when it moves.
  - Leave out joints whose travel cannot cover the source feature: lids that travel 1 cm against a 4.6 cm anime eye
    only twitch.

  Before concluding that expressions do not work, look in a scene that reliably drives the face: HFW photo mode
  expressions did, plain gameplay showed almost none (`games/horizon-forbidden-west/BUILD_PIPELINE.md` §6).
- When the tools cannot author new physics, borrow the target's own simulated particles: HFW Beta's PBD particle
  bones kept simulating with her cloth meshes collapsed. Spread a long part along one particle chain (root to tip
  levels, adjacent levels blended) rather than hanging it on one or two particles. One particle swings the whole part
  as a rigid lever, which the user called "too uniform" (`games/horizon-forbidden-west/BUILD_PIPELINE.md` §4).
- When a tool chain round-trips binary resources through JSON, check whether a field silently changes encoding or
  disappears: WolvenKit 7 drops `SSkeletonBone.name` on read and writes it as `StringAnsi`, which made every mesh skinned
  to the dangle skeleton invisible. Round-trip one vanilla file and diff it before trusting a converter
  (`games/the-witcher-3/TECHNICAL_CONTRACTS.md` §3).
- A crash dialog that blames mods is not evidence of mod detection. Hogwarts Legacy's crash reporter suggests
  uninstalling mods whenever `~mods` has a package; the dumps in `Saved/Crashes` (exception record, registers, array
  lengths in the captured memory, disassembly located through `.pdata`) pinned the crash to one mesh and one bone
  (`games/hogwarts-legacy/TROUBLESHOOTING.md` §1).
- Every mesh may only carry bones its referenced skeleton has. An editor stub skeleton silently absorbs the extra bones on
  import, so the stub project looks fine; a shared export armature had given the head and placeholder meshes 95 dynamic
  bones the game skeleton lacks, and the game crashed minutes into play. Check each cooked mesh's bone names against
  the game skeleton before release (`games/hogwarts-legacy/TECHNICAL_CONTRACTS.md` §4).
- Physics that moves on the title screen may not run in gameplay. Nioh 3 bone chains (NUNO type 4) only simulate in
  levels when four things agree: the chain entries and joints in the model, a draw group (MESH_LOD type 2) per entry
  naming a mesh with its own vertex buffer and palette, the outfit's physics registry, and per-material counts equal
  to the real submeshes. Judge physics in gameplay by whether ears and skirt sag at rest, not on menus or from
  low-resolution running frames (`games/nioh-3/PHYSICS.md` §2).
- Survey every vanilla instance before guessing a format field. Nioh 3's invisible-parts / crash loop (build12-19)
  broke on survey facts: none of 13259 vanilla count records is empty, the counts cover consecutive submesh indices,
  and one vanilla outfit already had the target layout (`games/nioh-3/TECHNICAL_CONTRACTS.md` §5).
- A shape key that hides skin under clothing must not move the ring at the garment opening: applied whole, Nioh 3's
  thigh key pulled the sock-top ring in and the bare skin above narrowed into the sock like a cone. Mask the key by
  height so the opening keeps weight 0 (`games/nioh-3/TROUBLESHOOTING.md` §4).
- Borrowed collision volumes fit the vanilla body. Measure the gap between them and the new body's skin, then fit extra
  volumes against the chain particles (collisions act on particles, and a skirt mesh at rest already touches the skin)
  (`games/nioh-3/PHYSICS.md` §4.3).
- A field name from a community plugin or editor is a hypothesis. Nioh 3's inventory `transmogItemId` round-trips through the
  game but does not decide the look; the real per-style appearance record turned up only after doing one transmog
  in the game's own menu, saving, and diffing the save. The same diff showed that the models the mod replaced were
  the save's appearance items, not the equipped ones (`games/nioh-3/SAVE_AND_APPEARANCE.md`).
- A borrowed physics bone moves the way its driver moves. TotK armor cloth drives each bone from one particle
  triangle: one fixed particle makes a ball joint that can spin with no restoring force (bangs on it stayed flipped
  up), two fixed particles make a hinge. Read the drivers before choosing a bone, and put upright parts on negative
  weights only where the swing angle stays small: linear blend skinning stretches them by |1 + g(e^{i theta} - 1)|,
  so fox ears on the back hair stretched every time the player ran (`games/zelda-tears-of-the-kingdom/PHYSICS.md` §2, §4).
- Size the head from the body's effective scale, not the uniform one. Per-segment stretching to TotK's long torso and
  neck made Karin's body 1.405x from feet to head joint while the head stayed at 1.30x, and the user saw a small head;
  the skeleton's fixed arm pivots also cap how narrow the shoulders can get, so only the shoulder silhouette can be
  reshaped (`games/zelda-tears-of-the-kingdom/RETARGET_AND_PROPORTIONS.md` §2, §4).
- A 3DMigoto mesh override only fires where the loader looks. Nioh 2's Mod Enabler matches `TextureOverride` IB
  hashes only on draws whose shader runs its `CommandListN2General` (shadows have their own list), so a part drawn by
  an unhooked shader stays visible however its IB is listed: two cloth flaps drawn by a cloth VS survived until that
  VS was hooked. Never hook full-screen passes; they reuse a stale IB and get skipped, blacking out the frame
  (`games/nioh-2/TECHNICAL_CONTRACTS.md` §2).
- A hook list built from normal gameplay misses state variants. While Nioh 2's character is translucent, every
  character PS is swapped for a dithered twin (same VS and texture slots, extra `ps-cb0` fields), so the original
  armour came back. Capture one frame in each character state the user reports and diff it against a normal frame of
  the same view; twins that never appear on screen can be paired by cbuffer layout in the 3DMigoto `ShaderCache`
  (`games/nioh-2/TECHNICAL_CONTRACTS.md` §7).
- Draw order differs between menus and gameplay. Nioh 2 draws the right gauntlet first in levels but last on the
  equipment screen, so a palette merged from other draws was one frame stale only in levels (bangs sank into the head
  while running). A once-per-frame counter, per-draw stamps and constant-velocity extrapolation fixed it; check
  alignment in gameplay, not on menus (`games/nioh-2/TECHNICAL_CONTRACTS.md` §4).
- When the loader cannot author physics and borrowed bones misbehave (Nioh 2 twin tails riding scarf chains
  stretched on turns), simulate your own chains in a compute shader and write the bone matrices into the palette:
  fixed segment lengths, inertia, a per-frame lag cap and a swing limit. Give every chain its own offline number on
  eased, harsher-than-game motion with hip sway; a harness that held the pelvis still hid a rigid tail
  (`games/nioh-2/PHYSICS.md`).
- Hide a native part on every LOD. Exporters can hand out LOD0 only, and the signal is a native part that shows at
  gameplay distance but not in close-ups (MK1 Kitana / Nitara hair, `games/mortal-kombat-1/cases/WASAKURA_KITANA.md`).
  Likewise, source materials that rely only on alpha blending (an eye-shadow overlay) render as solid sheets on an
  opaque or masked target material; drop or bake them before building.
- Before tuning a chain that "ignores running", find out where the solver lives and what pins it. Dragon's Dogma 2
  chains relax to their input pose every frame, so a run with physics switched off (`BlendRate 0`) looked the same as
  with it on, and only a scripted offset on the input pose made the tail trail. Batman: Arkham Knight's RFlaps do
  simulate in world space; our own tight animation-constraint radius had removed the inertia
  ([`SECONDARY_PHYSICS_DIAGNOSTICS.md`](SECONDARY_PHYSICS_DIAGNOSTICS.md)).
- Port a Unity lilToon look into the character's own base-pass shader with a private copy per character, read the
  real material parameters from the unitypackage, and size any unlit emission for the darkest scene the game has
  (AC Odyssey's tombs run at about 1000x daylight exposure). Texture-encoder defaults (`-srgb`, `-sepalpha`,
  `-keepcoverage`) broke the look in three games ([`LILTOON_ACROSS_ENGINES.md`](LILTOON_ACROSS_ENGINES.md)).
- On a shared remote desktop, guard every key batch with a foreground check; menus that remember their last item and
  focus changes that pause the game turn blind key chains into wrong actions. Loose-file zips for Fluffy carry only
  `natives/`, because Fluffy copies every zip entry into the game folder
  ([`TESTING_AND_PACKAGING_HYGIENE.md`](TESTING_AND_PACKAGING_HYGIENE.md)).
