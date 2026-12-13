"""Ses kütüphanesi taksonomisi: kategori -> (arama terimleri, tip, hedef adet).

`tip`:
  "ortam"  : sahne boyunca süren, döngülenebilen yatak sesi (rüzgâr, orman, trafik)
  "nokta"  : tek seferlik olay (kapı, cam kırılması, şimşek)
  "dongu"  : tekrar eden hareket (yürüme, koşma, kürek çekme) — nokta gibi yerleşir,
             ama olay penceresi boyunca döngülenebilir

Kategori adları, var olduğu yerde `mert_engine.prompt.parser.SFX_KEYWORDS`
kanonik adlarıyla AYNIDIR, böylece parser'ın verdiği ad doğrudan kategoriye düşer.
Parser'ın henüz üretemediği kategoriler de burada: onlara serbest-kelime CLAP
eşleşmesiyle ulaşılır. Parser taksonomisinin genişletilmesi ayrı iştir ve
PR #278 merge olmadan başlamaz (dosya kilidi).

Hedef adetler toplamı ~5.100. Her kategoride en az 8 klip hedeflenir: aynı sesin
her videoda tekrarlanmaması için (tohumlu top-k seçimi buna dayanır).
"""

# (kategori, arama terimleri, tip, hedef adet)
TAKSONOMI: list[tuple[str, tuple[str, ...], str, int]] = [
    # ─── İnsan hareketi ve bedeni (Mert'in özellikle istediği grup) ───────────
    ("footsteps", ("footsteps", "walking footsteps", "footstep single"), "dongu", 60),
    ("footsteps_running", ("running footsteps", "jogging footsteps"), "dongu", 40),
    ("footsteps_gravel", ("footsteps gravel", "walking gravel path"), "dongu", 30),
    ("footsteps_grass", ("footsteps grass", "walking on grass"), "dongu", 24),
    ("footsteps_wood", ("footsteps wooden floor", "walking wood planks"), "dongu", 24),
    ("footsteps_snow", ("footsteps snow", "walking in snow crunch"), "dongu", 24),
    ("footsteps_sand", ("footsteps sand", "walking on sand"), "dongu", 20),
    ("footsteps_water", ("footsteps puddle", "walking through water splash"), "dongu", 24),
    ("footsteps_stairs", ("footsteps stairs", "climbing stairs"), "dongu", 16),
    ("footsteps_heels", ("high heels walking", "heels on pavement"), "dongu", 16),
    ("footsteps_boots", ("boots walking", "heavy boots footsteps"), "dongu", 20),
    ("breathing", ("human breathing", "calm breath"), "dongu", 32),
    ("breathing_heavy", ("heavy breathing", "panting out of breath"), "dongu", 24),
    ("breath_single", ("single breath in", "gasp breath"), "nokta", 20),
    ("heartbeat", ("heartbeat", "heart beating pulse"), "dongu", 20),
    ("cough", ("cough", "coughing"), "nokta", 16),
    ("sneeze", ("sneeze", "sneezing"), "nokta", 12),
    ("swallow", ("swallowing", "gulp drink"), "nokta", 10),
    ("yawn", ("yawn", "yawning"), "nokta", 10),
    ("whistle", ("human whistling", "whistle tune"), "nokta", 12),
    ("clap_single", ("hand clap", "single clap"), "nokta", 12),
    ("applause", ("applause", "crowd clapping"), "ortam", 20),
    ("laughter", ("laughter", "people laughing"), "nokta", 24),
    ("crying", ("crying", "sobbing"), "nokta", 20),
    ("scream", ("scream", "shouting yell"), "nokta", 20),
    ("cloth_movement", ("clothes rustling", "fabric movement"), "dongu", 24),
    ("body_fall", ("body falling on floor", "person falling thud"), "nokta", 16),
    ("punch_hit", ("punch impact", "body hit"), "nokta", 20),

    # ─── Su ───────────────────────────────────────────────────────────────────
    ("water_splash", ("water splash", "splash into water"), "nokta", 32),
    ("swimming_pool", ("swimming pool ambience", "pool swimming water"), "ortam", 24),
    ("swimming_strokes", ("swimming strokes water", "person swimming"), "dongu", 16),
    ("river_stream", ("river stream flowing", "creek water"), "ortam", 36),
    ("waterfall", ("waterfall", "cascade water"), "ortam", 24),
    ("ocean_waves", ("ocean waves", "sea waves beach"), "ortam", 40),
    ("underwater", ("underwater ambience", "submerged water"), "ortam", 16),
    ("lake_shore", ("lake shore water lapping", "calm lake"), "ortam", 16),
    ("water_drip", ("water drip", "dripping tap"), "dongu", 20),
    ("water_pour", ("pouring water into glass", "water pour"), "nokta", 16),
    ("water_boiling", ("boiling water", "kettle boiling"), "ortam", 12),
    ("shower", ("shower running", "showering water"), "ortam", 12),
    ("fountain", ("fountain water", "garden fountain"), "ortam", 12),
    ("rowing", ("rowing boat oars", "oar in water"), "dongu", 12),
    ("boat_hull", ("boat hull water", "sailing boat water"), "ortam", 12),

    # ─── Hava ve iklim ────────────────────────────────────────────────────────
    ("wind", ("wind", "wind blowing"), "ortam", 48),
    ("wind_light", ("gentle breeze", "light wind leaves"), "ortam", 32),
    ("wind_storm", ("storm wind howling", "strong gale wind"), "ortam", 32),
    ("snow_wind", ("blizzard wind", "cold wind snow"), "ortam", 20),
    ("wind_through_trees", ("wind in trees", "wind through branches"), "ortam", 24),
    ("wind_desert", ("desert wind", "sand wind"), "ortam", 12),
    ("rain", ("rain", "gentle rain"), "ortam", 48),
    ("heavy_rain", ("heavy rain", "downpour rain"), "ortam", 32),
    ("rain_on_window", ("rain on window", "rain on glass"), "ortam", 16),
    ("rain_on_roof", ("rain on roof", "rain on tin roof"), "ortam", 16),
    ("storm", ("thunderstorm", "storm rain thunder"), "ortam", 24),
    ("thunder", ("thunder clap", "thunder rumble"), "nokta", 32),
    ("hail", ("hail storm", "hailstones"), "ortam", 10),
    ("snowfall", ("snowfall quiet", "snow falling ambience"), "ortam", 10),

    # ─── Doğa ortamları ──────────────────────────────────────────────────────
    ("forest_ambience", ("forest ambience", "woodland birds ambience"), "ortam", 40),
    ("jungle_ambience", ("jungle ambience", "rainforest ambience"), "ortam", 20),
    ("night_ambience", ("night ambience crickets", "quiet night outdoor"), "ortam", 32),
    ("meadow_ambience", ("meadow ambience", "field summer ambience"), "ortam", 20),
    ("mountain_ambience", ("mountain ambience wind", "alpine ambience"), "ortam", 12),
    ("desert_ambience", ("desert ambience", "arid wind ambience"), "ortam", 12),
    ("cave_ambience", ("cave ambience", "cavern drips reverb"), "ortam", 12),
    ("swamp_ambience", ("swamp ambience frogs", "marsh ambience"), "ortam", 12),
    ("beach_ambience", ("beach ambience", "seaside ambience gulls"), "ortam", 20),
    ("leaves_rustle", ("leaves rustling", "foliage rustle"), "dongu", 24),
    ("branch_break", ("branch breaking", "twig snap"), "nokta", 16),
    ("fire_crackling", ("fire crackling", "campfire"), "ortam", 32),
    ("earthquake_rumble", ("earthquake rumble", "ground rumble"), "nokta", 12),
    ("volcano_rumble", ("volcano rumble", "lava rumble"), "nokta", 10),
    ("avalanche", ("avalanche", "rockslide"), "nokta", 8),

    # ─── Hayvanlar ────────────────────────────────────────────────────────────
    ("dog_bark", ("dog barking", "dog bark single"), "nokta", 32),
    ("dog_growl", ("dog growling", "dog snarl"), "nokta", 12),
    ("cat_meow", ("cat meowing", "cat meow"), "nokta", 24),
    ("cat_purr", ("cat purring", "purr"), "dongu", 10),
    ("horse_neigh", ("horse neighing", "horse whinny"), "nokta", 16),
    ("horse_gallop", ("horse galloping", "horse hooves"), "dongu", 20),
    ("birds_chirping", ("birds chirping", "songbirds"), "ortam", 40),
    ("bird_wings", ("bird wings flapping", "wing flap"), "nokta", 16),
    ("seagull", ("seagulls", "gull cry"), "nokta", 12),
    ("rooster", ("rooster crowing", "cockerel"), "nokta", 12),
    ("chicken", ("chicken clucking", "hens"), "ortam", 12),
    ("cow_moo", ("cow mooing", "cattle"), "nokta", 12),
    ("sheep_bleat", ("sheep bleating", "lamb bleat"), "nokta", 12),
    ("goat", ("goat bleating",), "nokta", 10),
    ("pig_oink", ("pig oinking", "pigs grunting"), "nokta", 10),
    ("donkey_bray", ("donkey braying",), "nokta", 8),
    ("frog", ("frogs croaking", "frog croak"), "ortam", 16),
    ("cricket", ("crickets chirping", "cricket night"), "ortam", 20),
    ("bee_buzz", ("bees buzzing", "bee buzz"), "ortam", 16),
    ("fly_buzz", ("fly buzzing", "housefly"), "ortam", 10),
    ("mosquito", ("mosquito buzzing",), "ortam", 8),
    ("wolf_howl", ("wolf howling", "wolf pack howl"), "nokta", 12),
    ("lion_roar", ("lion roaring", "big cat roar"), "nokta", 12),
    ("bear_growl", ("bear growling", "bear roar"), "nokta", 10),
    ("eagle_cry", ("eagle cry", "hawk screech"), "nokta", 10),
    ("owl_hoot", ("owl hooting", "owl call"), "nokta", 12),
    ("elephant_trumpet", ("elephant trumpeting",), "nokta", 8),
    ("monkey", ("monkey calls", "chimpanzee"), "nokta", 10),
    ("snake_hiss", ("snake hissing", "rattlesnake"), "nokta", 8),
    ("dolphin", ("dolphin clicks", "dolphin squeak"), "nokta", 8),
    ("whale", ("whale song", "humpback whale"), "ortam", 8),
    ("mouse_squeak", ("mouse squeaking", "rat squeak"), "nokta", 8),
    ("bat_wings", ("bat wings screech", "bats flying"), "nokta", 8),

    # ─── Şehir ve trafik ─────────────────────────────────────────────────────
    ("city_traffic", ("city traffic", "street traffic ambience"), "ortam", 40),
    ("highway", ("highway traffic", "motorway cars passing"), "ortam", 20),
    ("car_engine", ("car engine", "engine idling"), "ortam", 32),
    ("car_passby", ("car passing by", "single car pass"), "nokta", 24),
    ("car_horn", ("car horn", "car honk"), "nokta", 20),
    ("car_door", ("car door closing", "car door open"), "nokta", 16),
    ("car_brake", ("car braking", "tyre screech"), "nokta", 16),
    ("motorcycle", ("motorcycle engine", "motorbike passing"), "nokta", 16),
    ("bicycle", ("bicycle riding", "bike chain"), "dongu", 12),
    ("bus", ("city bus", "bus engine doors"), "nokta", 12),
    ("truck", ("truck engine", "lorry passing"), "nokta", 12),
    ("train", ("train passing", "train on tracks"), "ortam", 24),
    ("subway_train", ("subway train", "metro station train"), "ortam", 16),
    ("train_station", ("train station ambience", "platform ambience"), "ortam", 12),
    ("airplane", ("airplane flying over", "jet aircraft"), "ortam", 20),
    ("airport", ("airport terminal ambience",), "ortam", 10),
    ("helicopter", ("helicopter", "helicopter rotor"), "ortam", 16),
    ("ambulance_siren", ("ambulance siren", "emergency siren"), "nokta", 12),
    ("police_siren", ("police siren",), "nokta", 12),
    ("fire_truck", ("fire truck siren",), "nokta", 8),
    ("construction", ("construction site ambience", "jackhammer"), "ortam", 16),
    ("street_market", ("street market ambience", "bazaar ambience"), "ortam", 16),

    # ─── İnsan kalabalığı ve mekânlar ────────────────────────────────────────
    ("crowd_chatter", ("crowd chatter", "people talking background"), "ortam", 40),
    ("children_playing", ("children playing", "playground children"), "ortam", 20),
    ("restaurant_ambience", ("restaurant ambience", "cafe ambience"), "ortam", 24),
    ("office_ambience", ("office ambience", "open plan office"), "ortam", 16),
    ("classroom", ("classroom ambience", "school hallway"), "ortam", 12),
    ("stadium_crowd", ("stadium crowd", "sports crowd cheering"), "ortam", 16),
    ("church_ambience", ("church ambience", "cathedral reverb"), "ortam", 10),
    ("hospital_ambience", ("hospital ambience", "clinic ambience"), "ortam", 10),
    ("supermarket", ("supermarket ambience", "shop ambience"), "ortam", 10),
    ("room_tone_quiet", ("room tone quiet", "silent room ambience"), "ortam", 24),
    ("room_tone_large", ("large hall room tone", "empty hall ambience"), "ortam", 12),

    # ─── Ev, nesne, mekanik ──────────────────────────────────────────────────
    ("door_open", ("door opening", "door creak open"), "nokta", 24),
    ("door_close", ("door closing", "door slam"), "nokta", 24),
    ("door_knock", ("door knock", "knocking on door"), "nokta", 20),
    ("doorbell", ("doorbell", "door chime"), "nokta", 12),
    ("window_open", ("window opening", "window sliding"), "nokta", 10),
    ("keys", ("keys jingling", "keychain"), "nokta", 12),
    ("lock", ("lock turning", "key in lock"), "nokta", 12),
    ("light_switch", ("light switch click",), "nokta", 10),
    ("glass_break", ("glass breaking", "shattering glass"), "nokta", 20),
    ("glass_clink", ("glasses clinking", "toast glasses"), "nokta", 12),
    ("dishes", ("dishes clattering", "plates washing up"), "nokta", 12),
    ("cutlery", ("cutlery clinking", "fork and knife plate"), "nokta", 10),
    ("paper", ("paper rustling", "page turning"), "nokta", 16),
    ("book_close", ("book closing", "heavy book thud"), "nokta", 8),
    ("keyboard_typing", ("keyboard typing", "typing on keyboard"), "dongu", 20),
    ("mouse_click", ("mouse click", "computer click"), "nokta", 10),
    ("phone_ring", ("phone ringing", "telephone ring"), "nokta", 16),
    ("phone_vibrate", ("phone vibrating", "vibration buzz"), "nokta", 10),
    ("clock_tick", ("clock ticking", "wall clock tick"), "dongu", 16),
    ("alarm_clock", ("alarm clock ringing",), "nokta", 10),
    ("coins_jingle", ("coins jingling", "coins dropping"), "nokta", 12),
    ("zipper", ("zipper", "zip opening"), "nokta", 10),
    ("match_strike", ("match strike", "lighting a match"), "nokta", 10),
    ("lighter", ("lighter flick",), "nokta", 8),
    ("camera_shutter", ("camera shutter", "photo click"), "nokta", 10),
    ("elevator", ("elevator moving ding", "lift"), "nokta", 10),
    ("washing_machine", ("washing machine running",), "ortam", 8),
    ("refrigerator_hum", ("refrigerator hum", "fridge humming"), "ortam", 10),
    ("air_conditioner", ("air conditioner hum", "ventilation hum"), "ortam", 12),
    ("fan", ("electric fan", "fan spinning"), "ortam", 10),
    ("engine_room", ("engine room hum", "machine room"), "ortam", 10),
    ("machinery", ("industrial machinery", "factory machine"), "ortam", 16),
    ("drill", ("electric drill", "power drill"), "nokta", 10),
    ("hammer", ("hammer hitting nail", "hammering"), "nokta", 12),
    ("saw", ("hand saw wood", "sawing"), "dongu", 10),
    ("chainsaw", ("chainsaw",), "ortam", 8),
    ("metal_impact", ("metal impact", "metal clang"), "nokta", 20),
    ("wood_impact", ("wood impact", "wooden thud"), "nokta", 16),
    ("stone_impact", ("stone impact", "rock hit"), "nokta", 12),
    ("rope_creak", ("rope creaking", "rigging creak"), "dongu", 8),
    ("chain", ("chain rattling", "chains"), "nokta", 10),
    ("squeak", ("squeaky hinge", "metal squeak"), "nokta", 12),

    # ─── Yemek ve içecek ─────────────────────────────────────────────────────
    ("cooking_sizzle", ("sizzling pan", "frying food"), "ortam", 16),
    ("chopping", ("chopping vegetables", "knife on board"), "dongu", 12),
    ("eating", ("eating chewing", "crunch bite"), "nokta", 12),
    ("drinking", ("drinking gulp", "sipping"), "nokta", 10),
    ("bottle_open", ("bottle opening", "cork pop"), "nokta", 10),
    ("can_open", ("can opening", "soda can crack"), "nokta", 8),
    ("coffee_machine", ("coffee machine", "espresso grinder"), "nokta", 8),

    # ─── Aksiyon, savaş, silah ───────────────────────────────────────────────
    ("gunshot", ("gunshot", "pistol shot"), "nokta", 24),
    ("gunshots_multiple", ("machine gun fire", "multiple gunshots"), "nokta", 16),
    ("gun_reload", ("gun reload", "cocking weapon"), "nokta", 10),
    ("explosion", ("explosion", "blast boom"), "nokta", 24),
    ("sword_clash", ("sword clash", "blade hit"), "nokta", 16),
    ("sword_draw", ("sword unsheathing", "blade draw"), "nokta", 10),
    ("knife_slice", ("knife slice", "blade swipe"), "nokta", 12),
    ("arrow_whoosh", ("arrow whoosh", "bow shot"), "nokta", 12),
    ("whoosh", ("whoosh", "fast swoosh"), "nokta", 24),
    ("impact_cinematic", ("cinematic impact hit", "trailer impact"), "nokta", 20),
    ("debris", ("falling debris", "rubble collapse"), "nokta", 12),
    ("glass_shatter_big", ("large glass shatter", "window smash"), "nokta", 10),
    ("car_crash", ("car crash", "vehicle collision"), "nokta", 10),
    ("fight_grunt", ("fight grunt", "exertion grunt"), "nokta", 12),

    # ─── Bilim kurgu, fantezi, oyun ──────────────────────────────────────────
    ("laser_zap", ("laser zap", "sci fi laser shot"), "nokta", 16),
    ("robot_beep", ("robot beeps", "droid sounds"), "nokta", 12),
    ("computer_beep", ("computer beep", "terminal beep"), "nokta", 12),
    ("space_ambience", ("space ambience drone", "sci fi room tone"), "ortam", 16),
    ("spaceship_engine", ("spaceship engine hum", "starship drone"), "ortam", 12),
    ("teleport", ("teleport sci fi", "warp effect"), "nokta", 10),
    ("magic_spell", ("magic spell", "fantasy magic shimmer"), "nokta", 16),
    ("magic_whoosh", ("magic whoosh", "spell cast swoosh"), "nokta", 12),
    ("portal", ("portal opening", "dimensional rift"), "nokta", 8),
    ("ui_click", ("ui click", "interface button"), "nokta", 12),
    ("ui_notification", ("notification chime", "ui success"), "nokta", 12),
    ("ui_error", ("error buzz", "ui failure"), "nokta", 8),
    ("coin_pickup", ("game coin pickup", "collect item"), "nokta", 10),
    ("level_up", ("level up fanfare", "game success"), "nokta", 8),
    ("trampoline_bounce", ("boing bounce", "spring bounce"), "nokta", 8),
    ("dance_steps", ("tap dance steps", "dance floor steps"), "dongu", 10),

    # ─── Gerilim ve atmosfer (müziksiz) ──────────────────────────────────────
    ("drone_dark", ("dark drone ambience", "ominous drone"), "ortam", 20),
    ("drone_tension", ("tension drone", "suspense atmosphere"), "ortam", 20),
    ("riser", ("riser build up", "tension riser"), "nokta", 12),
    ("sub_drop", ("sub drop", "deep boom hit"), "nokta", 10),
    ("heartbeat_tension", ("slow heartbeat tension",), "dongu", 8),
    ("wind_eerie", ("eerie wind", "haunted wind"), "ortam", 12),
    ("creak_horror", ("creaking horror", "scary creak"), "nokta", 12),
    ("whisper", ("whispering voices", "whisper ambience"), "ortam", 10),
]


