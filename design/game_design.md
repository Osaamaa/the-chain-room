# تصميم اللعبة (مسودة 1، لسه محتاجة موافقة أسامة)

لعبة ويب واقعية، three.js، لابتوب وموبايل. لاعب واحد، والكاميرا ورا البطل.

## اللغة

كل كلام اللعبة إنجليزي (قرار أسامة 2026-12-24): الأزرار والرسايل والأسماء. الأسماء بالإنجليزي مؤقتًا: Hero وHaddad وThe Chain Room.

## القصة (فكرة أسامة، 2026-12-24)

وحوش جاية من الفضا، ناس أشرار حبسوها وبيعملوا عليها تجارب. البطل بيدخل يحررها، وكل وحش يتحرر يدخل ساعته، فيقدر يتحوّل له. كل أوضة فيها وحش محبوس.

## لغز أوضة السلاسل (أسامة وافق على الخمس خطوات، 2026-12-24، واتبنى)

1. الهداد مربوط بأربع سلاسل، بيزمجر ويشدهم أول ما يشوفك.
2. المفتاح في صندوق من الصناديق اللي وراه (عشوائي، ومش أول صندوق يتكسر). المشي جنب الحيطة أمان، ولو قرّبت بيزقّك من غير ما تموت.
3. تفكّ تلات أقفال من على الحيطة بزرار Use، وهو بيهدى مع كل قفل.
4. القفل الرابع مصدّي: المفتاح بيتكسر فيه، والهداد بيقطع السلسلة بنفسه.
5. بييجي يقف قدامك، وUse بتدخّله الساعة. من هنا بس زرار Change يشتغل.

## البطل (وصف أسامة: مضحك وشجاع، قريب من روح Ben 10 بلبس أسود واسم تاني)

- الاسم المقترح: Zizo. الساعة: Orbit. الاتنين لسه من غير موافقة.
- جاكيت أسود بخطوط برتقالي، تيشيرت أبيض، بنطلون كارجو رمادي غامق، كوتشي أسود في أبيض.
- ساعة كبيرة على إيده الشمال بقرص مدوّر منوّر برتقالي، وحواليه 10 نقط. نقطة بتنوّر مع كل وحش يتحرر (اقتراحي).
- مش بننسخ: الرمز، ورقم 10، والأسود في أخضر، وشكل الساعة الأصلي.

## الأفعال (4 بس، عشان الموبايل)

| الفعل | لابتوب | موبايل |
|---|---|---|
| Hit | كليك شمال | زرار كبير |
| Use | E | زرار |
| Transform | Q | زرار Change |
| Jump (طلب أسامة، 2026-12-25) | Space | زرار Jump |

## المرحلة الأولى: 3 أوض

المقاسات تخمين مبدئي، وبتتأكد في الصناديق الرمادية قبل أي تفاصيل.

| الأوضة | المقاس (عرض × طول × ارتفاع) | فيها إيه | بتعلّم اللاعب إيه |
|---|---|---|---|
| 1. المخزن | 6 × 8 × 3 متر | صناديق خشب، برميل، لمبة واحدة، باب حديد | يمشي، ويكسر صندوق، وياخد المفتاح |
| 2. ممر المواسير | 3 × 12 × 3 متر | مواسير، بخار، لمبة بترعش، حارس واحد | يضرب ويهرب من الضرب |
| 3. قاعة السلاسل | 11 × 15 × 5 متر (اتقاست من الصورة، والطول اختياري) | 4 سلاسل تقيلة، منصة حديد، حيطة مشققة | يحارب الهدّاد، ويتحوّل له، ويكسر الحيطة ويخرج |

### بعد قاعة السلاسل (2026-12-25)

القصة دلوقتي بتبدأ من قاعة السلاسل: البطل يحرّر الهدّاد، والهدّاد يكسر الحيطة، وبعدها:

