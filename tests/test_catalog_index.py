"""Binary catalog parsing: key -> location -> bundle -> cache file."""
import json
import pathlib
import struct
import sys
import tempfile
import unittest

WORKBENCH = pathlib.Path(__file__).resolve().parents[1] / 'MirrorOfSkin' / 'Workbench'
sys.path.insert(0, str(WORKBENCH))
sys.path.insert(0, str(WORKBENCH / 'scan'))
sys.path.insert(0, str(WORKBENCH / 'core'))
import _module_paths
import catalog_index


class Builder:
    """Minimal Addressables v2 catalog writer for tests."""

    def __init__(self):
        self.buf = bytearray(b'\0' * 32)

    def _align(self):
        while len(self.buf) % 4:
            self.buf += b'\0'

    def string(self, text):
        raw = text.encode('latin-1')
        self._align()
        self.buf += struct.pack('<i', len(raw)) + raw
        return len(self.buf) - len(raw)

    def array(self, values):
        self._align()
        self.buf += struct.pack('<i', 4 * len(values))
        start = len(self.buf)
        for value in values:
            self.buf += struct.pack('<I', value)
        return start

    def u32(self, *values):
        self._align()
        start = len(self.buf)
        for value in values:
            self.buf += struct.pack('<I', value)
        return start

    def serialized_type(self, cls):
        assembly = self.string('Unity.ResourceManager')
        name = self.string(cls)
        return self.u32(assembly, name)

    def string_value(self, text, sep=0):
        data = self.string(text)
        return self.u32(data, sep)

    def bundle_options(self, bundle_name):
        kind = self.serialized_type('AssetBundleRequestOptions')
        hashes = self.u32(0, 0, 0, 0)
        name = self.string(bundle_name)
        body = self.u32(hashes, name, 0, 1024)
        return self.u32(kind, body)

    def location(self, key, internal, bundle_name, inner, provider):
        # Sub-structures are appended before the record that references them, so
        # every offset is known by the time the record is written.
        primary = self.string(key)
        internal_id = self.string(internal)
        provider_id = self.string(provider)
        data = self.bundle_options(bundle_name)
        dep_internal = self.string('https://example/%s_%s.bundle' % (bundle_name, inner))
        dep_provider = self.string(provider)
        no_deps = self.array([])
        # A location record always carries primaryKey before internalId, even for
        # a bundle dependency whose primary key is unused.
        dep = self.u32(0xFFFFFFFF, dep_internal, dep_provider, no_deps, 0, data, 0xFFFFFFFF)
        deps = self.array([dep])
        return self.u32(primary, internal_id, provider_id, deps, 0, 0xFFFFFFFF, 0xFFFFFFFF)

    def finish(self, keys):
        key_pairs = []
        for key, loc in keys:
            kind = self.serialized_type('System.String')
            value = self.string_value(key)
            key_pairs.extend([self.u32(kind, value), self.array([loc])])
        keys_off = self.array(key_pairs)
        self._align()
        self.buf[0:4] = catalog_index.MAGIC
        self.buf[4:8] = struct.pack('<i', 2)
        self.buf[8:12] = struct.pack('<I', keys_off)
        return bytes(self.buf)


class CatalogIndexTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        self.game = self.root / 'game'
        self.catalog = self.game / 'LimbusCompany_Data/StreamingAssets/aa/catalog.bin'
        self.catalog.parent.mkdir(parents=True)
        self.cache = self.root / 'cache'
        self.index_dir = self.root / 'index'

        builder = Builder()
        prefab = builder.location(
            'SD_Personality/TestAppearance.prefab',
            'Assets/Resources_moved/Prefab/SD/TestAppearance.prefab',
            'outerSD', 'a' * 32, 'BundledAssetProvider')
        portrait = builder.location(
            'Assets/Sprites/SkinPreview/1.png',
            'Assets/Resources_moved/Sprite/Unit/Portrait/1_portrait.png',
            'outerArt', 'b' * 32, 'BundledAssetProvider')
        self.catalog.write_bytes(builder.finish([
            ('SD_Personality/TestAppearance.prefab', prefab),
            ('Assets/Sprites/SkinPreview/1.png', portrait),
        ]))
        for outer, inner in (('outerSD', 'a' * 32), ('outerArt', 'b' * 32)):
            folder = self.cache / outer / inner
            folder.mkdir(parents=True)
            (folder / '__data').write_bytes(b'x')

    def tearDown(self):
        self.tmp.cleanup()

    def test_keys_and_primary_bundles(self):
        catalog = catalog_index.Catalog(self.catalog)
        found = {}
        for key, offset in catalog.iter_keys():
            found[key] = list(catalog.primary_bundles(offset))
        self.assertIn('SD_Personality/TestAppearance.prefab', found)
        self.assertEqual(
            found['SD_Personality/TestAppearance.prefab'],
            [('Assets/Resources_moved/Prefab/SD/TestAppearance.prefab', ('outerSD', 'a' * 32))])

    def test_rejects_a_file_without_the_magic(self):
        broken = self.root / 'broken.bin'
        broken.write_bytes(b'not a catalog')
        with self.assertRaises(ValueError):
            catalog_index.Catalog(broken)

    def test_internal_map_is_filtered_and_cached(self):
        patterns = (r'/Prefab/SD/.*\.prefab$',)
        mapping = catalog_index.internal_map(self.game, self.index_dir, patterns)
        self.assertEqual(list(mapping), ['Assets/Resources_moved/Prefab/SD/TestAppearance.prefab'])
        cached = list(self.index_dir.glob('catalog-map-*.json'))
        self.assertEqual(len(cached), 1)
        # A warm read must return the same shape without re-parsing.
        self.assertEqual(catalog_index.internal_map(self.game, self.index_dir, patterns), mapping)

    def test_prefix_keeps_scanners_apart_without_a_second_parse(self):
        patterns = catalog_index.RELEVANT_PATTERNS
        everything = catalog_index.bundle_paths_for(self.game, [self.cache], self.index_dir, patterns)
        prefabs = catalog_index.bundle_paths_for(self.game, [self.cache], self.index_dir, patterns,
                                                 prefix=catalog_index.PREFAB_PREFIX)
        self.assertEqual(len(everything), 2)
        self.assertEqual(prefabs, [self.cache / 'outerSD' / ('a' * 32) / '__data'])
        self.assertEqual(len(list(self.index_dir.glob('catalog-map-*.json'))), 1)

    def test_no_catalog_means_no_answer(self):
        empty = self.root / 'nogame'
        self.assertIsNone(catalog_index.internal_map(empty, self.index_dir, ('/x/',)))
        self.assertIsNone(catalog_index.bundle_paths_for(empty, [self.cache], self.index_dir, ('/x/',)))

    def test_signature_moves_with_the_catalog_hash_sidecar(self):
        paths = (self.catalog,)
        before = catalog_index.signature(paths)
        sidecar = self.catalog.parent / 'catalog.hash'
        sidecar.write_text('abc', encoding='ascii')
        self.assertNotEqual(catalog_index.signature(paths), before)
        after = catalog_index.signature(paths)
        sidecar.write_text('def', encoding='ascii')
        self.assertNotEqual(catalog_index.signature(paths), after)


if __name__ == '__main__':
    unittest.main()
