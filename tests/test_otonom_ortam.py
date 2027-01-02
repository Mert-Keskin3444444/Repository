"""Ortam sesi: doğru sahneye doğru ses, emin değilse hiç ses; kayıtlar CC0 ya da kamu malı; söz ve seviye bozulmaz."""
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

KOK = Path(__file__).resolve().parents[1] / "video"
sys.path[:0] = [str(KOK), str(KOK / "runpod")]
import otonom_audio as oa  # noqa: E402
import otonom_ortam as o  # noqa: E402

HERO = "A young sailor with a weathered face and a storm-grey coat. He wears a red rope around his neck."
KIYI = "A stone coastal village at night, wooden boats moored in the harbor, heavy rain."
ODA = "Inside the small round lantern room of the lighthouse, tall panes in iron frames, dark stormy night outside."
STIL = "Photorealistic cinematic film still, natural film grain."


def adlar(yer, eylem=""):
    return [a for a, _, _ in o.sahne_sesleri(yer, eylem)]


@pytest.mark.parametrize("yer,beklenen", [
    ("A stone coastal village in a violent thunderstorm", ["firtina", "dalga"]),
    ("A quiet village street in the rain", ["yagmur"]),
    ("A sunlit pine forest with a small stream", ["dere"]),
    ("A sunlit pine forest", ["kus"]), ("A dense forest at midnight", ["gece"]),
    ("A snowy forest at midnight", []), ("A rainforest in heavy rain", ["yagmur"]),
    ("A coral reef deep underwater, a storm above", ["sualti"]),
    ("A night street, cold rain down the windows", ["yagmur"]), ("A pier, it is raining", ["yagmur"]), ("Sheets of rain from black clouds", ["yagmur"]),
    ("A village by a wide river", ["dere"]), ("Lightning strikes the tower", ["firtina"]), ("A modern downtown with heavy traffic", ["trafik"]),
    ("A mist-shrouded mountain pass at twilight, towering cliffs, a deep chasm", ["ruzgar"]), ("A red desert under clear sky", ["ruzgar"]),
    ("A frozen tundra, a blizzard", ["ruzgar"]), ("Inside a wooden cabin, wind howling outside", ["ruzgar"]), ("An empty desert at noon", ["ruzgar"]),
    ("A cliff above the sea", ["dalga"]), ("A mountain pass in heavy rain, strong wind", ["yagmur"]), ("A cliff in a pine forest", ["kus"]),
    ("Inside a wide cavern with wet walls", ["magara"]),
    ("A crowded street market at noon", ["kalabalik"]), ("A busy bazaar with spice stalls", ["kalabalik"]), ("A town square, a crowd of onlookers", ["kalabalik"]),
    ("Inside a small restaurant with checkered tablecloths", ["lokanta"]), ("A cozy café on a corner", ["lokanta"]), ("Inside a dim bar with neon signs", ["lokanta"]), ("Two friends at the bar", ["lokanta"]), ("A stadium with a roaring crowd", ["kalabalik"]),
    ("Inside a café, rain on the window outside", ["lokanta", "yagmur"]), ("A crowded market in heavy rain", ["yagmur", "kalabalik"]),
    ("Inside a moving subway car at night", ["tren"]), ("A narrow train compartment with red seats", ["tren"]), ("On an old train in winter", ["tren"]),
    # Tarla: gündüz kuş, gece cırcır böceği; yerin başka sesi varsa o kalır (24 Aralık: gece tarlasındaki tilki sessizdi)
    ("A wide golden wheat field with one narrow dirt path running through the middle. Clear summer night, a big pale moon", ["gece"]),
    ("A green cornfield at noon", ["kus"]), ("Endless fields of tall golden wheat at sunset", ["kus"]), ("An apple orchard at night", ["gece"]),
    ("A lavender field on a sunny morning", ["kus"]), ("The open countryside under a full moon at midnight", ["gece"]), ("Vineyards on a hill in autumn", ["kus"]),
    ("A packed football stadium at night, the crowd roars around the green field", ["kalabalik"]),
    ("A muddy rugby pitch in pouring rain, the storm bends the goalposts beside the open field", ["firtina"]),
    ("A wheat field, strong wind", ["ruzgar"]), ("A wheat field by a wide river at night", ["dere"]), ("A rice field in heavy rain", ["yagmur"]),
    ("A wheat field covered in snow", []), ("A burning wheat field at night", ["ates"]),
    ("A garden with roses in summer", ["kus"]), ("A city park in spring", ["kus"]), ("A park bench under autumn trees", ["kus"]), ("A bamboo grove in the morning", ["kus"]),
    ("A farmyard with a barn at sunrise", ["kus"]), ("A quiet lakeside at dawn", ["kiyi", "kus"]), ("Rolling hills under a blue sky", ["kus"]),
    ("A swamp at night", ["gece"]), ("A campfire in a clearing under the stars", ["ates", "gece"]), ("A campfire in a clearing", ["ates", "gece"]), ("A campfire at noon in a clearing", ["ates", "kus"]), ("A garden covered in snow", []),
    ("A narrow neon-lit city alley at night", ["trafik"]), ("A wide city street at dusk", ["trafik"]), ("A rooftop high above the city", ["trafik"]),
    ("A city rooftop in strong wind", ["ruzgar"]), ("A city street in heavy rain", ["yagmur"]), ("A burning city street", ["ates"]),
    ("A cozy cabin with a crackling fireplace", ["ates"]), ("A living room, the fireplace glows softly", ["ates"]), ("The fireplace is lit", ["ates"]), ("He reads by the fire", ["ates"]),
    ("Inside an old brick bakery, a glowing stone oven stands on the left", ["ates"]), ("Inside the bakery, a wood-fired oven burns on the left", ["ates"]), ("Inside a rustic kitchen, a large stone oven in the corner", []), ("Inside a modern kitchen, a glowing oven display", []),
    ("In the warm glow of a fireplace", ["ates"]), ("An old man in a dark room, flames dance in the fireplace", ["ates"]), ("A busy tavern with a crackling fire", ["ates", "lokanta"]),
    ("A campfire on a sandy beach at night", ["ates", "dalga"]), ("A campfire inside a cave at night", ["ates", "magara"]), ("He warms his hands by the campfire, heavy rain falls", ["yagmur", "ates"]),
    ("A burning house at night", ["ates"]), ("A village engulfed in flames", ["ates"]), ("A crowded market, the houses are on fire", ["ates"]), ("A forest on fire", ["ates"]), ("A forest fire tearing through pine trees", ["ates"]), ("A smoldering campfire at dawn", ["kus"]),
    ("A restaurant kitchen on fire", ["ates"]), ("The kitchen is on fire", ["ates"]), ("Fire spreads through the old theater", ["ates"]), ("The house behind her is ablaze", ["ates"]),
    # Botun kendi önerdiği mekânlar (25 Aralık: çoğu sessizdi)
    ("Inside an old clock tower, huge brass gears turn slowly", ["saat"]), ("He climbs the stairs inside the clock tower", ["saat"]), ("A dusty clockmaker's workshop full of ticking clocks", ["saat"]),
    ("Inside an abandoned clock tower, huge gears turn slowly", ["saat"]), ("Inside the clock tower at night, a storm rages outside, huge gears turn", ["saat", "firtina"]),
    ("A stone village at the foot of a smoking volcano", ["ruzgar"]), ("A wide Cappadocia valley with fairy chimneys at sunrise", ["ruzgar"]), ("A green plain full of old windmills", ["ruzgar"]),
    ("A floating island with a crooked house and hanging roots", ["ruzgar"]), ("An abandoned amusement park at dusk, a rusty Ferris wheel", ["ruzgar"]), ("Under the northern lights on a wide frozen plain", ["ruzgar"]),
    ("The ruins of an ancient temple on a hill", ["ruzgar"]), ("A quiet monastery on a mountain", ["ruzgar"]), ("A church on a hill in heavy rain", ["yagmur"]), ("A ghost town at noon", ["ruzgar"]),
    ("A lonely lighthouse on a cliff at night", ["dalga"]), ("A tropical island at noon", ["dalga"]), ("A desert island with one palm tree", ["dalga"]), ("A rocky island in a storm", ["firtina", "dalga"]), ("The deck of an old ship at sunset", ["dalga"]),
    ("A sunken library at the bottom of the ocean", ["sualti"]), ("A glass city under the sea", ["sualti"]), ("A flooded palace with marble columns", ["magara"]), ("An abandoned subway tunnel", ["magara"]), ("An old mine with wooden beams", ["magara"]),
    ("A sandy beach at sunset. The sun sinks beneath the ocean", ["dalga"]), ("A wooden pier. The sun slips below the sea", ["dalga"]), ("A fishing village below the sea road", ["dalga"]), ("A stone palace under the sea", ["sualti"]),
    ("Inside a train. The train enters a tunnel under the sea", ["tren"]), ("Inside the dining car of the night train", ["tren"]), ("He fights on the roof of the speeding train", ["tren"]), ("The roof of a speeding train, dark tunnel ahead", ["tren"]),
    ("A desert canyon at noon. He jumps onto the roof of the train", ["tren"]), ("A desert canyon. She climbs up onto the roof of a speeding train", ["tren"]), ("A snowy valley. He runs along the roof of the night train", ["tren"]),
    # Boş olan kahramanın elindeki eşyadır, çarşı doludur
    ("A crowded market square at noon. The boy squeezes through the empty space", ["kalabalik"]), ("A busy cafe. She stares at an empty cup, eyes closed", ["lokanta"]), ("A restaurant with one empty chair", ["lokanta"]),
    ("An empty cafe at night. She lifts a cup", []), ("A cafe, closed for the night", []),
    ("A desert canyon at noon. A drone hovers above the roof of the train", ["ruzgar"]), ("A desert canyon. He climbs to the roof of the train station", ["ruzgar"]), ("A desert canyon. He jumps onto the roof of a parked train", ["ruzgar"]),
    # Garda tren geçer; garın önünde, çatısında, eski ya da terk edilmişinde geçmez
    ("A train platform", ["gar"]), ("On a train platform", ["gar"]), ("A foggy train station at dawn. The train pulls into the station", ["gar"]), ("A deserted train station at night. She runs along the platform", ["gar"]),
    ("Inside a subway station with white tiles. A cat jumps down to the tracks", ["gar"]), ("A small platform, empty rails stretching into the fog", ["gar"]), ("A crowded railway station at noon", ["kalabalik", "gar"]),
    ("A train station in heavy rain", ["yagmur", "gar"]), ("Inside a night train compartment. The train pulls out of the station", ["tren"]), ("A train station cafe with small tables", ["lokanta"]),
    ("A wheat field at noon. A train rushes past", ["gar"]), ("A quiet meadow at noon. A train passes in the distance", ["kus"]), ("A flooded subway station", ["magara"]), ("A city street in front of the train station", ["trafik"]),
    ("An old station platform at night. Her train rolls in", ["gar"]), ("He jumps off the platform onto the tracks", ["gar"]), ("A muddy forest path near a wooden platform. He follows the animal tracks", ["kus"]),
    ("A train station bench. A closed suitcase lies beside her feet", ["gar"]), ("A train platform at dusk. A small toy bear lies on the bench", ["gar"]),
    # Açık denizde tekne, kovboy kasabası, sur, köprü, çatı ve köy de sessiz değildir
    ("A small fishing boat on dark open water at night. Waves slap against the hull", ["dalga"]), ("A wooden sailboat under a grey sky", ["dalga"]), ("A ship's bow cutting through icy water", ["dalga"]),
    ("A fishing boat on a calm lake at dawn", ["kiyi", "kus"]), ("A fishing boat on a wide river", ["kiyi"]), ("A riverbank at dawn", ["dere"]),
    ("A dusty western town at noon, wooden porches", ["ruzgar"]), ("An old western main street, tumbleweeds", ["ruzgar"]), ("The top of a castle tower at dawn", ["ruzgar"]), ("Castle battlements at dusk", ["ruzgar"]),
    ("A long suspension bridge in fog", ["ruzgar"]), ("A tiled rooftop under a full moon", ["ruzgar"]), ("The top of a crane high above the site", ["ruzgar"]), ("A hot air balloon basket above green hills", ["ruzgar"]),
    ("A city rooftop at night", ["trafik"]), ("A rope bridge in a jungle", ["kus"]), ("A suspension bridge in heavy rain", ["yagmur"]), ("A rooftop garden with roses", ["kus"]),
    ("The narrow sandstone alleys of old Mardin at noon, carved stone houses on both sides", ["kent"]), ("A cobblestone street in an old town", ["kent"]), ("A medieval city street at noon", ["kent"]),
    ("An ancient Roman city street", ["kent"]), ("A wide paved square in an ancient walled city. She leads the horse", ["kent"]), ("Weathered limestone steps in the old quarter of a Mediterranean town", ["kent"]),
    ("A narrow stone street in a historic city", ["kent"]), ("A crowded old city bazaar", ["kalabalik"]), ("A cobblestone street in the rain", ["yagmur"]), ("A cobblestone street in a harbor town by the sea", ["dalga"]),
    ("An ancient walled city on a hill, stone stairs between whitewashed houses", ["ruzgar"]),
    ("The city walls of Constantinople in 1453 at dawn, wooden scaffolds, a clear sky", ["ruzgar"]), ("A dusty construction site in ancient Egypt, a half-built pyramid, noon sun", ["ruzgar"]),
    ("The busy port of Venice in 1500, wooden ships, barrels and ropes", ["dalga"]), ("A copper workshop, a small forge glowing in the corner", ["ates"]), ("A caravanserai courtyard, camels resting, sunset", ["kent"]),
    ("A village square at noon with a stone well", ["kus"]), ("A small village at night", ["gece"]), ("A castle courtyard at noon", ["kus"]), ("A village on fire", ["ates"]),
    # Adanın üstündeki mavi gök, uçan martı ve arkadaki dağ denizi susturmaz; uçan gemi denizde değildir
    ("A tropical island under a clear blue sky", ["dalga"]), ("A rocky island, dark clouds above", ["dalga"]), ("A tropical island with green mountains", ["dalga"]), ("A lonely lighthouse on a cliff, seagulls flying around it", ["dalga"]),
    ("A pirate ship under a starry sky", ["dalga"]), ("A viking ship in a narrow fjord between tall mountains", ["dalga"]), ("A rocky island floating in the sky", ["ruzgar"]), ("A pirate ship on top of a mountain", ["ruzgar"]), ("A viking ship in the middle of a field", []),
    ("A rusty cargo ship lies in the middle of a desert", ["ruzgar"]), ("A pirate ship stranded among sand dunes", ["ruzgar"]), ("A town square. He runs into the clock tower", ["saat"]),
    ("A cemetery at night with old stones", ["gece"]), ("A wooden boat on a calm lake at dawn", ["kiyi", "kus"]), ("A country road at night", ["gece"]), ("A mountain village in summer", ["kus"]),
    ("Flames climb the wooden walls of the barn", ["ates"]), ("He warms his hands over a small fire", ["ates"]), ("A small fire burns in a rusty barrel", ["ates"]), ("A blacksmith's forge with glowing coals", ["ates"]),
])
def test_yere_uyan_ses(yer, beklenen):
    assert adlar(yer) == beklenen


