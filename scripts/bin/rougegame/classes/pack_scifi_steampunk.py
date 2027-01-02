"""Sci-Fi, Steampunk & Cyberpunk Expansion Pack (15 Classes):
5 Sci-Fi, 5 Steampunk, and 5 Cyberpunk classes.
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

# ======================== SCI-FI (+5) ========================

add_class(
    class_id="gravity_mage",
    name="Graviton Knight",
    pack="Sci-Fi",
    tagline="Crushes entire rooms in Gravity Wells & swings zero-G antimatter blades.",
    color=(145, 115, 255),
    base_hp=128, base_mp=86, base_atk=17, base_def=7, base_crit=0.16, base_spell_pwr=20,
    base_minion_cap=2, base_vision=10, attack_range=3,
    stat_weights={"spell_pwr": 3.2, "atk": 2.8, "defense": 2.4},
    passive_name="Event Horizon",
    passive_desc="7 base DEF, +2 MP/turn & attacks shred -2 DEF with gravity.",
    abilities=[
        make_aoe("gwell", "Gravity Well", 15, 3, "Radius-3 graviton crush stunning foes 2t & -5 DEF!", (155, 125, 255), mode="target_rad", radius=3, stat="spell_pwr", mult=2.0, flat=18, stun=2, shred_def=5),
        make_strike("gslam", "Antimatter Drop", 12, 2, "Range-6 massive true gravitational strike.", (175, 135, 255), rng_tiles=6, stat="spell_pwr", mult=2.5, flat=18, ignore_def=True),
        make_buff_or_heal("zerog", "Zero-G Barrier", 11, 5, "6t Shield + 5t Rage + blink away if surrounded!", (165, 145, 255), ai_tag="buff", shield=6, rage=5, heal_pct=0.25),
    ],
    on_turn=passive_regen(mp=2),
    on_hit=passive_on_hit(shred_def=2, color=(155, 125, 255)),
)

add_class(
    class_id="xenomorph_host",
    name="Xeno Broodmother",
    pack="Sci-Fi",
    tagline="Acid-blooded alien apex hatching Facehugger swarms & healing on kill.",
    color=(115, 245, 125),
    base_hp=124, base_mp=74, base_atk=19, base_def=5, base_crit=0.22, base_lifesteal=0.18, base_spell_pwr=14,
    base_minion_cap=5, base_minion_pwr=4, base_vision=11, attack_range=2,
    stat_weights={"atk": 3.4, "minion_cap": 28.0, "lifesteal": 130.0},
    passive_name="Molecular Acid",
    passive_desc="Acid hits shred -2 DEF; kills hatch a Xenomorph Runner!",
    abilities=[
        make_aoe("acidsp", "Acid Blood Spray", 12, 2, "Radius-3 corrosive spray shredding -6 DEF!", (125, 255, 115), mode="self_rad", radius=3, stat="atk", mult=1.85, flat=12, shred_def=6),
        make_summon("xhive", "Hatch Brood", 14, 5, "Hatch 3 fast Xenomorph Runners.", (105, 235, 135), minion_name="Xeno Runner", glyph="x", count=3, hp=38, atk=15, defense=3, ai_role="fast", scale_stat="atk"),
        make_strike("tailst", "Barbed Tail Impale", 11, 2, "Range-3 3.2x execute true tail skewer (45% drain).", (145, 255, 135), rng_tiles=3, stat="atk", mult=2.6, execute_mult=3.5, flat=12, ignore_def=True, lifesteal=0.45),
    ],
    on_hit=passive_on_hit(shred_def=2, color=(125, 255, 115)),
    on_kill=passive_on_kill(summon=("Xeno Runner", "x", (105, 235, 135), 34, 14, "fast"), summon_chance=0.65),
)

add_class(
    class_id="laser_commando",
    name="Plasma Commando",
    pack="Sci-Fi",
    tagline="Heavy plasma-repeater trooper calling Orbital Ion Beams & Shield Drones.",
    color=(85, 225, 255),
    base_hp=120, base_mp=76, base_atk=19, base_def=7, base_crit=0.22, base_spell_pwr=14,
    base_minion_cap=2, base_vision=11, attack_range=7,
    stat_weights={"atk": 3.5, "crit": 145.0, "defense": 2.2},
    passive_name="Overcharged Plasma",
    passive_desc="Range-7 plasma rifle; every hit splashes 35% plasma burn nearby.",
    abilities=[
        make_aoe("ionbm", "Ion Beam Sweep", 14, 3, "Hit up to 5 visible foes for true plasma dmg & -4 DEF.", (95, 235, 255), mode="visible", max_targets=5, stat="atk", mult=1.9, flat=16, ignore_def=True, shred_def=4),
        make_summon("sdrone", "Aegis Drone", 13, 6, "Deploy a healing Aegis Shield-Drone.", (115, 245, 255), minion_name="Aegis Drone", glyph="d", hp=62, atk=15, defense=6, attack_range=5, ai_role="healer", scale_stat="atk"),
        make_buff_or_heal("stimpk", "Combat Stimpack", 10, 4, "Heal 40% HP + 5t Rage + 4t Shield!", (135, 255, 195), ai_tag="heal", heal_pct=0.40, rage=5, shield=4),
    ],
    on_hit=passive_on_hit(splash_ratio=0.35, color=(95, 235, 255)),
)

add_class(
    class_id="holo_trickster",
    name="Holo-Illusionist",
    pack="Sci-Fi",
    tagline="Hard-light deceiver flooding arenas with Holograms & EMP Flashbangs.",
    color=(115, 255, 235),
    base_hp=98, base_mp=88, base_atk=15, base_def=4, base_crit=0.24, base_spell_pwr=19,
    base_minion_cap=4, base_vision=11, attack_range=6,
    stat_weights={"spell_pwr": 3.2, "crit": 145.0, "minion_cap": 24.0},
    passive_name="Hard-Light Optics",
    passive_desc="24% Crit, 4-hologram cap & +2 MP/turn.",
    abilities=[
        make_summon("holod", "Holo-Decoys", 13, 5, "Project 3 armed Holo-Decoys & enter 3t Stealth!", (115, 255, 235), minion_name="Holo-Clone", glyph="h", count=3, hp=34, atk=14, defense=3, attack_range=5, ai_role="ranged", ttl=18, grant_stealth=3),
        make_aoe("empfl", "EMP Flashbang", 13, 3, "Radius-3 EMP flash stunning foes 2t & -4 DEF.", (155, 255, 245), mode="target_rad", radius=3, stat="spell_pwr", mult=1.8, flat=16, stun=2, shred_def=4),
        make_buff_or_heal("hblink", "Holo-Swap", 9, 4, "Teleport across room + 4t Shield & 25% HP.", (135, 245, 255), ai_tag="blink", blink_range=(4, 9), shield=4, heal_pct=0.25),
    ],
    on_turn=passive_regen(mp=2),
)

add_class(
    class_id="orbital_medic",
    name="Combat Field-Medic",
    pack="Sci-Fi",
    tagline="Nanobot trauma surgeon deploying Medi-Drones & Biotic Neurotoxins.",
    color=(105, 255, 185),
    base_hp=118, base_mp=95, base_atk=14, base_def=6, base_crit=0.14, base_spell_pwr=20,
    base_minion_cap=3, base_vision=11, attack_range=6,
    stat_weights={"spell_pwr": 3.4, "max_hp": 1.6, "max_mp": 1.2},
    passive_name="Auto-Triage",
    passive_desc="Regenerates +4 HP & +2 MP every turn via subdermal nanites.",
    abilities=[
        make_aoe("btoxin", "Biotic Neurotoxin", 14, 3, "Radius-3 medical toxin (40% drain + 2t stun)!", (105, 255, 185), mode="target_rad", radius=3, stat="spell_pwr", mult=1.9, flat=16, lifesteal=0.40, stun=2),
        make_summon("mdrone", "Medi-Drone", 13, 5, "Deploy a ranged healing Medi-Drone.", (135, 255, 205), minion_name="Medi-Drone", glyph="M", hp=66, atk=15, defense=5, attack_range=5, ai_role="healer"),
        make_buff_or_heal("defib", "Full Triage", 14, 5, "Heal 65% HP, 5t Shield & heal all drones 80%!", (115, 255, 195), ai_tag="heal", heal_pct=0.65, shield=5, heal_minions_pct=0.8),
    ],
    on_turn=passive_regen(hp=4, mp=2),
)

# ======================== STEAMPUNK (+5) ========================

add_class(
    class_id="gear_necromancer",
    name="Clockwork Reanimator",
    pack="Steampunk",
    tagline="Rebuilds fallen foes into ticking Brass Skeletons & Gear Golems.",
    color=(195, 175, 115),
    base_hp=112, base_mp=86, base_atk=13, base_def=5, base_crit=0.12, base_spell_pwr=19,
    base_minion_cap=5, base_minion_pwr=4, base_vision=10, attack_range=4,
    stat_weights={"minion_cap": 28.0, "minion_pwr": 4.0, "spell_pwr": 2.8},
    passive_name="Spare Parts",
    passive_desc="Every kill assembles a ticking Clockwork Skeleton!",
    abilities=[
        make_summon("gearg", "Clockwork Colossus", 15, 6, "Assemble an armored Clockwork Colossus tank.", (215, 185, 115), minion_name="Gear Colossus", glyph="G", hp=130, atk=17, defense=9, ai_role="tank"),
        make_aoe("shrapg", "Spring-Loaded Shrapnel", 13, 3, "Radius-3 brass gear storm scaling with minions!", (225, 195, 125), mode="target_rad", radius=3, stat="minions", mult=1.4, flat=16, shred_def=3),
        make_buff_or_heal("oilup", "Lubricate Gears", 11, 5, "6t Surge + 4t Shield & repair all constructs 60%.", (235, 205, 135), ai_tag="buff", surge=6, shield=4, heal_minions_pct=0.6),
    ],
    on_kill=passive_on_kill(summon=("Brass Skeleton", "s", (205, 185, 115), 36, 13, "melee"), summon_chance=0.80),
)

add_class(
    class_id="alchemical_chef",
    name="Boiler Brewmaster",
    pack="Steampunk",
    tagline="Pressure-cooker alchemist hurling Scalding Stews & Buff Elixirs.",
    color=(245, 175, 85),
    base_hp=124, base_mp=80, base_atk=15, base_def=6, base_crit=0.14, base_spell_pwr=18,
    base_minion_cap=2, base_vision=10, attack_range=4,
    stat_weights={"spell_pwr": 3.0, "max_hp": 1.6, "atk": 2.4},
    passive_name="Secret Sauce",
    passive_desc="Simmering aromas regenerate +3 HP & +2 MP every turn.",
    abilities=[
        make_aoe("stewb", "Pressure-Cooker Stew", 14, 3, "Radius-3 boiling brew shredding -5 DEF & 1t stun!", (255, 165, 65), mode="target_rad", radius=3, stat="spell_pwr", mult=2.0, flat=18, stun=1, shred_def=5),
        make_buff_or_heal("feastb", "Five-Course Elixir", 12, 5, "Heal 55% HP, +25 MP, 5t Mutagen & 5t Shield!", (255, 215, 105), ai_tag="heal", heal_pct=0.55, mp_gain=25, mutagen=5, shield=5),
        make_summon("sousb", "Clockwork Sous-Chef", 13, 6, "Deploy an explosive Clockwork Sous-Chef bot.", (235, 185, 95), minion_name="Sous-Chef Bot", glyph="c", hp=56, atk=22, defense=4, ai_role="bomber"),
    ],
    on_turn=passive_regen(hp=3, mp=2),
)

add_class(
    class_id="harpoon_whaler",
    name="Sky-Whaler",
    pack="Steampunk",
    tagline="Cloud-ship monster hunter skewering Bosses with Steam Harpoons.",
    color=(165, 205, 225),
    base_hp=128, base_mp=68, base_atk=19, base_def=6, base_crit=0.22, base_spell_pwr=10,
    base_minion_cap=2, base_vision=11, attack_range=6,
    stat_weights={"atk": 3.6, "crit": 150.0, "max_hp": 1.5},
    passive_name="Leviathan Slayer",
    passive_desc="Deals +30% bonus true harpoon damage against Elites & Bosses!",
    abilities=[
        make_strike("whalh", "Steam Harpoon", 11, 2, "Range-8 3.6x execute true harpoon vs Bosses/Elites!", (175, 225, 245), rng_tiles=8, stat="atk", mult=2.6, execute_mult=3.6, flat=14, ignore_def=True, shred_def=4),
        make_aoe("netcn", "Chain-Net Cannon", 13, 4, "Radius-3 iron net stunning foes for 2t!", (185, 215, 235), mode="target_rad", radius=3, stat="atk", mult=1.6, flat=14, stun=2),
        make_summon("skiff", "Harpoon Turret", 13, 6, "Mount a range-6 Brass Harpoon Turret.", (215, 195, 135), minion_name="Harpoon Turret", glyph="T", hp=66, atk=17, defense=6, attack_range=6, ai_role="ranged", scale_stat="atk"),
    ],
    on_hit=passive_on_hit(bonus_true_ratio=0.30, boss_only=True, color=(175, 225, 245)),
)

add_class(
    class_id="steam_assassin",
    name="Soot Phantom",
    pack="Steampunk",
    tagline="Chimney-smoke killer vanishing in Steam Clouds for 3.5x backstabs.",
    color=(165, 175, 195),
    base_hp=98, base_mp=72, base_atk=19, base_def=4, base_crit=0.32, base_spell_pwr=10,
    base_minion_cap=2, base_vision=11, attack_range=2,
    stat_weights={"atk": 3.6, "crit": 180.0},
    passive_name="Smog Cloak",
    passive_desc="32% base Crit & +15% true damage on every dagger strike.",
    abilities=[
        make_strike("sootb", "Boiler-Knife Execute", 11, 2, "Range-4 3.6x execute true backstab!", (205, 215, 235), rng_tiles=4, stat="atk", mult=2.6, execute_mult=3.6, flat=12, ignore_def=True),
        make_buff_or_heal("smokv", "Coal-Smoke Veil", 10, 4, "4t Stealth + 5t Rage + heal 30% HP!", (175, 185, 205), ai_tag="buff", stealth=4, rage=5, heal_pct=0.30),
        make_aoe("ashbl", "Cinder Bomb", 12, 3, "Radius-3 blinding soot blast stunning foes 2t.", (215, 175, 125), mode="self_rad", radius=3, stat="atk", mult=1.6, flat=12, stun=2),
    ],
    on_hit=passive_on_hit(bonus_true_ratio=0.15, color=(205, 215, 235)),
)

add_class(
    class_id="automaton_king",
    name="Grand Automaton",
    pack="Steampunk",
    tagline="Sentient gilded clockwork titan with 12 DEF & self-repairing Chassis.",
    color=(245, 205, 95),
    base_hp=158, base_mp=70, base_atk=18, base_def=12, base_crit=0.10, base_spell_pwr=12,
    base_minion_cap=3, base_minion_pwr=4, base_vision=10, attack_range=2,
    stat_weights={"defense": 4.0, "max_hp": 1.8, "atk": 3.0},
    passive_name="Gilded Chassis",
    passive_desc="Massive 12 base DEF, 158 HP & +3 HP/turn self-repair.",
    abilities=[
        make_aoe("gearsl", "Turbine Crush", 13, 3, "Radius-3 DEF-scaling brass shockwave + 2t stun.", (255, 215, 105), mode="self_rad", radius=3, stat="defense", mult=2.6, flat=16, stun=2),
        make_summon("minia", "Clockwork Guard", 14, 5, "Deploy 2 miniature Clockwork Guards.", (235, 195, 95), minion_name="Mini-Automaton", glyph="a", count=2, hp=60, atk=14, defense=7, ai_role="melee"),
        make_buff_or_heal("selfr", "Emergency Rebuild", 13, 6, "Heal 55% HP & gain 7-turn Shield!", (255, 235, 125), ai_tag="heal", heal_pct=0.55, shield=7),
    ],
    on_turn=passive_regen(hp=3),
)

# ======================== CYBERPUNK (New Pack, 5) ========================

add_class(
    class_id="street_samurai",
    name="Chrome Ronin",
    pack="Cyberpunk",
    tagline="Sandevistan-wired cyber-assassin slicing rooms with Mantis Blades.",
    color=(255, 75, 165),
    base_hp=108, base_mp=72, base_atk=21, base_def=5, base_crit=0.32, base_lifesteal=0.12, base_spell_pwr=10,
    base_minion_cap=1, base_vision=11, attack_range=2,
    stat_weights={"atk": 3.8, "crit": 175.0},
    passive_name="Sandevistan Reflex",
    passive_desc="32% base Crit & +20% bonus true mono-wire damage!",
    abilities=[
        make_aoe("mants", "Mantis Blitz", 12, 2, "Radius-2 hyper-speed true slash + cuts cooldowns!", (255, 85, 175), mode="self_rad", radius=2, stat="atk", mult=2.3, flat=12, ignore_def=True),
        make_strike("sande", "Sandevistan Finisher", 12, 3, "Range-6 3.5x true cyber-blade strike; cuts cooldowns 1t!", (255, 115, 195), rng_tiles=6, stat="atk", mult=3.0, execute_mult=3.7, flat=14, ignore_def=True, reduce_cds=True),
        make_buff_or_heal("optic", "Optical Camo", 10, 5, "4t Stealth + 6t Rage + 30% HP!", (135, 245, 255), ai_tag="buff", stealth=4, rage=6, heal_pct=0.30),
    ],
    on_hit=passive_on_hit(bonus_true_ratio=0.20, color=(255, 85, 175)),
)

add_class(
    class_id="chrome_gorilla",
    name="Gorilla-Arms Brawler",
    pack="Cyberpunk",
    tagline="Full-borg chrome bruiser punching shockwaves & flexing Subdermal Armor.",
    color=(255, 155, 55),
    base_hp=156, base_mp=55, base_atk=21, base_def=10, base_crit=0.16, base_spell_pwr=6,
    base_minion_cap=1, base_vision=9, attack_range=1,
    stat_weights={"atk": 3.8, "max_hp": 1.9, "defense": 3.0},
    passive_name="Subdermal Titanium",
    passive_desc="156 HP, 10 DEF & every punch splashes 40% kinetic shock!",
    abilities=[
        make_aoe("quakp", "Quake Punch", 12, 3, "Radius-3 hydraulic ground-slam stunning foes 2t!", (255, 165, 55), mode="self_rad", radius=3, stat="atk", mult=2.1, flat=14, stun=2),
        make_strike("haymk", "Chrome Haymaker", 10, 2, "Range-2 3.3x true punch shredding -6 DEF!", (255, 185, 75), rng_tiles=2, stat="atk", mult=3.3, flat=12, ignore_def=True, shred_def=6),
        make_buff_or_heal("bersk", "Cyber-Berserk OS", 11, 5, "Heal 40% HP + 6t Rage + 6t Shield!", (255, 125, 65), ai_tag="buff", heal_pct=0.40, rage=6, shield=6),
    ],
    on_hit=passive_on_hit(splash_ratio=0.40, color=(255, 165, 55)),
)

add_class(
    class_id="drone_rigger",
    name="Swarm Rigger",
    pack="Cyberpunk",
    tagline="Jacked-in drone commander fielding Gun-Drones, Bombers & Repair Bots.",
    color=(75, 245, 215),
    base_hp=104, base_mp=90, base_atk=13, base_def=5, base_crit=0.14, base_spell_pwr=18,
    base_minion_cap=5, base_minion_pwr=5, base_vision=12, attack_range=5,
    stat_weights={"minion_cap": 30.0, "minion_pwr": 4.4, "spell_pwr": 2.4},
    passive_name="Neural Mesh",
    passive_desc="Starts with 2 Gun-Drones, 12-tile drone feed & 5-drone cap!",
    abilities=[
        make_summon("gundr", "Deploy Gun-Drones", 14, 5, "Launch 2 range-6 autonomous Gun-Drones.", (75, 245, 215), minion_name="Gun-Drone", glyph="d", count=2, hp=48, atk=15, defense=4, attack_range=6, ai_role="ranged"),
        make_summon("kamid", "Kamikaze Microbots", 13, 5, "Release 3 explosive Micro-Bomber drones.", (255, 125, 95), minion_name="Micro-Bomb", glyph="b", count=3, hp=24, atk=20, defense=2, ai_role="bomber", ttl=16),
        make_buff_or_heal("dmesh", "Overclock Mesh", 11, 5, "6t Surge + 4t Shield & repair all drones 65%!", (95, 255, 225), ai_tag="buff", surge=6, shield=4, heal_minions_pct=0.65),
    ],
    on_start=passive_start_minions("Gun-Drone", "d", (75, 245, 215), hp=44, atk=13, defense=3, attack_range=6, ai_role="ranged", count=2),
)

add_class(
    class_id="ice_breaker",
    name="Black-ICE Hacker",
    pack="Cyberpunk",
    tagline="Deep-net rogue uploading Synapse Burnouts & zeroing boss firewalls.",
    color=(255, 65, 115),
    base_hp=94, base_mp=100, base_atk=12, base_def=3, base_crit=0.20, base_spell_pwr=24,
    base_minion_cap=2, base_vision=12, attack_range=7,
    stat_weights={"spell_pwr": 3.8, "max_mp": 1.3, "crit": 135.0},
    passive_name="Zero-Day Exploit",
    passive_desc="12-tile ping vision, +3 MP/turn & kills restore +6 MP!",
    abilities=[
        make_aoe("blkice", "Black-ICE Meltdown", 16, 4, "Zero DEF & 2t stun on EVERY visible enemy + true dmg!", (255, 65, 125), mode="visible", stat="spell_pwr", mult=2.0, flat=18, ignore_def=True, stun=2, zero_def=True),
        make_strike("synbrn", "Synapse Burnout", 12, 2, "Range-9 massive 3.4x execute true quickhack!", (255, 95, 155), rng_tiles=9, stat="spell_pwr", mult=2.4, execute_mult=3.4, flat=16, ignore_def=True),
        make_summon("daemon", "Rogue Daemon", 14, 6, "Compile a range-6 Rogue AI Daemon.", (225, 85, 255), minion_name="Rogue Daemon", glyph="D", hp=58, atk=18, defense=4, attack_range=6, ai_role="ranged"),
    ],
    on_turn=passive_regen(mp=3),
    on_kill=passive_on_kill(mp=6),
)

add_class(
    class_id="ripperdoc",
    name="Mad Ripperdoc",
    pack="Cyberpunk",
    tagline="Back-alley cyber-surgeon harvesting chrome organs & injecting Combat Stims.",
    color=(115, 255, 145),
    base_hp=118, base_mp=78, base_atk=17, base_def=6, base_crit=0.20, base_lifesteal=0.20, base_spell_pwr=15,
    base_minion_cap=2, base_vision=10, attack_range=2,
    stat_weights={"lifesteal": 140.0, "atk": 3.0, "max_hp": 1.6},
    passive_name="Organ Harvest",
    passive_desc="20% Lifesteal & every kill harvests +10 HP & +20 Gold!",
    abilities=[
        make_strike("bonesw", "Laser Bonesaw", 10, 2, "Range-2 2.9x true surgical slice (55% lifesteal & -4 DEF)!", (125, 255, 155), rng_tiles=2, stat="atk", mult=2.9, flat=12, ignore_def=True, lifesteal=0.55, shred_def=4),
        make_buff_or_heal("chromi", "Illegal Chrome Upgrade", 12, 5, "Heal 55% HP + 6t Mutagen + 5t Shield!", (145, 255, 195), ai_tag="heal", heal_pct=0.55, mutagen=6, shield=5),
        make_summon("cybpat", "Cyber-Psycho Patient", 14, 6, "Unleash a heavily chromed Cyber-Psycho tank!", (255, 135, 125), minion_name="Cyber-Psycho", glyph="P", hp=120, atk=19, defense=7, ai_role="tank", scale_stat="atk"),
    ],
    on_kill=passive_on_kill(hp=10, gold=20),
)
