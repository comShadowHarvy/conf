"""Expanded Necromancy & Vampire Class Pack (6 Classes):
Bone Sovereign, Spirit Medium, Flesh Weaver, Nosferatu Stalker, Blood Knight, Daywalker Hunter.
"""

from __future__ import annotations

from ..models import AbilitySpec, Actor, ClassSpec, GameState
from . import (
    deal_ability_damage,
    enemies_in_radius,
    heal_actor,
    nearest_visible_enemy,
    register_class,
    spawn_minion,
    visible_enemies,
)

# --- 1. Bone Sovereign (Necromancy) ------------------------------------------

def _ossuary_volley(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 9)
    if not foes:
        return False
    n_min = len([m for m in gs.minions if m.alive])
    dmg = 16 + gs.total_stats()["spell_pwr"] + n_min * 10
    for e in foes[:4]:
        deal_ability_damage(gs, e, dmg, color=(225, 225, 210), glyph="*")
    gs.add_log(f"Ossuary Volley! {n_min} undead empower bone spears for {dmg} dmg x{min(4, len(foes))}!", (225, 225, 210))
    return True


def _skeletal_phalanx(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    n = 0
    for _ in range(3):
        m = spawn_minion(
            gs, "Bone Lancer", "s", (215, 220, 200),
            hp=42 + st["minion_pwr"] * 2, atk=12 + st["minion_pwr"] // 2, defense=4, ai_role="melee",
        )
        if m is not None:
            n += 1
    if n == 0:
        return False
    gs.add_log(f"Skeletal Phalanx! Raised {n} Bone Lancer(s) in formation!", (215, 220, 200))
    return True


def _bone_bulwark(gs: GameState, _actor: Actor) -> bool:
    gs.player.buffs["shield"] = 5
    gs.player.buffs["surge"] = 5
    for m in gs.minions:
        if m.alive:
            heal_actor(gs, m, m.max_hp // 2, (205, 235, 195))
    gs.add_log("Bone Bulwark! +Shield, +Surge & healed your skeletal legion!", (205, 235, 195))
    return True


def _bone_sovereign_start(gs: GameState) -> None:
    for _ in range(2):
        spawn_minion(gs, "Skeleton Archer", "a", (215, 210, 175), hp=32, atk=11, defense=2, attack_range=5, ai_role="ranged")


def _bone_sovereign_turn(gs: GameState) -> None:
    if gs.turn > 0 and gs.turn % 6 == 0:
        living = [m for m in gs.minions if m.alive]
        if len(living) < gs.total_stats()["minion_cap"]:
            spawn_minion(gs, "Bone Scout", "s", (195, 210, 190), hp=30, atk=10, defense=2, ai_role="melee")


register_class(ClassSpec(
    class_id="bone_sovereign",
    name="Bone Sovereign",
    pack="Necromancy",
    tagline="Undead phalanx marshal whose volleys scale with army size.",
    color=(210, 225, 195),
    base_hp=106, base_mp=80, base_atk=13, base_def=5, base_crit=0.10, base_spell_pwr=17,
    base_minion_cap=5, base_minion_pwr=4, base_vision=9, attack_range=4,
    stat_weights={"minion_cap": 30.0, "minion_pwr": 4.2, "spell_pwr": 2.4},
    passive_name="March of Bones",
    passive_desc="Starts with 2 Skeleton Archers & auto-raises a Bone Scout every 6 turns.",
    abilities=[
        AbilitySpec("bvolley", "Ossuary Volley", 13, 3, "Hit up to 4 foes; +10 dmg per living minion!", "aoe", _ossuary_volley),
        AbilitySpec("phalanx", "Skeletal Phalanx", 16, 6, "Raise 3 armored Bone Lancers at once.", "summon", _skeletal_phalanx),
        AbilitySpec("bbulwark", "Bone Bulwark", 12, 5, "Grant Shield + Minion Surge & heal all undead 50%.", "buff", _bone_bulwark),
    ],
    on_start=_bone_sovereign_start,
    on_turn=_bone_sovereign_turn,
))

# --- 2. Spirit Medium (Necromancy) -------------------------------------------

def _poltergeist_swarm(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 10)
    if not foes:
        return False
    dmg = 18 + int(gs.total_stats()["spell_pwr"] * 1.7)
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(155, 225, 255), glyph="~")
        e.buffs["stun"] = max(e.buffs.get("stun", 0), 1)
    gs.add_log(f"Poltergeist Swarm haunts {len(foes)} visible foe(s) for {dmg} dmg & 1t stun!", (155, 225, 255))
    return True


def _banshee_wail(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 9)
    if tgt is None:
        return False
    dmg = 24 + int(gs.total_stats()["spell_pwr"] * 2.3)
    tgt.defense = max(0, tgt.defense - 6)
    deal_ability_damage(gs, tgt, dmg, color=(185, 165, 255), glyph="!", ignore_def=True)
    gs.add_log(f"Banshee Wail shreds -6 DEF & pierces {tgt.name} for {dmg} true dmg!", (185, 165, 255))
    return True


def _call_banshee(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Spectral Banshee", "B", (175, 220, 255),
        hp=54 + st["spell_pwr"], atk=15 + st["spell_pwr"] // 2, defense=4, attack_range=5, ai_role="healer",
    )
    if m is None:
        return False
    gs.add_log("Channeled a Spectral Banshee spirit healer!", (175, 220, 255))
    return True


def _medium_on_kill(gs: GameState, _killer: Actor, _victim: Actor) -> None:
    gs.player.mp = min(gs.player.max_mp, gs.player.mp + 5)


register_class(ClassSpec(
    class_id="spirit_medium",
    name="Spirit Medium",
    pack="Necromancy",
    tagline="Ghost-channeler with 12-tile astral sight, Poltergeists & Banshees.",
    color=(165, 220, 255),
    base_hp=96, base_mp=95, base_atk=11, base_def=4, base_crit=0.14, base_spell_pwr=21,
    base_minion_cap=3, base_vision=12, attack_range=6,
    stat_weights={"spell_pwr": 3.4, "max_mp": 1.2, "minion_pwr": 2.4},
    passive_name="Ethereal Sight",
    passive_desc="12-tile spirit vision & absorbs +5 MP from every slain soul.",
    abilities=[
        AbilitySpec("polter", "Poltergeist Swarm", 15, 4, "Damage & stun EVERY visible enemy for 1 turn.", "aoe", _poltergeist_swarm),
        AbilitySpec("bwail", "Banshee Wail", 12, 3, "Shred -6 DEF & deal heavy true spectral damage.", "damage", _banshee_wail),
        AbilitySpec("banshee", "Call Banshee", 15, 6, "Summon a healing Spectral Banshee spirit.", "summon", _call_banshee),
    ],
    on_kill=_medium_on_kill,
))

# --- 3. Flesh Weaver (Necromancy) --------------------------------------------

def _stitch_abom(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Flesh Abomination", "A", (165, 220, 125),
        hp=145 + st["minion_pwr"] * 4, atk=17 + st["minion_pwr"], defense=9, ai_role="tank",
    )
    if m is None:
        return False
    gs.add_log("Stitched together a colossal 145+ HP Flesh Abomination!", (165, 220, 125))
    return True


def _unstable_graft(gs: GameState, _actor: Actor) -> bool:
    living = [m for m in gs.minions if m.alive]
    if not living:
        return False
    cost = max(6, int(gs.player.max_hp * 0.12))
    gs.player.hp = max(1, gs.player.hp - cost)
    gs.player.buffs["surge"] = 6
    for m in living:
        m.max_hp += 14
        m.hp = m.max_hp
        m.atk += 4
        gs.add_flash(m.x, m.y, (135, 255, 145), "+", 3)
    gs.add_log(f"Unstable Graft! Permanently buffed & full-healed {len(living)} construct(s)!", (135, 255, 145))
    return True


def _bio_rupture(gs: GameState, _actor: Actor) -> bool:
    foes = enemies_in_radius(gs, gs.player.pos, 3)
    if not foes:
        return False
    dmg = 22 + int(gs.total_stats()["spell_pwr"] * 1.9)
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(155, 235, 95), glyph="#", lifesteal_ratio=0.45)
    gs.add_log(f"Bio-Rupture erupts on {len(foes)} foe(s) for {dmg} dmg (45% drain)!", (155, 235, 95))
    return True