@pytest.mark.parametrize("metin", [
    "An office where a team has a brainstorm", "Dry terrain with red rocks", "A firefly over a jar",
    "Sunlight streams from the left", "Late sunlight streams through the window", "A sea of people", "A storm lantern on a table",
    "A storm of golden sparks", "A field after the rain, no rain now", "A man waves his hand", "A river of light in the hall",
    "A painting of a stormy sea on a white wall", "Her hair moves like ocean waves", "A sea-green dress", "A snow globe", "A dust storm on Mars",
    "A red raincoat on a hook", "Rain boots by the door", "A fire truck and a fire station", "A bird house on a desk", "A season of research",
    "Wooden shelves and a forest green sofa", "A meteor rain of petals", "A path winds through the town", "He winds the clock", "A wind-up toy", "Wind chimes on a porch", "No wind at all",
    "The wind has died", "Droplets form a thin stream that runs down the glass", "A small stream running down the window", "Inside an office, desert outside the window", "A room with a view, tall cliffs outside", "Deserted hallway", "A window", "A sandy yard",
    "Dust rains from the ceiling", "Sparks rain down", "Coins rain from the ceiling", "Arrows rain down on them", "Glowing ash rain down around her",
    "Embers raining over the square", "He storms out of the room", "He storms the gate", "The soldiers storm the gate", "The thunder of hooves",
    "Thundering horses", "Hooves thunder past", "Rain has just stopped, puddles on the street", "The storm has passed", "A storm is approaching on the horizon",
    "Distant thunder", "Storm clouds gather", "A space station above a stormy planet", "The storm chaser's garage", "Lightning crackles around her fingers",
    "A village by a frozen river", "An aquarium with coral reef decorations", "A deep-sea lab",
    "Coast Guard headquarters", "An abandoned highway", "An air traffic control tower",
    "An empty restaurant after closing time", "An abandoned train car", "A deserted market square", "A quiet café at dawn", "A crowd of stars above him", "A crowd of tall pines",
    "The stock market chart on a wall", "A toy train on the carpet", "A gold bar on the table", "A chocolate bar", "A bar of light on the floor", "He trains in a gym",
    "A train station entrance", "A silent crowd watches", "A phone with a progress bar", "A steam train in a field", "He pulls the bar out of the window", "He lifts the bar over his head", "The eagle crowds the nest", "Two boys crowd around a phone",
    "A football field at night", "A stadium with a green grass field", "An open field with goalposts at noon", "A battlefield at dawn", "A field of view", "A golden field of light", "A magnetic field around the core",
    "A field of stars", "A field medic at work", "Inside a farmhouse, wheat fields outside the window", "A painting of a wheat field", "A muddy field",
    "A garden hose on a wall", "A garden gnome on a shelf", "A parking lot at noon", "A car park with concrete pillars", "He parks his car by the curb", "He tries to park near the shop",
    "A park bench in a museum", "An amusement park ride", "A kindergarten classroom", "A server farm with blinking lights", "A lawn mower in a garage", "A swamp-green jacket",
    "The storm clearing over a wide plain", "He tells a campfire story in a studio", "Marshmallows on a stick", "A city map on a table", "A neon sign on a wall", "A city council hall",
    "A cobblestone street at night", "A laptop with a USB port on an old desk", "A kitchen, a pyramid of oranges on the table", "Inside a pyramid, a narrow stone corridor", "A small forge, cold and unlit", "Inside a castle, the castle walls are damp", "A cobblestone street, snow falls", "An old car on the street", "An old city bus on the street", "A ruined ancient city", "An ancient underground city, stone tunnels", "A flooded old city street", "An old town hall office", "An old bookshop on a cobblestone street, wooden shelves", "A cobblestone street at noon. He steps into the old house", "A model of an old town on a table", "An abandoned city street", "A flooded city street", "A child's drawing of a park", "A pencil sketch of a garden", "A clearing in the clouds", "A quiet square under a clearing sky", "An empty city street at dawn",
    "A model of a city street on a table", "A tiny miniature city street made of cardboard", "Inside an apartment, a city street far below", "Inside a study, a garden beyond the tall windows",
    "A cold fireplace in an old house", "An unlit fireplace", "An empty stone fireplace in the hall", "The fireplace is dark and cold", "A living room with a fireplace", "A chair by the fireplace",
    "A fireplace mantel with candles", "Candles flicker beside the fireplace", "A room with a fireplace and flickering candles", "A fireplace, a lamp glowing on the desk", "A fireplace in a dimly lit room",
    "A fire escape on a brick wall", "A fire truck on a road", "He stands beside the fire hydrant", "She walks by the fire exit", "A fire alarm on the wall", "A firefly in a jar", "A fireman in a hallway", "A candle burns on the table",
    "Soldiers open fire", "She fires a crackling spell", "A dragon breathes fire", "Fireworks burst over the city", "The city burns with neon light", "The hillside trees on fire with autumn leaves", "A burning torch in town",
    "A burning sunset over the city", "A painting of a burning house", "A model of a burning building on a table", "An astronaut lights a campfire on the moon", "Inside a study, a burning forest beyond the tall windows",
    "A fire burns in his eyes", "The fire spreads through his veins", "The car burns rubber", "She forges a glowing sword", "The forge is cold and dark", "The house where a candle is burning", "A small flame burns on the candle",
    "The city sky is ablaze", "The street burns in the noon heat", "They argue over a fire sale", "The old theater is on fire with applause",
    "A clock tower at night, a giant glass clock face", "The clock tower square at noon", "He looks at the clock tower across the street", "Inside a clock tower, the great gears have stopped", "An abandoned clock tower, the gears rusted and still",
    "A wall clock above the desk", "A clock ticks on the wall of a bedroom", "A pocket watch with tiny gears on a table", "A bicycle with rusty gears", "He shifts gears and speeds away",
    "An empty plain lobby", "A green plain dress", "The empty plain room", "A plain with no wind", "The still morning air over a wide green valley", "A valley mural on the wall of a narrow hallway", "Offices in Silicon Valley", "A volcano erupts above a village",
    "A volcano model in a classroom", "A toy windmill on a desk", "A bedroom, a poster of a volcano on the wall", "Inside a glass dome on a snowy plain", "A living room with snowy mountains outside", "Inside a temple on a mountain",
    "A snow globe with a tiny village in a snowy field", "A dragon sleeps on a mountain of gold", "On a mountain bike in a gym", "A mountain of books in a library", "A spaceship on a wide frozen plain", "A bright amusement park",
    "Inside a lighthouse, a spiral staircase", "A pirate ship in a bottle on a shelf", "A cargo ship in a dry dock", "A kitchen island with fruit", "A tiny floating island in the palm of his hand", "A deck of cards on a table", "A remote island resort lobby",
    "A town square. He waits in the shadow of the clock tower", "She sits in the square below the clock tower", "A narrow lane in front of a clockmaker's shop", "A scrapyard. A giant robot with gears stands up",
    "A bus stop. He waits in the shadow of the train", "A pirate ship in a theme park", "A kitchen in a house on a hill", "An office on the hill", "A hotel lobby on a mountain", "A paper windmill in a child's hand", "A gold mine of ideas",
    "The roof of an old train station at night", "The rusty roof of an abandoned train", "The roof of a house beside the train tracks", "A narrow platform. He looks at the roof of the train", "A quiet side street. A drone hovers above the roof of the train", "A quiet side street. She points to the roof of the train",
    "An abandoned train station overgrown with ivy", "A misty Victorian train station", "An old train station. The steam train whistles", "A silent train station at midnight", "A closed train station", "A model train station on a table",
    "A museum with an old railway platform", "A narrow street near the old train station", "A quiet street. He runs toward the train station", "A quiet street. He runs to the train station", "A quiet bedroom. A train passes outside the window",
    "A space station platform above the Earth", "A wooden stage platform", "A diving platform above the pool", "The bride's train slides along the floor", "A small station platform beside the railway. He holds a toy train", "An astronaut on a platform beside the rails, on Mars",
    "A quiet library. He reads about the old west", "A western saloon interior with a piano", "A tower of wooden blocks on the floor", "He leans on top of a stack of books", "A chandelier hangs high above the table", "A windless rooftop at noon", "A paper airplane wing on a desk",
    "Heat waves shimmer over the road", "Sound waves crash through the hall", "Radio waves break over the speaker", "Loose waves break over her forehead", "She waves, rolls her eyes and leaves",
    "A gym with mirrors. She trains hard on the platform", "A circus ring with a tall platform. He trains the lions near it", "A computer lab with a social media platform and tracks of data", "A recording studio, mixing platform and audio tracks",
    "A wedding hall. Her long train rolls along the floor", "A swimming pool with a diving platform and steel rails", "A cinema with a train on the screen. The train rushes toward the seats", "A kitchen with a view of the train station", "A bank lobby on River Street",
    "A sailboat in a garage", "A toy sailboat in a bathtub", "A fishing boat on a trailer", "A ship's railing in a museum", "A village hall with folding chairs", "A village shop with shelves", "A tiny village on a table", "A village under heavy snow", "A riverbed with dry stones",
    "The roof of a train workshop", "Under the roof of the metro market",
    "A light at the end of a tunnel", "A road tunnel with cars", "A tunnel of trees in autumn", "A minefield", "The hall is flooded with golden light", "A frozen lake at dawn", "An erupting volcano at night",
    "Inside an office, a busy market outside", "Inside a bedroom, a crowd far below", "Inside a study, a crowded square beyond the tall windows",
])
def test_yanlis_eslesme_yok(metin):
    assert adlar(metin) == [] and adlar("A plain white studio.", metin) == []


