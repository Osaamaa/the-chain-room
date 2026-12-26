# The Chain Room

A small realistic 3D game for the browser, on a laptop or a phone. A boy finds a huge monster chained up in an old secret laboratory. Find the key, open the locks, free the monster, and take it into your watch. Then you can turn into it, and break out through the next rooms.

**Play it:** https://claude.ai/artifact/X42Na45wsNY3o9taezfY6f

![The chain room](renders/chain_room/freeing.jpg)

This is work in progress: four places (the chain room, the lab corridor, the power room, the guard's hall), one hero, two monsters and a guard. The version behind the link can be older than the code here. It has not been tested on a real phone yet.

The plan for the whole game, six chapters with a story for one player and one for two friends, is in [design/six_chapters.md](design/six_chapters.md). Playing with a friend is not built yet.

## Run it on your computer

You only need [Node.js](https://nodejs.org). There is nothing to install and nothing to build.

```
git clone https://github.com/Osaamaa/the-chain-room.git
cd the-chain-room
node viewer/serve.mjs
```

Then open http://localhost:8123/game/. To look at a single model, open http://localhost:8123/viewer/?model=haddad.

## Controls

| | Keyboard and mouse | Touch |
|---|---|---|
| Move | W A S D | left stick |
| Walk slowly | Shift | push the stick lightly |
| Look | mouse | drag on the right side |
| Hit | left click | Hit |
| Jump | Space | Jump |
| Use | F | Use |
| Open the watch, choose a monster | E, or the numbers 1 and 2 | Change |
| Sound | M | button at the top |

## What is where

| Folder | What it holds |
|---|---|
| `game/` | the game, in plain JavaScript with three.js |
| `viewer/` | the local server, a page to look at models, and a copy of three.js |
| `models/` | the finished models; `models/work/` holds the steps in between |
| `scripts/` | numbered Blender scripts in Python that build, paint, rig and export everything |
| `parts/` | the numbers of every model: sizes, joints, poses, movements |
| `references/`, `downloads/` | the pictures and files the models started from |
| `renders/` | pictures made to check the work |
| `design/` | the game design draft and the plan for the six chapters |

`CLAUDE.md` holds the full working notes: how to run each script, in which order, and what was measured. The models were made with Blender 5.2.6 in the background. A few large in-between files are left out, `.gitignore` lists them and says which scripts make them again. To make the version for a link, run `node scripts/60_make_link_version.mjs`.

## Made with

- [three.js](https://threejs.org), MIT licence, in `viewer/vendor/three/`
- Textures from [Poly Haven](https://polyhaven.com), CC0, listed in `downloads/polyhaven/SOURCE.txt`
- Reference pictures from ChatGPT; first versions of the characters from TRELLIS and TRELLIS.2 on Hugging Face, then cleaned, painted and rigged with the scripts here
- Movements of the guard from recordings of real people, listed in `downloads/cmu_mocap/SOURCE.txt`. The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.
- Written with Claude Code

No licence has been chosen for this project yet.
