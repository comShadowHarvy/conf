"""Occult, Undead & Eldritch Expansion Pack (15 Classes):
3 Necromancy, 3 Vampire, 4 Dark Fantasy, and 5 Eldritch classes.
"""

from __future__ import annotations

from ._archetypes import (
    add_class,
    make_aoe,
    make_buff_or_heal,
    make_strike,
    make_summon,
    passive_on_hit,
    passive_on_kill,
    passive_regen,
    passive_start_minions,
)

# ======================== NECROMANCY (+3) ========================

add_class(
    class_id="grave_keeper",
    name="Gravedigger",
    pack="Necromancy",
    tagline="Shovel-wielding cemetery keeper burying foes & raising fresh zombies.",
    color=(145, 175, 135),
    base_hp=128, base_mp=65, base_atk=17, base_def=6, base_crit=0.14, base_spell_pwr=12,
    base_minion_cap=4, base_minion_pwr=3, base_vision=9, attack_range=1,
    stat_weights={"atk": 3.2, "minion_cap": 24.0, "max_hp": 1.6},
    passive_name="Fresh Grave",
    passive_desc="Every kill raises a tough Shambling Zombie & restores +6 HP.",
    abilities=[
        make_strike("shovel", "Iron Shovel Bash", 9, 2, "Range-2 heavy 2.5x bash stunning target 2t.", (175, 195, 155), rng_tiles=2, stat="atk", mult=2.5, flat=12, stun=2),
        make_summon("zombh", "Exhume Horde", 14, 5, "Dig up 3 Shambling Zombies from the crypt floor.", (135, 195, 125), minion_name="Crypt Zombie", glyph="z", count=3, hp=50, atk=12, defense=3, ai_role="melee", scale_stat="atk"),
        make_aoe("gbell", "Toll the Bell", 13, 3, "Every visible foe takes necrotic dmg scaling with minions!", (155, 215, 155), mode="visible", stat="minions", mult=1.4, flat=14, shred_def=3),
    ],
    on_kill=passive_on_kill(hp=6, summon=("Crypt Zombie", "z", (135, 195, 125), 42, 11, "melee"), summon_chance=0.80),
)

add_class(
    class_id="mummy_lord",
    name="Mummy Lord",
    pack="Necromancy",
    tagline="Bandaged desert pharaoh spreading Mummy Rot & commanding Tomb Guards.",
    color=(225, 195, 125),
    base_hp=132, base_mp=85, base_atk=16, base_def=8, base_crit=0.10, base_lifesteal=0.12, base_spell_pwr=19,
    base_minion_cap=3, base_minion_pwr=4, base_vision=10, attack_range=3,
    stat_weights={"spell_pwr": 3.2, "defense": 2.6, "max_hp": 1.6},
    passive_name="Canopic Curse",
    passive_desc="High 8 DEF; every attack inflicts Mummy Rot (-2 DEF).",
    abilities=[
        make_aoe("mrot", "Mummy Rot Cloud", 14, 3, "Radius-3 curse shredding -5 DEF + 35% drain.", (215, 185, 95), mode="target_rad", radius=3, stat="spell_pwr", mult=2.0, flat=16, lifesteal=0.35, shred_def=5),
        make_summon("tguard", "Tomb Guardian", 15, 6, "Raise an armored Tomb Guardian tank.", (235, 205, 125), minion_name="Tomb Guard", glyph="M", hp=125, atk=16, defense=9, ai_role="tank"),
        make_buff_or_heal("canop", "Canopic Vessel", 13, 6, "Heal 50% HP, 5t Shield & +20 MP.", (245, 215, 135), ai_tag="heal", heal_pct=0.50, shield=5, mp_gain=20),
    ],
    on_hit=passive_on_hit(shred_def=2, color=(225, 195, 125)),
)