| المكان | الحالة | فيه إيه |
|---|---|---|
| ممر المعمل | مبني بالصناديق الرمادية، مستني رأي أسامة | بخار، محبس، باب صغير، دراع، بوابة صلب، باب أخير |
| أوضة الكهربا | مبنية بالصناديق الرمادية واللغز شغّال كله (2026-12-25)، بمجسم بسيط مكان الصاعق، مستنية رأي أسامة | الوحش التاني (الصاعق) محبوس فيها، والمعمل كله شغّال على كهربته: اللمبات والبوابات والإنذار. لما يتحرر النور يقطع |
| السلم والفتحة اللي فوق | مقفولة دلوقتي | الطلعة للعالم المفتوح، بعدين |

**الحراس (فكرة أسامة، لسه ما اتقررتش):** ناس المعمل اللي حابسين الوحوش. الاقتراح إنهم يظهروا بعد أوضة الكهربا، والبطل يستخبى منهم أو يواجههم بالهدّاد. محتاجين شكل وحركات وطريقة يشوفوا بيها اللاعب ويطاردوه، ونتفق الأول بيعملوا إيه لما يمسكوه.

## أوضة الكهربا والصاعق (الفكرة اتوافق عليها 2026-12-25، والتفاصيل اقتراح)

المخطط: `renders/power_room/plan.svg` (من `scripts/66_draw_power_room.mjs`). الأرقام في `parts/power_room.parts.json`. التجربة: http://localhost:8123/game/?power الأوضة 14 × 12 × 6 متر، ورا الباب الأزرق في آخر الممر. كل المقاسات والأوقات تخمين لحد ما أسامة يلعبها رمادي.

**الحكاية:** الصاعق محبوس في كبسولة إزاز في النص. تلات كابلات بتسحب كهربته لتلات مولّدات، وهي اللي مشغّلة المعمل كله. هو مش بيهاجم زي الهدّاد: تعبان وبيضعف، والخطر من الكهربا نفسها.

**اللغز:**

1. **الأرض:** المية اللي على الأرض بتتكهرب: حوالي 3 ثواني أمان، وبعدها ومضة وصوت تحذير، وبعدها ثانية كهربا. اللي يتمسك فيها بيترمي لورا، ومحدش بيموت. السجاد العازل أمان دايمًا.
2. **التلات مولّدات، بأي ترتيب:** (1) عليه غطا صلب، الهدّاد بس يكسره. (2) دراعه في ممر عرضه متر، الولد بس يدخله. (3) دراعه فوق منصة 1.4 متر، والولد ينط على صندوق معدن وبعدها عليها. مع كل واحد يقف: تلت المية يبقى أمان، وتلت النور يطفي.
3. **الضلمة:** المولّد التالت يقف، فالمعمل كله يضلم ومايفضلش غير نور طوارئ أحمر وخطوط الصاعق. الكبسولة كانت بتفتح بالكهربا، فالهدّاد يكسر إزازها.
4. **الإنقاذ:** الصاعق يقع ونوره بيموت. الولد يقرّب الساعة منه بزرار Use وتديله شحنة، فخطوطه تنوّر واحد ورا التاني ويقف. يبص للولد ويدخل الساعة، والنقطة التانية تنوّر.
5. **أول استخدام:** باب الخروج كهربته مقطوعة. اللاعب يتحوّل للصاعق ويضرب الفيشة فالباب يفتح. بعده صوت خطوات وكشافات: الحراس جايين. To be continued.

**الصاعق في اللعب:**

| | الولد | الهدّاد | الصاعق |
|---|---|---|---|
| الطول | 1.65 متر | 2.4 متر | 1.9 متر |
| السرعة | 3.6 م/ث | 1.8 م/ث | 5 م/ث |
| زرار Hit | لكمة | ضربة تكسر | شرارة لحد 4 متر على أقرب حاجة كهربا |
| يقدر على | الأماكن الضيقة والنط | البخار والحيطان | الأبواب والماكينات والمية المكهربة |
| ما يقدرش على | الحاجات التقيلة | الأبواب الصغيرة | يكسر حاجة |

