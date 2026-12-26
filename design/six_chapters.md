# THE CHAIN ROOM: six chapters, two stories, one game

Everything is in this file: how to work, how to build and render in Blender, all six chapters and the ending, each one told twice (alone and with a friend), and how two players work.

---

# Part 0. Read this first

You already made the pictures, the room plans, the texts and ten props for my game **The Chain Room**. Now I want you to turn all of it into the finished game: six chapters and the ending. Use everything you made. Do not start a new design.

**The most important rule: the phone comes first.** Most people will play this game on a phone, and it must be the best experience there. Design every room, puzzle, button, text and camera for a phone and two thumbs first. After that make it good for the laptop too. If something is only good on a laptop, it is not finished. All rules for the phone are in Part 2, under "The phone comes first".

**The second rule: the monsters are the heart of the game.** Their skin, their bones, their movement and their superpowers must be very realistic, and each one must be a joy to play. Part 14 is a whole book about them. Read it before you build the first body, and give this the most time.

**What I want from you**

1. Build every monster, person, room and thing in **Blender**, from the pictures you made, as good as you can.
2. Use the pictures, sizes, texts and props from the package as they are. **Render everything in Blender** and show me the renders before it goes into the game. Part 2 lists every render I want.
3. Put it into the game that already exists. Do not write a new game.
4. Make it playable **alone** and **with one friend**. These are two different stories in the same rooms. Both are told here to the very end.
5. Make it funny, warm and exciting. In the friend story the two players must really need each other.
6. Make each chapter harder than the one before.
7. Keep the game as light as possible. It must run smoothly on a normal phone that is a few years old, and on a normal laptop.

**What you have**

- **Everything you made is in this file in your sandbox: `/root/The-Chain-Room-Complete.zip`** (sandbox:/root/The-Chain-Room-Complete.zip). All the data and the story that we agreed on are in it: 279 files in six folders.
- The game: https://github.com/Osaamaa/the-chain-room (three.js, plain JavaScript, no build step). Read `CLAUDE.md` first: it says how everything was made and what was measured. Four places, the boy, Haddad, Saeq and the guard are finished there. **If you cannot open the link,** I attach the same game as `the-chain-room-for-chatgpt.zip`: unpack it, run `node viewer/serve.mjs`, and open http://localhost:8123/game/. If you have neither the link nor the file, tell me before you start.

**First step, before anything else: unpack the file and look at all of it.**

```
mkdir -p /root/chain && cd /root/chain
unzip -q -o /root/The-Chain-Room-Complete.zip
find "The Chain Room" -type f | wc -l
```

Then read `Read first.txt`, `Contents.csv` and `Picture index.csv`, open every picture, and read every text. Write me a short list: what you found in each of the six folders, and in which chapter you will use it. Every monster, room, person, thing, poster, note and line must have its place. If the file is not there any more, tell me at once and I will send it to you again. Do not make new designs in its place.

| Folder in the package | What it is for |
|---|---|
| `01 Monsters` | `01 Look.png` and `02 Building pose.png` of eight monsters. Haddad and Saeq are in `05 Cover and screens/References` and finished in the game |
| `02 Rooms` | Pictures of ten places, `Puzzle.txt`, `Layout.svg`, `Room.json` and `Object positions.csv` with all sizes |
| `03 People` | The professor, the director, the heavy guard, with face pictures |
| `04 Things` | Ten finished props as `.blend` and `.glb` |
| `05 Cover and screens` | Cover, start screen, title, app icon, eight posters |
| `06 Story and texts` | The story, the opening film, all spoken lines, the ten monster files, the ten notes, the hints |

**Use Blender for everything you make:** bodies, rooms, things, light, movement, films and renders.

**How to work**

- Work on **one chapter at a time**, in the order of this file. Finish it, test it, render it, show me, and stop. When I write **NEXT**, go on.
- In every chapter: grey boxes and puzzle first, and play them with touch buttons in phone size before you make anything beautiful. Then the models, then light and surface, then sound, then both stories tested from start to end.
- If this file and your older puzzle text disagree, this file wins. Exact positions of objects are in `02 Rooms/<room>/Room.json` and `Layout.svg`. They were never tested in the game, so test them and move things when a body does not fit.
- If something cannot be done, tell me what and why. Never say that something is finished when you did not run it.
- The budget is zero. Use only free tools. Ask me before you use anything that costs money.

---

# Part 1. The whole game on one page

A ship with ten monsters landed in a quarry. The director of a secret laboratory caught them all. The laboratory lies under an old cement works in the desert. The monsters are not evil. They are scared, hungry, stubborn, and funny.

Their strange round watch is a **lifeboat**. A monster can travel inside it, and whoever wears it can borrow the monster's shape. But only if the monster says yes. That is why the watch never worked for the director. He gives orders. The boy asks.

Three workers cannot look away any more: the cook, the technician and the night guard. They hide the watch in the lunch delivery and hope that a grown-up driver finds it. That night the driver is a 15-year-old boy who does his mother's round.

| Chapter | Places | New monsters | What is new and harder |
|---|---|---|---|
| 1. The extra lunch | Chain room, lab corridor | Haddad | Learn to move, look, use, change. No clock. |
| 2. Lights out | Power room, guard's hall | Saeq | Danger with a rhythm. The first guard. |
| 3. Fast and high | Speed tunnel, deep shaft | Khatef, Motasalleq | The first clock. The first deep fall. Changing while you move. |
| 4. Water and fire | Flooded pump hall, furnace hall | Ghawwas, Modarra | Remember an order. Two dangers at once. |
| 5. The quiet lunch | Silent chamber, acid store | Sada, Akkal | Darkness and noise. Something that runs out. The heavy guard. |
| 6. Nobody is here | Fallen tunnel, control centre | Haffar, Bahet | No more hints. Cameras, guards, and all powers together. |
| The end | The way up, the world above | all ten | Ten doors, the director, the sunrise. |

## The two stories

**Alone: "The extra place."** One boy, one watch. He is alone in the dark, but he is never lonely, because everyone he frees comes along. He learns that the watch has ten seats, and one more place in the middle: for the person who answers the call. *A rescue starts with one small, funny sound.*

**With a friend: "Two taps."** Two best friends, two watches. They argue about everything, mostly about who ate the last sandwich. The watches are two halves of one lifeboat. The professor wants to know which half is stronger, so she keeps trying to split them up. She locks doors between them, she plays them lies, and in the end she makes them fight. It fails, because they have a sign that nobody can copy: two taps on the watch. *You are not brave alone. You are brave because somebody is waiting on the other side of the door.*

Both stories use the same rooms, models, sounds and monsters. Only the puzzle, the short scenes and some lines change. So the game stays small. Make one room file and two puzzle files.

## The people and the monsters

| Who | Size | Power | Personality, for movement and jokes |
|---|---|---|---|
| The boy | 1.65 m | Fits into small places, jumps 0.67 m, uses keys and switches | Brave mouth, shaking knees |
| The friend (friend story) | 1.65 m | The same | Counts everything, is always hungry, never admits that he is scared |
| Haddad | 2.4 m | Breaks walls, pushes, lifts, turns big wheels | Huge and careful. Afraid of breaking small things |
| Saeq | 1.9 m | Spark up to 4 m, runs 5 m/s, walks on live water | Tired and polite. Lamps blink when he laughs |
| Khatef | 1.95 m | Runs 9 m/s | Cannot stand still. Finishes before you explain |
| Motasalleq | 1.7 m | Climbs rough walls and ceilings | Patient. Likes to answer upside down |
| Ghawwas | 2.0 m | Swims and dives | Gentle and sad, then happy like a child in deep water |
| Modarra | 2.1 m | Shield against fire and blows | Slow and loyal. Stands in front of people without being asked |
| Sada | 1.6 m | Her call makes edges visible in the dark | Has no eyes, hears everything, also your stomach |
| Akkal | 1.8 m | His spit melts thin steel | Always hungry. Disgusting and lovable |
| Haffar | 1.7 m | Digs through soft earth | Grumpy. Complains without words, never stops |
| Bahet | 2.0 m | Invisible while he stands still | So shy that people sit down on him |
| The guard | 1.8 m | Torch, baton, good ears | Bored and tired, wants a window |
| The heavy guard | 2.0 m | Like the guard, in armour | Slow, very serious, his armour squeaks |
| The professor | 1.70 m | Runs the tests | Cold and curious. Slowly starts to doubt |
| The director | 1.88 m | Owns the place | Calm. Never says please |

Sada is "she". All the other monsters are "he". Monsters never speak. They answer with sounds, looks, and two taps.

## Rules that are true everywhere

- **Nobody dies on screen, no blood.** Whoever fails is thrown or carried back to the last safe place. That takes at most 3 seconds.
- **One hit from a monster is the end for a normal guard.** He shakes, his light goes out, he falls and stays down. The boy alone cannot hurt him. (This is already in the game. Keep it.)
- **The heavy guard needs two blows from Haddad**, or one blow from behind. Saeq's spark only stops him for 3 seconds. Akkal's spit glues his boots to the floor for 6 seconds.
- **Every danger warns first**, with light *and* sound, so the game also works without sound.
- **Every freed monster stays free.** No puzzle takes a monster away for good.
- **The player always asks.** To take a monster into the watch, the player holds out the watch and presses Use. The monster decides and comes.
- **A small joke in every room.** Never during the most dangerous second. Always just before it or just after it.
- All text in the game is English. Short words. Subtitles for every line.

## Controls

These controls are already in the game. Keep them, and add the helps for the phone from Part 2.

| Action | Phone | Keyboard and mouse |
|---|---|---|
| Move, look | Left stick, drag on the right side | W A S D, mouse |
| Walk softly | Push the stick lightly | Shift |
| Jump | Jump | Space |
| Hit, or the power of the monster | Hit | Left click |
| Use | Use | F |
| Open the watch and choose a monster | Change | E, or the numbers 1 to 0 |
| Sound on and off | Button at the top | M |

New, only in the friend story:

| Action | Phone | Keyboard | What happens |
|---|---|---|---|
| **Two taps** | Tap | T | You tap your watch twice. Your friend's watch shakes and shows where you are and what you look at, also through walls |
| **Give** | Give | G | The monster you have chosen flies as a small light to your friend's watch. If you carry something (a key, bread), you throw that instead |
| **Help up** | Use | Hold F next to a friend who is down | He is back on his feet after 2 seconds |
| **High five** | Five | H | If he answers within 3 seconds, both watches flash. If not, you stand there with your hand in the air |

---

# Part 2. The phone, Blender, renders and a light game

## The phone comes first

**The screen**
- The phone is held sideways: this is the main way to play. Held upright the game must still work, with the buttons in other places. When somebody turns the phone, nothing jumps and nothing is lost.
- Nothing important lies under the camera hole, the round corners or the bar at the bottom of the phone.
- No scrolling, no zooming and no text selection by accident while one plays. If the phone allows full screen, offer it. If not, the game must fit anyway.
- Letters are never smaller than 16 pixels. One short line at a time. White on a dark strip, so that one can read it in the sun.
- Everything the player needs must be big enough and bright enough to see on a small screen. Dark rooms need brighter edges on a phone: test the power room, the silent chamber and the fallen tunnel with the screen at half brightness.

