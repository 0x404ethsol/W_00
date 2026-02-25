import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MAPS_DIR = ROOT / "web" / "maps"
MANIFEST_PATH = MAPS_DIR / "manifest.json"
MODE_SLOTS = {
    "1v1": 1,
    "2v2": 2,
    "3v3": 3,
}
MAP_SIZES = {"small", "medium", "large"}


def classify_map_size(width: int, height: int) -> str:
    area = max(1, int(width) * int(height))
    if area <= 900_000:
        return "small"
    if area <= 1_040_000:
        return "medium"
    return "large"


class MapManifestTests(unittest.TestCase):
    def _load_json(self, path: Path):
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)

    def test_manifest_references_existing_maps(self):
        manifest = self._load_json(MANIFEST_PATH)
        maps = manifest.get("maps", [])
        self.assertGreaterEqual(len(maps), 3)

        for meta in maps:
            map_id = meta["mapId"]
            map_file = MAPS_DIR / f"{map_id}.json"
            self.assertTrue(map_file.exists(), f"missing map file for {map_id}")

    def test_map_files_have_required_runtime_fields(self):
        manifest = self._load_json(MANIFEST_PATH)

        for meta in manifest["maps"]:
            map_id = meta["mapId"]
            path = MAPS_DIR / f"{map_id}.json"
            data = self._load_json(path)

            self.assertEqual(data["mapId"], map_id)
            self.assertGreater(data["width"], 600)
            self.assertGreater(data["height"], 400)
            self.assertGreaterEqual(len(data.get("resourceNodes", [])), 4)
            self.assertGreaterEqual(len(data.get("objectiveNodes", [])), 3)
            self.assertGreaterEqual(len(data.get("obstacles", [])), 3)
            self.assertIn(data.get("size"), MAP_SIZES)
            self.assertEqual(data.get("size"), classify_map_size(data["width"], data["height"]))

    def test_supported_modes_have_spawn_profiles(self):
        manifest = self._load_json(MANIFEST_PATH)

        for meta in manifest["maps"]:
            map_id = meta["mapId"]
            data = self._load_json(MAPS_DIR / f"{map_id}.json")
            profiles = data.get("spawnProfiles", {})
            width = data["width"]

            for mode in meta.get("supportedModes", []):
                slots = MODE_SLOTS[mode]
                self.assertIn(mode, profiles, f"{map_id} missing spawn profile for {mode}")
                profile = profiles[mode]
                self.assertGreaterEqual(len(profile.get("teamA", [])), slots)
                self.assertGreaterEqual(len(profile.get("teamB", [])), slots)

                for team_key, expected_left in (("teamA", True), ("teamB", False)):
                    for slot in profile[team_key][:slots]:
                        x = slot["x"]
                        self.assertGreaterEqual(x, 0)
                        self.assertLessEqual(x, width)
                        if expected_left:
                            self.assertLess(x, width * 0.45)
                        else:
                            self.assertGreater(x, width * 0.55)

    def test_manifest_declares_size_buckets(self):
        manifest = self._load_json(MANIFEST_PATH)
        found_sizes = set()
        for meta in manifest["maps"]:
            map_id = meta["mapId"]
            self.assertIn(meta.get("size"), MAP_SIZES, f"{map_id} missing valid size")
            data = self._load_json(MAPS_DIR / f"{map_id}.json")
            expected = classify_map_size(data["width"], data["height"])
            self.assertEqual(meta["size"], expected, f"{map_id} manifest size mismatch")
            found_sizes.add(meta["size"])

        self.assertEqual(found_sizes, MAP_SIZES)


if __name__ == "__main__":
    unittest.main()