def _flesh_on_kill(gs: GameState, _killer: Actor, _victim: Actor) -> None:
    living = [m for m in gs.minions if m.alive]
    if living:
        wounded = min(living, key=lambda m: m.hp / max(1, m.max_hp))
        heal_actor(gs, wounded, 16, (135, 245, 135))


register_class(ClassSpec(
    class_id="flesh_weaver",
    name="Flesh Weaver",
    pack="Necromancy",
    tagline="Stitches colossal Abominations & permanently mutates minions mid-run.",
    color=(145, 225, 115),
    base_hp=118, base_mp=70, base_atk=13, base_def=5, base_crit=0.08, base_lifesteal=0.10, base_spell_pwr=16,
    base_minion_cap=3, base_minion_pwr=6, base_vision=9, attack_range=2,
    stat_weights={"minion_pwr": 4.5, "max_hp": 1.6, "spell_pwr": 2.4},
    passive_name="Fresh Parts",
    passive_desc="Every kill grafts +16 HP onto your most wounded minion.",
    abilities=[
        AbilitySpec("abom", "Stitch Abomination", 16, 6, "Summon a massive 145+ HP armored Abomination tank.", "summon", _stitch_abom),
        AbilitySpec("graft", "Unstable Graft", 10, 5, "Pay 12% HP to permanently buff (+14 HP/+4 ATK) & full-heal minions.", "buff", _unstable_graft),
        AbilitySpec("biorupt", "Bio-Rupture", 12, 3, "Radius-3 necrotic blast with 45% lifesteal.", "aoe", _bio_rupture),
    ],
    on_kill=_flesh_on_kill,
))