**Two thumbs**
- At most **four big round buttons** at the right: Hit, Use, Change, Jump. At least 56 pixels wide, 12 pixels apart. The one that is useful right now glows. Buttons that do nothing here are not shown.
- The stick appears where the left thumb lands. A light push walks softly. Also give a small **Quiet** button above the stick that keeps him walking softly, because that is hard with a thumb.
- The power of the monster aims by itself at the nearest thing that makes sense. Nobody has to aim exactly with a thumb.
- No puzzle needs three fingers. No puzzle needs "hold this button and press that one with the same hand".
- For every "hold" there is a setting "press once to hold, press again to let go".
- The watch opens as a ring of round pictures, small enough to see the room, big enough for a thumb. With ten monsters: slide the thumb along the ring and let go. The last two monsters can be swapped with one quick tap.
- The camera helps: it turns slowly to where he runs, and shows the next goal when nobody touches the screen. Speed of looking can be changed.
- A small shake of the phone for blows, taps and falls, on phones that can do it. It can be switched off.
- Time limits are 25% longer on a phone.

**What changes in the rooms on a phone**

| Place | On the phone |
|---|---|
| Guard's hall | The Quiet button. A big, clear sign at the edge of the screen shows where the guard is looking |
| Speed tunnel | Khatef runs by himself after the white line. The thumb only steers left and right |
| Deep shaft | The stick climbs. The camera stands further away, so that the thumb does not hide the way |
| Pump hall | The stick swims, two buttons for up and down. The pumps glow big and one after the other |
| Furnace hall | One tap lifts the shield, one tap lowers it |
| Silent chamber | The pale lines of Sada's call are thicker. The phone shakes lightly near a hole |
| Acid store | Tap on the friend to throw. Akkal's mouth is a big target |
| Fallen tunnel | Tap on the soft patch to dig. Shaking warns of falling stones |
| Control centre | The false fight has only two big buttons: Swing and Fall |
| The way up | Before each pair the watch shows the two monsters that were used last, so changing is quick |

**With a friend on the phone**
- "Play with a friend" gives a link with one button to copy it. The friend taps on it in a chat, and is in the room. No account and no download, if that is possible.
- A phone and a laptop can play together, and nobody has a disadvantage.
- Next to the small picture of the friend sits one big round button: **Two taps**. The buttons for Give and high five appear only when they are useful.
- Both must be able to play without speaking and without writing.
- When the internet is gone for a few seconds (lift, train), the game waits up to 30 seconds and goes on where it was.

**Everyday life with a phone**
- A call comes, or somebody looks at another app: the game stops at once and goes on in the same place later, also when the phone has thrown the page away. Save at each door and after each big step of a puzzle.
- One room takes 3 to 6 minutes, so that one can play a room on the bus. The start screen says **Continue** first.
- Sound starts with the first tap. Everything also works on silent: each sound that matters has a light or a sign.
- The phone must not get hot. Do not draw more than 60 pictures a second, draw fewer while a menu is open, and offer "save battery" with 30.

**Numbers for the phone** (goals, please measure them)

| What | Goal |
|---|---|
| From the tap on the link to playing, on normal mobile internet | 10 seconds |
| First download | 4 MB |
| A new room with its monster | 2.5 MB |
| Triangles on screen in the new rooms | 70,000 |
| Draws for one picture | 60 |
| Pictures in the memory of the phone | 100 MB |
| Speed | 60 pictures a second on a new phone, never under 30 on one that is four years old |

Use the small `_small` pictures and the automatic sharpness that the game already has. The game was never tried on a real phone, only in phone size on a computer. **A phone size on a computer is not a phone.** You cannot hold my phone, so after each chapter give me a test link and a list of ten short things to try on it, and wait for my answer before you call the chapter finished.

## How to build the bodies

There are eleven bodies to make: Khatef, Motasalleq, Ghawwas, Modarra, Sada, Akkal, Haffar, Bahet, and then the people: the professor, the director, the heavy guard. That is eight monsters and three people. The friend is the finished boy with other colours.

1. Start from `02 Building pose.png` of each one (arms away from the body). Compare with `01 Look.png` for skin, mood and scars. The professor and the director also have `03 Face.png`: use it for the head, because the body picture alone gives a weak face.
2. **Never build a body out of balls, boxes and tubes.** I tried that with the guard and he looked wrong. Make the first shape from the picture (free picture-to-3D tool, or sculpt it), then clean it in Blender.
3. Set the real height from the table in Part 1. Feet on the floor, origin between the feet, metres, looking to -Y.
4. Close holes, reduce triangles, unwrap, and bake colour and fine wrinkles from the detailed shape into two pictures: colour and normal.
5. Give him bones with the same names as the finished bodies in the repo, at most 4 bones for each point. Five separate fingers. Test hands, shoulders, knees and hips in extreme poses.
6. Details, extra bones, clips and the stages of each power are in Part 14, for every monster. **People must move like people:** use free recordings of real movement, as for the finished guard.
7. Check in numbers: feet do not slide or sink, no jerk where a clip starts again, no hand goes through the body.

## How to build the rooms

1. Build grey boxes from `Room.json`. Walk through with the smallest and the biggest body. Haddad needs a way 2.5 m wide and more height than his 2.4 m. The boy fits through 0.7 m.
2. Build the finished look on top of the boxes. The look may never change what a body bumps into.
3. Set a Blender camera where the picture was painted from (at the entrance, 1.6 m high) and match `01 Entrance.png`: big shapes, places, colours, light. Then match the second picture of the room, from the other side.
4. Work out the light in Blender with **Cycles** and bake it into the surfaces. Lamps that change in the game (alarm, fire, darkness) get a baked picture of their own, so the game can fade it in and out.
5. Use your ten finished props from `04 Things`: security camera, light beam post, card reader, examination bed, control desk, work lamp, loudspeaker, mine cart, lift cabin, gas bottles. Make lighter copies for the game where they are too heavy.
6. Hang your eight posters from `05 Cover and screens/05 Posters for the walls` in the rooms. Each chapter says where.

## The renders I want to see

Render with Cycles, with real materials and noise removal, 1920 x 1080 or larger for the final ones. Small quick ones are fine while you work.

| For | Renders |
|---|---|
| Every monster and person | Front, side, back, three-quarter; the face close; one power pose; one picture beside your concept picture |
| Every room | From the entrance and from the far end, each beside your concept picture; one from above without the roof; one of the most exciting moment with the characters in it |
| Every thing | One three-quarter picture |
| Every chapter | A title picture: 9:16 and wide 19.5:9 for phones, 16:9 for laptops |
| Every room and monster | One picture out of the running game in phone size, with the touch buttons on it |
| Opening and ending, both stories | Every shot as a finished render, then the film |

Show me the picture and your render side by side. Write what is still different. Fix it at most three times, then show me and ask.

## Keep it light

The four finished places set the measure. All their packed models and pictures together are only 4.6 MB. New rooms must be just as careful.

These are the outer limits, for a laptop. The goals for the phone above are lower.

| What | Limit |
|---|---|
| First download before one can play | 5 MB |
| A new room together with its monster | 3 MB |
| Triangles on screen at one time | 100,000 |
| A body | 15,000 triangles (the boy with his watch: 19,000) |
| A thing | 2,000 triangles |
| Pictures on a body | one colour and one normal, 1024 (Haddad 1536), half as big on phones |
| Speed | 30 pictures a second on an old laptop, 60 as the goal |

- Load only the room you are in and the next one, while the player is busy. Throw away the rooms behind him.
- Load only the monsters who can appear in this room.
- Bake the light. Use one or two moving lights at most.
- Use one picture for many things. Draw things that repeat (chains, foam wedges, drums, rails) in one go.
- Make water, fire, dust and smoke from simple flat shapes and small shaders. No big simulations in the game. In the film renders you can use them.
- Use WebP pictures and the packing script in the repo (`scripts/71_pack_for_game.py`).
- If the game is slow, lower the sharpness first. That is already built in.
- Tell me after each chapter: megabytes, triangles, and pictures a second. Only numbers that you measured.

---

# Part 3. Chapter 1: The extra lunch

**Places:** chain room, lab corridor (both finished). **New monster:** Haddad. **Hardness:** 1 of 7. No clock, only learning.

**Use:** the six pictures and `Opening.mp4` in `06 Story and texts/01 The story and the opening film`, the outside pictures in `02 Rooms`, the lift cabin, the posters *Keep the doors closed* and *Do not feed the subjects*.

**Build and render:** the opening for both stories (each six shots, 30 seconds), with the real models from the game and your pictures as the plan for the camera. The yard of the cement works at night is needed again in the ending, so build it once.

## Alone

**Opening film (30 s).** The boy brings ten suppers to an old cement works. A gloved hand takes the last tray and pushes an extra paper bag back to him. The bag jumps twice. He taps it twice. Under a warm round loaf lies an open steel watch and answers with two orange lights. He puts it on. The floor under him is a lift. It drops, and his grin stays behind for a second. Below, a huge figure pulls four chains tight. A thick finger taps the steel floor twice. The boy taps back. The game begins without a cut.

**Chain room.** Finished, keep it. The boy walks along the wall, breaks crates behind Haddad and finds the key (never in the first crate). Three locks open. The key breaks in the fourth, rusty lock, and Haddad tears the last chain himself. He bends down. Use takes him into the watch.

*New small joke:* before he goes into the watch, he smells the lunch bag, takes the loaf between two fingers, and gives half of it back.
> Boy: "I brought food. I may have guessed the size wrong."

**Lab corridor.** Finished, keep it. Haddad breaks the wall, a gate falls behind, the alarm starts. Steam throws the boy back but not Haddad, who turns the big wheel. The boy fits through the small door and pulls the lever. Haddad pushes up the last door.

*New small joke:* when the boy becomes Haddad for the first time, he looks at his hands, scratches his head, and hits the lamp.
> Boy: "Careful, hands. We're here to help."

**End of the chapter.** Behind the last door all lamps blink like a heartbeat. The loudspeaker clicks.
> PA: "Good morning. The sky is available in the canteen."
> Professor, quietly, to herself: "You waited for him to say yes. Why?"

## With a friend

**Opening film (30 s).** Two boys carry the suppers. The friend lost a bet and has to carry the heavy half. They count the sandwiches: one is missing. "You ate it." "You ate it." The extra bag jumps twice and both step back. Inside are **two** watches, tied together with one blue string, one with an orange light, one with a pale blue one. Both boys grab for the orange one. The lift drops with both of them shouting.

The friend has the same body as the boy. His jacket has pale blue lines instead of orange ones, his hair a different tone, and his watch shines pale blue.

