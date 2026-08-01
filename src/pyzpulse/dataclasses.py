'''
Structured dataclasses that model the data exported by PZ Pulse.

These classes provide a typed representation of character info, health,
encumbrance, equipment, needs, skills, and other values surfaced by the
PZ Pulse mod so that Python applications can consume them directly.
'''

from dataclasses import dataclass, fields, is_dataclass
from typing import Optional, Any, ClassVar, Self
from dacite import from_dict
from datetime import timedelta
from functools import lru_cache
from pprint import pformat
import re


def pretty_dataclass(cls=None, /, **kwargs):
    '''
    Extends base @dataclass decorator with additional pretty-printing logic.
    Allows for dataclasses in this module to be dumped directly into repl
    with no additional formatting requirements and be somewhat readable.
    '''
    if cls is None:
        return lambda wrapped_cls: pretty_dataclass(wrapped_cls, **kwargs)

    cls = dataclass(**kwargs)(cls)

    def _format_value(value, level=0):
        indent = "    " * level
        child_indent = "    " * (level + 1)

        if is_dataclass(value) and not isinstance(value, type):
            parts = []
            for field in fields(value):
                formatted = _format_value(getattr(value, field.name), level + 1)
                parts.append(f"{child_indent}{field.name}={formatted}")
            return f"{value.__class__.__name__}(\n" + ",\n".join(parts) + f"\n{indent})"

        if isinstance(value, dict):
            if not value:
                return pformat(value, indent=4, width=88, compact=False)
            rendered = []
            for key, item in value.items():
                rendered.append(f"{child_indent}{pformat(key, indent=4, width=88, compact=False)}: {_format_value(item, level + 1)}")
            return "{\n" + ",\n".join(rendered) + f"\n{indent}}}"

        if isinstance(value, (list, tuple)):
            if not value:
                return pformat(value, indent=4, width=88, compact=False)

            rendered = []
            for item in value:
                rendered.append(f"{child_indent}{_format_value(item, level + 1)}")
            opening = "[" if isinstance(value, list) else "("
            closing = "]" if isinstance(value, list) else ")"
            return opening + "\n" + ",\n".join(rendered) + f"\n{indent}{closing}"

        return pformat(value, indent=4, width=88, compact=False)

    def __str__(self):
        parts = []
        for field in fields(self):
            formatted = _format_value(getattr(self, field.name), 1)
            parts.append(f"    {field.name}={formatted}")
        return f"{cls.__name__}(\n" + ",\n".join(parts) + "\n)"

    cls.__str__ = __str__
    cls.__repr__ = __str__
    return cls

@pretty_dataclass(frozen=True)
class Trait:
    '''
    A character trait.
    
    Attributes:
        label (str):
            The name of the trait
        desc (str):
            The trait's description
        tex (str):
            The trait's icon id or path to icon
    '''
    label: str
    desc: str
    tex: str

@pretty_dataclass(frozen=True)
class Info:
    '''
    Basic character information
    
    Attributes:
        sex (str):
            The character's biological sex
        name (str):
            The character's name
        profession (str):
            The character's profession
        professionTex (str):
            The icon id or path to icon for the character's profession
        weight (int):
            The character's weight, in kg.
        weightTrend (str):
            A string indicating the character's weight change
        weightTrait (str):
            A string indicating if the character is Very Low Weight, Low Weight, High Weight, Very High Weight, or none of these.
        weightTraitTex (str):
            The icon id or path to icon for the character's weightTrait, if any.
        traits (list[Trait]):
            The set of traits currently possessed by the character.
        favWeapon (str):
            The name of the weapon that the character has earned the most kills with.
        zombieKills (int):
            The number of zombies the character has killed.
        timeSurvived (str):
            The raw time string from the game describing the player's survival time.
        timeSurvived_td (datetime.timedelta):
            The survival time of the character as a datetime timedelta object.
    '''
    sex: str
    name: str
    profession: str
    professionTex: str
    weight: int
    weightTrend: str
    traits: list[Trait]
    favWeapon: str
    zombieKills: int
    timeSurvived: str
    weightTrait: str = None
    weightTraitTex: str = None

    __DAY_FACTORS: ClassVar[dict] = {
        "year": 365,
        "month": 30,
        "week": 7,
        "day": 1,
    }

    @property
    @lru_cache(maxsize=1)
    def timeSurvived_td(self: Self):
        '''
        The survival time of the character as a datetime timedelta object.
        '''
        days = 0
        hours = 0

        for value, unit in re.findall(
            r"(\d+)\s*(years?|months?|weeks?|days?|hours?)",
            self.timeSurvived,
            re.IGNORECASE,
        ):
            value: int = int(value)
            unit: str = unit.lower().rstrip("s")

            if unit == "hour":
                hours += value
            else:
                days += value * Info.__DAY_FACTORS[unit]

        return timedelta(days=days, hours=hours)