# --- 4. Nosferatu Stalker (Vampire) ------------------------------------------

def _shadow_fang(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 6)
    if tgt is None:
        return False
    dmg = int(gs.total_stats()["atk"] * 2.8) + 12
    deal_ability_damage(gs, tgt, dmg, color=(225, 65, 105), glyph="!", lifesteal_ratio=0.55)
    gs.add_log(f"Shadow Fang lunges at {tgt.name} for {dmg} dmg (55% blood drain)!", (225, 65, 105))
    return True


def _crypt_vermin(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    n = 0
    for _ in range(3):
        m = spawn_minion(
            gs, "Plague Bat", "b", (195, 75, 125),
            hp=28 + st["minion_pwr"] * 2, atk=12 + st["atk"] // 3, defense=2, ai_role="fast", ttl=18,
        )
        if m is not None:
            n += 1
    if n == 0:
        return False
    gs.add_log(f"Crypt Vermin! Unleashed {n} rabid Plague Bat(s)!", (195, 75, 125))
    return True


def _gloom_veil(gs: GameState, _actor: Actor) -> bool:
    gs.player.buffs["stealth"] = 4
    healed = heal_actor(gs, gs.player, int(gs.player.max_hp * 0.30), (195, 95, 165))
    gs.add_log(f"Gloom Veil! Vanished into shadow (4t Stealth, +{healed} HP)!", (195, 95, 165))
    return True


register_class(ClassSpec(
    class_id="nosferatu",
    name="Nosferatu Stalker",
    pack="Vampire",
    tagline="Stealth shadow-vampire with 22% lifesteal, 24% crit & Plague Bats.",
    color=(205, 65, 115),
    base_hp=104, base_mp=68, base_atk=17, base_def=4, base_crit=0.24, base_lifesteal=0.22, base_spell_pwr=12,
    base_minion_cap=3, base_vision=11, attack_range=1,
    stat_weights={"atk": 3.4, "crit": 150.0, "lifesteal": 135.0},
    passive_name="Nocturnal Predator",
    passive_desc="11-tile nightvision, 24% base Crit & 22% passive blood lifesteal.",
    abilities=[
        AbilitySpec("sfang", "Shadow Fang", 11, 2, "Range-6 2.8x ATK fang strike with 55% lifesteal.", "damage", _shadow_fang),
        AbilitySpec("vermin", "Crypt Vermin", 13, 5, "Summon 3 fast Plague Bats to swarm foes.", "summon", _crypt_vermin),
        AbilitySpec("gveil", "Gloom Veil", 11, 5, "Enter 4-turn Stealth & heal 30% Max HP.", "buff", _gloom_veil),
    ],
))

# --- 5. Blood Knight (Vampire) -----------------------------------------------

def _sanguine_cleave(gs: GameState, _actor: Actor) -> bool:
    foes = enemies_in_radius(gs, gs.player.pos, 2)
    if not foes:
        return False
    dmg = int(gs.total_stats()["atk"] * 2.1) + 10
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(235, 55, 75), glyph="/", lifesteal_ratio=0.45)
    gs.add_log(f"Sanguine Cleave slashes {len(foes)} foe(s) for {dmg} dmg (45% drain)!", (235, 55, 75))
    return True


def _crimson_bulwark(gs: GameState, _actor: Actor) -> bool:
    gs.player.buffs["shield"] = 6
    gs.player.buffs["rage"] = 5
    gs.add_log("Crimson Bulwark! Encased in blood-plate (6t Shield + 5t Rage)!", (255, 85, 105))
    return True


def _blood_thrall(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Vampire Thrall", "T", (225, 75, 95),
        hp=115 + st["atk"] * 2, atk=15 + st["atk"] // 2, defense=8, ai_role="tank",
    )
    if m is None:
        return False
    gs.add_log("Bound an armored Vampire Thrall to guard your flank!", (225, 75, 95))
    return True