**اختيار الوحش:** زرار Transform يحوّل للوحش المختار. 1 و2 على الكيبورد يختاروا، وعلى الموبايل زرار صغير فوق Jump مكتوب عليه اسم الوحش المختار ويتبدّل باللمس. اسم الصاعق في اللعبة دلوقتي Saeq، اسم مؤقت.

**الحجم:** أول تحميل وصل 9.8 ميجا والحد 10، فالأوضة والصاعق ينزلوا واللاعب في الممر. الصاعق 15,000 مثلث بالكتير. نور خطوطه من الكود، فيقدر يزيد ويضعف.

**ترتيب الشغل:**

1. صورة شكل الصاعق من ChatGPT (نص 6)، وأسامة يوافق عليها، وبعدها وقفة البناء (نص 7).
2. الأوضة صناديق رمادية، واللغز شغّال فيها بمجسم بسيط مكان الصاعق (اتبنت 2026-12-25). أسامة يلعبها.
3. مجسم الصاعق: المولّد، تنضيف، عضم، حركات (واقف، تعبان، بيمشي، بيجري، شرارة).
4. صورة شكل الأوضة من ChatGPT على صورة من جوه اللعبة، وبعدها الشكل النهائي.
5. الحراس.

## الوحوش العشرة

كل وحش قوته بتفتح نوع أوض مختلف. هنعمل الأول بس دلوقتي.

| # | الاسم | القوة | الشكل |
|---|---|---|---|
| 1 | الهدّاد | يكسر الحيطان والسلاسل | ضخم ومحني، جلد رمادي مشقق زي الفيل، دراعات تقيلة، قرن مكسور |
| 2 | الصاعق | يشغّل الكهربا | جلد أملس غامق زي تعبان البحر، خطوط منوّرة تحت الجلد |
| 3 | الخاطف | سرعة | نحيف وطويل، رجلين زي كلب السباق |
| 4 | المتسلق | يمشي على الحيطان والسقف | صوابع طويلة، جلد زي البرص |
| 5 | الغوّاص | يعوم في الأوض الغرقانة | خياشيم، وإيدين فيها غشا |
| 6 | المدرّع | يصد النار والرصاص | قشور عضم متراكبة زي آكل النمل الحرشفي |
| 7 | الصدى | يشوف في الضلمة بالصوت | من غير عينين، وودان كبيرة زي الخفاش |
| 8 | الأكّال | يدوّب الأقفال | بق واسع، وجلد مبلول منقّط |
| 9 | الحفّار | يفتح أنفاق | مخالب عريضة، ورقبة قصيرة زي الخلد |
| 10 | الباهت | يستخبى من الحراس | جلد بيغيّر لونه زي الحرباية |

## طريقة عمل كل حاجة

| الحاجة | الصورة من ChatGPT | البناء |
|---|---|---|
| الأوضة | صورة واحدة للشكل النهائي، بمنظور عادي | سكريبت Blender: صناديق رمادية، وبعدها المجسمات، وبعدها الخامات والإضاءة |
| الأدوات (باب، سلسلة، منصة) | صور مسطحة من قدام ومن الجنب | سكريبت Blender من parts.json، زي الصندوق |
| البطل | صورة شكل، وبعدها ورقة قدام وجنب وضهر | MPFB في Blender (لسه ما اتجربش) |
| الوحوش | صورة شكل، وبعدها صورة واحدة بوقفة البناء | شيل الخلفية عندنا (`scripts/30_cut_background.py`)، وبعدها TRELLIS.2، وبعده تنضيف وعضم وحركات في Blender (المولّد اتجرّب على الهدّاد ونفع) |

## نصوص الصور

### 1. قاعة السلاسل (ابعتها الأول)

```
Realistic concept art for a third-person video game, photorealistic materials, landscape 16:9.
A room in an abandoned secret underground laboratory, 10 m wide, 12 m long, 5 m high, seen from one end at eye level.
Cracked grey concrete walls, damaged concrete floor with a few shallow puddles.
In the centre, a low round rusted steel platform. Four heavy rusted chains hang loose from big wall rings around it.
The back wall has one large cracked section that looks breakable.
Left wall: rusted industrial pipes. Right corner: two wooden crates with a diagonal board and one old red metal barrel.
Light: one caged industrial wall lamp, warm, on the left. The rest is dark, with weak cold blue light from a ceiling grate.
No people, no creatures, no text, no logos.
```

