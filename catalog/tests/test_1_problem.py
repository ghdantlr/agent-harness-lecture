"""문제 1 재현 테스트: 고치기 전에는 실패가 정상이고, 고친 뒤 통과해야 한다."""

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from catalog.tests.factories import make_category, make_products, make_store


class QueryCountTest(TestCase):
    def count_queries(self):
        with CaptureQueriesContext(connection) as captured:
            self.assertEqual(self.client.get("/products/").status_code, 200)
        return len(captured)

    # 목록을 여는 쿼리 수가 상품 수와 무관하다
    def test_g1_query_count_does_not_grow(self):
        category = make_category("대량", "bulk", display_order=1)
        stores = [make_store(), make_store(), make_store(is_open=False)]
        make_products(5, category, stores)
        with_5 = self.count_queries()
        make_products(20, category, stores)
        with_25 = self.count_queries()
        message = f"상품 5개 → 쿼리 {with_5}개, 상품 25개 → 쿼리 {with_25}개({with_25 - with_5}개 증가)"
        self.assertEqual(with_5, with_25, message)
        self.assertLessEqual(with_25, 8, message)