def test_camdan_suzulen_su_dere_degildir():
    oda = "Interior of a cramped office break room with concrete walls, overcast sky outside"
    yagmur = "Rain intensifies outside, droplets tap against the cracked window, forming a thin stream that runs down the glass onto the desk"
    assert [a for a, *_ in o.sahne_sesleri(oda, yagmur)] == ["yagmur"]
    for metin in ("A small stream trickles down her pale cheek", "A clear stream pours from the rusty tap", "A narrow stream slides down the cracked wall"):
        assert o.sahne_sesleri(oda, metin) == []
    for metin in ("A small stream runs down the mountain", "A narrow stream falls down the canyon wall", "A clear stream winds across the forest floor"):
        assert "dere" in [a for a, *_ in o.sahne_sesleri("A wide valley", metin)], metin


def test_acik_havada_gok_gurlemez():
    assert adlar("An abandoned sky-city, midday with bright sun, clear sky", "Its wings beat with distant thunder") == ["ruzgar"]


def test_iceride_hava_boguk_ve_kisik_magara_net():
    (ad, boguk, db), *_ = o.sahne_sesleri(ODA)
    assert (ad, boguk) == ("firtina", True) and db <= -6
    sesler = o.sahne_sesleri("Inside a deep cave, heavy rain outside")
    assert sesler[0] == ("magara", False, 0.0) and sesler[1][:2] == ("yagmur", True)


def test_plan_sahnenin_kendi_yerine_bakar():
    p = [f"{HERO} {KIYI} He runs along the pier. {STIL}", f"{HERO} {KIYI} Lightning strikes behind him. {STIL}",
         f"{HERO} Inside a silent library, tall wooden shelves. He opens a book. {STIL}"]
    kiyi, simsek, kitaplik = o.plan(p)
    assert [a for a, _, _ in kiyi] == [a for a, _, _ in simsek] == ["firtina", "dalga"]      # film boyunca aynı hava
    assert kitaplik == []
    ayni = o.plan([x.replace("Inside a silent library, tall wooden shelves.", KIYI) for x in p])      # hiç yer değişmeyen film
    assert ayni[2] == ayni[0] == kiyi
    assert o.plan([p[0], p[0]]) == [[("yagmur", False, 0.0), ("dalga", False, o.IKINCI_DB)]] * 2     # tek sahne: "storm-grey coat" fırtına değildir
    assert o.plan(["Rain falls on a pier."]) == [[]]    # kahraman ile yer ayrılamıyorsa ses konmaz


@pytest.mark.parametrize("yer, eylem, ses", [
    ("A foggy harbor at night, thin clouds drifting across the moon", "", "kiyi"), ("A stormy cliff at night, black clouds race over the moon", "", "firtina"),
    ("A dark forest at night", "A bat flies across the moon.", "gece"), ("The open ocean at night", "Clouds slide over the moon.", "dalga"),
    ("A garden at night", "A cat sits with its eyes on the moon.", "gece"),
])
def test_ayin_onunden_gecen_bulut_uzay_degildir(yer, eylem, ses):
    assert o.sahne_sesleri(yer, eylem)[0][0] == ses


@pytest.mark.parametrize("yer", ["An astronaut stands on a hillside on the moon", "A rover rolls slowly across the moon", "He walks over the moon, a green hillside in his memory",
                                 "The grassy hillside of a dome on the moon's surface"])
def test_ayda_ses_yoktur(yer):
    assert o.sahne_sesleri(yer) == []


@pytest.mark.parametrize("yer,eylem,ses", [
    ("A sailing ship in space", "", []), ("A pirate ship in deep space", "", []), ("A sailing ship at night", "It glides through space", []), ("A pirate ship in the void of space", "", []),
    ("A beach at noon", "He stares into space", ["dalga"]), ("A rainy street at night", "He dreams of life in space", ["yagmur"]), ("A pine forest at noon, plenty of space between the trees", "", ["kus"]),
    ("A viking ship in space filled with stars", "", []), ("A sailing ship floating in empty space beside a comet", "", []),
    ("A dark cave with dripping walls", "He crawls through the dark space, hands feeling the wet rock", ["magara"]), ("A cliff above the sea", "His foot kicks through empty space", ["dalga"]),
    ("A deep space beneath the floor of an old cabin, rain on the roof", "", ["yagmur"]), ("A cargo ship at sea. Boxes stacked in space under the deck", "", ["dalga"]),
    ("A ship on the sea", "She crawls through the space under the deck", ["dalga"]), ("A wide green valley at noon, open space all around", "", ["ruzgar"]),
])
def test_uzaydaki_gemi_susar_bos_alan_uzay_degildir(yer, eylem, ses):
    assert adlar(yer, eylem) == ses


def test_sehrin_trafigi_uzaktan_duyulur():
    (ad, boguk, db), = o.sahne_sesleri("A rooftop high above the city at night")
    assert (ad, boguk) == ("trafik", True) and db < 0
    assert o.sahne_sesleri("A busy city highway at night") == [("trafik", False, 0.0)]


def test_mantarlar_oda_degildir():
    assert o.sahne_sesleri("A forest full of giant mushrooms at noon") == [("kus", False, 0.0)]
    assert o.sahne_sesleri("A dark storeroom, rain outside")[0][1] is True


def test_katalogdan_silinen_ses_sahneyi_susturmaz(monkeypatch):
    p = [f"{HERO} A campfire in a clearing at night. He {x}. {STIL}" for x in ("stirs a pot", "looks up")]
    assert [a for a, _, _ in o.plan(p)[0]] == ["ates", "gece"]
    kalan = [k for k in o._katalog() if k["tur"] != "ates"]
    monkeypatch.setattr(o, "_katalog", lambda: kalan)
    assert [a for a, _, _ in o.plan(p)[0]] == ["gece"]


def test_kulubenin_yanindan_gecen_tren_boguk_metro_istasyonu_net():
    assert o.sahne_sesleri("Inside a small wooden cabin", "The train rushes past")[0][:2] == ("gar", True)
    assert o.sahne_sesleri("Inside a subway station with white tiles")[0][:2] == ("gar", False)


def test_iceride_ates_net_firtina_boguk():
    (a, b), = [o.sahne_sesleri("Inside a cabin, a storm rages outside, logs burn in the fireplace")]
    assert a == ("ates", False, 0.0) and b[:2] == ("firtina", True) and b[2] < -5


def test_kayitlar_serbest_kaynakli_ve_kucuk():
    kat = json.loads((o.DIZIN / "katalog.json").read_text(encoding="utf-8"))
    assert {k["tur"] for k in kat} == {*o._KELIME, "araba", "kent", "ari", "zil", "kiyi"}
    for k in kat:
        assert k["lisans"] in o.LISANSLAR and (k["lisans"] == "CC0-1.0" or k["yukleyen"] and "publicdomain" in k["beyan"])      # docs/ses_kutuphanesi.md
        assert re.match(r"https://(opengameart\.org/content|archive\.org/details)/", k["kaynak_url"]) and k["ad"]
        x = oa._wav_oku(str(o.DIZIN / k["dosya"]))
        assert abs(len(x) / oa.SR - k["sure"]) < 0.1 and np.sqrt(np.mean(x ** 2)) > 0.03
        s = _stereo(str(o.DIZIN / k["dosya"]))
        orta, yan = _db(s.sum(1) / 2), _db((s[:, 0] - s[:, 1]) / 2)
        assert -30 < yan - orta < 3, k["tur"]             # gerçekten stereo, telefonun tek hoparlöründe de sönmez
    assert sum(f.stat().st_size for f in o.DIZIN.iterdir()) < 7.5e6


def _ses(sn):
    t = np.arange(int(sn * oa.SR)) / oa.SR
    x = (0.2 * np.sin(2 * np.pi * 180 * t)).astype(np.float32)
    x[(t % 5) > 3] = 0                                  # her 5 sn'nin son 2'si boşluk
    return x


def _db(x):
    return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)


def _stereo(yol):
    import muzik_kutuphanesi as mk
    return mk.oku(yol, 2)


