"""Catalog-driven discovery: the bundle pass only runs when something is new."""
import pathlib
import sys
import unittest

WORKBENCH = pathlib.Path(__file__).resolve().parents[1] / 'MirrorOfSkin' / 'Workbench'
sys.path.insert(0, str(WORKBENCH))
sys.path.insert(0, str(WORKBENCH / 'scan'))
sys.path.insert(0, str(WORKBENCH / 'core'))
import _module_paths
import scan_units


class CatalogPendingTest(unittest.TestCase):
    def test_known_pool_names_are_not_pending(self):
        catalog = {'10101_FaustAppearance': 'SD_Personality'}
        pool = {'10101_FaustAppearance': {'asset_key': 'SD_Personality/10101_FaustAppearance.prefab'}}
        self.assertEqual(scan_units.catalog_pending(catalog, pool), [])

    def test_new_catalog_name_is_pending(self):
        catalog = {'10101_FaustAppearance': 'SD_Personality',
                   '10999_NewAppearance': 'SD_Personality'}
        pool = {'10101_FaustAppearance': {}}
        self.assertEqual(scan_units.catalog_pending(catalog, pool), ['10999_NewAppearance'])

    def test_ambiguous_group_stays_pending(self):
        # A conflicting group cannot be trusted from the catalog, but the
        # heuristic classifier may still resolve it, so it must not be skipped.
        catalog = {'10999_NewAppearance': None}
        self.assertEqual(scan_units.catalog_pending(catalog, {}), ['10999_NewAppearance'])

    def test_names_a_discovery_import_cannot_accept_are_ignored(self):
        catalog = {
            '10999_NewAppearance': 'SD_Personality',
            'UnrelatedAsset': 'SD_Personality',          # outside the appearance family
            '10999_OtherAppearance': 'SD_UnknownGroup',  # group no asset_key rule accepts
        }
        self.assertEqual(scan_units.catalog_pending(catalog, {}), ['10999_NewAppearance'])

    def test_known_alias_outside_the_pattern_is_not_pending(self):
        # The pool carries aliases whose names do not match APPEARANCE; they are
        # already imported and must not keep the full pass alive.
        catalog = {'Fools_9999_VergiliusAppearance': 'SD_Personality'}
        self.assertEqual(scan_units.catalog_pending(catalog, {}), ['Fools_9999_VergiliusAppearance'])
        self.assertEqual(
            scan_units.catalog_pending(catalog, {'Fools_9999_VergiliusAppearance': {}}), [])


if __name__ == '__main__':
    unittest.main()
