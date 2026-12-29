import json
import math
import os
import random
import sys


MAX_WEAPON_LV = 10
MAX_ARMOUR_LV = 10

CLASS_DATA = {
    "hero_1": {
        "display": "SHADOW KNIGHT", "role": "Blademaster",
        "health": 88, "strength": 19, "defense": 7,
        "speed": 240, "attack_range": 170, "attack_multiplier": 1.35,
        "attack_cooldown": 0.50, "attack_style": "cleave", "weapon_kind": "greatsword",
        "special_name": "Whirlwind", "special_cd": 3.5, "special_mult": 2.2,
        "ult_name": "Skybreaker", "ult_cd": 8.0, "ult_mult": 3.8,
    },
    "hero_2": {
        "display": "ARCANE MAGE", "role": "Spellcaster",
        "health": 74, "strength": 23, "defense": 4,
        "speed": 226, "attack_range": 158, "attack_multiplier": 1.25,
        "attack_cooldown": 0.64, "attack_style": "cleave", "weapon_kind": "staff",
        "special_name": "Tri-Bolt", "special_cd": 3.2, "special_mult": 1.85,
        "ult_name": "Nova Barrage", "ult_cd": 8.5, "ult_mult": 3.3,
    },
    "hero_3": {
        "display": "NIGHT ASSASSIN", "role": "Shadow Striker",
        "health": 76, "strength": 18, "defense": 5,
        "speed": 300, "attack_range": 150, "attack_multiplier": 1.18,
        "attack_cooldown": 0.36, "attack_style": "dash", "weapon_kind": "daggers",
        "special_name": "Phantom Dash", "special_cd": 2.8, "special_mult": 2.15,
        "ult_name": "Blade Storm", "ult_cd": 7.5, "ult_mult": 3.65,
    },
    "hero_4": {
        "display": "IRON BERSERKER", "role": "Heavy Vanguard",
        "health": 102, "strength": 22, "defense": 9,
        "speed": 212, "attack_range": 180, "attack_multiplier": 1.48,
        "attack_cooldown": 0.62, "attack_style": "cleave", "weapon_kind": "axe",
        "special_name": "Earthshatter", "special_cd": 3.8, "special_mult": 2.45,
        "ult_name": "Titan Judgment", "ult_cd": 9.0, "ult_mult": 4.2,
    },
    "hero_5": {
        "display": "DAWN PALADIN", "role": "Holy Templar",
        "health": 86, "strength": 19, "defense": 8,
        "speed": 265, "attack_range": 192, "attack_multiplier": 1.25,
        "attack_cooldown": 0.48, "attack_style": "dash", "weapon_kind": "hammer",
        "special_name": "Aegis Charge", "special_cd": 3.2, "special_mult": 2.3,
        "ult_name": "Hammer of Dawn", "ult_cd": 8.5, "ult_mult": 3.55,
    },
    "hero_6": {
        "display": "ECLIPSE REAPER", "role": "Void Mystic",
        "health": 74, "strength": 25, "defense": 4,
        "speed": 238, "attack_range": 160, "attack_multiplier": 1.35,
        "attack_cooldown": 0.60, "attack_style": "cleave", "weapon_kind": "scythe",
        "special_name": "Spirit Slash", "special_cd": 3.4, "special_mult": 2.25,
        "ult_name": "Eclipse Cataclysm", "ult_cd": 9.0, "ult_mult": 3.9,
    },
    "hero_7": {
        "display": "GOTHIC DUCHESS", "role": "Crimson Duelist",
        "health": 86, "strength": 21, "defense": 6,
        "speed": 272, "attack_range": 174, "attack_multiplier": 1.34,
        "attack_cooldown": 0.44, "attack_style": "dash", "weapon_kind": "rapier",
        "special_name": "Crimson Rose", "special_cd": 3.1, "special_mult": 2.3,
        "ult_name": "Blood Eclipse", "ult_cd": 8.0, "ult_mult": 3.9,
    },
    "hero_8": {
        "display": "DARK FAIRY", "role": "Shadowfae Princess",
        "health": 78, "strength": 24, "defense": 5,
        "speed": 256, "attack_range": 168, "attack_multiplier": 1.30,
        "attack_cooldown": 0.54, "attack_style": "cleave", "weapon_kind": "moonstaff",
        "special_name": "Moonlit Thorns", "special_cd": 3.0, "special_mult": 2.05,
        "ult_name": "Fae Sanctuary", "ult_cd": 8.5, "ult_mult": 3.55,
    },
    "hero_9": {
        "display": "SHADOW VALKYRIE", "role": "Winged Sentinel",
        "health": 98, "strength": 21, "defense": 9,
        "speed": 252, "attack_range": 198, "attack_multiplier": 1.40,
        "attack_cooldown": 0.50, "attack_style": "dash", "weapon_kind": "spear",
        "special_name": "Valkyrie Dive", "special_cd": 3.3, "special_mult": 2.4,
        "ult_name": "Valhalla Aegis", "ult_cd": 8.5, "ult_mult": 3.85,
    },
}

WEAPON_TIERS = [
    "Iron Edge",
    "Tempered Blade",
    "Shadowsteel",
    "Crimson Fang",
    "Runic Cleaver",
    "Abyssal Edge",
    "Voidreaver",
    "Eclipse Relic",
    "Celestial Wrath",
    "Godslayer",
]

ARMOUR_TIERS = [
    "Scout Tunic",
    "Reinforced Mail",
    "Steel Plate",
    "Shadow Guard",
    "Runic Cuirass",
    "Obsidian Bulwark",
    "Titan Aegis",
    "Dragonscale",
    "Eclipse Mantle",
    "Immortal Plate",
]

REALM_NAMES = [
    "Whispering Woods",   # Levels 1-20
    "Cursed Mire",        # Levels 21-40
    "Obsidian Rift",      # Levels 41-60
    "Abyssal Citadel",    # Levels 61-80
    "Eclipse Throne",     # Levels 81-100
]

MONSTER_TYPES = {
    "moss": {
        "label": "Moss Goblin", "width": 96, "height": 144, "hp": 52,
        "speed": (78, 104), "damage": 10, "xp": 25, "gold": 10,
        "telegraph": 0.34, "tier": "grunt",
    },
    "bone_ravager": {
        "label": "Bone Ravager", "width": 106, "height": 156, "hp": 76,
        "speed": (84, 110), "damage": 14, "xp": 35, "gold": 14,
        "telegraph": 0.32, "tier": "grunt",
    },
    "banshee_siren": {
        "label": "Banshee Siren", "width": 116, "height": 168, "hp": 104,
        "speed": (100, 128), "damage": 17, "xp": 52, "gold": 21,
        "telegraph": 0.30, "tier": "skirmisher",
    },
    "elemental": {
        "label": "Rift Elemental", "width": 110, "height": 162, "hp": 86,
        "speed": (92, 118), "damage": 14, "xp": 40, "gold": 16,
        "telegraph": 0.30, "tier": "skirmisher",
    },
    "thorn_dryad": {
        "label": "Thorn Dryad", "width": 122, "height": 174, "hp": 128,
        "speed": (80, 102), "damage": 18, "xp": 58, "gold": 24,
        "telegraph": 0.34, "tier": "elite",
    },
    "shadow_wraith": {
        "label": "Shadow Wraith", "width": 116, "height": 166, "hp": 98,
        "speed": (98, 126), "damage": 16, "xp": 48, "gold": 19,
        "telegraph": 0.28, "tier": "skirmisher",
    },
    "mythic": {
        "label": "Mythic Stalker", "width": 118, "height": 172, "hp": 110,
        "speed": (88, 114), "damage": 17, "xp": 50, "gold": 21,
        "telegraph": 0.30, "tier": "elite",
    },
    "golem": {
        "label": "Runic Golem", "width": 132, "height": 186, "hp": 156,
        "speed": (52, 68), "damage": 21, "xp": 65, "gold": 28,
        "telegraph": 0.44, "tier": "bruiser",
    },
    "boss_blight_conjurer": {
        "label": "Blight Conjurer", "width": 148, "height": 204, "hp": 250,
        "speed": (64, 78), "damage": 24, "xp": 110, "gold": 62,
        "telegraph": 0.38, "tier": "boss",
    },
    "boss_gothic_empress": {
        "label": "Gothic Empress", "width": 164, "height": 222, "hp": 325,
        "speed": (70, 86), "damage": 29, "xp": 155, "gold": 92,
        "telegraph": 0.34, "tier": "boss",
    },
    "boss_rift_warlord": {
        "label": "Rift Warlord", "width": 156, "height": 212, "hp": 295,
        "speed": (68, 84), "damage": 27, "xp": 130, "gold": 76,
        "telegraph": 0.36, "tier": "boss",
    },
    "boss_abyssal_knight": {
        "label": "Abyssal Knight", "width": 160, "height": 218, "hp": 340,
        "speed": (70, 86), "damage": 30, "xp": 150, "gold": 90,
        "telegraph": 0.34, "tier": "boss",
    },
    "boss_eclipse_sovereign": {
        "label": "Eclipse Sovereign", "width": 172, "height": 226, "hp": 395,
        "speed": (76, 92), "damage": 35, "xp": 190, "gold": 120,
        "telegraph": 0.32, "tier": "boss",
    },
}