**Chain room, together.**
1. Haddad can look at only one of them. Who comes too close, or taps twice, gets his eyes. The other one is free to move behind him.
2. One keeps him busy, the other breaks crates and finds the key.
3. The key opens one lock, then Haddad turns round to the noise. So they must swap jobs after each lock. The key can be thrown across the room with Give.
4. At the last lock the key breaks. Both must pull the loose end of the chain at the same time (both hold Use). Then Haddad helps, and it tears so suddenly that both boys sit down on the floor.
5. Haddad looks at the two watches and cannot decide. He taps on both. He goes into the watch of the one who was busy in front of him.
> Friend: "Why you?" Boy: "I have the bread." Friend: "I *had* the bread."

**Lab corridor, split in two.**
1. The gate falls **between** them. One is in front with the steam, the other one is behind the gate with Haddad.
2. They see each other through a small window. The one with Haddad learns **Give**: Haddad flies as a light through the glass.
3. The one in front becomes Haddad and turns the steam wheel. It springs back when he lets go, so he has to **hold** it.
4. Now the one behind crawls through a low air shaft (new, 0.9 m high, too small for Haddad) and comes out behind the steam.
5. He pulls the lever in the small room. The steel gate opens, and Haddad can let go and run through.
6. The last door is heavy. Haddad holds it up, the friend goes under it and pushes an iron block below it. Only then Haddad can follow. If the friend waits too long, Haddad's knees begin to shake and he looks at him very reproachfully.

**End of the chapter.** First high five of the game. If nobody answers, the one with his hand in the air gives it to Haddad's hand in the watch light.
> PA: "Report every escape. Also report both of them."
> Professor: "Two watches. Which one is the strong one?"

## If it goes wrong
Haddad pushes a boy who comes too close. Steam throws him back. In the friend story the other one keeps all progress.

## Finished when
- Both stories run from the film to the last door without a stop.
- The friend story cannot be won by one player alone, and no player waits longer than 10 seconds with nothing to do.
- A new player understands everything without reading more than one short line at a time.

---

# Part 4. Chapter 2: Lights out

**Places:** power room, guard's hall (both finished). **New monster:** Saeq. **Hardness:** 2 of 7. Danger with a rhythm, and the first person who is looking for you.

**Use:** gas bottles, card reader, posters *Report every escape* and *Days without an escape*, note 1 of the night guard.

**Build and render:** only small new parts for the friend story: a second hand lever, two steel plates in the floor that hold back the current, one bench in the guard's hall. Render the new title picture: all lamps dead, only blue lines in the dark.

## Alone

**Power room.** Finished, keep it. Saeq sits in a glass capsule, and three cables pull the power out of him for the whole laboratory. The wet floor is safe for 3 seconds (the last 0.8 seconds warn), then it is live for 1 second. The rubber mats are always safe. Three generators must stop, in any order: one behind a steel cover (Haddad breaks it), one at the end of a one-metre gap (only the boy), one on a platform 1.4 m high (the boy jumps over a box). Each one makes a third of the water safe and a third of the lamps dark. After the third everything is black. Haddad breaks the glass. Saeq falls out, and his light is dying. The boy holds out his watch and gives him a spark back.
> Boy: "You brought your own night light."

**The way out.** The door has no power. The boy becomes Saeq and hits the dead socket.
> Boy: "I hope I charged my socks."

**Guard's hall.** Finished, keep it. A guard walks his round with a torch. The light is his eye, and he hears running, landing and heavy steps. The boy walks softly from one dark gap to the next, pulls the lever in the far corner and gets out. Or a monster ends it with one hit. Both ways are right.
> Guard: "Next shift, I want a window."

**New here:** the paper of the night guard on his table: "There are ten meal slips and eleven plates in the sink. I counted twice. That took most of my break."

**End of the chapter.** The gate closes behind the boy. On the other side the lights come on again, room by room, as if somebody is following him.
> Professor: "I gave him a whole laboratory of light. He gave it to you for nothing."

## With a friend

**Power room, together.**
1. Two steel plates lie in the floor. While Haddad stands on one, he presses the cable under water and one strip stays safe. He cannot leave, or the strip is live again. So one holds the way open and the other walks.
2. Generator 1: Haddad breaks the cover, then the other one pulls the lever inside with his thin arm.
3. Generators 2 and 3 now have a safety lock: both levers must go down **within one second**. One boy is in the narrow gap, the other on the platform. They cannot see each other. They count aloud, or tap: two taps, then pull.
4. Dark. Haddad lifts the glass off and holds it. The other one crawls under it to Saeq.
5. Saeq is nearly out. **Both** watches must be held out, one to his left hand and one to his right hand, like starting an old car. The first try only makes their hair stand up. The second works.
> Friend: "Is my hair doing the thing?" Boy: "It is doing all the things."

**Guard's hall, together.** Now there are **two** guards with two rounds, and they talk to each other.
1. The way to the lever is never dark long enough for one. So one makes a noise (two taps against a locker) and a guard comes to look, while the other one moves.
2. The lever has to be held down. While one holds it, the gate is open for the other. Behind the gate is a second lever that holds it from there.
3. Who gets caught is put on **the bench** and has to sit there. The other one can sneak up and free him (Help up). While you sit there, you can talk nonsense to the guard: each press of Use says one line and keeps him busy for 4 seconds. That is a real tactic.
> Boy: "Do you take lost kids to the front gate?" Guard: "Sit." Friend, from behind a locker: "He's good at that."
4. Haddad and Saeq can each end one guard with one hit. But the second guard hears it and comes running.

**End of the chapter.** Two watches, two monsters. Each can be one of them at the same time for the first time. They look at each other, both very big, and both say the same thing at once.
> Both: "You look terrible."

## If it goes wrong
Live water throws you back to the last mat. A baton puts you in the passage before the hall (alone) or on the bench (friend). If both sit on the bench, both start again in front of the hall. Everything that is switched off stays off.

## Finished when
- The water, the dark and the guards look the same on both screens at the same moment.
- Alone, the hall can be won without touching anybody, and also by one hit.
- With a friend, there is a way through for two careful players and another one for two loud ones.

---

# Part 5. Chapter 3: Fast and high

**Places:** speed tunnel (10 x 40 x 5 m), deep shaft (10 x 10 x 18 m). **New monsters:** Khatef, Motasalleq. **Hardness:** 3 of 7. The first clock and the first deep fall. For the first time the player has to change while he moves.

**Use:** `01 Monsters/01 Khatef`, `01 Monsters/02 Motasalleq`, `02 Rooms/01 The speed tunnel`, `02 Rooms/02 The deep shaft`, the lift cabin, the poster *No running* at the entrance of the speed tunnel, the notes of the cook (speed tunnel) and the technician (lift motor).

**Build and render:** both monsters, both rooms. Khatef needs the best run in the whole game: render it from the side as a strip of pictures and show me. Motasalleq needs clips for climbing up, sideways, over the edge to the ceiling, hanging, and dropping.

## Speed tunnel, alone

Khatef sits behind thick glass and shakes his leg. He was made to race machines until he fell down. He never knows if the next bell is for him.

1. **Boy:** a yellow handle sits in a one-metre gap beside the glass. Pull it. The red lamp of the cell goes dark and the start post opens.
2. **Saeq:** hit the open socket in the post (up to 4 m away). The bar behind the glass slides away.
3. **Haddad:** hit the loose glass. It folds down into the floor.
4. **Boy:** hold out the watch, then press START. Khatef is in the watch before the boy has finished his sentence.
> Boy: "Hi. I'm here to res... oh. You're in."
5. **Khatef, the dash:** cross the white line (this starts the clock, not the button) and run 32 m in the right lane. He needs 3.6 seconds. The three shutters begin to fall after 4 seconds.
6. **Harder part:** beyond the finish the red door has a second dead post. Its lamp stays blue for only 5 seconds after the dash. The player must change from Khatef to Saeq while he is still sliding, and hit it.

*Jokes:* the big fan blows whoever is too slow back down the whole track on the seat of his trousers, to START. The boy tries to press START with a casual lean and slips off. Khatef eats his bread so fast that there is only a cloud of crumbs.
> PA: "Please do not race the furniture."

**What he finds:** every shutter has the same little ship pressed into the steel as the buckle of his watch.

## Speed tunnel, with a friend

1. One boy goes into the gap and has to **hold** the handle. The other one is Saeq and hits the post.
2. Haddad breaks the glass. Khatef runs three times round both boys and goes into the watch of whoever stood still.
3. The shutters are broken now and fall at once. The friend at START holds them up, one after the other, with the orange button: press when the runner is in front of shutter 1, again at 2, again at 3. The rhythm is fast: about one press a second.
4. The runner is through. Now he is on one side and his friend is on the other, 40 m apart. He **gives** Khatef back through the tunnel, and holds the hand switch of the fan with both arms. Now the friend runs, and the first one works the shutters from the far end.
5. Both are through. The red door opens only when two hands are on two plates.

*Joke:* both times are written on the wall. The slower one gets a small, sad beep. The game remembers who was slower and the boy mentions it until the end of the game.
> Friend: "I had wind from the front." Boy: "It's the same fan."

**The professor splits them:** behind the red door the floor opens. One slides to the bottom of the shaft, the other one hangs with his jacket on a walkway 5 m higher.

## Deep shaft, alone

Motasalleq hangs in a round cage under the ceiling, 15 m up. The painted walls took the skin off his pads. Somebody has left one strip of the wall rough all the way up.

1. **Saeq:** wake the lift motor with a spark.
2. **Haddad:** push the big weight 1.6 m along its rails until it drops into the square hole. The cage sinks down.
3. **Boy:** reach into the motor cover and set the small brake. The door of the cage springs open.
4. **Boy:** a hand with round pads presses against the bars. Hold out the watch.
5. **Motasalleq:** climb the rough strip on the right wall. Smooth paint makes him slide, so the way is not straight.
6. **Harder part:** the strip ends at 10 m. Drop onto the walkway, change to Haddad, and pull the chain of the crooked lift cabin. It swings like a pendulum to the other wall and back in 8 seconds. Change to Motasalleq, jump on the wall behind it, climb over the ceiling, and drop onto the highest walkway. The catch there lets the ladder down and opens the red door.

*Jokes:* the boy looks down once and only once, and his own echo answers. When he changes back at the top, he is still hanging on the wall for one second and then notices it.
> Boy: "I should've brought a taller ladder."

**What he finds:** a cargo cradle in the lift with sand and a strip of a hull with stars on it.

**End of the chapter, alone.** From the highest walkway he looks down. All lamps he has lit are still on. Four lights shine on his watch. They blink: two short ones.

## Deep shaft, with a friend

The one below cannot climb. The one above cannot see. Only together do they know the way.

1. The one below starts the motor with Saeq and pushes the weight as Haddad. The one above, on the walkway, sets the brake when the cage passes him. Too early: it stops too high. Too late: it goes past, and the weight has to go up again.
2. Motasalleq goes into the watch of the one above.
3. The rough places look the same as the smooth ones from close by. From **below**, with the work lamp, one sees them shine. So the friend below turns the lamp and shows the way with **Two taps**: a mark appears on the wall for 3 seconds. The climber goes from mark to mark.
4. Now the friend below must come up too. The climber stands on the walkway at 5 m, sends Motasalleq down with **Give**, and shines the lamp for him from above. So they pass one monster up and down, walkway by walkway, like two boys with one bicycle.
5. The lift cabin must swing. From the walkway at 10 m one pulls its chain as Haddad, the other one jumps from it as Motasalleq. The one on top lets down the ladder for the other.