add_class(
    class_id="soul_forger",
    name="Soulforger",
    pack="Necromancy",
    tagline="Hammers captive souls into spectral weapons & armored Soul Golems.",
    color=(115, 225, 245),
    base_hp=118, base_mp=85, base_atk=16, base_def=7, base_crit=0.14, base_spell_pwr=19,
    base_minion_cap=3, base_minion_pwr=5, base_vision=10, attack_range=2,
    stat_weights={"spell_pwr": 3.1, "minion_pwr": 3.8, "defense": 2.4},
    passive_name="Soul Anvil",
    passive_desc="Kills grant +5 MP & +10 Gold; +5 base Minion Power.",
    abilities=[
        make_strike("sanvil", "Soul Hammer", 11, 2, "Range-3 true-dmg spectral hammer + 2t stun.", (125, 235, 255), rng_tiles=3, stat="spell_pwr", mult=2.5, flat=16, ignore_def=True, stun=2),
        make_summon("sgolem", "Soulforged Golem", 15, 6, "Forge an armored Soulforged Golem tank.", (105, 215, 245), minion_name="Soul Golem", glyph="S", hp=120, atk=17, defense=9, ai_role="tank"),
        make_buff_or_heal("stemp", "Temper Souls", 12, 5, "6t Surge + 5t Shield & heal all golems 60%.", (145, 245, 255), ai_tag="buff", surge=6, shield=5, heal_minions_pct=0.6),
    ],
    on_kill=passive_on_kill(mp=5, gold=10),
)

# ======================== VAMPIRE (+3) ========================

add_class(
    class_id="strigoi",
    name="Feral Strigoi",
    pack="Vampire",
    tagline="Monstrous bestial vampire tearing throats with 30% lifesteal & frenzy.",
    color=(235, 45, 65),
    base_hp=124, base_mp=55, base_atk=20, base_def=4, base_crit=0.26, base_lifesteal=0.30, base_spell_pwr=8,
    base_minion_cap=2, base_vision=11, attack_range=1,
    stat_weights={"atk": 3.8, "lifesteal": 160.0, "crit": 150.0},
    passive_name="Apex Feral Hunger",
    passive_desc="Massive 30% passive Lifesteal, 26% Crit & +10 HP on kill!",
    abilities=[
        make_strike("frend", "Feral Rending", 10, 2, "Range-3 2.9x claw frenzy with 60% lifesteal!", (255, 55, 75), rng_tiles=3, stat="atk", mult=2.9, flat=10, lifesteal=0.60),
        make_aoe("bhwl", "Bloodcurdling Howl", 12, 4, "Radius-3 terrifying shriek stunning foes 2t.", (245, 75, 95), mode="self_rad", radius=3, stat="atk", mult=1.5, flat=12, stun=2, lifesteal=0.35),
        make_buff_or_heal("bfrenz", "Blood Frenzy", 10, 5, "6t Rage + 6t Mutagen (+40% ATK / +6 DEF)!", (255, 65, 85), ai_tag="buff", rage=6, mutagen=6),
    ],
    on_kill=passive_on_kill(hp=10),
)

add_class(
    class_id="sanguine_duchess",
    name="Crimson Duchess",
    pack="Vampire",
    tagline="Aristocratic blood-sorceress draining entire rooms & charming thralls.",
    color=(245, 85, 145),
    base_hp=102, base_mp=95, base_atk=13, base_def=4, base_crit=0.18, base_lifesteal=0.22, base_spell_pwr=22,
    base_minion_cap=3, base_vision=10, attack_range=6,
    stat_weights={"spell_pwr": 3.5, "lifesteal": 140.0, "max_mp": 1.2},
    passive_name="Velvet Drain",
    passive_desc="22% passive Lifesteal & +2 MP/turn.",
    abilities=[
        make_aoe("bball", "Crimson Waltz", 15, 3, "Drain EVERY visible enemy for 45% lifesteal spell dmg!", (255, 85, 145), mode="visible", stat="spell_pwr", mult=1.85, flat=16, lifesteal=0.45),
        make_strike("ccharm", "Vampiric Glare", 11, 3, "Range-8 true psychic blood-spike + 2t stun.", (255, 115, 175), rng_tiles=8, stat="spell_pwr", mult=2.3, flat=16, ignore_def=True, stun=2, lifesteal=0.40),
        make_summon("cthrall", "Charmed Noble", 14, 6, "Summon a healing Charmed Blood-Mage.", (235, 105, 155), minion_name="Blood Attendant", glyph="n", hp=62, atk=15, defense=4, attack_range=5, ai_role="healer"),
    ],
    on_turn=passive_regen(mp=2),
)

