# 3D game project

We build 3D models in Blender with Python, then a small game around them.
Guide we follow: https://x.com/semichenkko/status/2125607927939551327 (route: Setup C, headless).
Characters: https://x.com/0xKense1/status/2118717647357395170
Game building: https://x.com/rewind02/status/2110309991919853638

## The game (decided by Osama 2026-12-24)

- A web game: one link that works on a laptop and on a phone. Every room, menu and control must work on both.
- Realistic look, not cartoon.
- An original hero with a wrist device that turns him into monsters. Inspired by Ben 10, but no copied names, looks or logos.
- Every action needs a keyboard and mouse control and a touch control.
- Starting budget for one room, a guess until it is measured on a real phone: 100,000 triangles on screen, 1k textures, 10 MB for the first load, at least 30 frames per second.
- Engine: three.js (Osama, 2026-12-24).
- The plan for the whole game (six chapters and the ending, one story alone and one with a friend, written on 2026-12-26 for ChatGPT): `design/six_chapters.md`. Nothing for two players is built yet.
- Design draft: `design/game_design.md` (story, rooms, monsters, picture prompts). Not approved yet. Also proposed only: light baked in Blender, phone held sideways.
- Rooms start from one ChatGPT picture of the finished look, then grey boxes, models, materials and light. A room whose plan already has its numbers goes the other way round (Osama's yes, 2026-12-25): grey boxes, he plays them, then a picture from inside the game goes into ChatGPT with a ready prompt and the picture of the chain room, so the look is painted on our sizes, then the finished look. Props start from flat orthographic pictures. Creatures start from one approved look, then one picture in a building pose (arms 45 degrees away, legs apart, empty hands), because the free generators on Hugging Face work from one picture. `microsoft/TRELLIS.2` asks for 360 s of GPU, more than a free account may use (300 s a day). `trellis-community/TRELLIS` runs without an account but gives a weak face. **Use `Upsampler/trellis-2`** (tested 2026-12-24 with the hero): the same model at 1024 asks for only 45 s in its code, took 39 s, and runs without an account through its public API (`/gradio_api/upload`, then `/gradio_api/call/image_to_glb` with picture, seed, "1024", 150000, 2048), so the file is saved straight to `downloads/` on D:. Script: `node scripts/29_make_model_from_picture.mjs PICTURE_cut.png downloads/FOLDER/NAME.glb`. One run counts as 68 s; without an account there is room for one run a day (42 s were left after it, back after 24 hours), a signed-in account has more. When signed in, tools cannot reach the picture box, so Osama puts the picture in. The seconds are fixed in the code of each page: lower settings do not lower them. Before that we used `prithivMLmods/TRELLIS.2-Text-to-3D`: 240 s, so it needs the signed-in account and runs once a day (tested 2026-12-24: after one run 116 s were left, and the page said the limit comes back 24 hours after that run; a brand-new account is refused at once: "240s is larger than the maximum allowed"). Osama puts the picture in the box, and the file lands in Downloads on C:, so move it to `downloads/`. Settings: resolution 1024, 150,000 faces, texture 2048. Its models have a second skin hidden inside (half of the triangles), a few loose bits and open edges: remove those before bones. Cut the background with `scripts/30_cut_background.py` first (for clothes in any colour: `plain 0.875`, where 0.875 is the height at which white shoes start): the site would otherwise use a background tool with a non-commercial licence.

## Running Blender

- Blender 5.2.6: `D:/Blender/app/blender-5.2.6-windows-x64/blender.exe`
- Always run it in the background, from the project folder (Git Bash):

```bash
export TEMP='D:\Blender\tmp' TMP='D:\Blender\tmp'
/d/Blender/app/blender-5.2.6-windows-x64/blender.exe -b --factory-startup --python-exit-code 1 --python scripts/NAME.py -- ARGS
```

- To work on an existing file, put `file.blend` right after `-b` and keep the other flags.
- Every step is its own `.py` file in `scripts/`. Never edit a `.blend` by hand.
- Don't open the Blender window or use the Blender MCP: tested 2026-12-24, Blender refuses to open its window on this graphics card (Intel HD 4600, 20.19.15.5171: no `ARB_shader_draw_parameters`). Background runs work and give the same models.
- Don't use Sculta/Forma. We decided on Blender only.

## This PC

- 2 cores, 8 GB RAM, no NVIDIA card. C: is nearly full, so everything goes on D:.
- Render with Cycles on the CPU, never EEVEE, with `os.cpu_count() - 1` threads.
- Measured: 640x480 at 32 samples takes about 21 s. Use small drafts while fixing, and one 768 px render for the final check.
- Run one render at a time.
- Check numbers on flat-colour renders (about 3 s each). Shaded renders are only for looking (6-28 s each), so make few of them and keep each build run near one minute. `-- full quick` runs every check and exports, without the shaded renders (about 65 s with the viewer open).
- Rooms: `parts/chain_room.parts.json` (metres) and `scripts/20_build_chain_room.py` (about 60 s, or 10 s with `-- quick`). It compares the room with the picture from the same camera, which `scripts/19_fit_room_camera.mjs` worked out. After a change in the room or in `game/`, run `game/test_room.js` from the console of the game page, a fresh page for each: `randomWalk(15000, SEED)` with several seeds (nobody may leave the room, stand inside something, or see through a wall; one seed is not enough, it missed a real bug), `blows()`, `tooStrong()`, `changes()`, `cameraRides(FORM)`, `turns(FORM, "open")`, `turns(FORM, "step")`, and for `"hero"` and `"haddad"` each `crates(FORM)`, `jumps(FORM)`, `thuds(FORM)`, `feet(FORM)`, `arms(FORM)`, `speed(FORM)`, `stepsUp(FORM, TIMES, SEED, PUSH)` (over the platform; PUSH 0.33 walks) and `overChains(FORM, TIMES, SEED, PUSH)`. `randomWalk` starts with Haddad in his chains; a third value `true` starts with the puzzle over, so run both. All tests with a `FORM` skip the puzzle by themselves (`game.captive.skip()`). `freeing({ seed, order, dt })` plays the whole puzzle with stick and buttons, `tooClose(TIMES, SEED)` walks straight up to Haddad. `Film` draws a strip of pictures over the page. `trace(FORM, FROM, TO, ANGLE, PUSH)` lists one walk over the edge picture by picture. It stops the game loop, so refresh before playing. The browser stops pages in the back: test real keys and clicks with the tab in front.
- The finished look of a room sits on top of its grey boxes and never changes what bodies bump into. For the chain room:
  1. `21_dress_chain_room.py` (6 s): shapes. Big flat surfaces share one light picture (the atlas), small things keep their light in their own corners. Things that break are built from the pieces they break into.
  2. `22_light_chain_room.py -- full` (8 minutes, run it in the background; `draft` 50 s): works out lamp, sky and way out apart. `full sky` or `full only=iron,crates` does only that part again (`only=crates` after every run of step 1: 10 s). Needed after a change of shapes or lights, not for colours.
  3. `23_paint_chain_room.py -- materials marks light` (about 15 s, 40 s, 15 s): packs the pictures, draws dirt, cracks and water, takes the noise out. It uses Cycles for the noise, because the compositor gives broken pictures on this graphics card.
  4. `24_export_chain_room.py`: `models/chain_room_look/room.glb` with 20 bytes a point, read back and compared.
  `game/room_look.js` gives the lights their colour and strength, so most tuning needs no Blender. `likeThePicture()` in `game/test_room.js` shows the room from the camera of the reference picture.
- Speed: `keepUp()` in `game/main.js` lowers the sharpness when the device is slow (under 45 fps), and takes it back if that did not help. The Browser pane slows down pages while it is hidden, so its fps mean nothing: measure the graphics card with `EXT_disjoint_timer_query_webgl2`. Chain room 2026-12-24 on this laptop: about 10 ms a picture at 1280x720, 81,500 triangles, 26 draws, 6.9 MB for the whole game (3.9 MB packed). With the hero (same day): 98,462 triangles at the start of the room, where everything is in sight, 9.25 MB for the whole game before packing. With his watch: 99,881 triangles, 9.37 MB, and 0.15 ms more a picture. With the light Haddad: 80,637 triangles at the start of the room, 8.64 MB. With the change: 8.69 MB, about 10 to 11 ms a picture, and the flash takes no longer. Not measured on a phone.
- Downloaded pictures stay raw in `downloads/polyhaven` (CC0). The game only gets the packed ones.
- Finished example: `scripts/10_build_crate.py` builds, checks and exports. `scripts/11_check_crate_export.py` reads the exports back.

## Light for phones (2026-12-25, Osama: as good as possible and as light as possible)

The good files stay in `models/`. The game loads packed copies from `models/play/`.

- `D:/Blender/app/blender-5.2.6-windows-x64/5.2/python/bin/python.exe scripts/71_pack_for_game.py [NAME ...]` (15 s): **run it after every new export of a model** (scripts 20, 24, 44, 55, 65), or the game keeps showing the old one. It writes `models/play/NAME.json`, and for bodies the pictures next to it. `_small` pictures are for phones.
- `game/models.js` takes them apart again. `loadModel(loader, url, true)` does not wait for the pictures of a body: `dress()` fetches them later (the electric monster, whom nobody sees in the first room).
- `await compare()` in `game/test_models.js` compares every packed model with the good one: the same triangles, places off by at most 0.05 mm, clips by 0.00002.
- `views("chain" | "corridor" | "power" | "bodies")` in `game/test_views.js` takes the same pictures every time: take them before and after a change nobody should see, and compare.
- `memory()` in `game/test_cost.js`: what the pictures take up on the graphics card.
- Haddad's wrinkles need 1536 points a side: with 1024 his skin looked too smooth close up. The other two get by with 1024.
- A screen with 120 pictures a second draws every second one (`frame()` in `main.js`).
- Tried and taken back: a plainer light for the picture in the water saves 0.4 ms and loses the bright streaks. Fewer glints on the walls: 5%, and one sees it. A single direction for the light, weak lamps left out, less sharp textures at an angle: nothing to gain. A quarter of the time goes into smooth edges (4 samples a point), about half into the colours of the points: what helps a slow device is fewer points, and `keepUp()` does that.
- Measured (packed as a server sends it): the whole game 8.0 -> 5.3 MB, on a phone 4.7. Before one can play: 5.9 -> 3.35 MB, on a phone 2.9. Pictures of the three bodies on the graphics card: 128 -> 87 MB, on a phone 32. The time for a picture did not change in a way that could be measured.
- Checked in `link/` with the limits of the host: the puzzle, the corridor and the power room played to the end, 10,000 random pictures without a fault, the first room looked at in phone size. Not tried: a real phone.

## The link (2026-12-24)

The game is online as a claude.ai artifact: https://claude.ai/artifact/X42Na45wsNY3o9taezfY6f (slug `f35e3c8f-d546-40e5-8a12-cf815ef30d04`). Osama opened it to everyone on 2026-12-24 (`read` is `public`). To bring a new version online:

1. `node scripts/60_make_link_version.mjs` collects the 84 files of a player in `link/` (7.8 MB): `index.html` at the top, no tests, no numbers for testing, programs without their notes. Run script 71 before it if a model changed. Never edit `link/` by hand.
2. Try it with a small server that has the limits of the host (nothing from outside, no `fetch` of `blob:` or `data:`), on a computer screen and at phone size.
3. `publish_files` of the `claude-artifacts` server with the slug, the live version from `get_artifact`, `shared_live: "public"` and `artifact_title: "The Chain Room"`. Every new version reloads the page of whoever is playing.

The host gives no `.glb` to visitors of a public link. That is one reason why the game itself loads text files (`models/play/`, see "Light for phones"), here and behind the link.

On 2026-12-25 `link/` was made again with the lab corridor and played to the end with the limits of the host, but not published: Osama has not said yes to that.

Measured 2026-12-24: the puzzle runs to its end with the limits of the host, and the page opens from claude.ai itself. Not tried: a real phone, a visitor without an account, the mouse inside the frame of claude.ai.

## The repo (2026-12-24)

Everything is on GitHub, public: https://github.com/Osaamaa/the-chain-room (branch `main`). `.gitignore` leaves out `backups/`, `link/` and the big in-between files that the scripts make again. Anything pushed can be read by everyone: nothing personal, no keys. Commits carry the GitHub no-reply address, not his email. Commit and push only when Osama asks.

## Folders

- `design/` the game design and the prompts for pictures
- `references/` flat reference pictures, one view per file
- `parts/` one `NAME.parts.json` per model
- `scripts/` Blender scripts. `live_view.py` sends a running build to the viewer page.
- `models/` exported GLB and FBX files
- `renders/` pictures to check
- `downloads/` files from outside, each in its own folder, never edited. `scripts/31_inspect_creature.py` measures a creature, `scripts/32_place_creature.py` saves it to `models/` at its real height. Open one model with `/viewer/?model=NAME`.
- `game/` the game itself (three.js). Open http://localhost:8123/game/ (same server as the viewer). When Osama is going to play, start the server by itself (`node viewer/serve.mjs` in the background): the one of the Browser pane stops as soon as the pane closes, and his links are dead (2026-12-25). It loads rooms from `models/`. Position, size and behaviour of things come from the custom properties `solid` and `role` in the room file. `game/creature.js` plays any creature with the clips `idle`, `walk` and `hit`: things break when the fist touches them, not after a fixed time, the walk plays as fast as the body moves, and the arms fold in next to walls.
- `link/` the version behind the link, written by script 60. The private test link for Osama is another artifact (slug `72d25ba8-7074-4aa0-ad97-f0eb0a30f4dd`)
- `viewer/` three.js page to look at a model. Run `node viewer/serve.mjs`, then open http://localhost:8123/viewer/. It is only a viewer, not the game. Osama watches builds there, so every build script calls `live_view.start`, `part` after each part, `note` and `finish`.

## Model rules

- Units: metres. Origin at the base centre. Forward is -Y.
- Budget: 2,000 triangles per prop.
- Max 3 materials, flat colours unless Osama says otherwise.
- Bevel hard edges. Apply modifiers before export.
- Code for anything you could measure with a ruler. Never build characters or animals out of code shapes.

## Steps for every prop

1. **Reference:** orthographic views (side, front, top), no perspective, white background, no shadows, same scale. If a size is missing, ask for it.
2. **Numbers first:** write `parts.json` with every part's start and end along the length in cm, height, width, colour and the part it attaches to. Show it and wait for Osama's OK before modelling.
3. **One part at a time:** build it, render it from the same view as the reference, side by side, and list the differences in cm.
4. **Max 3 fix rounds** per part, then stop and show Osama.
5. **Assembly check:** gap between every part and its parent (must be 0), total triangles, size against `parts.json`, renders from front, side and 3/4.
6. **Export** GLB and FBX, read them back and compare size and triangles, as `scripts/01_test_export.py` does.

Judge by numbers, not by "looks good". Open every render and look at it before reporting.

## Characters (later)

- Reference sheet: front, side and back, A-pose, empty hands.
- Clean before adding bones: face forward, feet on 0, merge vertices, fix normals, reduce triangles on a copy.
- Split into parts (head, torso, arms, coat). Read joints from a grid render into `joints.json`. Use Mixamo bone names.
- Torso and coat get 0 weight on arm bones. Hands are 100% on hand bones.
- All clips start from one rest pose. Check foot slide and loop seams in numbers.
- FBX for rigged models: Apply Transform off, Add Leaf Bones off, scale 1.

Cleaning a generated creature (Haddad, about 2 minutes in all; working files in `models/work/NAME/`):

1. `32_place_creature.py`: real height, feet on 0.
2. `34_clean_creature_shape.py -- models/haddad_try2.glb haddad 30000`: closes the outer skin on a grid (drops the hidden inner skin), reduces, unwraps, copies colour and wrinkles.
3. `33_fit_creature_camera.py -- models/work/haddad/shape.blend PICTURE_cut.png models/work/haddad/camera_side.json -45`: finds where the picture was seen from. Judge shape against a picture only from this camera (the horn looked too short from another angle, and was right).
4. `35_match_picture.py -- models/haddad_try2.glb models/work/haddad/camera_side.json`: lines the picture up with the model patch by patch.
5. `36_paint_creature.py -- haddad 282,314 side front`: paints from the pictures, saves `models/work/haddad/painted.blend`.
6. `38_grid_render.py`: grid pictures to read places in metres into `parts/haddad.joints_read.json`.
7. `39_place_joints.py -- haddad`: puts every joint in the middle of its limb, turns the body to face -Y with the hips over the origin, checks, saves `parts/haddad.joints.json` and `models/work/haddad/turned.blend`.
8. `40_draw_joints.py -- haddad BODY.png HANDS.png viewer`: draws them, and `/viewer/?model=haddad_joints`.
9. `41_free_fingers.py -- haddad`: cuts skin that joins two fingers and closes the cuts.
10. `42_add_bones.py -- haddad none` (about 60 s): makes the skin finer around joints that bend, repaints skin that was hidden in folds (it is black and shows when a joint opens), adds 52 bones, spreads the weights (4 bones a point, hands and feet by rule), and smooths the places where the test poses and the clips (if made) tear the skin.
11. `43_test_poses.py -- haddad OUT.png POSE:VIEW+VIEW ...`: poses from `parts/haddad.poses.json`, numbers and pictures. OUT = `none` for numbers only. `RightHand@palm` or `RightArm@160` looks closely.
12. `45_make_clips.py -- haddad none|OUT.png [idle|walk|run|hit]`: makes the clips from `parts/haddad.clips.json`, measures foot slide, loop seam, balance, skin and hands going through the body, draws film strips. Only a run without a clip name saves them. After new weights run it again.
13. `50_lighten_for_game.py -- haddad` with `parts/haddad.light.json` (80 s): 34,244 -> 15,000 triangles (99% of the skin moves under 1 mm, the face keeps 3,838), pictures drawn again at 2048. After 42 or 45 always run it before 44. 12,000 also passed the checks, but the back looked angular.
14. `44_export_rigged.py -- haddad`: writes `models/haddad.glb` (bones, clips, and `walk_speed`, `hit_time`, `hit_reach`, `hit_height` as custom properties for the game), `haddad_poses.glb` (test poses, `/viewer/?model=haddad_poses`) and `.blend`, reads them back and compares every pose and clip.
15. `37_check_creature.py` with 35000 triangles: all checks and `renders/haddad/before_after.png`.

A person (the hero): the body picture alone gives a weak face, so the head is made from its own close picture and put on the body. The generator was too slow for a head at 1024 ("GPU task aborted"): use 512, a head alone still gets about three times finer detail than in the body model. Its skin came out red, so the colour comes from the picture. The head stands 2.4 m tall while it is worked on (about 5 minutes in all):

1. `32_place_creature.py -- downloads/hero_trellis2_1/head_raw.glb work/hero_head/big 2.4 0`.
2. `34_clean_creature_shape.py -- models/work/hero_head/big.glb hero_head 15000` with `parts/hero_head.clean.json`: also fills the hollow inside, closes slits between locks of hair, cuts the collar off and lets the neck run on down (85 s).
3. `33_fit_creature_camera.py -- models/work/hero_head/big.glb references/hero/face_three_quarter_cut.png models/work/hero_head/camera_face.json 20`, then `35_match_picture.py -- models/work/hero_head/big.glb models/work/hero_head/camera_face.json refine` twice and once without `refine`.
4. `46_paint_head.py -- hero_head face` with `parts/hero_head.paint.json` (35 s).
5. `47_join_head.py`, after the body (below).

The body of the hero stands 3.3 m tall while it is worked on, so the settings made for Haddad fit (about 2 minutes in all):

1. `33_fit_creature_camera.py` and `35_match_picture.py` on `models/hero_try1.glb` with `references/hero/pose_three_quarter_cut.png`; the camera file was then turned into the 3.3 m size (centre x2, scale and persp /2). It is saved, so only needed again for a new body or picture.
2. `48_remove_watch.py -- models/hero_try1.glb hero_body` with `parts/hero_body.clean.json`: cuts the generated watch off and closes the wrist (5 s).
3. `34_clean_creature_shape.py -- models/work/hero_body/big.glb hero_body 15000`: also takes the old head off along the rim of the collar and gives the collar an inner side (35 s).
4. `49_paint_body.py -- hero_body pose` with `parts/hero_body.paint.json`: skin, jacket, stripes, trousers and shoes each keep their own tone, the arms get the tone of the face (30 s).
5. `47_join_head.py -- hero models/hero_try4.glb` with `parts/hero.join.json`: turns the body 24 degrees so chest and face look the same way (in the picture he stood turned), puts the head on, tucks the neck into the collar (5 s). Look at the join from behind too. Also saves `models/work/hero/painted.blend`: one skin, 3.3 m tall, for the steps with bones.

`models/hero_try4.glb`: 30,261 triangles (body 14,839, head 15,422), 2.4 MB, 1.65 m, no watch, two materials with 2048 pictures. Three small holes go through the skin (one between two fingers of the left hand, one at the laces).

Joints of the hero: `39_place_joints.py -- hero` (10 s) and `40_draw_joints.py -- hero renders/hero/joints_body.png renders/hero/joints_hands.png viewer`, 65 joints, all checks pass. `parts/hero.joints.json` is in the 3.3 m size, so bones, weights and clips are made at that size too and brought to 1.65 m at the export (`44_export_rigged.py` does that). Hips and knees come from body proportions, because the trousers are loose. The lower half of the fingers is grown together: finger joints come from the tips and the shares of a real hand, and `41_free_fingers.py` cuts the skin. A finer grid in step 34 does not help: it leaks inside through small holes in the generated model and gives a double skin (tried 4 times).

Bones of the hero (after steps 47 and 39, about 1.5 minutes in all, longer while the game is open): `41_free_fingers.py -- hero`, `42_add_bones.py -- hero none`, `43_test_poses.py -- hero OUT.png POSE:VIEW ...`, `44_export_rigged.py -- hero`. What differs from Haddad is in `parts/hero.rig.json`. The generated left hand fell apart when its fingers were cut, so step 41 puts the mirrored right hand in its place (the join is at the wrist, under the watch) and moves the finger joints in `parts/hero.joints.json` along: after step 39 always run 41 again. (Step 41 goes through sets of points in the order of their place in memory: any change of the script, even an unused line, moves a few points or changes a triangle or two at the cuts. Seen with the old script too, 2026-12-24. The same script gives the same result.) Head and jacket are two closed skins, one inside the other; both follow the same rule at the neck, so the neck does not come through the collar. Step 47 closes both with lids. Before there are clips, step 44 writes only `models/hero_poses.glb`.

Clips of the hero: `parts/hero.clips.json` (metres and speeds at the 3.3 m size, so twice the real ones; seconds are real) has `idle`, `walk` (1.15 m/s real), `run` (3.6 m/s real, the speed of the hero in the game) `hit` (a straight right punch that lands at 0.36 s) and `press` (lifts the watch and pushes the dial at 0.43 s). `run` is a function of its own in `45_make_clips.py`, with a moment in the air. In both `walk` and `run` the left foot lands at the start of the clip, so the game can mix them. Order after a change: 45, 42, 45, 50, 54, 44, and 51 and 53 before 54 if the arm itself changed (about 6 minutes in all: run it in the background). `models/hero.glb` also carries `run_speed`.

The light hero for the game: `50_lighten_for_game.py -- hero` with `parts/hero.light.json` (about 100 s) makes `light.blend` from `rigged.blend`: 34,352 -> 17,498 triangles (99% of the skin moves under 0.4 mm real), one pair of 2048 pictures instead of two, with extra room for the face, and shoes without the generated white curve (it looked like the logo of Puma): plain black with a thin orange line along the sole. Scripts 43 and 44 take the newest copy in the row `rigged.blend`, `light.blend` (50), `worn.blend` (54, with the watch): a copy older than the one it was made from does not count, so after 42 always run 50 and 54 again.

The hero in the game (`game/main.js`, `game/creature.js`): `walk` and `run` are mixed by speed with their feet in step, W or a full push of the touch stick runs, Shift or a light push walks. His blow lands by the fist like the one of Haddad: `side` turns him so the fist meets the middle, `step` brings him to the right distance, `low` bends him down to low crates. The cracked wall stops him. Any material made from a loaded one must also take `normalScale`, or the wrinkles are lit upside down.

The watch: `parts/hero_watch.parts.json` (cm at his real size; its `status` line says whether Osama has said yes). `51_measure_wrist.py -- hero hero_watch` measures the arm, checks the numbers against each other and against every clip and pose, and saves `models/work/hero/watch_place.json` (where it sits). `node scripts/52_draw_watch_plan.mjs hero hero_watch` draws it flat on the real outline of the arm: `renders/hero/watch_plan.svg`. After a change in the numbers run both again, then:

1. `53_build_watch.py -- hero hero_watch` (6 s with `quick`, about 90 s with the pictures in `renders/hero/watch_built.png`): builds the 31 parts, checks them against the numbers, writes `models/hero_watch.glb` (1,548 triangles, `/viewer/?model=hero_watch`). Colours sit in the corners of the faces, no pictures.
2. `54_wear_watch.py -- hero hero_watch` (3 s): hangs it on the bone `LeftForeArm`, lets the skin under the cuff follow only that bone, takes out the 129 triangles nobody can see, and checks every clip and pose for skin that comes through.
3. `44_export_rigged.py -- hero`: `hero.glb` has 18,917 triangles and 2.15 MB.

In the game `hero.lamps.light(N)` in `game/creature.js` lights the first N of the ten lamps (1 at the start). The dial and the lamps shine by themselves with `toneMapped: false`, or the camera of the room turns the orange yellow. Export the hero before opening the game: the page gives 404 while the file is being written.

The change (`game/change.js` keeps the time and draws the light, `transform()` in `game/main.js` runs it): the clip `press` stops with the finger on the dial (`pushDial`, `letGo` in `creature.js`), the dial goes in 2 mm, the ten lamps light up one after the other, light runs from the watch over the body, and the bodies change places in the flash. The seconds are in `LONG`. Back to the hero the light starts in the chest of Haddad, and the hero appears with his finger still on the watch. Haddad goes into the watch at the end of the puzzle (`to: "watch"`, the hero stays himself). In `45_make_clips.py` `press` works out the right arm from the place of the dial (`models/work/hero/watch_place.json`), so a new watch or arm needs only a new run. The glow of a body is added to the materials of three.js (`Glow.wear`), the light on the room is in the shader of `room_look.js` (`flashAt`, `flashColour`, `wave`); all of it is behind an `if` and off when nobody changes. With "reduce motion" on the device there is no camera move and a weak flash. Tests use `game.swapBodies()` (at once); `changes(TIMES, SEED)` in `game/test_room.js` tests the whole change. Measured 2026-12-24: the bodies change places after 0.93 s (1.3 s the first time, 0.47 s on the way back), and he can move again 0.5 s later; next to a wall a finger goes up to 5 cm into it while he lifts his arm, and the camera can jump once by up to 1 m when a wall is in its way. Pictures: `renders/hero/change_first.jpg`, `change_to_haddad.jpg`, `change_back.jpg`.

Turning (`turnTo()` and `drive()` in `game/main.js`): every body has a top speed for turning (`spin` in `FORMS`), goes where it looks, and turns on the spot first when the way is behind it. Head and chest turn first (`look` in `creature.js`), the feet step round one after the other (`round` in `feet.js`, `pace` seconds a step), and `feet.room()` stops the hips before a leg twists. `turns(FORM, "open" or "step")` in `game/test_room.js` measures it. Measured 2026-12-24: Haddad's shoe turns at most 46 degrees away from his body in the open and 71 at the platform (187 before). Numbers were not enough here: a film strip showed a body without its upper half that no test had seen, so film every change of a movement. Pictures: `renders/haddad/turn_on_the_spot.jpg`, `turn_on_the_platform.jpg`.

The hero's legs when he turns (2026-12-25, Osama: they crossed each other): light bodies (the hero) also slow down on a turn before they run on (`slows`, `keeps` in `FORMS`), play the run no faster than the feet can follow (`tempo` in `creature.js`), and `feet.js` keeps every foot on its own side and leads it round the other leg (`side()`, `apart()`, `beside()`, constants `PASSES`, `APART`). Measured in 25 movements: the legs never come closer than 9 cm (14 in a straight run). A player who turns at random gets single pictures below 7 cm, about 0.5%.

Running in circles (2026-12-25, Osama: his legs got longer or went into each other): the ankles crossed by 15 to 35 cm and a leg was pulled straight in a quarter of the pictures. Now `near()` in `feet.js` has the last word for the hero: a foot stays on its own side of the body (`NEXT`, `WIDE`) and never gets further from it than in his run, a planted foot is dragged along instead. On a bend he takes quicker steps (`ROUNDS`) and slows down (`bend` in `FORMS`: speed times turning, m/s x radians/s). `circles(FORM)` in `game/test_room.js` measures it, the straight run is its first line. Measured: ankles at least 9 cm apart side by side, legs at least 9 cm from each other (14 in a straight run), a leg nearly straight in under 6% of the pictures. The price: a planted shoe slides a little in a tight circle.

Haddad's blow (new 2026-12-25, Osama: more realistic and smoother): `hit` in `parts/haddad.clips.json` takes 1.9 s and lands at 0.72 s: weight back, elbow up and back, the left foot steps 38 cm forward (`front_foot`), then hips, chest and arm one after the other, on down to the floor and slowly back. It lands 1.76 m in front of him, 1.11 m high; the fist is fastest at 22 m/s. In `game/creature.js`: `EASE` (share of the time it blends in and out), `AGAIN` (after 1.75 s the next blow may begin, the old one fades), `recoil()` plays it backwards (`REBOUND`) when the fist meets something that stands. `step` 1.55 in `FORMS` brings him to the right distance. A blow at the wall from more than about 1.9 m misses, that is out of his reach. Picture: `renders/haddad/blow_hit.png`.

Haddad runs (2026-12-25, Osama: he is a little slow): 2.9 m/s instead of 1.8 (the hero 3.6), with a heavy clip `run` of his own in `parts/haddad.clips.json`; Shift or a light push of the stick walks, for every body. He now takes the careful legs of the hero (`keeps`, `slows`, `bend` in `FORMS`), wider and slower: `girth` and `cadence`. Script 45 has a check of its own for a single frame in which a leg flips over: the first run had one, all other checks passed, and it only showed in the game as a knee that jumped. In `feet.js` `swing()` turns each half of a leg together with the axis of its knee, and near a step the heel swings up less (`KICKS`): the knee of the hero off the platform now turns at most 75 degrees in one picture (139 before). Measured: Haddad's legs never closer than 28 cm in circles, his knee at the platform at most 39 degrees a picture (71 before), 28 of 28 crates broken by the right blow, the puzzle played to the end once, the corridor (44 s, 48 before) and the power room twice, 12,000 random pictures without a fault. Not judged by Osama yet. Picture of the clip: `renders/haddad/run_run.png`.

Jumping (`game/jump.js`, 2026-12-25, Osama asked for it): Space, or the button Jump. The hero rises 0.67 m and pulls his feet up another 25 cm, so he gets onto one crate (0.8 m) but not onto two; Haddad 0.33 m. The numbers are in `jump` in `FORMS`. `jump.js` keeps the stages (bend, air, land) and the height, `fly()` and `touch()` in `feet.js` place the legs, `tryJump()`, `headroom()`, `slideOff()` in `main.js` do the rest. Out of a run he leaves the floor with the foot that carries him and runs on with the other. Going over the edge of a crate is a fall with the same code. In the air: no blow, no use, no change. On a crate: no change into Haddad. The camera follows less than half of a jump. `jumps(FORM, TIMES, SEED)` in `game/test_room.js` jumps at the crates from all sides (one pile without its top crate), `randomWalk` jumps too. `footing()` keeps him on the edge of a crate or desk when the gap next to it is too narrow for him (he got stuck beside the desk of the control room). Measured 2026-12-25: 100 jumps of the hero at the crates, 53 landed on one, nobody inside something or stuck; 48,000 random pictures in the corridor with 1,024 jumps, the only fault was that gap, and its walk was clean afterwards; in the chain room 21,000, with a chain up to 19 cm in him for some single pictures. The button works at phone size, both ways up. Not tried: a real phone; nobody has listened to the landing sound.

When the hero runs off the platform his hips go down before the foot has passed. Letting the hips wait (`below` in `feet.js`) helps the knee but drops the body with a jerk (6.7 instead of 4 m/s), so it was left as it was.

The camera (`cameraRoom()` in `game/main.js`) also looks to both sides, so it glides closer before a corner is in the way, and it stays over the floor. `cameraRides(FORM, SECONDS, SEED)` measures jumps. Measured 2026-12-24: at most 17 m/s during a change (64 before).

Sounds (`game/sound.js`): made in the browser, no files. `press`, `charge`, `flash` are called by `game/change.js`; M or the button turns the sound off. `await sounds()` in `game/test_room.js` measures loudness (peak has to stay under 1). The change and the puzzle (`SCENE`) have sound so far, steps and blows do not.

On a phone: `node viewer/serve.mjs wifi` gives out only the files of the game, on port 8124, to devices of the home network, and prints the address. Windows blocks it until Osama himself adds a firewall rule for that port. Tried at phone size in the browser only, not on a real phone.

Feet in the game (`game/feet.js`, `game/ground.js`): the clips walk on a flat floor. Near the platform, a wall or a chain, `feet.js` takes over the legs: a planted foot stays where it is, a foot in the air is led to a place where the whole shoe fits (on the step or in front of it) and lifted over the edge, and the hips follow as far as the legs reach. `mindTheStep()` in `game/main.js` slows him down at the edge (`climb`, `edge`, `brake` in `FORMS`), and `later()` tells a foot where the body will be when it lands. The hanging part of a chain stops bodies (`slim` in `FORMS`), the part that lies (`lies`, worked out for every picture) is stepped over, or stood on when a step would get too long. Steps and walls have the last word over a lying chain, or a foot ends up inside the platform. Where nothing is near, a foot takes the height the body stands on. Measured 2026-12-24 on the skin: legs go at most 1.3 cm (hero) and 2.3 cm (Haddad) into the platform (24 cm before), and hands or feet touch a chain by up to 6 cm in 1 to 4% of the pictures taken next to a chain. Run `stepsUp` with more than one seed: one seed missed a jump of 33 cm. Picture: `renders/chain_room/step_up.jpg`.

The puzzle of the chain room (`game/captive.js`, built 2026-12-24 on Osama's yes to five steps): Haddad hangs in four chains and throws himself against them; the key is in a random crate behind him, never the first one that breaks; three locks open with Use, the rusty one (front left) only after the others: there the key breaks and he tears the chain himself; then he comes, and Use takes him into the watch. Too close while fewer than two locks are open = he knocks the hero back, nobody dies. Before that `player.met` is false and Change says "Your watch is empty." The numbers are at the top of the file.

Chains (`game/chains.js`): every link is a point that swings (120 times a second, asleep when calm), drawn in one go. Their places come from `parts/chain_room.parts.json` (`ring`, `lock`, `holds`, `rusted`) through script 20. Links, cuffs, locks and key: `parts/chain_props.parts.json` and `55_build_chain_props.py`, which writes `models/chain_room_look/props.glb` (75 KB). The chains are no longer part of `room.glb`: after a change of a ring or lock plate run 20, 21, 22 full, 23 light, 24. The arms of a body can be led to a place with `grab()` in `creature.js` (chains, locks). The hero bends down under a chain (`ducks` in `FORMS`).

Measured 2026-12-24: the puzzle takes the test player 42 to 61 s, four orders of the locks without a fault, one of them at 20 pictures a second; 54 of 54 knocks land him on his feet; a chain swings through him by up to 21 cm for single pictures; legs go at most 2.3 cm into the platform with loose chains on it. 89,709 triangles and 34 draws at the start of the room, 8.7 MB, less than 1 ms more a picture than before, and 1 to 3 ms for the moving instead of 0.4. This graphics card changes its speed every few seconds (the same picture takes 17 or 25 ms): compare two versions only by taking turns. Pictures: `renders/chain_room/freeing.jpg`. Not tried on a real phone, and nobody has listened to the new sounds yet.

The lab corridor (grey boxes, playable since 2026-12-25, Osama has not judged it yet): `game/corridor.js` builds it straight from `parts/lab_corridor.parts.json` while the page loads (metres, x to the right, y to the back, z up; three.js = x, z, -y), without Blender. Change a number, refresh the page. After that run `node scripts/61_draw_corridor_plan.mjs`: it checks that both bodies fit and that nothing cuts into something else, and draws `renders/lab_corridor/plan.svg`. http://localhost:8123/game/?corridor starts after the puzzle, with Haddad in front of the cracked wall.

- The way: the cracked wall, a gate that falls behind him, steam that throws the hero back and lets Haddad through, the valve for Haddad, the small door and the lever for the hero, the steel gate nobody can break, the last door for Haddad, "To be continued". Each can do what the other can not, and nobody dies. In the two small rooms nobody can change, because Haddad does not fit.
- When the first gate is down, the chain room is no longer drawn and its puzzle is closed (`leaveFirstRoom()` in `main.js`, `close()` in `captive.js`). For the corridor the side wall behind the cracked wall is open up to 3.4 m (`exit_right_top` in `parts/chain_room.parts.json`).
- The light is worked out once at loading, by rays from the lamps to the corners of the boxes, in four channels (white, red alarm, blue, flicker). `lightBodies()` moves the two lamps of the bodies to the two lamps that matter where the player stands.
- The grey boxes stay under the finished look: bodies and the camera bump into them.
- A blow goes to what the body faces or what the camera looks at (`findTarget()` in `main.js`). Only by the body it hit the steel gate instead of the valve.
- The wheel of the steam (2026-12-25, Osama: nobody shuts a valve with his fist): a click or Use, and Haddad walks up to it (`player.goes` in `main.js`: small steps, a new push on the stick calls it off), holds the rim in both hands and turns it in three pulls, about 5 s in all; the steam gets less with every pull. The hero tries too, and it does not move. The numbers are in `TURN` in `corridor.js`; `close()` in `creature.js` bends the fingers and turns the palms (`grip`, `roll` of `hands`). `valve(FORM, { times, seed })` in `game/test_corridor.js` does it from many places: 22 of 22 (Haddad), 10 of 10 (hero). Whatever stands in for `later()` must also give `vx`, `vz` and `stop`, or the feet become "not a number": only a random walk found that.
- Tests in `game/test_corridor.js`, a fresh page for each: `escape({ seed, dt })` plays from the wall to the end, `wander(STEPS, SEED, STAGE, FORM)` moves at random from one stage on (0 wall down, 1 gate down, 2 steam off, 3 steel gate open, 4 last door down), `goBack(FORM, SEED)`, `runBack(FORM, LATE)`, `scalded(TIMES)`, `knocks(TIMES)`, `await speed(PICTURES, STAGE, FORM)`.
- Measured 2026-12-25: the test player needs 48 to 53 s and had no fault with five seeds, one of them at 20 pictures a second. 72,000 random pictures in all stages without a fault. 32,900 triangles and 36 draws in the corridor, 82,000 and 56 in the gap, where both rooms are in sight. A picture took 17 ms in the steam, 20 ms in the gap and 18 ms in the chain room, in the same minutes. Phone sizes looked at in the browser, both ways up.
- Known: the camera hops by up to 1.4 m for one picture when the hero looks to the side in the small door, or changes right next to a wall. With Haddad in his chains `randomWalk` shows a few single pictures of `sunk` and `chain` (up to 9 in 15,000), in the version before the corridor too.
- Not tried: a real phone. Nobody has listened to the new sounds (alarm, slam, hiss, valve, lever, motor). The times, the brightness and the distances are guesses until Osama has played it.

The power room (grey boxes with the whole puzzle, playable since 2026-12-25, Osama has not judged it yet): `game/power.js` builds it from `parts/power_room.parts.json`, the same axes as the corridor, which ends at x 20.3 where the room begins. `game/grey.js` holds what both places share (light in the corners of the boxes, gates, signs, messages). After a change of a number run `node scripts/66_draw_power_room.mjs`: it checks and draws `renders/power_room/plan.svg`. http://localhost:8123/game/?power starts in front of it, as Haddad. `?both` starts there with both monsters in the watch and the generators off.

- The way: the water is live in a steady beat (`shock` in the parts file) and mats are always safe; three generators in any order (Haddad breaks the cover of 1, the hero gets through the gap to lever 2 and jumps up to lever 3), each one off makes its part of the water safe and dark; then Haddad breaks the glass, the hero holds the watch to the monster (Use), it goes into the watch, and its spark opens the exit. `mode` in `power.js` says how far it is. The hero is thrown to a dry place, Haddad is numb for 1.15 s (`player.stun`), nobody dies.
- The third body: `saeq` in `FORMS`, a working name. Since 2026-12-25 his own model (`models/saeq.glb`: 14,000 triangles, 1.48 MB) instead of simple shapes. `game/charge.js` lets his lines and eyes shine (whatever is a full blue in his picture) and makes his skin 1.7 times lighter. His own light hangs over his head (`bodyLamps()` in `power.js`), inside of him it burnt his arms white.
- `player.choice` is the monster he was last. `partner` is the monster of the last change, from one monster to the next the one he was.
- The wheel of the watch (`game/wheel.js`, 2026-12-25, Osama: faces in a circle that comes out of the watch, no cards in the corner): as soon as there are two monsters, E (or Change on a phone) opens it, and the time nearly stands still (`SLOW`). Mouse: point in a direction and click, or hold E, point, let go. A number takes its monster at once, also without the wheel (0 = the tenth). Phone: tap a face, or slide from Change to a face. The face in the middle goes back to the hero. E, Escape, the right button or a click beside it closes it. With one monster E changes at once, with none it still is a hand. **Use is F now** (E before). Q opens the wheel too: until 2026-12-25 it gave the last monster at once, and Osama, who played from the start, never saw the wheel. When a second (or later) monster goes into the watch the wheel comes out by itself after 1.4 s with "New" on that face (`wheelWish` in `main.js`), and a key pressed while he is still busy counts for 2 s. A long press without pointing at a monster leaves it open (`HOLD` 450 ms). `openWatch()`, `pick()`, `raiseWatch()`, `whyNot()` in `main.js`; a choice waits up to 2 s until a blow or a jump is over. A new monster needs a line in `MONSTERS` and `FORMS`, a place in `BIG` and `LONG` in `change.js`, and a line in `scripts/72_cut_faces.py` (17 s a face: cuts it out of the approved picture and its `_cut.png`, horn and fin stand out over the rim). Measured with `game/test_wheel.js` (`?both`): 42 of 42 choices right (`choices()`: seven ways, all bodies), six ways to close it (`closing()`), long, short and early presses from every body (`presses()`), ten faces fit at 1280x720, 667x375 and 375x667 without touching (`many(10)`, 66 px the smallest).
- `knees` in `creature.js`: 1 = on his knees, in between he squats; `lowest()` says how far the body has to come down for it.
- `openEnd()` in `corridor_look.js` takes the old wall and grille at the end of the corridor out of the finished look while it loads.
- Tests in `game/test_power.js`, a fresh page with `?power` for each: `rescue({ seed, order, careless, dt })` plays it to the end, `wander(STEPS, SEED, STAGE, FORM)` (0 nothing, 1 to 3 generators off, 4 glass broken, 5 in the watch, 6 exit open), `await speed()`, `look_at(VIEWS)`.
- Measured 2026-12-25: 65 to 80 s for the test player, five full runs with four orders without a fault, one at 20 pictures a second, one straight on from the corridor; 27,000 random pictures in stages 0, 3, 4, 5 and 6 without a fault. 9 to 10 ms a picture in the room at 1024x768, 17 ms from the corridor, 57,000 triangles.
- The way to lever 2 (2026-12-25, Osama could not find it): `signs`, `arrows` (they run until it is pulled) and the lamp `two_gap` in the parts file, shining knobs on both levers, and a hint for the hero too. A sign on a grey box needs the right `looks` (front, back, left, right): the old sign of generator 2 faced into the machine and nobody could see it.
- The look of the monster Osama likes: `references/saeq/look.webp` (2026-12-25). From the building pose (`pose_three_quarter.webp`) the free generator made him in one run (`downloads/saeq_trellis2_1/`, no account). He stands 3.3 m tall while he is worked on. Order (about 4 minutes): `30_cut_background.py -- references/saeq/pose_three_quarter.webp plain`, `32_place_creature.py -- downloads/saeq_trellis2_1/saeq_raw.glb work/saeq/big 3.3 0`, 33 with start -35, 34 with 30000 (`parts/saeq.clean.json`), 35 twice with `refine` and once without, `67_paint_saeq.py -- saeq pose` with `parts/saeq.paint.json` (45 s: the side the picture does not see is mirrored, lightning is drawn on his back, only blue lines and eyes are blue so the game can let them shine), 32 again to `models/saeq_try1.glb` at 1.9 m. 30,000 triangles, 1.38 MB, one closed skin, all checks of script 37 pass. The generator had made a sixth finger behind the little one on both hands: `cut_off` in `parts/saeq.clean.json` takes it off in step 34, so always count the fingers of a new model from above too. Bones (2026-12-25, about 1 minute): `39_place_joints.py -- saeq` (hips hidden under the cloth: by proportions), 41, `42_add_bones.py -- saeq none`, 43, 44; settings in `parts/saeq.joints_read.json`, `saeq.rig.json`, `saeq.poses.json` (with `kneel` and `stride`). 52 bones, 33,810 triangles, `/viewer/?model=saeq_poses`. Clips (`parts/saeq.clips.json`): walk 1.5 m/s, run 5 m/s, `hit` is a push with an open hand (`hand` bends the wrist back) that lands at 0.27 s; `clear` in `run` keeps bare toes off the floor. `parts/saeq.light.json` for script 50. Order after a change: 45, 42, 45, 50, 44 (about 6 minutes).
- Script 50 now checks for triangles that lie on top of each other in the picture and spreads them out (they gave dark spots on his fin). The hero and Haddad were made before that check.
- Measured with his model: two full runs of `rescue` (one at 20 pictures a second) and 10,000 random pictures without a fault; `circles("saeq")` in `game/test_room.js`: legs at least 12.6 cm apart, like the hero; 11 to 14 ms a picture at 1024x640. The whole game is 12.5 MB before packing, more than the 10 MB we set.
- Not tried: a real phone; nobody has listened to the new sounds; the legs of the third body were only looked at while running straight.

The finished look of the power room (2026-12-25, from two pictures Osama painted in ChatGPT: `references/power_room/look_1.webp`, `look_2.webp`, seen from the cameras in `cameras.json`). It lies on top of the grey boxes of `power.js`, which stay what bodies and the camera bump into. Where tiles are missing, paint peels and lightning burnt the wall is in `look` in the parts file.

1. `68_dress_power_room.py` (10 to 30 s): shapes, 28,241 triangles. A corner of a big flat side must not lie inside an angle iron: no light reaches it and the whole side turns black (`panel()` keeps away from them).
2. `69_light_power_room.py -- draft` (70 s) or `full` (about 12 minutes, in the background): four lights apart, one for each generator and the capsule. `full only=p_iron` after a change of things only.
3. `70_paint_power_room.py` (`signs`, `marks_long`, `marks_short`, `marks_floor`, `marks_ceiling`, `light`: about 50 s each, run only what changed).
4. `65_export_corridor.py -- power_room`: `models/power_room_look/room.glb`. Without the word it still makes the corridor.

- `game/power_look.js` draws it and `dressUp()` in `power.js` swaps it in, after the look of the corridor has loaded (it borrows its tiles, plaster and wear). If that fails, the grey boxes stay. `STRENGTH` at the top is how bright the lamps are.
- The floor is one program: concrete, water, mats, lightning. `mirrorNow()` draws the room once more from below the floor into a small picture (`MIRROR` is its share of the screen), and the water shows it. Lamp housings and the floor are left out of it.
- `await cost()` in `game/test_cost.js` says what each part costs the graphics card, by leaving it out in turns with the plain picture (the card changes its speed all the time, so only the share counts, and even that is off by 10%). Measured 2026-12-25 at 1024x640: 11 to 20 ms a picture plus 3 to 4.5 ms for the mirror, 62,000 to 79,000 triangles. In grey boxes it was 11 to 14 ms. Real pictures a second on this laptop with the pane in front: 24 to 39 at 1178x649.
- Measured with the look: four full runs of `rescue` in different orders, one of them straight on after `escape` through the corridor, and 18,000 random pictures in stages 0, 2, 4 and 6, nobody inside something or stuck. With seed 5 and order 2, 1, 0 at 20 pictures a second the test player misses one spot beside the capsule and then goes on; in grey boxes exactly the same.
- `renders/power_room/look_compared.jpg`: his pictures left, the game right. Looked at in phone size, both ways up. Not tried: a real phone.
- `models/power_room_look/` is 1.2 MB, of which the game loads the pictures (0.3 MB) and the packed model (0.16 MB).

The hall of the guard (playable since 2026-12-25, with its finished look and the real guard since the same day; Osama has not judged how it plays yet): behind the exit of the power room. `game/guard_hall.js` builds it from `parts/guard_hall.parts.json` (the same axes, from x 39), `game/guard.js` is the guard. http://localhost:8123/game/?guard starts in the passage in front of it as the hero, with both monsters in the watch. After a change of a number run `node scripts/73_draw_guard_hall.mjs`: it checks and draws `renders/guard_hall/plan.svg`.

- The rules Osama took (2026-12-25): the hero sneaks past the light, the baton stuns him and he wakes up in the passage, nobody dies. One hit from a monster is the end of the guard (Osama, 2026-12-25, after playing: he had used electricity, Haddad and the boy, and the guard always got up again): one blow of Haddad, one spark of Saeq, or the baton on Saeq, and he shakes, his lights die, he falls and never gets up. The boy alone cannot hurt him. `stays_down` in `guard` in the parts file; `false` brings back the old rule for another room (up again after `down` 9 s, light again after `dark` 10 s).
- The way: a round with three stops, four dark gaps between lockers, a hand lever in the far corner (only for the hero), and then the gate. The guard hears it open.
- His torch is his eye: `beam()` in the shader and `look()` in `guard.js` use the same cone, length and shadows (`hides` in the parts file). Change one, change the other. He also hears: running, landing, blows, and Haddad always. Walking softly is silent.
- His modes: walks, wonders (?), checks, looks, chases (!), down, dark. He runs 3.2 m/s, the hero 3.6: with 3.5 nobody got away, with 3.0 he never caught anybody.
- The gaps have to stay dark on his whole round. The first places did not: the light came past the corner of the block from the middle way. Script 73 checks that now.
- Whoever lies there for good is a line for the feet, like a chain on the floor (`layDown()` in `guard_hall.js`, `asLine()` in `ground.js`): everybody steps over him, nobody bumps into him.
- While the hero is knocked out the wheel stays shut, or its slow time keeps the screen dark. A blow of Haddad that is on its way is not stopped by the baton.
- Tests in `game/test_guard.js`, a fresh page with `?guard` for each: `sneak({ seed, dt })` plays it as the hero alone, `caught()`, `knocks(TIMES, SEED, DT, STAYS)`, `sparks(TIMES, SEED, DT, STAYS)` (STAYS `false` = the old rule), `over()` (all bodies walk over him), `flee()`, `hides()`, `wander(STEPS, SEED, FORM, OPEN)`.
- Measured 2026-12-25 with the end of the guard: 12 of 12 blows, 13 of 13 sparks and batons keep him down, over 100 walks over him without a foot in him or somebody stuck, 15,000 random pictures, the way out after his end with both monsters, the whole game in `link/`: no fault. The old rule still works (4 blows, 5 sparks).
- Measured 2026-12-25 (without a graphics card, so no times for a picture): the hero gets through unseen from six different moments, one at 20 pictures a second, in 28 to 45 s. 12 of 12 caught wake up well, 12 of 12 blows of Haddad and 12 of 12 sparks work, 2 minutes in each gap unseen, 41,000 random pictures without a fault. The game from the first room through the hall on one page without a fault: twice, and once more in `link/` with the limits of the host. Not tried: a real phone, and nobody has listened to the new sounds.
- The guard himself has his own part below.

The finished look of the hall (2026-12-25, from two pictures Osama painted in ChatGPT: `references/guard_hall/look_1.png`, `look_2.png`, cameras in `cameras.json`; the second one was painted straight along the hall, not from our camera). It lies on top of the grey boxes of `guard_hall.js`. Its numbers are in `look` in the parts file. On Linux about 1 minute in all:

1. `76_dress_guard_hall.py` (2 s): shapes, 14,692 triangles, and the letters of the signs as triangles (no PowerShell). It checks that nothing stands out of the grey boxes: the torch throws the shadows of the boxes, not of the shapes.
2. `69_light_power_room.py -- draft guard_hall` (7 s) or `full guard_hall` (50 s): red lamps, pale lamps, day, windows in the roof. One soft light at the entrance has no lamp of its own, so that one can read the signs.
3. `70_paint_power_room.py guard_hall` with `signs`, `marks_...`, `light`; `65_export_corridor.py -- guard_hall`; `71_pack_for_game.py guard_hall_look/room`. Without the word `guard_hall` these scripts still make the power room (checked: the same pictures to the last point).

- `game/hall_look.js` draws it, `dressUp()` in `guard_hall.js` swaps it in after the look of the power room. If that fails, the grey boxes stay. `STRENGTH` = how bright the lamps are, `TORCH` = the torch, `SURFACES` = colours of walls and floor.
- `beam()` (cone and shadows of the torch) lives in `hall_look.js` now and is used by walls, floor, air and the grey boxes.
- The floor has no mirror picture: the four windows in it are worked out (`floorShader`), which is much lighter.
- Corners that lie inside or behind another thing get no light and turn a whole side black: seen at the lockers and behind the signs. The plates of the signs are in the zone `h`, which throws no shadow.
- Measured with the look on: `sneak` twice (once at 20 pictures a second), 6 `caught`, 6 `knocks`, 6 `sparks`, `hides`, `flee`, 4,000 steps of `wander`, the game from the first room to the end once here and once in `link/` with the limits of the host: no fault. 14.55 MB in `link/`, 98 files. Looked at in phone size. Not tried: a real phone; no times for a picture, there is no graphics card here.
- `renders/guard_hall/look_compared.jpg`: his pictures left, the game right.

The guard (2026-12-25, Osama: "make this guard realistic with his movement because we are going to use him in multiple places"): `models/guard.glb`, 1.80 m, 16,172 triangles with torch and baton, 52 bones, clips `idle`, `walk`, `run`, `alert`, `hit`, `fall`, `rise`. The body is from the free generator (`downloads/guard_trellis2_1/guard_raw.glb`, made by Osama from `references/guard/pose_cut.png`), the movements are recordings of real people. He stands 3.3 m tall while he is worked on. About 6 minutes in all:

1. `34_clean_creature_shape.py -- models/work/guard/big.glb guard 30000` with `parts/guard.clean.json`. New there, all optional, other bodies do not have them: `fill_tight`, `solid`, `thin_off`, `calm`, `untangle` (pieces of the unfolded skin that lie on top of each other get a place of their own: a piece of the vest had painted a dark patch on his elbow).
2. `77_paint_guard.py -- guard pose` with `parts/guard.paint.json`: paint from the picture and from the generator. Also saves how much each place shines.
3. `39_place_joints.py -- guard`, `41_free_fingers.py -- guard`, `42_add_bones.py -- guard none` (`helmet` in `parts/guard.rig.json`: the hard helmet follows only the head).
4. `79_equip_guard.py -- guard place`: torch and baton from `parts/guard_gear.json`, laid on the vest and into the closed fist.
5. `78_clips_from_recordings.py -- guard OUT.png|none CLIP`, one after the other or side by side, then once `-- guard none all`, which joins them. Then 42 and all of 78 again (the skin is smoothed where the clips tear it).
6. `50_lighten_for_game.py -- guard`, `79_equip_guard.py -- guard wear`, `44_export_rigged.py -- guard`, `71_pack_for_game.py guard`.

- The recordings (`downloads/cmu_mocap/`, 24 files, 120 pictures a second, free for commercial use, `SOURCE.txt`; `scripts/recording_tools.py` reads them). They ask for this text in the credits: "The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217." `parts/guard.clips.json` says which part of which recording becomes which clip, and why. Script 78 brings them onto his bones, closes the loops, plants the boots, keeps arms and baton out of the body and the body out of the floor, and checks all of that.
- To use him in another room: a room gives the class `Guard` (`game/guard.js`) his numbers and his round (like `guard` and `route` in `parts/guard_hall.parts.json`), the model and a shadow, and answers his questions about walls (the list is at the top of the file, `guard_hall.js` is the example). `guard_body.js` moves the body and knows no room. Every guard gets a body of his own out of the one loaded model; two at a time were tried.
- He is nearly black, and in a dark hall one saw only a shadow: `SEEN` in `guard_body.js` gives his cloth more light than it would have. More than 1.7 looked grey and blue.
- His chest goes exactly where his torch points, whatever the clip does with it, because the torch is his eye. He turns softly (`steer()`): at full speed at once his knees jumped by 23 cm.
- `moves(DT)` in `game/test_guard.js` measures every movement in the game: how deep a boot goes into the floor, the fastest bone, jerks, sliding boots.
- Measured 2026-12-25: every clip passes its checks (`rise` may stretch the skin 1.7 times instead of 1.6, only in the deepest crouch); boots go at most 2 cm into the floor in the game; his jerks are as big as those of the hero. In the hall: `sneak` four times (one at 20 pictures a second), 12 of 12 `caught`, 10 of 10 `knocks`, 10 of 10 `sparks`, all four gaps unseen, `flee` 2 of 10 away, 14,000 random pictures and more without a fault. The game from the first room to the end in `link/` with the limits of the host: no fault, 15.28 MB, 103 files. Not tried: a real phone, and no times for a picture (no graphics card here).
- Pictures from the game: `renders/guard/game_close.jpg`, `game_walk.jpg`, `game_hit.jpg`, `game_down.jpg`.
- On this Linux computer run at most two or three test pages at a time (`uptime` first: other projects test here too). Five at once overloaded it and pages did not load within a minute.

The guard built from his picture alone, by code (2026-12-25). **Osama said no the same day: "not real at all".** Only kept as a try: `74_build_guard.py` with `parts/guard.build.json`, `75_look_at_guard.py`, `renders/guard/built_compared.jpg`.

Bones: `scripts/rig_tools.py`. Every bone bends around its own X (plus = the natural way), Y runs along the bone. In the poses file `Both` is written for the left and mirrored to the right. Clips start from the pose `stand` (arms level), not from the building pose.

Clips: `scripts/motion_tools.py` turns "where hips, feet and arms go" into bone turns. Clips stay on the spot and the game moves the creature: at `walk_speed` (1.45 m/s for Haddad) the feet do not slide, so when the game moves it faster, play the walk faster by the same share. `hit` starts and ends exactly where `idle` starts, and lands at `hit_time`. Limits used: sole slides under 15 mm, seam 0 mm, hands never through the body.

## Safety

- Before a big change, back up the files it touches.
- Budget is $0. Ask before using any paid tool or generator.
- Never put API keys or passwords in chat or in project files.
- If an import looks stuck, check the scene before retrying, so nothing is imported twice.

## Corrections

When Osama corrects something, add the correction here as a rule.

- Anything new in the game is tried by playing from the first room (`freeing`, `escape`, `rescue` one after the other on the same page), not only from a shortcut like `?both` (2026-12-25: the wheel worked there and he could not find it in the real game).
- People and creatures come from the generator, never from shapes built in Blender by numbers, also when it is only one picture away: the guard built that way was "not real at all" (2026-12-25).
- Monsters are chosen by their faces in the wheel that comes out of the watch, not in a corner of the screen (2026-12-25). The faces must stay small: too big was 'huge' (`SMALL` in `game/wheel.js`, 2026-12-25).
- A person has to move like a person: use recordings of real people (script 78), not movements made up from numbers (the guard, 2026-12-25).
- What a monster does to an enemy has to count: one hit is the end of the guard, he does not get up again after some seconds (2026-12-25).
- Things that people hold in real life are held and turned, not hit (the valve, 2026-12-25).
- Everything the player reads in the game is in English: buttons, messages, names, page title (Osama, 2026-12-24). Chat with Osama is in English only too, never Arabic (Osama, 2026-12-24; this replaces the earlier rule of Egyptian Arabic).