*Joke:* the climber has a button that does nothing useful: he can wave. Every wave costs him one hand, and he hangs a little lower.
> Friend: "Don't look down." Boy: "You ARE down."

**End of the chapter, with a friend.** They climb out into a corridor with a window. Behind the window stands the professor. She looks at the boy, then at the friend, then she writes something down. The corridor gets two doors, one left and one right.
> Professor: "One of you is fast. One of you is careful. I only need one."
> Friend: "Which one is fast?" Boy: "She means me." Friend: "She has seen the times on the wall."

## If it goes wrong
Shutter or fan: back to START, still as Khatef. Fall in the shaft: back to the last walkway you have touched. Everything that is switched on stays on.

## Finished when
- Khatef's run feels fast and is still easy to steer. No foot slides.
- The dash can be done by a normal player in at most four tries.
- The camera stays calm on the wall and on the ceiling, above all on a small phone screen.
- With a friend, the shutters react at once for the one who presses and look right for the one who runs.

---

# Part 6. Chapter 4: Water and fire

**Places:** flooded pump hall (14 x 16 x 6 m, basin 4 m deep), furnace hall (14 x 16 x 7 m). **New monsters:** Ghawwas, Modarra. **Hardness:** 4 of 7. Remember an order. Two dangers at the same time.

**Use:** `01 Monsters/03 Ghawwas`, `01 Monsters/04 Modarra`, `02 Rooms/03 The flooded pump hall`, `02 Rooms/04 The furnace hall`, gas bottles, posters *Wet floor* and *Wash your hands*, the notes of the night guard (pump desk) and the cook (furnace wagon), the hint at the pump desk.

**Build and render:** both monsters, both rooms. Water: a flat moving surface, moving light on walls and ceiling, a different colour under water, bubbles. Fire: flat flames with light that is baked for "on" and "off". Render the moment when Ghawwas swims out of his tank into the open basin, and the moment when Modarra covers somebody with his arms.

## Flooded pump hall, alone

Ghawwas stands in a glass tank that is too small to turn round in. Behind him on the glass, somebody has painted the sea.

1. **Boy:** pull the yellow handle. The three pumps blink and sing, one after the other.
2. **Saeq:** hit them in the same order: **2, 3, 1**, from the dry walkway.
3. **Haddad:** turn the red wheel. The water sinks 0.8 m, the tank opens to the basin.
4. **Boy:** Ghawwas lays his chin on the edge. Hold out the watch.
5. **Ghawwas:** jump in. For ten seconds nothing is asked of the player. He may just swim. This is the most beautiful moment of the chapter, so leave it quiet.
6. **Harder part:** under water, by the round gate, are three pipes. The gate opens to the same tune **backwards: 1, 3, 2**. Only the bubbles show which pipe is which. Then swim under the rising gate.

**The big surprise.** When the tank is empty, something glints in it: a piece of the captain's chair. The boy holds his watch against it. A small map of a ship shines above the watch. Ten seats, exactly like the ten lamps. Five are lit. Then a hand appears in the centre, and when the boy lifts his palm, a tiny picture of him stays in the middle. He points at himself. Five lights blink: yes. No words.

*Joke:* the boy shakes the water out of his shoe. A small fish of light, a reflection, jumps out of it. He looks at the shoe. Then he puts it on again very slowly.
> Boy: "If it gets cramped, tap twice."

## Flooded pump hall, with a friend

1. The professor has put a screen between the pumps and the desk. The one at the desk **sees** the lamps but cannot reach the pumps. The one at the pumps is Saeq but **sees** no lamps. So one has to tell the other the order. Without voice: two taps on the right pump on the plan at the desk, and it lights up for the friend.
2. The order gets longer: first three, then four, then five notes (2-3-1, 2-3-1-3, 2-3-1-3-2).
3. Haddad holds the red wheel, and the other one frees Ghawwas.
4. A boy cannot breathe under water, but there is a **bucket**. Upside down on his head it holds air for 20 seconds. Ghawwas swims and pulls the friend with the bucket behind him. At two places air comes out of a pipe, where the bucket fills up again.
5. At the gate one tune has to be played by two: each has two pipes and they take turns.

*Joke:* everything that the friend says inside the bucket sounds like a bucket. His lines have subtitles with question marks.
> Friend, in the bucket: "Mmbl mmh mbl?" Boy: "He says he is fine."

**The big surprise, with a friend.** One watch shows only the left half of the ship, the other one only the right half. They hold the watches side by side, and the picture becomes whole: ten seats, and in the middle **two** small places, close together. The friend puts his picture in the left one. The boy says that he wanted the left one.

## Furnace hall, alone

Modarra sits in a black cage. The director tried to open the watch with heat, and Modarra put his hands around it.

1. **Saeq:** hit the blue socket of the crane. Now two rows of fire begin to beat: 4 seconds quiet, 2 seconds fire. Four lamps count.
2. **Boy:** cross in the quiet time. The switch on the left pillar brings the hook over the cage.
3. **Haddad:** cross the second gap, turn the stiff wheel, and lift the shell of the cage.
4. **Boy:** walk up to him and hold out the watch.
5. **Modarra:** the last row burns all the time. Hold Use to lift the shield and walk through.
6. **Harder part:** behind the red door is a corridor with fire from both sides. The left row and the right row have different beats (3 and 4 seconds). The shield covers only the side that Modarra turns to. Listen, look at the lamps, turn, walk.

*Jokes:* the loaf in the bag is toast now. The smoke makes the boy sneeze, and Modarra carefully puts one finger in front of his face, like a fireman with a very small candle.
> Boy: "I'd hug you, but I have seen what you do to furnaces."

**End of the chapter, alone.** Six lights. On the other side of the door heavy boots squeak. The first look at **the heavy guard**: he fills the whole corridor, bends down, picks up one crumb of bread, and looks at it for a long time. He goes on. He has not seen the boy.

## Furnace hall, with a friend

1. One is Haddad at the wheel, one is the boy at the crane switch. The hook swings, and only the boy sees if it hangs right. He shows it with two taps. If they are too early, the empty hook knocks politely on the cage.
2. Modarra is free. Now the main part: **walk in his shadow.** One is Modarra and holds the shield. The other one stays within 1.2 m behind his back. Modarra cannot see him. The fire comes from the left, then from the right, and both have to turn together like one body with four legs.
3. The one in the shadow has the job: he hits three switches on the way with Saeq's spark, past Modarra's elbow.
4. In the middle they must swap. They stand back to back behind a pillar and use Give twice. They have one quiet beat, 4 seconds.

*Joke:* who leaves the shadow for a moment gets a smoking jacket and a bit of soot on the nose. The soot stays until the end of the chapter.
> Friend: "Am I on fire?" Boy: "Only a little." Friend: "How little?" Boy: "Keep walking."

**End of the chapter, with a friend.** They sit behind the door and share the toast: one half each, no argument, for the first time. Then the loudspeaker plays the voice of the friend: "I don't need him any more." The friend has not opened his mouth. They look at each other. Cut.

## If it goes wrong
Wrong pump: only the tune starts again. A boy without air is pushed up to the edge by Ghawwas. Fire: back behind the last pillar. Everything that is switched on stays on.

## Finished when
- Swimming feels free in all directions and the camera never leaves the water by itself.
- The tunes also work without sound, only with lamps, and also without colours.
- In the friend story both players can follow each other in the shield without shaking or jumping bodies.
- The surprise with the map works without one written word.

---

# Part 7. Chapter 5: The quiet lunch

**Places:** silent chamber (12 x 12 x 6 m), acid store (12 x 14 x 5 m). **New monsters:** Sada, Akkal. **Hardness:** 5 of 7. Darkness, noise, something that runs out, and the heavy guard for the first time as an enemy.

**Use:** `01 Monsters/05 Sada`, `01 Monsters/06 Akkal`, `02 Rooms/05 The silent chamber` (also the picture of how Sada sees), `02 Rooms/06 The acid store`, `03 People/03 The heavy guard`, the loudspeaker, the poster *Listen before you enter*, the notes of the technician and the cook, the hint at the capsule.

**Build and render:** both monsters, the heavy guard, both rooms. Sada's sight is a look of its own: black, and her call draws all edges as thin pale lines that fade in 4 seconds. Make a render of it beside your picture. Akkal's mouth needs a really good opening and closing.

## Silent chamber, alone

No sound comes back from these walls. Sada can hear everything, so the professor put her in a room full of loudspeakers.

1. **Boy:** the small switch next to the only lamp. Now a white ring shows every footstep. Whoever runs is pushed back softly by the loudspeakers.
2. **Saeq:** put out the two front loudspeakers with a spark each. Walk along the edge, between the black holes in the floor.
3. **Saeq:** the two in the back. The capsule opens a little.
4. **Boy:** two taps from inside. Two taps back. Hold out the watch.
5. **Sada:** now the last lamp goes out. Hit is her call: for 4 seconds one sees all edges. Find the way past the holes to the hidden door.
6. **Harder part:** the heavy guard comes in. His torch is the only light, and he walks to the place where he heard the last call. So every call shows the way **and** gives you away. Call, move, wait. Clever players call in one corner to send him there and then go to the other one.

*Joke:* in the total silence the boy's stomach makes a sound. A huge white ring runs across the whole room.
> Boy: "Can we agree that was my stomach?"

**What he finds:** Sada plays back the two taps from the first room. And then nine different answers, one from each prisoner. They have been knocking to each other through the walls for weeks. Nobody was ever alone here.

## Silent chamber, with a friend: the false voice

This is the turning point of the friend story.

1. A wall of foam comes down between them. Each one hears the voice of the other from the loudspeakers, cut together from things he said before. **Each player hears something different.** To the boy: "Leave him here. I'll go alone. He is too slow." To the friend: "I only took him along to carry the bag."
2. The game now asks both players the same question, without words: two doors, one with the light of your friend, one with only your own light. Your own door is open. If you go through it, you come to a corridor that ends at a mirror, and you have to go back. There is no way out alone.
3. Sada helps. When a real voice speaks, she sees a soft ring with small gaps: breath. A loudspeaker makes a perfect circle without a gap. Both players have to find the one real sound among four voices.
4. But the voices get better. In the last round the false one breathes too. Only one thing is left that nobody can copy, because it does not go through the air: **two taps on the watch.** Press T. If he answers, you know where he is.
5. Now they go to each other in the dark. One is Sada, sees the edges for 4 seconds after each call, and leads. The other one sees only the light of the tapping watch and follows. One wrong step, and he sits in the net below the holes and has to be pulled out.
6. Then the foam wall lifts. They stand face to face, both with their fists up.
> Boy: "Say something only you would say." Friend: "You ate the sandwich." Boy: "It's him."

