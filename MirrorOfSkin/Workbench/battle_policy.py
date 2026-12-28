"""Offline selection for the workbench's original battle map catalog."""

from dataclasses import dataclass, field, replace
from types import MappingProxyType
from typing import Iterable, Mapping, Optional, Tuple


ORIGINAL = "original"
UNVERIFIED = "UNVERIFIED"
INCOMPATIBLE = "INCOMPATIBLE"
VERIFIED_COMPATIBLE = "VERIFIED_COMPATIBLE"
_COMBAT_TYPES = {"Normal", "Abnormality"}


@dataclass(frozen=True)
class BattleKey:
    mode_id: str
    source_data_path: str
    battle_id: int
    record_index: Optional[int] = None

    def __post_init__(self):
        for value in (self.mode_id, self.source_data_path):
            if not isinstance(value, str) or not value or value.strip() != value:
                raise ValueError("Battle mode and exact source path are required")
        if type(self.battle_id) is not int:
            raise ValueError("Battle ID must be an integer")
        if self.record_index is not None and (
            type(self.record_index) is not int or self.record_index < 0
        ):
            raise ValueError("Record index must be a nonnegative integer")


@dataclass(frozen=True)
class RuleSet:
    """None inherits; ORIGINAL keeps the native map at the selected scope."""

    global_default: Optional[str] = None
    modes: Mapping[str, Optional[str]] = field(default_factory=dict)
    chapters: Mapping[Tuple[str, int], Optional[str]] = field(default_factory=dict)
    battles: Mapping[BattleKey, Optional[str]] = field(default_factory=dict)
    enabled: bool = True
    levels: Mapping[Tuple[str, int], Optional[str]] = field(default_factory=dict)

    def __post_init__(self):
        for name in ("modes", "chapters", "battles", "levels"):
            object.__setattr__(self, name, MappingProxyType(dict(getattr(self, name))))
        if type(self.enabled) is not bool:
            raise ValueError("Rule enable flag must be a boolean")
        if any(not isinstance(mode, str) or not mode for mode in self.modes):
            raise ValueError("Mode rules require mode IDs")
        if any(
            not isinstance(key, tuple) or len(key) != 2
            or not isinstance(key[0], str) or not key[0]
            or type(key[1]) is not int
            for key in (*self.chapters, *self.levels)
        ):
            raise ValueError("Chapter and level rules require a mode and integer ID")
        if any(not isinstance(key, BattleKey) for key in self.battles):
            raise ValueError("Battle rules require composite BattleKey values")
        for setting in (
            self.global_default, *self.modes.values(), *self.chapters.values(),
            *self.battles.values(), *self.levels.values()
        ):
            if setting is not None and (
                not isinstance(setting, str) or not setting or setting.strip() != setting
            ):
                raise ValueError("Use a resource identity, ORIGINAL, or None")


@dataclass(frozen=True)
class Decision:
    battle_key: BattleKey
    wave_index: int
    scope: str
    resource_id: Optional[str]
    original_id: Optional[str]
    status: str
    reason: str
    _approved: bool = field(default=False, init=False, repr=False)

    @property
    def preview_allowed(self) -> bool:
        return self.resource_id is not None and self.status != INCOMPATIBLE

    @property
    def can_apply(self) -> bool:
        return self._approved


@dataclass(frozen=True)
class _Battle:
    key: BattleKey
    ordinary: bool
    stage_id: int
    chapter_ids: Tuple[int, ...]
    originals: Tuple[Optional[str], ...]


# Application uses reviewed evidence maintained with the application code.
# The checked-in R2/R3 results establish asset identity and offline behavior
# only. No build/battle/wave/target/donor combination is approved so far.
_REVIEWED_RUNTIME_PAIRS = frozenset()


