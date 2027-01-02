-- QuantumAI Arena — the story: what happens, in what order, and where it is written.
-- Shown and played by data/arena/tower.lua.
--
-- The rule for everything biblical in here: it follows the Torah, the Tanakh, the Talmud and Midrash, the Zohar and
-- other Jewish mystical books, and the card names the place. Where two people meet who never met in the books, it is
-- the incursion that brings them together, and they stay who the books say they are. docs/STORY.md has all of it.
-- Everyone who is not from the books comes from the other timeline, the city of the future.
--
-- id: the chapter's own name in the save file; do not change it once a version is out.
-- scene: a picture of its own in data/arena/story.sff (tools/storyart.py) instead of the stage's.
-- text: paragraphs (wrapped on the screen). after: shown when the fight is won. src: where it is written.

local S = {}

S.prologue = {
	{
		title = 'The Incursion', stage = 'mempool', src = 'The future timeline',
		text = {
			'A long time from now there is a city that runs on one machine. Its Vault can ask a question in every world at once, and it has never been wrong.',
			'One night it asks what was there before everything. Something answers.',
		},
	},
	{
		title = 'The Other Side', stage = 'genesis', src = "The Zohar calls it the Sitra Achra, 'the Other Side'",
		text = {
			'It has no light of its own. It lives on what it steals. It climbs through the question and into the machine, and behind it the wall between two ages of the world comes down.',
			'On one side, the city. On the other, everything that is written. From tonight they are the same place.',
		},
	},
}

S.parts = { 'The Incursion', 'In the Beginning', 'Out of Egypt', 'Judges and Kings', 'The End of Days' }

