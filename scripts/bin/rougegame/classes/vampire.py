"""Vampire Class Pack: Vampire Lord."""

from __future__ import annotations

from ..models import AbilitySpec, Actor, ClassSpec, GameState
from . import (
    deal_ability_damage,
    enemies_in_radius,
    heal_actor,
    register_class,
    spawn_minion,
    teleport_actor_random,
    visible_enemies,
)


def _vamp_start(gs: GameState) -> None:
    spawn_minion(gs, "Blood Bat", "b", (255, 75, 105), hp=28, atk=10, defense=2, ai_role="melee")


def _crimson_feast(gs: GameState, _actor: Actor) -> bool:
    foes = enemies_in_radius(gs, gs.player.pos, 3)
    if not foes:
        foes = visible_enemies(gs, 6)[:3]
    if not foes:
        return False
    st = gs.total_stats()
    dmg = 18 + int(st["spell_pwr"] * 1.6 + st["atk"] * 0.6)
    for e in foes:
        deal_ability_damage(gs, e, dmg, color=(255, 55, 95), glyph="*", lifesteal_ratio=0.70)
    gs.add_log(f"🩸 Crimson Feast drains {len(foes)} foe(s) for massive lifesteal!", (255, 65, 105))
    return True


def _bat_swarm(gs: GameState, _actor: Actor) -> bool:
    st = gs.total_stats()
    cnt = 0
    for _ in range(2):
        m = spawn_minion(
            gs, "Vampire Bat", "b", (255, 85, 125),
            hp=30 + st["spell_pwr"], atk=11 + st["atk"] // 3, defense=2, ai_role="melee",
        )
        if m:
            cnt += 1
    if cnt:
        gs.add_log(f"🦇 Summoned a Swarm of {cnt} Vampire Bat(s)!", (255, 85, 125))
        return True
    return False


def _mist_form(gs: GameState, _actor: Actor) -> bool:
    if teleport_actor_random(gs, gs.player, 3, 7):
        gs.player.buffs["stealth"] = 2
        heal_actor(gs, gs.player, 18 + gs.player.level * 5, (255, 75, 115))
        gs.add_log("🩸 Dissolved into Crimson Mist — teleported, stealthed & healed!", (255, 85, 125))
        return True
    return False


register_class(ClassSpec(
    class_id="vampire_lord",
    name="Vampire Lord",
    pack="Vampire",
    tagline="Immortal apex predator with 28% passive Lifesteal & Bat Swarms.",
    glyph="@",
    color=(255, 70, 105),
    base_hp=115,
    base_mp=70,
    base_atk=16,
    base_def=5,
    base_crit=0.18,
    base_lifesteal=0.28,
    base_spell_pwr=15,
    base_minion_cap=4,
    base_minion_pwr=3,
    base_vision=12,
    attack_range=2,
    stat_weights={"lifesteal": 170.0, "atk": 3.0, "crit": 120.0, "spell_pwr": 2.2},
    passive_name="Crimson Thirst",
    passive_desc="28% native Lifesteal on all hits, Night Vision (12 tiles), starts with a Blood Bat.",
    abilities=[
        AbilitySpec("feast", "Crimson Feast", 14, 3, "Blood nova draining all nearby enemies (70% lifesteal!).", "heal", _crimson_feast),
        AbilitySpec("bats", "Swarm of Bats", 14, 5, "Summon 2 fast Vampire Bat minions.", "summon", _bat_swarm),
        AbilitySpec("mist", "Mist Form", 12, 4, "Turn into mist: teleport, stealth (2t) & self-heal.", "blink", _mist_form),
    ],
    on_start=_vamp_start,
))