def test_ugultu_kaydin_duyulan_yanini_asagi_itmez():
    t = np.arange(20 * oa.SR) / oa.SR
    yagmur = np.random.default_rng(1).standard_normal((len(t), 2)).astype(np.float32) * 0.05
    ugultu = (np.sin(2 * np.pi * 60 * t) * 0.09).astype(np.float32)[:, None]        # etkin değeri yağmurunkinden yüksek
    ses = _ses(10)

    def ust(kayit, boguk=False):
        x = o.iz(ses, [[("yagmur", boguk, 0.0)]], [0.0], oa.SR, lambda _: kayit)
        f = np.fft.rfftfreq(len(x), 1 / oa.SR)
        return _db(np.fft.irfft(np.fft.rfft(x[:, 0]) * (f > 250), len(x)))
    assert abs(ust(yagmur + ugultu) - ust(yagmur)) < 0.5
    assert ust(yagmur + 20 * ugultu) - ust(yagmur) < -15        # yalnız uğultudan oluşan kayıt sınırsız yükseltilmez


def test_kayitlar_telefonda_duyulur_ve_dongude_susmaz():
    for k in o._katalog():
        x = _stereo(str(o.DIZIN / k["dosya"]))
        assert _db(x) - 20 * np.log10(o._duyulan(x, oa.SR)) < o.DUYULAN_EN_COK_DB - 0.1, k["tur"]
        m = x.mean(1)
        yarim = [_db(p) for p in np.array_split(m, len(m) // (oa.SR // 2))]
        assert min(yarim) > _db(m) - 30, k["tur"]             # içinde kopuk, sessiz bir yer yok


def test_iz_sozun_altinda_kesintisiz_ve_yumusak_gecisli():
    sahne = [("dalga", False, 0.0)]
    ses, hep = _ses(20), None
    hep = o.iz(ses, [sahne] * 4, [0, 5, 10, 15], oa.SR, _stereo, 3)
    tek = o.iz(ses, [sahne], [0], oa.SR, _stereo, 3)
    assert np.allclose(hep, tek, atol=1e-4)             # süren sahnelerde kayıt baştan başlamaz
    soz = _db(ses[oa.SR:2 * oa.SR])
    assert _db(hep[int(6 * oa.SR):int(7.5 * oa.SR)]) < soz - 19
    bosluk = np.concatenate([hep[int((k + 3.8) * oa.SR):int((k + 4.7) * oa.SR)] for k in (0, 5, 10)])
    assert soz - 25 < _db(bosluk) < soz - 14          # dalga gelip gider: ortalamaya bakılır
    yari = o.iz(ses, [sahne, [], [], []], [0, 5, 10, 15], oa.SR, _stereo, 3)
    assert np.abs(yari[int(5.7 * oa.SR):]).max() < 1e-4 and np.abs(yari[int(3.8 * oa.SR):int(4.7 * oa.SR)]).max() > 1e-3
    assert np.abs(np.diff(yari, axis=0)).max() < 0.05           # tık yok


def test_son_sozden_sonra_ortam_geri_gelir_goruntuyle_soner():
    ses = np.concatenate([_ses(5), np.zeros(int(.9 * oa.SR), np.float32)])
    son = np.flatnonzero(np.abs(ses) > 0.01)[-1] + 1
    ses = ses[:son + int(.9 * oa.SR)]
    x = o.iz(ses, [[("gece", False, 0.0)]], [0], oa.SR, lambda yol: np.random.default_rng(0).normal(0, .1, (20 * oa.SR, 2)).astype(np.float32))
    d = lambda a, b: _db(x[son + int(a * oa.SR):son + int(b * oa.SR)])  # noqa: E731
    assert d(.3, .45) > _db(x[oa.SR:2 * oa.SR]) + 5 and d(.85, .9) < d(.3, .45) - 12


def test_basa_donen_videoda_ortam_kesilmez():
    ses, sahne = np.zeros(20 * oa.SR, np.float32), [("gece", False, 0.0)]
    kayit = np.random.default_rng(0).normal(0, .1, (30 * oa.SR, 2)).astype(np.float32)
    donus = lambda x: _db(np.concatenate([x[-int(.2 * oa.SR):], x[int(.02 * oa.SR):int(.2 * oa.SR)]])) - _db(x[5 * oa.SR:15 * oa.SR])  # noqa: E731
    surer = [o.iz(ses, [sahne] * 4, [0, 5, 10, 15], oa.SR, lambda yol: kayit, 1, b) for b in (False, True)]
    assert donus(surer[0]) < -5 and abs(donus(surer[1])) < 0.5
    bas = oa.SR + int(oa.SON_SONME * oa.SR)
    oran = kayit[bas + 5000, 0] / surer[1][5000, 0]
    assert np.allclose(surer[1][-48:] * oran, kayit[bas - 48:bas], atol=.01)          # son örnekler kayıtta baştan hemen önce gelenler
    ilk = o.iz(ses, [sahne, [], [], []], [0, 5, 10, 15], oa.SR, lambda yol: kayit, 1, True)          # yalnız ilk sahnenin sesi
    d = [_db(ilk[int(a * oa.SR):int((a + .05) * oa.SR)]) - _db(ilk[2 * oa.SR:3 * oa.SR]) for a in (19.95, .02, .3)]
    assert -10 < d[0] < -6 < d[1] < -2 and abs(d[2]) < 1 and not ilk[12 * oa.SR:19 * oa.SR].any()


@pytest.mark.parametrize("yer,eylem", [("A quiet street in a small town", "Aurora opens a letter."), ("A zoo enclosure", "An arctic fox yawns."), ("A bus stop", "He dreams of a tropical island."),
                                       ("A school yard", "His volcano experiment bubbles over.")])
def test_acik_yer_yalniz_yerin_kendi_tarifinden_anlasilir(yer, eylem):
    assert o.sahne_sesleri(yer, eylem) == []


def test_acik_yerin_ruzgari_hafif_carkin_vurusu_kisik():
    assert o.sahne_sesleri("A wide green valley at noon") == [("ruzgar", False, o.HAFIF_DB)]
    assert o.sahne_sesleri("A wide green valley, strong wind") == [("ruzgar", False, 0.0)]       # yazılmış rüzgâr kısılmaz
    assert o.sahne_sesleri("Inside an old clock tower")[0][2] < 0 and o.sahne_sesleri("A valley in a storm") == [("firtina", False, 0.0)]


def test_iceriden_duyulan_firtinada_yagmur_kesilmez():
    ses = np.zeros(28 * oa.SR, np.float32)
    ses[:oa.SR // 10] = 0.1
    sessiz = lambda ad: np.percentile([_db(p) for p in np.array_split(o.iz(ses, [[(ad, True, 0.0)]], [0], oa.SR, _stereo, 1)[oa.SR:-oa.SR].mean(1), 52)], 10)  # noqa: E731
    assert sessiz("firtina") > sessiz("yagmur") - 6         # iki gürleme arasında: duvar yağmuru siliyordu, -61'e -45 dB


def test_iceride_tiz_kesilir():
    ses = np.zeros(8 * oa.SR, np.float32)
    acik, boguk = (o.iz(ses, [[("firtina", b, 0.0)]], [0], oa.SR, _stereo) for b in (False, True))
    tiz = lambda x: np.sum(np.abs(np.fft.rfft(x[:, 0]))[int(8 * 2000):] ** 2) / np.sum(np.abs(np.fft.rfft(x[:, 0])) ** 2)  # noqa: E731
    assert tiz(boguk) < 0.1 * tiz(acik)


@pytest.mark.parametrize("bozuk", [False, True])
def test_mikste_seviye_korunur_bozuk_kayit_uretimi_durdurmaz(tmp_path, monkeypatch, bozuk):
    import muzik_kutuphanesi as mk
    import sfx_miks as sm
    yol = str(tmp_path / "s.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(oa.SR), "-ac", "1", "-i", "-", yol], input=_ses(3).tobytes(), check=True)
    if bozuk:
        monkeypatch.setattr(o, "DIZIN", tmp_path)
    p = [f"{HERO} {KIYI} He runs. {STIL}", f"{HERO} {KIYI} He stops. {STIL}"]
    yer = oa.yerlesim_hesapla([0, 5], [3.0, 3.0], 10)
    bilgi = oa.miks_yaz([(0, yol, 3.0), (1, yol, 3.0)], yer, "sinematik", [5.0], str(tmp_path / "m.wav"), 1, p)
    assert ("ortam sesi atlandı" in bilgi) is bozuk and ("ortam yagmur+dalga" in bilgi) is not bozuk
    lufs, tepe = sm.ses_olc(mk.oku(str(tmp_path / "m.wav"), 2))
    assert abs(lufs - oa.HEDEF_LUFS) < 0.5 and tepe <= -1.0


@pytest.mark.parametrize("yer,eylem,beklenen", [
    ("A stone bridge at night, rain lashes the stone, a faint blue glow from distant lightning flickers over the darkened horizon", "He pushes the stone, the wind howls.", ["firtina"]),
    ("Inside a cabin at night, rain on the window", "He waits. Thunder rolls in the distance.", ["firtina"]),
    ("A bridge in heavy rain", "The distant thunder fades.", ["yagmur"]),
    ("A pier in heavy rain", "The distant thunder of hooves grows.", ["yagmur"]), ("A dry canyon at night, distant lightning", "He walks.", ["ruzgar"]),
])
def test_yagmurda_uzak_simsek_gurler(yer, eylem, beklenen):
    """Çakıl videosu (3fx2t8g5): görüntüde altı sahne boyunca şimşek çakıyordu, ses yalnız yağmurdu."""
    assert [a for a, *_ in o.sahne_sesleri(yer, eylem)] == beklenen


@pytest.mark.parametrize("yer,beklenen", [
    ("The dried riverbed is a vast expanse of cracked, ochre-colored mud and jagged grey stones.", ["ruzgar"]),
    ("A dry river between two hills of dust.", []),
    ("The river has run dry under a scorching sun.", []),
    ("A Sahara dune field with a lone caravan.", ["ruzgar"]),
    ("A beach with low dunes behind it.", ["dalga"]),
    ("A dry riverbank with a clear stream running past.", ["dere"]),
    ("A blacksmith's workshop with a glowing furnace.", ["ates"]),
    ("A ferry crossing the Bosphorus at dawn.", ["dalga"]),
])
def test_kurak_yer_ve_ocak(yer, beklenen):
    assert [a for a, *_ in o.sahne_sesleri(yer, "He looks around slowly.")] == beklenen


FENERCI = "A man in his late 60s with silver stubble. He wears a heavy navy raincoat and brown ankle boots."
MERCEK = "Real live-action film frame shot on 35mm, natural film grain."


def _film(*sahneler):
    return [[a for a, *_ in v] for v in o.plan([f"{FENERCI} {yer} {eylem} {MERCEK}" for yer, eylem in sahneler])]


def test_firtina_iki_sahne_arasinda_susmaz():
    merdiven, oda = "Inside a narrow stairwell of the tower.", "Inside a small round lantern room, tall panes in iron frames."
    basi, sonu = (merdiven, "He runs up the stairs. Thunder rolls outside."), (oda, "He stumbles back as the storm bursts in.")
    assert _film(basi, (oda, "He climbs the final wet steps, shivering."), sonu) == [["firtina"]] * 3
    orta = o.plan([f"{FENERCI} {y} {e} {MERCEK}" for y, e in (basi, (oda, "He climbs the final wet steps."), sonu)])[1]
    assert orta[0][1] is True and orta[0][2] < -5                               # içeride: duvarın ardından
    assert _film((oda, "He climbs the wet steps."), basi, sonu)[0] == []        # fırtına daha başlamadı
    assert _film(basi, sonu, (oda, "He sits down."))[2] == []                   # sonrası bilinmiyor
    assert _film(basi, (oda, "The storm has passed and he breathes."), sonu)[1] != ["yagmur"]
    assert _film(basi, ("Elsewhere, in a quiet kitchen with a wooden table.", "He sits down."), sonu)[1] == []


@pytest.mark.parametrize("yer,eylem,ses", [
    ("Interior of a cramped attic room", "Kenan stands waist-deep in floodwater, swinging an axe.", ["su"]),
    ("Inside a wooden kitchen", "Water pours in through the broken door and rises around her knees.", ["su"]),
    ("Inside a submarine cabin", "Seawater bursts through the hull seam.", ["su"]),
    ("Inside a dim hallway", "She wades through the black water toward the stairs.", ["su"]),
    ("Inside a cottage", "He shields a tiny candle. The water surges against the timber walls.", ["su"]),
    ("Inside a flooded basement", "The floodwater climbs the stairs behind him.", ["su"]),
    ("Inside a small house, rain hammering the roof", "Floodwater rushes in under the door.", ["su", "yagmur"]),
    ("Inside a flooded basement", "He holds a lamp.", ["magara"]),
    # Oda su basmış değil: ışık, küvet, bardak, ekran, çekilmiş ya da duran su, izi kalan sel
    ("Inside a study", "Moonlight floods the room and memories flood back.", []), ("Inside a bathroom", "Water rises to her chin in the bathtub.", []),
    ("Inside a kitchen", "Water pours into the glass on the table.", []), ("Inside a laboratory", "The churning water in the glass tank glows.", []),
    ("Inside an office", "The water level is rising on the screen.", []), ("Inside a library", "Ankle-deep in paper, he reads.", []),
    ("Inside a cottage", "Brown floodwater stains mark the wall.", []), ("Inside a cottage", "The flood water has finally drained away.", []),
    ("Inside a cellar", "He stands knee-deep in still black water.", []), ("Inside a throne room", "Rushing water pours from the marble fountain.", []),
])
def test_su_basmis_odada_su_duyulur(yer, eylem, ses):
    assert adlar(yer, eylem) == ses


def test_su_basmis_odada_su_sonraki_sahnede_susmaz():
    """b5t229ac: ev su altındaydı, üç sahnede de su sesi yoktu."""
    oda = "Interior of a cramped attic room with low wooden beams."
    sel, el = (oda, "He stands waist-deep in floodwater."), (oda, "He spots a small hand behind the broken beam.")
    assert _film(sel, el, (oda, "He pulls the girl up.")) == [["su"]] * 3
    assert _film(el, sel)[0] == []                                               # su daha basmadı
    for biter in ("The water has drained and he sits down.", "The next morning he sweeps the floor.", "He climbs out through the roof window."):
        assert _film(sel, (oda, biter))[1] == [], biter
    assert _film(sel, ("Elsewhere, in a quiet kitchen with a wooden table.", "He sits down."))[1] == []


@pytest.mark.parametrize("yer,eylem,ses", [
    # "slow orbit" kameranın dönmesidir: tek sahnede yağmur, şelale ya da deniz altı sesi kesiliyordu
    ("An attic apartment on a rainy evening", "They look out at the rain. Medium shot, slow orbit.", ["yagmur"]), ("A sandy seabed with a sunken ship", "A shark glides past. Wide shot, slow orbit.", ["sualti"]),
    ("A rainy street", "The camera orbits around the man.", ["yagmur"]), ("A rainy street", "A sweeping orbit shot circles him.", ["yagmur"]),
    ("A rainy street", "The camera moves in slow orbit.", ["yagmur"]), ("A rainy street", "The camera glides in an orbit around him.", ["yagmur"]),
    ("A rainy street", "Low orbit around the man.", ["yagmur"]), ("A rainy street", "The camera drifts in orbit around her.", ["yagmur"]), ("A rainy glass dome in orbit", "", []),
    ("A ship in low earth orbit, rain of sparks", "", []), ("A rainy dome", "An orbital station turns overhead.", []), ("A rainy world", "The probe orbits the red planet.", []),
    # Boş olan şapkadır, pazar değil
    ("A crowded night market street", "He looks into the empty top hat.", ["kalabalik"]), ("A market street, empty and closed", "", []),
    ("A flat plain of sea ice", "It shuffles against the wind.", ["ruzgar"]), ("A flat plain of sea ice", "The penguin pushes into the crowd of its huddle.", ["ruzgar"]),
    ("A town square", "The crowd cheers as a flock of birds rises.", ["kalabalik"]), ("A frozen sea in Alaska, blowing snow", "The dog leads the team.", ["ruzgar"]), ("A frozen sea", "", ["ruzgar"]),
    ("The open English Channel, cold grey waves", "She swims.", ["dalga"]), ("A white studio", "Her hair falls in dark waves over her shoulders.", []), ("An abandoned sky-city of rusted towers", "", ["ruzgar"]),
    ("A small railway station in the eighteen-nineties", "The dog waits on the platform.", []), ("A small railway station in the eighteen-tens", "", []),
    ("A small railway station", "The eighteen-year-old girl waits on the platform.", ["gar"]),
])
def test_tek_sahnede_kesilen_ya_da_yanlis_calan_ses(yer, eylem, ses):
    assert adlar(yer, eylem) == ses


def test_ayni_acik_yerde_ses_sahneden_sahneye_degismez():
    bahce, orman, cati = "A quiet village garden with a low wall.", "A snowy pine forest at dusk.", "A flat rooftop of a high-rise in a futuristic city."
    assert _film((bahce, "She rides a bicycle."), (bahce, "She walks as the grass moves in the wind."), (bahce, "She sits down.")) == [["kus"]] * 3
    assert _film((bahce, "She rides a bicycle."), (bahce, "A howling wind bends the trees."))[1] == ["ruzgar"]      # sert rüzgâr kuşu bastırır
    assert _film((orman, "The fox trots through the snow."), (orman, "The fox turns into the wind."), (orman, "The fox lies down.")) == [["ruzgar"]] * 3
    assert _film((cati, "Her scarf whips in the wind."), (cati, "She presses the button.")) == [["ruzgar"]] * 2
    assert _film((orman, "The fox turns into the wind."), ("Inside a warm wooden cabin.", "The fox sleeps."))[1] == []
    assert _film((orman, "The fox turns into the wind."), (orman, "The air is calm, no wind, the fox lies down."))[1] == []


def test_yazarin_kesintisiz_tiresi_ve_egik_kesmesi_okunur():
    p = [f"{HERO} Interior of a cramped attic room. He {x}. {STIL}" for x in ("stands waist\u2011deep in black water", "looks up")]
    assert [a for a, _, _ in o.plan(p)[0]] == ["su"]


def test_odadaki_ocak_sonraki_sahnede_susmaz():
    """alz5c0g9 (30 Aralık): demirci üç sahne boyunca aynı ocağın başındaydı, çıtırtı ilk sahnenin sonunda kesildi."""
    oda = "Interior of a modest stone forge, the forge stands on the right."
    yak, dok = (oda, "He walks toward the glowing forge as the flickering fire casts shadows."), (oda, "He pours the mixture into the pot.")
    assert _film(yak, dok, (oda, "He smiles faintly.")) == [["ates"]] * 3
    assert _film(dok, yak)[0] == []                                              # ateş daha yanmadı
    for biter in ("He walks out into the snow.", "He runs through the front door.", "He stamps out the flames.", "The hearth has gone cold.",
                  "Only ashes remain on the floor.", "He wakes, morning light on his face."):
        assert _film(yak, (oda, biter), dok)[1:] == [[], []], biter
    assert _film(yak, ("Elsewhere, in a quiet kitchen with a wooden table.", "He sits down."))[1] == []
    orman = "A forest clearing at night."
    assert _film((orman, "He sits by the campfire."), (orman, "He runs between the trees."))[1] == ["gece"]      # dışarıda ateş geride kalır


def test_kucuk_beden_yeri_kucultmez():
    yer = "The dried riverbed is a vast expanse of cracked mud."
    assert [a for a, *_ in o.sahne_sesleri(yer, "The fox kit runs, its tiny legs drive hard, tiny white-tipped paws trembling.")] == ["ruzgar"]
    assert o.sahne_sesleri(yer, "A tiny village stands on it.") == []


def test_kare_metninden_cikan_gok_gurultusu_sesten_cikmaz():
    yer = "A bare hill under grey clouds."
    for eylem in ("He walks on. Thunder rolls in the distance.", "He walks on while thunder rolls overhead.", "Lightning flashes behind him.",
                  "He walks through the rain, distant lightning on the horizon."):
        assert _film((yer, eylem), (yer, "He kneels.")) == [["firtina"], []], eylem
    for eylem in ("He runs like lightning.", "His voice is like thunder.", "He pats Thunder on the neck."):
        assert "firtina" not in sum(_film((yer, eylem), (yer, "He kneels.")), []), eylem


@pytest.mark.parametrize("yer, eylem, beklenen", [
    ("Inside a yellow taxi at night.", "He drives along the wet street, streetlights slide past the window.", ["araba"]),
    ("Inside a moving car, rain on the windshield.", "She looks out of the window.", ["araba", "yagmur"]),
    ("Inside an old truck.", "Her hands on the steering wheel, the truck rolls forward.", ["araba"]),
    ("A desert road.", "She sits behind the wheel, the empty road stretches ahead.", ["araba"]),
    ("The back seat of an old car at night.", "Streetlights slide past the window.", ["araba"]),      # yer ad öbeğiyle de yazılır
    ("The interior of a small yellow taxi.", "Streetlights slide past the window.", ["araba"]),
    ("The driver's seat of a taxi.", "Trees rush past.", ["araba"]),
    ("The cabin of a delivery truck.", "He drives along the coast.", ["araba"]),
    ("A yellow taxi on a night avenue, seen from the passenger seat.", "Streetlights slide past the window.", ["araba"]),
    ("Inside an old car.", "She looks out, streetlights sliding past.", ["araba"]),
    ("Inside an old car.", "The car is racing across the bridge.", ["araba"]),
    ("Inside an old car.", "She grips the seat as the car picks up speed.", ["araba"]),
    ("Inside an old car.", "She picks up the phone.", []),
    ("Inside a parked car at night.", "He drives his fist into the wheel.", []),
    ("Inside a garage.", "He sits behind the wheel of a car.", []),
    ("The interior of a car showroom.", "City lights slide past the window.", []),
    ("Inside a moving subway car at night.", "City lights slide past the window.", ["tren"]),
    ("Inside the dining car of the night train.", "Trees rush past outside.", ["tren"]),
    ("Inside a toy car.", "A mouse drives across the carpet.", []),
    ("Inside a car.", "He drives fast, then slams the brakes and gets out.", []),
    ("On a ship.", "He stands behind the wheel of the ship and steers through the storm.", ["firtina"]),
    ("A coastal road.", "A red car drives along the cliff.", ["ruzgar"]),                  # araba dışarıdan görülüyor
])
def test_giden_arabanin_ici(yer, eylem, beklenen):
    assert [a for a, *_ in o.sahne_sesleri(yer, eylem)] == beklenen


def test_giden_araba_sonraki_sahnede_susmaz():
    taksi = "Inside a yellow taxi with worn leather seats."
    surer, bakar = (taksi, "He drives down the empty road."), (taksi, "He glances up at the mirror.")
    assert _film(surer, bakar, (taksi, "He pulls over and climbs out.")) == [["araba"], ["araba"], _film((taksi, "He pulls over and climbs out."), bakar)[0]]
    assert "araba" not in _film(bakar, surer)[0]                    # araba daha yola çıkmadı
    assert "araba" not in _film(surer, ("Elsewhere, in a quiet kitchen.", "He sits down."))[1]


def test_eski_kentte_yuruyen_filmde_sokagin_sesi_kesilmez():
    """31 Aralık 15:00 denemesinin konusu: iki kişi ve bir hayvan eski bir kentin taş sokaklarında. Hiç ortam sesi yoktu."""
    k = "A man in his mid-thirties, about 1.80 m tall, with short dark hair, wearing a brown leather jacket and worn leather boots."
    yer = "Narrow cobblestone street of an old stone city at dawn, tall sandstone houses with wooden shutters, a stone arch at the far end."
    iki = "Second character: Leyla, a woman in her late twenties with a long black braid, wearing an olive coat."
    p = [f"{k} {yer} {iki} {e} Real live-action drama film frame, 50mm lens." for e in (
        "He walks down the street beside Leyla while a grey donkey follows them on a rope.",
        "He kneels by the wall as a light wind moves Leyla's coat.",
        "He pushes the wooden door open and steps into the dark house.")]
    assert o.plan(p) == [[("kent", False, o.HAFIF_DB)], [("kent", False, o.HAFIF_DB)], []]


@pytest.mark.parametrize("sahne,var", [
    ("He lifts the lid and bees crawl over the honeycomb.", True), ("A low hum from inside the beehive.", True), ("The beehive buzzes on the grass.", True),
    ("The workers move like busy bees.", False), ("She wears her hair in a beehive bun and hums a tune.", False), ("He opens the empty beehive.", False),
    ("Dead bees lie on the floor.", False), ("The bees are gone.", False), ("The beehive stands by the fence.", False), ("A phone is buzzing on the table.", False),
    ("A painting of three bees hangs there.", False), ("Bees hover outside the window.", False), ("A swarm of drones is buzzing over the city.", False)])
def test_ari_yalniz_canli_kovanda_vizildar(sahne, var):
    assert o._arili([o._DISARISI.sub(" ", sahne)]) == [var]


def test_kovan_tasinirken_film_boyunca_vizildar():
    """31 Aralık'ta yazılan "Arıcı" filmi: adam kovana sarılıp yürüyor, içinden vızıltı geliyor diye yazıyordu, hiç duyulmuyordu."""
    k = "A 75-year-old man with short white hair, wearing a long charcoal linen tunic and brown leather boots."
    yer = "The dusty farm path lies on the left, the old wooden barn stands on the right."
    kovan = "Key object: the beehive, a wooden beehive with a small smoking hole."
    p = [f"{k} {yer} {kovan} {e} Real live-action period film frame, natural film grain." for e in (
        "He walks along the path, both of his arms wrapped around the beehive.",
        "He pulls the beehive tighter against his chest. The rhythmic buzzing vibrates through the wooden edges.",
        "He opens the lid, revealing a tiny grey bird chick nestled among the bees.")]
    assert o.plan(p) == [[("kus", False, 0.0), ("ari", False, 0.0)]] * 3             # kuşların düzeyi değişmez, vızıltı eklenir
    assert o.plan([x.replace("The dusty farm path", "At night, the farm path") for x in p]) == [[("gece", False, 0.0)]] * 3
    assert not any("ari" in [a for a, _, _ in v] for v in o.plan([x.replace("He opens the lid", "Rain falls. He opens the lid") for x in p])[2:])


@pytest.mark.parametrize("yer,eylem,beklenen", [
    ("Exterior of a quiet 18th-century riverbank, damp wooden planks.", "He shoves the boat.", ["kiyi"]), ("A wide river at dawn, a faint mist rises from the surface.", "He waits.", ["kiyi"]),
    ("A riverbank at noon, a wooden boat on the mud.", "He pulls the rope.", ["kiyi"]), ("The calm gray sea below the pier.", "He rows.", ["kiyi"]), ("The foggy harbor of an old town.", "He walks.", ["kiyi"]),
    ("A wooden pier on a lake at noon.", "He sits.", ["kiyi", "kus"]), ("A calm lake at night.", "He sits.", ["kiyi", "gece"]),
    # Akan, dalgalı, donmuş, yağmurlu su ve oda içi
    ("The riverbank with muddy slopes, the raging river lies on the left.", "He drags the boat.", ["dere"]), ("A quiet river.", "He slips into the roaring rapids.", ["dere"]), ("A calm mountain stream.", "He drinks.", ["dere"]),
    ("A sandy beach at noon.", "The waves roll in.", ["dalga"]), ("The quiet harbor in heavy rain.", "He walks.", ["yagmur", "dalga"]), ("A quiet frozen river in winter.", "He walks.", []),
    ("Inside a small kitchen, a painting of a calm lake.", "He eats.", [])])
def test_durgun_su_dere_ve_dalga_gibi_duyulmaz(yer, eylem, beklenen):
    assert adlar(yer, eylem) == beklenen


def test_sisli_nehirde_ses_sahneden_sahneye_degismez_ve_ocak_disaridan_duyulmaz():
    """bvjcs0b9 (31 Aralık 21:00): durgun nehirde ateş + dalga, ateş + dere, ateş + dalga çalıyor, ses tanıma modeli yağmur duyuyordu."""
    k = "A young apprentice boy, about ten, pale skin, short messy black hair, wearing a rough linen shirt and worn leather boots."
    yer = ("Exterior of a quiet 18th-century riverbank, damp wooden planks form a ramp for the heavy boat; the water glistens under a pale grey sky, a faint mist rises from the surface, "
           "and the soft firelight from a nearby hearth flickers on the wet wood.")
    p = [f"{k} {yer} {e} Real live-action period film frame, natural film grain." for e in (
        "He shoves the massive boat forward; the shoreline stretches across the lower frame.", "He slides his fingers along the oily planks; a spray of water arcs from the hull.",
        "He pulls the boat onto the sand; the hearth light is now a warm amber glow.")]
    assert o.plan(p) == [[("kiyi", False, o._SES_DB["kiyi"])]] * 3
    # otonom_ayni dışarıdaki ocağı yerde yanan küçük ateşe çevirir: o zaman görünür, suyun ardından duyulur
    ates = [x.replace("the soft firelight from a nearby hearth flickers on the wet wood", "a small fire burns in a ring of stones on the ground beside the shed").replace("the hearth light", "the firelight") for x in p]
    assert [[a for a, _, _ in v] for v in o.plan(ates)] == [["kiyi", "ates"]] * 3
    assert adlar("A snowy yard at night, the glow of the fireplace in the window.") == [] and adlar("A campfire on the shore of a calm lake at night.")[0] == "ates"


@pytest.mark.parametrize("cumle,var", [
    ("The goat's bell jingles softly.", True), ("The goat\u2019s hooves find balance, the tiny silver bell jingling with each careful move.", True), ("The bell on the lamb's collar chimes.", True),
    ("He hears the tinkling of the goat's small bell.", True), ("The goat walks, its bell silent.", False), ("The shop door bell jingles as the dog enters.", False), ("The cow's bell clanks.", False),
    ("The church bell rings as the dog runs.", False), ("The dog runs past the bell tower, its tags jingling.", False), ("The goat looks up. He rings the bell.", False), ("Soft light highlights the bell's shine on the goat's neck.", False)])
def test_zil_yalniz_hayvanin_boynunda_calarken_duyulur(cumle, var):
    assert o._zilli(cumle) == var


def test_eski_kentin_avlusunda_ruzgar_degil_kent_ve_kecinin_zili_duyulur():
    """bipddbg3 (31 Aralık 15:00): güneşli avluda taşların arasındaki yarık "ravine" diye yazıldı, film boyunca rüzgâr esti; yakından görünen zil sessizdi."""
    k = "A man in his late thirties, sturdy build, weathered olive skin, wearing a brown wool coat and dark boots."
    yer = "The ancient stone-paved courtyard of the old town stretches beneath a pale blue sky, warm midday sun casting soft shadows. A gentle breeze stirs the dust."
    p = [f"{k} {yer} {e} Real live-action film frame, natural film grain." for e in (
        "He steadies the plank across the dark ravine, both hands gripping its ends.",
        "The goat's hooves find balance, the tiny silver bell jingling with each careful move.",
        "He smiles while the goat's bell jingles softly.")]
    kent, zil = ("kent", False, o.HAFIF_DB), ("zil", False, o.ZIL_DB)
    assert o.plan(p) == [[kent], [kent, zil], [kent, zil]]
    ucurum = [x.replace("courtyard of the old town", "plaza of the old town beside a deep gorge") for x in p]
    assert [v[0][0] for v in o.plan(ucurum)] == ["ruzgar"] * 3


@pytest.mark.parametrize("yer,icerde", [
    ("Inside the narrow alley, wet walls.", False), ("Inside the dark city street", False), ("Inside the walled courtyard of the palace.", False),
    ("Inside the courtyard house.", True), ("Inside the street cafe.", True), ("Inside the secret passage.", True), ("Inside the covered alley.", True), ("Inside a school hall.", True)])
def test_sokagin_ici_acik_havadir(yer, icerde):
    assert o._icerde(yer) == icerde


def test_eski_kentte_gecide_giren_kahramanin_ardinda_meydanin_sesi_surer():
    """yerel_73: avcı eski kentin meydanında koşuyor, tilkiyi dar geçitte buluyor. Kuş sesi yalnız ilk sahnede vardı."""
    k = "A man in his late 40s, sturdy build, wearing a brown wool coat and heavy leather boots."
    yer = "The historical city square with uneven cobblestone pavement. The narrow stone passage lies on the left, the ancient limestone walls stand on the right."
    stil = "Real live-action drama film frame, 50mm lens."
    p = [f"{k} {yer} He runs across the cobblestones toward the narrow passage. {stil}",
         f"{k} Inside the narrow stone passage. He kneels beside the trapped fox. {stil}",
         f"{k} {yer} He pulls the fox toward the light. The light catches the floating dust motes in the air, his scarf flying behind him. {stil}"]
    assert o.plan(p) == [[("kent", False, o.HAFIF_DB)]] * 3
    assert o.plan([p[0], p[1].replace("narrow stone passage", "secret passage"), p[2]])[1] == []
    assert o.plan([x.replace("historical city square", "ruined ancient city square") for x in p]) == [[("ruzgar", False, o.HAFIF_DB)]] * 3            # yıkıntıda güvercin yok, hafif rüzgâr var


@pytest.mark.parametrize("yer,eylem,ses", [
    ("A dusty neighborhood street with cracked asphalt and low brick walls.", "The pane shatters. Tiny glass fragments glisten on the ground.", "kent"),
    ("The front yard of a small wooden house.", "A boy throws a ball to his sister.", "kent"),
    ("A quiet residential street, two parked cars by the kerb.", "He walks home.", "kent"),
    ("A quiet residential street, cars rushing past.", "He walks home.", None),
    ("A quiet residential street at night.", "He walks home.", None),
    ("A residential street in the city.", "He walks home.", "trafik"),
    ("Interior of a suburban house.", "She sits by the window.", None)])
def test_sakin_mahalle_sokagi_sessiz_kalmaz(yer, eylem, ses):
    assert [a for a, _, _ in o.sahne_sesleri(yer, eylem)] == [ses] * bool(ses)


KASABA = "A sunny village hillside with a winding paved road. The road lies on the left, stone houses stand on the right. Clear blue sky."
SAGANAK = "A cozy residential neighborhood with terracotta-roofed houses and cobbled ground. Grey sky, steady rain falling."
DENIZ = "The churning ocean lies on the left, the jagged black cliffs stand on the right. Steady rain falls from a grey sky."
SISLI = "The misty harbor lies on the left, the wooden pier stands on the right. Thick pale fog."


@pytest.mark.parametrize("dunya,yer,eylem,ses", [
    # 102 denemede tek sahnede susan ya da değişen sesler (yerel_12, 13, 3, 4, 30, 78, 32)
    (KASABA, "Elsewhere, on the steep stone stairs, under a pale clear blue sky.", "He descends the stone stairs rapidly.", ["kus"]),
    (SAGANAK, "Elsewhere, a steep wooden ladder leans against the terracotta tiles, in daylight.", "He climbs the wooden ladder.", ["yagmur"]),
    (DENIZ, "Elsewhere, on the wet black rocks.", "He pulls the grandson onto the wooden boat.", ["yagmur", "dalga"]),
    (DENIZ, "Elsewhere, out in the open water below the cliffs.", "He rows hard.", ["yagmur", "dalga"]),
    (SISLI, "Inside the small round wooden boat.", "He pulls the heavy hemp rope.", ["kiyi"]),
    (SISLI, "Elsewhere, on the wet rocky shore.", "He grips the box.", ["kiyi"]),
    # Başka yer gerçekten başka bir yerse filmin sesi oraya taşınmaz
    (KASABA, "Elsewhere, in a quiet kitchen with a wooden table.", "He sits down.", []),
    (KASABA, "Elsewhere, at the bottom of the deep stone well, round stone walls close on every side.", "He looks up.", ["magara"]),      # kasabanın kuşu değil, kuyunun damlası
    (KASABA, "Elsewhere, inside the old greenhouse.", "He waters a plant.", []),
    (SAGANAK, "Elsewhere, in a quiet kitchen with a wooden table.", "He sits down.", []),
    (SAGANAK, "Elsewhere, on a dusty desert road under a blue sky.", "He walks on.", ["ruzgar"]),
    (DENIZ, "Elsewhere, on the rocks of a sunny mountain meadow.", "He sits down.", ["kus"]),
    (SISLI, "Inside the small cabin of the boat.", "He sits down.", []),
    (SISLI, "Elsewhere, in the narrow street of the town.", "He walks on.", []),
])
def test_baska_kosede_cevrenin_sesi_susmaz(dunya, yer, eylem, ses):
    film = _film((dunya, "He looks around slowly."), (yer, eylem), (dunya, "He walks on slowly."))
    assert film[1] == ses, film
    assert film[0] == film[2] != []


def test_yagmurdan_iceri_girince_yagmur_disarida_surer():
    sokak = "Dark cobblestone street at night, wet and reflective, heavy rain falling."
    kosu, atolye, oda = (sokak, "Soaked, he runs toward the shop lights."), ("Inside the small dark workshop, wooden counters, at night.", "He leans forward."), \
        ("Inside the dim bedroom, a heavy wooden bed, at night.", "He leans over the bed.")
    assert _film(kosu, atolye, oda) == [["yagmur"]] * 3
    ic = o.plan([f"{FENERCI} {y} {e} {MERCEK}" for y, e in (kosu, atolye)])[1]
    assert ic[0][1] is True and ic[0][2] < -5                                   # duvarın ardından
    for yer, eylem in (("Inside the small workshop, sunlit wooden counters, in daylight.", "He leans forward."),       # başka gün
                       ("Inside the small dark workshop, at night.", "The rain has stopped and he breathes."),
                       ("Inside the deep underground tunnel, at night.", "He walks on.")):
        assert "yagmur" not in _film(kosu, (yer, eylem))[1], yer
    assert _film((sokak, "He runs toward the shop lights."), atolye)[1] == []       # ıslandığı yazmıyor: aradan ne kadar geçtiği bilinmiyor


def test_kaya_tuneli_ve_yikik_dunya():
    magara = "Interior of a vast limestone cavern with a pale sand floor."
    assert _film((magara, "He looks around."), (magara, "He walks on."), ("Inside a narrow rock tunnel at the top of the stairway, rough ochre walls.", "He crawls on."))[2] == ["magara"]
    assert _film((magara, "He looks around."), (magara, "He walks on."), ("Inside a narrow kitchen, white walls.", "He sits down."))[2] == []
    yikik, saglam = "Exterior of a ruined metropolitan street, cracked asphalt covered in thick sand.", "Exterior of a wide metropolitan street, clean asphalt."
    gar = ("Inside the subway station.", "He plays the wooden violin.")
    assert _film((yikik, "He walks on."), (yikik, "He runs."), gar)[2] == [] and _film((saglam, "He walks on."), (saglam, "He runs."), gar)[2] == ["gar"]


@pytest.mark.parametrize("yer,eylem,ses", [
    ("Elsewhere, in the dry creek bed, under a pale dusty blue sky.", "She steers the horse down the slope toward the creek bed.", ["ruzgar"]),
    ("A dry creek bed below a wooden bridge.", "Water rushes back, the river roars toward them.", ["dere"]),
    ("The riverbank with muddy slopes. The rushing river lies on the left, white foamy waves in the water.", "He runs.", ["dere"]),
    ("A river mouth where the river meets the sea, white foamy waves.", "He runs.", ["dalga"]),
    ("Elsewhere, out in the choppy dark water below the ice floes.", "He swims.", ["dalga"]),
    ("Elsewhere, in the churning white foam below the ship.", "He swims.", ["dalga"]),
    ("Interior of a bustling Roman market hall with stone pillars.", "He hauls the dough.", ["kalabalik"]),
    ("Interior of an empty Roman market hall with stone pillars.", "He hauls the dough.", []),
    ("Interior of a dim 17th-century Ottoman tavern, stone floors.", "He holds the barrel.", []),
    ("Interior of a dim 17th-century Ottoman tavern, stone floors.", "The other customers laugh.", ["lokanta"]),
    # Uçuşan toz, ufak çizik, sandıktan çıkan gölge eski kenti susturmaz; uçan kent, minyatür ve yanardağ susturur
    ("Ancient stone city plaza, clear air with floating dust motes.", "He walks.", ["kent"]),
    ("Ancient stone city plaza.", "Tiny scratches on the glass catch the sun.", ["kent"]),
    ("Ancient stone city plaza.", "A massive shadow erupts from the chest.", ["kent"]),
    ("An ancient floating stone city plaza.", "He walks.", []),
    ("A tiny ancient stone city plaza on a table.", "He walks.", []),
    ("The ancient stone plaza of a ruined city, paved with cracked grey marble slabs.", "He walks.", ["ruzgar"]),
    ("A crumbling ancient stone amphitheater.", "He walks.", ["ruzgar"]),
    ("Interior of a ruined city palace.", "He walks.", []),
    ("A map of the ruined city on a table.", "He points at it.", []),
    ("Ancient stone city plaza below a volcano.", "The mountain erupts.", []),
])
def test_102_denemede_bulunan_yanlis_sesler(yer, eylem, ses):
    assert [a for a, *_ in o.sahne_sesleri(yer, eylem)] == ses


def test_ucurumun_basinda_guvercin_degil_ruzgar():
    meydan = "Ancient stone city plaza with cracked cobblestones. The deep drop lies on the left."
    assert _film((meydan, "He runs."), (meydan, "He clings to a stone on the cliff edge."), (meydan, "He stands up.")) == [["ruzgar"]] * 3
    assert _film((meydan, "He runs."), (meydan, "He stands up.")) == [["kent"]] * 2


@pytest.mark.parametrize("yer,eylem,ses", [
    ("A steep rocky mountain cliffside during a heavy blizzard, thick snow swirling.", "She holds the lamb amidst the storm.", ["ruzgar"]),
    ("A narrow snowy mountain road at dusk.", "She carries the dog through the storm.", ["ruzgar"]),
    ("A caravan camp among the dunes.", "The storm swallows the tents.", ["ruzgar"]),
    ("A narrow snowy mountain road at dusk.", "Thunder rolls, the storm turns the snow to rain.", ["firtina"]),
    ("A fishing village.", "The storm tears at her snow-white sail.", ["firtina"]),
    # Perondaki kamera trenin içinde değildir
    ("The train station platform is made of polished grey granite.", "The mother steps down. A warm light from the train interior hits them.", ["gar"]),
    ("The train station platform is made of polished grey granite.", "He leaps onto the roof of the train.", ["tren"]),
])
def test_kar_firtinasi_ve_peron(yer, eylem, ses):
    assert [a for a, *_ in o.sahne_sesleri(yer, eylem)] == ses


def test_kalabalik_yakin_planda_susmaz():
    gar, carsi = "Interior of a massive grand railway station with high vaulted ceilings.", "A wide stone square in an old town."
    basi, sonu = "He walks through the crowd of people.", "The crowd of passengers parts."
    assert _film((gar, basi), (gar, "He blows the whistle toy."), (gar, sonu)) == [["kalabalik", "gar"]] * 3
    assert _film((carsi, basi), (carsi, "The square is empty and silent now."), (carsi, sonu))[1] != ["kalabalik"]
    assert "kalabalik" not in _film((gar, basi), (gar, "He blows the whistle toy."), (gar, "He sits down."))[1]


KOY, GUVERTE, KULUBE = ("A village street in heavy rain, muddy ground, wooden houses.", "A fishing boat deck in a heavy storm, waves crashing over the rail.",
                        "A snowy mountain cabin, frost on the windows, a crackling fireplace, a worn wooden chair.")


@pytest.mark.parametrize("son", ["The rain has finally stopped.", "She opens her hand as the sun breaks through the clouds.", "The sun comes out and warms her face.",
                                 "The storm is over.", "The storm passes and a pale light fills the street.", "Dark clouds begin to clear.", "A beam of sunlight pours through a gap in the clouds."])
def test_dinen_yagmur_bir_daha_yagmaz(son):
    assert _film((KOY, "She patches the roof."), (KOY, son), (KOY, "She lifts the bucket.")) == [["yagmur"], ["kus"], ["kus"]]


@pytest.mark.parametrize("son", ["The storm passes over the village.", "She works until the storm ends.", "Rain pours over the roof.", "Dark clouds roll in.", "The sky darkens.", "The crowd parts.",
                                 "The sun breaks through the clouds while the rain still falls.", "The clouds part and lightning strikes the tower."])
def test_suren_yagmur_dinmis_sayilmaz(son):
    assert _film((KOY, "She patches the roof."), (KOY, son))[1][0] in ("yagmur", "firtina")


def test_firtina_dinince_deniz_kalir_yeniden_yaginca_doner():
    assert _film((GUVERTE, "He ties the rope."), (GUVERTE, "The storm calms."), (GUVERTE, "He mends the net."), (GUVERTE, "Rain falls again on the deck.")) == [["firtina", "dalga"], ["dalga"], ["dalga"], ["firtina", "dalga"]]


@pytest.mark.parametrize("eylem,ses", [
    ("She walks out into the deep snow and ties the scarf to a wooden cross.", []), ("She steps outside, holding the lantern.", []), ("She opens the door and walks into the snowy yard.", []),
    ("She walks to the window.", ["ates"]), ("She looks out into the night.", ["ates"]), ("She steps out of the shadows into the light.", ["ates"]), ("Snow falls outside.", ["ates"]),
])
def test_disari_cikinca_odanin_atesi_duyulmaz(eylem, ses):
    assert _film((KULUBE, "She knits a scarf."), (KULUBE, eylem)) == [["ates"], ses]


def test_firtinaya_cikinca_firtina_duvarin_ardinda_kalmaz():
    kamara = "A small boat cabin during a storm, water dripping through the ceiling, a swinging lantern."
    k = "A 40-year-old woman in a blue coat."
    ic, dis = o.plan([f"{k} {kamara} She ties the rope. Real film frame.", f"{k} {kamara} She steps out onto the deck. Real film frame."])
    assert ic[0][:2] == ("firtina", True) and dis[0][:2] == ("firtina", False)


@pytest.mark.parametrize("yer,ses", [
    ("A windy hilltop meadow at golden hour, tall grass, an old oak tree.", ["kus", "ruzgar"]), ("A hilltop meadow in a howling wind.", ["ruzgar"]), ("A hilltop meadow at golden hour, tall grass.", ["kus"]),
    ("The stone terrace of Galata Tower, the vast Bosphorus sea on the left, wind whipping through the air.", ["dalga", "ruzgar"]), ("A quiet beach at dawn, wet sand.", ["dalga"]),
    ("A meadow with a gentle wind.", ["kus"]), ("A windy forest path in heavy rain.", ["yagmur"]),
])
def test_ruzgarli_yer_eser(yer, ses):
    assert _film((yer, "She holds the string."), (yer, "She smiles.")) == [ses] * 2


@pytest.mark.parametrize("yer,eylem,ses", [
    ("A white-water river between high walls of rock, a yellow rubber raft with six people in helmets.", "The raft lifts its nose.", ["dere"]),
    ("A wide calm river in the morning mist, a narrow racing boat.", "The rowers lean back together.", ["kiyi"]),
    ("A wrestling field of green grass surrounded by thousands of spectators.", "He grips his opponent.", ["kalabalik"]),
    ("A football stadium at night, bright floodlights, packed stands.", "He places the ball on the spot.", ["kalabalik"]),
    ("A football stadium at night, empty stands.", "He places the ball on the spot.", []),
    ("An old opera house stage, golden balconies filled with spectators.", "She sings.", []),
    ("A town square, a stone wall with a photograph of thousands of people.", "He looks at it.", []),
    ("High in the open blue sky above green fields and small clouds.", "He falls face down with arms spread.", ["ruzgar"]),
    ("A round threshing floor of packed earth, two oxen pulling a heavy board.", "He holds the reins.", ["kus"]),
])
def test_gunluk_konularin_yerleri(yer, eylem, ses):
    assert [a for a, *_ in o.sahne_sesleri(yer, eylem)] == ses


@pytest.mark.parametrize("yer,eylem,ses", [
    ("The small wooden dock stretches over gentle rippling water under a pale blue sky.", "He presses the cloth into the crack of the boat's hull.", ["kiyi"]),
    ("The small wooden dock stretches over gentle rippling water under a pale blue sky.", "The rising water recedes back into the sea.", ["kiyi"]),
    ("An old pier of grey planks above dark green water, ropes and a rusty ring.", "He ties the rope.", ["kiyi"]),
    ("A small rowboat on still water among tall reeds.", "He lifts the oar.", ["kiyi"]),
    ("A wooden pier stretches over the water. The open sea lies on the left.", "He ties the rope.", ["dalga"]),      # denizin dalgası denizindir
    ("A wooden dock over rushing water below a dam.", "He ties the rope.", []),
    ("A boat shed yard of packed earth, a bucket of water beside an upturned boat.", "He sands the hull.", []),
    ("A wooden dock over gentle water in heavy rain.", "He ties the rope.", ["yagmur"]),
    ("A wooden dock over frozen water, snow on the planks.", "He ties the rope.", []),
    ("A quiet kitchen, a toy boat on the water of a small basin.", "She smiles.", []),
])
def test_adi_konmamis_suyun_ustundeki_iskele(yer, eylem, ses):
    assert [a for a, *_ in o.sahne_sesleri(yer, eylem)] == ses


def test_acilan_kent_kapisinin_icinde_sokak_susmaz():
    sokak = "The ancient stone gate stands at the edge of a narrow cobblestone street in the old city."
    ic = "Inside the dim interior of the ancient gate, a narrow stone chamber with faint light, in daylight."
    assert _film((sokak, "He leans against the gate."), (sokak, "He shifts his grip."), (ic, "He smiles.")) == [["kent"]] * 3
    assert _film((sokak, "He leans against the gate."), ("Inside the dim interior of the old house, a narrow room.", "He smiles."))[1] == []


def test_sokaga_acik_kapidan_iceri_girince_sokak_birden_susmaz():
    """edlce93w (2 Ocak 15:00): iki sahne boyunca süren sokak sesi klinik merdiveninde bıçakla kesilir gibi bitiyordu."""
    sokak = "A narrow ancient stone street in an old town, cobblestones uneven and damp, stone walls on both sides."
    merdiven = "Inside a narrow stairwell, steep wooden stairs along a round stone wall, in daylight."
    kapi = "He lowers the dog gently. The clinic’s wooden door stands open, warm light spilling out onto the cobbles."

    def son(yer, eylem, once="He climbs the slope."):
        return o.plan([f"{FENERCI} {y} {e} {MERCEK}" for y, e in ((sokak, once), (sokak, "He pauses."), (yer, eylem))])

    acik, kisik = ("kent", False, o.HAFIF_DB), ("kent", False, o.HAFIF_DB + o.IC_DB)
    assert son(merdiven, kapi) == [[acik], [acik], [kisik]]
    assert son("Inside the small dusty room, made of old wood.", "He moves past the broken window toward the group.")[2] == [kisik]
    for yer, eylem in ((merdiven, "He lowers the dog gently."), (merdiven, "He closes the wooden door. The other door stands open."), (merdiven, "The wooden door stands closed, the box is open."),
                       ("Inside a dark crypt beneath the church, stone vaults.", kapi), (merdiven, f"{kapi} Moonlight falls at night."), (merdiven, f"{kapi} Snow covers the sill.")):
        assert son(yer, eylem)[2] == [], (yer, eylem)


KUYU, CIFTLIK = "Interior of a stone well chamber, damp earthen floor, rough stone walls, a wooden bucket on a rope.", "A quiet farm yard, a stone well, a red barn."


@pytest.mark.parametrize("yer,eylem,ses", [
    (KUYU, "He lowers the bucket.", ["magara"]),
    (KUYU, "He tips the bucket, letting a cool stream flow over the puppy.", ["magara"]),
    ("Elsewhere, at the bottom of the deep stone well, round stone walls, pale daylight far above.", "He looks up.", ["magara"]),
    ("Interior of a stone well-room, damp limestone walls.", "He looks up.", ["magara"]),
    ("Inside the dry, sand-filled stone well, in daylight.", "He digs.", []),
    ("In the well-lit kitchen of an inn.", "She smiles.", []),
    (CIFTLIK, "He leans over the well and looks inside the well.", ["kus"]),
    # Dökülen su dere değildir, ormandaki küçük dere deredir
    (CIFTLIK, "He tips the bucket, letting a cool stream flow over the dog.", ["kus"]),
    (CIFTLIK, "A clear stream pours from the jug into her palms.", ["kus"]),
    ("A forest path.", "He kneels by a small stream.", ["dere"]),
    ("Inside a small workshop.", "He rinses the cloth in the clear stream.", []),
    ("Inside a watermill by the river, a turning wheel.", "He lifts the sack.", ["dere"]),
])
def test_kuyunun_ici_damlar_dokulen_su_nehir_degildir(yer, eylem, ses):
    assert [a for a, *_ in o.sahne_sesleri(yer, eylem)] == ses


@pytest.mark.parametrize("yer,eylem,ses", [
    ("The rocky shoreline lies on the left, the dark churning sea lies on the right.", "The stormy sea churns violently in the distance.", ["dalga"]),
    ("The wet wooden floor of a small rowing boat. The stormy sea lies on the left.", "He pulls the oars.", ["dalga", "ruzgar"]),
    ("The wet wooden floor of a small rowing boat. The stormy sea lies on the left.", "Rain lashes his face.", ["firtina", "dalga"]),
    ("A fishing boat deck in a heavy storm, the stormy sea around it.", "He pulls the rope.", ["firtina", "dalga"]),
    ("The deck of a ship on a stormy sea.", "Lightning strikes the mast.", ["firtina", "dalga"]),
    ("A busy city street in the morning, a red tram, tall brick houses.", "He sits on the tram step with the cat in his lap.", ["trafik"]),
    ("A busy city street in the morning, tall brick houses.", "He sits on the red tram with the cat in his lap.", ["tren"]),
])
def test_firtinali_deniz_gok_gurultusu_degildir(yer, eylem, ses):
    assert [a for a, *_ in o.sahne_sesleri(yer, eylem)] == ses


def test_filmde_firtina_varsa_penceredeki_deniz_de_firtinadadir():
    atolye, kiyi = "Interior of a seaside workshop, an oak bench. The stormy sea shows through the windows.", "Elsewhere, on the shore beside the stormy sea."
    assert _film((atolye, "He sews the sail."), (kiyi, "He braces for the impact of the storm.")) == [["firtina", "dalga"]] * 2
    assert _film((atolye, "He sews the sail."), (kiyi, "He holds the sail.")) == [["dalga"], ["dalga", "ruzgar"]]