add_class(
    class_id="bat_monarch",
    name="Chiropteran King",
    pack="Vampire",
    tagline="Lord of ten thousand midnight bats blanketing crypts in ultrasonic waves.",
    color=(175, 85, 155),
    base_hp=106, base_mp=82, base_atk=15, base_def=4, base_crit=0.20, base_lifesteal=0.20, base_spell_pwr=17,
    base_minion_cap=6, base_minion_pwr=3, base_vision=13, attack_range=4,
    stat_weights={"minion_cap": 30.0, "lifesteal": 130.0, "spell_pwr": 2.6},
    passive_name="Echolocation",
    passive_desc="13-tile sonar vision, 6-bat cap & kills spawn Vampire Bats!",
    abilities=[
        make_aoe("echos", "Ultrasonic Screech", 13, 3, "Radius-4 sonar shockwave stunning foes 2t!", (195, 115, 225), mode="self_rad", radius=4, stat="minions", mult=1.4, flat=14, stun=2),
        make_summon("batsw", "Midnight Flock", 14, 5, "Summon 4 swift Vampire Bats at once.", (185, 85, 145), minion_name="Vampire Bat", glyph="b", count=4, hp=26, atk=11, defense=2, ai_role="fast", ttl=20),
        make_buff_or_heal("batfl", "Swarm Flight", 10, 4, "Dissolve into bats to blink away + 30% HP & Stealth.", (195, 95, 165), ai_tag="blink", blink_range=(4, 9), heal_pct=0.30, stealth=3),
    ],
    on_kill=passive_on_kill(summon=("Vampire Bat", "b", (185, 85, 145), 24, 11, "fast"), summon_chance=0.70),
)

# ======================== DARK FANTASY (+4) ========================

add_class(
    class_id="witch_hunter",
    name="Witch Hunter",
    pack="Dark Fantasy",
    tagline="Inquisitor firing Silver Bolts & Pyre Bombs to purge elites & bosses.",
    color=(225, 185, 125),
    base_hp=116, base_mp=70, base_atk=18, base_def=5, base_crit=0.24, base_spell_pwr=12,
    base_minion_cap=2, base_vision=11, attack_range=6,
    stat_weights={"atk": 3.5, "crit": 150.0},
    passive_name="Inquisitor's Seal",
    passive_desc="Deals +30% bonus true damage against Elites, Mini-Bosses & Bosses!",
    abilities=[
        make_strike("sbolt", "Blessed Silver Bolt", 11, 2, "Range-8 3.6x execute true bolt vs Elites/Bosses!", (245, 235, 185), rng_tiles=8, stat="atk", mult=2.5, execute_mult=3.6, flat=14, ignore_def=True),
        make_aoe("pyreb", "Purifying Pyre", 14, 3, "Radius-3 holy fire bomb shredding -5 DEF.", (255, 145, 55), mode="target_rad", radius=3, stat="atk", mult=1.7, flat=16, shred_def=5),
        make_summon("whound", "Inquisitor Hound", 12, 6, "Unleash an armored Inquisitor Warhound.", (225, 175, 115), minion_name="Warhound", glyph="h", hp=72, atk=16, defense=5, ai_role="fast", scale_stat="atk"),
    ],
    on_hit=passive_on_hit(bonus_true_ratio=0.30, boss_only=True, color=(245, 235, 185)),
)