def toplam_hedef():
    return sum(h for _, _, _, h in TAKSONOMI)


def kategori_haritasi():
    return {ad: (terimler, tip, hedef) for ad, terimler, tip, hedef in TAKSONOMI}


# GM'nin kararı (2026-12-13 13:14): 5.100 hedefi anahtarsız kaynaklarla tutmuyor
# (bkz. KAYNAK_KAPSAMI.md), ama Mert'in en çok önemsediği gerçek dünya kategorileri
# taban 8'le yetersiz kalır. Bu kategorilerde taban 20'ye çıkar; geri kalanında 8.
ONCELIKLI_KATEGORILER = {
    # yüzey bazlı ayak sesleri
    "footsteps", "footsteps_running", "footsteps_gravel", "footsteps_grass",
    "footsteps_wood", "footsteps_snow", "footsteps_sand", "footsteps_water",
    "footsteps_stairs", "footsteps_heels", "footsteps_boots",
    # nefes
    "breathing", "breathing_heavy", "breath_single",
    # su
    "water_splash", "swimming_pool", "swimming_strokes", "river_stream",
    "waterfall", "ocean_waves", "underwater", "lake_shore",
    # rüzgârın çeşitleri
    "wind", "wind_light", "wind_storm", "snow_wind", "wind_through_trees", "wind_desert",
    # orman, trafik, kalabalık
    "forest_ambience", "city_traffic", "crowd_chatter",
}
TABAN_KATEGORI = 8
TABAN_ONCELIKLI = 20