From this moment both players get a new small sign on the screen: a thin line of light between the two watches when they are close together.

## Acid store, alone

Akkal lives in a steel box with many locks. Half of them he has already licked away. He stopped because nobody brought him bread any more.

1. **Haddad:** break the cracked cover on the second tank. The channel runs empty.
2. **Saeq:** hit the hinge of the bridge. It falls down flat.
3. **Boy:** take the lunch tin from the blue drum and push it through the slot at the bottom of the box. A happy noise. The locks melt.
4. **Boy:** Akkal offers him half of his bread, a bit wet. The boy looks at it. He takes it. Now hold out the watch.
5. **Akkal:** six thin locks on the vault door. Each Hit melts one. **But his spit runs out:** one bite is enough for two locks. There are three pieces of food in the room: one is easy, one is on a high tank (Motasalleq), one is behind bars (the boy).
6. **Harder part:** the heavy guard comes for the noise. His armour is thick, his boots squeak, he does not get tired. Haddad needs two blows, and after the first one the guard catches his arm. Or: spit on the floor in front of him, and his boots stick for 6 seconds. Then walk around him and hit once from behind.

*Jokes:* when there is no bread, Akkal eats other things. He tries a glove, a poster and a lamp, and has an opinion about each one. The heavy guard is glued to the floor, leaves his boots behind, and goes on in socks, still very serious.
> Guard over the radio: "I'm going to need a wider radio code."

**What he finds:** the blue string on the slot. The technician carried the watch out of here and tied the bag.

## Acid store, with a friend

1. One is Akkal and stands in the ring in front of the vault. The other one is the **cook**: he runs, finds food, and throws it with Give. Akkal catches it with his mouth open (hold Use). A good catch is worth three locks, a bad one only one, and it sticks to his face for a while.
2. The bridge has no power of its own. It stays flat for only 8 seconds after each spark of Saeq. So the cook has to be Saeq on the way there and a boy on the way back with bread in his hands.
3. Wrong food is allowed. Sock: small burp, no lock. Pie tin: he chews for a long time and looks at the thrower with disappointment.
4. The heavy guard comes. He can only look at one of them. One stands in front of him and talks or taps, the other one gets behind him. One blow from behind, or glue and push.
5. The six locks close again, one every 10 seconds, when nobody feeds Akkal. So the two have to keep a rhythm: run, throw, catch, melt.

**End of the chapter, both stories.** The vault rolls open. Behind it is not a treasure, only a long clean corridor and a very old lift. On the wall hang ten photos of ten monsters. Eight have a small orange cross on them. Under the last photo somebody has written in pencil: "Sorry."
> PA: "The night cook will explain the extra plate."

## If it goes wrong
Noise: pushed back to the last lamp. Holes: a net below, back to the last solid corner. Acid: a jump back with smoking shoes, and new shoes at the next door. The heavy guard carries a boy under his arm to the entrance and puts him down gently.

## Finished when
- The silent chamber can be played without sound and also with closed eyes and good headphones.
- In the friend story the two players really hear different things, and nobody can find the exit alone.
- The food always lies where one can reach it, and nobody can get stuck without food (a new piece comes through the kitchen pipe after 20 seconds).
- The heavy guard is clearly heavier than the normal one: slower, louder, harder to stop.

---

# Part 8. Chapter 6: Nobody is here

**Places:** fallen tunnel (10 x 20 x 5 m), control centre (16 x 14 x 6 m). **New monsters:** Haffar, Bahet. **Hardness:** 6 of 7. From now on no text tells the player which monster he needs. The room shows it, or he tries.

**Use:** `01 Monsters/07 Haffar`, `01 Monsters/08 Bahet`, `02 Rooms/07 The fallen tunnel`, `02 Rooms/08 The control centre`, `03 People/01 The professor`, `03 People/02 The director`, mine cart, work lamp, control desk, security camera, light beam posts, examination bed, the notes of the night guard and the technician, the hint at the glass office.

**Build and render:** the last two monsters, the professor, the director, both rooms. Bahet's skin takes the picture of what is behind him: do it cheaply, by mixing his skin with the picture of the wall. His slow fading needs a render as a strip of pictures. The faces of the professor and the director must be good enough for a close shot.

## Fallen tunnel, alone

Haffar sits in a pit under a heavy steel grid. He is offended. He has already dug seven ways out, and they put concrete on every one of them.

1. **Saeq:** wake the drill. Its hook comes up out of the dust.
2. **Boy:** jump on the box, pull the lever over the pit.
3. **Haddad:** hang the hook in the grid and pull it up.
4. **Boy:** Haffar climbs out, brushes the earth off his hands, and looks at the boy's thin arms with pity. Hold out the watch.
5. **Haffar:** dig where the dust moves, first patch, small air pocket, second patch, outside.
6. **Harder part:** now there are always two or three patches. Behind the wrong one is hard stone (a dull sound, nothing bad happens). Behind some of them the ceiling is loose: three small stones fall first, then a big one after 2 seconds. Steel rings are safe. In the last pocket one beam must be held: change to Modarra to hold it, and the light shows the last patch.

*Joke:* Haffar's own tunnel ends in the kitchen, directly below the stove. The boy comes up between two pots. There is soup. The game lets him eat it. There is no other reason for it.
> Boy: "Best door in the building."

**What he finds:** the kitchen hatch from the opening film, now from the inside. The cook, the technician and the night guard sit there and have coffee. They look at him. They look at the watch, with nine lights. Nobody says anything for a while. Then the cook gives him a second bowl.

## Fallen tunnel, with a friend

1. **The mine cart.** One is Haddad and pushes. The other one sits in the cart with the work lamp and works the switches of the track: left, right, right. Whoever sits in the cart sees the way. Whoever pushes sees only the cart. It ends in a pile of soft earth, always.
2. Free Haffar together: one holds the hook with the lever, the other one lifts the grid as Haddad.
3. **Digging for two.** Haffar has bad eyes and a good nose: he smells the right patch as a warm shine, but he does not see the falling stones. The friend behind him has the lamp, sees the stones, and warns him with two taps. Haffar stops at once. Then they swap, and now the other one is blind.
4. In the last pocket Modarra holds the ceiling up. The friend digs. Then the friend has to call: "Now", and Modarra has 3 seconds to run after him.
> Friend: "If we get out of here, you can have the left seat." Boy: "Really?" Friend: "No."

In the kitchen there are **two** bowls of soup and only **one** spoon.

## Control centre, alone

The newest and cleanest room, twelve screens, no people. In front of the stairs stands a glass cell that seems to be empty. A sign: SUBJECT 10.

1. **Boy:** the cameras turn away for 4 seconds, then sweep for 3 seconds. Go from desk to desk, pull the orange lever.
2. **Saeq:** hit the post of the five red beams. A fan starts and cold air blows on the glass.
3. **Sada:** something is breathing in the empty cell. Her call shows a thin figure, a hidden catch, and a drawing on the fogged glass: a chair.
4. **Boy:** open the catch. Do not hold out the watch at once. **Sit down on the floor and wait.** After 3 seconds a white hand appears next to his. This is the only monster that cannot be asked quickly.
> Boy: "Take your time. I've almost stopped shaking."
5. **Bahet:** whoever stands still disappears after 0.6 seconds. Go up the stairs between the sweeps. Under the big scanner stand still for 3 seconds.
6. **Harder part:** two guards and the heavy guard come in to look for him. There are four ways to win and all are right: hide as Bahet, switch off the lights with Saeq, dig under the floor as Haffar, or fight. The professor watches all of it from the office and the screens show his face twelve times.

*Joke:* a guard is tired, leans against the "wall", and the wall is Bahet. He stands there for a while and tells the wall about his week. The wall pats his shoulder. The guard says thank you and goes. A moment later he runs.

**The office.** The professor stands at the window. For the first time one sees her face close.
> Professor: "The watch went quiet when I put it on. Why?"

The player answers without words. There are two chairs. If he sits down and puts the bread on the table, she sits down too. If he taps on his watch twice, ten lights answer, and she starts back. If he simply stands there, she answers herself.
> Professor: "I never asked them."

She gives him the key card of the last lift. On the screens the director puts on a second watch, the only other one that was in the ship, and orders it to change him. Nothing happens. He gives the order again, louder.
> Professor: "He will come. Go. I want to see what they choose."

## Control centre, with a friend: the fight

1. The two go through the cameras together. One sits at the screens and sees where the cameras look, the other one walks. Then they swap.
2. Both have to sit down in front of the empty cell and wait. Whoever fidgets starts the 3 seconds again. This is terribly hard for two friends, and that is the joke.
3. Bahet takes a hand of each. As long as he holds them and nobody moves, all three are invisible. They go up the stairs like this: walk together, stop together. If one of them moves alone, a shoulder becomes visible.
4. At the top they are caught. **Steel shutters fall around the middle of the control centre.** The director speaks for the first time.
> Director: "Two halves of one watch. One of them is the stronger one. The other is spare parts. Show me."
> Boy, quietly: "Remember the school play?" Friend: "I was a tree." Boy: "Be an angry tree."

**The false fight.** The two have to fight so that it *looks* real, and nobody may get hurt.
- On the screen there is a bar: **LOOKS REAL**. It fills when one swings a blow and the other one falls at the right moment (Hit, and Jump within 0.4 seconds). The bigger the fall, the more it counts.
- If a blow really lands, the bar drops, the other one says "Ow" and may choose the next monster.
- Doing the same thing twice bores the director. The bar only fills well if they change monsters: Khatef runs in circles around Haddad, Modarra gets hit and yawns, Akkal spits past everybody.
- Every blow that goes past hits the glass wall behind. There is one small crack. After three heavy ones **at the same place** the wall breaks. The players have to find that out themselves.
- The professor sees that it is a game after ten seconds. One sees it in her face. She says nothing. She turns off the second camera, the one that shows the crack.
> PA: "Please stop cheering. This is a serious test."

5. The glass breaks, everybody is covered in white crumbs, and all alarms go on. They run. The professor stands at the lift and holds the door open. She gives them the key card.
> Professor: "I looked for the stronger half. That was the wrong question."

**End of the chapter, both stories.** Ten lights. The lift goes up. For the first time in the whole game, it is quiet. The boy (or the two) sit on the floor and lean against the wall. From the watch come ten small sounds, one after the other. They are snoring.

## If it goes wrong
Stones: covered with earth up to the nose, back to the last pocket. Camera: back behind the last desk. Guards: bench (friend) or first desk (alone). In the false fight nobody can lose, it only takes longer.

## Finished when
- Every puzzle has at least one way that needs no text at all.
- The scene in the office works with all three answers.
- The false fight makes two people laugh who play it for the first time. Test it with two windows, and make the falls bigger if it is not funny.
- Both faces look good in a close render and still fit into the limits.

---

# Part 9. The end: Ten doors

**Places:** the way up (round shaft, 12 m wide, 14 m high), the world above. **All ten monsters.** **Hardness:** 7 of 7. Everything the player has learned, one after the other. Then no fight, but an open hand.