### 2. الهدّاد (ابعته الأول)

```
Realistic creature concept for a video game, an original design that does not resemble any existing cartoon, film or game character.
A huge hunched humanoid creature, 2.4 m tall, two arms and two legs. Very heavy forearms and wide hands with thick blunt fingers.
Skin: cracked grey-brown hide like an old elephant, with scars. Small tired amber eyes, wide jaw, one horn broken short.
Worn dark leather waist wrap. No armour, no weapon, no chains, nothing in the hands.
Full body from head to feet, standing, three-quarter front view.
Plain light grey background, soft even light. No text, no logos.
```

### 3. الهدّاد: وقفة البناء (بعد ما الشكل اتوافق عليه، في نفس المحادثة)

الشكل المعتمد: `references/haddad/concept_v2.png`. المولّد المجاني (TRELLIS.2) بياخد صورة واحدة بس، فمش محتاجين ورقة قدام وجنب وضهر.

```
Keep exactly the same creature: same face, skin, scars, horns, belly and heavy rounded back. Change only the pose, so it can be turned into a 3D model.
Same three-quarter front view. Both arms straight and raised away from the body at 45 degrees, clear empty space between each arm and the body.
Hands open and empty, palms facing down, fingers slightly spread and not touching anything.
Legs apart with clear space between them, knees almost straight, both feet flat on the ground.
Head raised a little, so the chin does not touch the chest. Mouth closed.
The leather wrap stays close to the body and ends at mid-thigh, nothing hanging between the legs.
Full body, nothing cropped. Plain light grey background, soft even light, no shadows. No text.
```

### 4. البطل (نسخة 3، 2026-12-24)

الصور وصلت من أسامة (2026-12-24): الشكل `references/hero/concept.webp`، ووقفة البناء `references/hero/pose_three_quarter.webp`، والمقصوصة للمولّد `references/hero/pose_three_quarter_cut.png`.

الشكل:

```
Realistic character concept for a video game. An original character: do not copy any existing cartoon, film or game character, and no logos, numbers, symbols or text anywhere.

A 15-year-old boy, slim and athletic, natural teenage proportions. He is the funny, brave hero of the game: a big cheeky grin, one eyebrow up, bright brown eyes full of mischief, chin slightly raised, like he just made a joke in the middle of danger. Short messy brown hair, light brown skin.

Clothes: a black casual zip jacket, open, with thin orange lines along the sleeves, sleeves pushed up. Plain white T-shirt underneath. Dark grey cargo trousers with big side pockets. Black and white trainers. Simple, sporty, easy to recognise from far away.

On his left wrist: a big, chunky alien watch, clearly too advanced to be from Earth. Wide black and dark silver band that covers the whole wrist. A large round raised dial that glows bright orange from inside. Around the dial, a ring of ten small round lights, one lit and nine dark. It must be the first thing you notice, and it must look like it can transform him.

Look: realistic, like a modern open-world game, real skin and real cloth folds. Not a cartoon, not anime.
Full body from head to shoes, standing in a relaxed confident pose, left arm bent so the watch faces the camera, three-quarter front view.
Plain light grey background, soft even light. No text, no logos.
```

وقفة البناء (في نفس المحادثة، بعد ما الشكل يتوافق عليه):

```
Same boy, same face, same clothes and same watch. Change only the pose.
Three-quarter front view, standing straight, calm face, mouth closed.
Both arms straight and 45 degrees away from the body, legs slightly apart, hands open and empty, fingers slightly spread and not touching anything.
Jacket zipped up and close to the body, nothing hanging loose.
Full body, nothing cropped. Plain light grey background, soft even light, no shadows. No text.
```

### 5. ممر المعمل (2026-12-25)

