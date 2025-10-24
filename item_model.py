from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional, Union


@dataclass
class Item:
    # Basic identity
    name: str = ""
    source: str = ""
    page: int = 0
    rarity: str = ""

    # Pricing
    value: Optional[float] = None

    # Attunement / flags
    reqAttune: Union[bool, str] = False
    reqAttuneTags: List[Dict[str, Any]] = field(default_factory=list)
    wondrous: bool = False

    # Spell/bonus fields
    bonusSpellAttack: str = ""
    bonusSpellSaveDc: str = ""
    focus: Union[List[Any], bool] = field(default_factory=list)

    # Description / content
    entries: List[Any] = field(default_factory=list)

    # Physical / numeric
    weight: float = 0
    hasFluffImages: bool = False
    baseItem: str = ""
    type: str = ""
    weaponCategory: str = ""
    property: List[str] = field(default_factory=list)
    dmg1: str = ""
    dmgType: str = ""
    bonusWeapon: str = ""
    tier: str = ""
    lootTables: List[str] = field(default_factory=list)

    # Flags / compatibility
    srd: Union[bool, str] = False
    _copy: Dict[str, Any] = field(default_factory=dict)

    # Combat/stats
    bonusAc: str = ""
    bonusSavingThrow: str = ""
    optionalfeatures: List[Any] = field(default_factory=list)
    resist: List[str] = field(default_factory=list)
    ac: Optional[float] = 0
    basicRules: bool = False

    # Recharge / charges
    recharge: str = ""
    rechargeAmount: Union[int, str] = 0
    charges: Union[int, str] = 0

    miscTags: List[str] = field(default_factory=list)
    freeRules2024: bool = False
    reprintedAs: List[str] = field(default_factory=list)
    detail1: str = ""
    tattoo: bool = False
    hasRefs: bool = False
    attachedSpells: List[str] = field(default_factory=list)

    # Vehicle / crew fields
    crew: int = 0
    vehAc: int = 0
    vehHp: int = 0
    vehSpeed: int = 0
    capPassenger: int = 0
    capCargo: int = 0

    conditionImmune: List[str] = field(default_factory=list)
    dmg2: str = ""
    grantsProficiency: bool = False
    additionalSources: List[Dict[str, Any]] = field(default_factory=list)
    additionalEntries: List[Any] = field(default_factory=list)
    modifySpeed: Dict[str, Any] = field(default_factory=dict)
    scfType: str = ""
    curse: bool = False
    ability: Dict[str, Any] = field(default_factory=dict)
    seeAlsoVehicle: List[str] = field(default_factory=list)
    range: str = ""

    # Mixed / optional types
    strength: Union[None, str, int] = ""
    stealth: bool = False
    immune: List[str] = field(default_factory=list)
    vulnerable: List[str] = field(default_factory=list)
    poison: bool = False
    poisonTypes: List[str] = field(default_factory=list)
    sentient: bool = False
    containerCapacity: Dict[str, Any] = field(default_factory=dict)
    packContents: List[Dict[str, Any]] = field(default_factory=list)
    atomicPackContents: bool = False
    bonusWeaponAttack: str = ""
    otherSources: List[Dict[str, Any]] = field(default_factory=list)
    grantsLanguage: bool = False
    staff: bool = False
    age: str = ""
    vehDmgThresh: int = 0
    bonusWeaponDamage: str = ""
    critThreshold: int = 0
    carryingCapacity: int = 0
    speed: int = 0
    ammoType: str = ""

    alias: List[str] = field(default_factory=list)
    seeAlsoDeck: List[str] = field(default_factory=list)
    hasFluff: bool = False
    reqAttuneAlt: str = ""
    reach: int = 0
    bonusProficiencyBonus: str = ""
    firearm: bool = False
    mastery: List[str] = field(default_factory=list)
    bonusSavingThrowConcentration: str = ""
    typeAlt: str = ""
    dexterityMax: Optional[int] = None
    crewMin: int = 0
    crewMax: int = 0
    travelCost: int = 0
    shippingCost: int = 0
    spellScrollLevel: int = 0
    bonusAbilityCheck: str = ""
    weightNote: str = ""

    def to_dict(self) -> Dict[str, Any]:
        """Return a plain dict suitable for JSON serialization or DB insertion."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Item":
        """Create an Item from a dictionary, using defaults for missing keys.

        This does only shallow conversions and trusts the source types for complex
        fields (lists/dicts). It is intentionally minimal.
        """
        # Use dict unpacking: any extra keys will be ignored by the dataclass
        filtered = {}
        for field_name in cls.__dataclass_fields__:
            if field_name in data:
                filtered[field_name] = data[field_name]
        return cls(**filtered)
    
    @classmethod
    def get_fields(cls) -> List[str]:
        """Return a list of all field names in default order"""
        return list(cls.__dataclass_fields__.keys())

    @classmethod
    def get_short_fields(cls) -> List[str]:
        """Return a list of commonly used field names for summary displays."""
        return [
            'name', 'source', 'page', 'rarity', 'type', 'weight', 'value',
            'reqAttune'
        ]