**Use:** `02 Rooms/09 The way up`, the world above in `02 Rooms` (the view from the hatch, the view from the road, the map from above), `03 People/02 The director`, the cook's note from the top landing, the ending in `06 Story and texts`.

**Build and render:** the shaft, the whole yard of the cement works at sunrise (the same yard as in the opening, other light), and both endings as films with the real models, about 90 seconds each. The last picture of each ending is the most important render of the whole project.

## The way up, alone

Ten closed doors in a round wall. Ten empty sockets in the floor. Far above a round steel hatch with ten dark lamps and one thin line of daylight. The doors belong in pairs. Nobody says which monster belongs where. The marks on the doors show it.

1. **Haddad and Saeq.** Break the cracked plate. Change, and hit the dead plug before the plate springs back (4 seconds).
2. **Khatef and Motasalleq.** Run over two marks in 0.22 seconds. Then up the rough wall to the catch.
3. **Ghawwas and Modarra.** Dive to the ring at the bottom of the well. Come up and hold the shield at once, because the edge is burning now.
4. **Sada and Akkal.** The lamps go out. Call, see the thin lock, and melt it before the edges fade (4 seconds).
5. **Haffar and Bahet.** Dig under door nine. On the other side a camera is waiting: stand still for 3 seconds.

After each pair two lamps burn on the hatch. And after each pair **the director answers from his booth**: first he switches off the light, then he lets water in, then he closes the lower stairs, then he sends the guards. So the shaft gets harder from below while the player climbs higher. The lamps that burn stay on, always.

**The last guard.** On the last stairs stands the heavy guard. There is no room to go past him. He has a crumb of bread in his hand, the one from chapter 4. The boy reaches into his bag and holds out his last piece. A long silence. The heavy guard opens his helmet for the first time. He is an old man with a big moustache, and he is hungry. He steps aside.
(Who hits him instead can do that too. Then the boy finds the crumb in the open glove, and he does not say anything.)

**The last question.** The boy stands under the hatch. In the booth the director holds up his own watch.
> Director: "Open. Change me. That is an order."

It stays dark. He says it again. The professor takes his hand off the switch and turns the camera to the boy.
> Professor: "Director, take your hand off that switch."

The player has nothing to hit and nothing to pull. He can only hold Use: the boy opens his empty hand and holds it up. Two taps. First one lamp answers. Then all ten. The last stair slides out, and the hatch lifts.

## The ending, alone: "The extra place"

1. **Light.** After six chapters of darkness: a wide blue morning with an orange line above the hills. The boy closes his eyes. The player can walk now, very slowly.
2. **They come out.** The watch opens ten times. One after the other they stand on the sand, in their own size, next to each other. For the first time the player sees all ten together.
3. **The count.** From above: ten different tracks go out over the sand. The shoes of the boy make the eleventh. Behind them the guards help the director over the edge of the hatch. He looks small. Nobody holds him. Nobody needs him either.
4. **Breakfast.** The cook has put a long board on four blue drums. Ten plates and one more. The boy sits down for the first time in the whole game. The extra loaf is still warm. He lays half of it on Haddad's giant finger.
5. **His mother's van** stops at the gate. She gets out. She looks at the boy. She looks at ten monsters. She counts them quietly. Then she goes back and takes out more bread.
> Mum: "You're late." Boy: "There was a queue."
6. **The last picture.** Close: a tiny crumb falls on the watch. Two taps, from inside. All seats are empty now, but one small light is still on, in the middle. His place. He taps back twice. Black.

## The way up, with a friend

The same ten doors, but now both monsters of a pair are needed **at the same moment**.

1. **Haddad and Saeq.** One holds the plate down, the other one hits the plug. Within 2 seconds.
2. **Khatef and Motasalleq.** The catch opens only while Khatef runs in circles over the marks. He cannot keep it up longer than 6 seconds. The climber has to be there in that time.
3. **Ghawwas and Modarra.** One dives and holds the ring. The other one keeps the fire off the well, or the diver cannot come up.
4. **Sada and Akkal.** One calls, and only she sees the lock. She shows it with two taps. The other one spits at the mark.
5. **Haffar and Bahet.** The camera looks at the digging place. One stands still in front of it, so that it sees only wall. The other one digs behind his back. If the one in front scratches his nose, both are seen.

Between the pairs both have to **give** each other the right monsters. That is the real puzzle here: who has whom, and who needs whom next. At most 20 seconds for each change, or the water rises to their knees and the friend begins to sing out of fear.

**The hatch.** Ten lamps. The hatch opens a small gap. The first one climbs out and pulls the second one up. (The game now makes sure that five monsters are in each watch.) Then a hand in a black glove comes from the booth door and grabs **the watch of the second one**. The strap breaks. He falls back on the landing, the director hits the switch, and the hatch closes between the two friends.

**Outside,** one player stands alone in the most beautiful morning in the world. The gate is open. The road is empty. Nothing stops him, and the game says nothing. He can walk to the gate. There his watch shakes: two taps. If he walks on, the road simply leads him back to the hatch, and the line of light between the two is very thin.

**Inside,** the other player has no watch any more. He is only a boy. (Who is outside and who is inside depends on who climbed first. Write the lines so that they fit both.)
> Director: "Now change me."

Nothing happens.
> Director: "Five of you are in here. I caught you. I feed you. CHANGE ME."

He has nothing left except one finger. He kneels down and taps on the steel floor. Two taps. The same sound, on the same steel, as in the first minute of the game.

One light comes out of the stolen watch, past the face of the director, and stops in front of the one who tapped. Then the second. Then all five. They do not go back into a watch. They stand behind him, **in their own size**, as they are: five real monsters on one landing. The director takes a step back and sits down on the floor. Nobody touches him.

**Two hands.** The hatch has two plates for a hand, one inside and one outside. Both players have to hold Use at the same time. They cannot see each other. Two taps, then hold. It opens.
> Inside: "You came back." Outside: "You had the bread."

## The ending, with a friend: "Two taps"

1. **They come out:** ten monsters and two boys. Haddad picks up the empty watch with two fingers, very carefully, and puts it back on the arm it belongs to.
2. **The count.** From above: ten tracks, and two pairs of shoes that keep bumping into each other.
3. **Breakfast.** Twelve plates. All of them argue about the places. The two boys sit down on the same chair. Bahet is already sitting on it.
4. **The sandwich.** At the bottom of the bag, below everything, lies a small note from the mother: "I only made eleven. You two share. Mum." They look at each other. Nobody had eaten it. They break the last sandwich in half. One half is a little bigger. The boy gives it away. The friend sees it and gives it back. That goes on for a while.
5. **The van.** Mum counts: ten monsters, two boys.
> Mum: "I packed for ten." Friend: "We know." Boy: "We know."
6. **The last picture.** Two hands, two watches, side by side on the table. One small light in the middle of each. The left one taps twice. The right one taps twice. Black.

## What happens to everyone (both endings, short pictures during the credits)

| Who | Last picture |
|---|---|
| Haddad | Sits on the round steel hatch like on a chair. It is the first chair that fits him |
| Saeq | Touches the one dead lamp of the yard. Down in the town all lamps blink once |
| Khatef | Has already run round the whole yard. Three times. He is back before the dust is |
| Motasalleq | Hangs under the conveyor bridge with his eyes closed, on wonderfully rough rust |
| Ghawwas | The water tower wobbles. A wet hand waves out of the top |
| Modarra | Stands in the sun, so that the three workers can have breakfast in his shadow |
| Sada | Turns her ears to the hills. It is quiet. Not silent, just quiet. She smiles |
| Akkal | Eats the poster *Do not feed the subjects* |
| Haffar | Comes up through the sand in the middle of the table, with his soup bowl |
| Bahet | A group photo. There is a gap in it. Then the gap smiles |
| The heavy guard | Takes off his boots. They do not squeak any more |
| The night guard | Has a chair at a window. Outside is the sun |
| The professor | Sits alone at the edge with her notebook and draws a line through the first page. Sada sits down next to her |
| The director | Sits on the steps with a blanket. The cook puts a plate next to him. He does not say thank you. Then, very quietly, he does |

**After the credits (10 seconds).** The kitchen, the next evening. The cook washes the plates and counts: ten. The hatch in the wall opens a little, and an eleventh plate comes in. It is clean. There are two small dents in it, and none of the ten has teeth like that. Two taps. Black.

---

# Part 10. Extra: monster fight, one against one

Build this last, after both stories are finished. Two friends, one monster each, in rooms that already exist (power room, furnace hall, control centre).

- Three points win. After each point the two **swap monsters**, so nobody can complain.
- Nobody dies. Who loses a point is thrown out of the ring and lands on his seat.
- The room fights too: live water in the power room, fire beats in the furnace hall, cameras in the control centre.

| Monster | Strong | Weak |
|---|---|---|
| Haddad | One blow throws you far | Slow. He needs time before the blow |
| Saeq | Spark from 4 m, at home in live water | One blow is enough for him |
| Khatef | Nobody catches him | Cannot stop quickly, runs into walls |
| Motasalleq | Drops from the ceiling | Weak blow on the ground |
| Ghawwas | Throws a wave that pushes you back | Slow on dry ground |
| Modarra | Shield stops everything from the front | Open from behind |
| Sada | Her call makes the other one dizzy for 1 second | Very light, flies far |
| Akkal | Glues the floor | Only three spits, then he has to eat |
| Haffar | Disappears into the ground and comes up behind you | Blind for 1 second when he comes up |
| Bahet | Invisible while he stands still | Visible as soon as he moves |

Test every pair. No monster should win more than 6 out of 10 fights.

---

# Part 11. How two players work

- **How they meet:** the start screen has two buttons: **Play alone** and **Play with a friend**. The second one makes a link. The friend opens it and is there. No account and no download if that is possible.
- **Each player moves his own body** on his own computer or phone. The other one sees it a moment later. Smooth the movement, so that nothing jumps.
- **The one who made the link decides the room:** crates, locks, doors, levers, water, fire, guards, and which watch a monster is in. Everything that both must see goes through him, so there are never two different truths.
- **A monster is only in one watch at a time.** If both want him at the same moment, the one who made the link decides, and the other one gets a short sad beep.
- Plan for at most 15 positions a second and 20 events a second for each player, and small messages. Put all of the network into one file, so that the service can be changed.
- **The watch wheel** slows down time when you play alone. With a friend time goes on, so make the wheel small and quick there.
- **If the friend loses his connection:** his boy sits down and holds up a hand. The other one can wait, or continue alone from the start of this room with the alone puzzle.
- **Saving:** at each door, for both stories separately.
- **Who is far away** gets a small picture of his friend at the edge of the screen: where he is and what he is now. No walls of text.
- **Help between friends** is in the game itself: two taps, Give, Help up, high five. It must also work without speaking, for example on a phone in a bus.
- First try it in two windows on one computer. Then two computers. **Ask me before you put anything online.**

---

# Part 12. Words, sounds and small papers

All of these exist already in `06 Story and texts`. Use them word for word: `Dialogue.json` (all lines), `Collectibles.csv` (files and notes). Do not write them new. Add only what is missing for the friend.

