"""Meme & Internet Chaos Expansion Pack (15 Classes):
Untitled Goose, Swamp Wizard, Middle Manager, Gym Influencer, Angry DM, Pizza Hero,
Knife Roomba, NFT Rug-Puller, Battle Grandma, 4AM Programmer, Polyglot Owl, Mall Ninja,
Chill Capybara, Dungeon Attorney, 2AM Taco Chef.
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

add_class(
    class_id="goose_menace",
    name="Untitled Goose",
    pack="Meme",
    tagline="Peace was never an option. HONKs stun rooms & steals everything.",
    color=(255, 255, 245),
    base_hp=112, base_mp=75, base_atk=18, base_def=5, base_crit=0.28, base_spell_pwr=14,
    base_minion_cap=4, base_vision=11, attack_range=1,
    stat_weights={"atk": 3.4, "crit": 165.0},
    passive_name="Pure Menace",
    passive_desc="28% Crit & steals +25 Gold on every kill (HONK!).",
    abilities=[
        make_aoe("honk", "DEVASTATING HONK", 11, 3, "HONK at EVERY visible enemy for 2t stun & -4 DEF!", (255, 245, 135), mode="visible", stat="atk", mult=1.5, flat=14, stun=2, shred_def=4),
        make_strike("stealk", "Steal Keys & Peck", 9, 2, "Range-3 3.0x true beak-strike (+30g stolen!).", (255, 215, 95), rng_tiles=3, stat="atk", mult=3.0, flat=10, ignore_def=True, gold_bonus=30),
        make_summon("gflock", "Summon Flock", 13, 5, "Summon 3 chaotic fast Chaos Geese!", (245, 245, 235), minion_name="Chaos Goose", glyph="g", count=3, hp=34, atk=14, defense=2, ai_role="fast", scale_stat="atk"),
    ],
    on_kill=passive_on_kill(gold=25),
)

add_class(
    class_id="florida_wizard",
    name="Swamp Wizard",
    pack="Meme",
    tagline="Bayou sorcerer casting Hurricane Gatornadoes & Moonshine Fireballs.",
    color=(135, 235, 115),
    base_hp=106, base_mp=90, base_atk=13, base_def=4, base_crit=0.18, base_spell_pwr=21,
    base_minion_cap=3, base_vision=10, attack_range=6,
    stat_weights={"spell_pwr": 3.5, "minion_pwr": 2.8},
    passive_name="Bayou Mysticism",
    passive_desc="Starts with a Swamp Gator & +2 MP/turn.",
    abilities=[
        make_aoe("gatorn", "Gatornado", 15, 3, "Radius-3 swirling alligator hurricane + 2t stun!", (115, 245, 135), mode="target_rad", radius=3, stat="spell_pwr", mult=2.1, flat=18, stun=2),
        make_summon("sgat", "Arcane Alligator", 13, 5, "Summon an armored Arcane Alligator tank.", (95, 225, 115), minion_name="Arcane Gator", glyph="G", hp=110, atk=16, defense=7, ai_role="tank"),
        make_buff_or_heal("mshine", "Bayou Moonshine", 10, 5, "Heal 45% HP, +25 MP & 5t Rage!", (255, 215, 95), ai_tag="heal", heal_pct=0.45, mp_gain=25, rage=5),
    ],
    on_start=passive_start_minions("Swamp Gator", "g", (95, 225, 115), hp=75, atk=13, defense=5, ai_role="tank"),
    on_turn=passive_regen(mp=2),
)

add_class(
    class_id="middle_manager",
    name="Middle Manager",
    pack="Meme",
    tagline="Locks bosses in 3-turn Mandatory Meetings & delegates combat to Staff.",
    color=(175, 195, 225),
    base_hp=110, base_mp=85, base_atk=13, base_def=5, base_crit=0.14, base_spell_pwr=18,
    base_minion_cap=5, base_minion_pwr=4, base_vision=10, attack_range=5,
    stat_weights={"minion_cap": 28.0, "spell_pwr": 3.0},
    passive_name="Circle Back",
    passive_desc="Every kill bills +20 Gold & +4 MP in synergy overhead.",
    abilities=[
        make_aoe("meetng", "Mandatory All-Hands", 15, 4, "Bore EVERY visible enemy into a 3-turn stun!", (185, 205, 235), mode="visible", stat="spell_pwr", mult=1.6, flat=14, stun=3),
        make_summon("staffm", "Delegate to Team", 14, 5, "Summon 3 overworked Office Drones.", (165, 185, 215), minion_name="Office Drone", glyph="o", count=3, hp=44, atk=13, defense=3, ai_role="melee"),
        make_buff_or_heal("pizza", "Pizza Party Morale", 11, 5, "6t Surge + heal all employees 70% & +30% HP!", (255, 195, 95), ai_tag="buff", heal_pct=0.30, surge=6, heal_minions_pct=0.7),
    ],
    on_kill=passive_on_kill(mp=4, gold=20),
)

add_class(
    class_id="gym_influencer",
    name="Gym Influencer",
    pack="Meme",
    tagline="Film-crew lifter blinding bosses with Ring Lights & Dry-Scoop Rage.",
    color=(255, 145, 105),
    base_hp=144, base_mp=62, base_atk=20, base_def=7, base_crit=0.20, base_spell_pwr=8,
    base_minion_cap=2, base_vision=11, attack_range=1,
    stat_weights={"atk": 3.6, "max_hp": 1.8, "crit": 135.0},
    passive_name="Never Skip Leg Day",
    passive_desc="144 HP, 20 ATK & +8 HP protein gains on every kill.",
    abilities=[
        make_aoe("rlight", "Ring-Light Tripod", 11, 3, "Radius-3 blinding flash stunning foes 2t!", (255, 245, 185), mode="self_rad", radius=3, stat="atk", mult=1.8, flat=12, stun=2),
        make_buff_or_heal("dscoop", "Dry-Scoop Preworkout", 10, 5, "Heal 40% HP + 6t Rage + 6t Mutagen!", (255, 115, 95), ai_tag="buff", heal_pct=0.40, rage=6, mutagen=6),
        make_summon("camcr", "Camera Spotter", 13, 6, "Summon a loyal Camera Spotter tank.", (245, 185, 115), minion_name="Spotter Bro", glyph="S", hp=112, atk=16, defense=7, ai_role="tank", scale_stat="atk"),
    ],
    on_kill=passive_on_kill(hp=8),
)

add_class(
    class_id="tabletop_dm",
    name="Angry Dungeon Master",
    pack="Meme",
    tagline="Drops 'Rocks Fall Everyone Dies' & spawns random Monster Manual foes.",
    color=(205, 135, 255),
    base_hp=114, base_mp=95, base_atk=14, base_def=6, base_crit=0.20, base_spell_pwr=22,
    base_minion_cap=3, base_vision=12, attack_range=6,
    stat_weights={"spell_pwr": 3.6, "crit": 140.0},
    passive_name="Behind the DM Screen",
    passive_desc="12-tile omniscient sight & +3 MP/turn.",
    abilities=[
        make_aoe("rocksf", "Rocks Fall!", 16, 4, "Radius-4 ceiling collapse dealing massive true dmg & 2t stun!", (215, 165, 125), mode="target_rad", radius=4, stat="spell_pwr", mult=2.2, flat=22, ignore_def=True, stun=2),
        make_summon("randm", "Roll Random Encounter", 14, 5, "Summon a chunky Owlbear tank from the Monster Manual!", (205, 145, 255), minion_name="Feral Owlbear", glyph="O", hp=125, atk=18, defense=8, ai_role="tank"),
        make_buff_or_heal("fudge", "Fudge the Dice", 11, 5, "Heal 50% HP + 5t Shield + 5t Rage!", (255, 225, 105), ai_tag="heal", heal_pct=0.50, shield=5, rage=5),
    ],
    on_turn=passive_regen(mp=3),
)

add_class(
    class_id="pizza_delivery",
    name="30-Min Pizza Hero",
    pack="Meme",
    tagline="Drives a scooter through dungeons delivering Hot Boxes & Tip boosts.",
    color=(255, 165, 65),
    base_hp=116, base_mp=74, base_atk=18, base_def=5, base_crit=0.22, base_spell_pwr=12,
    base_minion_cap=2, base_vision=11, attack_range=3,
    stat_weights={"atk": 3.4, "crit": 145.0},
    passive_name="Keep the Change",
    passive_desc="Every kill tips +25 Gold & +6 HP!",
    abilities=[
        make_strike("hotbx", "Scalding Pizza Box", 10, 2, "Range-5 2.9x molten-cheese strike (-5 DEF)!", (255, 175, 65), rng_tiles=5, stat="atk", mult=2.9, flat=12, shred_def=5),
        make_buff_or_heal("scoot", "Scooter Drift", 9, 3, "Drift-blink away, stun nearby foes + 4t Shield!", (255, 125, 75), ai_tag="blink", blink_range=(4, 8), landing_dmg=16, landing_stun=2, shield=4),
        make_buff_or_heal("slice", "Emergency Slice", 10, 4, "Eat a hot slice: heal 50% HP + 5t Rage!", (255, 215, 85), ai_tag="heal", heal_pct=0.50, rage=5),
    ],
    on_kill=passive_on_kill(hp=6, gold=25),
)

add_class(
    class_id="possessed_roomba",
    name="Knife Roomba",
    pack="Meme",
    tagline="A duct-taped kitchen knife on a vacuum cleaner. Unstoppable ankle-shredder.",
    color=(165, 225, 245),
    base_hp=114, base_mp=65, base_atk=19, base_def=9, base_crit=0.26, base_lifesteal=0.14, base_spell_pwr=8,
    base_minion_cap=3, base_vision=10, attack_range=1,
    stat_weights={"atk": 3.5, "defense": 3.0, "crit": 160.0},
    passive_name="BUMP & SPIN",
    passive_desc="9 armored plastic DEF, 26% Crit & attacks splash 40% ankle-slices!",
    abilities=[
        make_aoe("turbv", "Turbo Spin Cycle", 11, 2, "Radius-2 chaotic knife-spin dealing true dmg!", (175, 235, 255), mode="self_rad", radius=2, stat="atk", mult=2.2, flat=12, ignore_def=True),
        make_summon("mroom", "Mini-Roomba Fleet", 13, 5, "Deploy 3 fast Mini Knife-Roombas!", (145, 215, 235), minion_name="Mini-Roomba", glyph="o", count=3, hp=34, atk=14, defense=5, ai_role="fast", scale_stat="atk"),
        make_buff_or_heal("dock", "Return to Dock", 11, 5, "Heal 50% HP, +25 MP & 5t Shield!", (115, 255, 175), ai_tag="heal", heal_pct=0.50, mp_gain=25, shield=5),
    ],
    on_hit=passive_on_hit(splash_ratio=0.40, color=(175, 235, 255)),
)

add_class(
    class_id="crypto_bro",
    name="NFT Rug-Puller",
    pack="Meme",
    tagline="Pumps gold-scaling Rug Pulls & escapes with liquidity on every turn.",
    color=(255, 215, 75),
    base_hp=100, base_mp=80, base_atk=15, base_def=4, base_crit=0.22, base_spell_pwr=16,
    base_minion_cap=3, base_vision=10, attack_range=5,
    stat_weights={"atk": 3.0, "crit": 140.0, "spell_pwr": 2.4},
    passive_name="To The Moon",
    passive_desc="Kills pump +30 Gold into your wallet!",
    abilities=[
        make_strike("rugp", "Execute Rug Pull", 12, 2, "Gold-scaling true dmg nuke (+40g liquidity drained!).", (255, 225, 75), rng_tiles=8, stat="gold", mult=1.45, flat=18, ignore_def=True, gold_bonus=40),
        make_summon("shill", "Discord Shill Bots", 13, 5, "Summon 3 explosive Hype-Bot bombers.", (155, 225, 255), minion_name="Shill Bot", glyph="b", count=3, hp=26, atk=18, defense=1, ai_role="bomber", ttl=16),
        make_buff_or_heal("exitl", "Exit Liquidity", 10, 5, "Blink away + 40% HP + 4t Shield + +60g!", (255, 235, 115), ai_tag="blink", blink_range=(4, 9), heal_pct=0.40, shield=4, gold_gain=60),
    ],
    on_kill=passive_on_kill(gold=30),
)

add_class(
    class_id="grandma_baker",
    name="Battle Grandma",
    pack="Meme",
    tagline="Cast-iron skillet warrior baking 60%-HP Cookies & knitting armor.",
    color=(255, 185, 205),
    base_hp=136, base_mp=75, base_atk=18, base_def=8, base_crit=0.18, base_spell_pwr=14,
    base_minion_cap=2, base_vision=10, attack_range=1,
    stat_weights={"max_hp": 1.8, "defense": 3.0, "atk": 3.2},
    passive_name="Have You Eaten?",
    passive_desc="Regenerates +4 HP/turn & carries a lethal cast-iron skillet.",
    abilities=[
        make_strike("skilt", "Cast-Iron Skillet", 10, 2, "Range-2 3.0x BONK stunning target 2t & -4 DEF!", (235, 225, 215), rng_tiles=2, stat="atk", mult=3.0, flat=12, stun=2, shred_def=4),
        make_buff_or_heal("cooki", "Fresh Cookie Tray", 11, 4, "Heal 60% HP, 5t Shield & heal minions 80%!", (255, 205, 145), ai_tag="heal", heal_pct=0.60, shield=5, heal_minions_pct=0.8),
        make_summon("kittg", "Chonky Housecat", 13, 6, "Call an aggressively chonky Housecat tank!", (255, 195, 155), minion_name="Chonky Cat", glyph="C", hp=120, atk=16, defense=8, ai_role="tank", scale_stat="atk"),
    ],
    on_turn=passive_regen(hp=4),
)

add_class(
    class_id="sleep_deprived",
    name="4AM Programmer",
    pack="Meme",
    tagline="Pushes straight to prod at 4AM with StackOverflow Copy-Pastes & Tech Debt.",
    color=(115, 235, 175),
    base_hp=96, base_mp=100, base_atk=14, base_def=3, base_crit=0.22, base_spell_pwr=23,
    base_minion_cap=3, base_vision=11, attack_range=6,
    stat_weights={"spell_pwr": 3.6, "max_mp": 1.3, "crit": 135.0},
    passive_name="Works On My Machine",
    passive_desc="+3 MP/turn fueled by lukewarm Monster Energy.",
    abilities=[
        make_aoe("prod", "Force-Push to Prod", 15, 3, "Every visible foe crashes (true dmg + 2t stun)!", (255, 95, 115), mode="visible", stat="spell_pwr", mult=1.9, flat=18, ignore_def=True, stun=2),
        make_summon("spagh", "Spaghetti Code", 13, 5, "Spawn 2 chaotic ranged Spaghetti Scripts.", (135, 245, 185), minion_name="Spaghetti Bot", glyph="s", count=2, hp=48, atk=16, defense=3, attack_range=5, ai_role="ranged"),
        make_buff_or_heal("gitrv", "git reset --hard", 12, 6, "Revert wounds: Heal 55% HP + 4t Shield + +25 MP!", (115, 245, 215), ai_tag="heal", heal_pct=0.55, shield=4, mp_gain=25),
    ],
    on_turn=passive_regen(mp=3),
)

add_class(
    class_id="duolingo_owl",
    name="Polyglot Owl",
    pack="Meme",
    tagline="You missed your Spanish lesson. Relentless 13-tile stalker.",
    color=(105, 245, 85),
    base_hp=118, base_mp=76, base_atk=20, base_def=5, base_crit=0.28, base_lifesteal=0.16, base_spell_pwr=14,
    base_minion_cap=2, base_vision=13, attack_range=4,
    stat_weights={"atk": 3.6, "crit": 165.0, "vision": 3.0},
    passive_name="Streak Freeze",
    passive_desc="13-tile omniscient reminder vision & 28% Crit!",
    abilities=[
        make_strike("strkl", "Broken Streak Execution", 11, 2, "Range-7 3.6x execute true strike ('Spanish or Vanish')!", (115, 255, 95), rng_tiles=7, stat="atk", mult=2.7, execute_mult=3.6, flat=14, ignore_def=True),
        make_aoe("notif", "Push Notification Spam", 13, 3, "Every visible foe stunned 2t & -4 DEF by notifications!", (145, 255, 115), mode="visible", stat="atk", mult=1.55, flat=14, stun=2, shred_def=4),
        make_buff_or_heal("sfrz", "Streak Freeze Shield", 10, 5, "6t Shield + 5t Rage + heal 35% HP!", (115, 235, 255), ai_tag="buff", heal_pct=0.35, shield=6, rage=5),
    ],
)

add_class(
    class_id="mall_ninja",
    name="Mall Ninja",
    pack="Meme",
    tagline="Studied the $29.99 rainbow-anodized katana while you were partying.",
    color=(235, 105, 255),
    base_hp=104, base_mp=70, base_atk=19, base_def=4, base_crit=0.30, base_spell_pwr=10,
    base_minion_cap=2, base_vision=10, attack_range=3,
    stat_weights={"atk": 3.6, "crit": 175.0},
    passive_name="While You Partied",
    passive_desc="30% Crit with rainbow anodized steel (+15% true dmg).",
    abilities=[
        make_strike("tpbeh", "Nothing Personnel Kid", 11, 2, "Range-6 3.3x true katana strike!", (245, 115, 255), rng_tiles=6, stat="atk", mult=3.3, flat=12, ignore_def=True),
        make_aoe("nunch", "Chaotic Nunchucks", 11, 2, "Radius-2 reckless spinning strikes + 1t stun!", (255, 145, 225), mode="self_rad", radius=2, stat="atk", mult=2.0, flat=12, stun=1),
        make_buff_or_heal("smokb", "Plastic Smoke Pellet", 9, 4, "Blink away + 4t Stealth & 4t Rage!", (195, 145, 235), ai_tag="blink", blink_range=(3, 7), stealth=4, rage=4),
    ],
    on_hit=passive_on_hit(bonus_true_ratio=0.15, color=(245, 115, 255)),
)

add_class(
    class_id="capybara_monk",
    name="Chill Capybara",
    pack="Meme",
    tagline="Unbothered. Moisturized. In its lane. Pacifies rooms & heals all friends.",
    color=(215, 175, 125),
    base_hp=146, base_mp=85, base_atk=14, base_def=9, base_crit=0.10, base_spell_pwr=18,
    base_minion_cap=4, base_minion_pwr=4, base_vision=10, attack_range=3,
    stat_weights={"max_hp": 1.8, "defense": 3.2, "minion_cap": 24.0},
    passive_name="OK I Pull Up",
    passive_desc="146 HP, 9 DEF & radiates +4 HP/turn Zen relaxation!",
    abilities=[
        make_aoe("vibes", "Immaculate Vibes", 13, 3, "Every visible foe chills out (2t stun + 20% self heal)!", (245, 215, 145), mode="visible", stat="spell_pwr", mult=1.6, flat=14, stun=2, self_heal_pct=0.20),
        make_summon("cfrnd", "Random Woodland Friends", 13, 5, "Befriend 2 helpful healing Birds & Turtles!", (185, 235, 155), minion_name="Chill Friend", glyph="c", count=2, hp=64, atk=14, defense=5, attack_range=4, ai_role="healer"),
        make_buff_or_heal("yuzu", "Yuzu Hot Spring", 12, 5, "Heal 60% HP, 6t Shield & heal all friends 70%!", (255, 225, 115), ai_tag="heal", heal_pct=0.60, shield=6, heal_minions_pct=0.7),
    ],
    on_turn=passive_regen(hp=4),
)

add_class(
    class_id="lawyer_demon",
    name="Dungeon Attorney",
    pack="Meme",
    tagline="Slaps bosses with Cease & Desist stuns & sues for punitive damages.",
    color=(205, 215, 235),
    base_hp=108, base_mp=88, base_atk=14, base_def=5, base_crit=0.16, base_spell_pwr=20,
    base_minion_cap=3, base_vision=11, attack_range=6,
    stat_weights={"spell_pwr": 3.4, "max_mp": 1.2},
    passive_name="Billable Hours",
    passive_desc="Every kill bills +25 Gold & +4 MP!",
    abilities=[
        make_strike("cease", "Cease & Desist", 12, 2, "Range-9 true legal injunction + 3t stun & -5 DEF!", (225, 235, 255), rng_tiles=9, stat="spell_pwr", mult=2.4, flat=16, ignore_def=True, stun=3, shred_def=5),
        make_aoe("classa", "Class-Action Lawsuit", 15, 4, "Sue EVERY visible enemy for true punitive dmg!", (255, 225, 115), mode="visible", stat="spell_pwr", mult=1.9, flat=18, ignore_def=True),
        make_summon("paral", "Paralegal Squad", 13, 5, "Summon 2 ranged Paralegal litigators.", (185, 205, 235), minion_name="Paralegal", glyph="l", count=2, hp=50, atk=15, defense=4, attack_range=5, ai_role="ranged"),
    ],
    on_kill=passive_on_kill(mp=4, gold=25),
)

add_class(
    class_id="taco_alchemist",
    name="2AM Taco Chef",
    pack="Meme",
    tagline="Wields Ghost-Pepper Salsa Bombs & heals with Legendary Street Tacos.",
    color=(255, 125, 55),
    base_hp=118, base_mp=80, base_atk=16, base_def=5, base_crit=0.18, base_spell_pwr=19,
    base_minion_cap=2, base_vision=10, attack_range=5,
    stat_weights={"spell_pwr": 3.2, "atk": 2.6},
    passive_name="Extra Diablo Sauce",
    passive_desc="Spicy attacks splash 40% fire burn & +2 MP/turn.",
    abilities=[
        make_aoe("diabl", "Diablo Salsa Bomb", 14, 3, "Radius-3 fiery salsa explosion shredding -5 DEF!", (255, 95, 45), mode="target_rad", radius=3, stat="spell_pwr", mult=2.1, flat=18, shred_def=5),
        make_buff_or_heal("staco", "3AM Street Tacos", 11, 4, "Heal 55% HP, +20 MP & 5t Fire-Belly Rage!", (255, 205, 85), ai_tag="heal", heal_pct=0.55, mp_gain=20, rage=5),
        make_summon("chilib", "Sentient Jalapeno", 12, 5, "Spawn 2 explosive Jalapeno Pepper bombers!", (115, 235, 95), minion_name="Hot Jalapeno", glyph="j", count=2, hp=34, atk=21, defense=2, ai_role="bomber"),
    ],
    on_turn=passive_regen(mp=2),
    on_hit=passive_on_hit(splash_ratio=0.40, color=(255, 95, 45)),
)
