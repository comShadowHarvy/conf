"""Meme Expanded Class Pack (6 Classes): Doomscroller, Tax Auditor, Cat Overlord, Speedrunner, Coffee Goblin, Dungeon Mimic."""

from __future__ import annotations

from ..ai import chebyshev, find_free_adjacent
from ..models import AbilitySpec, Actor, ClassSpec, GameState
from . import (
    _occupied_positions,
    deal_ability_damage,
    enemies_in_radius,
    heal_actor,
    nearest_visible_enemy,
    register_class,
    spawn_minion,
    visible_enemies,
)

# --- 1. Doomscroller ---------------------------------------------------------

def _infinite_feed(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 9)
    if not foes:
        return False
    dmg = 18 + int(gs.total_stats()["spell_pwr"] * 1.8)
    for e in foes[:5]:
        deal_ability_damage(gs, e, dmg, color=(125, 195, 255), glyph="~", ignore_def=True)
        e.buffs["stun"] = max(e.buffs.get("stun", 0), 2)
    gs.add_log(f"INFINITE FEED! {min(5, len(foes))} foe(s) lose 2 turns to pure brainrot!", (125, 195, 255))
    return True


def _bot_accounts(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    cnt = 0
    for _ in range(2):
        m = spawn_minion(
            gs, "Spam Bot", "b", (145, 215, 255),
            hp=32 + st["spell_pwr"], atk=12 + st["spell_pwr"] // 2, defense=2, attack_range=5, ai_role="ranged",
        )
        if m:
            cnt += 1
    if cnt:
        gs.add_log(f"Algorithm Boosted {cnt} ranged Spam Bot(s) into the room!", (145, 215, 255))
        return True
    return False


def _three_am_scroll(gs: GameState, _actor: Actor) -> bool:
    gs.player.buffs["rage"] = 5
    gs.player.mp = min(gs.player.max_mp, gs.player.mp + 30)
    heal_actor(gs, gs.player, 20 + gs.player.level * 5, (145, 225, 255))
    gs.add_log("3AM Scroll Energy! +Rage (5t), +30 MP & dopamine heal!", (145, 225, 255))
    return True


register_class(ClassSpec(
    class_id="doomscroller",
    name="Doomscroller",
    pack="Meme",
    tagline="Stuns entire rooms with Infinite Feeds & spawns Spam Bots.",
    color=(115, 195, 255),
    base_hp=102, base_mp=95, base_atk=12, base_def=4, base_spell_pwr=19,
    base_minion_cap=4, base_vision=11, attack_range=6,
    stat_weights={"spell_pwr": 3.0, "minion_cap": 24.0},
    passive_name="Blue Light Glow",
    passive_desc="Phone screen illuminates 11 tiles + restores +3 MP/turn.",
    abilities=[
        AbilitySpec("feed", "Infinite Feed", 14, 3, "Hit & stun up to 5 visible foes for 2 turns!", "aoe", _infinite_feed),
        AbilitySpec("bots", "Bot Farm", 14, 5, "Summon 2 ranged Spam Bot accounts.", "summon", _bot_accounts),
        AbilitySpec("3am", "3AM Energy", 8, 5, "+5t Rage, +30 MP & dopamine heal.", "heal", _three_am_scroll),
    ],
    on_turn=lambda gs: setattr(gs.player, "mp", min(gs.player.max_mp, gs.player.mp + 3)),
))

# --- 2. IRS Tax Auditor ------------------------------------------------------

def _asset_seizure(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 8)
    if tgt is None:
        return False
    gold_bonus = min(80, gs.gold // 12)
    dmg = 20 + gs.total_stats()["atk"] + gs.total_stats()["spell_pwr"] + gold_bonus
    deal_ability_damage(gs, tgt, dmg, color=(255, 215, 65), glyph="$", ignore_def=True)
    gs.gold += 15 + gs.floor.level * 5
    gs.add_log(f"ASSET SEIZURE audits {tgt.name} for {dmg} true dmg & confiscates gold!", (255, 215, 65))
    return True


def _garnish_wages(gs: GameState, _actor: Actor) -> bool:
    foes = visible_enemies(gs, 8)
    if not foes:
        return False
    dmg = 16 + int(gs.total_stats()["spell_pwr"] * 1.6)
    for e in foes[:4]:
        deal_ability_damage(gs, e, dmg, color=(245, 200, 85), glyph="$")
        e.defense = max(0, e.defense - 4)
        e.atk = max(3, int(e.atk * 0.82))
    gs.add_log(f"Garnished Wages of {min(4, len(foes))} foe(s): -18% ATK & -4 DEF!", (245, 200, 85))
    return True


def _audit_interns(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    cnt = 0
    for _ in range(2):
        m = spawn_minion(
            gs, "Audit Intern", "a", (235, 220, 145),
            hp=40 + st["spell_pwr"], atk=12 + st["atk"] // 3, defense=4, ai_role="melee",
        )
        if m:
            cnt += 1
    if cnt:
        gs.add_log(f"Dispatched {cnt} clipboard-wielding Audit Intern(s)!", (235, 220, 145))
        return True
    return False


register_class(ClassSpec(
    class_id="tax_auditor",
    name="Tax Auditor",
    pack="Meme",
    tagline="Deals true dmg scaling with your Gold & confiscates enemy stats.",
    color=(245, 210, 85),
    base_hp=112, base_mp=80, base_atk=14, base_def=6, base_spell_pwr=17,
    base_minion_cap=3, base_vision=10, attack_range=5,
    stat_weights={"spell_pwr": 2.8, "atk": 2.6, "defense": 2.4},
    passive_name="1099 Penalty",
    passive_desc="Earns +10 bonus Gold on every kill; Asset Seizure scales with total Gold.",
    abilities=[
        AbilitySpec("seize", "Asset Seizure", 10, 2, "True dmg scaling with your Gold + steals more gold!", "damage", _asset_seizure),
        AbilitySpec("garnish", "Garnish Wages", 14, 4, "Slash ATK & DEF of up to 4 visible enemies.", "aoe", _garnish_wages),
        AbilitySpec("interns", "Audit Interns", 14, 5, "Summon 2 relentless Audit Interns.", "summon", _audit_interns),
    ],
    on_kill=lambda gs, k, _v: setattr(gs, "gold", gs.gold + 10) if k.faction in ("player", "minion") else None,
))

# --- 3. Crazy Cat Overlord ---------------------------------------------------

def _cat_start(gs: GameState) -> None:
    spawn_minion(gs, "Feral Tabby", "c", (255, 185, 105), hp=34, atk=11, defense=2, ai_role="melee")
    spawn_minion(gs, "Void Kitty", "c", (165, 145, 235), hp=32, atk=12, defense=2, ai_role="melee")


def _maine_coon(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Absolute Unit Cat", "C", (255, 195, 115),
        hp=82 + st["minion_pwr"] * 2, atk=15 + st["minion_pwr"], defense=7, ai_role="tank",
    )
    if m is None:
        return False
    gs.add_log("Summoned a 28-pound Maine Coon Tank!", (255, 195, 115))
    return True


def _knock_off_table(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 5)
    if tgt is None:
        return False
    dmg = int(gs.total_stats()["atk"] * 2.4)
    deal_ability_damage(gs, tgt, dmg, color=(255, 205, 115), glyph="!", ignore_def=True)
    tgt.buffs["stun"] = max(tgt.buffs.get("stun", 0), 2)
    gs.add_log(f"Knocked {tgt.name} off the table while maintaining eye contact ({dmg} dmg)!", (255, 205, 115))
    return True


def _zoomies(gs: GameState, _actor: Actor) -> bool:
    foes = enemies_in_radius(gs, gs.player.pos, 3)
    dmg = int(gs.total_stats()["atk"] * 1.7 + 10)
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(255, 215, 130), glyph="*")
    for m in gs.minions:
        if m.alive:
            m.hp = min(m.max_hp, m.hp + m.max_hp // 2)
    heal_actor(gs, gs.player, 22 + gs.player.level * 5, (255, 215, 130))
    gs.add_log(f"3AM ZOOMIES! Clawed {len(foes)} foe(s) & healed your cat army!", (255, 215, 130))
    return True


register_class(ClassSpec(
    class_id="cat_overlord",
    name="Cat Overlord",
    pack="Meme",
    tagline="Commands an army of Feral Cats, 28-lb Maine Coons & 3AM Zoomies.",
    color=(255, 185, 105),
    base_hp=110, base_mp=70, base_atk=14, base_def=4, base_crit=0.22, base_spell_pwr=12,
    base_minion_cap=5, base_minion_pwr=5, base_vision=12, attack_range=2,
    stat_weights={"minion_cap": 30.0, "minion_pwr": 3.6, "crit": 120.0},
    passive_name="Nine Lives",
    passive_desc="Starts with 2 Feral Cats, 12-tile nightvision & 5-cat army cap!",
    abilities=[
        AbilitySpec("mcoon", "Maine Coon Tank", 14, 5, "Summon a colossal 82+ HP Maine Coon tank.", "summon", _maine_coon),
        AbilitySpec("knock", "Knock Off Table", 10, 3, "2.4x true dmg + 2t stun out of pure spite.", "damage", _knock_off_table),
        AbilitySpec("zoomies", "3AM Zoomies", 12, 4, "Radius-3 claw frenzy + heal you & all cats.", "heal", _zoomies),
    ],
    on_start=_cat_start,
))

# --- 4. Any% Speedrunner -----------------------------------------------------

def _wall_clip(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 9)
    if tgt is None:
        return False
    spot = find_free_adjacent(gs.floor, tgt.pos, _occupied_positions(gs), radius=1)
    if spot is not None and chebyshev(gs.player.pos, tgt.pos) > 1:
        gs.player.x, gs.player.y = spot
    dmg = int(gs.total_stats()["atk"] * 2.5)
    deal_ability_damage(gs, tgt, dmg, color=(95, 255, 215), glyph="!", ignore_def=True)
    gs.add_log(f"WRONG WARP! Clipped straight onto {tgt.name} for {dmg} glitch dmg!", (95, 255, 215))
    return True


def _frame_perfect(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 6)
    if tgt is None:
        return False
    dmg = int(gs.total_stats()["atk"] * 3.4)
    deal_ability_damage(gs, tgt, dmg, color=(255, 235, 85), glyph="!", ignore_def=True)
    gs.add_log(f"FRAME-PERFECT RNG MANIP! Crit {tgt.name} for {dmg} true dmg!", (255, 235, 85))
    return True


def _tas_ghost(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "TAS Ghost", "G", (105, 255, 225),
        hp=44 + st["max_hp"] // 3, atk=int(st["atk"] * 1.15), defense=4, ai_role="melee", ttl=18,
    )
    if m is None:
        return False
    gs.add_log("Spawned a frame-perfect TAS Ghost runner!", (105, 255, 225))
    return True


register_class(ClassSpec(
    class_id="speedrunner",
    name="Any% Speedrunner",
    pack="Meme",
    tagline="Wrong-warps onto bosses for 3.4x Frame-Perfect Crits + TAS Ghosts.",
    color=(85, 255, 210),
    base_hp=104, base_mp=65, base_atk=18, base_def=4, base_crit=0.36,
    base_minion_cap=2, base_vision=12, attack_range=2,
    stat_weights={"crit": 160.0, "atk": 3.4, "vision": 3.5},
    passive_name="RNG Manipulation",
    passive_desc="36% Crit chance, 12-tile sight & every kill grants +8 MP.",
    abilities=[
        AbilitySpec("wclip", "Wrong Warp", 10, 2, "Clip beside target up to 9 tiles away + 2.5x hit.", "damage", _wall_clip),
        AbilitySpec("fperf", "Frame-Perfect", 14, 3, "3.4x true-damage RNG-manipulated crit!", "damage", _frame_perfect),
        AbilitySpec("tas", "TAS Ghost", 14, 5, "Summon a high-ATK TAS Ghost clone.", "summon", _tas_ghost),
    ],
    on_kill=lambda gs, k, _v: setattr(gs.player, "mp", min(gs.player.max_mp, gs.player.mp + 8)) if k.faction == "player" else None,
))

# --- 5. Espresso Goblin ------------------------------------------------------

def _quad_shot(gs: GameState, _actor: Actor) -> bool:
    gs.player.buffs["rage"] = 6
    gs.player.mp = min(gs.player.max_mp, gs.player.mp + 35)
    healed = heal_actor(gs, gs.player, 30 + gs.player.level * 6, (215, 165, 105))
    gs.add_log(f"QUAD-SHOT ESPRESSO! +{healed} HP, +35 MP & 6-turn Jitter Rage!", (215, 165, 105))
    return True


def _scalding_spill(gs: GameState, _actor: Actor) -> bool:
    foes = enemies_in_radius(gs, gs.player.pos, 3)
    if not foes:
        foes = visible_enemies(gs, 6)[:4]
    if not foes:
        return False
    dmg = 20 + int(gs.total_stats()["spell_pwr"] * 1.9)
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(255, 145, 75), glyph="#")
    gs.add_log(f"Scalding Latte Spill burns {len(foes)} foe(s) for {dmg} steam dmg!", (255, 145, 75))
    return True


def _barista_bot(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Barista Goblin", "b", (215, 170, 115),
        hp=44 + st["spell_pwr"], atk=13 + st["spell_pwr"] // 2, defense=3, ai_role="healer",
    )
    if m is None:
        return False
    gs.add_log("Hired a hyperactive Barista Goblin to keep pouring heals!", (215, 170, 115))
    return True


register_class(ClassSpec(
    class_id="coffee_goblin",
    name="Espresso Goblin",
    pack="Meme",
    tagline="Vibrated into another dimension: +4 MP/turn & Quad-Shot Rage.",
    color=(215, 160, 95),
    base_hp=104, base_mp=100, base_atk=15, base_def=4, base_crit=0.24, base_spell_pwr=18,
    base_minion_cap=3, base_vision=11, attack_range=4,
    stat_weights={"spell_pwr": 2.8, "atk": 2.8, "crit": 125.0},
    passive_name="Over-Caffeinated",
    passive_desc="Regenerates a wild +4 MP every single turn + 24% jittery Crit.",
    abilities=[
        AbilitySpec("qshot", "Quad-Shot", 6, 4, "Restore HP + 35 MP + 6-turn Rage!", "heal", _quad_shot),
        AbilitySpec("spill", "Scalding Spill", 12, 2, "Radius-3 boiling coffee blast.", "aoe", _scalding_spill),
        AbilitySpec("barista", "Barista Goblin", 14, 5, "Summon a healing Barista Goblin.", "summon", _barista_bot),
    ],
    on_turn=lambda gs: setattr(gs.player, "mp", min(gs.player.max_mp, gs.player.mp + 4)),
))

# --- 6. Sentient Dungeon Mimic -----------------------------------------------

def _ambush_chomp(gs: GameState, _actor: Actor) -> bool:
    tgt = nearest_visible_enemy(gs, 3)
    if tgt is None:
        return False
    dmg = int(gs.total_stats()["atk"] * 2.5)
    deal_ability_damage(gs, tgt, dmg, color=(255, 185, 65), glyph="!", lifesteal_ratio=0.60, ignore_def=True)
    gs.add_log(f"CHOMP! Devoured a chunk of {tgt.name} for {dmg} dmg (60% lifesteal)!", (255, 185, 65))
    return True


def _gold_decoy(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    m = spawn_minion(
        gs, "Cursed Coin Pile", "$", (255, 220, 65),
        hp=36 + st["defense"] * 2, atk=20 + st["atk"] // 2, defense=5, ai_role="bomber",
    )
    if m is None:
        return False
    gs.add_log("Dropped an explosive Cursed Coin Pile decoy!", (255, 220, 65))
    return True


def _chest_shell(gs: GameState, _actor: Actor) -> bool:
    gs.player.buffs["shield"] = 7
    healed = heal_actor(gs, gs.player, int(gs.player.max_hp * 0.35), (255, 210, 95))
    gs.add_log(f"Snapped lid shut! +7t Iron Chest Shield & +{healed} HP!", (255, 210, 95))
    return True


register_class(ClassSpec(
    class_id="dungeon_mimic",
    name="Sentient Mimic",
    pack="Meme",
    tagline="You ARE the treasure chest. 60% lifesteal Chomp & explosive Gold Decoys.",
    color=(255, 195, 75),
    base_hp=158, base_mp=55, base_atk=17, base_def=10, base_crit=0.18, base_lifesteal=0.15,
    base_minion_cap=3, base_vision=9, attack_range=1,
    stat_weights={"max_hp": 0.50, "defense": 3.2, "lifesteal": 150.0, "atk": 3.0},
    passive_name="Ironbound Lid",
    passive_desc="158 HP, 10 DEF treasure-chest armor & 15% bite lifesteal.",
    abilities=[
        AbilitySpec("chomp", "Ambush Chomp", 10, 2, "2.5x true-dmg bite healing 60% of damage dealt!", "heal", _ambush_chomp),
        AbilitySpec("decoy", "Gold Decoy", 12, 4, "Spawn an explosive Cursed Coin Pile bomber.", "summon", _gold_decoy),
        AbilitySpec("shell", "Iron Chest Lid", 10, 5, "7-turn heavy Shield + 35% HP repair.", "buff", _chest_shell),
    ],
))
