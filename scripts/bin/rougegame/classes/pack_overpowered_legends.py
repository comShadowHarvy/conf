"""Overpowered & Anime/Retro Expansion Pack (15 Classes):
9 Overpowered classes + 6 Anime & Retro classes.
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

# ======================== OVERPOWERED (+9) ========================

add_class(
    class_id="black_hole",
    name="Singularity Avatar",
    pack="Overpowered",
    tagline="[OP] Living black hole swallowing whole rooms with 60% mass-drain.",
    color=(185, 85, 255),
    base_hp=220, base_mp=150, base_atk=28, base_def=12, base_crit=0.35, base_lifesteal=0.35, base_spell_pwr=36,
    base_minion_cap=3, base_minion_pwr=10, base_vision=14, attack_range=7,
    stat_weights={"spell_pwr": 4.2, "lifesteal": 150.0},
    passive_name="Spaghettification",
    passive_desc="[OP] 35% Lifesteal, +10 HP/+5 MP per turn & zero-defense crushing aura.",
    abilities=[
        make_aoe("evhor", "Event Horizon", 18, 3, "Every visible foe takes huge true dmg (60% drain + 0 DEF + 2t stun)!", (195, 95, 255), mode="visible", stat="spell_pwr", mult=3.4, flat=70, ignore_def=True, lifesteal=0.60, stun=2, zero_def=True),
        make_summon("quas", "Orbiting Quasars", 16, 5, "Summon 2 range-7 Orbiting Quasar cannons.", (145, 195, 255), minion_name="Quasar", glyph="Q", count=2, hp=120, atk=32, defense=9, attack_range=7, ai_role="ranged"),
        make_buff_or_heal("hawk", "Hawking Collapse", 0, 6, "Full HP/MP restore + 8t Shield & 8t Rage!", (215, 125, 255), ai_tag="heal", full_restore=True, shield=8, rage=8),
    ],
    on_turn=passive_regen(hp=10, mp=5),
)

add_class(
    class_id="multiverse_king",
    name="Multiverse Sovereign",
    pack="Overpowered",
    tagline="[OP] Summons alternate-universe Hero Variants & shatters timelines.",
    color=(115, 235, 255),
    base_hp=210, base_mp=155, base_atk=26, base_def=11, base_crit=0.35, base_spell_pwr=35,
    base_minion_cap=5, base_minion_pwr=12, base_vision=14, attack_range=7,
    stat_weights={"minion_cap": 35.0, "spell_pwr": 4.0},
    passive_name="Infinite Variants",
    passive_desc="[OP] Starts with 2 Prime Variants & +5 MP/turn across timelines.",
    abilities=[
        make_summon("varnt", "Summon Variants", 18, 5, "Pull 3 elite Alternate-Universe Heroes into battle!", (125, 245, 255), minion_name="Prime Variant", glyph="V", count=3, hp=130, atk=30, defense=10, attack_range=5, ai_role="ranged"),
        make_aoe("incur", "Multiverse Incursion", 18, 3, "Every visible foe takes massive true incursion dmg + 2t stun!", (155, 215, 255), mode="visible", stat="spell_pwr", mult=3.3, flat=75, ignore_def=True, stun=2),
        make_buff_or_heal("nexus", "Nexus Convergence", 0, 6, "Full HP/MP restore + 8t Surge & full-heal all variants!", (195, 255, 255), ai_tag="heal", full_restore=True, surge=8, shield=8, heal_minions_pct=1.0),
    ],
    on_start=passive_start_minions("Prime Variant", "V", (125, 245, 255), hp=125, atk=26, defense=8, attack_range=5, ai_role="ranged", count=2),
    on_turn=passive_regen(hp=8, mp=5),
)

add_class(
    class_id="cheat_engine",
    name="Memory Editor",
    pack="Overpowered",
    tagline="[OP] Edits enemy HP pointers to 1 & locks player vitals at 9999.",
    color=(95, 255, 145),
    base_hp=230, base_mp=160, base_atk=30, base_def=13, base_crit=0.45, base_spell_pwr=36,
    base_minion_cap=3, base_minion_pwr=10, base_vision=15, attack_range=8,
    stat_weights={"atk": 3.8, "spell_pwr": 3.8, "crit": 160.0},
    passive_name="Freeze Pointer",
    passive_desc="[OP] 15-tile wallhack sight, 45% Crit, +12 HP/+6 MP per turn!",
    abilities=[
        make_strike("hexed", "Set enemy.hp = 1", 14, 2, "Range-12 colossal true memory overwrite strike!", (105, 255, 155), rng_tiles=12, stat="spell_pwr", mult=4.8, flat=120, ignore_def=True, reduce_cds=True),
        make_aoe("noclip", "NOP Enemy AI", 16, 4, "Freeze EVERY visible foe for 4 turns & zero DEF!", (135, 255, 185), mode="visible", stat="spell_pwr", mult=2.8, flat=60, ignore_def=True, stun=4, zero_def=True),
        make_buff_or_heal("godptr", "Lock HP = MAX", 0, 5, "Full HP/MP restore + 8t Shield + 8t Rage + +200g!", (255, 245, 95), ai_tag="heal", full_restore=True, shield=8, rage=8, gold_gain=200),
    ],
    on_turn=passive_regen(hp=12, mp=6),
)

add_class(
    class_id="rng_god",
    name="RNJesus",
    pack="Overpowered",
    tagline="[OP] 75% base Crit deity blessing every roll with Nat-20 miracles.",
    color=(255, 235, 105),
    base_hp=205, base_mp=145, base_atk=30, base_def=10, base_crit=0.75, base_lifesteal=0.22, base_spell_pwr=32,
    base_minion_cap=3, base_minion_pwr=10, base_vision=13, attack_range=6,
    stat_weights={"atk": 4.0, "crit": 120.0, "spell_pwr": 3.5},
    passive_name="Loaded Dice",
    passive_desc="[OP] Insane 75% base Crit & +77 Gold on every kill!",
    abilities=[
        make_strike("nat20", "Natural 20 Smite", 14, 2, "Range-10 colossal 4.5x true golden miracle!", (255, 245, 115), rng_tiles=10, stat="atk", mult=4.5, flat=95, ignore_def=True, gold_bonus=77),
        make_aoe("jackp", "777 Jackpot", 18, 3, "Every visible foe blasted by true golden rain + 2t stun!", (255, 225, 85), mode="visible", stat="spell_pwr", mult=3.2, flat=70, ignore_def=True, stun=2),
        make_buff_or_heal("mircl", "Divine Miracle", 0, 5, "Full HP/MP restore + 7t Rage + 7t Shield!", (255, 250, 155), ai_tag="heal", full_restore=True, rage=7, shield=7),
    ],
    on_kill=passive_on_kill(hp=15, gold=77),
)

add_class(
    class_id="infinity_golem",
    name="Ouroboros Titan",
    pack="Overpowered",
    tagline="[OP] 320-HP indestructible eternal colossus regenerating +18 HP/turn.",
    color=(145, 245, 195),
    base_hp=320, base_mp=120, base_atk=30, base_def=18, base_crit=0.25, base_lifesteal=0.25, base_spell_pwr=24,
    base_minion_cap=3, base_minion_pwr=10, base_vision=12, attack_range=2,
    stat_weights={"max_hp": 2.4, "defense": 4.2, "atk": 3.8},
    passive_name="Eternal Loop",
    passive_desc="[OP] 320 HP, 18 DEF & regenerates +18 HP every single turn!",
    abilities=[
        make_aoe("wrldcr", "World-Crusher Slam", 16, 3, "Radius-4 DEF-scaling true cataclysm + 3t stun!", (155, 255, 205), mode="self_rad", radius=4, stat="defense", mult=4.5, flat=80, ignore_def=True, stun=3),
        make_summon("ourom", "Mini-Colossus", 16, 6, "Spawn an indestructible 220+ HP Mini-Colossus tank.", (135, 235, 185), minion_name="Mini-Colossus", glyph="O", hp=220, atk=30, defense=15, ai_role="tank"),
        make_buff_or_heal("etren", "Infinite Renewal", 0, 6, "Full HP/MP restore + 9t Shield + 9t Mutagen!", (175, 255, 225), ai_tag="heal", full_restore=True, shield=9, mutagen=9),
    ],
    on_turn=passive_regen(hp=18, mp=4),
)

add_class(
    class_id="author_pen",
    name="Plot Author",
    pack="Overpowered",
    tagline="[OP] Rewrites the dungeon script mid-fight, erasing villains with Red Ink.",
    color=(255, 105, 135),
    base_hp=205, base_mp=160, base_atk=26, base_def=10, base_crit=0.35, base_spell_pwr=38,
    base_minion_cap=4, base_minion_pwr=10, base_vision=15, attack_range=8,
    stat_weights={"spell_pwr": 4.5, "max_mp": 1.4},
    passive_name="Omniscient Narrator",
    passive_desc="[OP] 15-tile narrator vision & +8 HP/+6 MP per turn.",
    abilities=[
        make_aoe("redink", "Red-Ink Retcon", 18, 3, "Erase EVERY visible foe's armor (0 DEF) + massive true dmg!", (255, 85, 115), mode="visible", stat="spell_pwr", mult=3.5, flat=80, ignore_def=True, zero_def=True, stun=2),
        make_summon("prota", "Write Protagonists", 16, 5, "Pen 3 overpowered Side-Protagonists into the story!", (255, 185, 125), minion_name="Protagonist", glyph="P", count=3, hp=135, atk=30, defense=10, ai_role="melee"),
        make_buff_or_heal("deusx", "Deus Ex Machina", 0, 5, "Full HP/MP restore + 8t Rage + 8t Shield!", (255, 235, 145), ai_tag="heal", full_restore=True, rage=8, shield=8),
    ],
    on_turn=passive_regen(hp=8, mp=6),
)

add_class(
    class_id="star_forger",
    name="Celestial Star-Forger",
    pack="Overpowered",
    tagline="[OP] Throws newborn Supernovas across rooms & commands Astral Dragons.",
    color=(255, 205, 95),
    base_hp=225, base_mp=160, base_atk=28, base_def=12, base_crit=0.32, base_spell_pwr=38,
    base_minion_cap=3, base_minion_pwr=12, base_vision=15, attack_range=8,
    stat_weights={"spell_pwr": 4.4, "minion_pwr": 4.0},
    passive_name="Stellar Nursery",
    passive_desc="[OP] 15-tile starlight aura & +10 HP/+6 MP per turn!",
    abilities=[
        make_aoe("supnv", "Detonate Supernova", 18, 3, "Radius-5 cosmic explosion dealing huge true dmg + 2t stun!", (255, 195, 75), mode="target_rad", radius=5, stat="spell_pwr", mult=3.6, flat=90, ignore_def=True, stun=2),
        make_summon("stdrg", "Astral Star-Dragon", 18, 6, "Forge a colossal range-6 Astral Star-Dragon!", (255, 225, 115), minion_name="Star-Dragon", glyph="D", hp=190, atk=36, defense=13, attack_range=6, ai_role="ranged"),
        make_buff_or_heal("stcore", "Ignite Star-Core", 0, 6, "Full HP/MP restore + 8t Shield + 8t Surge!", (255, 240, 145), ai_tag="heal", full_restore=True, shield=8, surge=8, heal_minions_pct=1.0),
    ],
    on_turn=passive_regen(hp=10, mp=6),
)

add_class(
    class_id="void_emperor",
    name="Null-Pointer Emperor",
    pack="Overpowered",
    tagline="[OP] Dereferences enemies into Segfaults & commands Kernel Panic golems.",
    color=(185, 125, 255),
    base_hp=215, base_mp=160, base_atk=28, base_def=12, base_crit=0.38, base_spell_pwr=37,
    base_minion_cap=4, base_minion_pwr=10, base_vision=14, attack_range=7,
    stat_weights={"spell_pwr": 4.2, "atk": 3.4},
    passive_name="SEGFAULT (Core Dumped)",
    passive_desc="[OP] Every attack zeroes -4 DEF & +10 HP/+6 MP per turn.",
    abilities=[
        make_aoe("segf", "Kernel Panic", 18, 3, "Crash EVERY visible foe (0 DEF, 3t stun, massive true dmg)!", (205, 125, 255), mode="visible", stat="spell_pwr", mult=3.4, flat=80, ignore_def=True, stun=3, zero_def=True),
        make_summon("kproc", "Kernel Guardian", 16, 6, "Fork 2 armored Kernel Guardian constructs.", (175, 145, 255), minion_name="Kernel Guard", glyph="K", count=2, hp=160, atk=32, defense=12, ai_role="tank"),
        make_buff_or_heal("rebt", "Instant Reboot", 0, 6, "Full HP/MP restore + 8t Shield + 8t Rage!", (155, 235, 255), ai_tag="heal", full_restore=True, shield=8, rage=8),
    ],
    on_turn=passive_regen(hp=10, mp=6),
    on_hit=passive_on_hit(shred_def=4, color=(205, 125, 255)),
)

add_class(
    class_id="speed_force",
    name="Tachyon Flashgod",
    pack="Overpowered",
    tagline="[OP] Moves faster than light — 55% Crit, Infinite Mass Punches & Time Mirages.",
    color=(255, 215, 55),
    base_hp=200, base_mp=150, base_atk=34, base_def=10, base_crit=0.55, base_spell_pwr=28,
    base_minion_cap=4, base_minion_pwr=10, base_vision=14, attack_range=4,
    stat_weights={"atk": 4.4, "crit": 150.0},
    passive_name="Speed Force Aura",
    passive_desc="[OP] 55% Crit, +30% true speed-lightning & +10 HP/+5 MP per turn!",
    abilities=[
        make_strike("imass", "Infinite Mass Punch", 14, 2, "Range-8 4.8x relativistic true punch + 3t stun!", (255, 235, 75), rng_tiles=8, stat="atk", mult=4.8, flat=100, ignore_def=True, stun=3, reduce_cds=True),
        make_summon("smirg", "Speed Mirages", 15, 5, "Create 3 blazing-fast Speed Mirages!", (255, 205, 65), minion_name="Speed Mirage", glyph="S", count=3, hp=110, atk=32, defense=8, ai_role="fast", scale_stat="atk"),
        make_buff_or_heal("phvib", "Phase Vibration", 0, 5, "Full HP/MP restore + 7t Stealth + 7t Rage!", (255, 245, 125), ai_tag="heal", full_restore=True, stealth=7, rage=7),
    ],
    on_turn=passive_regen(hp=10, mp=5),
    on_hit=passive_on_hit(bonus_true_ratio=0.30, color=(255, 235, 75)),
)

# ======================== ANIME & RETRO (New Pack, 6) ========================

add_class(
    class_id="mecha_ace",
    name="Super-Robot Pilot",
    pack="Anime & Retro",
    tagline="Screaming Giga-Drill Breakers & Rocket Punches fueled by Hot-Blooded Spirit!",
    color=(255, 85, 95),
    base_hp=150, base_mp=80, base_atk=20, base_def=10, base_crit=0.18, base_spell_pwr=16,
    base_minion_cap=2, base_vision=11, attack_range=3,
    stat_weights={"atk": 3.6, "defense": 3.2, "max_hp": 1.8},
    passive_name="Spiral Spirit",
    passive_desc="150 HP, 10 DEF & +8 HP/+4 MP on every kill!",
    abilities=[
        make_strike("gdril", "GIGA DRILL BREAKER", 14, 3, "Range-5 3.6x execute true drill piercing heavens!", (255, 215, 65), rng_tiles=5, stat="atk", mult=3.0, execute_mult=3.8, flat=16, ignore_def=True, shred_def=6),
        make_aoe("rockp", "Rocket Punch Salvo", 13, 3, "Hit up to 5 visible foes with rocket fists + 1t stun!", (255, 105, 95), mode="visible", max_targets=5, stat="atk", mult=1.85, flat=16, stun=1),
        make_buff_or_heal("hblod", "Hot-Blooded Spirit", 11, 5, "Heal 45% HP + 6t Rage + 6t Shield!", (255, 145, 75), ai_tag="heal", heal_pct=0.45, rage=6, shield=6),
    ],
    on_kill=passive_on_kill(hp=8, mp=4),
)

add_class(
    class_id="magical_girl",
    name="Starlight Mahou",
    pack="Anime & Retro",
    tagline="Transformation sequence invincibility, Rainbow Heart Beams & Mascot healers.",
    color=(255, 145, 225),
    base_hp=106, base_mp=98, base_atk=13, base_def=5, base_crit=0.20, base_spell_pwr=23,
    base_minion_cap=3, base_vision=12, attack_range=6,
    stat_weights={"spell_pwr": 3.7, "crit": 135.0, "max_mp": 1.2},
    passive_name="Power of Love & Justice",
    passive_desc="12-tile sparkle aura & +2 HP/+3 MP every turn!",
    abilities=[
        make_aoe("starb", "Starlight Prism Beam", 15, 3, "Blast EVERY visible foe with true rainbow magic + 1t stun!", (255, 165, 235), mode="visible", stat="spell_pwr", mult=2.0, flat=18, ignore_def=True, stun=1),
        make_summon("masct", "Magical Mascot", 13, 5, "Call a cute healing Magical Mascot spirit!", (255, 215, 245), minion_name="Star Mascot", glyph="m", hp=66, atk=16, defense=5, attack_range=5, ai_role="healer"),
        make_buff_or_heal("trns", "Starlight Transformation", 12, 5, "Heal 55% HP + 6t Shield + 6t Rage!", (255, 195, 245), ai_tag="heal", heal_pct=0.55, shield=6, rage=6),
    ],
    on_turn=passive_regen(hp=2, mp=3),
)

add_class(
    class_id="card_duelist",
    name="Shadow Card-Duelist",
    pack="Anime & Retro",
    tagline="Believes in the Heart of the Cards — summons Blue-Eyes Dragons & Trap Cards!",
    color=(135, 175, 255),
    base_hp=108, base_mp=90, base_atk=14, base_def=5, base_crit=0.22, base_spell_pwr=20,
    base_minion_cap=4, base_minion_pwr=5, base_vision=11, attack_range=5,
    stat_weights={"minion_pwr": 4.2, "spell_pwr": 3.2, "crit": 130.0},
    passive_name="Heart of the Cards",
    passive_desc="+5 base Minion Power, 22% Crit & +2 MP/turn!",
    abilities=[
        make_summon("bedrg", "Summon Ultimate Dragon", 16, 6, "Tribute-summon a 150+ HP Ultimate White Dragon tank!", (175, 225, 255), minion_name="White Dragon", glyph="D", hp=150, atk=23, defense=9, attack_range=4, ai_role="tank"),
        make_aoe("mforc", "Mirror Force Trap", 14, 4, "Radius-3 trap blast shattering foes (2t stun + -5 DEF)!", (225, 145, 255), mode="self_rad", radius=3, stat="spell_pwr", mult=2.1, flat=18, stun=2, shred_def=5),
        make_buff_or_heal("potgd", "Pot of Greed", 6, 4, "Draw 2 cards: +35 MP, +30% HP & 5t Surge!", (115, 245, 165), ai_tag="buff", heal_pct=0.30, mp_gain=35, surge=5),
    ],
    on_turn=passive_regen(mp=2),
)

add_class(
    class_id="monster_tamer",
    name="Pocket Monster Tamer",
    pack="Anime & Retro",
    tagline="Throws Capture Spheres to build an elite elemental monster squad!",
    color=(255, 105, 85),
    base_hp=112, base_mp=86, base_atk=14, base_def=5, base_crit=0.14, base_spell_pwr=17,
    base_minion_cap=5, base_minion_pwr=6, base_vision=11, attack_range=5,
    stat_weights={"minion_cap": 32.0, "minion_pwr": 4.5},
    passive_name="Gotta Catch 'Em All",
    passive_desc="Starts with a Spark Mouse & +6 Minion Power; 5-monster squad!",
    abilities=[
        make_summon("drgz", "Release Fire Wyrm", 15, 6, "Send out a tanky Fire Wyrm monster!", (255, 125, 65), minion_name="Fire Wyrm", glyph="W", hp=130, atk=20, defense=8, attack_range=4, ai_role="tank"),
        make_summon("elms", "Release Spark Mouse", 12, 4, "Send out a fast range-5 Spark Mouse!", (255, 235, 75), minion_name="Spark Mouse", glyph="p", hp=54, atk=17, defense=4, attack_range=5, ai_role="ranged"),
        make_buff_or_heal("frest", "Full Restore Spray", 12, 5, "Heal 50% HP, 6t Surge & full-heal your whole squad!", (115, 245, 185), ai_tag="heal", heal_pct=0.50, surge=6, heal_minions_pct=1.0),
    ],
    on_start=passive_start_minions("Spark Mouse", "p", (255, 235, 75), hp=52, atk=14, defense=3, attack_range=5, ai_role="ranged"),
)

add_class(
    class_id="pixel_hero",
    name="8-Bit Cartridge Hero",
    pack="Anime & Retro",
    tagline="Retro dungeon crawler tossing Boomerangs, Bombs & 1-UP Mushrooms.",
    color=(95, 235, 115),
    base_hp=124, base_mp=76, base_atk=18, base_def=7, base_crit=0.20, base_spell_pwr=14,
    base_minion_cap=2, base_vision=11, attack_range=3,
    stat_weights={"atk": 3.4, "defense": 2.4, "crit": 135.0},
    passive_name="Blow on the Cartridge",
    passive_desc="Kills drop +18 Gold & +6 HP heart pickups!",
    abilities=[
        make_aoe("boomr", "Spinning Boomerang", 11, 2, "Hit up to 4 visible foes & stun them 2t!", (115, 225, 255), mode="visible", max_targets=4, stat="atk", mult=1.7, flat=12, stun=2),
        make_aoe("pixbm", "8-Bit Bomb", 13, 3, "Radius-3 pixel explosion shredding -5 DEF!", (255, 145, 65), mode="target_rad", radius=3, stat="atk", mult=2.0, flat=16, shred_def=5),
        make_buff_or_heal("oneup", "1-UP Mushroom", 13, 6, "Heal 70% HP + 5t Star-Power Shield & Rage!", (105, 255, 115), ai_tag="heal", heal_pct=0.70, shield=5, rage=5),
    ],
    on_kill=passive_on_kill(hp=6, gold=18),
)

add_class(
    class_id="fighting_champ",
    name="Arcade Quarter-Muncher",
    pack="Anime & Retro",
    tagline="Inputs QCF+P Fireballs, Dragon Punches & 20-hit Super Combos!",
    color=(255, 175, 55),
    base_hp=126, base_mp=76, base_atk=20, base_def=6, base_crit=0.24, base_spell_pwr=15,
    base_minion_cap=1, base_vision=10, attack_range=4,
    stat_weights={"atk": 3.7, "crit": 155.0},
    passive_name="EX Meter Gain",
    passive_desc="24% Crit & every hit builds +4 MP Super Meter!",
    abilities=[
        make_strike("shory", "Rising Dragon Punch", 12, 2, "Range-3 3.2x invincible uppercut + 2t stun!", (255, 145, 55), rng_tiles=3, stat="atk", mult=3.2, flat=14, ignore_def=True, stun=2),
        make_aoe("hadok", "EX Wave Blast", 13, 3, "Hit up to 4 visible foes with piercing ki blasts!", (95, 215, 255), mode="visible", max_targets=4, stat="atk", mult=1.9, flat=16, ignore_def=True),
        make_buff_or_heal("instc", "Insert Quarter", 11, 5, "Continue! Heal 55% HP + 6t Rage + 5t Shield!", (255, 225, 75), ai_tag="heal", heal_pct=0.55, rage=6, shield=5),
    ],
    on_hit=passive_on_hit(mp_gain=4, color=(255, 175, 55)),
)
