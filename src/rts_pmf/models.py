from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional


class QueueMode(str, Enum):
    ONE_V_ONE = "1v1"
    TWO_V_TWO = "2v2"
    THREE_V_THREE = "3v3"

    @property
    def team_size(self) -> int:
        return {
            QueueMode.ONE_V_ONE: 1,
            QueueMode.TWO_V_TWO: 2,
            QueueMode.THREE_V_THREE: 3,
        }[self]


class MapSize(str, Enum):
    ANY = "any"
    SMALL = "small"
    MEDIUM = "medium"
    LARGE = "large"


class RoleIntent(str, Enum):
    MACRO_ANCHOR = "macro_anchor"
    HARASS = "harass"
    AIR_CONTROL = "air_control"
    SUPPORT = "support"
    FLEX = "flex"


@dataclass
class QueueRequest:
    playerId: str
    mode: QueueMode
    partyId: Optional[str]
    region: str
    roleIntent: RoleIntent
    factionPool: List[str]
    mapVetoes: List[str]
    mapSizePreference: MapSize = MapSize.ANY


@dataclass
class MatchSeed:
    mode: QueueMode
    mapId: str
    spawnLayout: str
    objectiveSetId: str
    weatherProfile: str
    rulesChecksum: str


@dataclass
class MapDef:
    mapId: str
    width: int
    height: int
    size: MapSize
    terrainLayers: List[str]
    passabilityGrid: Dict[str, object]
    resourceNodes: List[Dict[str, object]]
    objectiveNodes: List[Dict[str, object]]
    spawnSlots: Dict[str, List[Dict[str, int]]]


@dataclass
class UnitArchetype:
    unitId: str
    role: str
    hp: int
    armorType: str
    weaponProfile: Dict[str, object]
    locomotorProfile: Dict[str, object]
    cost: int
    buildTime: float


@dataclass
class RuntimeCommand:
    tick: int
    playerId: str
    selectedIds: List[str]
    commandType: str
    targetPos: Dict[str, float]
    targetUnitId: Optional[str]
    queue: bool = False


@dataclass
class FrameSnapshot:
    tick: int
    stateHash: str
    resourcesByPlayer: Dict[str, int]
    unitCountsByPlayer: Dict[str, int]
    objectiveOwnership: Dict[str, str]


@dataclass
class DoctrineLoadout:
    doctrineId: str
    perkChoices: List[str]
    cosmeticSetId: str
    version: int


@dataclass
class PostMatchPerformance:
    macroScore: int
    microScore: int
    scoutingScore: int
    teamplayScore: int
    mistakeMarkers: List[str] = field(default_factory=list)

    @property
    def style_xp(self) -> int:
        base = self.macroScore + self.microScore + self.scoutingScore + self.teamplayScore
        penalty = len(self.mistakeMarkers) * 3
        return max(0, base - penalty)


@dataclass
class RivalryRecord:
    opponentTeamId: str
    matchesPlayed: int
    wins: int
    streak: int
    grudgeLevel: int


@dataclass
class SeasonProgress:
    seasonId: str
    rank: str
    divisionPoints: int
    passTier: int
    missionProgress: Dict[str, int]


@dataclass
class EconomyIntegrityPolicy:
    payToWinFlags: List[str]
    blockedItemTypes: List[str]
    auditVersion: str

    def allows_item(
        self,
        *,
        item_type: str,
        modifies_stats: bool,
        modifies_timing: bool,
        modifies_visibility: bool,
        modifies_economy: bool = False,
        modifies_matchmaking: bool = False,
        modifies_pathing: bool = False,
    ) -> bool:
        if item_type in self.blockedItemTypes:
            return False
        if (
            modifies_stats
            or modifies_timing
            or modifies_visibility
            or modifies_economy
            or modifies_matchmaking
            or modifies_pathing
        ):
            return False
        return True


@dataclass
class CosmeticItem:
    itemId: str
    type: str
    factionScope: str
    previewAssets: List[str]
    priceTier: str
    rarity: str