def _blood_knight_on_hit(gs: GameState, _attacker: Actor, _defender: Actor, _dmg: int) -> None:
    gs.player.hp = min(gs.player.max_hp, gs.player.hp + 5)
    gs.player.mp = min(gs.player.max_mp, gs.player.mp + 3)


register_class(ClassSpec(
    class_id="blood_knight",
    name="Blood Knight",
    pack="Vampire",
    tagline="Heavy-armored crimson dreadnought healing HP & MP on every strike.",
    color=(225, 45, 75),
    base_hp=138, base_mp=60, base_atk=17, base_def=8, base_crit=0.12, base_lifesteal=0.18, base_spell_pwr=10,
    base_minion_cap=2, base_vision=9, attack_range=1,
    stat_weights={"atk": 3.2, "defense": 2.8, "max_hp": 1.6, "lifesteal": 120.0},
    passive_name="Sanguine Plate",
    passive_desc="Every attack siphons +5 HP & +3 MP directly into your armor.",
    abilities=[
        AbilitySpec("scleave", "Sanguine Cleave", 11, 2, "Radius-2 2.1x ATK cleave with 45% lifesteal.", "aoe", _sanguine_cleave),
        AbilitySpec("cbulwark", "Crimson Bulwark", 13, 6, "Gain 6-turn Shield & 5-turn Rage simultaneously.", "buff", _crimson_bulwark),
        AbilitySpec("bthrall", "Blood Thrall", 14, 6, "Summon an armored Vampire Thrall frontline tank.", "summon", _blood_thrall),
    ],
    on_hit=_blood_knight_on_hit,
))

# --- 6. Daywalker Hunter (Vampire) -------------------------------------------

def _silver_stake(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 4)
    if tgt is None:
        return False
    mult = 3.6 if tgt.tier in ("elite", "miniboss", "boss", "major_boss") else 2.5
    dmg = int(gs.total_stats()["atk"] * mult) + 14
    deal_ability_damage(gs, tgt, dmg, color=(235, 240, 255), glyph="!", ignore_def=True)
    gs.add_log(f"SILVER STAKE pierces {tgt.name} for {dmg} true dmg!", (235, 240, 255))
    return True


def _uv_glaive(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 8)
    if not foes:
        return False
    dmg = int(gs.total_stats()["atk"] * 1.65) + 10
    for e in foes[:4]:
        deal_ability_damage(gs, e, dmg, color=(255, 235, 135), glyph="*")
        e.buffs["stun"] = max(e.buffs.get("stun", 0), 1)
    gs.add_log(f"UV Glaive ricochets through {min(4, len(foes))} foe(s) for {dmg} dmg & 1t stun!", (255, 235, 135))
    return True


def _crimson_hound(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Dhampir Hound", "h", (235, 125, 145),
        hp=64 + st["atk"], atk=17 + st["atk"] // 2, defense=4, ai_role="fast",
    )
    if m is None:
        return False
    gs.add_log("Whistled for a relentless Dhampir Hound!", (235, 125, 145))
    return True


def _daywalker_on_hit(gs: GameState, _attacker: Actor, defender: Actor, dmg: int) -> None:
    if defender.alive and defender.tier in ("elite", "miniboss", "boss", "major_boss"):
        bonus = max(4, dmg // 4)
        defender.hp -= bonus
        gs.add_flash(defender.x, defender.y, (245, 245, 255), "!", 2)


register_class(ClassSpec(
    class_id="daywalker",
    name="Daywalker Hunter",
    pack="Vampire",
    tagline="Dhampir boss-slayer with Silver Stakes, UV Glaives & 18% lifesteal.",
    color=(235, 195, 215),
    base_hp=118, base_mp=65, base_atk=18, base_def=5, base_crit=0.22, base_lifesteal=0.18, base_spell_pwr=12,
    base_minion_cap=2, base_vision=11, attack_range=3,
    stat_weights={"atk": 3.5, "crit": 145.0, "lifesteal": 115.0},
    passive_name="Silver Bloodline",
    passive_desc="Deals +25% bonus true silver damage to Elites, Mini-Bosses & Bosses.",
    abilities=[
        AbilitySpec("sstake", "Silver Stake", 12, 3, "3.6x true dmg vs Elites/Bosses (2.5x normal) within range 4.", "damage", _silver_stake),
        AbilitySpec("uvglaive", "UV Glaive", 13, 3, "Ricochet glaive hitting up to 4 foes + 1t stun.", "aoe", _uv_glaive),
        AbilitySpec("dhound", "Dhampir Hound", 13, 6, "Summon a fast, high-ATK Dhampir Hound.", "summon", _crimson_hound),
    ],
    on_hit=_daywalker_on_hit,
))
