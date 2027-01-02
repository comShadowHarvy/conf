"""Elemental & Mythic Class Pack (6 Classes): Pyromancer, Cryomancer, Stormcaller, Dragon Knight, Valkyrie, Samurai."""

from __future__ import annotations

from ..models import AbilitySpec, Actor, ClassSpec, GameState
from . import (
    deal_ability_damage,
    enemies_in_radius,
    heal_actor,
    nearest_visible_enemy,
    register_class,
    spawn_minion,
    teleport_actor_random,
    visible_enemies,
)

# --- 1. Inferno Pyromancer ---------------------------------------------------

def _meteor_shower(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 9)
    if tgt is None:
        return False
    dmg = 28 + int(gs.total_stats()["spell_pwr"] * 2.4)
    hits = enemies_in_radius(gs, tgt.pos, 3)
    for e in hits:
        deal_ability_damage(gs, e, dmg, color=(255, 110, 35), glyph="#")
    gs.add_log(f"METEOR SHOWER incinerates {len(hits)} foe(s) for {dmg} inferno dmg!", (255, 115, 40))
    return True


def _flame_elemental(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Flame Elemental", "F", (255, 130, 45),
        hp=46 + st["spell_pwr"], atk=18 + st["spell_pwr"] // 2, defense=3, ai_role="bomber",
    )
    if m is None:
        return False
    gs.add_log("Conjured an unstable Living Flame Elemental!", (255, 130, 45))
    return True


def _cauterize(gs: GameState, _actor: Actor) -> bool:
    healed = heal_actor(gs, gs.player, int(gs.player.max_hp * 0.40), (255, 165, 65))
    gs.player.buffs["rage"] = 5
    gs.add_log(f"Cauterize! Healed +{healed} HP & ignited 5-turn Flame Rage!", (255, 165, 65))
    return True


register_class(ClassSpec(
    class_id="pyromancer",
    name="Pyromancer",
    pack="Elemental",
    tagline="Drops radius-3 Meteor Showers & explosive Living Flame Elementals.",
    color=(255, 120, 45),
    base_hp=94, base_mp=95, base_atk=12, base_def=3, base_crit=0.18, base_spell_pwr=23,
    base_minion_cap=3, base_vision=11, attack_range=6,
    stat_weights={"spell_pwr": 3.5, "crit": 120.0},
    passive_name="Living Torch",
    passive_desc="Blazing 11-tile firelight aura, +2 MP/turn & massive spell scaling.",
    abilities=[
        AbilitySpec("meteor", "Meteor Shower", 18, 3, "Colossal radius-3 inferno blast at nearest foe.", "aoe", _meteor_shower),
        AbilitySpec("felem", "Flame Elemental", 14, 5, "Summon a high-ATK explosive Flame Elemental.", "summon", _flame_elemental),
        AbilitySpec("caut", "Cauterize", 12, 5, "Heal 40% Max HP + 5-turn Rage buff.", "heal", _cauterize),
    ],
    on_turn=lambda gs: setattr(gs.player, "mp", min(gs.player.max_mp, gs.player.mp + 2)),
))

# --- 2. Frost Sovereign (Cryomancer) -----------------------------------------

def _blizzard(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 10)
    if not foes:
        return False
    dmg = 20 + int(gs.total_stats()["spell_pwr"] * 1.8)
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(125, 225, 255), glyph="*")
        e.buffs["stun"] = max(e.buffs.get("stun", 0), 2)
    gs.add_log(f"BLIZZARD freezes EVERY visible enemy ({len(foes)}) for 2 turns!", (125, 225, 255))
    return True


def _ice_golem(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Glacier Golem", "G", (145, 235, 255),
        hp=105 + st["spell_pwr"] * 2, atk=14 + st["spell_pwr"] // 2, defense=9, ai_role="tank",
    )
    if m is None:
        return False
    gs.add_log("Sculpted a 105+ HP Glacier Golem tank out of permafrost!", (145, 235, 255))
    return True