add_class(
    class_id="cursed_samurai",
    name="Oni Ronin",
    pack="Dark Fantasy",
    tagline="Demon-possessed katana master trading blood for cursed red slashes.",
    color=(245, 75, 95),
    base_hp=120, base_mp=62, base_atk=21, base_def=5, base_crit=0.26, base_lifesteal=0.16, base_spell_pwr=10,
    base_minion_cap=2, base_vision=10, attack_range=2,
    stat_weights={"atk": 3.8, "crit": 155.0, "lifesteal": 125.0},
    passive_name="Muramasa Blade",
    passive_desc="Cursed katana has 26% Crit, 16% Lifesteal & +20% true bleed on hit.",
    abilities=[
        make_strike("onisl", "Crimson Iai-Slash", 11, 2, "Range-4 3.2x true demon-blade slash with 40% drain.", (255, 65, 85), rng_tiles=4, stat="atk", mult=3.2, flat=14, ignore_def=True, lifesteal=0.40),
        make_aoe("oniroar", "Oni Mask Roar", 12, 4, "Radius-3 demonic shockwave stunning foes 2t + Rage.", (255, 95, 105), mode="self_rad", radius=3, stat="atk", mult=1.6, flat=12, stun=2),
        make_summon("onish", "Oni Phantom", 14, 6, "Manifest a ferocious Oni Phantom warrior.", (235, 85, 115), minion_name="Oni Phantom", glyph="O", hp=82, atk=19, defense=5, ai_role="melee", scale_stat="atk"),
    ],
    on_hit=passive_on_hit(bonus_true_ratio=0.20, color=(255, 65, 85)),
)

add_class(
    class_id="hell_smith",
    name="Infernal Forgemaster",
    pack="Dark Fantasy",
    tagline="Brimstone blacksmith hammering Molten Anvils & Hellfire Golems.",
    color=(255, 115, 45),
    base_hp=144, base_mp=70, base_atk=18, base_def=10, base_crit=0.12, base_spell_pwr=15,
    base_minion_cap=2, base_minion_pwr=4, base_vision=10, attack_range=1,
    stat_weights={"defense": 3.5, "atk": 3.2, "max_hp": 1.6},
    passive_name="Brimstone Plate",
    passive_desc="10 base DEF & attacks splash 40% molten slag onto an adjacent foe.",
    abilities=[
        make_aoe("slag", "Molten Slag Wave", 13, 3, "Radius-3 lava wave melting -5 DEF off all foes!", (255, 125, 45), mode="self_rad", radius=3, stat="defense", mult=2.6, flat=16, shred_def=5),
        make_summon("igol", "Hellfire Golem", 15, 6, "Forge a 135+ HP armored Hellfire Golem tank.", (255, 105, 35), minion_name="Hellfire Golem", glyph="H", hp=135, atk=17, defense=10, ai_role="tank"),
        make_buff_or_heal("temper", "Quench in Fire", 12, 5, "Heal 40% HP, 5t Shield & 5t Rage.", (255, 155, 55), ai_tag="heal", heal_pct=0.40, shield=5, rage=5),
    ],
    on_hit=passive_on_hit(splash_ratio=0.40, color=(255, 115, 45)),
)

add_class(
    class_id="dread_pirate",
    name="Ghost Captain",
    pack="Dark Fantasy",
    tagline="Spectral buccaneer firing Broadside Cannons & summoning Undead Crew.",
    color=(95, 235, 195),
    base_hp=116, base_mp=74, base_atk=17, base_def=5, base_crit=0.20, base_spell_pwr=15,
    base_minion_cap=4, base_minion_pwr=3, base_vision=11, attack_range=4,
    stat_weights={"atk": 3.2, "crit": 135.0, "minion_cap": 24.0},
    passive_name="Plunder & Booty",
    passive_desc="Every kill plunders +22 bonus Gold & +4 MP!",
    abilities=[
        make_aoe("broads", "Phantom Broadside", 14, 3, "Radius-3 ghostly cannon barrage + 1t stun!", (105, 245, 205), mode="target_rad", radius=3, stat="atk", mult=1.8, flat=18, stun=1),
        make_summon("crew", "Undead Deckhands", 14, 5, "Summon 3 ghostly Undead Deckhands.", (95, 225, 185), minion_name="Ghost Pirate", glyph="p", count=3, hp=42, atk=13, defense=3, ai_role="melee", scale_stat="atk"),
        make_strike("plund", "Cursed Cutlass", 11, 2, "Gold-scaling true cutlass strike (+30g plundered!).", (255, 225, 95), rng_tiles=3, stat="gold", mult=1.35, flat=18, ignore_def=True, gold_bonus=30),
    ],
    on_kill=passive_on_kill(mp=4, gold=22),
)

