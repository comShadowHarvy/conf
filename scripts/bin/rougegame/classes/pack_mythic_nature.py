"""Mythology, Elemental & Nature Expansion Pack (15 Classes):
5 Mythology, 5 Elemental, and 5 Nature classes.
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

# ======================== MYTHOLOGY (+5) ========================

add_class(
    class_id="medusa_gorgon",
    name="Gorgon Queen",
    pack="Mythology",
    tagline="Petrifies entire rooms to stone & looses venomous serpent arrows.",
    color=(115, 225, 135),
    base_hp=110, base_mp=84, base_atk=17, base_def=5, base_crit=0.20, base_spell_pwr=18,
    base_minion_cap=3, base_vision=11, attack_range=6,
    stat_weights={"atk": 3.0, "spell_pwr": 3.0, "crit": 130.0},
    passive_name="Venomous Locks",
    passive_desc="Every arrow strips -2 DEF with gorgon venom.",
    abilities=[
        make_aoe("petrif", "Petrifying Gaze", 15, 4, "Turn EVERY visible enemy to stone (2t stun + -4 DEF)!", (145, 235, 155), mode="visible", stat="spell_pwr", mult=1.7, flat=16, stun=2, shred_def=4),
        make_strike("vfang", "Serpent Arrow", 11, 2, "Range-9 2.9x true venom arrow.", (115, 245, 125), rng_tiles=9, stat="atk", mult=2.9, flat=12, ignore_def=True),
        make_summon("vipers", "Hair Vipers", 13, 5, "Summon 3 swift venomous Gorgon Vipers.", (125, 225, 115), minion_name="Gorgon Viper", glyph="v", count=3, hp=34, atk=13, defense=2, ai_role="fast", ttl=18),
    ],
    on_hit=passive_on_hit(shred_def=2, color=(125, 235, 125)),
)

add_class(
    class_id="minotaur_king",
    name="Labyrinth Minotaur",
    pack="Mythology",
    tagline="Colossal horned bull-king goring rooms with 160 HP & Stampede stuns.",
    color=(205, 125, 75),
    base_hp=160, base_mp=55, base_atk=21, base_def=8, base_crit=0.16, base_spell_pwr=6,
    base_minion_cap=2, base_vision=10, attack_range=1,
    stat_weights={"max_hp": 2.0, "atk": 3.8, "defense": 2.6},
    passive_name="Labyrinth Instinct",
    passive_desc="Massive 160 HP, 21 ATK & heals +12 HP on every kill.",
    abilities=[
        make_aoe("stampd", "Labyrinth Stampede", 12, 3, "Radius-3 horned trample stunning foes 2t!", (225, 135, 75), mode="self_rad", radius=3, stat="atk", mult=2.1, flat=12, stun=2),
        make_strike("gore", "Brutal Gore", 10, 2, "Range-3 3.2x true horn impale (-4 DEF).", (245, 115, 65), rng_tiles=3, stat="atk", mult=3.2, flat=12, ignore_def=True, shred_def=4),
        make_buff_or_heal("bullrg", "Minotaur Fury", 11, 5, "6t Rage + 5t Mutagen + 30% HP!", (235, 145, 75), ai_tag="buff", heal_pct=0.30, rage=6, mutagen=5),
    ],
    on_kill=passive_on_kill(hp=12),
)

add_class(
    class_id="oni_warlord",
    name="Thunder Oni",
    pack="Mythology",
    tagline="Kanabo-swinging storm ogre calling lightning drums on every blow.",
    color=(235, 95, 115),
    base_hp=146, base_mp=70, base_atk=20, base_def=7, base_crit=0.16, base_spell_pwr=14,
    base_minion_cap=2, base_vision=10, attack_range=2,
    stat_weights={"atk": 3.6, "max_hp": 1.8, "spell_pwr": 2.2},
    passive_name="Raijin's Drums",
    passive_desc="Every kill strikes another visible enemy with thunder!",
    abilities=[
        make_aoe("kanabo", "Kanabo Earthbreak", 13, 3, "Radius-3 iron-club smash + 2t stun.", (255, 115, 125), mode="self_rad", radius=3, stat="atk", mult=2.1, flat=14, stun=2),
        make_aoe("tdrums", "Storm Drums", 14, 4, "Hit up to 5 visible foes with true lightning!", (255, 225, 105), mode="visible", max_targets=5, stat="spell_pwr", mult=2.0, flat=18, ignore_def=True),
        make_summon("oniimp", "Thunder Imp", 13, 5, "Summon 2 ranged Thunder Imps.", (245, 145, 125), minion_name="Thunder Imp", glyph="i", count=2, hp=48, atk=15, defense=3, attack_range=5, ai_role="ranged"),
    ],
    on_kill=passive_on_kill(arc_color=(255, 225, 105)),
)

add_class(
    class_id="quetzal_priest",
    name="Feathered Serpent",
    pack="Mythology",
    tagline="Wind-and-sun serpent deity healing allies & raining solar jade plumes.",
    color=(75, 235, 165),
    base_hp=114, base_mp=95, base_atk=14, base_def=5, base_crit=0.16, base_spell_pwr=21,
    base_minion_cap=3, base_vision=12, attack_range=6,
    stat_weights={"spell_pwr": 3.5, "max_mp": 1.2, "crit": 120.0},
    passive_name="Jade Wind",
    passive_desc="12-tile sky vision & regenerates +3 HP and +2 MP per turn.",
    abilities=[
        make_aoe("jadepl", "Solar Plume Storm", 14, 3, "Radius-3 jade wind blast + heals you 20% HP!", (85, 245, 175), mode="target_rad", radius=3, stat="spell_pwr", mult=2.0, flat=18, self_heal_pct=0.20),
        make_summon("coatl", "Winged Coatl", 14, 6, "Summon a healing Winged Coatl serpent.", (95, 255, 185), minion_name="Winged Coatl", glyph="S", hp=72, atk=15, defense=5, attack_range=5, ai_role="healer"),
        make_buff_or_heal("sunr", "Dawn Blessing", 13, 5, "Heal 55% HP, 5t Shield & heal minions 60%.", (255, 235, 105), ai_tag="heal", heal_pct=0.55, shield=5, heal_minions_pct=0.6),
    ],
    on_turn=passive_regen(hp=3, mp=2),
)

add_class(
    class_id="sphinx_riddler",
    name="Riddle Sphinx",
    pack="Mythology",
    tagline="Ancient desert guardian baffling foes with 3-turn Enigma stuns & time wards.",
    color=(245, 205, 115),
    base_hp=128, base_mp=92, base_atk=16, base_def=8, base_crit=0.16, base_spell_pwr=20,
    base_minion_cap=2, base_vision=13, attack_range=5,
    stat_weights={"spell_pwr": 3.3, "defense": 2.6, "vision": 3.0},
    passive_name="All-Knowing Eye",
    passive_desc="13-tile desert sight, 8 DEF & +2 MP/turn.",
    abilities=[
        make_strike("enigma", "Fatal Riddle", 12, 3, "Range-9 true psychic strike + 3t stun!", (255, 225, 125), rng_tiles=9, stat="spell_pwr", mult=2.5, flat=18, ignore_def=True, stun=3),
        make_aoe("sandst", "Roar of the Dunes", 14, 3, "Every visible foe takes sandstorm dmg & -4 DEF.", (235, 195, 105), mode="visible", stat="spell_pwr", mult=1.8, flat=16, shred_def=4),
        make_buff_or_heal("sphw", "Sandglass Ward", 12, 5, "Heal 40% HP, 6t Shield & +25 MP!", (255, 235, 145), ai_tag="heal", heal_pct=0.40, shield=6, mp_gain=25),
    ],
    on_turn=passive_regen(mp=2),
)

# ======================== ELEMENTAL (+5) ========================

add_class(
    class_id="geomancer",
    name="Earthshaker",
    pack="Elemental",
    tagline="Tectonic mage raising Obsidian Golems & shattering floors with Earthquakes.",
    color=(185, 145, 95),
    base_hp=146, base_mp=80, base_atk=16, base_def=11, base_crit=0.08, base_spell_pwr=18,
    base_minion_cap=2, base_vision=9, attack_range=4,
    stat_weights={"defense": 3.8, "spell_pwr": 3.0, "max_hp": 1.6},
    passive_name="Bedrock Skin",
    passive_desc="11 base DEF & 146 HP; seismic spells scale with your defense.",
    abilities=[
        make_aoe("equake", "Tectonic Quake", 14, 3, "Radius-4 earthquake stunning every foe 2t!", (205, 165, 105), mode="self_rad", radius=4, stat="spell_pwr", mult=2.0, flat=18, stun=2),
        make_summon("obsig", "Obsidian Golem", 15, 6, "Raise a colossal 145+ HP Obsidian Golem tank.", (175, 135, 95), minion_name="Obsidian Golem", glyph="G", hp=145, atk=16, defense=11, ai_role="tank"),
        make_buff_or_heal("stskin", "Granite Fortress", 11, 5, "7t Shield + 40% HP stone regeneration!", (195, 165, 115), ai_tag="heal", heal_pct=0.40, shield=7),
    ],
)

add_class(
    class_id="hydromancer",
    name="Tidecaller",
    pack="Elemental",
    tagline="Washes away whole rooms with Tidal Waves & healing Water Elementals.",
    color=(75, 195, 255),
    base_hp=108, base_mp=95, base_atk=12, base_def=5, base_crit=0.14, base_spell_pwr=21,
    base_minion_cap=3, base_vision=10, attack_range=6,
    stat_weights={"spell_pwr": 3.5, "max_mp": 1.3},
    passive_name="Ebb & Flow",
    passive_desc="Regenerates +2 HP & +3 MP every turn.",
    abilities=[
        make_aoe("tsunam", "Tidal Surge", 15, 3, "Flood EVERY visible enemy + 2t stun & heal 15% HP.", (75, 205, 255), mode="visible", stat="spell_pwr", mult=1.85, flat=16, stun=2, self_heal_pct=0.15),
        make_summon("watel", "Water Elemental", 14, 6, "Conjure a healing Water Elemental spirit.", (95, 225, 255), minion_name="Water Spirit", glyph="W", hp=76, atk=15, defense=5, attack_range=5, ai_role="healer"),
        make_strike("hjet", "Abyssal Geyser", 11, 2, "Range-9 high-pressure true water cannon.", (115, 235, 255), rng_tiles=9, stat="spell_pwr", mult=2.5, flat=16, ignore_def=True),
    ],
    on_turn=passive_regen(hp=2, mp=3),
)

add_class(
    class_id="aeromancer",
    name="Tempest Windmage",
    pack="Elemental",
    tagline="Untouchable gale-caster zipping across rooms with Razor Cyclones.",
    color=(185, 245, 235),
    base_hp=94, base_mp=95, base_atk=13, base_def=4, base_crit=0.22, base_spell_pwr=21,
    base_minion_cap=3, base_vision=12, attack_range=7,
    stat_weights={"spell_pwr": 3.4, "crit": 140.0, "vision": 2.5},
    passive_name="Tailwind",
    passive_desc="12-tile clear-sky vision, range-7 wind blades & +2 MP/turn.",
    abilities=[
        make_aoe("cyclon", "Razor Cyclone", 14, 3, "Radius-3 tearing vortex dealing true wind dmg.", (195, 250, 245), mode="target_rad", radius=3, stat="spell_pwr", mult=2.1, flat=16, ignore_def=True),
        make_buff_or_heal("gstep", "Gale Blink", 9, 3, "Teleport on the wind + 4t Shield & stun nearby.", (205, 255, 250), ai_tag="blink", blink_range=(4, 9), landing_dmg=14, landing_stun=1, shield=4),
        make_summon("sylph", "Storm Sylph", 13, 5, "Summon 2 fast ranged Storm Sylphs.", (175, 245, 235), minion_name="Storm Sylph", glyph="s", count=2, hp=42, atk=15, defense=3, attack_range=6, ai_role="ranged"),
    ],
    on_turn=passive_regen(mp=2),
)

add_class(
    class_id="magma_lord",
    name="Volcanic Titan",
    pack="Elemental",
    tagline="Erupting obsidian colossus dropping Caldera Blasts & Magma Bombers.",
    color=(255, 95, 45),
    base_hp=152, base_mp=75, base_atk=19, base_def=10, base_crit=0.12, base_spell_pwr=18,
    base_minion_cap=3, base_vision=11, attack_range=3,
    stat_weights={"defense": 3.4, "spell_pwr": 3.0, "max_hp": 1.8},
    passive_name="Molten Core",
    passive_desc="152 HP, 10 DEF & attacks splash 40% lava to nearby foes.",
    abilities=[
        make_aoe("calder", "Caldera Eruption", 15, 3, "Radius-4 volcanic eruption melting -5 DEF!", (255, 105, 35), mode="self_rad", radius=4, stat="spell_pwr", mult=2.1, flat=20, shred_def=5),
        make_summon("magb", "Magma Imp", 13, 5, "Spawn 2 explosive Magma Imp bombers.", (255, 135, 45), minion_name="Magma Imp", glyph="m", count=2, hp=40, atk=20, defense=4, ai_role="bomber"),
        make_buff_or_heal("lavas", "Obsidian Crust", 12, 5, "Heal 35% HP, 6t Shield & 5t Rage.", (255, 145, 65), ai_tag="buff", heal_pct=0.35, shield=6, rage=5),
    ],
    on_hit=passive_on_hit(splash_ratio=0.40, color=(255, 105, 35)),
)

add_class(
    class_id="crystal_sage",
    name="Prism Crystalmage",
    pack="Elemental",
    tagline="Refracts laser beams through crystalline turrets for pure true damage.",
    color=(215, 175, 255),
    base_hp=104, base_mp=98, base_atk=12, base_def=6, base_crit=0.20, base_spell_pwr=22,
    base_minion_cap=3, base_vision=11, attack_range=6,
    stat_weights={"spell_pwr": 3.6, "crit": 135.0, "defense": 2.2},
    passive_name="Diamond Facets",
    passive_desc="Crystalline 6 DEF, 20% Crit & +2 MP/turn.",
    abilities=[
        make_aoe("pbeam", "Prismatic Refraction", 15, 3, "Refract true laser beams across up to 5 visible foes!", (235, 195, 255), mode="visible", max_targets=5, stat="spell_pwr", mult=2.05, flat=18, ignore_def=True),
        make_summon("cturr", "Prism Turret", 14, 5, "Raise a range-6 crystalline Prism Turret.", (215, 185, 255), minion_name="Prism Turret", glyph="P", hp=66, atk=17, defense=7, attack_range=6, ai_role="ranged"),
        make_buff_or_heal("cward", "Diamond Aegis", 12, 5, "6t Shield + heal 35% HP + +20 MP.", (225, 210, 255), ai_tag="heal", heal_pct=0.35, shield=6, mp_gain=20),
    ],
    on_turn=passive_regen(mp=2),
)

# ======================== NATURE (New Pack, 5) ========================

add_class(
    class_id="fungal_druid",
    name="Myconid Sporelord",
    pack="Nature",
    tagline="Spreads hallucinating Spore Clouds & raises fungal Zombie-Cap armies.",
    color=(135, 215, 125),
    base_hp=118, base_mp=86, base_atk=13, base_def=5, base_crit=0.10, base_lifesteal=0.14, base_spell_pwr=19,
    base_minion_cap=5, base_minion_pwr=4, base_vision=10, attack_range=4,
    stat_weights={"minion_cap": 28.0, "spell_pwr": 3.0, "minion_pwr": 3.5},
    passive_name="Symbiotic Spores",
    passive_desc="Every kill sprouts a Sporeling minion & heals +6 HP!",
    abilities=[
        make_aoe("spcld", "Hallucinogen Spores", 14, 3, "Radius-3 toxic spore cloud stunning foes 2t + 35% drain.", (145, 235, 125), mode="target_rad", radius=3, stat="spell_pwr", mult=1.85, flat=16, stun=2, lifesteal=0.35),
        make_summon("mushg", "Myconid Sovereign", 15, 6, "Sprout a sturdy Myconid Tank mushroom.", (125, 215, 115), minion_name="Myconid Hulk", glyph="M", hp=120, atk=15, defense=8, ai_role="tank"),
        make_buff_or_heal("mycel", "Mycelial Network", 12, 5, "Heal 45% HP & full-surge heal all fungi 60%.", (155, 245, 145), ai_tag="heal", heal_pct=0.45, surge=5, heal_minions_pct=0.6),
    ],
    on_kill=passive_on_kill(hp=6, summon=("Sporeling", "f", (145, 225, 125), 34, 12, "melee"), summon_chance=0.75),
)

add_class(
    class_id="hive_queen",
    name="Apiary Hive-Queen",
    pack="Nature",
    tagline="Commands Royal Jelly healers & endless swarms of Giant Killer Bees.",
    color=(255, 205, 55),
    base_hp=112, base_mp=85, base_atk=14, base_def=5, base_crit=0.16, base_spell_pwr=17,
    base_minion_cap=6, base_minion_pwr=4, base_vision=11, attack_range=5,
    stat_weights={"minion_cap": 32.0, "minion_pwr": 4.0, "spell_pwr": 2.4},
    passive_name="Living Hive",
    passive_desc="Starts with 2 Killer Bees & commands up to 6 buzzing minions!",
    abilities=[
        make_summon("beehv", "Release the Swarm", 13, 4, "Summon 3 fast Killer Bees.", (255, 215, 65), minion_name="Killer Bee", glyph="b", count=3, hp=30, atk=13, defense=2, ai_role="fast", ttl=20),
        make_aoe("stvol", "Stinger Barrage", 13, 3, "Hit up to 5 foes; +10 dmg per living bee!", (255, 225, 75), mode="visible", max_targets=5, stat="minions", mult=1.4, flat=14, shred_def=3),
        make_buff_or_heal("rjelly", "Royal Jelly", 12, 5, "Heal 50% HP, 5t Surge & heal whole hive 70%.", (255, 235, 95), ai_tag="heal", heal_pct=0.50, surge=5, heal_minions_pct=0.7),
    ],
    on_start=passive_start_minions("Killer Bee", "b", (255, 215, 65), hp=30, atk=12, defense=2, ai_role="fast", count=2),
)

add_class(
    class_id="briar_warden",
    name="Thorn Warden",
    pack="Nature",
    tagline="Living bark-knight tangling rooms in razor brambles & Treant tanks.",
    color=(95, 205, 105),
    base_hp=146, base_mp=74, base_atk=16, base_def=10, base_crit=0.10, base_lifesteal=0.12, base_spell_pwr=15,
    base_minion_cap=2, base_vision=10, attack_range=2,
    stat_weights={"defense": 3.6, "max_hp": 1.8, "lifesteal": 115.0},
    passive_name="Living Bark",
    passive_desc="10 base DEF, 146 HP & regenerates +4 HP every turn.",
    abilities=[
        make_aoe("bramb", "Razor Brambles", 13, 3, "Radius-3 thorn snare (2t stun + 35% drain)!", (95, 225, 105), mode="self_rad", radius=3, stat="defense", mult=2.5, flat=16, stun=2, lifesteal=0.35),
        make_summon("treant", "Ancient Treant", 15, 6, "Awaken a massive 145+ HP Ancient Treant tank.", (85, 195, 95), minion_name="Treant", glyph="T", hp=145, atk=16, defense=10, ai_role="tank"),
        make_buff_or_heal("ironbk", "Ironbark Shell", 11, 5, "Heal 45% HP & gain 7-turn Shield.", (115, 235, 125), ai_tag="heal", heal_pct=0.45, shield=7),
    ],
    on_turn=passive_regen(hp=4),
)

add_class(
    class_id="kraken_tamer",
    name="Kraken Caller",
    pack="Nature",
    tagline="Commands colossal sea-monster Tentacles & floods crypts in brine.",
    color=(65, 175, 225),
    base_hp=124, base_mp=86, base_atk=16, base_def=6, base_crit=0.14, base_spell_pwr=19,
    base_minion_cap=4, base_minion_pwr=4, base_vision=10, attack_range=4,
    stat_weights={"spell_pwr": 3.2, "minion_pwr": 3.5, "max_hp": 1.5},
    passive_name="Call of the Deep",
    passive_desc="Starts with a Kraken Tentacle & +2 MP/turn.",
    abilities=[
        make_summon("ktent", "Kraken Tentacles", 14, 5, "Raise 2 crushing Kraken Tentacles.", (65, 185, 235), minion_name="Kraken Arm", glyph="K", count=2, hp=74, atk=17, defense=6, ai_role="melee"),
        make_aoe("maelst", "Maelstrom", 15, 3, "Radius-3 whirlpool stunning foes 2t & -4 DEF!", (85, 205, 255), mode="target_rad", radius=3, stat="spell_pwr", mult=2.0, flat=18, stun=2, shred_def=4),
        make_strike("inkjet", "Abyssal Ink Blast", 11, 2, "Range-8 true pressure-jet + 2t blind stun.", (75, 165, 215), rng_tiles=8, stat="spell_pwr", mult=2.4, flat=16, ignore_def=True, stun=2),
    ],
    on_start=passive_start_minions("Kraken Arm", "K", (65, 185, 235), hp=70, atk=15, defense=5, ai_role="melee"),
    on_turn=passive_regen(mp=2),
)

add_class(
    class_id="dino_tamer",
    name="Raptor Wrangler",
    pack="Nature",
    tagline="Prehistoric pack-leader riding into battle with Raptors & a T-Rex!",
    color=(185, 225, 75),
    base_hp=122, base_mp=72, base_atk=17, base_def=5, base_crit=0.18, base_spell_pwr=10,
    base_minion_cap=4, base_minion_pwr=5, base_vision=11, attack_range=4,
    stat_weights={"minion_cap": 28.0, "minion_pwr": 4.2, "atk": 3.0},
    passive_name="Clever Girl",
    passive_desc="Starts with 2 Velociraptors & commands a 4-dinosaur pack!",
    abilities=[
        make_summon("trex", "Summon T-Rex", 16, 7, "Unleash a colossal 150+ HP T-Rex apex tank!", (205, 235, 75), minion_name="Tyrannosaur", glyph="R", hp=150, atk=22, defense=9, ai_role="tank", scale_stat="atk"),
        make_summon("raptp", "Raptor Pack", 13, 5, "Whistle for 2 blazing-fast Velociraptors.", (165, 225, 85), minion_name="Velociraptor", glyph="r", count=2, hp=46, atk=16, defense=3, ai_role="fast", scale_stat="atk"),
        make_buff_or_heal("aroar", "Apex Roar", 11, 5, "6t Rage + 6t Surge & heal all dinos 50%!", (225, 245, 95), ai_tag="buff", rage=6, surge=6, heal_minions_pct=0.5),
    ],
    on_start=passive_start_minions("Velociraptor", "r", (165, 225, 85), hp=44, atk=14, defense=3, ai_role="fast", count=2),
)