@pretty_dataclass(frozen=True)
class Encumbrance:
    '''
    Information about the character's carry capacity status.
    
    Attributes:
        load (float):
            Current carry weight in kg.
        max (float):
            Character's maximum carry weight in kg.
        ratio (float):
            The percentage of max carry weight currently being held by the character
        level (int):
            The level of the character's encumbrance debuff
        icon (str):
            The trait's id or path to icon for the character's encumbrance debuff
    '''
    load: float
    max: float
    ratio: float
    level: int
    icon: str  

@pretty_dataclass(frozen=True)
class HealthPartLine:
    '''
    One line of info about a HealthPart
    
    Attributes:
        t (str): The text of the line
        c (str): the JS color code of the line
    '''
    t: str
    c: str

@pretty_dataclass(frozen=True)
class HealthPart:
    '''
    Information about the health of a particular body part.
    
    Attributes:
        name (str):
            The name of the body part
        idx (int):
            The in-game index of the body part
        health (float):
            The health value of the body part
        flags (list[str]):
            The set of flags assigned to the body part
        lines (list[str]):
            Any text descriptors assigned to the body part
    '''
    name: str
    idx: int
    health: float
    flags: list[str]
    lines: list[HealthPartLine]
    
@pretty_dataclass(frozen=True)
class Health:
    '''
    Information about the character's health
    
    Attributes:
        overall (float):
            The character's overall health value
        status (str):
            The status indicator string assigned to the overall health value
        parts (list[HealthPart]):
            Information about the detailed health of each of the character's body parts
    '''
    overall: float
    status: str
    parts: list[HealthPart]

@pretty_dataclass(frozen=True)
class ProtectionPart:
    '''
    Protection values for a specific body part against bites and scratches.

    Attributes:
        name (str):
            The name of the body part.
        idx (int):
            The in-game index of the body part.
        bite (int):
            The protection value against bites.
        scratch (int):
            The protection value against scratches.
    '''
    name: str
    idx: int
    bite: int
    scratch: int

@pretty_dataclass(frozen=True)
class Protection:
    '''
    A collection of protection values for the character's body parts.

    Attributes:
        parts (list[ProtectionPart]):
            The protection breakdown for each body part.
    '''
    parts: list[ProtectionPart]

@pretty_dataclass(frozen=True)
class ClothingItem:
    '''
    Information about a clothing item worn by the character.

    Attributes:
        name (str):
            The name of the clothing item.
        cond (int):
            The item's current condition.
        holes (int):
            The number of holes present in the clothing.
        bite (int):
            The bite protection provided by the clothing.
        scratch (int):
            The scratch protection provided by the clothing.
        insul (int):
            The insulation value of the clothing.
    '''
    name: str
    cond: int
    holes: int
    bite: int
    scratch: int
    insul: int

@pretty_dataclass(frozen=True)
class Clothing:
    '''
    The character's clothing inventory and condition data.

    Attributes:
        items (list[ClothingItem]):
            The set of clothing items currently worn.
    '''
    items: list[ClothingItem]
    
@pretty_dataclass(frozen=True)
class WeaponItem:
    '''
    Information about a weapon in the character's inventory.

    Attributes:
        name (str):
            The name of the weapon.
        tex (str):
            The weapon's icon id or path to its icon.
        ranged (bool):
            Whether the weapon is ranged.
        twoHand (bool):
            Whether the weapon requires two hands.
        cond (int):
            The weapon's current condition.
        broken (bool):
            Whether the weapon is currently broken.
        repaired (int):
            The number of times the weapon has been repaired.
        hasHead (bool):
            Whether the weapon has a separate head or blade component.
        headCond (int):
            The condition of that head component.
        dmgMin (float):
            The minimum damage the weapon can deal.
        dmgMax (float):
            The maximum damage the weapon can deal.
    '''
    name: str
    tex: str
    ranged: bool
    twoHand: bool
    cond: int
    broken: bool
    repaired: int
    dmgMin: float
    dmgMax: float
    hasHead: bool = False
    headCond: int = None

@pretty_dataclass(frozen=True)
class Weapon:
    '''
    Information about the set of weapon(s) currently held by the character.

    Attributes:
        items (list[WeaponItem]):
            The list of weapons associated with the character.
    '''
    items: list[WeaponItem]

