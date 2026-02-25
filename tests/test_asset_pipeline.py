import unittest

from rts_pmf.asset_pipeline import AssetPackageStore, manifest_from_payload, validate_manifest


class AssetPipelineTests(unittest.TestCase):
    def test_valid_manifest_passes(self) -> None:
        manifest = manifest_from_payload(
            {
                "packageId": "pkg_iron_republic_tanks_01",
                "licenseClass": "commercial_marketplace",
                "sourceType": "licensed_base",
                "factionScope": "iron_republic",
                "originalityScore": 0.86,
                "rankedVisualSafe": True,
                "proofRef": "invoice://artstation/123",
            }
        )
        result = validate_manifest(manifest)
        self.assertTrue(result["valid"])

    def test_missing_proof_is_rejected_for_ai_or_licensed_sources(self) -> None:
        manifest = manifest_from_payload(
            {
                "packageId": "pkg_bad_01",
                "licenseClass": "commercial_marketplace",
                "sourceType": "ai_assisted",
                "factionScope": "global",
                "originalityScore": 0.9,
                "rankedVisualSafe": True,
            }
        )
        result = validate_manifest(manifest)
        self.assertFalse(result["valid"])
        self.assertIn("missing_license_or_pipeline_proof", result["reasons"])

    def test_store_submit_persists_valid_package(self) -> None:
        store = AssetPackageStore()
        payload = manifest_from_payload(
            {
                "packageId": "pkg_foundry_fx_02",
                "licenseClass": "studio_owned",
                "sourceType": "custom_original",
                "factionScope": "midnight_foundry",
                "originalityScore": 0.91,
                "rankedVisualSafe": True,
            }
        )
        submit = store.submit(payload)
        self.assertTrue(submit["accepted"])
        catalog = store.catalog()
        self.assertEqual(catalog["count"], 1)


if __name__ == "__main__":
    unittest.main()