class BattlePolicy:
    def __init__(
        self, background_records: Iterable[Mapping], battle_records: Iterable[Mapping],
        *, catalog_revision: Optional[str] = None
    ):
        self._catalog_revision = catalog_revision
        stock_maps = {}
        for row in background_records:
            resource_id = row["identity"]
            if resource_id in stock_maps:
                raise ValueError("Duplicate background resource identity")
            stock_maps[resource_id] = row

        self._battles = {}
        eligible_resources = set()
        exact_keys = set()
        for row in battle_records:
            identity = row["identity"]
            key = BattleKey(
                identity["mode_id"], identity["source_data_path"],
                identity["battle_id"], identity["record_index"]
            )
            if key in exact_keys:
                raise ValueError("Duplicate full battle record key")
            exact_keys.add(key)
            ordinary = (
                row["mode_status"] == "GAME_DATA_VERIFIED"
                and (row["stage_type"] in _COMBAT_TYPES or
                       (row["stage_type"] == "SchemaEnemySet" and key.mode_id == "schema_craft"
                        and bool(identity.get("enemy_set"))))
            )
            originals = []
            for index, wave in enumerate(row["waves"]):
                if wave["wave_index"] != index:
                    raise ValueError("Battle waves must be contiguous from zero")
                reference = wave["map_reference"]
                original_id = None
                if reference is not None:
                    resource = stock_maps.get(reference["stable_id"])
                    if (
                        resource is None
                        or resource["addressables_key"] != reference["key"]
                        or resource["map_preset_id"] != wave["map_preset_id"]
                    ):
                        raise ValueError("Battle wave references an unknown or mismatched map")
                    original_id = reference["stable_id"]
                    if (
                        ordinary
                        and resource["asset_type"] == "GameObject"
                        and resource["asset_role"] == "BattleMapPreset"
                        and resource["referenced_by_static_battle"] is True
                    ):
                        eligible_resources.add(original_id)
                originals.append(original_id)
            if not originals:
                raise ValueError("Battle record must contain at least one wave")
            battle = _Battle(
                key, ordinary, identity["stage_id"], tuple(identity["chapter_ids"]),
                tuple(originals)
            )
            self._battles.setdefault(replace(key, record_index=None), []).append(battle)
        self._resources = frozenset(eligible_resources)

    @property
    def eligible_resources(self) -> frozenset:
        """Identities of original map presets referenced by ordinary battles."""
        return self._resources

    def eligible_battle(self, key: BattleKey) -> bool:
        """Check whether a catalog battle has a known native map in each wave."""
        try:
            battle = self._battle(key)
        except ValueError:
            return False
        return battle.ordinary and None not in battle.originals

    def _battle(self, key: BattleKey) -> _Battle:
        if not isinstance(key, BattleKey):
            raise ValueError("Use a composite BattleKey, including the source path")
        matches = self._battles.get(replace(key, record_index=None), ())
        if key.record_index is not None:
            matches = [battle for battle in matches if battle.key == key]
        if len(matches) != 1:
            if matches:
                raise ValueError("Ambiguous battle key — include the record index")
            raise ValueError("Battle key is absent from this catalog")
        return matches[0]

    def _setting(self, battle: _Battle, rules: RuleSet):
        if not rules.enabled:
            return "native", ORIGINAL, "disabled"
        if not battle.ordinary:
            return "native", ORIGINAL, "unsupported_battle"

        key = battle.key
        base_key = replace(key, record_index=None)
        exact = rules.battles.get(key)
        base = rules.battles.get(base_key)
        if base is not None and len(self._battles[base_key]) != 1:
            return "battle", ORIGINAL, "ambiguous_battle_rule"
        if exact is not None and base is not None and exact != base:
            return "battle", ORIGINAL, "conflicting_battle_rules"
        if exact is not None or base is not None:
            return "battle", exact if exact is not None else base, "selected"

        stage = rules.levels.get((key.mode_id, battle.stage_id))
        if stage is not None:
            return "chapter_or_level", stage, "selected"
        chapter_settings = {
            rules.chapters.get((key.mode_id, chapter_id))
            for chapter_id in battle.chapter_ids
        } - {None}
        if len(chapter_settings) > 1:
            return "chapter_or_level", ORIGINAL, "conflicting_chapter_rules"
        if chapter_settings:
            return "chapter_or_level", chapter_settings.pop(), "selected"

        mode = rules.modes.get(key.mode_id)
        if mode is not None:
            return "mode", mode, "selected"
        if rules.global_default is not None:
            return "global", rules.global_default, "selected"
        return "native", ORIGINAL, "no_override"

    def _decision(self, battle: _Battle, selection, wave_index: int) -> Decision:
        if type(wave_index) is not int or not 0 <= wave_index < len(battle.originals):
            raise ValueError("Wave index is absent from the battle record")
        scope, resource_id, reason = selection
        original_id = battle.originals[wave_index]
        if resource_id == ORIGINAL:
            return Decision(
                battle.key, wave_index, scope, None, original_id, "ORIGINAL",
                "explicit_original" if reason == "selected" else reason
            )
        if resource_id not in self._resources:
            return Decision(
                battle.key, wave_index, scope, None, original_id, INCOMPATIBLE,
                "resource_outside_stock_battle_catalog"
            )
        # A single selection must cover every native wave before it can apply
        # to any of them. A donor matching the native map needs no change.
        if None in battle.originals:
            status, reason = UNVERIFIED, "unresolved_native_wave"
        elif self._catalog_revision and any(
            target != resource_id for target in battle.originals
        ) and all(
            target == resource_id or (
                self._catalog_revision, battle.key, index, target, resource_id
            ) in _REVIEWED_RUNTIME_PAIRS
            for index, target in enumerate(battle.originals)
        ):
            status, reason = VERIFIED_COMPATIBLE, "verified_or_native_match"
        else:
            status, reason = UNVERIFIED, "runtime_compatibility_unverified"
        decision = Decision(
            battle.key, wave_index, scope, resource_id, original_id, status, reason
        )
        if status == VERIFIED_COMPATIBLE and resource_id != original_id:
            object.__setattr__(decision, "_approved", True)
        return decision

    def preview(self, key: BattleKey, rules: RuleSet, wave_index: int = 0) -> Decision:
        battle = self._battle(key)
        return self._decision(battle, self._setting(battle, rules), wave_index)


class BattleSession:
    """Resolve once per battle and retain the choice until restore or end."""

    def __init__(self, policy: BattlePolicy):
        self._policy = policy
        self._battle = None
        self._selection = None
        self._wave_index = 0

    def begin(self, key: BattleKey, rules: RuleSet) -> Decision:
        self._battle = None
        self._selection = None
        self._wave_index = 0
        battle = self._policy._battle(key)
        selection = self._policy._setting(battle, rules)
        first_wave = self._policy._decision(battle, selection, 0)
        self._battle, self._selection = battle, selection
        return first_wave

    def wave(self, wave_index: int) -> Decision:
        if self._battle is None:
            raise ValueError("No active battle")
        try:
            decision = self._policy._decision(self._battle, self._selection, wave_index)
        except ValueError:
            self.restore()
            raise
        self._wave_index = wave_index
        return decision

    def restore(self) -> Optional[Decision]:
        if self._battle is None:
            return None
        self._selection = ("native", ORIGINAL, "restored")
        return self.wave(self._wave_index)

    def end(self) -> Optional[Decision]:
        native = self.restore()
        self._battle, self._selection = None, None
        self._wave_index = 0
        return native