@pretty_dataclass(frozen=True)
class QuickloadItem:
    '''
    Information about an item assigned to a hotbar slot.

    Attributes:
        name (str):
            The name of the item.
        tex (str):
            The item's icon id or path to its icon.
        equipped (bool):
            Whether the item is currently equipped.
    '''
    name: str
    tex: str
    equipped: bool

@pretty_dataclass(frozen=True)
class QuickloadSlot:
    '''
    A single hotbar slot mapping a key to an item.

    Attributes:
        key (int):
            The slot key or identifier.
        slot (str):
            The name of the slot.
        item (Optional[QuickloadItem]):
            The item assigned to the slot, if any.
    '''
    key: int
    slot: str
    item: Optional[QuickloadItem] = None

@pretty_dataclass(frozen=True)
class Quickload:
    '''
    The character's configured quick-load items.

    Attributes:
        slots (list[QuickloadSlot]):
            The set of quick-load slots and their assigned items.
    '''
    slots: list[QuickloadSlot]

@pretty_dataclass(frozen=True)
class BodyTempPart:
    '''
    Temperature-related information for a specific body part.

    Attributes:
        name (str):
            The name of the body part.
        idx (int):
            The in-game index of the body part.
        skin (int):
            The current skin temperature value.
        skinC (float):
            The skin temperature in Celsius.
        ins (int):
            The insulation value from 0 to 100 for the part.
        insVal (float):
            The insulation value used for in-game formulas.
    '''
    name: str
    idx: int
    skin: int
    skinC: float
    ins: int
    insVal: float

@pretty_dataclass(frozen=True)
class BodyTemp:
    '''
    The character's core and skin temperature information.

    Attributes:
        core (int):
            The character's core temperature.
        heat (int):
            The character's current heat level.
        parts (list[BodyTempPart]):
            Temperature values for each body part.
    '''
    core: int
    heat: int
    parts: list[BodyTempPart]

@pretty_dataclass(frozen=True)
class Need:
    '''
    A survival need such as hunger, thirst, or fatigue.

    Attributes:
        label (str):
            The name of the need.
        value (int):
            The current value of the need.
        badHigh (bool):
            Whether a high value is detrimental.
        icon (str):
            The icon id or path to the need's icon.
    '''
    label: str
    value: int
    badHigh: bool
    icon: str

@pretty_dataclass(frozen=True)
class Moodle:
    '''
    A moodle effect or status modifier affecting the character.

    Attributes:
        label (str):
            The name of the moodle.
        level (int):
            The current level of the moodle.
        icon (str):
            The icon id or path to the moodle's icon.
        valence (str):
            Whether the moodle is considered "good" or "bad".
    '''
    label: str
    level: int
    icon: str
    valence: str

@pretty_dataclass(frozen=True)
class Skill:
    '''
    A character skill with level, progress, and experience data.

    Attributes:
        name (str):
            The name of the skill.
        level (int):
            The current skill level.
        progress (int):
            The current progress as a percentage from 0 to 100 toward the next level.
        xp (float):
            The amount of experience points earned in the skill.
        xpNext (int):
            The experience required to reach the next level.
    '''

    MAX_SKILL_XP: ClassVar[int] = 32_775
    '''
    The maximum XP that can be earned towards a specific skill. PZ Pulse does not expose
    skill XP counts for skills that are maxed out, so fall back to this default if none is
    provided by PZ Pulse
    '''
    
    name: str
    level: int
    progress: int
    xp: float = 0
    xpNext: int = MAX_SKILL_XP

@pretty_dataclass(frozen=True)
class SkillGroup:
    '''
    A named group of related skills.

    Attributes:
        name (str):
            The name of the skill group.
        skills (list[Skill]):
            The skills contained in the group.
    '''
    name: str
    skills: list[Skill]

@pretty_dataclass(frozen=True)
class Skills:
    '''
    The full set of skill groups and their ordering.

    Attributes:
        order (list[str]):
            The display order of skill groups.
        groups (list[SkillGroup]):
            The skill groups available to the character.
    '''
    order: list[str]
    groups: list[SkillGroup]

    @staticmethod
    def from_dict(order: list[str], groups: dict[str, list[dict[str, Any]]]):
        return Skills(order, [SkillGroup(k, [from_dict(Skill, s) for s in v]) for k, v in groups.items()])

@pretty_dataclass(frozen=True)
class Nutrition:
    '''
    The character's current nutrition values in calories and macros.

    Attributes:
        calories (float):
            The total calorie intake or consumption value.
        carbs (float):
            The carbohydrate value.
        protein (float):
            The protein value.
        fat (float):
            The fat value.
    '''
    calories: float
    carbs: float
    protein: float
    fat: float