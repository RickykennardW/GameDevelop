"""THE LAST STARLIGHT, Chapter 2 to the epilogue: every scene (Stages 2-1 to 5-5), both languages and the staging.

    python tools/build-saga-story.py        writes tools/story-config.json (Scenes, Records, Unlocks, Categories)

then python tools/build-prologue.py, python tools/locale/make_locale.py, python tools/build-localization.py, python tools/embed-free-placement.py.
make_locale.py imports saga_indonesian() from here, so English and Indonesian of one line always live side by side.

A scene is a list. A string is one step for tools/chapter-story-runtime.js (OPS); a tuple is one spoken line
(speaker, expression, English, Indonesian). Lines that follow each other are one conversation the player pages with NEXT.
"&step" runs beside the next steps ("join" waits for those); "mark" is where SKIP stops (the next part still plays).
Places: W, A, mid, post0, post1, start, end, fallen (where the boss fell), path:0.5, @x,y, a prop, or a map decoration; +dx,dy shifts it.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
W = lambda ex, en, idn, **k: ('Warden', ex, en, idn, k)
A = lambda ex, en, idn, **k: ('Astra', ex, en, idn, k)
B = lambda who, en, idn, **k: (who, 'neutral', en, idn, k)
LOG = lambda en, idn: ('Recording', '', en, idn, {})
CUT = ['fade 1 t=.5']
OPEN = lambda t=1.1: [f'fade 0 t={t}']
BLACK = ['fade 1 now=1']
SCENES = {}


def scene(level, title, title_id, summary, summary_id, opening, closing, event=None, comms=(), **extra):
    SCENES[level] = dict(title=(title, title_id), summary=(summary, summary_id), opening=opening, closing=closing, event=event, comms=comms, extra=extra)


# ================================================================ CHAPTER 2 - TIDELANDS
scene('2-1', 'STRANDED BEYOND THE RIFT', 'TERDAMPAR DI BALIK RIFT',
      'The last Rift drops Warden and Astra on a strange shore. It was no accident.', 'Rift terakhir menjatuhkan Warden dan Astra di pantai asing. Itu bukan kebetulan.',
      opening=[
          *BLACK, 'hide W', 'hide A', 'cam TideBoat+90,-40 TideBoat+30,40 reach=2', 'motes sea n=30', 'snd RiftSuction', 'flash .7 c=8a3bd0 rate=.5', 'wait .9', 'vortex sky TideBoat+90,-190 r=92 flat=.55', 'snd SignalCorruption', *OPEN(1.5),
          '&fall A TideBoat+150,30 dx=-70 air=330 t=1.25', 'wait .45', 'fall W TideBoat+20,50 dx=60 air=340 t=1.25', 'join', 'snd WaveWash', 'wait .9', 'pose A Lie f=0', 'rise W', 'face W A', 'wait .35', 'walk W A+-46,4 v=110', 'pose W KneelReach A t=.8',
          A('worried', 'Ow... where are we?', 'Aduh... di mana kita?'), W('worried', 'I don’t know either. Are you hurt?', 'Aku juga tidak tahu. Kamu terluka?'), A('neutral', 'A little dizzy... but I’m all right.', 'Sedikit pusing... tapi aku baik-baik saja.'),
          '&rise A', 'wait .6', 'pose W Reach A', 'join', 'pose W', 'unvortex sky', 'cam W A reach=1.9', 'wait .7', 'look TideBoat+0,-400', 'cam W A TideCoral#1 TideLamp#1 reach=1.2', 'snd WaveWash', 'wait 1.9', 'cam W A reach=1.9',
          A('surprised', 'This definitely isn’t Emberfall...', 'Ini jelas bukan Emberfall...'), 'face W A', 'face A W', W('neutral', 'Then we’ll find a way home.', 'Kalau begitu, kita cari jalan pulang.'),
          '&walk W post0 v=215', 'walk A post1 v=205', 'join'],
      closing=[
          'cam W A reach=1.9', 'motes sea', 'walk A W+-58,6 v=80', 'wait .3', 'face A TideHouseB', 'pose A HoldUp', 'light trace TideHouseB c=8a5cff r=110 a=.9', 'snd ScannerDetection', 'burst A c=b98cff n=24', 'wait 1', 'cam W A TideHouseB reach=1.5', 'burst TideHouseB c=8a5cff n=40 s=RiftHum', 'wait 1.3', 'pose A', 'face A W', 'face W A', 'cam W A',
          A('worried', 'Warden... I think that portal sent us here on purpose.', 'Warden... portal itu sepertinya sengaja mengirim kita ke sini.'), W('neutral', 'Then let’s find out who was waiting for us.', 'Kalau begitu, kita cari tahu siapa yang menunggunya.'),
          'cam W A TideHouseB reach=1.6', '&walk W TideHouseB+40,110 v=130', '&walk A TideHouseB+85,120 v=126', 'wait 2.2', 'fade 1 t=1.4'],
      comms=[(1, A('surprised', 'Something is crawling out of the water. They move like the tide itself!', 'Ada yang merayap keluar dari air. Mereka bergerak seperti ombak!')), (5, W('neutral', 'The bigger ones take longer to fall. Keep the cannons close to the road.', 'Yang besar lebih sulit dijatuhkan. Tempatkan meriam dekat jalur.'))],
      secured=('THE SHORE IS SAFE', 'PANTAI TELAH AMAN'))

scene('2-2', 'THE DROWNED PASSAGE', 'LORONG YANG TENGGELAM',
      'Old symbols in a half-drowned ruin answer to the same energy as Jack’s armor.', 'Simbol kuno di reruntuhan yang setengah tenggelam memiliki energi yang sama dengan armor Jack.',
      opening=[
          *BLACK, 'put W LabConsole#2+-110,120', 'put A LabConsole#2+-155,130', 'prop door Door0 LabConsole#2+95,-40 scale=1.15 now=1', 'cam W A door reach=1.7', 'motes sea', 'snd WaveWash', *OPEN(), '&walk W door+-70,34 v=95', 'walk A door+-28,40 v=92', 'join', 'face A door', 'face W LabChamber#1',
          'light sign door c=5fc9e8 r=60 up=60', 'pose A ReachUp', 'snd StoryChime', 'wait 1', A('worried', 'This symbol... it feels like the energy in Jack’s armor.', 'Simbol ini... mirip energi pada armor Jack.'), 'face W A', W('neutral', 'So that thing had ties to this place.', 'Berarti makhluk itu punya hubungan dengan tempat ini.'),
          'pose A', 'light sign door c=8fe6ff r=120 up=50', 'face W door', 'open door', 'burst door c=8fe6ff n=34', 'wait .7', '&walk W post0 v=215', 'walk A post1 v=205', 'join'],
      closing=[
          *CUT, 'put W LabChamber#1+-70,160', 'put A LabChamber#1+-20,170', 'cam W A LabChamber#1 reach=1.7', 'motes sea', *OPEN(.9), 'walk A LabChamber#1+20,150 v=80', 'face W LabChamber#1', 'face A LabChamber#1', 'snd WaterSurge', 'prop crown EmblemCrown LabChamber#1+10,10 hang=1 scale=1.5 glow=5fc9e8 bob=1', 'light c1 LabChamber#1+10,40 c=5fc9e8 r=150', 'wait 1', 'cam crown reach=2.4', 'snd CelestialSwell', 'shake .25 .8', 'wait 1.8',
          A('worried', 'It looks like someone rules these waters.', 'Sepertinya ada seseorang yang menguasai wilayah ini.'), 'cam crown reach=2.6', 'wait .7', 'flash .5 c=8fe6ff', 'fade 1 t=1'],
      comms=[(2, W('neutral', 'Hold the passage. Astra needs time with those symbols.', 'Pertahankan lorong ini. Astra butuh waktu untuk membaca simbol itu.'))],
      secured=('THE PASSAGE IS OPEN', 'LORONG TERBUKA'))

scene('2-3', 'ECHOES BENEATH THE WAVES', 'GEMA DI BAWAH GELOMBANG',
      'A Celestial terminal wakes at Astra’s touch, and an old recording speaks of an heir.', 'Terminal Celestial aktif saat disentuh Astra, dan rekaman kuno menyebut seorang pewaris.',
      opening=[
          *BLACK, 'put W end+-150,-70', 'put A end+-195,-60', 'prop machine TerminalOff post1+-40,-34 keep=1 now=1', 'cam W A machine CityRotunda reach=1.4', 'motes sea', 'snd WaveWash', *OPEN(1.3), '&walk A machine+-36,10 v=85', 'walk W machine+-110,-4 v=90', 'face W Up', 'pose W ReachUp', 'wait 1', 'join', 'pose W', 'face A machine', 'cam A machine W reach=2.1', 'pose A Reach machine', 'wait .7',
          'prop machine TerminalOn', 'light term machine c=6fc8ff r=110', 'snd HologramOn', 'burst machine c=8fe6ff n=30', 'wait .5', 'pose A Hurt t=.5', 'pose A', 'face W A', 'walk W machine+-74,6 v=95', 'face W A', W('surprised', 'You know how to use it?', 'Kamu tahu cara menggunakannya?'), 'face A W', A('worried', 'No... I’ve never even seen anything like this.', 'Tidak... aku bahkan belum pernah melihat alat seperti ini.'), '&walk W post0 v=120', 'walk A post1 v=100', 'join'],
      closing=[
          'cam W A machine reach=2', 'motes sea', 'face W machine', 'face A machine', 'pose A Reach machine', 'wait .6', 'holo rec record machine+0,-20', 'cam machine W A reach=2.1', 'wait 1.8',
          LOG('...the search goes on. Somewhere, an heir still carries the Celestial light...', '...pencarian berlanjut. Di suatu tempat, seorang pewaris masih membawa cahaya Celestial...'), LOG('...the gates will know the heir by touch...', '...gerbang akan mengenali sang pewaris dari sentuhannya...'),
          'snd SignalCorruption', 'unholo rec', 'pose A', 'wait .7', 'face A W', 'face W A', A('worried', 'A Celestial heir...? What does that mean?', 'Pewaris Celestial...? Apa maksudnya?'), 'walk W A+-44,0 v=80', 'face W A', W('tender', 'We’ll find the answer together.', 'Kita cari jawabannya bersama.'), 'wait .6', 'fade 1 t=1.2'],
      comms=[(1, A('neutral', 'The navigation device is waking up. Keep them off me, please!', 'Perangkat navigasinya mulai aktif. Tolong tahan mereka!')), (12, A('happy', 'Halfway there! These charts are older than the Academy.', 'Sudah setengah jalan! Peta ini lebih tua daripada Akademi.'))],
      objective=('NAVIGATION DEVICE', 'PERANGKAT NAVIGASI'), secured=('THE TEMPLE HELD', 'KUIL BERTAHAN'))

scene('2-4', 'THE QUEEN’S PURSUIT', 'PENGEJARAN SANG QUEEN',
      'The Tidelands army stops looking for a way past Astra. It is looking for Astra.', 'Pasukan Tidelands tidak lagi mencari jalan. Mereka mencari Astra.',
      opening=[
          *BLACK, 'put W TempleShrine#1+190,110', 'put A TempleShrine#1+240,120', 'vortex sea TempleShrine#1+-60,40 r=70 flat=1.15 s=WaterSurge', 'cam W A sea reach=1.6', 'motes sea', *OPEN(), 'wait .5', 'snd WaterSurge', 'mob m1 BrineSkitter sea sea+96,14', 'wait .5', 'mob m2 BrineSkitter sea sea+62,96', 'wait .5', 'mob m3 RiptideStalker sea sea+128,72', 'snd WaveWash', 'wait .9',
          'hop A', 'walk W A+-62,-4 v=150', 'pose W Guard sea', '&walk A A+60,10 v=70', 'join', 'face A sea', 'pose A Hurt', A('worried', 'They... it’s as if they’re looking for me.', 'Mereka... seperti sedang mencariku.'), W('angry', 'Then they’ll have to get past me first.', 'Kalau begitu, mereka harus melewatiku dulu.'),
          'mobs W+-60,0 t=.8', 'pose W', 'pose A', 'mobs off', 'unvortex sea', '&walk W post0 v=230', 'walk A post1 v=222', 'join'],
      closing=[
          *CUT, 'put W TempleShrine#2+-40,125', 'put A TempleShrine#2+30,125', 'song StarlightPromise', 'cam W A reach=2.3', 'motes sea n=34', 'light warm mid c=ffd9a0 r=120', *OPEN(1.4), 'face W Down', 'pose A Sad W', 'wait .9',
          A('sad', 'I’m sorry... you keep ending up in danger because of me.', 'Maaf... kamu terus berada dalam bahaya karena aku.'), 'face W A', 'wait .4', W('tender', 'If the whole world came after you, I’d still be standing at your side.', 'Kalau seluruh dunia mengejarmu, aku tetap akan berdiri di sisimu.'),
          'pose A', 'meet', 'duo BothHands t=1.1', 'snd AstraSigh', A('tearsmile', 'You really are stubborn.', 'Kamu memang keras kepala.'), W('happy', 'And you still like me.', 'Dan kamu masih menyukaiku.'), 'snd AstraChuckle', A('teasing', 'Hehe... unfortunately, yes.', 'Hehe... sayangnya begitu.'), 'wait 1.4', 'fade 1 t=1.6'],
      comms=[(2, W('angry', 'They’re pushing harder than before. Stay behind the shield, Astra.', 'Mereka menyerang lebih keras. Tetap di balik perisai, Astra.'))],
      secured=('THE PURSUERS ARE GONE', 'PARA PENGEJAR TELAH PERGI'))

scene('2-5', 'THRONE OF THE TIDES', 'TAKHTA GELOMBANG',
      'The Queen knows Astra’s name, and she names the place where the answers are.', 'Queen mengenal nama Astra, lalu menunjukkan tempat jawabannya berada.',
      opening=[
          *BLACK, 'put W PalaceThrone+-30,230', 'put A PalaceThrone+26,240', 'boss Queen PalaceThrone+0,64 mode=Throne now=1', 'light hall PalaceThrone+0,40 c=3fb8d8 r=190', 'motes sea', 'cam PalaceThrone PalaceStatue#1 PalaceStatue#2 reach=1.3', 'snd WaveWash', *OPEN(1.5), 'wait 1.3', 'cam Queen reach=2.2', 'snd QueenHum', 'wait 1.4', 'act Queen Rise t=1.8', 'snd WaterSurge', 'burst Queen c=8fe6ff n=40', 'go Queen PalaceThrone+0,104 v=34 dir=Down', 'cam Queen W A reach=1.8', 'look Queen', 'wait .3',
          B('Queen', 'So, you have come at last... Astra.', 'Jadi, kau akhirnya tiba... Astra.', Voice='QueenLaughCold'), 'pose A Hurt', A('surprised', 'How do you know my name?!', 'Bagaimana kau tahu namaku?!'), B('Queen', 'You need not understand everything. Come with me.', 'Kau tidak perlu memahami semuanya. Ikutlah denganku.', Voice='QueenHum'),
          'pose A', 'walk W PalaceThrone+-6,190 v=150', 'pose W Guard Queen', W('angry', 'She’s not going anywhere with you.', 'Dia tidak akan pergi bersamamu.'), 'act Queen Command t=1.1 s=QueenResonance', 'vortex sea Queen+0,-40 r=80 flat=1.1 s=WaterSurge', 'shake .4 .9', 'wait .7', 'unboss Queen', 'wait .6', 'unvortex sea', 'pose W', '&walk W post0 v=240', 'walk A post1 v=232', 'join'],
      closing=[
          *CUT, 'boss Queen fallen mode=Wounded now=1', 'put W Queen+-96,36', 'put A Queen+-140,50', 'look Queen', 'cam Queen W A reach=2', 'motes sea', 'wait .4', *OPEN(1.2), 'snd QueenDefeatGasp', 'burst Queen c=3fb8d8 n=30 v=70', 'wait .8', B('Queen', 'You do not yet know what your blood is worth...', 'Kau belum memahami nilai darahmu...', Still=True), 'walk A Queen+-92,30 v=60', 'face A Queen', A('worried', 'What do you know about my family?', 'Apa yang kau ketahui tentang keluargaku?'), B('Queen', 'Look for your answers... in Aethergrove.', 'Carilah jawabanmu... di Aethergrove.', Still=True),
          'act Queen Collapse t=2.4 s=QueenHurt', 'burst Queen c=8fe6ff n=60 v=60 s=WaterSurge', 'wait .8', *CUT, 'unboss Queen now=1', 'put W PalaceThrone+-50,170', 'put A PalaceThrone+20,160', 'look PalaceThrone', 'cam PalaceThrone W A reach=1.8', *OPEN(.8),
          'prop map StarMap PalaceThrone+0,30 hang=1 scale=1.5 glow=6fc8ff bob=1 rise=40', 'snd HologramOn', 'wait 1.3', 'walk A PalaceThrone+0,128 v=80', 'pose A ReachUp', 'wait .7', 'burst map c=8fe6ff n=30 s=StoryChime', 'prop map Tablet on:A dx=20 dy=-26', 'pose A Hold', 'wait .9', 'cam W A reach=2.2', A('happy', 'A route. It leads straight to Aethergrove.', 'Sebuah rute. Arahnya langsung menuju Aethergrove.'), 'unprop map', 'pose A',
          *CUT, 'prop ship SkiffTide PalaceFountain+40,120 scale=1.5 now=1', 'put W ship+-110,16', 'put A ship+-150,24', 'cam ship W A reach=1.7', *OPEN(.8), '&walk W ship+-38,10 v=90', 'wait .5', 'walk A ship+-60,16 v=90', 'join', 'light sail ship c=8fe6ff r=150', 'snd CelestialSwell', 'wait .5', 'hide W', 'hide A', 'burst ship c=8fe6ff n=60', 'unprop ship', 'snd CelestialRelease', 'flash .6 c=bff2ff', 'fade 1 t=1.3', 'card Card1 - t=3.4'],
      boss='QUEEN', cards=[('CHAPTER 02 COMPLETE — TIDELANDS', 'BAB 02 SELESAI — TIDELANDS')], secured=('QUEEN HAS FALLEN', 'QUEEN TELAH TUMBANG'))

# ================================================================ CHAPTER 3 - AETHERGROVE
scene('3-1', 'THE FORGOTTEN GROVE', 'RIMBA YANG TERLUPAKAN',
      'Astra has never been to Aethergrove, yet she remembers it.', 'Astra belum pernah ke Aethergrove, tetapi ia mengingatnya.',
      opening=[
          *BLACK, 'put W GroveTreeB#1+-60,150', 'put A GroveTreeB#1+-100,160', 'cam W A GroveTreeB#1 reach=1.7', 'motes leaf', *OPEN(1.5), '&walk W GroveWaystone#1+-80,70 v=90', 'walk A GroveWaystone#1+-30,64 v=88', 'join', 'cam W A GroveWaystone#1 reach=2', 'face A GroveWaystone#1', 'face W A', 'light sign GroveWaystone#1 c=f0c86a r=80', 'snd StoryChime', 'pose A ReachUp', 'wait 1.2', 'pose A',
          A('worried', 'I feel like... I’ve seen this place before.', 'Aku merasa... pernah melihat tempat ini.'), W('surprised', 'But this is the first time we’ve been here, right?', 'Padahal ini pertama kalinya kita ke sini, kan?'), 'face A W', A('worried', 'It is... how strange.', 'Iya... aneh sekali.'), '&walk W post0 v=240', 'walk A post1 v=232', 'join'],
      closing=[
          *CUT, 'prop door Door0 GroveGate+0,70 scale=1.4 now=1', 'put W door+-90,40', 'put A door+-130,48', 'cam W A door reach=1.9', 'motes leaf', *OPEN(.9), '&walk W door+-60,36 v=70', 'walk A door+6,34 v=76', 'join', 'prop sign EmblemFamily door+0,-128 hang=1 scale=.9 glow=f0c86a', 'snd SeedChime', 'pose A ReachUp', 'wait 1.2', 'pose A', 'hop A', 'face A W', 'face W A', A('surprised', 'Wait... that’s my family’s crest!', 'Tunggu... ini lambang milik keluargaku!'), 'face A door', 'face W door', 'cam door reach=2.4', 'light glow door c=f0c86a r=130', 'open door', 'burst door c=f0c86a n=40 s=RootsGrow', 'wait 1.2', 'fade 1 t=1.3'],
      comms=[(2, A('neutral', 'There is a building behind the gate. A laboratory, maybe?', 'Ada bangunan di balik gerbang itu. Mungkin laboratorium?'))],
      secured=('THE GROVE IS QUIET', 'RIMBA KEMBALI TENANG'))

scene('3-2', 'THE LOST RESEARCH', 'PENELITIAN YANG HILANG',
      'In her parents’ laboratory Astra finds their notes, and a way for two towers to become one.', 'Di laboratorium orang tuanya, Astra menemukan catatan mereka dan cara menyatukan dua tower.',
      opening=[
          *BLACK, 'prop desk Desk TownHouseA#1+-10,150 scale=1.3 now=1 keep=1', 'prop book Book desk+0,-46 hang=1 scale=.8 now=1', 'put W desk+-130,40', 'put A desk+-90,30', 'cam W A desk reach=1.9', 'motes gold n=30', *OPEN(1.2), '&walk W desk+110,-6 v=95', 'walk A desk+-6,28 v=80', 'join', 'face A desk', 'pose A Reach desk', 'wait .7', 'prop book Book on:A dx=18 dy=-28 scale=.8', 'pose A Hold', 'snd StoryChime', 'face W Right', 'pose W ReachUp', 'wait 1.1', 'pose W',
          A('sad', 'This is Father and Mother’s handwriting...', 'Ini tulisan Ayah dan Ibu...'), 'face W A', 'walk W desk+58,20 v=90', 'face W A', W('surprised', 'They used to work here?', 'Mereka pernah bekerja di sini?'), A('worried', 'It looks that way...', 'Sepertinya begitu...'), 'pose A', 'unprop book', '&walk W post0 v=240', 'walk A post1 v=232', 'join'],
      event=dict(before=7, flag='fusionDiscovered', steps=[
          'fade 1 t=.4', 'prop machine TerminalOn TownHouseA#1+60,150 now=1', 'put A machine+-44,12', 'put W machine+-150,20', 'cam machine W A reach=2.1', 'motes gold n=30', 'fade 0 t=.6', 'pose A Reach machine', 'snd HologramOn', 'wait .7', 'holo fuse fusion machine+0,-26 a=StarCannonTower b=NebulaBloomTower c=supernova_obliterator', 'cam machine A reach=2.4', 'wait 4.6', 'pose A', 'hop A', 'face A W', 'cam machine W A reach=2',
          A('happy', 'Warden! Look at this! Two towers can join their power!', 'Warden! Lihat ini! Dua tower bisa menggabungkan kekuatannya!'), 'walk W machine+-96,16 v=120', 'face W machine', W('happy', 'If it works, our defenses will be far stronger.', 'Kalau berhasil, pertahanan kita akan jauh lebih kuat.'), 'pose A Reach machine', 'light on machine c=f0c86a r=150', 'snd CelestialSwell', 'burst machine c=f0c86a n=50 v=200', 'card Card1 Card2 t=2.8', 'unholo fuse', 'pose A', 'fade 1 t=.4']),
      closing=[
          *CUT, 'put W desk+60,30', 'put A desk+-20,28', 'prop page Tablet on:A dx=18 dy=-26', 'pose A Hold', 'cam W A desk reach=2.1', 'motes gold n=30', *OPEN(.9), 'wait .6', A('surprised', 'Their notes stop halfway... but there’s a map of a lower level.', 'Catatan mereka berhenti di tengah jalan... tapi ada peta menuju lantai bawah.'), 'face W A', W('neutral', 'The deepest part of the laboratory.', 'Bagian terdalam laboratorium.'), A('neutral', 'And a garden. My family’s garden.', 'Dan sebuah kebun. Kebun keluargaku.'), 'unprop page', 'pose A', '&walk W desk+160,90 v=95', '&walk A desk+115,96 v=92', 'wait 1.6', 'fade 1 t=1.2'],
      cards=[('TOWER FUSION DISCOVERED', 'TOWER FUSION DITEMUKAN'), ('Two towers. One starlight.', 'Dua tower. Satu cahaya bintang.')], secured=('THE LABORATORY HELD', 'LABORATORIUM BERTAHAN'))

scene('3-3', 'THE NEBULA BLOOM PROMISE', 'JANJI NEBULA BLOOM',
      'A single seed survived in the old family garden. Warden and Astra promise to plant it at home.', 'Satu benih bertahan di kebun lama keluarga. Warden dan Astra berjanji menanamnya di rumah.',
      opening=[
          *BLACK, 'prop dry Withered GardenBloom#1+-120,60 scale=1.2 now=1', 'prop dry2 Withered GardenBloom#1+-70,84 now=1', 'put W dry+-130,40', 'put A dry+-90,36', 'cam W A dry reach=2', 'motes leaf', *OPEN(1.3), '&walk W dry+-84,30 v=70', 'walk A dry+-30,24 v=70', 'join', 'face A dry', 'pose A Kneel dry t=.9', 'pose A KneelReach dry', 'prop box SeedBoxClosed dry+8,10 scale=.9', 'snd RootsGrow', 'wait 1.1', 'prop box SeedBoxOpen', 'snd SeedChime', 'light seed box c=e9b8ff r=70 up=40', 'cam box A W reach=2.4', 'burst box c=e9b8ff n=20 v=60', 'wait 1.3', 'face W dry',
          A('happy', 'Warden, look! A Nebula Bloom seed!', 'Warden, lihat! Ini benih Nebula Bloom!'), W('happy', 'Your favorite flower?', 'Tanaman kesukaanmu?'), 'snd AstraChuckle', A('happy', 'Hehe, you still remember.', 'Hehe, kamu masih ingat.'), 'prop box SeedBoxClosed', 'unlight seed', 'unprop box', 'pose A', '&walk W post0 v=215', 'walk A post1 v=205', 'join'],
      closing=[
          *CUT, 'song StarlightPromise', 'put W GardenBloom#1+-150,60', 'put A GardenBloom#1+-40,66', 'cam W A reach=2.2', 'motes bloom n=60', 'light moon mid c=e9b8ff r=170', *OPEN(1.8), 'face W Up', 'wait 1.1', 'face W A', 'walk A W+64,2 v=58', 'face A W', 'prop box SeedBoxOpen on:A dx=20 dy=-30 scale=.85 glow=e9b8ff', 'pose A Hold', 'snd SeedChime', 'wait .8', 'cam box reach=2.7', 'wait 1.6', 'cam W A reach=2.4',
          A('tender', 'When all of this is over, let’s plant it at home, okay?', 'Kalau semuanya sudah berakhir, kita tanam ini di rumah, ya?'), W('tender', 'In the garden behind our house?', 'Di taman belakang rumah kita?'), A('happy', 'Yes. I want to watch it grow big.', 'Iya. Aku ingin melihatnya tumbuh besar.'), W('happy', 'Then it’s a promise. We’ll plant it together.', 'Kalau begitu, janji. Kita akan menanamnya bersama.'), 'snd AstraChuckle', A('teasing', 'Hehe... don’t you forget, okay?', 'Hehe... jangan sampai lupa, ya?'),
          'pose A Reach W', 'pose W Reach A', 'wait .7', 'prop box SeedBoxOpen on:W dx=20 dy=-30 scale=.85 glow=e9b8ff', 'pose A', 'pose W Hold', 'snd SeedChime', 'wait 1.1', 'prop box SeedBoxClosed', 'wait .4', 'pose W Stow', 'wait .5', 'unprop box', 'flag nebulaBloomSeedObtained', 'flag nebulaBloomPromiseMade', 'wait .5', 'pose W', 'meet', 'duo BothHands t=2', 'duo Beside t=2.2', 'duo off', 'cam W A GardenBloom#1 reach=1.6', '&walk W GardenBloom#1+-260,90 v=62', '&walk A GardenBloom#1+-214,96 v=62', 'wait 3', 'fade 1 t=1.8'],
      flags=['nebulaBloomSeedObtained', 'nebulaBloomPromiseMade'], secured=('THE GARDEN IS SAFE', 'KEBUN TELAH AMAN'))

scene('3-4', 'THE CELESTIAL BLOODLINE', 'GARIS DARAH CELESTIAL',
      'Astra’s family guarded the gates between worlds. Their last research was never finished.', 'Keluarga Astra menjaga gerbang antardunia. Penelitian terakhir mereka tidak pernah selesai.',
      opening=[
          *BLACK, 'prop machine TerminalOff post0+-70,-30 now=1 keep=1', 'put A machine+-50,50', 'put W machine+-96,56', 'cam W A machine reach=2', 'motes gold n=30', *OPEN(1.1), '&walk W machine+78,24 v=90', 'walk A machine+-30,16 v=70', 'join', 'face W machine', 'pose A Reach machine', 'wait .6', 'prop machine TerminalOn', 'light term machine c=6fd8a0 r=120', 'holo family tree machine+0,-22', 'cam machine W A reach=1.9', 'wait 3.9', 'hop A', A('surprised', 'So... my family were guardians of the Celestial?', 'Jadi... keluargaku adalah penjaga Celestial?'), W('worried', 'And they hid all of this from you?', 'Dan mereka menyembunyikan semua ini darimu?'), 'pose A Sad', 'wait .9', 'unholo family', 'pose A', '&walk W post0 v=130', 'walk A post1 v=130', 'join'],
      closing=[
          'cam W A machine reach=2', 'motes gold n=30', 'walk A machine+-30,16 v=100', 'face W machine', 'pose A Reach machine', 'holo gates gates machine+0,-22', 'wait 2', A('worried', 'Those born of the Celestial can move the dimensional gates.', 'Keturunan Celestial mampu memengaruhi gerbang dimensional.'), A('sad', 'My parents were studying something that threatened them. Then the records just... stop.', 'Orang tuaku meneliti sesuatu yang mengancam gerbang itu. Lalu catatannya... berhenti begitu saja.'), 'snd SignalCorruption', 'unholo gates', 'pose A Sad W', 'walk W machine+-84,20 v=90', 'face W A', W('neutral', 'No reason? No last entry?', 'Tanpa alasan? Tanpa catatan terakhir?'), A('worried', 'Nothing. Only the trail of the soldiers who came after. It leads to the King’s fortress.', 'Tidak ada. Hanya jejak pasukan yang datang setelahnya. Jejak itu menuju benteng King.'), W('neutral', 'Then that’s where we’re going.', 'Kalau begitu, ke sanalah kita pergi.'), 'pose A', 'look start', 'wait .5', 'fade 1 t=1.2'],
      comms=[(2, W('angry', 'The King’s troops! They want the research!', 'Pasukan King! Mereka mengincar penelitian itu!'))],
      secured=('THE RESEARCH IS SAFE', 'PENELITIAN TELAH AMAN'))

scene('3-5', 'THE VERDANT CROWN', 'MAHKOTA RIMBA',
      'The King keeps his silence about Astra’s parents, but gives up one name: Ace.', 'King bungkam soal orang tua Astra, tetapi menyebut satu nama: Ace.',
      opening=[
          *BLACK, 'put W KingThrone+-170,150', 'put A KingThrone+-215,160', 'boss King KingThrone+0,60 mode=Throne now=1', 'light hall KingThrone+0,40 c=6fd870 r=190', 'motes leaf', 'cam KingThrone KingStatue#1 reach=1.5', 'snd KingGrowl', *OPEN(1.5), 'wait .9', 'snd RootsGrow', 'shake .4 1.2', 'burst KingThrone c=9fe08a n=40 add=1', 'cam King reach=2.1', 'act King Rise t=1.8', 'go King KingThrone+-60,104 v=36 dir=Left', 'shake .3 .3', 'cam King W A reach=1.7', 'look King', B('King', 'That knowledge should have stayed buried.', 'Pengetahuan itu seharusnya tetap terkubur.', Voice='KingGrowl'), A('surprised', 'You know what happened to my parents?!', 'Kau tahu apa yang terjadi pada orang tuaku?!'), B('King', 'Some questions are safer left without answers.', 'Beberapa pertanyaan lebih aman dibiarkan tanpa jawaban.', Voice='KingGrowl'), 'walk W KingThrone+-158,120 v=110', 'pose W Guard King', W('angry', 'Then we’ll find the answers ourselves.', 'Kalau begitu, kami akan mencari jawabannya sendiri.'),
          'act King Command t=1.1 s=KingCommand', 'snd RootsGrow', 'shake .5 1', 'burst King c=9fe08a n=50 v=180', 'wait .6', 'unboss King', 'pose W', '&walk W post0 v=240', 'walk A post1 v=232', 'join'],
      closing=[
          *CUT, 'boss King fallen mode=Wounded now=1', 'put W King+-110,36', 'put A King+-154,48', 'look King', 'cam King W A reach=2', 'motes leaf', 'wait .4', *OPEN(1.2), 'snd KingDefeatGroan', 'wait .9', B('King', 'The hunt for her was never mine to command...', 'Perburuan terhadapnya tidak pernah berada di bawah perintahku...', Still=True), B('King', 'If you want to know the truth... find Ace, in Frostvoid.', 'Jika kau ingin mengetahui kebenarannya... temui Ace di Frostvoid.', Still=True), 'act King Collapse t=2.4 s=KingHurt', 'burst King c=9fe08a n=60 v=60 s=RootsGrow', 'wait .8',
          *CUT, 'unboss King now=1', 'song StarlightPromise', 'prop ship SkiffGrove end+-160,-70 scale=1.5 now=1', 'put W ship+-190,40', 'put A ship+-130,46', 'cam W A reach=2.2', *OPEN(1), 'wait .4', 'face A W', 'face W A', A('worried', 'Warden, do you still have the seed?', 'Warden, benihnya masih kamu simpan?'), 'pose W Stow', 'wait .5', 'pose W Hold', 'prop box SeedBoxOpen on:W dx=20 dy=-30 scale=.85 glow=e9b8ff', 'snd SeedChime', 'wait 1', W('tender', 'Of course. I haven’t forgotten our promise.', 'Tentu saja. Aku tidak lupa janji kita.'), 'hop A', A('happy', 'Good!', 'Bagus!'), 'prop box SeedBoxClosed', 'wait .3', 'pose W Stow', 'unprop box', 'wait .5', 'pose W', 'cam ship W A reach=1.8', '&walk W ship+-52,10 v=80', 'walk A ship+-20,16 v=86', 'join', 'light sail ship c=9fe08a r=150', 'snd CelestialSwell', 'wait .5', 'hide W', 'hide A', 'burst ship c=9fe08a n=60', 'unprop ship', 'snd CelestialRelease', 'flash .6 c=dfffd0', 'fade 1 t=1.3', 'card Card1 - t=3.4'],
      boss='KING', cards=[('CHAPTER 03 COMPLETE — AETHERGROVE', 'BAB 03 SELESAI — AETHERGROVE')], secured=('KING HAS FALLEN', 'KING TELAH TUMBANG'))

# ================================================================ CHAPTER 4 - FROSTVOID
scene('4-1', 'INTO THE FROZEN SILENCE', 'MENUJU KEHENINGAN BEKU',
      'Frostvoid is colder than anything Emberfall ever knew. Someone’s army passed this way.', 'Frostvoid jauh lebih dingin daripada apa pun di Emberfall. Sebuah pasukan pernah melintas di sini.',
      opening=[
          *BLACK, 'put W FrostCamp#1+-60,100', 'put A FrostCamp#1+30,104', 'cam W A FrostCamp#1 reach=1.9', 'motes snow n=70', 'snd BlizzardGust', *OPEN(1.4), 'face W Right', 'pose A Shiver', 'cam FrostCamp#2 W reach=1.3', 'wait 1.8', 'cam W A reach=2.2', 'face W A', 'snd AstraSigh', 'wait .6', 'walk W A+44,0 v=90', 'face W A', 'pose W Guard Right', 'snd BlizzardGust', 'wait 1.2', A('worried', 'I’m starting to miss the heat of Emberfall...', 'Aku mulai merindukan panasnya Emberfall...'), 'pose W', 'face W A', W('teasing', 'I never thought I’d hear you say that.', 'Aku tidak menyangka kamu akan mengatakan itu.'), 'pose W Laugh t=1 s=WardenChuckle', 'pose A', 'hop A', 'face A W', A('angry', 'Don’t laugh!', 'Jangan tertawa!'), 'pose W', 'wait .4', '&walk W post0 v=240', 'walk A post1 v=232', 'join'],
      closing=[
          *CUT, 'prop r1 Remains FrostCamp#3+-60,110 scale=1.2 now=1', 'prop r2 Remains FrostCamp#3+70,130 now=1', 'put W r1+-120,10', 'put A r1+-160,16', 'cam W A r1 r2 reach=1.8', 'motes snow n=60', 'snd BlizzardGust', *OPEN(.9), '&walk W r1+-40,14 v=80', 'walk A r1+-84,20 v=76', 'join', 'face W r1', 'pose W KneelReach r1', 'wait 1.2', W('neutral', 'This banner. The same troops that hunted you in the Tidelands.', 'Panji ini. Pasukan yang sama yang memburumu di Tidelands.'), A('worried', 'Then their command post must be deeper in the ice.', 'Berarti markas komando mereka ada lebih jauh di dalam wilayah es.'), 'pose W', 'face W A', W('neutral', 'We follow the tracks. Stay close to me.', 'Kita ikuti jejaknya. Tetap di dekatku.'), 'cam W A FrostCamp#3 reach=1.5', '&walk W r2+60,0 v=80', '&walk A r2+14,10 v=80', 'wait 2', 'fade 1 t=1.3'],
      secured=('THE PASS IS OURS', 'JALUR TELAH DIKUASAI'))

scene('4-2', 'THE FROZEN ARCHIVES', 'ARSIP YANG MEMBEKU',
      'Jack, the Queen and the King all sent their reports to one desk: Ace’s.', 'Jack, Queen, dan King mengirim laporan ke satu meja yang sama: milik Ace.',
      opening=[
          *BLACK, 'prop machine TerminalOff post0+-60,24 now=1 keep=1', 'prop gate Door0 machine+-170,-10 scale=1.1 now=1', 'put A machine+-60,50', 'put W machine+-100,54', 'cam W A machine gate reach=1.8', 'motes snow n=24', *OPEN(1.2), '&walk A machine+-32,14 v=70', 'walk W gate+30,30 v=80', 'face W gate', 'pose W ReachUp', 'join', 'snd IceBreak', 'pose A Reach machine', 'wait .7', 'prop machine TerminalOn', 'light term machine c=8fc8ff r=110', 'holo rec record machine+-104,150', 'wait 1.3', 'pose W', 'face W machine', LOG('...patrol lost. Command, please respond...', '...patroli hilang. Pusat komando, harap jawab...'), 'unholo rec', A('neutral', 'It still works. Give me time to copy everything.', 'Masih berfungsi. Beri aku waktu untuk menyalin semuanya.'), W('neutral', 'The door won’t hold forever. Make it quick.', 'Pintunya tidak akan bertahan lama. Cepat, ya.'), 'pose A', '&walk W post0 v=130', 'walk A post1 v=130', 'join'],
      closing=[
          'cam W A machine reach=2', 'motes snow n=24', 'walk A machine+-32,14 v=100', 'face W machine', 'pose A Reach machine', 'holo net web machine+-170,170 ring=Jack,Queen,King mid=Ace tint=bfd8ff', 'cam machine W A reach=1.8', 'wait 3', LOG('Emberfall reports. Tidelands reports. Aethergrove reports. All to Commander Ace.', 'Laporan Emberfall. Laporan Tidelands. Laporan Aethergrove. Semua untuk Komandan Ace.'), W('angry', 'So Ace is the one behind everything?', 'Jadi Ace yang mengendalikan semuanya?'), 'pose A', 'face A W', A('worried', 'At least... that’s what this data says.', 'Setidaknya... itu yang ditunjukkan data ini.'), 'unholo net', 'wait .6', 'fade 1 t=1.2'],
      comms=[(1, A('neutral', 'Download started. Please don’t let them freeze my fingers.', 'Pengunduhan dimulai. Tolong jangan biarkan jariku membeku.'))],
      objective=('ARCHIVE DOWNLOAD', 'UNDUHAN ARSIP'), secured=('DATA RECOVERED', 'DATA BERHASIL DIAMANKAN'))

scene('4-3', 'THE BROKEN SANCTUARY', 'TEMPAT SUCI YANG HANCUR',
      'In a ruined sanctuary Astra asks the question she has been afraid of.', 'Di tempat suci yang hancur, Astra menanyakan hal yang selama ini ia takutkan.',
      opening=[
          *BLACK, 'put W CityIceStatue#1+-130,120', 'put A CityIceStatue#1+-90,116', 'cam W A CityIceStatue#1 reach=1.8', 'motes snow n=40', 'snd BlizzardGust', *OPEN(1.4), 'walk A CityIceStatue#1+-10,96 v=68', 'face A CityIceStatue#1', 'pose A ReachUp', 'prop sign EmblemGuardian CityIceStatue#1+0,-70 hang=1 scale=1.1 glow=8fe6ff', 'snd StoryChime', 'wait 1.3', 'face W A', 'walk W CityIceStatue#1+-60,110 v=80', 'pose A', A('worried', 'This place... was once used to guard the dimensional gates.', 'Tempat ini... pernah digunakan untuk menjaga gerbang dimensi.'), 'wait .4', 'unprop sign', '&walk W post0 v=240', 'walk A post1 v=232', 'join'],
      closing=[
          *CUT, 'song StarlightPromise', 'put W CityIceStatue#1+-90,130', 'put A CityIceStatue#1+10,130', 'cam W A reach=2.3', 'motes snow n=36', 'light cold mid c=bfe0ff r=150', *OPEN(1.6), 'face W A', 'pose A Sad Right', 'snd AstraSigh', 'wait 1.2', A('sad', 'What if all of this is happening because of me?', 'Bagaimana kalau semua ini terjadi karena aku?'), 'wait .8', 'walk W A+-66,0 v=56', 'face W A', W('tender', 'We don’t choose our past.', 'Kita tidak memilih masa lalu kita.'), 'face A W', 'pose A', W('tender', 'But we can still choose our future.', 'Tapi kita masih bisa memilih masa depan kita.'), A('tearsmile', 'Even our garden?', 'Termasuk taman kita?'), W('happy', 'Especially our garden.', 'Terutama taman kita.'), 'meet', 'duo BothHands t=2.4', 'snd AstraChuckle', 'wait .8', 'fade 1 t=1.8'],
      secured=('THE SANCTUARY STANDS', 'TEMPAT SUCI BERTAHAN'))

scene('4-4', 'THE ACE’S GAMBIT', 'PERTARUHAN SANG ACE',
      'Ace throws a whole army at the fortress gate. Behind it, the Rift hums.', 'Ace mengerahkan seluruh pasukannya di gerbang benteng. Di baliknya, Rift berdengung.',
      opening=[
          *BLACK, 'prop gate Door0 start+90,170 scale=1.5 now=1', 'put W gate+230,110', 'put A gate+276,118', 'cam gate W A reach=1.5', 'motes snow n=60', 'snd BlizzardGust', *OPEN(1.1), '&walk W gate+190,96 v=80', 'walk A gate+236,104 v=80', 'join', 'look gate', 'wait .5', 'open gate', 'light dark gate c=8a5cff r=130', 'mob a1 Rimeling gate gate+64,66', 'wait .35', 'mob a2 GlacierFang gate gate+20,100', 'wait .35', 'mob a3 Rimeling gate gate+100,40', 'wait .35', 'mob a4 IceboundWarden gate gate+110,96', 'snd AceRoar', 'shake .4 .8', 'wait 1', 'pose W Guard gate', W('angry', 'He’s sending everything he has.', 'Dia mengerahkan semua pasukannya.'), A('neutral', 'Then this is his last wall.', 'Berarti ini pertahanan terakhirnya.'), 'cam ObsTelescope#2 ObsArmillary#2 ObsArmillary#3 reach=1.2', 'wait 1.9', 'mobs off', 'pose W', *CUT, 'put W post0', 'put A post1', 'cam W A reach=1.9', *OPEN(.6), 'wait .3'],
      closing=[
          *CUT, 'prop gate Door4 start+90,170 scale=1.5 now=1', 'put W gate+120,90', 'put A gate+74,84', 'cam gate W A reach=1.9', 'motes snow n=50', *OPEN(.9), 'face A gate', 'pose A HoldUp', 'light rift gate c=8a3bd0 r=150', 'snd RiftHum', 'burst gate c=c79bff n=40', 'wait 1.5', 'pose A', 'face A W', 'face W A', A('worried', 'Warden... this energy is the same as the portal that took us to the Tidelands.', 'Warden... energi ini sama seperti portal yang membawa kita ke Tidelands.'), W('neutral', 'Then we’re close to the answer.', 'Berarti kita sudah dekat dengan jawabannya.'), 'look gate', 'cam gate reach=2.2', '&walk A gate+16,44 v=60', '&walk W gate+56,50 v=60', 'wait 1.6', 'fade 1 t=1.3'],
      secured=('THE GATE HAS FALLEN', 'GERBANG TELAH RUNTUH'))

scene('4-5', 'THE FALSE SOVEREIGN', 'PENGUASA PALSU',
      'Ace falls, and somebody applauds.', 'Ace tumbang, dan seseorang bertepuk tangan.',
      opening=[
          *BLACK, 'boss Ace KeepStatue#1+165,60 mode=Throne now=1', 'put W Ace+-150,120', 'put A Ace+-196,130', 'light hall Ace c=8fb8ff r=200', 'motes snow n=40', 'cam KeepStatue#1 KeepStatue#2 KeepSpire#2 reach=1.4', 'snd AceBreath', *OPEN(1.6), 'wait 1.2', 'cam Ace reach=2.3', 'act Ace Rise t=1.8', 'snd IceBreak', 'burst Ace c=bfe0ff n=46 v=190', 'shake .35 .6', 'go Ace KeepStatue#1+150,104 v=34 dir=Down', 'cam Ace W A reach=1.8', 'look Ace', B('Ace', 'You have come too far.', 'Kalian sudah melangkah terlalu jauh.', Voice='AceBreath'), 'walk W Ace+-120,60 v=110', 'pose W Guard Ace', W('angry', 'You’re the one who ordered every one of those attacks?!', 'Kau yang memerintahkan semua serangan itu?!'), B('Ace', 'You do not understand what you are disturbing.', 'Kalian tidak memahami apa yang sedang kalian ganggu.', Voice='AceHum'), 'act Ace Command t=1.1 s=AceRoar', 'snd BlizzardGust', 'flash .6 c=dff0ff', 'burst Ace c=ffffff n=60 v=220', 'wait .4', 'unboss Ace', 'pose W', '&walk W post0 v=240', 'walk A post1 v=232', 'join'],
      closing=[
          *CUT, 'song none', 'boss Ace @800,610 mode=Wounded now=1', 'put W Ace+-110,40', 'put A Ace+-154,50', 'look Ace', 'cam Ace W A reach=2', 'motes snow n=36', 'wait .4', *OPEN(1.2), 'snd AceDefeatGroan', 'wait 1', 'act Ace Collapse t=2.5 s=AceHurt', 'burst Ace c=bfe0ff n=60 v=70 s=IceBreak', 'wait .9', 'face A W', 'face W A', A('worried', 'Is it... really over?', 'Apa... semuanya sudah selesai?'), W('tender', 'Yes. It’s over, Astra.', 'Ya. Semuanya sudah selesai, Astra.'), 'wait .9',
          'snd SlowClap', 'wait 1.3', 'hop A', 'look Ace+260,-40', 'snd SlowClap', 'wait 1.1', 'snd JokerChuckle', 'cam Ace+250,-30 reach=2.2', 'light dark Ace+250,-30 c=8a3bd0 r=130', 'boss Joker Ace+250,10 mode=Clap dir=Left', 'wait 1.4', 'snd SlowClap', 'wait 1', 'cam Joker W A reach=1.7', B('Joker', 'Magnificent! You even managed to defeat Ace.', 'Luar biasa! Kalian bahkan berhasil mengalahkan Ace.', Voice='JokerClapLaugh'), 'walk W A+50,-6 v=120', 'pose W Guard Joker', W('angry', 'Who are you?!', 'Siapa kau?!'), 'act Joker Bow t=2.2 s=CloakBow', B('Joker', 'Me? Hahaha... just someone who has been waiting for you a very long time.', 'Aku? Hahaha... hanya seseorang yang sudah lama menunggu kalian.', Voice='JokerLaughShort'),
          'holo web web Joker+190,40 ring=Jack,Queen,King,Ace mid=Joker tint=e79cff', 'cam Joker web W A reach=1.5', 'wait 3', 'act Joker Mock', B('Joker', 'Jack pushed you out. The Queen pointed the way. The King, poor fool, sent you on.', 'Jack mengusir kalian. Queen menunjukkan arah. King yang malang mengantar kalian ke sini.', Voice='JokerGiggle'), B('Joker', 'And every step since Emberfall brought her closer to the Celestial Nexus.', 'Dan setiap langkah sejak Emberfall membawanya semakin dekat ke Celestial Nexus.', Voice='JokerChuckle'), 'unholo web', A('angry', 'So... all this time, we were only following your plan?', 'Jadi... selama ini kami hanya mengikuti rencanamu?'), B('Joker', 'Exactly! And you played your parts beautifully!', 'Tepat sekali! Dan kalian melakukannya dengan sangat baik!', Voice='JokerLaughMedium'),
          'act Joker Clap t=1.3 s=SlowClap', 'act Joker LongLaugh s=JokerLaughLong', 'shake .5 1.6', 'vortex nexus Joker+250,-60 r=180 rate=1 kind=gold s=RiftCharge', 'cam Joker nexus W A reach=1.2', 'snd GateOpen', 'wait 2.6', 'snd JokerLaughManiac', 'go Joker nexus+-70,80 v=90', 'act Joker Vanish t=1 s=Teleport', 'unboss Joker now=1', 'wait .8', 'pose W', 'face A W', 'face W nexus', 'wait .6', 'fade 1 t=1.2', 'mark', *BLACK, 'card Card1 Card2 t=4'],
      boss='ACE', reveal=True, flags=['jokerRevealed'], cards=[('CHAPTER 5 — CELESTIAL NEXUS UNLOCKED', 'BAB 5 — CELESTIAL NEXUS TERBUKA'), ('The road does not end here.', 'Perjalanan belum berakhir di sini.')], secured=('ACE HAS FALLEN', 'ACE TELAH TUMBANG'))

# ================================================================ CHAPTER 5 - CELESTIAL NEXUS
scene('5-1', 'BEYOND THE LAST GATE', 'DI BALIK GERBANG TERAKHIR',
      'The Nexus is tied to every world there is.', 'Nexus terhubung dengan semua dunia.',
      opening=[
          *BLACK, 'hide W', 'hide A', 'vortex gate GatePortal#1+-30,-30 r=84 flat=1.2 kind=gold', 'cam gate reach=1.8', 'motes void n=60', *OPEN(1.6), 'wait .5', 'from W gate GatePortal#1+40,90', 'from A gate GatePortal#1+84,80', 'unvortex gate', 'look GateRing#1', 'cam W A GateRing#1 GatePylon#1 GatePortal#2 reach=1.05', 'snd CelestialSwell', 'wait 3', 'cam W A reach=2', A('surprised', 'So... this is where it was all leading.', 'Jadi... inilah tujuan sebenarnya.'), 'face W A', W('angry', 'If the Joker is here, we’ll stop him.', 'Kalau Joker berada di sini, kita akan menghentikannya.'), '&walk W post0 v=240', 'walk A post1 v=232', 'join'],
      closing=[
          *CUT, 'put W GateRing#2+-120,90', 'put A GateRing#2+-70,96', 'cam W A GateRing#2 reach=1.8', 'motes void n=50', *OPEN(.9), 'walk A GateRing#2+-16,90 v=70', 'face A GateRing#2', 'pose A ReachUp', 'holo gates gates GateRing#2+0,10', 'wait 2.8', A('worried', 'These gates are joined to so many dimensions. To every world.', 'Gerbang-gerbang ini terhubung ke banyak dimensi. Ke semua dunia.'), 'face W A', W('worried', 'And if they all open?', 'Kalau semuanya terbuka?'), 'pose A', 'face A W', A('worried', 'Then what happened to Emberfall happens everywhere.', 'Maka yang terjadi pada Emberfall akan terjadi di mana-mana.'), 'unholo gates', 'wait .5', 'fade 1 t=1.2'],
      secured=('THE FIRST GATE HOLDS', 'GERBANG PERTAMA BERTAHAN'))

scene('5-2', 'THE SHATTERED CONSTELLATION', 'RASI BINTANG YANG PECAH',
      'The Joker plays with his guests while the old seal gives way.', 'Joker mempermainkan tamunya sementara segel lama mulai runtuh.',
      opening=[
          *BLACK, 'put W CityNexStatue#2+-60,130', 'put A CityNexStatue#2+-14,136', 'cam W A CityNexStatue#1 CityNexStatue#2 reach=1.5', 'motes void n=50', *OPEN(1.2), 'wait .4', 'snd JokerLaughSinister', 'hop A', 'boss Joker CityNexStatue#2+150,40 id=ghost ghost=b48cff scale=1.45 mode=Smirk', 'light g ghost c=8a3bd0 r=170', 'shake .3 .7', 'look ghost', 'wait 1.6', 'cam ghost W A reach=1.7', B('Joker', 'All this way? Hahaha! Don’t disappoint me now!', 'Sudah sejauh ini? Hahaha! Jangan mengecewakanku sekarang!', Voice='JokerLaughMedium'), 'act ghost LongLaugh s=JokerLaughManiac', 'wait 1.8', 'pose W Guard ghost', W('angry', 'It’s only a projection. Save your strength for the real one.', 'Itu hanya proyeksi. Simpan tenagamu untuk yang asli.'), 'act ghost Mock t=1 s=JokerScoff', 'unboss ghost', 'unlight g', 'pose W', '&walk W post0 v=240', 'walk A post1 v=232', 'join'],
      closing=[
          *CUT, 'put W CityNexStatue#1+-150,120', 'put A CityNexStatue#1+-100,124', 'cam W A CityNexStatue#1 reach=1.8', 'motes void n=50', *OPEN(.9), 'holo seal seal CityNexWell+120,10 s=CelestialSwell', 'look CityNexStatue#1', 'wait 2', 'crack seal', 'wait 1.6', A('surprised', 'The Celestial seal... it’s breaking apart.', 'Segel Celestial... mulai runtuh.'), 'face W A', W('neutral', 'Where is it controlled from?', 'Dari mana segel itu dikendalikan?'), A('neutral', 'The control center, at the middle of the gates. We have to hurry.', 'Pusat kendali, di tengah semua gerbang. Kita harus cepat.'), 'unholo seal', 'fade 1 t=1.2'],
      comms=[(2, B('Joker', 'More guests! I do love a full house.', 'Tamu lagi! Aku suka pertunjukan yang penuh penonton.')), (14, B('Joker', 'Still standing? How delightful.', 'Masih bertahan? Menyenangkan sekali.'))],
      secured=('THE ROAD IS OPEN', 'JALAN TELAH TERBUKA'))

scene('5-3', 'THE LAST SANCTUARY', 'TEMPAT SUCI TERAKHIR',
      'There is a way to close the gates forever. Astra keeps part of it to herself.', 'Ada cara menutup gerbang selamanya. Astra menyimpan sebagian jawabannya sendiri.',
      opening=[
          *BLACK, 'prop machine TerminalOff post0+-64,20 now=1 keep=1', 'put A machine+-60,50', 'put W machine+-104,54', 'cam W A machine reach=2', 'motes gold n=40', *OPEN(1.3), '&walk W machine+-80,20 v=70', 'walk A machine+-32,14 v=66', 'join', 'pose A Reach machine', 'wait .7', 'prop machine TerminalOn', 'light term machine c=f0c86a r=130', 'holo gates gates machine+-170,180', 'cam machine W A reach=1.8', 'wait 3', A('surprised', 'Every gate there is... and my family’s research.', 'Semua gerbang yang ada... dan penelitian keluargaku.'), A('neutral', 'They can be closed for good. But it takes an enormous amount of Celestial energy.', 'Semuanya bisa ditutup selamanya. Tapi butuh energi Celestial yang sangat besar.'), 'face W A', W('neutral', 'Find out how. I’ll hold them here.', 'Cari tahu caranya. Aku akan menahan mereka di sini.'), 'unholo gates', 'pose A', '&walk W post0 v=130', 'walk A post1 v=130', 'join'],
      closing=[
          *CUT, 'song StarlightPromise', 'unprop machine', 'put W RingOrbital#1+-60,150', 'put A RingOrbital#1+10,150', 'cam W A reach=2.3', 'motes gold n=46', 'light soft mid c=f6e2a8 r=150', *OPEN(1.8), 'face W Up', 'pose A Sad Right', 'wait 1.6', W('happy', 'When this is all over, we’re going home.', 'Setelah semua ini selesai, kita pulang.'), 'wait .9', A('sad', 'Yes...', 'Iya...'), 'face W A', W('worried', 'You don’t sound sure.', 'Kamu terdengar tidak yakin.'), 'pose A', 'face A W', 'wait .5', A('tender', 'I just... want to remember this moment.', 'Aku hanya... ingin mengingat momen ini.'), 'meet', 'duo BothHands t=1.4', 'duo Beside t=2.2', 'cam W A reach=2.7', 'duo BothHands t=3.2', 'snd AstraSigh', 'wait 1', 'fade 1 t=2.2'],
      comms=[(1, A('neutral', 'Reading the mechanism. It’s older than anything I’ve studied.', 'Sedang membaca mekanismenya. Ini lebih tua dari apa pun yang pernah kupelajari.')), (14, A('worried', 'I... think I understand how it works now.', 'Aku... sepertinya sudah mengerti cara kerjanya.'))],
      objective=('GATE ANALYSIS', 'ANALISIS GERBANG'), secured=('THE SANCTUARY HOLDS', 'TEMPAT SUCI BERTAHAN'))

scene('5-4', 'THE JOKER’S MASQUERADE', 'PESTA TOPENG SANG JOKER',
      'The Joker dresses the Rift in the faces of the fallen. They are only echoes.', 'Joker memberi Rift wajah mereka yang telah tumbang. Semuanya hanya gema.',
      opening=[
          *BLACK, 'boss Joker HeartReactor#1+0,110 mode=Smirk now=1', 'put W Joker+-210,40', 'put A Joker+-254,50', 'cam Joker reach=2', 'motes void n=60', *OPEN(1.2), 'snd JokerLaughSinister', 'wait 1.2', 'look Joker', 'cam Joker W A reach=1.6', B('Joker', 'What do you say we relive those lovely memories of yours?', 'Bagaimana kalau kita mengulang kenangan indah kalian?', Voice='JokerChuckle'), 'act Joker LongLaugh s=JokerLaughLong', 'boss Queen Joker+-110,64 id=e2 ghost=8fd0ff scale=.9', 'burst e2 c=c79bff n=24 s=RiftOpen', 'wait .5', 'boss King Joker+150,70 id=e3 ghost=dcffc0 scale=.9', 'burst e3 c=c79bff n=24', 'wait .5', 'boss Ace Joker+34,120 id=e4 ghost=b8c8ff scale=.9', 'wait .5', 'boss Jack Joker+250,20 id=e1', 'burst e1 c=c79bff n=24', 'burst e4 c=c79bff n=24 s=RiftOpen', 'cam Joker e1 e2 e3 W reach=1.3', 'shake .4 .8', 'wait 1.5', A('worried', 'Those aren’t them. They’re only echoes, made of Rift energy.', 'Itu bukan mereka. Hanya gema dari energi Rift.'), 'pose W Guard Joker', W('angry', 'Jack died in Emberfall. Whatever wears his face can fall too.', 'Jack sudah mati di Emberfall. Apa pun yang memakai wajahnya juga bisa tumbang.'), 'snd JokerGiggle', 'unboss e1', 'unboss e2', 'unboss e3', 'unboss e4', 'act Joker Vanish t=1 s=Teleport', 'unboss Joker now=1', 'pose W', '&walk W post0 v=240', 'walk A post1 v=232', 'join'],
      closing=[
          *CUT, 'boss Joker HeartReactor#1+40,110 mode=Angry now=1', 'put W Joker+-200,40', 'put A Joker+-244,50', 'look Joker', 'cam Joker W A reach=1.8', 'motes void n=60', *OPEN(.8), 'snd JokerGrowl', 'wait 1.4', 'cam Joker reach=2.4', 'act Joker Rage s=JokerFuriousRoar', 'shake 1 1.5', 'flash .5 c=c46bff', 'burst Joker c=e79cff n=70 v=260', 'wait 1', B('Joker', 'ENOUGH!', 'CUKUP!', Voice='JokerAngryRoar', Still=True), 'act Joker Vanish t=1 s=Teleport', 'unboss Joker now=1', 'cam W A reach=2', 'face A W', 'face W A', W('neutral', 'He’s running to the heart of the gates.', 'Dia mundur ke inti gerbang.'), A('neutral', 'Then that’s where it ends.', 'Maka di sanalah semuanya berakhir.'), 'wait .5', 'fade 1 t=1.2'],
      echoes={'W6': 'Jack', 'W12': 'Queen', 'W18': 'King', 'W24': 'Ace'}, label=('RIFT ECHO', 'GEMA RIFT'), secured=('THE MASKS ARE BROKEN', 'TOPENG TELAH HANCUR'))

scene('5-5', 'THE LAST STARLIGHT', 'THE LAST STARLIGHT',
      'The last gate closes. A promise is kept.', 'Gerbang terakhir tertutup. Sebuah janji ditepati.',
      opening=[
          *BLACK, 'vortex core CourtCards#2+170,40 r=165 kind=gold s=RiftCharge rate=4', 'boss Joker core+0,170 dir=Up now=1', 'put W Joker+-60,170', 'put A Joker+-12,180', 'look Joker', 'cam core W A reach=1.15', 'motes void n=70', 'snd CelestialSwell', *OPEN(2), '&walk W Joker+-50,130 v=46', 'walk A Joker+0,138 v=46', 'join', 'look Joker', 'cam Joker W A reach=1.9', 'wait 1', 'turn Joker Left', 'wait .7', 'turn Joker Down', 'act Joker Smirk s=JokerChuckle', 'wait 1.2', 'act Joker Bow t=2.8 s=CloakBow', 'act Joker LongLaugh s=JokerLaughLong', 'shake .4 1', 'wait 1.8', 'act Joker Smirk', B('Joker', 'Welcome to the end of the show!', 'Selamat datang di akhir pertunjukan!', Voice='JokerLaughMedium'), 'pose W Guard Joker', W('angry', 'Your show ends here.', 'Pertunjukanmu selesai di sini.'), B('Joker', 'Hahaha! Then... let us see who laughs last!', 'Hahaha! Kalau begitu... mari kita lihat siapa yang tertawa terakhir!', Voice='JokerLaughManiac'),
          'act Joker Rage s=JokerAngryRoar', 'shake .7 1', 'flash .5 c=c46bff', 'wait .9', 'act Joker Vanish t=1 s=Teleport', 'unboss Joker now=1', 'unvortex core', 'pose W', '&walk W post0 v=240', 'walk A post1 v=232', 'join'],
      closing=[
          # the Joker's end
          *CUT, 'song none', 'boss Joker fallen mode=Wounded now=1', 'put W Joker+-120,40', 'put A Joker+-164,50', 'look Joker', 'cam Joker W A reach=2', 'motes void n=50', 'wait .5', *OPEN(1.2), 'snd JokerDefeatGroan', 'wait 1.1', B('Joker', 'Haha... the curtain falls... but the stage... falls with it...', 'Haha... tirai telah turun... tapi panggungnya... ikut runtuh...', Still=True, Voice='JokerChuckle'), 'act Joker Collapse t=2.6', 'burst Joker c=e79cff n=70 v=80 s=RiftClose', 'wait .6', 'unboss Joker now=1', 'shake .8 2', 'snd SealCrack', 'flash .6 c=fff2c0', 'wait 1.4',
          # the core
          *CUT, 'vortex core CourtCards#2+170,40 r=170 kind=gold rate=6 wild=2 s=GateOpen', 'prop machine TerminalOn core+-70,205 now=1', 'put A machine+42,14', 'put W machine+120,30', 'cam core machine W A reach=1.2', 'light c core c=fff2c0 r=260 up=0', 'shake .5 2', *OPEN(1), 'wait .8', 'cam A machine W reach=2.1', 'pose A Reach machine', 'snd HologramOn', 'holo seal seal machine+0,-30', 'wait 1.5', 'crack seal', 'face W A', 'wait 1', W('worried', 'Astra? What does it say?', 'Astra? Apa yang tertulis di sana?'), 'pose A Sad', 'song LastGoodbye', 'wait 1.2', A('sad', 'It needs a living Celestial light. Nothing else will close it.', 'Gerbang ini membutuhkan cahaya Celestial yang hidup. Tidak ada cara lain untuk menutupnya.'), 'unholo seal', 'walk W A+60,4 v=130', 'face W A', 'face A W',
          W('worried', 'No... there has to be another way!', 'Tidak... pasti ada cara lain!'), A('sad', 'We’ve looked for every way, Warden.', 'Kita sudah mencari semua cara, Warden.'), W('angry', 'We promised we’d go home together!', 'Kita berjanji akan pulang bersama!'), A('sad', 'I know...', 'Aku tahu...'), 'snd WardenDistress', W('sad', 'Then what about our garden?!', 'Lalu bagaimana dengan taman kita?!'),
          'unprop machine', 'pose A', 'wait .8', 'meet', 'cam W A reach=2.6', 'duo BothHands t=1.8', 'snd AstraCry', A('tearsmile', 'You still have the seed, don’t you?', 'Kamu masih menyimpan benih itu, kan?'), W('tears', 'Astra... don’t...', 'Astra... jangan...'), A('tearsmile', 'Then please plant it for me, okay?', 'Kalau begitu, tolong tanamkan untukku, ya?'),
          # the last embrace: long and quiet
          'snd WardenCry', 'wait .6', 'duo Hug t=2.2', 'light love mid c=fff2c0 r=110 t=5', 'motes gold n=60', 'cam W A reach=2.9', 'wait 2.4', 'duo HugTight t=3.4', 'cam W+-30,0 A reach=2.9', 'wait 2.2', 'cam W A+30,0 reach=2.9', 'burst mid c=fff2c0 n=30 v=40 life=2', 'wait 2.6', 'snd AstraSigh',
          # the sacrifice
          'duo BothHands t=1.4', 'duo off', 'unlight love', 'light her A c=fff2c0 r=120 up=34', 'pose A Cast', 'snd CelestialSwell', 'pose W Reach A', 'wait 1', 'cam W A core reach=1.5', 'carry W core+330,230 t=2', 'burst W c=fff2c0 n=40 s=CelestialRelease', 'face W A', 'snd WardenDistress', 'wait .3', '&walk A core+0,150 v=60', 'walk W W+-90,-20 v=170', 'light wall W+-70,-10 c=fff2c0 r=90', 'pose W Reach A', 'join', 'face A W', 'cam A W reach=1.9', 'wait 1', A('tearsmile', 'Go home, Warden.', 'Pulanglah, Warden.'), 'face A Up', 'pose A CastUp', 'snd CelestialSwell', 'light her A c=fff6dc r=200 up=34 t=2', 'cam A core reach=1.6', 'burst A c=fff2c0 n=60 v=120 life=2', 'shake .4 3', 'size core 110 rate=.5 wild=4', 'wait 2.6', 'pose W Kneel A', 'light her A c=ffffff r=320 up=34 t=2', 'size core 40 rate=.7', 'snd GateImplode', 'burst A c=ffffff n=90 v=220 life=2', 'wait 2', 'fade 1 t=2.6 c=fffaf0', 'hide A', 'unlight her', 'unlight c', 'unlight wall', 'unvortex core s=CelestialRelease', 'wait 1.2', 'cam W core+0,150 reach=2', 'fade 0 t=2.6 c=fffaf0', 'motes gold n=34', 'wait 1.8', 'pose W Cry', 'snd WardenCry', 'wait 3', W('tears', '...Astra?', '...Astra?'), 'wait 2.4', 'fade 1 t=2.4 c=000000', 'wait .6', 'card Card1 - t=4',
          # ======== epilogue
          'mark', *BLACK, 'song GardenOfStarlight', 'garden', 'snd GardenWind', 'card Card4 - t=3.2', 'gcam 500 420 1.45 now=1', 'fade 0 t=3', 'wait 2.2', 'gcam 1000 470 1.15 rate=.32 t=5', 'gwalk 820 618', '&gwalk 1080 606', 'gcam 1080 490 1.5 rate=.45 t=3', 'join', 'gwalk 1140 520', 'gcam 1170 480 1.9 rate=.5', 'gface Right', 'wait 1.4', 'gpose Kneel t=1.4', 'snd WardenSigh', 'gpose KneelReach t=.6', 'glay', 'wait 1.4', 'gpose Kneel',
          ('WardenOlder', 'tender', 'Look, Astra...', 'Lihat, Astra...', {}), 'gcam 1250 350 1.35 rate=.5 t=3.6', ('WardenOlder', 'neutral', 'You said you wanted to watch it grow big.', 'Kamu bilang ingin melihatnya tumbuh besar.', {}), ('WardenOlder', 'tender', 'Now... the whole garden is full.', 'Sekarang... seluruh taman ini sudah penuh.', {}), 'gcam 1170 480 2 rate=.5 t=1.8', 'gpose KneelReach t=1.8', ('WardenOlder', 'sad', 'I’m sorry I was late to keep our promise.', 'Maaf aku terlambat menepati janji kita.', {}), 'gpose Kneel', 'snd GardenWind', 'wait 4.5', ('WardenOlder', 'tears', 'I miss you.', 'Aku merindukanmu.', {}),
          'wait 2.2', 'gcam 1000 470 1 rate=.22 t=6', 'gcam 900 -560 1 rate=.2', '&gstar 7', 'snd GardenWind', 'wait 8', 'card Card1 Card2 t=6', 'wait .6', 'card Card3 - t=4', 'fade 1 t=2.4'],
      boss='JOKER', solemn=True, flags=['jokerDefeated', 'epilogueUnlocked'], cards=[('THE LAST STARLIGHT', 'THE LAST STARLIGHT'), ('Some promises bloom, even after the last goodbye.', 'Ada janji yang tetap mekar, bahkan setelah perpisahan terakhir.'), ('THE END', 'TAMAT'), ('Years later. Emberfall.', 'Beberapa tahun kemudian. Emberfall.')], secured=('JOKER HAS FALLEN', 'JOKER TELAH TUMBANG'))

CHAPTERS = {2: ('Tidelands', 'tidelands'), 3: ('Aethergrove', 'aethergrove'), 4: ('Frostvoid', 'frostvoid'), 5: ('Celestial Nexus', 'nexus')}
CATEGORY = {2: ('Tidelands Chronicles', 'Kronik Tidelands'), 3: ('Aethergrove Chronicles', 'Kronik Aethergrove'), 4: ('Frostvoid Chronicles', 'Kronik Frostvoid'), 5: ('Nexus Chronicles', 'Kronik Nexus')}
SECTION = {'opening': 'Lines', 'event': 'Lines', 'closing': 'Cinematic'}
TITLES = {'Queen': ('The Drowned Sovereign', 'Ratu yang Tenggelam'), 'King': ('The Conqueror', 'Sang Penakluk'), 'Ace': ('The Frost Executioner', 'Algojo Es'), 'Joker': ('The Final Conductor', 'Dirigen Terakhir'), 'WardenOlder': ('Keeper of the garden', 'Penjaga taman')}


def slug(level): c, n = map(int, level.split('-')); return f'{CHAPTERS[c][1]}_{c:02d}_{n:02d}'


def stage_name(t): return t.title().replace('’S', '’s').replace(' The ', ' the ').replace(' Of ', ' of ').replace(' Di ', ' di ').replace(' Yang ', ' yang ')


def steps(items, lines, idn, key):
    """Strings stay steps; each run of spoken lines becomes one 'say n'."""
    out, run = [], 0
    for it in items:
        if isinstance(it, str):
            if run: out.append(f'say {run}'); run = 0
            out.append(it); continue
        who, ex, en, ind, opt = it; lines.append({'Speaker': who, 'Expression': ex, 'Text': en, **opt}); idn[f'{key}_{len(lines):02d}'] = ind; run += 1
    if run: out.append(f'say {run}')
    return out


def build():
    scenes, idn = {}, {}
    for level, d in SCENES.items():
        ch = int(level[0]); k = f'story.{slug(level)}'; lines, cine, comms = [], [], []
        opening = steps(d['opening'], lines, idn, k + '.lines'); script = {'Opening': opening}
        if d['event']: e = d['event']; first = len(lines); script['Event'] = {'Before': e['before'], 'Flag': e['flag'], 'From': first, 'Steps': steps(e['steps'], lines, idn, k + '.lines')}
        script['Closing'] = steps(d['closing'], cine, idn, k + '.cinematic')
        for n, (wave, line) in enumerate(d['comms'], 1): comms.append({'Wave': wave, 'Speaker': line[0], 'Expression': line[1], 'Text': line[2]}); idn[f'{k}.comms_{n:02d}'] = line[3]
        x = d['extra']; place = CHAPTERS[ch][0]
        s = {'Kind': 'Mission', 'Level': level, 'Chapter': ch, 'Title': d['title'][0], 'Subtitle': place, 'RecordTitle': f"{level}  -  {stage_name(d['title'][0])}", 'RecordSummary': d['summary'][0], 'Category': CATEGORY[ch][0], 'StartBanner': 'MISSION START',
             'StageClear': 'STAGE CLEAR', 'Secured': x['secured'][0], 'Finale': 'chapter', 'Lines': lines, 'Shield': [], 'Comms': comms, 'Cinematic': cine, 'Ending': [], 'Script': script}
        idn.update({f'{k}.title': d['title'][1], f'{k}.subtitle': place, f'{k}.recordTitle': f"{level}  -  {stage_name(d['title'][1])}", f'{k}.recordSummary': d['summary'][1], f'{k}.secured': x['secured'][1], f'{k}.stageClear': 'STAGE SELESAI'})
        if x.get('boss'): s['BossTitle'] = x['boss']; idn[f'{k}.bossTitle'] = x['boss']
        for n, (en, ind) in enumerate(x.get('cards', []), 1): s[f'Card{n}'] = en; idn[f'{k}.card{n}'] = ind
        for name, field in (('objective', 'Objective'), ('label', 'EchoLabel')):
            if name in x: s[field], idn[f'{k}.{field[0].lower() + field[1:]}'] = x[name]
        if x.get('flags'): s['Flags'] = x['flags']
        if x.get('reveal'): s['Reveal'] = True
        if x.get('solemn'): s['Solemn'] = True
        if x.get('echoes'): s['Echoes'] = x['echoes']
        scenes['Mission' + level] = s
    for n, (en, ind) in TITLES.items(): idn[f'story.speaker.{n.lower()}.title'] = ind
    for en, ind in CATEGORY.values(): idn['story.category.' + en.lower().replace(' ', '_')] = ind
    return scenes, idn


saga_indonesian = lambda: build()[1]
LEVEL_NAMES = {level: d['title'] for level, d in SCENES.items()}


def main():
    path = HERE / 'story-config.json'; cfg = json.loads(path.read_text(encoding='utf-8-sig')); scenes, _ = build()
    cfg['Scenes'].update(scenes); cfg['Records'] = [r for r in cfg['Records'] if r not in scenes] + list(scenes)
    cfg['Unlocks'].update({s['Level']: [k] for k, s in scenes.items()}); cfg['Categories'] = [c for c in cfg['Categories'] if c not in {v[0] for v in CATEGORY.values()}] + [v[0] for v in CATEGORY.values()]
    for n, (en, _) in TITLES.items(): cfg['Speakers'][n]['Title'] = en
    path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    # the stage list shows the same titles
    path = HERE / 'campaign-config.json'; c = json.loads(path.read_text(encoding='utf-8-sig'))
    for l in c['Levels']:
        if l['Id'] in LEVEL_NAMES: l['Name'] = stage_name(LEVEL_NAMES[l['Id']][0])
    path.write_text(json.dumps(c, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    path = HERE / 'chapter-maps.json'; text = path.read_text(encoding='utf-8'); m = json.loads(text)
    for k in m['Maps'] if isinstance(m['Maps'], list) else m['Maps'].values():
        i = f"{k.get('Chapter')}-{k.get('Level')}" if 'Chapter' in k else k.get('Id')
        if i in LEVEL_NAMES and 'MissionName' in k: text = text.replace(json.dumps(k['MissionName'], ensure_ascii=False), json.dumps(stage_name(LEVEL_NAMES[i][0]), ensure_ascii=False), 1)
    path.write_text(text, encoding='utf-8')
    print(len(scenes), 'scenes,', sum(len(s['Lines']) + len(s['Cinematic']) + len(s['Comms']) for s in scenes.values()), 'lines')


if __name__ == '__main__': main()