S.chapters = {
	-- ── I. The Incursion: the city of the future ──
	{
		part = 1, id = 'question', title = 'The Question', p1 = 'axis', p2 = 'sitra', stage = 'genesis', src = 'Genesis 1:2  ·  Bereshit Rabbah 3:7',
		text = {
			'AXIS follows the question to the place where it ended. There is no city here, no sky, no day. The earth is still without shape, and darkness lies on the deep.',
			'Three crowns come up out of it. The Other Side has been waiting for someone to open a door, and AXIS is standing in the door.',
		},
		after = { 'It does not die. It was never alive. It goes past him and through the door, into the city and into every age there is.' },
	},
	{
		part = 1, id = 'ledger', title = 'On the Ledger', p1 = 'cipher', p2 = 'volt', stage = 'ledger', src = 'The future timeline',
		text = {
			'The first thing it eats is the power. Volt was holding the line when it came through, and now the line is holding him.',
			'Cipher has a message that has to get out of the city. There is one road, it runs along the Ledger, and Volt is standing on it with somebody else\'s eyes.',
		},
	},
	{
		part = 1, id = 'station', title = 'Mempool Station', p1 = 'rossella', p2 = 'stuntz', stage = 'mempool', src = 'The future timeline',
		text = {
			'The trains have stopped. People are climbing onto the platform who were never on any list: men in bronze, a woman with a jar of oil, a boy leading a goat.',
			'Super Stuntz thinks it is a film set and that he is the hero of it. The shadow told him so. Rossella was in the middle of a song. She has to get past him to reach them.',
		},
	},
	{
		part = 1, id = 'voice', title = 'The Same Voice', p1 = 'shoshana', p2 = 'rossella', stage = 'ledger', src = 'The future timeline',
		text = {
			'Shoshana and Rossella are both married to Yosef ben Ephraim. They share a house, a table, and a baby boy who does not sleep. Tonight each of them has a radio, and there is a voice on it that sounds like him.',
			'It tells Shoshana that it was Rossella who opened the door. It tells Rossella that it was Shoshana. They meet on the Ledger with their blades out, and for once neither of them asks first.',
		},
		after = { 'Rossella is the one who starts to laugh. Yosef has never said that much in one evening in his life. They throw both radios off the Ledger and go to find him.' },
	},
	{
		part = 1, id = 'storm', title = 'Desert Storm', p1 = 'theodore', p2 = 'bulwark', stage = 'desert', src = 'The future timeline',
		text = {
			'General Theodore has orders to seal the city. Bulwark has already sealed it, from the inside, and he does not open for orders.',
			'Two men who have never stepped back from a door, and one door. The storm behind the general is made of sand from a desert that is three thousand years away.',
		},
	},
	{
		part = 1, id = 'horizon', title = 'Event Horizon', p1 = 'yosef', p2 = 'israel', stage = 'rooftop', src = 'The future timeline',
		text = {
			'This is the edge, where one time falls into the other. Yosef ben Ephraim has guarded the old walls his whole life. So has Israel. Neither will let the other one go in first.',
			'There is an old rule for this. Whoever is still standing goes, and the other one follows to carry him home. Yosef has said goodbye to Rossella and Shoshana, and to little Noah Eliyahu, who slept through it.',
		},
		after = { 'In the end they all go: the courier, the soldier, the scout, the dancer, the stuntman. Nobody wants to stay behind and guard an empty wall.' },
	},

	-- ── II. In the Beginning ──
	{
		part = 2, id = 'garden', title = 'The Garden', p1 = 'lior', p2 = 'samael', stage = 'eden', src = 'Genesis 3  ·  Pirkei de-Rabbi Eliezer 13',
		text = {
			'Lior ben Iftah was sent to stand at a gate. He finds it at the beginning: a garden, two trees, and a serpent as tall as a camel with somebody riding it.',
			'Samael has only come to ask a question. He asked it here once before, and everyone who was ever born has paid for the answer. Do not let him finish the sentence.',
		},
	},
	{
		part = 2, id = 'field', title = 'The Field', p1 = 'israel', p2 = 'cain', stage = 'cain', src = 'Genesis 4:3-15',
		text = {
			'Two altars are smoking in an open field, and only one of them was answered. There is blood in the ground, and it is crying out.',
			'Am I my brother\'s keeper? Cain has been asking ever since. Israel is the first one to tell him yes. The mark on Cain means that nobody may kill him. So stop him, and let him go.',
		},
	},
	{
		part = 2, id = 'hermon', title = 'The Oath on Hermon', p1 = 'michael', p2 = 'shemyaza', stage = 'frozen', src = 'Genesis 6:1-4  ·  I Enoch 6, 10  ·  Yalkut Shimoni, Bereshit 44',
		text = {
			'Let us go down, said two of the angels. We will do better than people did. They saw the daughters of men, and they did worse. Shemyaza was sorry for it, and he has been held between heaven and earth ever since.',
			'The tear has cut him loose over a city that stopped in the middle of a morning. Michael was sent to bind him once. He has brought the same chain.',
		},
	},
	{
		part = 2, id = 'flood', title = 'The Flood', p1 = 'noah', p2 = 'nephilim', stage = 'ark', src = 'Genesis 6:4, 7:23  ·  Zevachim 113b  ·  Pirkei de-Rabbi Eliezer 23',
		text = {
			'The giants were on the earth in those days, and the water took them. The sages say that one was left over. He held on to the Ark, and he swore to serve, and Noah cut a hole in the side and fed him through it every day.',
			'That is how it ends. This is how it starts: a hand as big as a door comes over the rail, in the dark, in the rain.',
		},
	},
	{
		part = 2, id = 'language', title = 'One Language', p1 = 'axis', p2 = 'nimrod', stage = 'babylon', src = 'Genesis 10:8-10, 11:1-9, and Rashi there  ·  Pirkei de-Rabbi Eliezer 24',
		text = {
			'The whole earth has one language, and King Nimrod is using it to build. When a man falls from the tower nobody looks up. When a brick falls they sit down and weep.',
			'AXIS speaks every language there will ever be. Nimrod has heard that the machine reaches higher than his bricks do. He would like to have it.',
		},
		after = { 'In the morning one of them asks for a brick, and the other one hands him mortar. They leave off building the city.' },
	},
	{
		part = 2, id = 'cities', title = 'The Cities of the Plain', p1 = 'lot', p2 = 'angel', stage = 'sodom', src = 'Genesis 19  ·  Bava Metzia 86b  ·  Bava Kamma 60a',
		text = {
			'Three came to Abraham\'s tent. One brought news, one came to heal, and Gabriel was on his way to Sodom. Now it is dawn, and he has Lot by the hand. Do not look behind you. Do not stop in the plain.',
			'Gabriel can do nothing until Lot is in Zoar. That is written too. But the Angel of Death is early, and once the destroyer is let loose he does not tell the righteous from the wicked. He is standing on the road.',
		},
		after = { 'The sun is up when Lot comes to Zoar. His wife looked back. Behind him Gabriel puts out his hand, and turns the cities over.' },
	},
	{
		part = 2, id = 'signs', title = 'Whose Are These?', p1 = 'gabriel', p2 = 'samael', stage = 'gath', src = 'Genesis 38:24-30  ·  Sotah 10b  ·  Ruth 4:18-22',
		text = {
			'Judah has given the order: bring her out and burn her. Tamar has one answer ready. It is a signet, a cord and a staff, and the man they belong to is the father.',
			'She reaches for them and they are gone. Samael has carried them off. He knows who is supposed to come from this child. Gabriel has been sent to bring them back.',
		},
		after = { 'She does not say a name in front of everybody. She only asks: do you recognize these? And Judah says, she is more in the right than I am. She has twins, and one of them is called Peretz. Count ten names from him, and there is a boy with a harp.' },
	},

	-- ── III. Out of Egypt ──
	{
		part = 3, id = 'joseph', title = 'Who Did Not Know Joseph', p1 = 'yosef', p2 = 'ramses', stage = 'egypt', src = 'Exodus 1:8-14',
		text = {
			'A new king rose over Egypt, who did not know Joseph. One of his cities is called Raamses, and the people who are making the bricks for it are Joseph\'s family.',
			'Pharaoh Ramses asks who this swordsman thinks he is. Yosef tells him his name, and his father\'s name, and how far back it goes. The king has never heard of it.',
		},
	},
	{
		part = 3, id = 'sea', title = 'The Sea', p1 = 'moses', p2 = 'ramses', stage = 'redsea', src = 'Exodus 14',
		text = {
			'He let them go, and then he changed his mind. The sea stands up in two walls behind Moses, and his people are still walking between them.',
			'Six hundred chariots have stopped on the shore, and one man steps down with a blade in each hand. Do not be afraid, Moses told them. Stand still, and see. He can hold on here until the last of them is over.',
		},
		after = { 'At the turn of the morning the sea goes back to its strength. On the far side nobody speaks. Then somebody starts to sing.' },
	},
	{
		part = 3, id = 'forty', title = 'Day Forty', p1 = 'volt', p2 = 'satan', stage = 'sinai', src = 'Exodus 32:1  ·  Shabbat 89a  ·  Shevuot 39a',
		text = {
			'Every soul that would ever be born stood at this mountain, the ones who were there that day and the ones who were not there yet. Volt has the feeling that he has been here before.',
			'Moses is late. The Accuser has filled the world with dark and hung a picture in it: your Moses is dead, look, they are carrying him. Volt knows how a panic starts. You stop it early, or not at all.',
		},
	},
	{
		part = 3, id = 'walls', title = 'The Walls', p1 = 'bulwark', p2 = 'nephilim', stage = 'jericho', src = 'Joshua 6, 11:22  ·  Numbers 13:33',
		text = {
			'Seven priests, seven horns, seven days. Bulwark is a wall himself. Nobody ever asked him to stand still and watch one fall.',
			'The spies said that there were giants in this land, and that next to them they had felt like grasshoppers. One of the giants is walking out of the dust now. Bulwark does not feel like a grasshopper.',
		},
		after = { 'A few of the giants get away, to Gaza, to Ashdod, and to Gath. Somebody ought to remember that.' },
	},
	{
		part = 3, id = 'angel', title = 'The Angel Who Went Home', p1 = 'moses', p2 = 'samael', stage = 'throne', src = 'Deuteronomy 34  ·  Devarim Rabbah 11:10',
		text = {
			'The day came for Moses, and Gabriel would not go for his soul, and Michael would not go. Samael was glad to. He put on his anger like a coat, and took his sword.',
			'He found Moses writing the Name, with a face like the sun, and he could not look at him. Moses picked up the staff. Do it once more, here, in front of the chair he went home to.',
		},
		after = { 'So no angel ever took that soul. It is written that God came down for it Himself, and took it with a kiss.' },
	},

	-- ── IV. Judges and Kings ──
	{
		part = 4, id = 'jawbone', title = 'The Jawbone', p1 = 'samson', p2 = 'achish', stage = 'den', src = 'Judges 15:9-20',
		text = {
			'Three thousand men of Judah came down to the rock and asked Samson whether they could tie him up. They were afraid of the Philistines. He held out his hands for them.',
			'Two new ropes. They come off him like thread that has been in the fire. King Achish of Gath is not born yet, but the tear has brought him, and an army with him. There is a jawbone on the ground.',
		},
	},
	{
		part = 4, id = 'pillars', title = 'Samson\'s Last Prayer', p1 = 'samson', p2 = 'delilah', stage = 'prayer', src = 'Judges 16:4-31  ·  Sotah 9b',
		text = {
			'Three times Delilah asked Samson where his strength was, and three times he made something up. The fourth time he told her. Each of the lords of the Philistines brought her eleven hundred pieces of silver. The sages say that the name fits: she wore him down.',
			'Now his eyes are gone, and they have sent for him so that they can laugh. There are three thousand people on the roof alone. His hair has begun to grow again. The book does not say where she was that day. He does not need eyes for it. He can hear the coins.',
		},
		after = { 'Remember me, please, he says, and give me strength, only this once. He leans on the two pillars, one with his right hand and one with his left. Afterwards his brothers come down and carry him home, and bury him beside his father.' },
	},
	{
		part = 4, id = 'night', title = 'One Night', p1 = 'shaul', p2 = 'agag', stage = 'agag', src = 'I Samuel 15  ·  Megillah 13a  ·  Targum Sheni to Esther 4:13',
		text = {
			'Remember what Amalek did to you on the road. They came from behind, and went for the ones who were tired. King Shaul has an army in the valley, and an order that leaves nothing out.',
			'King Agag has his back to a burning camp. He does not look like somebody who is losing. All he needs is one more night.',
		},
		after = {
			'Shaul wins, and keeps the king alive, and the best of the sheep. In the morning the prophet Shmuel hears them from a long way off. He finishes it himself.',
			'But in the night a chariot went down the road, with a woman in it. One day there will be a man in Persia named Haman, and the scroll will call him the Agagite.',
		},
	},
	{
		part = 4, id = 'spirit', title = 'The Evil Spirit', p1 = 'shaul', p2 = 'sitra', stage = 'shaul', src = 'I Samuel 16:14-23',
		text = {
			'The spirit of the LORD has left King Shaul, and another one has come to trouble him. His servants know what it is. They have sent for a boy who can play the harp.',
			'The boy is on the road. Until he gets here there is one spear in the room, and three crowns in the corner that the lamp does not reach. This time the king can see it.',
		},
		after = { 'David plays, and it is well with Shaul, and the spirit goes away from him. The boy puts down the harp. He has seen now what the king was fighting.' },
	},
	{
		part = 4, id = 'valley', title = 'The Valley', p1 = 'david', p2 = 'goliath', stage = 'gath', src = 'I Samuel 17',
		text = {
			'For forty days, morning and evening, the champion of Gath has asked for one man. They have put the king\'s own armor on the boy. He cannot walk in it, and he takes it off.',
			'You come to me with a sword and a spear and a javelin, says David, and I come to you with a Name. He chooses five smooth stones from the stream. Then he runs.',
		},
	},
	{
		part = 4, id = 'floor', title = 'The Threshing Floor', p1 = 'david', p2 = 'angel', stage = 'third-heights', src = 'II Samuel 24  ·  I Chronicles 21:15-28',
		text = {
			'King David counted his people as if they were his. Now an angel stands between earth and heaven, and there is a drawn sword in his hand, stretched out over Jerusalem.',
			'I am the one who sinned, David says. These sheep, what have they done? He is standing on a threshing floor. One day the Temple will be here. Hold on until the word comes.',
		},
		after = { 'Enough, says the Voice. Now hold back your hand. David buys the floor, and will not take it for nothing. The sword goes back into its sheath.' },
	},
	{
		part = 4, id = 'ring', title = 'Four Hundred Parasangs', p1 = 'solomon', p2 = 'ashmedai', stage = 'palace', src = 'Gittin 68a-b  ·  Ecclesiastes 1:12  ·  Song of Songs 3:7-8',
		text = {
			'What makes you greater than a man? asked King Solomon. Take off the chain, said Ashmedai, and lend me your ring. Then he set one wing on the earth and one in the sky, and threw the king four hundred parasangs.',
			'Solomon begged his way home from door to door. I, Kohelet, was king in Jerusalem. The sages thought about that. A madman does not keep to one story. They gave him back a ring and a chain. There is somebody in his chair.',
		},
		after = { 'Ashmedai is gone before the door has closed. Solomon sits down. From that night on there are sixty men with swords around his bed, because of the fear in the nights.' },
	},
	{
		part = 4, id = 'name', title = 'The Queen\'s Name', p1 = 'makeda', p2 = 'lilith', stage = 'sheba', src = 'I Kings 10:1-13  ·  Targum to Job 1:15',
		text = {
			'The Queen of Sheba went up to Jerusalem to try a king with hard questions, and he had an answer to every one. That is the story. There is another one.',
			'In that one, something from the Other Side goes about the world under her name. Queen Makeda comes home and finds it sitting on her steps. She has one hard question left.',
		},
	},
	{
		part = 4, id = 'calf', title = 'The Calf', p1 = 'yosef', p2 = 'jeroboam', stage = 'bethel', src = 'I Kings 11:26-39, 12:26-33  ·  Sanhedrin 102a',
		text = {
			'Jeroboam is a son of Ephraim too. He was promised ten tribes, and a house that would last if he listened. He made two calves of gold instead, to save people the walk.',
			'Turn back, said God, and you and I and the son of Jesse will stroll in the Garden. Which of us goes first? asked Jeroboam. Yosef has come to ask his cousin what that answer cost him.',
		},
	},
	{
		part = 4, id = 'few', title = 'The Few', p1 = 'maccabee', p2 = 'antiochus', stage = 'revolt', src = 'Al HaNissim  ·  Shabbat 21b  ·  Megillat Antiochus  ·  I Maccabees 1-4',
		text = {
			'King Antiochus has forbidden the Sabbath, the new moon and the covenant. There is an idol on the altar, and there are elephants on the road. He put God Manifest on his coins, so that nobody would have to ask.',
			'The strong into the hands of the weak, says the prayer, and the many into the hands of the few. Yehuda Maccabee has his brothers, some farmers, and a hammer. He asked who was afraid, and sent those ones home.',
		},
		after = { 'They clean the house. They find one jar with the seal of the High Priest still on it, enough for a single night, and they light it anyway. It burns for eight.' },
	},
	{
		part = 4, id = 'carried', title = 'What Was Carried Off', p1 = 'israel', p2 = 'titus', stage = 'coliseum', src = 'Gittin 56b',
		text = {
			'General Titus went into the Holy of Holies with a sword in his hand. He wrapped the vessels in the curtain, loaded them onto a ship, and sailed home to a parade.',
			'The crowd is on its feet. Israel did not come for the crowd, and he did not come for revenge. He came for what was carried off. Titus keeps rubbing the side of his head.',
		},
	},

	-- ── V. The End of Days ──
	{
		part = 5, id = 'iron', title = 'Buried Iron', p1 = 'theodore', p2 = 'azazel', stage = 'sands', src = 'Leviticus 16:8-10  ·  Yoma 67b  ·  I Enoch 8, 10',
		text = {
			'Once a year a goat was led out to him, with everybody\'s sins on its head. Under those rocks is the one who taught people to make swords and knives, shields and breastplates.',
			'The sand has run out from over him. General Theodore has carried iron all his life. He has come to meet the one who invented it, and to give it back.',
		},
	},
	{
		part = 5, id = 'lair', title = 'The Lair', p1 = 'raphael', p2 = 'lilith', stage = 'lilith', src = 'Isaiah 34:14  ·  Shabbat 151b  ·  Zohar I, 19b',
		text = {
			'There are rooms all over the city where someone is asleep alone in the house and cannot be woken. The doors are locked. The windows are open by the width of a hand.',
			'Archangel Raphael follows the cold down under the streets, to the place where she keeps what she has taken. He did not come to burn it. He came to carry it back up.',
		},
	},
	{
		part = 5, id = 'stars', title = 'The Star Reader', p1 = 'uriel', p2 = 'kokabiel', stage = 'apocalypse', src = 'I Enoch 8:3, 72:1',
		text = {
			'The last train hangs over a street of fire. An hour ago that was a star. Kokabiel taught people how to read them. Now he is calling them down, one at a time, by name.',
			'Archangel Uriel was set over the lights of heaven. He has counted them this evening. He knows how many are missing, and whose hand is still up.',
		},
	},
	{
		part = 5, id = 'court', title = 'The Court', p1 = 'metatron', p2 = 'satan', stage = 'heaven', src = 'Job 1:6-12  ·  Zechariah 3:1-2  ·  Chagigah 15a',
		text = {
			'The sons of God come to stand before Him, and the Accuser comes with them. He has a list. It is long, and all of it is true: the field, the tower, the calf, the census.',
			'Metatron is the only one in the room who is sitting down. He was given leave to, so that he could write down the merits of Israel. He has a list as well.',
		},
	},
	{
		part = 5, id = 'crown', title = 'A Crown from Every Nation', p1 = 'cush', p2 = 'armilus', stage = 'cush', src = 'Psalms 68:32  ·  Sefer Zerubbabel',
		text = {
			'A king has come out of a stone. He goes from one nation to the next and asks for the crown, and they hand it to him. He has run out of room on his head.',
			'It is written that Cush will stretch out her hands to God. To God, says the King of Cush, and not to you. He strings his bow.',
		},
	},
	{
		part = 5, id = 'gehenna', title = 'The Gates of Gehenna', p1 = 'stuntz', p2 = 'titus', stage = 'vault', src = 'Eruvin 19a  ·  Gittin 57a',
		text = {
			'Gehenna has three gates, and one of them is in Jerusalem. Tonight it is open. Titus comes out of it. Every day his ashes are gathered up, and judged, and scattered again.',
			'Behind Super Stuntz there is a street full of people who cannot run. There are no cameras. He has walked out of fire for a living. This time he has to walk in.',
		},
	},
	{
		part = 5, id = 'end', title = 'The End of Times', p1 = 'yosef', p2 = 'armilus', stage = 'endtimes', src = 'Zechariah 12:10  ·  Sukkah 52a  ·  Sefer Zerubbabel',
		text = {
			'All the old books come to this page. One city is left. A man from the house of Joseph walks out of it to meet the king from the stone, and the books say that he falls.',
			'Yosef ben Ephraim has read them, and so have Rossella and Shoshana. Nobody says anything about it. He kisses them both, and Noah Eliyahu. Then he straightens his armor, and opens the gate.',
		},
		after = {
			'Armilus goes back to stone. Yosef lies on the ground beside it, the way it was written. It gets very quiet.',
			'Then two men come up the road. One of them has a harp on his back. The other one has a staff. They each take an arm.',
		},
	},
	{
		part = 5, id = 'ayinsoph', title = 'Ayin Soph', final = true, stage = 'ayinsoph', music = 'sound/magistar.ogg', src = 'Zohar II, Mishpatim (Raya Mehemna)  ·  Bava Batra 16a',
		p1 = { 'yosef', 'david', 'moses' }, p2 = { 'samael', 'sitra', 'angel' },
		text = {
			'The Zohar says how they will stand at the end: the house of David on the right, the house of Joseph on the left, and Moses in the middle.',
			'Across from them: Samael, who asked the question. The Sitra Achra, who answered one. The Angel of Death, who collects. The sages say that the three were always one.',
			'There is one place where the Other Side has nothing to hide behind, because there was never anything there but light. They have let it follow them in.',
		},
	},
}