def _glacial_spike(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 9)
    if tgt is None:
        return False
    dmg = 28 + int(gs.total_stats()["spell_pwr"] * 2.5)
    deal_ability_damage(gs, tgt, dmg, color=(165, 245, 255), glyph="!", ignore_def=True)
    gs.add_log(f"Glacial Spike impales {tgt.name} for {dmg} true frost dmg!", (165, 245, 255))
    return True


register_class(ClassSpec(
    class_id="cryomancer",
    name="Frost Sovereign",
    pack="Elemental",
    tagline="Room-wide freezing Blizzards, Glacier Golems & Glacial Spikes.",
    color=(135, 230, 255),
    base_hp=104, base_mp=95, base_atk=11, base_def=6, base_crit=0.14, base_spell_pwr=21,
    base_minion_cap=2, base_vision=10, attack_range=6,
    stat_weights={"spell_pwr": 3.3, "defense": 2.4},
    passive_name="Permafrost Armor",
    passive_desc="High base mage armor (6 DEF) + +2 MP/turn.",
    abilities=[
        AbilitySpec("blizz", "Blizzard", 16, 4, "Damage & freeze EVERY visible enemy for 2 turns!", "aoe", _blizzard),
        AbilitySpec("igolem", "Glacier Golem", 16, 6, "Summon a high-armor Glacier Golem tank.", "summon", _ice_golem),
        AbilitySpec("gspike", "Glacial Spike", 12, 2, "Range-9 piercing true-damage ice lance.", "damage", _glacial_spike),
    ],
    on_turn=lambda gs: setattr(gs.player, "mp", min(gs.player.max_mp, gs.player.mp + 2)),
))

# --- 3. Stormcaller ----------------------------------------------------------

def _chain_lightning(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 10)
    if not foes:
        return False
    dmg = 22 + int(gs.total_stats()["spell_pwr"] * 2.0)
    for e in foes[:5]:
        deal_ability_damage(gs, e, dmg, color=(155, 235, 255), glyph="!", ignore_def=True)
    gs.add_log(f"CHAIN LIGHTNING arcs through {min(5, len(foes))} foe(s) for {dmg} true dmg!", (155, 235, 255))
    return True


def _thunderhawk(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Thunderhawk", "h", (165, 240, 255),
        hp=44 + st["spell_pwr"], atk=16 + st["spell_pwr"] // 2, defense=3, attack_range=6, ai_role="ranged",
    )
    if m is None:
        return False
    gs.add_log("Summoned a crackling Thunderhawk storm spirit!", (165, 240, 255))
    return True


def _tempest_step(gs: GameState, _actor: Actor) -> bool:
    if teleport_actor_random(gs, gs.player, 3, 7):
        foes = enemies_in_radius(gs, gs.player.pos, 2)
        dmg = 18 + gs.total_stats()["spell_pwr"]
        for e in foes:
            deal_ability_damage(gs, e, dmg, color=(175, 245, 255), glyph="*")
        gs.player.buffs["shield"] = 3
        gs.add_log(f"Tempest Step blinks in a thunderclap (+Shield, hit {len(foes)} foe(s))!", (175, 245, 255))
        return True
    return False


register_class(ClassSpec(
    class_id="stormcaller",
    name="Stormcaller",
    pack="Elemental",
    tagline="Arcs Chain Lightning across 5 foes & commands Thunderhawks.",
    color=(145, 235, 255),
    base_hp=100, base_mp=95, base_atk=12, base_def=4, base_crit=0.20, base_spell_pwr=21,
    base_minion_cap=3, base_vision=11, attack_range=6,
    stat_weights={"spell_pwr": 3.3, "crit": 125.0},
    passive_name="Static Charge",
    passive_desc="20% Crit chance, +3 MP/turn & range-6 lightning bolts.",
    abilities=[
        AbilitySpec("chainl", "Chain Lightning", 14, 2, "True-dmg lightning jumping across up to 5 foes!", "aoe", _chain_lightning),
        AbilitySpec("thawk", "Thunderhawk", 14, 5, "Summon a range-6 Thunderhawk spirit.", "summon", _thunderhawk),
        AbilitySpec("tstep", "Tempest Step", 10, 4, "Lightning blink + shockwave + 3t Shield.", "blink", _tempest_step),
    ],
    on_turn=lambda gs: setattr(gs.player, "mp", min(gs.player.max_mp, gs.player.mp + 3)),
))

