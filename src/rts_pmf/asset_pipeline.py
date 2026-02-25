from __future__ import annotations

from dataclasses import asdict
from typing import Dict, List

from .models import AssetPackageManifest


ALLOWED_LICENSE_CLASSES = {
    "commercial_marketplace",
    "studio_owned",
    "custom_contracted",
    "cc0_verified",
}

ALLOWED_SOURCE_TYPES = {
    "licensed_base",
    "custom_original",
    "ai_assisted",
}


def manifest_from_payload(payload: Dict[str, object]) -> AssetPackageManifest:
    return AssetPackageManifest(
        packageId=str(payload.get("packageId", "")),
        licenseClass=str(payload.get("licenseClass", "")),
        sourceType=str(payload.get("sourceType", "")),
        factionScope=str(payload.get("factionScope", "global")),
        originalityScore=float(payload.get("originalityScore", 0.0)),
        rankedVisualSafe=bool(payload.get("rankedVisualSafe", False)),
        proofRef=str(payload.get("proofRef", "")),
    )


def validate_manifest(manifest: AssetPackageManifest) -> Dict[str, object]:
    reasons: List[str] = []

    if not manifest.packageId:
        reasons.append("missing_package_id")

    if manifest.licenseClass not in ALLOWED_LICENSE_CLASSES:
        reasons.append("invalid_license_class")

    if manifest.sourceType not in ALLOWED_SOURCE_TYPES:
        reasons.append("invalid_source_type")

    if not 0.0 <= float(manifest.originalityScore) <= 1.0:
        reasons.append("invalid_originality_score")
    elif manifest.originalityScore < 0.72:
        reasons.append("originality_below_threshold")

    if not manifest.rankedVisualSafe:
        reasons.append("not_ranked_visual_safe")

    if manifest.sourceType in {"licensed_base", "ai_assisted"} and not manifest.proofRef:
        reasons.append("missing_license_or_pipeline_proof")

    return {
        "valid": len(reasons) == 0,
        "reasons": reasons,
        "thresholds": {
            "minOriginalityScore": 0.72,
            "rankedVisualSafeRequired": True,
        },
        "manifest": asdict(manifest),
    }


class AssetPackageStore:
    def __init__(self) -> None:
        self._packages: Dict[str, AssetPackageManifest] = {}

    def submit(self, manifest: AssetPackageManifest) -> Dict[str, object]:
        validation = validate_manifest(manifest)
        if not validation["valid"]:
            return {
                "accepted": False,
                "validation": validation,
            }

        self._packages[manifest.packageId] = manifest
        return {
            "accepted": True,
            "validation": validation,
            "storedCount": len(self._packages),
        }

    def catalog(self) -> Dict[str, object]:
        packages = [asdict(item) for item in self._packages.values()]
        return {
            "packages": packages,
            "count": len(packages),
        }


ASSET_PACKAGE_STORE = AssetPackageStore()
