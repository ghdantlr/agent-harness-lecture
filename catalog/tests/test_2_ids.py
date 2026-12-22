"""ID 검사(catalog): 기능 ID · 테스트 ID의 형식 · 중복 · 매핑과의 어긋남."""

from django.test import SimpleTestCase

from catalog.tests import ids


class CatalogIdTest(SimpleTestCase):
    def test_ids_format(self):
        self.assertEqual(ids.format_errors("catalog"), [])

    def test_ids_unique(self):
        self.assertEqual(ids.duplicate_errors(), [])

    def test_ids_match_feature_map(self):
        self.assertEqual(ids.mismatch_errors("catalog"), [])
