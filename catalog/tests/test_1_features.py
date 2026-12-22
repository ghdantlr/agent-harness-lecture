"""문제 1 회귀 테스트: 지킬 기능. 고치기 전후 모두 통과해야 한다. 정답은 업무 규칙으로 계산한 값이다."""

import re

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows


class ListTestCase(TestCase):
    def setUp(self):
        self.cake = make_category("케이크", "cake", display_order=1)

    def rows(self, url="/products/"):
        return read_rows(self.client.get(url).content)

    def cell(self, name, column):
        return by_name(self.rows())[name][column]


class ProductSelectionTest(ListTestCase):
    # 판매 중인 상품만 목록에 보인다
    def test_r1_only_active_products(self):
        make_product("판매 상품 1", self.cake)
        make_product("판매 상품 2", self.cake)
        make_product("중지 상품", self.cake, is_active=False)
        self.assertEqual(names(self.rows()), ["판매 상품 1", "판매 상품 2"])

    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_order_by_category_then_name(self):
        bread = make_category("식빵", "bread", display_order=2)
        make_product("우유 식빵", bread)
        make_product("호두 롤", self.cake)
        make_product("녹차 롤", self.cake)
        self.assertEqual(names(self.rows()), ["녹차 롤", "호두 롤", "우유 식빵"])


class IngredientTest(ListTestCase):
    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_three_ingredients_all_shown(self):
        make_product("재료 셋", self.cake, ingredients=["호두", "버터", "달걀"])
        self.assertEqual(self.cell("재료 셋", "ingredients"), "달걀, 버터, 호두")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_fourth_ingredient_is_folded(self):
        make_product("재료 넷", self.cake, ingredients=["호두", "버터", "밀가루", "달걀"])
        self.assertEqual(self.cell("재료 넷", "ingredients"), "달걀, 밀가루, 버터 외 1개")


class StockTest(ListTestCase):
    def setUp(self):
        super().setUp()
        self.first = make_store("본점")
        self.second = make_store("강남점")
        self.closed = make_store("수원점", is_open=False)

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_sums_only_open_stores(self):
        make_product("재고 상품", self.cake, stocks=[(self.first, 3), (self.second, 4), (self.closed, 10)])
        self.assertEqual(self.cell("재고 상품", "stock"), "7개")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_closed_store_only_is_sold_out(self):
        make_product("휴업 재고", self.cake, stocks=[(self.closed, 5)])
        self.assertEqual(self.cell("휴업 재고", "stock"), "품절")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_zero_and_one(self):
        make_product("재고 0", self.cake, stocks=[(self.first, 0)])
        make_product("재고 1", self.cake, stocks=[(self.first, 1)])
        self.assertEqual(self.cell("재고 0", "stock"), "품절")
        self.assertEqual(self.cell("재고 1", "stock"), "1개")


    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_reviews_do_not_change_stock(self):
        make_product(
            "재고와 리뷰", self.cake, stocks=[(self.first, 3), (self.second, 4)], reviews=[4, 5]
        )
        self.assertEqual(self.cell("재고와 리뷰", "stock"), "7개")
        self.assertEqual(self.cell("재고와 리뷰", "rating"), "4.5 (2)")


class RatingTest(ListTestCase):
    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_excludes_hidden_and_rounds_half_up(self):
        make_product("별점 상품", self.cake, reviews=[4, 4, 5, 4, (1, True)])
        self.assertEqual(self.cell("별점 상품", "rating"), "4.3 (4)")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_no_visible_review(self):
        make_product("리뷰 0", self.cake)
        make_product("숨김만", self.cake, reviews=[(1, True)])
        self.assertEqual(self.cell("리뷰 0", "rating"), "리뷰 없음")
        self.assertEqual(self.cell("숨김만", "rating"), "리뷰 없음")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_single_review(self):
        make_product("리뷰 1", self.cake, reviews=[5])
        self.assertEqual(self.cell("리뷰 1", "rating"), "5.0 (1)")


class LinkAndFreshnessTest(ListTestCase):
    # 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_name_links_to_detail(self):
        make_product("링크 상품", self.cake, slug="cake-001")
        self.assertEqual(self.cell("링크 상품", "href"), "/products/cake-001/")
        self.assertContains(self.client.get("/products/cake-001/"), "링크 상품")

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_stock_change_visible_next_request(self):
        first, second = make_store("본점"), make_store("강남점")
        product = make_product("갱신 상품", self.cake, stocks=[(first, 3), (second, 4)])
        self.assertEqual(self.cell("갱신 상품", "stock"), "7개")
        Stock.objects.filter(product=product, store=first).update(quantity=8)
        self.assertEqual(self.cell("갱신 상품", "stock"), "12개")

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_review_change_visible_next_request(self):
        product = make_product("갱신 리뷰", self.cake, reviews=[4])
        self.assertEqual(self.cell("갱신 리뷰", "rating"), "4.0 (1)")
        Review.objects.create(product=product, rating=5)
        self.assertEqual(self.cell("갱신 리뷰", "rating"), "4.5 (2)")


class SharedScreenTest(ListTestCase):
    # 종류를 고르면 그 종류의 상품만 보인다
    def test_n1_category_filter(self):
        bread = make_category("식빵", "bread", display_order=2)
        make_product("녹차 롤", self.cake)
        make_product("호두 롤", self.cake)
        make_product("우유 식빵", bread)
        self.assertEqual(names(self.rows("/products/?category=cake")), ["녹차 롤", "호두 롤"])

    # 상품 수는 판매 중인 상품만 센다(제목과 종류 버튼)
    def test_n2_product_counts(self):
        bread = make_category("식빵", "bread", display_order=2)
        make_product("녹차 롤", self.cake)
        make_product("호두 롤", self.cake)
        make_product("중지 롤", self.cake, is_active=False)
        make_product("우유 식빵", bread)

        def text(url):
            return " ".join(re.sub(r"<[^>]+>", " ", self.client.get(url).content.decode()).split())

        page = text("/products/")
        self.assertIn("상품 목록 3개", page)
        self.assertIn("케이크 (2)", page)
        self.assertIn("식빵 (1)", page)
        self.assertIn("상품 목록 2개", text("/products/?category=cake"))

    # 골드 회원이면 회원가 칸이 보이고, 일반 회원이면 없다
    def test_n3_member_price_column(self):
        make_product("회원가 A", self.cake, price=4000)
        make_product("회원가 B", self.cake, price=4350)
        self.assertNotIn("member_price", by_name(self.rows())["회원가 A"])
        self.client.post("/member/tier/", {"tier": "gold"})
        rows = by_name(self.rows())
        self.assertEqual(rows["회원가 A"]["member_price"], "3,600원")
        self.assertEqual(rows["회원가 B"]["member_price"], "3,910원")

    # 상품 상세의 별점도 목록과 같게 보인다
    def test_n4_detail_rating(self):
        rated = make_product("별점 상품", self.cake, reviews=[4, 4, 5, 4, (1, True)])
        empty = make_product("리뷰 0", self.cake)
        for product, expected in [(rated, "4.3 (4)"), (empty, "리뷰 없음")]:
            html = self.client.get(f"/products/{product.slug}/").content.decode()
            self.assertIn(f'리뷰 <span class="muted">{expected}</span>', html)