S.epilogue = {
	{
		title = 'The Last Enemy', stage = 'ayinsoph', src = 'Isaiah 25:8  ·  Zechariah 13:2  ·  Sukkah 52a  ·  Bava Batra 16a',
		text = {
			'Nobody can finish this with a sword. Yosef, David and Moses have held the Other Side in the one place where it cannot hide, and that is all they were asked to do. The rest comes from above.',
			'The Holy One swallows up death forever. The Angel of Death is gone. The Satan, whose name was Samael, is gone. The Sitra Achra goes out like a lamp that never had oil of its own. The klipot, the shells, break open one after another, and every spark they were holding goes home.',
		},
	},
	{
		title = 'Olam Haba', stage = 'heaven', src = 'Isaiah 65:17  ·  Nedarim 8b  ·  Malachi 3:20',
		text = {
			'The incursion is over, but nothing goes back to where it was. The two ages do not come apart again. What they have become has a name in the old books: Olam Haba, the World to Come.',
			'Gehenna is no more. The fire is out, and the gates lie open with nobody behind them. In that world, the sages said, there is no Gehenna, only the sun, taken out of its sheath, and the righteous are healed by it.',
		},
	},
	{
		title = 'The Son of David', stage = 'third-heights', src = 'Isaiah 9:6, 11:1-10  ·  Jeremiah 23:5-6  ·  Zechariah 9:9-10',
		text = {
			'A shoot has come up from the stump of Jesse. King David sees him first, and knows him the way you know your own hands. This is Yehoshua the Messiah, the son of David, and now everybody can see him.',
			'He does not judge by what his eyes see. He speaks peace to the nations. The wolf lies down with the lamb, and nobody anywhere is learning how to fight. Of this peace there will be no end.',
		},
	},
	{
		title = 'A New Torah', stage = 'sinai', src = 'Isaiah 2:2-4, 51:4  ·  Vayikra Rabbah 13:3  ·  Makkot 23b',
		text = {
			'Everyone is at the foot of the mountain again, every soul that ever stood there, and this time the rest of the world has come as well. A new Torah is brought down.',
			'It does not take one letter away from the first. It holds it up. All six hundred and thirteen mitzvot are there, and next to each one, at last, the reason. Moses reads it from the beginning to the end. Then he starts again.',
		},
	},
	{
		title = 'One People', stage = 'babylon', src = 'Zephaniah 3:9  ·  Isaiah 2:4, 35:5  ·  Genesis 11:1-9',
		text = {
			'The language that was mixed up at the tower is given back clear. All the nations call on one Name, and stand shoulder to shoulder. They have become one.',
			'Samson can see again, and wants to know about the honey. Shaul sleeps through the night. AXIS asks the Vault one more question, and the Vault says that it is not that kind of question any more. Somebody on the platform still has a goat.',
		},
	},
	{
		title = 'A Home Down Here', stage = 'eden', src = 'Midrash Tanchuma, Naso 16  ·  Ezekiel 37:26-28  ·  Zechariah 14:9',
		text = {
			'From the beginning He wanted one thing, a home in the world below. Now Hashem lives among all the people of the earth, and this time it is for good. Heaven and earth are one place, and it is quiet in it.',
			'And the LORD shall be king over all the earth. On that day the LORD shall be one, and His name one.',
		},
	},
	{
		title = 'Home', stage = 'eden', scene = 1, quiet = true, src = 'Jeremiah 31:17  ·  Micah 4:3-4  ·  Malachi 3:20',
		text = {
			'The Land of Israel, restored. Yosef ben Ephraim has put down his sword. He does not know what to do with his hands, and then they give him the baby.',
			'Shoshana walks on one side of him and Rossella on the other. Noah Eliyahu opens his eyes. The sun is in front of them, and they walk into it.',
		},
	},
}

return S