## Where the finished lines belong

| Group in `Dialogue.json` | When it is spoken |
|---|---|
| Boy, First meeting | The first look at each prisoner, one line for each |
| Boy, A new light | A monster goes into the watch |
| Boy, Becoming Haddad / Becoming Saeq | After a change, at most every fourth time |
| Boy, Back to the boy | After changing back, at most every fourth time |
| Boy, Thrown to safety | After a mistake |
| Boy, Waiting | After 25 seconds without moving |
| Boy, Past a guard / Spotted | In the guard's hall, the acid store, the control centre |
| Boy, A hard door opens | At the end of each room |
| PA, Routine | Chapters 1 and 2 |
| PA, An odd sound | Chapters 3 and 4 |
| PA, Missing subjects | Chapter 5 |
| PA, Control lost | Chapter 6 |
| PA, Evacuation | The end |
| Guard, all groups | As their names say. "Torch out" is for Saeq's spark |
| Professor | One or two lines in each chapter, in the order of the list |

- Each prisoner has a **file** (ten papers), each chapter has **notes** of the cook, the technician and the night guard (ten papers), and there are five **hints**. They hang or lie where the player passes anyway. A paper can be read in 8 seconds. Who finds all of them gets one more picture in the credits: the cook, the technician and the night guard wave at the camera with three washed plates.
- For the eight new monsters the boy needs lines when he becomes them. Write three for each in the same dry, friendly way. Example, Bahet: "I can't see my hands. That's new. That's fine."

## New lines for the two friends

Use each line only once in a game, and never two at the same time.

| When | Boy | Friend |
|---|---|---|
| Start | "One lift. No buttons. Great." | "I lost a bet. I didn't lose my mind." |
| Give | "Catch. He's heavy." | "You could have said please. To him." |
| Two taps, no answer | "Hello? Friend? Tree?" | "I'm not scared. I'm counting." |
| Help up | "Up. Your floor time is over." | "I was resting on purpose." |
| High five, no answer | "I can wait." | "My hand is getting old." |
| One is thrown back | "That looked soft." | "Did you see it? Tell me you didn't see it." |
| Both are monsters | "Your turn to open the door." | "My hands ARE the door." |
| Long quiet | "Say something." | "Seventeen lamps. Four broken." |
| Before danger | "On three." | "On three or after three?" |
| After danger | "We should do that never again." | "Eight out of ten." |
| Before the last door | "Whatever is up there..." | "...you carry the bag." |

The night guard who writes the notes and drinks coffee in the kitchen is not one of the guards who chase the player. He is a friend.

## Sound and music

- The most important sound of the game is **two taps**. The same sound on steel, on glass, on the watch, on the bucket, on the last stair. Make it carefully, once.
- Every monster has one small sound of his own. When he is in the watch, one hears it very softly when it is quiet.
- Rooms: use the sound list in each `Room.json`.
- Music only at three moments: Ghawwas swims free, the hatch opens, breakfast. Everything else is room sound.
- Use only free sounds, or make them in the browser as the game already does. Write down where each one comes from.

---

# Part 13. Order of work, and how I check it

1. Unpack the package, send me the list, wait for **NEXT**.
2. Run the finished game, play the four finished places, tell me what you saw. Wait for **NEXT**.
3. Two players in the chain room, in two windows. This comes first, because everything else depends on it.
4. Chapter 1, both stories. Then chapter 2, 3, 4, 5, 6, one after the other. In each chapter build the new monsters first and let me play with them in the empty test room (Part 14), then the rooms.
5. The end, both endings, the credits.
6. Opening films, title pictures, start screen, app icon, posters.
7. The monster fight.
8. One full test of both stories from the first second to the last: first on phones, then phone with laptop, then on laptops.

**After each chapter send me exactly this:**

- The renders from Part 2: your concept picture and your Blender render side by side.
- A short film of the chapter alone, and one with two players side by side.
- A test link for my phone, and ten short things to try on it.
- What works, what does not work yet, what you had to change and why.
- The numbers: megabytes, triangles, pictures a second, on which device.
- The files: the `.blend` files, the packed models, and the code.

**Before you call a chapter finished, check:**

- **Is it really good on a phone, with two thumbs, held sideways, without sound?** This question comes first.
- Can one play it from start to end in both stories, three times in a row?
- What happens if the player does everything in the wrong order? Can he ever get stuck?
- What happens if one of the two friends stands still, runs away, or closes the window?
- Is each thing the player needs visible from where he needs it?
- Does each new monster feel different from all others, does he move like a real animal with real weight, and is his power fun even without a puzzle?
- Is there a moment in this chapter that makes people laugh, and one where two people need each other?
- Is it harder than the chapter before, and still fair?

If you have to choose between "more" and "better", choose better. If a room is boring, tell me and suggest one change. But the story, the ten monsters, the two endings and the two taps stay as they are.

---

# Part 14. The monster book: skin, bones, movement, power

This part is the heart of the game. People will remember the monsters, not the doors. Each one must look alive, move like a real animal with real weight, and feel **completely different** to play. Take your time here. A monster is finished when somebody runs around with him for five minutes, without any task, just because it is fun.

## Rules for all ten

**Skin and details**
- Every scar, spot and fold from the picture must be on the model, in the same place. They tell his story. Compare picture and render from the same camera.
- Eyes decide if he is alive: wet shine, a separate eyeball, lids that close, pupils that get smaller in light. He blinks every 3 to 6 seconds, never regularly. He looks at things before he goes there.
- Skin is not one colour: thinner and redder at ears, hands and nose, darker in folds, shiny where it is wet, dusty at the feet. Bake pores and wrinkles into the normal picture.
- The cloth around the hips moves a little later than the body.

**Bones**
- Same bone names as the finished bodies in the repo (they have 65 joints with all fingers), so the code can use them. Add only the extra bones named below, at most 14 for each monster.
- Shoulder blades, collar bones and spine (at least three bones) must move, or the arms look glued on. Add twist bones in the forearm and the upper arm, so that the skin does not wring like a towel.
- At most 4 bones for each point of skin. Test 20 extreme poses for each monster: arms up, deep squat, twist, fist, wide jaw, everything his power needs. Knees, elbows, armpits and hips must keep their volume. Show me these poses as one render sheet.
- Muscles and belly may bulge: use a few correction shapes for the most important pose, not for everything.

**Movement**
- Study films of the real animal named below before you animate. Use free recordings of people as the base for walking, then change timing, weight and posture until nobody sees a human in a costume.
- Weight is timing. Heavy bodies start late, stop late, and the ground answers. Light bodies start at once and touch the ground only for a moment.
- Every movement has a preparation, the movement itself, and a settling after it. Hips first, then chest, then shoulders, then arms, then hands. Never all at the same time.
- Feet do not slide (under 1 cm), do not sink (under 1 cm), and find the step, the edge and the slope. Use the foot code that is already in the game.
- Three different ways of standing for each one, so that he never looks like a machine when he waits.
- **Hands are never dead.** Fingers move a little in every clip.
- Clips each monster needs: three times standing, walk, run, start, stop, turn on the spot, turn while running, jump, land softly, land hard, use a lever, his power (all stages), a blow, being hit, being tired, eating bread, being afraid in the cage, being freed, going into the watch, coming out of it, and one funny movement that only he has.
- Mix clips softly (0.15 to 0.25 seconds). When the player presses a button, the body must answer **within 0.1 seconds**, at least with the shoulders and the head. A beautiful movement that comes too late feels bad.

**The power**

Every power has the same four stages, so that it feels strong and clear:
1. **Get ready** (0.1 to 0.4 seconds): the body pulls itself together, a sound rises, the light on his skin changes.
2. **The moment:** one short, strong picture. The game may stand still for 0.05 seconds. The camera moves a little, the phone shakes.
3. **The world answers:** dust, sparks, waves, cracks, swinging lamps, a guard who turns round. Something in the room must change every time, even when the player hits nothing important.
4. **Afterwards:** he breathes, shakes his hand, looks at what he has done.

- Each power is **useful in a puzzle, useful against a guard, and useful for nothing but fun.**
- Each power is easy on the first try and has one trick that good players find out. The trick is never explained.
- Each monster has a clear weakness, so that the player wants to change to another one.
- Changing in the middle of a movement keeps the speed: Khatef runs, changes, and Haddad arrives like a train. This must work with all pairs.

**Coming out of the watch** takes 0.8 seconds, and each one does it his own way. The first time with every monster gets 3 seconds and a small camera ride: the player looks at his new hands, moves the fingers, and the boy says a line.

## 1. Haddad, the wall breaker (finished, make him richer)

- **Real animals:** old elephant, gorilla. **Details:** cracked grey-brown hide, small tired amber eyes, one curved horn and one broken short, marks of the cuffs on wrists and ankles.
- **Extra bones:** jaw, belly, two for the heavy cloth.
- **Movement:** slow start, big swing of the shoulders, knuckles almost touch the floor. Dust falls from the ceiling when he runs. He walks around small things and pulls his elbows in at doors.
- **Power, the blow (is in the game):** 1.9 seconds long, lands after 0.72 seconds, 1.76 m in front of him. Walls break into real pieces that fly away from the fist. New: he can **push, lift and hold**. While he holds a door, his arms shake more and more, and one sees veins and hears his breath.
- **Trick:** hit at the end of a run, and the blow goes through two walls.
- **Weakness:** does not fit through small doors, everybody hears him.
- **Only he:** when he has broken something small by accident, he tries to put it together again.

## 2. Saeq, the electric one (finished, make him richer)

- **Real animals:** sea snake, electric eel, a tired cat. **Details:** smooth dark skin with blue lines under it, which are brighter towards the hands before a spark.
- **Extra bones:** jaw, throat, two for the ridge on the head.
- **Movement:** almost without a sound, long low steps, 5 m/s. His fingers feel for current. He leans towards lamps like a cat towards a stove.
- **Power, the spark:** up to 4 m, jumps to the nearest electric thing. The line of light looks different each time and really lights up the walls. Lamps nearby flicker. New: hold Hit for 1 second, and the spark jumps on to a second and a third thing.
- **Trick:** in wet places the spark runs over the water and reaches everything that stands in it.
- **Weakness:** one blow is enough for him. After three big sparks his lines are pale for 4 seconds.
- **Only he:** when he laughs, all lamps in the room laugh with him.

## 3. Khatef, the runner

- **Real animals:** greyhound, cheetah. **Details:** very short copper-red fur, dark stripes on thighs and forearms, ribs and long muscles under the skin, yellow-green eyes, ears folded back, old scars of straps at both ankles, bare grey soles.
- **Extra bones:** two for each ear, one for the ribcage (breath), one for each long tendon at the heel.
- **Movement:** he can never stand quite still: weight from foot to foot, ears turn. In the run he leans forward, the spine bends and stretches like a bow, and for a moment both feet are in the air. In a curve he leans up to 35 degrees. When he stops, he slides 1.5 m, low, with one hand on the floor.
- **Power, the dash:** from 0 to 9 m/s in 0.4 seconds. The camera drops back and lower, the picture gets a little wider, lamps become lines, wind in the ears, dust behind him. Papers, chains and cloth fly up where he passes. He runs over water and over live floor for 1 second before he sinks in.
- **Trick:** press Jump at the end of a slide, and he keeps his speed round the corner. Good players never stop.
- **Weakness:** cannot stop quickly. Runs into walls, sits down, looks around to see who saw it. No strength.
- **Only he:** when the player does nothing, he runs one round through the room and is back in the same place, a little out of breath.