الممر اتبنى بالصناديق الرمادية الأول، وأسامة لعبه وعجبه. الصور من جوه اللعبة في `references/lab_corridor/`، وأماكن الكاميرا في `cameras.json` عشان نقارن بيها بعدين.

ممر المعمل: الصورة الأولى (في محادثة جديدة، مع `references/lab_corridor/corridor_1.png` و`references/chain_room/look.png`):

```
I'm attaching two pictures.
Picture 1 is a plain grey view of a corridor in my video game. Its shapes and places are final.
Picture 2 is the finished look of the room next to it.

Paint the corridor of picture 1 as a finished game environment, with the same mood and realism as picture 2. It is the same secret underground laboratory, but this part is newer, colder and more clinical.

Keep from picture 1, exactly: the camera, the perspective, and the place and size of everything: walls, ceiling, the small doorway and the window on the left, the big closed gate at the end, the pipe with five nozzles and the red wheel on the right, the striped line on the floor, the sign on the left wall. The thin grid lines are only for measuring, leave them out. Do not add doors, windows, stairs or anything that changes the shape of the corridor.

Materials:
- Walls: dirty white tiles up to shoulder height, some cracked or missing, worn painted concrete above them, water stains and rust runs.
- Floor: worn grey industrial floor with scratches, drag marks and a few shallow puddles.
- Ceiling: bare concrete, thin cable trays, long fluorescent lamps in metal cages.
- End: a heavy steel security gate, dark red paint chipped down to bare metal, thick horizontal ribs, rivets.
- Right: an old rusted steam pipe with flanges and bolts. Its near end bends into the wall. Five short black nozzles with thin wisps of steam, and a big red valve wheel on a dark steel plate.
- Left: a steel door frame around the small doorway, and thick safety glass in a steel frame.
- Sign on the left wall: green metal, white letters, exactly this text: POWER ROOM →

Light: cold white light from the ceiling lamps, dark corners, one weak red warning light near the camera.
Realistic, like a modern video game. No people, no creatures, no other text, no logos. Landscape 16:9.
```

ممر المعمل: الصورة التانية (في نفس المحادثة، مع `references/lab_corridor/corridor_2.png`):

```
Same corridor, same materials, same light and same realism as the picture you just made. This is its next part, behind the red gate.
Keep from the attached grey picture, exactly: the camera, the perspective, and the place and size of everything. The thin grid lines are only for measuring, leave them out.

- End: a heavy blue steel door made of 4 x 3 big riveted panels, old and dented, chipped blue paint. Cold blue light flickers under it and through the thin gaps between the panels, as if electricity runs wild behind it.
- Right: an empty cell behind a wide window of thick safety glass. The glass is broken from the inside: a big jagged hole, sharp pieces still in the frame, small pieces on the floor. Inside it is dark, with bare concrete and a simple metal bed.
- Between them: a small dark red metal sign with white letters, exactly this text: SUBJECT 02 MOVED TO POWER ROOM

No people, no creatures, no other text, no logos. Landscape 16:9.
```

### 6. الصاعق: الشكل (2026-12-25، محادثة جديدة)

```
Realistic creature concept for a video game, an original design that does not resemble any existing cartoon, film, comic or game character.

A tall, lean humanoid creature from space, 1.9 m tall, two arms and two legs. It was kept in a laboratory as a living battery: it looks exhausted but proud, and dangerous when it is awake.

Body: long strong legs built for running, narrow waist, wide shoulders, slightly bent forward. Long arms, big hands with five separate fingers and blunt fingertips.
Skin: smooth, dark blue-black and slightly wet, like a moray eel, with a paler grey-blue belly and throat. Real skin with fine wrinkles at the joints and a few round scars on the chest and upper arms, where cables were attached.
Under the skin: thin branching lines like lightning, glowing pale electric blue. They start at the chest and run along the arms, legs and neck.
Head: smooth and long, no hair, no horns, no ears, two narrow bright blue eyes, a wide closed mouth, a short low fin from the forehead to the neck.
Clothes: only a simple worn dark grey wrap around the hips, close to the body.
No armour, no weapon, no cables, no sparks or lightning in the air, nothing in the hands.

Look: realistic, like a modern open-world game. Not a cartoon, not anime.
Full body from head to feet, standing, three-quarter front view.
Plain light grey background, soft even light. No text, no logos.
```