# ======================== ELDRITCH (New Pack, 5) ========================

add_class(
    class_id="star_spawn",
    name="Star-Spawn Cultist",
    pack="Eldritch",
    tagline="Calls cosmic Tentacle Horrors & maddening Non-Euclidean Geometries.",
    color=(135, 95, 225),
    base_hp=104, base_mp=95, base_atk=12, base_def=4, base_crit=0.14, base_spell_pwr=22,
    base_minion_cap=4, base_minion_pwr=4, base_vision=11, attack_range=6,
    stat_weights={"spell_pwr": 3.5, "minion_pwr": 3.2, "max_mp": 1.2},
    passive_name="Whispering Stars",
    passive_desc="+2 MP/turn & kills have 55% chance to birth a Star-Spawn.",
    abilities=[
        make_aoe("euclid", "Impossible Angles", 15, 3, "Every visible foe takes true madness dmg & 2t stun!", (155, 105, 245), mode="visible", stat="spell_pwr", mult=1.9, flat=16, ignore_def=True, stun=2),
        make_summon("tentac", "Eldritch Tentacle", 14, 5, "Summon 2 writhing Eldritch Tentacles.", (125, 85, 215), minion_name="Void Tentacle", glyph="t", count=2, hp=64, atk=16, defense=5, ai_role="melee"),
        make_buff_or_heal("starw", "Cosmic Ward", 12, 5, "Heal 40% HP, 5t Shield & +20 MP.", (165, 125, 255), ai_tag="heal", heal_pct=0.40, shield=5, mp_gain=20),
    ],
    on_turn=passive_regen(mp=2),
    on_kill=passive_on_kill(summon=("Star-Spawn", "s", (145, 95, 235), 40, 14, "melee"), summon_chance=0.55),
)

add_class(
    class_id="abyssal_diver",
    name="Deep-Sea Diver",
    pack="Eldritch",
    tagline="Heavy brass diving-suit tank crushing foes with Crushing Pressure.",
    color=(75, 165, 195),
    base_hp=148, base_mp=68, base_atk=17, base_def=10, base_crit=0.10, base_spell_pwr=13,
    base_minion_cap=2, base_vision=9, attack_range=2,
    stat_weights={"defense": 3.6, "max_hp": 1.8, "atk": 3.0},
    passive_name="Bathyscaphe Hull",
    passive_desc="10 base DEF, 148 HP & +3 HP/turn pressure seal.",
    abilities=[
        make_aoe("depthp", "Crushing Depth", 13, 3, "Radius-3 abyssal pressure (-5 DEF & 2t stun)!", (75, 185, 225), mode="self_rad", radius=3, stat="defense", mult=2.6, flat=16, stun=2, shred_def=5),
        make_strike("harpo", "Abyssal Harpoon", 11, 2, "Range-7 2.8x true harpoon skewer.", (95, 205, 235), rng_tiles=7, stat="atk", mult=2.8, flat=12, ignore_def=True),
        make_summon("angler", "Abyssal Angler", 14, 6, "Call a glowing Abyssal Angler tank.", (85, 215, 205), minion_name="Abyssal Angler", glyph="A", hp=115, atk=16, defense=8, ai_role="tank"),
    ],
    on_turn=passive_regen(hp=3),
)

