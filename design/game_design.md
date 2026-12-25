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
| أوضة الكهربا | اقتراح، لسه ما اتبنتش | الوحش التاني (الصاعق) محبوس فيها، والمعمل كله شغّال على كهربته: اللمبات والبوابات والإنذار. لما يتحرر النور يقطع |
| السلم والفتحة اللي فوق | مقفولة دلوقتي | الطلعة للعالم المفتوح، بعدين |

**الحراس (فكرة أسامة، لسه ما اتقررتش):** ناس المعمل اللي حابسين الوحوش. الاقتراح إنهم يظهروا بعد أوضة الكهربا، والبطل يستخبى منهم أو يواجههم بالهدّاد. محتاجين شكل وحركات وطريقة يشوفوا بيها اللاعب ويطاردوه، ونتفق الأول بيعملوا إيه لما يمسكوه.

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
