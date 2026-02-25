import unittest
from unittest.mock import patch

from rts_pmf.skins import SkinCatalogStore, SkinModManifest


class SkinCatalogTests(unittest.TestCase):
    def test_valid_manifest_is_ranked_safe(self) -> None:
        store = SkinCatalogStore()
        submission = store.submit(
            SkinModManifest(
                package_id="atlas_reactor_skin_pack",
                version="1.0.0",
                faction_scope="atlas_legion",
                unit_overrides=[{"unitId": "tank", "silhouetteDelta": 0.05}],
                material_overrides=[{"materialId": "tank_body", "shader": "pbr_lit"}],
                signature="abcd1234efgh5678",
            )
        )
        self.assertEqual(submission.status, "accepted")
        self.assertTrue(submission.ranked_safe)
        self.assertFalse(submission.ranked_allowed)
        self.assertFalse(store.ranked_is_allowed("atlas_reactor_skin_pack"))
        catalog = store.catalog()
        self.assertEqual(catalog["count"], 1)

    def test_invalid_manifest_rejected(self) -> None:
        store = SkinCatalogStore()
        submission = store.submit(
            SkinModManifest(
                package_id="x",
                version="1.0.0",
                faction_scope="global",
                unit_overrides=[{"unitId": "tank", "silhouetteDelta": 0.4}],
                material_overrides=[{"materialId": "tank_body", "shader": "xray_fullbright"}],
                signature="short",
            )
        )
        self.assertEqual(submission.status, "rejected")
        self.assertIn("forbidden_shader", submission.reasons)
        self.assertIn("silhouette_delta_too_high", submission.reasons)

    def test_hmac_signature_verified_when_secret_present(self) -> None:
        store = SkinCatalogStore()
        manifest = SkinModManifest(
            package_id="glacier_siege_set",
            version="1.1.0",
            faction_scope="glacial_front",
            unit_overrides=[{"unitId": "rifle", "silhouetteDelta": 0.03}],
            material_overrides=[{"materialId": "rifle_plate", "shader": "pbr_lit"}],
            signature="",
        )
        signature = SkinCatalogStore.expected_signature(manifest, "secret-key-1")
        manifest.signature = signature
        with patch.dict("os.environ", {"RTS_PMF_SKIN_SIGNING_SECRET": "secret-key-1"}):
            submission = store.submit(manifest)
        self.assertEqual(submission.status, "accepted")
        self.assertTrue(submission.ranked_safe)
        self.assertTrue(submission.ranked_allowed)
        self.assertTrue(store.ranked_is_allowed("glacier_siege_set"))

    def test_hmac_signature_invalid_when_secret_present(self) -> None:
        store = SkinCatalogStore()
        manifest = SkinModManifest(
            package_id="glacier_siege_set",
            version="1.1.0",
            faction_scope="glacial_front",
            unit_overrides=[{"unitId": "rifle", "silhouetteDelta": 0.03}],
            material_overrides=[{"materialId": "rifle_plate", "shader": "pbr_lit"}],
            signature="sha256:deadbeef",
        )
        with patch.dict("os.environ", {"RTS_PMF_SKIN_SIGNING_SECRET": "secret-key-2"}):
            submission = store.submit(manifest)
        self.assertEqual(submission.status, "rejected")
        self.assertIn("invalid_signature", submission.reasons)


if __name__ == "__main__":
    unittest.main()