الشكل اللي عجب أسامة (2026-12-25): `references/saeq/look.webp`.

### 7. الصاعق: وقفة البناء (في نفس المحادثة، الخطوة الجاية)

```
Keep exactly the same creature: same head, face, fin, skin, scars, blue lines and hip wrap. Change only the pose, so it can be turned into a 3D model.
Same three-quarter front view, standing straight, calm face, mouth closed, head level.
Both arms straight and raised away from the body at 45 degrees, clear empty space between each arm and the body.
Hands open and empty, palms facing down, all five fingers spread and not touching each other.
Legs apart with clear space between them, knees almost straight, both feet flat on the ground.
The hip wrap stays close to the body and ends at mid-thigh, nothing hanging between the legs.
The blue lines are painted on the skin in flat pale blue: no glow, no haze, no light on the skin around them.
Full body, nothing cropped. Plain light grey background, soft even light, no shadows. No text.
```

### 8. أوضة الكهربا (2026-12-25)

الأوضة اتبنت بالصناديق الرمادية الأول. الصور من جوه اللعبة في `references/power_room/`، وأماكن الكاميرا في `cameras.json`. الصور اللي هترجع تتحفظ هناك باسم `look_1` و`look_2`.

الصورة الأولى (في محادثة جديدة، مع `references/power_room/room_1.png` و`references/lab_corridor/look_1.png`):

```
I'm attaching two pictures.
Picture 1 is a plain grey view of a room in my video game. Its shapes and places are final.
Picture 2 is the finished look of the corridor that leads into it.

Paint the room of picture 1 as a finished game environment, with the same mood and realism as picture 2. It is the power room of the same secret underground laboratory: a creature was locked in the glass capsule and used as a living battery.

Keep from picture 1, exactly: the camera, the perspective, and the place, shape and size of everything: walls, ceiling, the round ceiling lamps, the capsule with its thick column, the three generators, the platform and the box next to it, the red gate, the blue socket on the far wall, the five rubber mats, the edge of the water and the three cables on the floor. The thin grid lines are only for measuring, leave them out. Do not add doors, windows, stairs, pipes on the floor or machines, or anything that changes the shape of the room.

Materials:
- Walls: dirty white tiles up to shoulder height, some cracked or missing, bare stained concrete above them, rust runs, a few burn marks from electricity. Flat cable trays close to the walls and the ceiling.
- Floor: worn grey concrete. The dark blue area is shallow, still, dark water that mirrors the lamps.
- Mats: thick black rubber with small ribs, lying dry above the water, each with a worn yellow and black striped edge.
- Cables: three thick armoured power cables from the capsule to the generators. Light blue electricity glows through gaps in them.
- Capsule, in the middle: round heavy steel base and steel cap with bolts and copper rings, thick slightly dirty safety glass between them, empty inside, with a faint blue light. Dark steel column with cable bundles up to the ceiling.
- Generators: old heavy industrial machines, chipped grey-blue paint, cooling ribs, bolts, and a big copper coil drum lying on top.
- Generator 1, on the left: its front is closed by a rusty orange steel cover made of 4 x 3 big riveted plates.
- Generator 3, in the back: it stands on a dark steel platform. Next to the platform is a worn yellow steel box. In front of the generator is a lever with an orange knob that shines.
- Far wall: a closed steel security gate, dark red chipped paint, thick horizontal ribs. Left of it a square blue steel socket with a round copper contact.
- Signs: metal, white letters, exactly these texts: GENERATOR 1 on the left one, GENERATOR 3 on the one in the back. The two signs at the right edge are cut off by the edge of the picture, as in picture 1: GENERATOR 2, and below it, orange, LEVER IN THE GAP BEHIND.

Light: cold white light from the round lamps in metal cages, dark corners, blue light from the capsule and the cables on the water. The way through the room must stay easy to see: mats, water edge and levers clearly visible.
Realistic, like a modern video game. No people, no creatures, no lightning in the air, no other text, no logos. Landscape 16:9.
```