@dataclass
class PlayerProfile:
    player_id: str
    mmr_by_mode: Dict[QueueMode, int]
    role_intent: RoleIntent = RoleIntent.FLEX
    anti_smurf_confidence: float = 0.0


@dataclass
class MatchResult:
    mode: QueueMode
    winning_team: int
    duration_minutes: float
    team_a_player_ids: List[str]
    team_b_player_ids: List[str]


@dataclass
class LockstepTurnCommand:
    matchId: str
    turn: int
    playerId: str
    seq: int
    commandType: str
    payload: Dict[str, object]
    checksum: str = ""


@dataclass
class TurnBundle:
    turn: int
    acceptedCommands: List[Dict[str, object]]
    droppedCommands: List[Dict[str, object]]
    authoritativeHash: str


@dataclass
class MatchRuntimeConfig:
    tickRate: int
    turnMs: int
    commandDelayTurns: int
    rulesChecksum: str
    mapId: str
    weatherProfile: str


@dataclass
class DesyncReport:
    matchId: str
    turn: int
    clientHash: str
    serverHash: str
    divergenceClass: str
    replayRef: str


@dataclass
class ParityScenario:
    scenarioId: str
    inputScript: List[RuntimeCommand]
    expectedWindow: Dict[str, object]
    tolerances: Dict[str, float]


@dataclass
class ParityReport:
    scenarioId: str
    passFail: bool
    driftMetrics: Dict[str, float]
    hashMatches: bool
    notes: str


@dataclass
class SkinModManifest:
    packageId: str
    version: str
    factionScope: str
    unitOverrides: List[Dict[str, object]]
    materialOverrides: List[Dict[str, object]]
    signature: str


@dataclass
class RankedIntegrityEvent:
    matchId: str
    playerId: str
    eventType: str
    confidence: float
    actionTaken: str


@dataclass
class GeneralArtProfile:
    generalId: str
    factionId: str
    portraitStyleId: str
    voicePackId: str
    vfxThemeId: str
    hudAccentId: str
    silhouetteClass: str
    countryId: str
    originCity: str
    voiceDialect: str
    loreArcId: str


@dataclass
class GeneralAbilityDef:
    generalId: str
    abilityId: str
    slot: str
    cooldownSec: float
    energyCost: float
    targetMode: str
    effectTags: List[str]
    counterTags: List[str]


@dataclass
class GeneralUnitDef:
    generalId: str
    unitId: str
    techTier: int
    role: str
    cost: int
    buildTime: float
    counterClass: str


@dataclass
class AssetPackageManifest:
    packageId: str
    licenseClass: str
    sourceType: str
    factionScope: str
    originalityScore: float
    rankedVisualSafe: bool
    proofRef: str = ""


@dataclass
class OnboardingTrackState:
    playerId: str
    trackId: str
    stepId: str
    completion: float
    skillSignals: Dict[str, float]
    completedSteps: List[str] = field(default_factory=list)


@dataclass
class BattlePassSeason:
    seasonId: str
    durationWeeks: int
    freeTrack: List[Dict[str, object]]
    premiumTrack: List[Dict[str, object]]
    loreDrops: List[Dict[str, object]]


@dataclass
class StoreOffer:
    offerId: str
    cosmeticType: str
    factionScope: str
    price: int
    rarity: str
    rotationWindow: str


@dataclass
class IntegrityAuditEvent:
    playerId: str
    matchId: str
    itemId: str
    violationType: str
    actionTaken: str


DEFAULT_ECONOMY_POLICY = EconomyIntegrityPolicy(
    payToWinFlags=[
        "stat_boost",
        "build_speed_boost",
        "resource_multiplier",
        "vision_advantage",
        "combat_dps_bonus",
        "cooldown_reducer",
        "matchmaking_advantage",
        "pathing_advantage",
    ],
    blockedItemTypes=[
        "stat_modifier",
        "combat_perk",
        "timing_booster",
        "vision_hack",
        "economy_multiplier",
        "cooldown_reducer",
        "matchmaking_advantage_token",
        "pathing_modifier",
        "fog_modifier",
        "silhouette_modifier",
    ],
    auditVersion="2026.02.19",
)