def olcekle(toplam):
    """Hedef adetleri verilen toplama göre orantılı ölçekler. Taban kategori başına
    8 (tohumlu top-k seçiminin tekrar üretmemesi için gereken asgari); Mert'in en
    çok önemsediği gerçek dünya kategorilerinde (ÖNCELIKLI_KATEGORILER) taban 20.
    Döndürdüğü toplam tabanlar yüzünden istenen toplamdan biraz sapabilir."""
    taban = toplam_hedef()
    carpan = float(toplam) / taban if taban else 1.0
    return [(ad, terimler, tip,
             max(TABAN_ONCELIKLI if ad in ONCELIKLI_KATEGORILER else TABAN_KATEGORI,
                 int(round(hedef * carpan))))
            for ad, terimler, tip, hedef in TAKSONOMI]


if __name__ == "__main__":
    tipler = {}
    for _, _, tip, hedef in TAKSONOMI:
        tipler[tip] = tipler.get(tip, 0) + hedef
    print(f"kategori: {len(TAKSONOMI)}  hedef klip: {toplam_hedef()}")
    for tip, adet in sorted(tipler.items()):
        print(f"  {tip}: {adet}")
    adlar = [a for a, _, _, _ in TAKSONOMI]
    assert len(adlar) == len(set(adlar)), "kategori adı tekrarı"