# --- 4. Dragon Knight --------------------------------------------------------

def _dragon_breath(gs: GameState, _actor: Actor) -> bool:
    foes = enemies_in_radius(gs, gs.player.pos, 3)
    if not foes:
        foes = visible_enemies(gs, 5)[:4]
    if not foes:
        return False
    st = gs.total_stats()
    dmg = int(st["atk"] * 1.5 + st["spell_pwr"] * 1.8)
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(255, 115, 55), glyph="#")
    gs.add_log(f"DRAGON BREATH roasts {len(foes)} foe(s) for {dmg} draconic fire!", (255, 115, 55))
    return True


def _dragon_scales(gs: GameState, _actor: Actor) -> bool:
    gs.player.buffs["shield"] = 6
    gs.player.buffs["rage"] = 5
    healed = heal_actor(gs, gs.player, int(gs.player.max_hp * 0.30), (255, 155, 75))
    gs.add_log(f"Dragon Scales! +6t Heavy Shield, +5t Rage & +{healed} HP!", (255, 155, 75))
    return True


def _whelp_drake(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Flame Drake", "D", (255, 110, 65),
        hp=74 + st["atk"], atk=17 + st["spell_pwr"] // 2, defense=7, attack_range=4, ai_role="ranged",
    )
    if m is None:
        return False
    gs.add_log("Summoned a fire-breathing Flame Drake ally!", (255, 110, 65))
    return True


register_class(ClassSpec(
    class_id="dragon_knight",
    name="Dragon Knight",
    pack="Elemental",
    tagline="Draconic juggernaut with Dragon Breath, Scales & Flame Drakes.",
    color=(255, 105, 65),
    base_hp=150, base_mp=70, base_atk=17, base_def=8, base_crit=0.14, base_lifesteal=0.06,
    base_spell_pwr=14, base_minion_cap=2, base_vision=10, attack_range=2,
    stat_weights={"atk": 3.0, "defense": 2.8, "max_hp": 0.48, "spell_pwr": 2.2},
    passive_name="Dragonblood",
    passive_desc="150 HP, 8 DEF, 6% Lifesteal & 2-tile lance reach.",
    abilities=[
        AbilitySpec("dbreath", "Dragon Breath", 12, 3, "Scorching radius-3 flame cone hitting all nearby foes.", "aoe", _dragon_breath),
        AbilitySpec("dscales", "Dragon Scales", 14, 6, "6t Shield + 5t Rage + 30% Max HP heal.", "heal", _dragon_scales),
        AbilitySpec("drake", "Flame Drake", 16, 6, "Summon a range-4 fire-breathing Flame Drake.", "summon", _whelp_drake),
    ],
))

# --- 5. Valkyrie -------------------------------------------------------------

def _spear_of_heaven(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 9)
    if tgt is None:
        return False
    st = gs.total_stats()
    dmg = int(st["atk"] * 2.2 + st["spell_pwr"] * 1.5)
    deal_ability_damage(gs, tgt, dmg, color=(255, 240, 130), glyph="!", ignore_def=True)
    gs.add_log(f"Spear of Heaven skewers {tgt.name} from above for {dmg} radiant dmg!", (255, 240, 130))
    return True


def _einherjar_call(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Einherjar Hero", "V", (255, 235, 145),
        hp=76 + st["atk"], atk=17 + st["atk"] // 3, defense=7, ai_role="tank",
    )
    if m is None:
        return False
    gs.add_log("Called an immortal Einherjar Hero down from Valhalla!", (255, 235, 145))
    return True


def _wings_of_valor(gs: GameState, _actor: Actor) -> bool:
    healed = heal_actor(gs, gs.player, int(gs.player.max_hp * 0.42), (255, 245, 165))
    gs.player.buffs["shield"] = 5
    gs.add_log(f"Wings of Valor! Restored +{healed} HP & 5-turn Golden Aegis!", (255, 245, 165))
    return True