add_class(
    class_id="void_sculptor",
    name="Void Sculptor",
    pack="Eldritch",
    tagline="Carves living Monoliths from nothingness & erases enemy armor.",
    color=(165, 95, 255),
    base_hp=100, base_mp=95, base_atk=12, base_def=4, base_crit=0.16, base_spell_pwr=23,
    base_minion_cap=3, base_minion_pwr=5, base_vision=11, attack_range=6,
    stat_weights={"spell_pwr": 3.6, "minion_pwr": 3.4},
    passive_name="Unmaker's Chisel",
    passive_desc="Every attack erases -2 enemy DEF & +2 MP/turn.",
    abilities=[
        make_strike("unmake", "Unmake Form", 13, 2, "Range-9 massive true void laser (-6 DEF).", (185, 115, 255), rng_tiles=9, stat="spell_pwr", mult=2.6, flat=18, ignore_def=True, shred_def=6),
        make_summon("monol", "Void Monolith", 15, 6, "Sculpt a towering Void Monolith tank.", (155, 85, 235), minion_name="Void Monolith", glyph="I", hp=130, atk=16, defense=10, ai_role="tank"),
        make_aoe("vimpl", "Void Implosion", 15, 4, "Radius-3 true collapse ripping armor to 0 DEF!", (195, 105, 255), mode="target_rad", radius=3, stat="spell_pwr", mult=2.0, flat=16, ignore_def=True, zero_def=True),
    ],
    on_turn=passive_regen(mp=2),
    on_hit=passive_on_hit(shred_def=2, color=(185, 115, 255)),
)

add_class(
    class_id="dream_eater",
    name="Dream Eater",
    pack="Eldritch",
    tagline="Feeds on nightmares to heal, putting whole rooms into 2-turn sleep.",
    color=(195, 135, 245),
    base_hp=102, base_mp=92, base_atk=13, base_def=4, base_crit=0.16, base_lifesteal=0.20, base_spell_pwr=21,
    base_minion_cap=3, base_vision=12, attack_range=6,
    stat_weights={"spell_pwr": 3.4, "lifesteal": 135.0, "max_mp": 1.2},
    passive_name="Lucid Feast",
    passive_desc="12-tile dream sight, 20% Lifesteal & +5 MP on kill.",
    abilities=[
        make_aoe("lullab", "Nightmare Lullaby", 15, 4, "Put EVERY visible foe to sleep (2t stun) + 40% drain!", (205, 145, 255), mode="visible", stat="spell_pwr", mult=1.75, flat=16, stun=2, lifesteal=0.40),
        make_strike("devdr", "Devour Dream", 11, 2, "Range-8 3.2x execute true dream-drain!", (225, 155, 255), rng_tiles=8, stat="spell_pwr", mult=2.3, execute_mult=3.2, flat=16, ignore_def=True, lifesteal=0.50),
        make_summon("figmt", "Living Nightmare", 14, 6, "Summon a swift Living Nightmare fiend.", (185, 115, 235), minion_name="Nightmare", glyph="N", hp=62, atk=18, defense=4, ai_role="fast"),
    ],
    on_kill=passive_on_kill(mp=5),
)

add_class(
    class_id="mirror_walker",
    name="Mirror Walker",
    pack="Eldritch",
    tagline="Shatters reality into Glass Reflections & blinks behind enemies.",
    color=(185, 235, 255),
    base_hp=98, base_mp=86, base_atk=15, base_def=5, base_crit=0.24, base_spell_pwr=19,
    base_minion_cap=4, base_vision=11, attack_range=5,
    stat_weights={"spell_pwr": 3.0, "crit": 150.0, "atk": 2.6},
    passive_name="Prismatic Shards",
    passive_desc="24% Crit & attacks refract 35% shard dmg to an adjacent foe.",
    abilities=[
        make_aoe("mshat", "Shatter Glass", 13, 3, "Hit up to 5 visible foes with true glass shards!", (205, 245, 255), mode="visible", max_targets=5, stat="spell_pwr", mult=1.9, flat=16, ignore_def=True),
        make_summon("mrefl", "Glass Reflections", 14, 5, "Summon 2 ranged Mirror Clones & enter 3t Stealth.", (175, 225, 255), minion_name="Mirror Clone", glyph="m", count=2, hp=44, atk=15, defense=4, attack_range=5, ai_role="ranged", ttl=18, grant_stealth=3),
        make_buff_or_heal("mstep", "Step Through Glass", 10, 4, "Blink across room + 5t Shield & 25% HP.", (195, 240, 255), ai_tag="blink", blink_range=(4, 9), shield=5, heal_pct=0.25),
    ],
    on_hit=passive_on_hit(splash_ratio=0.35, color=(205, 245, 255)),
)
