import unittest

from rts_pmf.generals_art import (
    general_art_profiles,
    general_powers_catalog,
    general_release_calendar,
    general_units_catalog,
    generals_catalog,
    landing_content,
    lore_countries_catalog,
    lore_general_card,
)


class GeneralsArtTests(unittest.TestCase):
    def test_catalog_contains_4_factions_with_3_generals_each(self) -> None:
        catalog = generals_catalog()
        self.assertEqual(catalog["factionCount"], 4)
        self.assertEqual(catalog["totalGenerals"], 12)
        for generals in catalog["byFaction"].values():
            self.assertEqual(len(generals), 3)

    def test_art_profiles_cover_all_generals(self) -> None:
        payload = general_art_profiles()
        profiles = payload["profiles"]
        self.assertEqual(len(profiles), 12)
        self.assertIn("vfxThemeId", profiles[0])
        self.assertIn("silhouetteClass", profiles[0])
        self.assertIn("countryId", profiles[0])
        self.assertIn("originCity", profiles[0])

    def test_release_calendar_enforces_global_ranked_unlock(self) -> None:
        calendar = general_release_calendar()
        self.assertEqual(calendar["releaseModel"], "one_general_per_season")
        self.assertEqual(calendar["rankedAccessPolicy"], "global_unlock_date")
        self.assertEqual(calendar["earlyAccessPolicy"], "unranked_and_custom_only")

    def test_general_powers_are_one_passive_two_actives(self) -> None:
        powers = general_powers_catalog()
        self.assertEqual(powers["powerModel"], "1_passive_plus_2_active")
        by_general = powers["byGeneral"]
        self.assertEqual(len(by_general), 12)
        for rows in by_general.values():
            self.assertEqual(len(rows), 3)
            self.assertEqual(sum(1 for row in rows if row["slot"] == "passive"), 1)
            self.assertEqual(sum(1 for row in rows if row["slot"] == "activeA"), 1)
            self.assertEqual(sum(1 for row in rows if row["slot"] == "activeB"), 1)

    def test_general_units_are_four_per_general(self) -> None:
        units = general_units_catalog()
        self.assertEqual(units["uniqueUnitsPerGeneral"], 4)
        by_general = units["byGeneral"]
        self.assertEqual(len(by_general), 12)
        for rows in by_general.values():
            self.assertEqual(len(rows), 4)

    def test_lore_catalog_and_general_card(self) -> None:
        countries = lore_countries_catalog()
        self.assertEqual(countries["count"], 4)
        card = lore_general_card("bulwark_marshal")
        self.assertEqual(card["general"]["countryId"], "republic_of_karthos")
        self.assertEqual(len(card["powers"]), 3)
        self.assertEqual(len(card["units"]), 4)

    def test_landing_content_has_primary_cta(self) -> None:
        content = landing_content()
        self.assertEqual(content["theme"], "competitive_rts_power")
        self.assertEqual(content["cta"]["primary"]["href"], "/game.html")


if __name__ == "__main__":
    unittest.main()
