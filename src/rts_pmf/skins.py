from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
from dataclasses import dataclass, asdict
from typing import Dict, List


PACKAGE_PATTERN = re.compile(r"^[a-z0-9][a-z0-9._-]{2,63}$")


@dataclass
class SkinModManifest:
    package_id: str
    version: str
    faction_scope: str
    unit_overrides: List[Dict[str, object]]
    material_overrides: List[Dict[str, object]]
    signature: str


@dataclass
class SkinSubmission:
    package_id: str
    status: str
    reasons: List[str]
    ranked_safe: bool
    ranked_allowed: bool
    review_state: str


class SkinCatalogStore:
    def __init__(self) -> None:
        self._catalog: Dict[str, SkinSubmission] = {}
        self._manifests: Dict[str, SkinModManifest] = {}

    @staticmethod
    def _signature_payload(manifest: SkinModManifest) -> str:
        return json.dumps(
            {
                "packageId": manifest.package_id,
                "version": manifest.version,
                "factionScope": manifest.faction_scope,
                "unitOverrides": manifest.unit_overrides,
                "materialOverrides": manifest.material_overrides,
            },
            sort_keys=True,
            separators=(",", ":"),
        )

    @staticmethod
    def expected_signature(manifest: SkinModManifest, secret: str) -> str:
        digest = hmac.new(
            secret.encode("utf-8"),
            SkinCatalogStore._signature_payload(manifest).encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return f"sha256:{digest}"

    def _signature_status(self, manifest: SkinModManifest) -> str:
        configured_secret = os.environ.get("RTS_PMF_SKIN_SIGNING_SECRET", "").strip()
        signature = manifest.signature.strip()
        if configured_secret and signature.startswith("sha256:"):
            expected = self.expected_signature(manifest, configured_secret)
            return "verified" if hmac.compare_digest(signature, expected) else "invalid"
        if len(signature) >= 16:
            return "unsigned_dev"
        return "invalid"

    def _validate_manifest(self, manifest: SkinModManifest) -> List[str]:
        issues: List[str] = []

        if not PACKAGE_PATTERN.match(manifest.package_id):
            issues.append("invalid_package_id")
        signature_status = self._signature_status(manifest)
        if signature_status == "invalid":
            issues.append("invalid_signature")
        if len(manifest.unit_overrides) > 64:
            issues.append("too_many_unit_overrides")
        if len(manifest.material_overrides) > 256:
            issues.append("too_many_material_overrides")

        forbidden_shader_tokens = {"xray", "wallhack", "fullbright"}
        for override in manifest.material_overrides:
            shader_name = str(override.get("shader", "")).lower()
            if any(token in shader_name for token in forbidden_shader_tokens):
                issues.append("forbidden_shader")
                break

        for override in manifest.unit_overrides:
            silhouette_delta = float(override.get("silhouetteDelta", 0.0))
            if silhouette_delta > 0.15:
                issues.append("silhouette_delta_too_high")
                break

        return sorted(set(issues))

    def submit(self, manifest: SkinModManifest) -> SkinSubmission:
        signature_status = self._signature_status(manifest)
        issues = self._validate_manifest(manifest)
        ranked_safe = len(issues) == 0
        ranked_allowed = ranked_safe and signature_status == "verified"
        status = "accepted" if ranked_safe else "rejected"
        if not ranked_safe:
            review_state = "auto_rejected"
        elif ranked_allowed:
            review_state = "queued_human_review"
        else:
            review_state = "accepted_unranked_only"
        submission = SkinSubmission(
            package_id=manifest.package_id,
            status=status,
            reasons=issues,
            ranked_safe=ranked_safe,
            ranked_allowed=ranked_allowed,
            review_state=review_state,
        )
        self._catalog[manifest.package_id] = submission
        if ranked_safe:
            self._manifests[manifest.package_id] = manifest
        return submission

    def ranked_is_allowed(self, package_id: str) -> bool:
        submission = self._catalog.get(package_id)
        if submission is None:
            return False
        return bool(submission.ranked_allowed)

    def catalog(self) -> Dict[str, object]:
        items = []
        for package_id in sorted(self._catalog.keys()):
            submission = self._catalog[package_id]
            payload = asdict(submission)
            manifest = self._manifests.get(package_id)
            if manifest is not None:
                payload["version"] = manifest.version
                payload["factionScope"] = manifest.faction_scope
            items.append(payload)
        return {"count": len(items), "items": items}


def manifest_from_payload(payload: Dict[str, object]) -> SkinModManifest:
    return SkinModManifest(
        package_id=str(payload.get("packageId", "")),
        version=str(payload.get("version", "1.0.0")),
        faction_scope=str(payload.get("factionScope", "global")),
        unit_overrides=list(payload.get("unitOverrides", [])),
        material_overrides=list(payload.get("materialOverrides", [])),
        signature=str(payload.get("signature", "")),
    )


SKIN_CATALOG = SkinCatalogStore()