## 4. Motasalleq, the climber

- **Real animals:** gecko, tree frog, orangutan. **Details:** fine grains on the skin, moss green with uneven pale yellow bands, cream belly, golden eyes with upright pupils, burn scar on the left shoulder, ten round pads that really press flat.
- **Extra bones:** one for each of the ten finger pads, one for the throat, one for the lower back.
- **Movement:** on the ground a bit awkward, on tiptoe. On the wall he is at home: always three limbs hold while one moves. The hand searches, the pad touches with the edge, rolls flat, and sticks with a soft sound. It comes off from the fingertips. The belly stays close to the wall, the spine moves like an S. His head turns up to 150 degrees.
- **Power, walls and ceilings:** 2.2 m/s on rough surfaces, on the ceiling too. The change from floor to wall to ceiling goes without a stop, and the camera turns softly with him, never upside down. On smooth paint the pads squeak and slip slowly, so there is time to save oneself. New: he can jump from wall to wall (4 m) and hang by one hand.
- **Trick:** let go of the ceiling exactly above a guard. The landing counts as a blow from behind.
- **Weakness:** weak on the ground. Water makes his hands slip.
- **Only he:** answers all questions hanging upside down. When he gets bread, he sticks it to the wall and eats it later.

## 5. Ghawwas, the diver

- **Real animals:** seal, sea lion, manta ray. **Details:** wet deep teal skin, cream belly, pale spots along the sides, three gill slits on each side of the neck with dark red inside, big dark eyes with a silver ring, low fins at forearms and calves, small webs between the fingers.
- **Extra bones:** three for the gills, one for each of the four fins, one for the throat.
- **Movement:** on land heavy, slow, with hanging shoulders, and every step makes a wet sound. In the water a different being: arms at the body, a wave goes from the chest to the feet, he turns around himself, glides 3 m after each stroke. The fins open only in water. The gills open and close when he breathes. In the deep his eyes get bigger.
- **Power, the water:** 5 m/s, dives without needing air, turns in every direction. He leaves a trail of bubbles, light moves over his back. New: a **wave**. He gathers the water with both arms and pushes it: it puts out fire, moves boxes, and throws guards over. On land he can do it once after each swim, with the water that is still on him.
- **Trick:** swim fast upwards, and he shoots 2 m out of the water onto the walkway.
- **Weakness:** slow on dry ground. In the furnace hall his skin gets dry and he has to stop to breathe.
- **Only he:** draws small fish on every wet glass wall.

## 6. Modarra, the shield

- **Real animals:** pangolin, rhinoceros. **Details:** bronze-brown plates of bone in rows like roof tiles, black burned edges, dark grey soft skin at chest, belly, face and inner elbows, brown calm eyes under one big plate on the head, old healed burns.
- **Extra bones:** eight for groups of plates: shoulders, upper back, lower back, forearms, thighs. They slide over each other when he bends, and stand up when he takes cover.
- **Movement:** the heaviest walk in the game after Haddad, but calmer: wide, flat steps, no swing. One hears the plates like old wood. When somebody small stands next to him, he turns so that he is between him and the danger. By himself, without a button.
- **Power, the shield:** hold Use: he crosses his forearms, drops the head, and all plates close from the shoulders down, one row after the other, in 0.3 seconds. Fire flows around him, and one sees the cool shadow behind his back. He can walk with it (1.2 m/s). Each hit makes the edges of the plates glow. New: when they glow bright, let go, and he **gives everything back** in one push that opens doors and knocks over guards.
- **Trick:** close the shield in the last moment (0.2 seconds) before a blow, and the attacker is thrown back.
- **Weakness:** open from behind. Cannot jump, only climb.
- **Only he:** holds his hand over the boy's head when it drips from the ceiling.

## 7. Sada, the listener

- **Real animals:** bat, fennec fox, barn owl. **Details:** short velvet fur, black with a touch of violet, no eyes at all, only smooth fur, big ribbed ears with grey-pink skin where light shines through and one sees fine veins, small folded nose, pale scar across the chest.
- **Extra bones:** three for each ear, two for the nose, one for the throat.
- **Movement:** light, on the balls of her feet, without a sound. Her ears never rest: each one turns by itself, and always towards the loudest thing in the room. The head follows later. She touches walls with the back of her hand. A loud noise makes her whole body smaller, and she covers her ears.
- **Power, the call:** she opens her mouth, the ears go forward, and a ring of sound runs through the room. Everything it touches becomes a thin pale line, first near, then far, for 4 seconds. Moving things leave a trail. Behind thin walls one sees people as soft shapes, and one hears hearts beating. New: hold Hit for a **narrow, loud call**: it cracks glass, makes lamps jump out, and makes a guard dizzy.
- **Trick:** listen without calling. Who stands still for 2 seconds sees every sound in the room as a small ring, without giving herself away.
- **Weakness:** loudspeakers, alarms and steam blind her. Very light.
- **Only she:** hears the boy's stomach before he does and hands him the bread.

## 8. Akkal, the eater

- **Real animals:** fire salamander, bullfrog. **Details:** wet black skin with big yellow spots, soft folds, a mouth from one side of the face to the other, small friendly orange eyes, a throat pouch, short thick fingers, drops that really run down.
- **Extra bones:** three for the jaw and lips, two for the throat pouch, two for the belly, four for the tongue.
- **Movement:** he waddles, the belly swings half a step later, his feet make sucking sounds. He is quicker than one thinks when there is food. He tastes the air with his tongue. When he is happy, the whole body wobbles from bottom to top.
- **Power, the spit:** the throat fills up like a balloon (0.4 seconds), the cheeks bulge, and the drop flies in a curve, up to 5 m, with a small line on the floor that shows where it lands. Thin steel glows, bubbles, runs down and leaves a hole one can look through and walk through. On the floor it is glue for 6 seconds. It costs food: one piece of bread is two shots. New: he can **swallow** something (a key, a battery, a small box) and spit it out somewhere else, wet but fine.
- **Trick:** glue on the wall, and other monsters and boxes stick to it for a moment.
- **Weakness:** without food only a sad burp. Slow uphill.
- **Only he:** has an opinion about everything he eats. Twelve different faces.

## 9. Haffar, the digger

- **Real animals:** mole, naked mole rat, badger. **Details:** thick wrinkled pink-grey skin, dry brown earth on arms, knees and feet, scratches on the shoulders, tiny dark eyes, a broad hard nose, two short front teeth, claws like small shovels with worn edges.
- **Extra bones:** one for each of the ten claws, two for the nose, two for the big neck folds.
- **Movement:** almost no neck, so he turns his whole upper body. Walks on the outer edges of his feet, with the hands half closed, because of the claws. The nose always works. He grumbles in time with his steps. When he digs, he is suddenly elegant: right, left, right, shoulders like a machine, and the earth flies backwards between his legs.
- **Power, digging:** through soft ground and soft walls, 2 m/s. From outside one sees a hill of earth that runs through the room. Inside, the camera goes with him into a small warm tunnel, where roots, old bones and lost spoons stick in the wall. He smells good ways as a warm shine. New: he shoots up **under** something and throws it over: a guard, a box, a friend.
- **Trick:** dig in a circle under a heavy thing, and the floor gives way.
- **Weakness:** bad eyes: far away everything is blurred for the player. Concrete is a wall. After coming up he needs a second.
- **Only he:** comes up in the wrong place, looks around, says something very short, and goes down again.

## 10. Bahet, the one who disappears

- **Real animals:** chameleon, octopus, heron. **Details:** very thin, chalk-white skin with a faint pattern like marble, two big round pale eyes with fine rings of wrinkles that move separately, a low soft crest, on the left shoulder and the right forearm already a piece of wall copied on the skin.
- **Extra bones:** one for each eye, four for the crest, two for the long neck.
- **Movement:** slow and exact like a heron. A foot comes up, stops in the air, and is put down without a sound. The long fingers feel first. When he is afraid, he makes himself flat. His two eyes look in two directions, and both at once at bread.
- **Power, vanishing:** as soon as he stands still, the picture of the wall runs over his skin from the feet to the head in 0.6 seconds, in small patches like an octopus. Eyes go last. When somebody walks past, one sees only a thin shimmer. Moving slowly (stick lightly) keeps half of it. New: he can touch **one** thing or friend and make him vanish too, as long as both stand still.
- **Trick:** stand in front of a poster or a screen, and he copies it. The guards salute the director, who is not there.
- **Weakness:** cannot fight. Wet or dusty, one sees his outline.
- **Only he:** when he is embarrassed, he takes on the pattern of the floor.

## Two together: powers that belong together

For the friend story, and for good players alone who change quickly. Each pair has one common move. Let the players find them, without any text.

| Pair | What happens |
|---|---|
| Haddad and Khatef | Haddad throws Khatef. He is already running when he lands |
| Haddad and Motasalleq | Haddad lifts him up to places where the wall is not rough |
| Saeq and Ghawwas | The wave carries the spark through the whole room |
| Modarra and Saeq | The shield is charged. Whoever touches it sits down |
| Ghawwas and Modarra | Water on hot plates: a cloud of steam to hide in |
| Sada and Bahet | He is invisible, she tells him who is behind the wall |
| Akkal and Motasalleq | Glue on smooth paint makes it climbable |
| Haffar and Bahet | Come up, stand still, be gone |
| Haffar and Haddad | One digs under the wall, one hits it. It falls in one piece |
| Akkal and Haddad | Haddad throws the bread. From very far |

## The people

The boy, the friend, the professor, the director and the guards need the same care: faces with 12 to 15 expressions (joy, fear, doubt, anger, "I did not do that", chewing), eyes that follow, breathing that fits to running. The two boys move differently: the boy leads with his chest and looks back seldom, the friend leads with his head and looks back often. When they stand next to each other for a while, they push each other a little.

## Order and proof for every monster

1. Build him from the picture. Render sheet beside the picture.
2. Bones, and the sheet with 20 extreme poses.
3. Standing, walking, running. A film of 10 seconds from the front and the side.
4. His power, all four stages. A film at normal speed and one four times slower.
5. Into the game, in an empty grey room with a wall, a box, a step, water and a guard. I play with him on my phone.
6. Only when he is fun **there**, he goes into his chapter.

Measure and write down for each monster: feet sliding in centimetres, answer to a button in seconds, triangles, number of bones, megabytes, and pictures a second on a phone. The limits from Part 2 stay: 15,000 triangles, small pictures. Realism comes from good shapes, good baked wrinkles, good light and good movement, not from more triangles.

**Now start with step 1 of Part 13.**
