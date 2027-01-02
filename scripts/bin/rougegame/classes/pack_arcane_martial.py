"""Arcane & Martial Expansion Pack (15 Classes):
5 D&D, 5 Pathfinder, and 5 Martial classes.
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

# ======================== D&D (+5) ========================

add_class(
    class_id="artificer_armorer",
    name="Armorer Artificer",
    pack="D&D",
    tagline="Arcane power-armor smith firing Thunder Gauntlets & Steel Defenders.",
    color=(115, 205, 245),
    base_hp=136, base_mp=76, base_atk=16, base_def=9, base_crit=0.10, base_spell_pwr=15,
    base_minion_cap=2, base_minion_pwr=4, base_vision=10, attack_range=2,
    stat_weights={"defense": 3.4, "spell_pwr": 2.6, "max_hp": 1.6},
    passive_name="Arcane Power-Plate",
    passive_desc="Starts with a Steel Defender tank & +9 base DEF.",
    abilities=[
        make_aoe("tgaunt", "Thunder Gauntlets", 12, 3, "Radius-2 sonic slam + 2t stun & Shield.", (115, 215, 255), mode="self_rad", radius=2, stat="defense", mult=2.6, flat=16, stun=2, self_shield=4),
        make_summon("sdefend", "Steel Defender", 14, 6, "Deploy an armored Steel Defender tank.", (145, 220, 245), minion_name="Steel Defender", glyph="D", hp=118, atk=15, defense=9, ai_role="tank"),
        make_buff_or_heal("afield", "Defensive Field", 11, 5, "Heal 35% HP, 6t Shield & repair constructs.", (135, 235, 255), ai_tag="heal", heal_pct=0.35, shield=6, heal_minions_pct=0.6),
    ],
    on_start=passive_start_minions("Steel Defender", "D", (145, 220, 245), hp=95, atk=13, defense=7, ai_role="tank"),
)

add_class(
    class_id="oathbreaker",
    name="Oathbreaker",
    pack="D&D",
    tagline="Fallen paladin channeling Dreadful Smite & Aura of Hate undead buffs.",
    color=(185, 65, 95),
    base_hp=134, base_mp=70, base_atk=18, base_def=8, base_crit=0.14, base_lifesteal=0.12, base_spell_pwr=14,
    base_minion_cap=3, base_minion_pwr=4, base_vision=9, attack_range=1,
    stat_weights={"atk": 3.4, "defense": 2.4, "minion_pwr": 2.8},
    passive_name="Aura of Hate",
    passive_desc="Fallen smites siphon +5 HP per strike & empower undead allies.",
    abilities=[
        make_strike("dsmite", "Dreadful Smite", 12, 2, "Range-3 2.9x necrotic true strike with 40% drain.", (205, 65, 105), rng_tiles=3, stat="atk", mult=2.9, flat=14, ignore_def=True, lifesteal=0.40),
        make_summon("dknight", "Dread Squire", 14, 6, "Raise 2 armored Dread Squires to fight beside you.", (185, 85, 115), minion_name="Dread Squire", glyph="k", count=2, hp=64, atk=14, defense=6, ai_role="melee", scale_stat="atk"),
        make_buff_or_heal("ahate", "Aura of Hate", 12, 5, "6t Rage + 6t Surge & heal all minions 50%.", (225, 85, 125), ai_tag="buff", rage=6, surge=6, heal_minions_pct=0.5),
    ],
    on_hit=passive_on_hit(hp_gain=5, shred_def=1, color=(205, 65, 105)),
)

add_class(
    class_id="aberrant_mind",
    name="Aberrant Mind",
    pack="D&D",
    tagline="Psionic sorcerer frying brains with Mind Slivers & Gibbering Horrors.",
    color=(185, 115, 255),
    base_hp=94, base_mp=100, base_atk=11, base_def=3, base_crit=0.16, base_spell_pwr=23,
    base_minion_cap=3, base_vision=12, attack_range=7,
    stat_weights={"spell_pwr": 3.7, "max_mp": 1.2, "crit": 120.0},
    passive_name="Telepathic Speech",
    passive_desc="12-tile psionic sight & +3 MP/turn.",
    abilities=[
        make_aoe("psistorm", "Synaptic Static", 15, 3, "Every visible foe takes true psychic dmg & -4 DEF.", (195, 125, 255), mode="visible", stat="spell_pwr", mult=2.0, flat=18, ignore_def=True, shred_def=4),
        make_strike("msliver", "Dissonant Whip", 11, 2, "Range-9 true psychic lance + 2t stun.", (215, 145, 255), rng_tiles=9, stat="spell_pwr", mult=2.4, flat=18, ignore_def=True, stun=2),
        make_summon("abhor", "Star Aberration", 15, 6, "Summon a range-6 psionic Star Aberration.", (175, 105, 245), minion_name="Star Aberration", glyph="a", hp=60, atk=17, defense=4, attack_range=6, ai_role="ranged"),
    ],
    on_turn=passive_regen(mp=3),
)

add_class(
    class_id="bladesinger",
    name="Bladesinger",
    pack="D&D",
    tagline="Elven sword-mage blending Steel Wind Strikes & Bladesong wards.",
    color=(105, 235, 225),
    base_hp=104, base_mp=90, base_atk=17, base_def=6, base_crit=0.22, base_spell_pwr=19,
    base_minion_cap=2, base_vision=10, attack_range=2,
    stat_weights={"atk": 3.0, "spell_pwr": 3.0, "crit": 140.0},
    passive_name="Bladesong Grace",
    passive_desc="22% Crit, +2 MP/turn & attacks shred -1 DEF.",
    abilities=[
        make_aoe("stwind", "Steel Wind Strike", 15, 3, "Slash up to 5 visible foes for true blade-magic dmg.", (115, 245, 235), mode="visible", max_targets=5, stat="atk", mult=2.1, flat=20, ignore_def=True),
        make_buff_or_heal("bsong", "Bladesong Trance", 11, 5, "Gain 6t Shield, 6t Rage & +20 MP!", (145, 255, 245), ai_tag="buff", shield=6, rage=6, mp_gain=20),
        make_summon("phblade", "Dancing Blade", 13, 5, "Conjure a fast animated Dancing Blade.", (125, 235, 255), minion_name="Dancing Blade", glyph="/", hp=52, atk=18, defense=4, ai_role="fast"),
    ],
    on_turn=passive_regen(mp=2),
    on_hit=passive_on_hit(shred_def=1, color=(115, 245, 235)),
)

add_class(
    class_id="swarmkeeper",
    name="Swarmkeeper",
    pack="D&D",
    tagline="Commanding clouds of stinging fey hornets to carry & shred foes.",
    color=(235, 205, 85),
    base_hp=108, base_mp=75, base_atk=16, base_def=4, base_crit=0.18, base_spell_pwr=15,
    base_minion_cap=5, base_minion_pwr=4, base_vision=11, attack_range=6,
    stat_weights={"minion_cap": 26.0, "atk": 3.0, "minion_pwr": 3.5},
    passive_name="Gathered Swarm",
    passive_desc="Every kill spawns a stinging Fey Wasp; 5-minion swarm cap!",
    abilities=[
        make_aoe("waspcld", "Hornet Cyclone", 14, 3, "Radius-3 stinging swarm scaling with living minions!", (245, 215, 85), mode="target_rad", radius=3, stat="minions", mult=1.5, flat=16, shred_def=3),
        make_summon("feywasp", "Fey Hornet", 13, 5, "Summon 3 fast stinging Fey Hornets.", (255, 225, 95), minion_name="Fey Hornet", glyph="w", count=3, hp=30, atk=12, defense=2, ai_role="fast", ttl=18),
        make_buff_or_heal("wshift", "Swarm Blink", 10, 4, "Disperse into wasps to blink away + 4t Shield.", (245, 225, 115), ai_tag="blink", blink_range=(4, 8), shield=4, heal_pct=0.20),
    ],
    on_kill=passive_on_kill(summon=("Fey Wasp", "w", (245, 215, 85), 26, 11, "fast"), summon_chance=0.65),
)

# ======================== PATHFINDER (+5) ========================

add_class(
    class_id="investigator",
    name="Investigator",
    pack="Pathfinder",
    tagline="Devise a Stratagem for guaranteed weak-point executes & 13-tile clues.",
    color=(215, 195, 145),
    base_hp=104, base_mp=72, base_atk=17, base_def=5, base_crit=0.32, base_spell_pwr=12,
    base_minion_cap=2, base_vision=13, attack_range=5,
    stat_weights={"crit": 180.0, "atk": 3.5, "vision": 3.0},
    passive_name="Devise a Stratagem",
    passive_desc="13-tile detective sight, 32% Crit & attacks shred -2 DEF.",
    abilities=[
        make_strike("stratg", "Strategic Strike", 11, 2, "Range-7 3.6x execute true strike vs wounded/bosses!", (235, 215, 145), rng_tiles=7, stat="atk", mult=2.6, execute_mult=3.6, flat=14, ignore_def=True, shred_def=5),
        make_aoe("flashp", "Flash Powder", 12, 4, "Radius-3 alchemical flash stunning foes for 2t.", (255, 245, 195), mode="self_rad", radius=3, stat="atk", mult=1.4, flat=14, stun=2),
        make_summon("houndi", "Sleuth Hound", 12, 5, "Summon a sharp-nosed Sleuth Hound.", (215, 185, 135), minion_name="Sleuth Hound", glyph="h", hp=58, atk=16, defense=4, ai_role="fast", scale_stat="atk"),
    ],
    on_hit=passive_on_hit(shred_def=2, color=(235, 215, 145)),
)

add_class(
    class_id="champion_redeemer",
    name="Redeemer Champion",
    pack="Pathfinder",
    tagline="Unbreakable holy vanguard shielding allies with Glimpse of Redemption.",
    color=(255, 235, 155),
    base_hp=150, base_mp=75, base_atk=16, base_def=10, base_crit=0.10, base_spell_pwr=15,
    base_minion_cap=2, base_vision=10, attack_range=1,
    stat_weights={"defense": 3.8, "max_hp": 1.8, "atk": 2.8},
    passive_name="Champion's Plate",
    passive_desc="10 base DEF, 150 HP & regenerates +3 HP every turn.",
    abilities=[
        make_aoe("glimpse", "Glimpse of Mercy", 13, 3, "Radius-3 radiant rebuke stunning foes 2t + Shield.", (255, 240, 155), mode="self_rad", radius=3, stat="defense", mult=2.4, flat=16, stun=2, self_shield=5),
        make_buff_or_heal("lohred", "Merciful Touch", 13, 5, "Heal 55% HP, gain 5t Shield & heal minions 60%.", (255, 245, 175), ai_tag="heal", heal_pct=0.55, shield=5, heal_minions_pct=0.6),
        make_summon("archon", "Shield Archon", 15, 6, "Call a heavenly Shield Archon healer.", (255, 235, 185), minion_name="Shield Archon", glyph="A", hp=82, atk=14, defense=8, attack_range=4, ai_role="healer"),
    ],
    on_turn=passive_regen(hp=3),
)

add_class(
    class_id="gunslinger_drifter",
    name="Pistol Drifter",
    pack="Pathfinder",
    tagline="Blade-and-pistol skirmisher chaining Reloading Strikes & ricochets.",
    color=(235, 175, 105),
    base_hp=106, base_mp=68, base_atk=18, base_def=4, base_crit=0.26, base_spell_pwr=10,
    base_minion_cap=2, base_vision=11, attack_range=5,
    stat_weights={"atk": 3.5, "crit": 160.0},
    passive_name="Sword & Pistol",
    passive_desc="26% Crit & hits splash 35% shrapnel to an adjacent foe.",
    abilities=[
        make_strike("rload", "Reloading Strike", 10, 2, "Range-5 2.7x true shot that cuts other cooldowns by 1t!", (255, 195, 105), rng_tiles=5, stat="atk", mult=2.7, flat=12, ignore_def=True, reduce_cds=True),
        make_aoe("ricoch", "Ricochet Fan", 13, 3, "Fan the hammer across up to 4 visible foes!", (255, 210, 115), mode="visible", max_targets=4, stat="atk", mult=1.75, flat=12),
        make_buff_or_heal("tumble", "Drifter's Roll", 9, 4, "Tumble-blink away + 4t Rage & +15 MP.", (235, 185, 115), ai_tag="blink", blink_range=(3, 6), rage=4, mp_gain=15),
    ],
    on_hit=passive_on_hit(splash_ratio=0.35, color=(255, 195, 105)),
)

add_class(
    class_id="inventor_mech",
    name="Armor Inventor",
    pack="Pathfinder",
    tagline="Unstable Overdrive power-suit venting Megavolt blasts & Construct Drones.",
    color=(245, 155, 75),
    base_hp=138, base_mp=72, base_atk=17, base_def=9, base_crit=0.14, base_spell_pwr=16,
    base_minion_cap=3, base_minion_pwr=4, base_vision=10, attack_range=3,
    stat_weights={"defense": 3.2, "atk": 3.0, "spell_pwr": 2.4},
    passive_name="Overdrive Core",
    passive_desc="9 base DEF, 138 HP & +2 MP/turn from dynamo core.",
    abilities=[
        make_aoe("megavlt", "Megavolt Surge", 14, 3, "Hit up to 5 visible foes for true lightning dmg & -3 DEF.", (135, 235, 255), mode="visible", max_targets=5, stat="spell_pwr", mult=2.0, flat=18, ignore_def=True, shred_def=3),
        make_buff_or_heal("ovdrv", "Unstable Overdrive", 11, 5, "6t Rage + 5t Shield + 5t Surge!", (255, 165, 75), ai_tag="buff", rage=6, shield=5, surge=5),
        make_summon("cproto", "Prototype Construct", 14, 6, "Deploy an armored Prototype Construct tank.", (245, 175, 85), minion_name="Proto-Construct", glyph="C", hp=115, atk=16, defense=8, ai_role="tank"),
    ],
    on_turn=passive_regen(mp=2),
)

add_class(
    class_id="animist",
    name="Spirit Animist",
    pack="Pathfinder",
    tagline="Binds primal Apparitions for healing wells, spirit storms & guardians.",
    color=(115, 245, 185),
    base_hp=104, base_mp=95, base_atk=12, base_def=4, base_crit=0.12, base_spell_pwr=21,
    base_minion_cap=3, base_minion_pwr=4, base_vision=11, attack_range=6,
    stat_weights={"spell_pwr": 3.4, "minion_pwr": 3.0, "max_mp": 1.2},
    passive_name="Apparition Attunement",
    passive_desc="Regenerates +2 HP & +2 MP/turn from bound nature spirits.",
    abilities=[
        make_aoe("spstorm", "Apparition Tempest", 14, 3, "Radius-3 spirit storm with 35% drain & 1t stun.", (115, 245, 195), mode="target_rad", radius=3, stat="spell_pwr", mult=2.0, flat=16, lifesteal=0.35, stun=1),
        make_summon("appar", "Primal Apparition", 14, 5, "Manifest a healing Primal Apparition spirit.", (135, 255, 205), minion_name="Apparition", glyph="a", hp=66, atk=15, defense=5, attack_range=5, ai_role="healer"),
        make_buff_or_heal("spwell", "Garden of Healing", 13, 5, "Heal 50% HP & heal all minions 70% HP.", (125, 255, 185), ai_tag="heal", heal_pct=0.50, heal_minions_pct=0.7),
    ],
    on_turn=passive_regen(hp=2, mp=2),
)

# ======================== MARTIAL (New Pack, 5) ========================

add_class(
    class_id="drunken_master",
    name="Drunken Master",
    pack="Martial",
    tagline="Unpredictable swaying brawler sipping Healing Brews & dizzying rooms.",
    color=(235, 185, 115),
    base_hp=124, base_mp=65, base_atk=18, base_def=6, base_crit=0.22, base_lifesteal=0.10, base_spell_pwr=10,
    base_minion_cap=2, base_vision=9, attack_range=1,
    stat_weights={"atk": 3.5, "crit": 140.0, "max_hp": 1.5},
    passive_name="Staggering Sway",
    passive_desc="High 22% Crit & restores +6 HP on every kill.",
    abilities=[
        make_aoe("swayk", "Tipsy Whirlwind", 11, 2, "Radius-2 spinning kick stunning foes for 2t!", (245, 195, 115), mode="self_rad", radius=2, stat="atk", mult=2.0, flat=10, stun=2),
        make_buff_or_heal("gourd", "Sip Rice-Wine", 10, 4, "Heal 45% HP + 5t Rage + 4t Shield!", (255, 215, 125), ai_tag="heal", heal_pct=0.45, rage=5, shield=4),
        make_summon("brawlp", "Tavern Buddy", 12, 6, "Call a rowdy Tavern Buddy brawler!", (225, 175, 105), minion_name="Tavern Buddy", glyph="b", hp=78, atk=16, defense=5, ai_role="melee", scale_stat="atk"),
    ],
    on_kill=passive_on_kill(hp=6),
)

add_class(
    class_id="spear_dancer",
    name="Dragon Lancer",
    pack="Martial",
    tagline="Vaulting polearm master skewering lines of foes from reach-2.",
    color=(255, 135, 85),
    base_hp=120, base_mp=65, base_atk=19, base_def=6, base_crit=0.20, base_spell_pwr=10,
    base_minion_cap=2, base_vision=10, attack_range=2,
    stat_weights={"atk": 3.6, "crit": 135.0, "defense": 2.0},
    passive_name="Skyward Polearm",
    passive_desc="Reach-2 dragon-spear piercing +20% true damage vs Elites/Bosses.",
    abilities=[
        make_strike("skydiv", "Dragon Dive", 12, 2, "Range-7 3.1x true-damage vaulting spear thrust!", (255, 145, 85), rng_tiles=7, stat="atk", mult=3.1, flat=14, ignore_def=True),
        make_aoe("sweep", "Crescent Halberd", 11, 2, "Radius-2 sweeping spear arc shredding -4 DEF.", (255, 165, 95), mode="self_rad", radius=2, stat="atk", mult=2.1, flat=10, shred_def=4),
        make_buff_or_heal("vleap", "Vaulting Leap", 10, 4, "Leap across combat, stunning landing foes + 4t Shield.", (255, 185, 105), ai_tag="blink", blink_range=(3, 7), landing_dmg=18, landing_stun=2, shield=4),
    ],
    on_hit=passive_on_hit(bonus_true_ratio=0.20, boss_only=True, color=(255, 145, 85)),
)

add_class(
    class_id="kensei_blade",
    name="Kensei Blademaster",
    pack="Martial",
    tagline="Sword-saint chaining lightning-fast slashes & cooldown resets.",
    color=(235, 240, 255),
    base_hp=112, base_mp=70, base_atk=20, base_def=6, base_crit=0.28, base_spell_pwr=10,
    base_minion_cap=1, base_vision=10, attack_range=1,
    stat_weights={"atk": 3.8, "crit": 170.0},
    passive_name="One With The Blade",
    passive_desc="28% Crit & every strike deals +15% bonus true sword-aura damage.",
    abilities=[
        make_strike("kcut", "Heavenly Cut", 11, 2, "Range-4 3.4x execute true slash; cuts cooldowns by 1t.", (245, 245, 255), rng_tiles=4, stat="atk", mult=2.8, execute_mult=3.6, flat=12, ignore_def=True, reduce_cds=True),
        make_aoe("blstorm", "Thousand Cuts", 14, 3, "Radius-2 flurry slashing every nearby foe with true dmg.", (225, 235, 255), mode="self_rad", radius=2, stat="atk", mult=2.2, flat=12, ignore_def=True),
        make_buff_or_heal("zanshin", "Zanshin Focus", 10, 5, "Heal 35% HP + 5t Rage + 5t Shield.", (215, 235, 255), ai_tag="buff", heal_pct=0.35, rage=5, shield=5),
    ],
    on_hit=passive_on_hit(bonus_true_ratio=0.15, color=(235, 240, 255)),
)

add_class(
    class_id="gladiator",
    name="Arena Gladiator",
    pack="Martial",
    tagline="Crowd-favorite colosseum champion netting foes & earning gold cheers.",
    color=(235, 145, 75),
    base_hp=136, base_mp=60, base_atk=19, base_def=7, base_crit=0.18, base_lifesteal=0.10, base_spell_pwr=8,
    base_minion_cap=2, base_vision=10, attack_range=2,
    stat_weights={"atk": 3.5, "max_hp": 1.6, "defense": 2.4},
    passive_name="Roar of the Crowd",
    passive_desc="Every kill awards +20 Gold & +10 HP from roaring spectators!",
    abilities=[
        make_strike("tridnt", "Net & Trident", 10, 2, "Range-4 2.6x strike that nets target (2t stun & -4 DEF).", (245, 165, 85), rng_tiles=4, stat="atk", mult=2.6, flat=10, stun=2, shred_def=4),
        make_aoe("warcry", "Champion's Cleave", 12, 3, "Radius-2 heavy trident spin + 4t Shield.", (255, 155, 75), mode="self_rad", radius=2, stat="atk", mult=2.1, flat=12, self_shield=4),
        make_summon("secutor", "Arena Partner", 13, 6, "Call a shielded Secutor gladiator tank.", (225, 145, 85), minion_name="Secutor", glyph="G", hp=105, atk=16, defense=7, ai_role="tank", scale_stat="atk"),
    ],
    on_kill=passive_on_kill(hp=10, gold=20),
)

add_class(
    class_id="ninjutsu_master",
    name="Shinobi Master",
    pack="Martial",
    tagline="Shuriken-throwing shadow master splitting into Kage Bunshin clones.",
    color=(115, 145, 225),
    base_hp=100, base_mp=78, base_atk=18, base_def=4, base_crit=0.30, base_spell_pwr=14,
    base_minion_cap=4, base_minion_pwr=3, base_vision=11, attack_range=5,
    stat_weights={"atk": 3.4, "crit": 170.0, "minion_cap": 24.0},
    passive_name="Silent Step",
    passive_desc="Range-5 shurikens, 11-tile nightvision & 30% base Crit!",
    abilities=[
        make_aoe("shurik", "Shuriken Fan", 11, 2, "Fling steel stars at up to 5 visible foes!", (165, 195, 245), mode="visible", max_targets=5, stat="atk", mult=1.75, flat=10),
        make_summon("kageb", "Shadow Clones", 14, 5, "Summon 3 Shadow Clones & enter 3t Stealth!", (125, 155, 235), minion_name="Shadow Clone", glyph="n", count=3, hp=34, atk=14, defense=3, ai_role="fast", ttl=18, scale_stat="atk", grant_stealth=3),
        make_strike("kunai", "Throat Strike", 12, 3, "Range-5 3.6x execute true strike vs wounded targets.", (185, 145, 255), rng_tiles=5, stat="atk", mult=2.6, execute_mult=3.6, flat=12, ignore_def=True),
    ],
)