def get_weapon_name(weapon_lv):
    lv = max(1, int(weapon_lv))
    idx = min(len(WEAPON_TIERS) - 1, lv - 1)
    suffix = " [MAX]" if lv >= MAX_WEAPON_LV else f" Lv.{lv}/{MAX_WEAPON_LV}"
    return f"{WEAPON_TIERS[idx]}{suffix}"


def get_armour_name(armour_lv):
    lv = max(1, int(armour_lv))
    idx = min(len(ARMOUR_TIERS) - 1, lv - 1)
    suffix = " [MAX]" if lv >= MAX_ARMOUR_LV else f" Lv.{lv}/{MAX_ARMOUR_LV}"
    return f"{ARMOUR_TIERS[idx]}{suffix}"


def get_gear_icon_index(gear_lv):
    return min(4, (max(1, int(gear_lv)) - 1) // 2)


def get_weapon_upgrade_cost(weapon_lv):
    lv = max(1, int(weapon_lv))
    if lv >= MAX_WEAPON_LV:
        return 0
    return int(55 + (lv - 1) * 45 + ((lv - 1) ** 2) * 5)


def get_armour_upgrade_cost(armour_lv):
    lv = max(1, int(armour_lv))
    if lv >= MAX_ARMOUR_LV:
        return 0
    return int(50 + (lv - 1) * 40 + ((lv - 1) ** 2) * 5)


def get_boss_ward_multiplier(weapon_lv, armour_lv):
    """Bosses take heavily reduced damage unless BOTH weapon and armour are maxed (10/10)."""
    w_max = int(weapon_lv) >= MAX_WEAPON_LV
    a_max = int(armour_lv) >= MAX_ARMOUR_LV
    if w_max and a_max:
        return 1.0
    if w_max or a_max:
        return 0.22  # 78% damage reduction when only one piece is maxed
    return 0.14      # 86% damage reduction when neither weapon nor armour is maxed


def get_realm_name(level_num):
    idx = min(len(REALM_NAMES) - 1, (max(1, level_num) - 1) // 20)
    return REALM_NAMES[idx]


def get_boss_kind_for_level(level_num):
    if level_num in (10, 20, 30, 50, 70, 90):
        return "boss_gothic_empress"
    if level_num <= 40:
        return "boss_blight_conjurer"
    if level_num <= 60:
        return "boss_rift_warlord"
    if level_num <= 80:
        return "boss_abyssal_knight"
    return "boss_eclipse_sovereign"


def get_level_config(level_num):
    """Build difficulty, monster roster, abilities, boss kind, and rewards for any level 1..100."""
    lv = max(1, min(100, int(level_num)))
    is_boss = (lv % 5 == 0) or (lv == 100)
    is_intro = lv <= 5
    realm = get_realm_name(lv)
    boss_kind = get_boss_kind_for_level(lv)

    pool = ["moss"]
    if lv >= 2:
        pool.append("bone_ravager")
    if lv >= 3:
        pool.append("banshee_siren")
    if lv >= 4:
        pool.append("elemental")
    if lv >= 5:
        pool.append("thorn_dryad")
    if lv >= 7:
        pool.append("shadow_wraith")
    if lv >= 10:
        pool.append("mythic")
    if lv >= 14:
        pool.append("golem")

    abilities = []
    if lv >= 3:
        abilities.append("bolt")
    if lv >= 6:
        abilities.append("dash")
    if lv >= 11:
        abilities.append("shield")
    if lv >= 18:
        abilities.append("enrage")
    if lv >= 28:
        abilities.append("regen")

    boss_powers = []
    if is_boss:
        if lv >= 10 and (lv % 10 == 0 or lv >= 20):
            boss_powers.append("defend")
        if lv >= 15 and (lv % 10 == 5 or lv >= 20):
            boss_powers.append("teleport")
        if lv >= 15:
            boss_powers.append("summon")
        for bp in boss_powers:
            if bp not in abilities:
                abilities.append(bp)

    if is_intro:
        # Levels 1-5: approachable stats, higher villain counts, teaches Dodge/Parry/Flank
        total_enemies = 10 + (lv - 1) * 2 + (1 if is_boss else 0)
        max_concurrent = 4 + (1 if lv >= 3 else 0)
        hp_mult = 0.92 + (lv - 1) * 0.09
        dmg_mult = 0.85 + (lv - 1) * 0.06
        speed_mult = 0.96 + (lv - 1) * 0.025
        spawn_interval = max(0.80, 1.45 - lv * 0.08)
        boss_hp_mult = 2.6
        boss_dmg_mult = 1.18
    else:
        # Levels 6-100: skill-demanding waves, aggressive enemies, tough bosses
        total_enemies = min(64, 18 + (lv - 5) * 2 + (1 if is_boss else 0))
        max_concurrent = min(12, 6 + (lv - 5) // 4)
        hp_mult = 1.65 + (lv - 5) * 0.28 + ((lv - 1) // 5) * 0.26
        dmg_mult = 1.32 + (lv - 5) * 0.16 + ((lv - 1) // 10) * 0.15
        speed_mult = 1.08 + min(0.70, (lv - 5) * 0.011)
        spawn_interval = max(0.50, 1.18 - (lv - 5) * 0.015)
        boss_hp_mult = min(8.2, 3.2 + (lv // 5) * 0.40)
        boss_dmg_mult = 1.40

    gold_reward = int(60 + lv * 24 + (130 if is_boss else 0))
    boss_name = "EMPEROR OF THE ECLIPSE" if lv == 100 else MONSTER_TYPES[boss_kind]["label"]

    return {
        "level": lv,
        "realm": realm,
        "realm_index": min(5, (lv - 1) // 20 + 1),
        "is_boss": is_boss,
        "boss_kind": boss_kind,
        "boss_name": boss_name,
        "boss_powers": boss_powers,
        "boss_hp_mult": boss_hp_mult,
        "boss_dmg_mult": boss_dmg_mult,
        "pool": pool,
        "abilities": abilities,
        "total_enemies": total_enemies,
        "max_concurrent": max_concurrent,
        "hp_mult": hp_mult,
        "dmg_mult": dmg_mult,
        "speed_mult": speed_mult,
        "gold_reward": gold_reward,
        "spawn_interval": spawn_interval,
    }


class ProfileData:
    """Persistent player profile (uses browser localStorage on Web, save_data.json on PC)."""

    STORAGE_KEY = "shadow_realm_save_v1"

    def __init__(self, save_path):
        self.save_path = save_path
        self.player_name = ""
        self.gold = 120
        self.potions = 3
        self.highest_unlocked_level = 1
        self.completed_levels = set()
        self.active_hero = "hero_1"
        self.total_kills = 0
        self.heroes = {
            key: {"level": 1, "weapon_lv": 1, "armour_lv": 1}
            for key in CLASS_DATA
        }
        self.load()

    def has_profile(self):
        return bool(self.player_name.strip())

    def _read_raw_json(self):
        if sys.platform == "emscripten":
            try:
                import platform
                raw = platform.window.localStorage.getItem(self.STORAGE_KEY)
                if raw:
                    return json.loads(str(raw))
            except Exception:
                pass
            return None

        if not os.path.isfile(self.save_path):
            return None
        try:
            with open(self.save_path, "r", encoding="utf-8") as fh:
                return json.load(fh)
        except (OSError, ValueError, TypeError):
            return None

    def _write_raw_json(self, payload):
        text = json.dumps(payload, indent=2)
        if sys.platform == "emscripten":
            try:
                import platform
                platform.window.localStorage.setItem(self.STORAGE_KEY, text)
            except Exception:
                pass
            return

        try:
            with open(self.save_path, "w", encoding="utf-8") as fh:
                fh.write(text)
        except OSError as err:
            print(f"Could not save profile: {err}")

    def load(self):
        data = self._read_raw_json()
        if not data:
            return

        self.player_name = str(data.get("player_name", ""))[:18]
        self.gold = max(0, int(data.get("gold", 120)))
        self.potions = max(0, min(9, int(data.get("potions", 3))))
        self.highest_unlocked_level = max(1, min(100, int(data.get("highest_unlocked_level", 1))))
        self.completed_levels = {
            int(lv) for lv in data.get("completed_levels", [])
            if 1 <= int(lv) <= 100
        }
        active = str(data.get("active_hero", "hero_1"))
        self.active_hero = active if active in ("hero_1","hero_2","hero_3","hero_4","hero_5","hero_6") else "hero_1"
        self.total_kills = max(0, int(data.get("total_kills", 0)))

        saved_heroes = data.get("heroes", {})
        for key in CLASS_DATA:
            entry = saved_heroes.get(key, {})
            self.heroes[key] = {
                "level": max(1, int(entry.get("level", 1))),
                "weapon_lv": max(1, int(entry.get("weapon_lv", 1))),
                "armour_lv": max(1, int(entry.get("armour_lv", 1))),
            }

    def save(self):
        payload = {
            "player_name": self.player_name,
            "gold": self.gold,
            "potions": self.potions,
            "highest_unlocked_level": self.highest_unlocked_level,
            "completed_levels": sorted(self.completed_levels),
            "active_hero": self.active_hero,
            "total_kills": self.total_kills,
            "heroes": self.heroes,
        }
        self._write_raw_json(payload)

    def set_player_name(self, name):
        self.player_name = name.strip()[:18]
        self.save()

    def select_hero(self, hero_key):
        if hero_key in CLASS_DATA:
            self.active_hero = hero_key
            self.save()

    def get_hero_stats(self, hero_key=None):
        key = hero_key or self.active_hero
        base = CLASS_DATA[key]
        prog = self.heroes[key]

        lv = prog["level"]
        w_lv = prog["weapon_lv"]
        a_lv = prog["armour_lv"]

        max_hp = base["health"] + (lv - 1) * 14 + (a_lv - 1) * 28
        strength = base["strength"] + (lv - 1) * 3 + (w_lv - 1) * 6
        defense = base["defense"] + (lv - 1) * 1 + (a_lv - 1) * 4
        speed = base["speed"] + min(65, (lv - 1) * 2)
        crit_chance = min(0.55, 0.08 + (w_lv - 1) * 0.035)
        power_rating = int(max_hp * 1.1 + strength * 8 + defense * 10 + speed * 0.4 + crit_chance * 250)

        w_maxed = w_lv >= MAX_WEAPON_LV
        a_maxed = a_lv >= MAX_ARMOUR_LV

        return {
            "hero_key": key,
            "display": base["display"],
            "role": base["role"],
            "level": lv,
            "weapon_lv": w_lv,
            "armour_lv": a_lv,
            "max_weapon_lv": MAX_WEAPON_LV,
            "max_armour_lv": MAX_ARMOUR_LV,
            "weapon_maxed": w_maxed,
            "armour_maxed": a_maxed,
            "fully_maxed": (w_maxed and a_maxed),
            "boss_ward_mult": get_boss_ward_multiplier(w_lv, a_lv),
            "weapon_icon_idx": get_gear_icon_index(w_lv),
            "armour_icon_idx": get_gear_icon_index(a_lv),
            "weapon_name": get_weapon_name(w_lv),
            "armour_name": get_armour_name(a_lv),
            "weapon_cost": get_weapon_upgrade_cost(w_lv),
            "armour_cost": get_armour_upgrade_cost(a_lv),
            "max_health": max_hp,
            "strength": strength,
            "defense": defense,
            "speed": speed,
            "crit_chance": crit_chance,
            "power": power_rating,
            "special_name": base["special_name"],
            "ult_name": base["ult_name"],
        }

    def upgrade_weapon(self, hero_key=None):
        key = hero_key or self.active_hero
        w_lv = self.heroes[key]["weapon_lv"]
        if w_lv >= MAX_WEAPON_LV:
            return False, f"Weapon is already MAXED (Lv.{MAX_WEAPON_LV}/{MAX_WEAPON_LV})!"
        cost = get_weapon_upgrade_cost(w_lv)
        if self.gold < cost:
            return False, "Not enough gold!"
        self.gold -= cost
        self.heroes[key]["weapon_lv"] = min(MAX_WEAPON_LV, w_lv + 1)
        new_lv = self.heroes[key]["weapon_lv"]
        self.save()
        if new_lv >= MAX_WEAPON_LV:
            return True, f"WEAPON MAXED OUT! ({WEAPON_TIERS[-1]})"
        return True, f"Weapon upgraded to Lv.{new_lv}/{MAX_WEAPON_LV}!"

    def upgrade_armour(self, hero_key=None):
        key = hero_key or self.active_hero
        a_lv = self.heroes[key]["armour_lv"]
        if a_lv >= MAX_ARMOUR_LV:
            return False, f"Armour is already MAXED (Lv.{MAX_ARMOUR_LV}/{MAX_ARMOUR_LV})!"
        cost = get_armour_upgrade_cost(a_lv)
        if self.gold < cost:
            return False, "Not enough gold!"
        self.gold -= cost
        self.heroes[key]["armour_lv"] = min(MAX_ARMOUR_LV, a_lv + 1)
        new_lv = self.heroes[key]["armour_lv"]
        self.save()
        if new_lv >= MAX_ARMOUR_LV:
            return True, f"ARMOUR MAXED OUT! ({ARMOUR_TIERS[-1]})"
        return True, f"Armour upgraded to Lv.{new_lv}/{MAX_ARMOUR_LV}!"

    def buy_potion(self, cost=40):
        if self.potions >= 9:
            return False, "Potion bag is full (max 9)!"
        if self.gold < cost:
            return False, "Not enough gold!"
        self.gold -= cost
        self.potions += 1
        self.save()
        return True, "Bought +1 Health Potion!"

    def record_level_victory(self, level_num, hero_key, kills_in_level, battle_gold):
        cfg = get_level_config(level_num)
        first_clear = level_num not in self.completed_levels
        clear_bonus = cfg["gold_reward"] if first_clear else int(cfg["gold_reward"] * 0.65)
        total_gold = clear_bonus + battle_gold

        old_lv = self.heroes[hero_key]["level"]
        self.heroes[hero_key]["level"] += 1
        new_lv = self.heroes[hero_key]["level"]

        self.gold += total_gold
        self.total_kills += kills_in_level
        self.completed_levels.add(level_num)
        if level_num >= self.highest_unlocked_level and level_num < 100:
            self.highest_unlocked_level = level_num + 1

        if self.potions < 3:
            self.potions = 3

        self.save()
        return {
            "level": level_num,
            "first_clear": first_clear,
            "gold_earned": total_gold,
            "old_hero_lv": old_lv,
            "new_hero_lv": new_lv,
            "unlocked_next": min(100, level_num + 1) if level_num < 100 else None,
        }


class Projectile:
    def __init__(self, x, y, vx, vy, damage, knockback, max_range,
                 color=(150, 80, 255), piercing=False, from_enemy=False, from_boss=False):
        self.x = float(x)
        self.y = float(y)
        self.vx = float(vx)
        self.vy = float(vy)
        self.facing = 1 if vx >= 0 else -1
        self.damage = int(damage)
        self.knockback = float(knockback)
        self.traveled = 0.0
        self.max_range = float(max_range)
        self.color = color
        self.piercing = piercing
        self.from_enemy = from_enemy
        self.from_boss = from_boss
        self.hit_ids = set()
        self.trail = []
        self.alive = True

    def update(self, dt):
        self.trail.append((self.x, self.y, 0.16))
        self.trail = [(tx, ty, t - dt) for tx, ty, t in self.trail if t - dt > 0]
        dx = self.vx * dt
        dy = self.vy * dt
        self.x += dx
        self.y += dy
        self.traveled += math.hypot(dx, dy)
        if self.traveled >= self.max_range:
            self.alive = False


class FloatingText:
    def __init__(self, x, y, text, color=(255, 225, 115), duration=0.85):
        self.x = float(x)
        self.y = float(y)
        self.text = str(text)
        self.color = color
        self.duration = float(duration)
        self.timer = float(duration)

    @property
    def alive(self):
        return self.timer > 0.0

    def update(self, dt):
        self.timer = max(0.0, self.timer - dt)
        self.y -= 42.0 * dt


class VfxBurst:
    def __init__(self, x, y, kind="hit", scale=1.0):
        self.x = float(x)
        self.y = float(y)
        self.kind = kind
        self.scale = float(scale)
        self.anim_timer = 0.0
        self.duration = 0.44 if kind == "big" else 0.28

    @property
    def alive(self):
        return self.anim_timer < self.duration

    def update(self, dt):
        self.anim_timer += dt


class Player:
    def __init__(self, name, character_class, hero_stats=None, potions=3):
        base = CLASS_DATA[character_class]
        stats = hero_stats or {
            "level": 1,
            "weapon_lv": 1,
            "armour_lv": 1,
            "max_health": base["health"],
            "strength": base["strength"],
            "defense": base["defense"],
            "speed": base["speed"],
            "crit_chance": 0.08,
        }

        self.name = name
        self.character_class = character_class
        self.display_title = base["display"]
        self.attack_style = base["attack_style"]
        self.weapon_kind = base.get("weapon_kind", "greatsword")

        self.level = stats["level"]
        self.weapon_lv = stats["weapon_lv"]
        self.armour_lv = stats["armour_lv"]
        self.max_health = stats["max_health"]
        self.health = stats["max_health"]
        self.strength = stats["strength"]
        self.defense = stats["defense"]
        self.speed = stats["speed"]
        self.crit_chance = stats["crit_chance"]

        self.attack_range = base["attack_range"]
        self.attack_multiplier = base["attack_multiplier"]
        self.attack_cooldown = base["attack_cooldown"]
        self.attack_timer = 0.0
        self.attack_animation = 0.0
        self.attack_duration = 0.38
        self.last_heavy = False
        self.last_attack_kind = "light"

        self.special_name = base["special_name"]
        self.special_cooldown = base["special_cd"]
        self.special_multiplier = base["special_mult"]
        self.special_timer = 0.0

        self.ult_name = base["ult_name"]
        self.ult_cooldown = base["ult_cd"]
        self.ult_multiplier = base["ult_mult"]
        self.ult_timer = 0.0

        # Tactical playstyle systems: Dodge (i-frames), Guard/Parry, Combo & Counter-Strike
        self.dodge_timer = 0.0
        self.dodge_cooldown = 0.0
        self.dodge_vx = 0.0
        self.dodge_vy = 0.0
        self.perfect_dodge_claimed = False

        self.guard_timer = 0.0
        self.parry_window = 0.0
        self.guard_cooldown = 0.0

        self.counter_buff_timer = 0.0
        self.combo_count = 0
        self.combo_timer = 0.0

        self.dash_timer = 0.0
        self.dash_speed = 560.0
        self.afterimages = []

        self.potions = potions
        self.heal_effect_timer = 0.0
        self.heal_effect_duration = 0.85
        self.last_heal_amount = 0
        self.hurt_flash = 0.0

        self.x = 210.0
        self.y = 330.0
        self.width = 110
        self.height = 140
        self.facing = 1
        self.is_moving = False
        self.walk_timer = 0.0

        self.kills = 0
        self.gold_earned = 0
        self.alive = True

    @property
    def foot_y(self):
        return self.y + self.height

    @property
    def is_fully_maxed(self):
        return self.weapon_lv >= MAX_WEAPON_LV and self.armour_lv >= MAX_ARMOUR_LV

    @property
    def boss_ward_mult(self):
        return get_boss_ward_multiplier(self.weapon_lv, self.armour_lv)

    @property
    def combo_multiplier(self):
        if self.combo_count >= 18:
            return 1.50
        if self.combo_count >= 10:
            return 1.30
        if self.combo_count >= 5:
            return 1.15
        return 1.00

    def register_combo_hit(self):
        self.combo_count += 1
        self.combo_timer = 4.2

    def trigger_dodge(self, dx, dy):
        if not self.alive or self.dodge_cooldown > 0 or self.dodge_timer > 0:
            return False
        if dx == 0 and dy == 0:
            dx = float(self.facing)
        length = max(1.0, math.hypot(dx, dy))
        self.dodge_vx = (dx / length) * 680.0
        self.dodge_vy = (dy / length) * 460.0
        self.dodge_timer = 0.26
        self.dodge_cooldown = 1.05
        self.perfect_dodge_claimed = False
        self.guard_timer = 0.0
        self.parry_window = 0.0
        if dx < -0.1:
            self.facing = -1
        elif dx > 0.1:
            self.facing = 1
        return True

    def trigger_guard(self):
        if not self.alive or self.guard_cooldown > 0 or self.dodge_timer > 0:
            return False
        self.guard_timer = 0.44
        self.parry_window = 0.21
        self.guard_cooldown = 1.20
        return True

    def roll_damage(self, raw_damage, flank=False):
        mult = self.combo_multiplier * (1.30 if flank else 1.0)
        guaranteed_crit = False
        if self.counter_buff_timer > 0:
            mult *= 1.45
            guaranteed_crit = True
            self.counter_buff_timer = 0.0
        is_crit = guaranteed_crit or (random.random() < self.crit_chance)
        dmg = int(raw_damage * mult * (1.65 if is_crit else 1.0))
        return max(1, dmg), is_crit

    def move(self, dx, dy, dt, screen_width, screen_height):
        if self.dodge_timer > 0:
            self.is_moving = True
            return
        self.is_moving = (dx != 0 or dy != 0)
        if self.is_moving:
            self.walk_timer += dt
            move_mult = 0.45 if self.guard_timer > 0 else 1.0
            self.x += dx * self.speed * move_mult * dt
            self.y += dy * self.speed * move_mult * dt
            self.x = max(0, min(self.x, screen_width - self.width))
            self.y = max(150, min(self.y, screen_height - self.height - 35))
            if dx < 0:
                self.facing = -1
            elif dx > 0:
                self.facing = 1
        else:
            self.walk_timer = 0.0

    def update_timers(self, dt, screen_width=1000, screen_height=600):
        self.attack_timer = max(0.0, self.attack_timer - dt)
        self.attack_animation = max(0.0, self.attack_animation - dt)
        self.heal_effect_timer = max(0.0, self.heal_effect_timer - dt)
        self.hurt_flash = max(0.0, self.hurt_flash - dt)
        self.special_timer = max(0.0, self.special_timer - dt)
        self.ult_timer = max(0.0, self.ult_timer - dt)

        self.dodge_cooldown = max(0.0, self.dodge_cooldown - dt)
        self.guard_timer = max(0.0, self.guard_timer - dt)
        self.parry_window = max(0.0, self.parry_window - dt)
        self.guard_cooldown = max(0.0, self.guard_cooldown - dt)
        self.counter_buff_timer = max(0.0, self.counter_buff_timer - dt)

        if self.combo_timer > 0:
            self.combo_timer = max(0.0, self.combo_timer - dt)
            if self.combo_timer <= 0:
                self.combo_count = 0

        if self.dodge_timer > 0:
            self.dodge_timer = max(0.0, self.dodge_timer - dt)
            self.x = max(0, min(self.x + self.dodge_vx * dt, screen_width - self.width))
            self.y = max(150, min(self.y + self.dodge_vy * dt, screen_height - self.height - 35))
            self.afterimages.append((self.x, self.y, self.facing, 0.26))
        elif self.dash_timer > 0:
            self.dash_timer = max(0.0, self.dash_timer - dt)
            self.x = max(0, min(self.x + self.facing * self.dash_speed * dt, screen_width - self.width))
            self.afterimages.append((self.x, self.y, self.facing, 0.24))

        self.afterimages = [
            (gx, gy, gface, gtimer - dt)
            for gx, gy, gface, gtimer in self.afterimages
            if gtimer - dt > 0
        ]

    def take_damage(self, amount, from_boss=False):
        """Returns (actual_damage, outcome) where outcome is 'hit'|'dodged'|'parried'|'guarded'."""
        if self.dodge_timer > 0:
            if not self.perfect_dodge_claimed:
                self.perfect_dodge_claimed = True
                self.counter_buff_timer = 2.6
                return 0, "perfect_dodge"
            return 0, "dodged"

        if self.parry_window > 0:
            self.parry_window = 0.0
            self.guard_timer = 0.0
            self.guard_cooldown = 0.45
            self.counter_buff_timer = 2.8
            return 0, "parried"

        raw = float(amount)
        # Bosses pierce unmaxed armour heavily, thinning survival chances until armour is Lv.10/10
        if from_boss and self.armour_lv < MAX_ARMOUR_LV:
            raw *= 1.45

        if self.guard_timer > 0:
            raw *= 0.35
            actual_damage = max(1, int(raw - self.defense * 0.85))
            self.health = max(0, self.health - actual_damage)
            if self.health <= 0:
                self.alive = False
            return actual_damage, "guarded"

        actual_damage = max(1, int(raw - self.defense * 0.80))
        self.health = max(0, self.health - actual_damage)
        self.hurt_flash = 0.20
        self.combo_count = 0
        self.combo_timer = 0.0
        if self.health <= 0:
            self.alive = False
        return actual_damage, "hit"

    def heal(self, amount):
        before = self.health
        self.health = min(self.max_health, self.health + int(amount))
        return self.health - before

    def use_potion(self):
        if not self.alive or self.potions <= 0 or self.health >= self.max_health:
            return 0
        self.potions -= 1
        heal_amount = max(30, int(self.max_health * 0.45))
        gained = self.heal(heal_amount)
        self.last_heal_amount = gained
        self.heal_effect_duration = 0.85
        self.heal_effect_timer = 0.85
        return gained

    def reward_kill(self, gold_bonus=10):
        self.kills += 1
        self.gold_earned += gold_bonus
        self.heal(max(3, int(self.max_health * 0.03)))


class Goblin:
    def __init__(self, x, y, kind="moss", max_health=None, speed=None,
                 damage=None, abilities=None, custom_label=None, level_num=1):
        cfg = MONSTER_TYPES.get(kind, MONSTER_TYPES["moss"])
        self.x = float(x)
        self.y = float(y)
        self.kind = kind
        self.label = custom_label or cfg["label"]
        self.tier = cfg["tier"]
        self.level_num = int(level_num)
        self.width = cfg["width"]
        self.height = cfg["height"]
        self.gold_reward = cfg["gold"]
        self.telegraph_duration = cfg["telegraph"]

        self.abilities = set(abilities or [])
        self.shielded = "shield" in self.abilities
        self.enraged = False

        # Pack flanking angle offset so multiple enemies surround instead of stacking
        self.flank_offset_y = random.uniform(-48.0, 48.0)

        # Parry stun timer
        self.stun_timer = 0.0

        # Boss active Defend state
        self.defending = False
        self.defend_timer = 0.0
        self.defend_cooldown_base = max(4.2, 8.2 - self.level_num * 0.05)
        self.defend_cooldown = random.uniform(2.2, 3.8)

        # Boss Teleport state
        self.teleport_cooldown_base = max(3.0, 6.2 - self.level_num * 0.045)
        self.teleport_cooldown = random.uniform(2.6, 4.2)
        self.teleport_windup = 0.0
        self.teleport_target = None

        self.max_health = max_health if max_health is not None else cfg["hp"]
        self.health = self.max_health
        lo, hi = cfg["speed"]
        self.base_speed = speed if speed is not None else random.randint(lo, hi)
        self.speed = self.base_speed
        self.base_damage = damage if damage is not None else cfg["damage"]
        self.damage = self.base_damage

        self.attack_cooldown = max(0.75, (1.18 if self.tier == "boss" else 1.02) - self.level_num * 0.004)
        self.attack_timer = random.uniform(0.1, 0.45)
        self.attack_anim_timer = 0.0
        self.telegraph_timer = 0.0

        self.ability_timer = random.uniform(1.8, 3.2)
        self.summon_timer = 6.2
        self.dash_timer = 0.0
        self.dash_vx = 0.0
        self.dash_vy = 0.0

        self.facing = -1
        self.state = "walk"
        self.alive = True
        self.hit_flash = 0.0

    @property
    def center(self):
        return (self.x + self.width / 2, self.y + self.height / 2)

    @property
    def foot_y(self):
        return self.y + self.height

    def ability_tag(self):
        if not self.abilities:
            return ""
        order = ("teleport", "defend", "bolt", "dash", "shield", "enrage", "regen", "summon")
        names = [ab.upper() for ab in order if ab in self.abilities]
        limit = 3 if self.tier == "boss" else 2
        return " | ".join(names[:limit])

    def _pick_teleport_target(self, player, arena_w, arena_h):
        player_cx = player.x + player.width / 2
        player_cy = player.y + player.height / 2
        min_x = 30.0
        max_x = max(min_x, float(arena_w - self.width - 30))
        min_y = 160.0
        max_y = max(min_y, float(arena_h - self.height - 40))

        flank_side = -1 if player.facing > 0 else 1
        for _ in range(8):
            dist = random.uniform(165.0, 290.0)
            angle = random.uniform(-0.75, 0.75) + (0.0 if flank_side > 0 else math.pi)
            tx = player_cx + math.cos(angle) * dist - self.width / 2
            ty = player_cy + math.sin(angle) * dist * 0.55 - self.height / 2
            tx = max(min_x, min(max_x, tx))
            ty = max(min_y, min(max_y, ty))
            if math.hypot((tx + self.width / 2) - player_cx, (ty + self.height / 2) - player_cy) >= 130.0:
                return (tx, ty)
        return (
            max(min_x, min(max_x, player_cx + flank_side * 220.0 - self.width / 2)),
            max(min_y, min(max_y, player_cy - self.height / 2)),
        )

    def update(self, player, dt, world_callbacks=None, arena_size=(1000, 600)):
        self.attack_timer = max(0.0, self.attack_timer - dt)
        self.attack_anim_timer = max(0.0, self.attack_anim_timer - dt)
        self.hit_flash = max(0.0, self.hit_flash - dt)
        self.ability_timer = max(0.0, self.ability_timer - dt)
        self.defend_cooldown = max(0.0, self.defend_cooldown - dt)
        self.teleport_cooldown = max(0.0, self.teleport_cooldown - dt)

        if self.stun_timer > 0:
            self.stun_timer = max(0.0, self.stun_timer - dt)
            self.telegraph_timer = 0.0
            self.state = "hurt"
            return

        if "regen" in self.abilities and self.alive and self.health < self.max_health:
            self.health = min(self.max_health, self.health + self.max_health * 0.025 * dt)

        if "enrage" in self.abilities and not self.enraged and self.health <= self.max_health * 0.45:
            self.enraged = True
            self.speed = int(self.base_speed * 1.35)
            self.damage = int(self.base_damage * 1.28)
            if world_callbacks and "on_enrage" in world_callbacks:
                world_callbacks["on_enrage"](self)

        player_cx = player.x + player.width / 2
        player_cy = player.y + player.height / 2
        enemy_cx, enemy_cy = self.center
        dx = player_cx - enemy_cx
        dy = player_cy - enemy_cy
        distance = math.hypot(dx, dy)

        if dx < 0:
            self.facing = -1
        elif dx > 0:
            self.facing = 1

        if self.defending:
            self.defend_timer -= dt
            if self.defend_timer <= 0:
                self.defending = False
                self.defend_timer = 0.0

        if self.teleport_windup > 0:
            self.teleport_windup -= dt
            self.state = "teleport"
            if self.teleport_windup <= 0:
                self.teleport_windup = 0.0
                if self.teleport_target is not None:
                    self.x, self.y = self.teleport_target
                    self.teleport_target = None
                self.teleport_cooldown = self.teleport_cooldown_base
                self.attack_timer = min(self.attack_timer, 0.30)
                if world_callbacks and "on_teleport_done" in world_callbacks:
                    world_callbacks["on_teleport_done"](self)
            return

        if self.dash_timer > 0:
            self.dash_timer = max(0.0, self.dash_timer - dt)
            self.x += self.dash_vx * dt
            self.y += self.dash_vy * dt
            self.state = "attack"
            return

        if (
            "defend" in self.abilities
            and not self.defending
            and self.defend_cooldown <= 0
            and self.telegraph_timer <= 0
        ):
            self.defending = True
            self.defend_timer = min(3.2, 2.3 + self.level_num * 0.015)
            self.defend_cooldown = self.defend_cooldown_base
            self.state = "defend"
            if world_callbacks and "on_defend" in world_callbacks:
                world_callbacks["on_defend"](self)

        if (
            "teleport" in self.abilities
            and not self.defending
            and self.teleport_cooldown <= 0
            and self.telegraph_timer <= 0
        ):
            self.teleport_target = self._pick_teleport_target(player, arena_size[0], arena_size[1])
            self.teleport_windup = 0.44
            self.state = "teleport"
            if world_callbacks and "on_teleport_start" in world_callbacks:
                world_callbacks["on_teleport_start"](self)
            return

        if "summon" in self.abilities and self.tier == "boss":
            self.summon_timer -= dt
            if self.summon_timer <= 0:
                self.summon_timer = 7.2
                if world_callbacks and "on_summon" in world_callbacks:
                    world_callbacks["on_summon"](self)

        if self.ability_timer <= 0 and distance > 115:
            if "bolt" in self.abilities and distance < 540:
                self.ability_timer = 2.8 if self.tier == "boss" else 3.6
                self.attack_anim_timer = 0.45
                self.state = "attack"
                if world_callbacks and "on_cast_bolt" in world_callbacks:
                    world_callbacks["on_cast_bolt"](self, dx, dy)
                return
            elif "dash" in self.abilities and distance < 360:
                self.ability_timer = 3.4
                length = max(distance, 1.0)
                self.dash_vx = (dx / length) * 365.0
                self.dash_vy = (dy / length) * 215.0
                self.dash_timer = 0.28
                self.state = "attack"
                return

        reach = 126 if self.tier in ("boss", "bruiser") else 82
        stop_dist = 94 if self.tier in ("boss", "bruiser") else 68

        if self.telegraph_timer > 0:
            self.telegraph_timer -= dt
            self.state = "attack"
            if self.telegraph_timer <= 0 and distance <= reach + 30:
                dealt, outcome = player.take_damage(self.damage, from_boss=(self.tier == "boss"))
                if outcome == "parried":
                    self.stun_timer = 1.35
                    self.defending = False
                if world_callbacks and "on_player_attack_resolved" in world_callbacks:
                    world_callbacks["on_player_attack_resolved"](self, player_cx, player_cy, dealt, outcome)
                self.attack_timer = self.attack_cooldown
                self.attack_anim_timer = 0.52
            return

        if distance > stop_dist:
            # Subtle pack-flanking offset when closing in so enemies surround the hero
            target_y = player_cy + (self.flank_offset_y if distance > 110 else 0.0)
            move_dy = target_y - enemy_cy
            length = max(math.hypot(dx, move_dy), 1.0)
            move_mult = 0.45 if self.defending else 1.0
            self.x += (dx / length) * self.speed * move_mult * dt
            self.y += (move_dy / length) * self.speed * move_mult * dt
            self.y = max(145.0, min(self.y, arena_size[1] - self.height - 32.0))
            if self.attack_anim_timer <= 0:
                self.state = "defend" if self.defending else "walk"

        if distance <= reach and self.attack_timer <= 0:
            self.telegraph_timer = self.telegraph_duration
            self.state = "attack"
        elif self.attack_anim_timer <= 0 and distance <= stop_dist:
            self.state = "defend" if self.defending else "idle"

    def take_damage(self, amount, knockback_x=0, boss_ward_mult=1.0):
        dmg = float(amount)
        warded = False
        if self.tier == "boss" and boss_ward_mult < 0.99:
            dmg *= boss_ward_mult
            warded = True
        if self.shielded:
            dmg *= 0.72
        if self.defending:
            dmg *= 0.18
        if self.stun_timer > 0:
            dmg *= 1.35  # Bonus punish damage while staggered by a Parry!
        dmg = max(1, int(dmg))
        self.health = max(0, self.health - dmg)
        self.hit_flash = 0.14
        kb_scale = 0.05 if self.defending else (0.20 if self.tier in ("boss", "bruiser") else 1.0)
        self.x += knockback_x * kb_scale
        if self.health <= 0:
            self.alive = False
        return dmg, warded


class CombatWorld:
    def __init__(self, screen_width, screen_height, level_num=1):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.level_num = max(1, min(100, int(level_num)))
        self.cfg = get_level_config(self.level_num)

        self.enemies = []
        self.projectiles = []
        self.floating_texts = []
        self.vfx_bursts = []
        self.events = []

        self.total_enemies = self.cfg["total_enemies"]
        self.remaining_to_spawn = self.total_enemies
        self.defeated_count = 0
        self.boss_spawned = False

        self.spawn_timer = 0.55
        self.spawn_interval = self.cfg["spawn_interval"]
        self.max_enemies = self.cfg["max_concurrent"]

        self.portal_x = screen_width - 115
        self.portal_y = screen_height - 175
        self.portal_flare_timer = 0.0

        self.screen_shake = 0.0
        self.hitstop_timer = 0.0
        self.banner_text = f"LEVEL {self.level_num} - {self.cfg['realm'].upper()}"
        self.banner_timer = 2.4
        self.game_over = False
        self.victory = False

    def emit(self, name):
        self.events.append(name)

    def pop_events(self):
        out = list(self.events)
        self.events.clear()
        return out

    def add_shake(self, amount):
        self.screen_shake = min(14.0, max(self.screen_shake, amount))

    def trigger_banner(self, text, duration=2.2):
        self.banner_text = text
        self.banner_timer = duration

    def _assign_abilities(self, kind, is_boss=False):
        avail = list(self.cfg["abilities"])
        if not avail:
            return []
        chosen = []
        if is_boss:
            for ab in ("teleport", "defend", "bolt", "enrage", "shield", "regen", "summon"):
                if ab in avail and len(chosen) < 4:
                    chosen.append(ab)
            return chosen
        regular_avail = [a for a in avail if a not in ("summon", "teleport", "defend")]
        if not regular_avail:
            return []
        if kind in ("elemental", "shadow_wraith", "banshee_siren") and "bolt" in regular_avail:
            chosen.append("bolt")
        if kind in ("mythic", "shadow_wraith", "banshee_siren") and "dash" in regular_avail:
            chosen.append("dash")
        if kind in ("golem", "bone_ravager", "thorn_dryad") and "shield" in regular_avail:
            chosen.append("shield")
        if not chosen and random.random() < min(0.72, 0.20 + self.level_num * 0.009):
            chosen.append(random.choice(regular_avail))
        return chosen

    def spawn_enemy(self, kind=None, force_boss=False, count_toward_quota=True):
        floor_y = self.screen_height - 125
        enemy_kind = self.cfg["boss_kind"] if force_boss else (kind or random.choice(self.cfg["pool"]))
        base = MONSTER_TYPES.get(enemy_kind, MONSTER_TYPES["moss"])

        hp = int(base["hp"] * self.cfg["hp_mult"] * (self.cfg["boss_hp_mult"] if force_boss else 1.0))
        dmg = int(base["damage"] * self.cfg["dmg_mult"] * (self.cfg["boss_dmg_mult"] if force_boss else 1.0))
        lo, hi = base["speed"]
        spd = int(random.randint(lo, hi) * self.cfg["speed_mult"])
        abilities = self._assign_abilities(enemy_kind, is_boss=force_boss)
        label = self.cfg["boss_name"] if force_boss else base["label"]

        enemy = Goblin(
            self.portal_x - (70 if force_boss else 35),
            floor_y - base["height"] + random.randint(-18, 18),
            kind=enemy_kind,
            max_health=hp,
            speed=spd,
            damage=dmg,
            abilities=abilities,
            custom_label=label,
            level_num=self.level_num,
        )
        enemy.gold_reward = int(base["gold"] * (1.0 + self.level_num * 0.06))
        self.enemies.append(enemy)
        if count_toward_quota:
            self.remaining_to_spawn = max(0, self.remaining_to_spawn - 1)
        self.portal_flare_timer = 0.55

    def _on_cast_bolt(self, enemy, dx, dy):
        ex, ey = enemy.center
        base_ang = math.atan2(dy, dx)
        angles = (-0.24, 0.0, 0.24) if enemy.tier == "boss" else (0.0,)
        speed = 330.0 + min(130.0, self.level_num * 1.4)
        for off in angles:
            ang = base_ang + off
            self.projectiles.append(
                Projectile(
                    ex, ey - 10,
                    math.cos(ang) * speed, math.sin(ang) * speed,
                    damage=max(6, int(enemy.damage * 0.88)),
                    knockback=14,
                    max_range=560,
                    color=(225, 65, 130),
                    from_enemy=True,
                    from_boss=(enemy.tier == "boss"),
                )
            )
        self.emit("attack_light")

    def _on_summon(self, boss):
        if len(self.enemies) < self.max_enemies + 2:
            summon_kind = "banshee_siren" if boss.kind == "boss_gothic_empress" else "bone_ravager"
            self.spawn_enemy(kind=summon_kind, force_boss=False, count_toward_quota=False)
            self.floating_texts.append(FloatingText(boss.center[0], boss.y - 10, "SUMMON!", (220, 120, 255)))

    def _on_defend(self, boss):
        bx, by = boss.center
        self.floating_texts.append(FloatingText(bx, boss.y - 14, "DEFEND!", (105, 225, 255)))
        self.vfx_bursts.append(VfxBurst(bx, by, "hit", 1.15))
        self.emit("special")

    def _on_teleport_start(self, boss):
        bx, by = boss.center
        self.floating_texts.append(FloatingText(bx, boss.y - 14, "BLINK...", (205, 120, 255)))
        self.vfx_bursts.append(VfxBurst(bx, by, "hit", 1.0))

    def _on_teleport_done(self, boss):
        bx, by = boss.center
        self.floating_texts.append(FloatingText(bx, boss.y - 14, "TELEPORT!", (215, 135, 255)))
        self.vfx_bursts.append(VfxBurst(bx, by, "big", 1.15))
        self.add_shake(4.5)
        self.emit("boss")

    def _on_player_attack_resolved(self, attacker, px, py, dealt, outcome):
        if outcome == "perfect_dodge":
            self.floating_texts.append(FloatingText(px, py - 38, "PERFECT DODGE!", (115, 245, 255), 1.05))
            self.hitstop_timer = 0.04
            self.emit("special")
        elif outcome == "dodged":
            self.floating_texts.append(FloatingText(px, py - 28, "DODGED", (145, 220, 255), 0.7))
        elif outcome == "parried":
            self.floating_texts.append(FloatingText(px, py - 40, "PARRY! STUNNED!", (255, 230, 105), 1.15))
            self.vfx_bursts.append(VfxBurst(px, py, "big", 1.1))
            self.hitstop_timer = 0.055
            self.add_shake(5.5)
            self.emit("special")
        elif outcome == "guarded":
            self.floating_texts.append(FloatingText(px, py - 28, f"GUARD -{dealt}", (145, 215, 255), 0.85))
            self.emit("hit")
        else:
            is_pierce = (attacker is not None and attacker.tier == "boss")
            lbl = f"-{dealt}"
            self.floating_texts.append(FloatingText(px, py - 25, lbl, (255, 75, 95)))
            self.vfx_bursts.append(VfxBurst(px, py, "hit", 0.9 if is_pierce else 0.8))
            self.add_shake(7.0 if is_pierce else 5.5)
            self.emit("hurt")

    def update(self, player, dt):
        self.screen_shake = max(0.0, self.screen_shake - dt * 28.0)
        self.portal_flare_timer = max(0.0, self.portal_flare_timer - dt)
        self.banner_timer = max(0.0, self.banner_timer - dt)

        for ft in self.floating_texts:
            ft.update(dt)
        self.floating_texts = [ft for ft in self.floating_texts if ft.alive]

        for burst in self.vfx_bursts:
            burst.update(dt)
        self.vfx_bursts = [b for b in self.vfx_bursts if b.alive]

        if self.hitstop_timer > 0:
            self.hitstop_timer = max(0.0, self.hitstop_timer - dt)
            return

        if not player.alive:
            self.game_over = True
            return

        if self.remaining_to_spawn > 0:
            self.spawn_timer -= dt
            if self.spawn_timer <= 0 and len(self.enemies) < self.max_enemies:
                if self.cfg["is_boss"] and self.remaining_to_spawn == 1 and not self.boss_spawned:
                    self.boss_spawned = True
                    self.spawn_enemy(force_boss=True)
                    if player.is_fully_maxed:
                        self.trigger_banner(f"BOSS: {self.cfg['boss_name'].upper()} - WARD BROKEN!", 2.8)
                    else:
                        self.trigger_banner(f"BOSS: {self.cfg['boss_name'].upper()} [WARDED - MAX GEAR NEEDED!]", 3.2)
                    self.emit("boss")
                else:
                    self.spawn_enemy()
                self.spawn_timer = self.spawn_interval
            elif self.spawn_timer <= 0:
                self.spawn_timer = 0.30

        callbacks = {
            "on_player_attack_resolved": self._on_player_attack_resolved,
            "on_cast_bolt": self._on_cast_bolt,
            "on_summon": self._on_summon,
            "on_defend": self._on_defend,
            "on_teleport_start": self._on_teleport_start,
            "on_teleport_done": self._on_teleport_done,
            "on_enrage": lambda en: self.floating_texts.append(
                FloatingText(en.center[0], en.y - 14, "ENRAGED!", (255, 90, 70))
            ),
        }

        for enemy in self.enemies:
            if enemy.alive:
                enemy.update(player, dt, callbacks, arena_size=(self.screen_width, self.screen_height))

        player_cx = player.x + player.width / 2
        player_cy = player.y + player.height / 2

        for proj in self.projectiles:
            if not proj.alive:
                continue
            proj.update(dt)

            if proj.from_enemy:
                if math.hypot(player_cx - proj.x, player_cy - proj.y) <= 44:
                    dealt, outcome = player.take_damage(proj.damage, from_boss=proj.from_boss)
                    self._on_player_attack_resolved(None, player_cx, player_cy, dealt, outcome)
                    proj.alive = False
                continue

            for enemy in self.enemies:
                if not enemy.alive:
                    continue
                eid = id(enemy)
                if eid in proj.hit_ids:
                    continue
                ex, ey = enemy.center
                if math.hypot(ex - proj.x, ey - proj.y) <= (enemy.width * 0.55 + 22):
                    proj.hit_ids.add(eid)
                    actual, warded = enemy.take_damage(
                        proj.damage,
                        knockback_x=proj.facing * proj.knockback,
                        boss_ward_mult=player.boss_ward_mult,
                    )
                    player.register_combo_hit()
                    if enemy.defending:
                        label = f"GUARD {actual}"
                        txt_col = (120, 225, 255)
                    elif warded:
                        label = f"WARD {actual}"
                        txt_col = (195, 125, 255)
                    else:
                        label = f"{actual}"
                        txt_col = proj.color
                    self.floating_texts.append(FloatingText(ex, ey - 28, label, txt_col))
                    self.vfx_bursts.append(VfxBurst(ex, ey, "big" if actual >= 45 else "hit", 1.0))
                    self.emit("hit")
                    if not proj.piercing:
                        proj.alive = False
                        break

        self.projectiles = [p for p in self.projectiles if p.alive]

        defeated = [g for g in self.enemies if not g.alive]
        for enemy in defeated:
            ex, ey = enemy.center
            is_boss = enemy.tier == "boss"
            self.vfx_bursts.append(VfxBurst(ex, ey, "big", 1.35 if is_boss else 0.95))
            self.floating_texts.append(FloatingText(ex, ey - 10, f"+{enemy.gold_reward}G", (245, 210, 95)))
            self.emit("death")
            if is_boss:
                self.hitstop_timer = 0.06
                self.add_shake(11.0)
            self.defeated_count += 1
            player.reward_kill(gold_bonus=enemy.gold_reward)

        self.enemies = [g for g in self.enemies if g.alive]

        if not player.alive:
            self.game_over = True
        elif self.remaining_to_spawn == 0 and not self.enemies:
            self.victory = True

    def _deal_aoe(self, player, cx, cy, radius, raw_damage, knockback, color=(255, 195, 95), front_only=False):
        hit_any = False
        for enemy in self.enemies:
            if not enemy.alive:
                continue
            ex, ey = enemy.center
            dx = ex - cx
            dy = ey - cy
            if front_only and (dx * player.facing) < -24:
                continue
            if math.hypot(dx, dy) <= radius:
                # Flank/Backstab check: hero is behind the enemy's facing direction
                is_flank = (dx * enemy.facing) > 16
                dmg, is_crit = player.roll_damage(raw_damage, flank=is_flank)
                push = player.facing if front_only else (1 if dx >= 0 else -1)
                actual, warded = enemy.take_damage(
                    dmg,
                    knockback_x=push * knockback,
                    boss_ward_mult=player.boss_ward_mult,
                )
                player.register_combo_hit()
                if enemy.defending:
                    label = f"GUARD {actual}"
                    txt_color = (120, 225, 255)
                elif warded:
                    label = f"WARD {actual}"
                    txt_color = (195, 125, 255)
                elif is_flank:
                    label = f"FLANK {actual}!"
                    txt_color = (120, 255, 195)
                else:
                    label = f"CRIT {actual}!" if is_crit else f"{actual}"
                    txt_color = (255, 235, 95) if is_crit else color
                self.floating_texts.append(FloatingText(ex, ey - 32, label, txt_color))
                self.vfx_bursts.append(VfxBurst(ex, ey, "big", 1.25))
                hit_any = True
        return hit_any

    def player_attack(self, player, heavy=False):
        if player.attack_timer > 0 or not player.alive:
            return False

        duration = 0.50 if heavy else 0.38
        player.attack_timer = player.attack_cooldown * (1.42 if heavy else 1.0)
        player.attack_animation = duration
        player.attack_duration = duration
        player.last_heavy = heavy
        player.last_attack_kind = "heavy" if heavy else "light"
        self.emit("attack_heavy" if heavy else "attack_light")

        player_cx = player.x + player.width / 2
        player_cy = player.y + player.height / 2

        multiplier = player.attack_multiplier * (1.55 if heavy else 1.0)
        raw_damage = max(1, int(player.strength * multiplier))
        knockback = 34 if heavy else 16

        if player.attack_style == "dash":
            player.dash_speed = 560.0
            player.dash_timer = 0.16 if heavy else 0.11

        hit_any = self._deal_aoe(
            player, player_cx, player_cy, player.attack_range, raw_damage, knockback,
            color=(255, 110, 95) if heavy else (255, 225, 115),
            front_only=True,
        )
        if heavy and hit_any:
            self.hitstop_timer = 0.035
        if heavy or hit_any:
            self.add_shake(7.5 if heavy else 3.2)
        return True

    def player_special(self, player):
        if player.special_timer > 0 or not player.alive:
            return False

        player.special_timer = player.special_cooldown
        player.attack_animation = 0.54
        player.attack_duration = 0.54
        player.last_heavy = True
        player.last_attack_kind = "special"
        self.emit("special")

        cx = player.x + player.width / 2
        cy = player.y + player.height / 2
        dmg = max(1, int(player.strength * player.special_multiplier))
        self.trigger_banner(f"{player.special_name.upper()}!", 1.1)

        if player.character_class == "hero_1":
            self._deal_aoe(player, cx, cy, 215, dmg, 42, (255, 210, 90), front_only=False)
            self.vfx_bursts.append(VfxBurst(cx, cy, "big", 1.5))
        elif player.character_class == "hero_2":
            for angle_deg in (-16, 0, 16):
                ang = math.radians(angle_deg)
                speed = 540
                rolled, _ = player.roll_damage(dmg)
                self.projectiles.append(
                    Projectile(cx + player.facing * 40, cy, player.facing * speed * math.cos(ang), speed * math.sin(ang), rolled, 22, 460, (175, 105, 255))
                )
        elif player.character_class == "hero_3":
            player.dash_speed = 920.0
            player.dash_timer = 0.22
            self._deal_aoe(player, cx + player.facing * 70, cy, 225, dmg, 34, (130, 255, 190), front_only=False)
        elif player.character_class == "hero_4":
            self._deal_aoe(player, cx + player.facing * 60, cy, 240, dmg, 52, (255, 165, 70), front_only=False)
            self.vfx_bursts.append(VfxBurst(cx + player.facing * 60, cy + 20, "big", 1.6))
        elif player.character_class == "hero_5":
            player.dash_speed = 820.0
            player.dash_timer = 0.20
            self._deal_aoe(player, cx + player.facing * 50, cy, 225, dmg, 58, (255, 230, 120), front_only=False)
        elif player.character_class == "hero_7":
            player.dash_speed = 860.0
            player.dash_timer = 0.20
            self._deal_aoe(player, cx + player.facing * 65, cy, 235, dmg, 44, (245, 75, 125), front_only=False)
            self.vfx_bursts.append(VfxBurst(cx + player.facing * 65, cy, "big", 1.55))
        elif player.character_class == "hero_8":
            for angle_deg in (-18, 0, 18):
                ang = math.radians(angle_deg)
                speed = 570
                rolled, _ = player.roll_damage(dmg)
                self.projectiles.append(
                    Projectile(cx + player.facing * 38, cy, player.facing * speed * math.cos(ang), speed * math.sin(ang), rolled, 24, 520, (185, 110, 255), piercing=True)
                )
        elif player.character_class == "hero_9":
            player.dash_speed = 880.0
            player.dash_timer = 0.22
            self._deal_aoe(player, cx + player.facing * 60, cy, 245, dmg, 60, (115, 225, 255), front_only=False)
            self.vfx_bursts.append(VfxBurst(cx + player.facing * 60, cy, "big", 1.6))
        else:
            for oy in (-26, 26):
                rolled, _ = player.roll_damage(dmg)
                self.projectiles.append(
                    Projectile(cx + player.facing * 42, cy + oy, player.facing * 610, 0, rolled, 28, 520, (110, 240, 255), piercing=True)
                )

        self.hitstop_timer = 0.04
        self.add_shake(9.0)
        return True

    def player_ultimate(self, player):
        if player.ult_timer > 0 or not player.alive:
            return False

        player.ult_timer = player.ult_cooldown
        player.attack_animation = 0.68
        player.attack_duration = 0.68
        player.last_heavy = True
        player.last_attack_kind = "ult"
        self.emit("ultimate")

        cx = player.x + player.width / 2
        cy = player.y + player.height / 2
        dmg = max(1, int(player.strength * player.ult_multiplier))
        self.trigger_banner(f"ULTIMATE: {player.ult_name.upper()}!", 1.6)

        if player.character_class in ("hero_1", "hero_4", "hero_3"):
            self._deal_aoe(player, cx, cy, 345, dmg, 65, (255, 95, 95), front_only=False)
            self.vfx_bursts.append(VfxBurst(cx, cy, "big", 2.0))
        elif player.character_class == "hero_5":
            gained = player.heal(int(player.max_health * 0.25))
            player.heal_effect_duration = 0.85
            player.heal_effect_timer = 0.85
            if gained > 0:
                self.floating_texts.append(FloatingText(cx, cy - 36, f"+{gained} HP", (80, 235, 130), 1.05))
            self._deal_aoe(player, cx, cy, 325, dmg, 70, (255, 225, 110), front_only=False)
            self.vfx_bursts.append(VfxBurst(cx, cy, "big", 2.0))
        elif player.character_class == "hero_7":
            gained = player.heal(int(player.max_health * 0.20))
            player.heal_effect_duration = 0.85
            player.heal_effect_timer = 0.85
            if gained > 0:
                self.floating_texts.append(FloatingText(cx, cy - 36, f"+{gained} HP", (80, 235, 130), 1.05))
            self._deal_aoe(player, cx, cy, 350, dmg, 68, (245, 75, 125), front_only=False)
            self.vfx_bursts.append(VfxBurst(cx, cy, "big", 2.1))
        elif player.character_class == "hero_8":
            gained = player.heal(int(player.max_health * 0.30))
            player.heal_effect_duration = 0.90
            player.heal_effect_timer = 0.90
            if gained > 0:
                self.floating_texts.append(FloatingText(cx, cy - 36, f"+{gained} HP", (80, 235, 130), 1.1))
            for i in range(6):
                ang = i * (math.tau / 6.0)
                speed = 560
                rolled, _ = player.roll_damage(dmg)
                self.projectiles.append(
                    Projectile(cx, cy, speed * math.cos(ang), speed * math.sin(ang), rolled, 34, 600, (190, 115, 255), piercing=True)
                )
            self.vfx_bursts.append(VfxBurst(cx, cy, "big", 2.0))
        elif player.character_class == "hero_9":
            gained = player.heal(int(player.max_health * 0.25))
            player.heal_effect_duration = 0.85
            player.heal_effect_timer = 0.85
            if gained > 0:
                self.floating_texts.append(FloatingText(cx, cy - 36, f"+{gained} HP", (80, 235, 130), 1.05))
            self._deal_aoe(player, cx, cy, 360, dmg, 74, (115, 225, 255), front_only=False)
            self.vfx_bursts.append(VfxBurst(cx, cy, "big", 2.1))
        elif player.character_class == "hero_2":
            for angle_deg in (-32, -16, 0, 16, 32):
                ang = math.radians(angle_deg)
                speed = 580
                rolled, _ = player.roll_damage(dmg)
                self.projectiles.append(
                    Projectile(cx, cy, player.facing * speed * math.cos(ang), speed * math.sin(ang), rolled, 34, 620, (215, 110, 255), piercing=True)
                )
        else:
            for i in range(6):
                ang = i * (math.tau / 6.0)
                speed = 540
                rolled, _ = player.roll_damage(dmg)
                self.projectiles.append(
                    Projectile(cx, cy, speed * math.cos(ang), speed * math.sin(ang), rolled, 34, 560, (95, 245, 255), piercing=True)
                )

        self.hitstop_timer = 0.065
        self.add_shake(13.0)
        return True