الصورة التانية (في نفس المحادثة، مع `references/power_room/room_2.png`):

```
Same room, same materials, same light and same realism as the picture you just made. The camera now stands at the other end, next to the red gate, and looks back to the entrance.
Keep from the attached grey picture, exactly: the camera, the perspective, and the place, shape and size of everything. The thin grid lines are only for measuring, leave them out.

- Left: generator 2, the same kind of old machine as the others, without a cover. Between it and the wall on the left is a narrow gap, just wide enough for a boy. A small lamp on the wall lights the gap.
- Orange metal signs with white letters, exactly these texts: LEVER 2 ▼ high on the left wall, and ← LEVER BEHIND with GENERATOR 2 below it on the side of generator 2.
- On the floor along the entrance wall: small worn yellow arrows, painted on, that lead to the gap.
- Far wall: the wide open doorway to the corridor, with a heavy dark blue steel frame. The corridor behind it is the one from the first picture 2: dark, white tiles, a weak red light at its end.
- Right: generator 1 with its orange cover of 4 x 3 plates and the sign GENERATOR 1. In front of it, at the edge of the picture, the worn yellow steel box.

No people, no creatures, no lightning in the air, no other text, no logos. Landscape 16:9.
```

### 9. The guard: the look (2026-12-25)

Osama's text. Two pictures came from it with free generators on Hugging Face (both models Apache 2.0, no account). **Osama took look 1 (2026-12-25).** Look 2 is only kept to compare:

- `references/guard/look_1.webp`: FLUX.2 klein 4B, then corrected once (sleeve badge off, neck covered, white torch). Left over: faint false letters on the plate of the glove.
- `references/guard/look_2.png`: Z-Image Turbo, not corrected. Against the text: a badge on the sleeve, skin at the neck, and the case on his leg looks like a holster.

```
Realistic character concept for a video game. An original character: do not copy any existing film, comic or game character. No logos, numbers, symbols or text anywhere.

A security guard of a secret underground laboratory: an adult man, 1.80 m tall, strong but with natural human proportions, cold and threatening.
Clothes: dark grey and black work uniform with real cloth folds, padded black vest, heavy gloves and boots, worn and slightly dirty. A closed dark helmet with a black visor that hides the whole face. A small bright torch fixed to the chest.
In his right hand a short electric baton with a cold blue glowing tip. No gun, no blood.

Look: realistic, like a modern open-world game. Not a cartoon, not anime.
Full body from head to boots, standing, three-quarter front view.
Plain light grey background, soft even light. No text, no logos.
```

### 10. The guard: the building pose (2026-12-25, done)

The picture came back the same day: `references/guard/pose.png` (front view instead of three-quarter, five separate fingers on each hand), cut out with `30_cut_background.py -- references/guard/pose.png plain`: `pose_cut.png`. The guard built in Blender from this picture alone (scripts 74 and 75) was not real enough for Osama. Osama then ran the free generator with it himself (`downloads/guard_trellis2_1/guard_raw.glb`), and that model is the guard in the game: cleaned, painted from this picture, with bones and with recordings of real people as movements (`CLAUDE.md`, "The guard").

The text was sent with `references/guard/look_1.webp`. The baton and the torch are left out here: they get built from numbers, like the watch, so they can shine and the baton can be held.

```
Keep exactly the same man: same closed helmet with the black visor, same black cloth collar over the whole neck, same padded black vest, same dark grey uniform, same belt, same gloves, same boots. Change only the pose, so he can be turned into a 3D model.
Same three-quarter front view, standing straight, head level.
Both arms straight and raised away from the body at 45 degrees, clear empty space between each arm and the body.
Both hands open and empty, no baton, palms facing down, all five fingers spread and not touching each other.
No torch on the chest, the vest is plain there. The gloves are plain, without letters or raised marks.
Trousers and side pockets close to the body, nothing hanging loose. Legs apart with clear space between them, knees almost straight, both boots flat on the ground.
Full body, nothing cropped, portrait 2:3. Plain light grey background, soft even light, no shadows. No text, no badge, no logo.
```