register_class(ClassSpec(
    class_id="valkyrie",
    name="Valkyrie",
    pack="Elemental",
    tagline="Winged spear-maiden calling Einherjar warriors from Valhalla.",
    color=(255, 235, 135),
    base_hp=136, base_mp=70, base_atk=17, base_def=7, base_crit=0.18, base_spell_pwr=14,
    base_minion_cap=3, base_vision=11, attack_range=2,
    stat_weights={"atk": 3.2, "defense": 2.6, "crit": 120.0},
    passive_name="Chooser of the Slain",
    passive_desc="Killing an enemy restores +8% HP and +6 MP.",
    abilities=[
        AbilitySpec("hspear", "Spear of Heaven", 12, 2, "Range-9 radiant true-dmg javelin.", "damage", _spear_of_heaven),
        AbilitySpec("einherj", "Call Einherjar", 16, 6, "Summon a heavy Einherjar warrior from Valhalla.", "summon", _einherjar_call),
        AbilitySpec("wvalor", "Wings of Valor", 14, 5, "Heal 42% Max HP + 5-turn Shield.", "heal", _wings_of_valor),
    ],
    on_kill=lambda gs, k, _v: (
        heal_actor(gs, gs.player, max(5, gs.player.max_hp // 12)),
        setattr(gs.player, "mp", min(gs.player.max_mp, gs.player.mp + 6)),
    ) if k.faction == "player" else None,
))

# --- 6. Ronin Samurai --------------------------------------------------------

def _iaijutsu_draw(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 4)
    if tgt is None:
        return False
    dmg = int(gs.total_stats()["atk"] * 3.1)
    deal_ability_damage(gs, tgt, dmg, color=(255, 95, 125), glyph="/", ignore_def=True)
    gs.add_log(f"IAIJUTSU FLASH! Unsheathed through {tgt.name} for {dmg} true dmg!", (255, 105, 135))
    return True


def _mirror_stance(gs: GameState, _actor: Actor) -> bool:
    gs.player.buffs["shield"] = 5
    foes = enemies_in_radius(gs, gs.player.pos, 2)
    dmg = int(gs.total_stats()["atk"] * 1.8)
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(255, 165, 185), glyph="*")
    gs.add_log(f"Mirror Stance! +5t Blade Ward & cut {len(foes)} nearby foe(s)!", (255, 165, 185))
    return True


def _spirit_fox(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Kitsune Spirit", "k", (255, 185, 115),
        hp=48 + st["spell_pwr"], atk=14 + st["atk"] // 3, defense=4, ai_role="healer",
    )
    if m is None:
        return False
    gs.add_log("Summoned a nine-tailed Kitsune Spirit guardian!", (255, 185, 115))
    return True


register_class(ClassSpec(
    class_id="samurai",
    name="Ronin Samurai",
    pack="Elemental",
    tagline="3.1x Iaijutsu Flash Draw, Mirror Stance & Kitsune Spirit Fox.",
    color=(255, 110, 135),
    base_hp=124, base_mp=60, base_atk=19, base_def=6, base_crit=0.30, base_lifesteal=0.08,
    base_minion_cap=2, base_vision=10, attack_range=1,
    stat_weights={"atk": 3.6, "crit": 155.0, "defense": 2.4},
    passive_name="Bushido Edge",
    passive_desc="30% base Crit chance & lethal 19 starting ATK.",
    abilities=[
        AbilitySpec("iai", "Iaijutsu Draw", 12, 3, "Blinding 3.1x true-damage draw strike (range 4).", "damage", _iaijutsu_draw),
        AbilitySpec("mstance", "Mirror Stance", 10, 4, "5-turn Shield + radius-2 counter-slash.", "aoe", _mirror_stance),
        AbilitySpec("kitsune", "Kitsune Spirit", 14, 6, "Summon a healing Kitsune Spirit Fox.", "summon", _spirit_fox),
    ],
))