### 11. The hall of the guard: the finished look (2026-12-25)

The hall was built in grey boxes first. The pictures from inside the game are in `references/guard_hall/`, the places of the cameras in `cameras.json`. The pictures came back the same day (`look_1.png`, `look_2.png`) and the finished look is built from them and is in the game; Osama has not judged it yet. `renders/guard_hall/look_compared.jpg` shows both. A proposal of Claude that his pictures took over: the two big blocks are closed steel transport containers (they have that size, no light gets through, and the laboratory moved its creatures in them).

Picture 1 (in a new chat, with `references/guard_hall/room_1.png` and `references/power_room/look_1.webp`):

```
I'm attaching two pictures.
Picture 1 is a plain grey view of a room in my video game. Its shapes and places are final.
Picture 2 is the finished look of the room next to it.

Paint the room of picture 1 as a finished game environment, with the same mood and realism as picture 2. It is the storage hall of the same secret underground laboratory. A guard patrols here in the dark.

Keep from picture 1, exactly: the camera, the perspective, and the place, shape and size of everything: walls, ceiling, the four flat windows in the ceiling, the two big blocks in the middle, the eight blue lockers along the walls with the narrow gaps between them, the red gate and the signs. The thin grid lines are only for measuring, leave them out. Keep the floor empty: do not add boxes, pipes, doors, windows or machines, or anything that changes the shape of the room.

Materials:
- Walls: bare stained concrete with rust runs and peeling paint, dirty white tiles up to shoulder height, some cracked or missing.
- Floor: worn grey concrete, dry, with scratches and faint old tyre marks. No puddles.
- The two big blocks: closed steel transport containers, dark brown-grey chipped paint, ribbed sides, heavy locked doors on the short ends, rust at the corners. Closed on all sides, no light gets through.
- Lockers: tall, wide steel lockers, chipped grey-blue paint, small air slots, dents, all doors closed. The gaps between them stay open, empty and dark.
- Gate, far right: closed steel security gate, dark red chipped paint, thick horizontal ribs, like the gate in picture 2.
- Ceiling: dark concrete. The four flat rectangles are windows of thick dirty milky glass in steel frames, with cold weak night light behind them.
- Signs: metal, white letters, exactly these texts: on the front of the first container "← HAND LEVER" on orange and "EXIT →" on dark green below it, and "EXIT" on dark green above the gate. The small orange sign far away on the left wall is too small to read.

Light: dark and tense. Cold weak light from the four windows, one small red emergency lamp in the middle of the ceiling, a weak warm light at the gate and in the far left corner. Deep shadows beside the containers and in the gaps between the lockers. The way through the room must stay easy to see.
Realistic, like a modern video game. No people, no creatures, no torch beams, no other text, no logos. Landscape 16:9.
```

Picture 2 (in the same chat, with `references/guard_hall/room_2.png`):

```
Same room, same materials, same light and same realism as the picture you just made. The camera now stands at the other end, next to the red gate, and looks back to the entrance.
Keep from the attached grey picture, exactly: the camera, the perspective, and the place, shape and size of everything. The thin grid lines are only for measuring, leave them out.

- Middle: the same two closed steel containers, seen from the other end. The short end in front has heavy locked doors and no sign.
- Along both long walls: the same grey-blue steel lockers, with the same open, empty, dark gaps between them.
- Right, against the wall: a hand lever on a low dark steel post, a steel rod with an orange knob that shines. Above it an orange metal sign with white letters, exactly this text: HAND LEVER ▼. A weak warm lamp on the wall lights this corner.
- Far wall: the open doorway to the dark passage we came from, with a weak red light deep inside. No door in it.
- Ceiling: the same four windows of dirty milky glass with cold night light, and the small red emergency lamps at the far end.
- Keep the floor empty and dry.

No people, no creatures, no torch beams, no other text, no logos. Landscape 16:9.
```
