"""문제 2 회귀 테스트: 지킬 기능. 고치기 전후 모두 통과해야 한다. 정답은 업무 규칙(docs/rules-2.md)으로 계산한 값이다."""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import _rows, _text, screen_prices, set_tier


class PriceTestCase(TestCase):
    def setUp(self):
        self.bread = make_category("하드빵", "hard", display_order=1)

    def product(self, price):
        return make_product(f"빵 {price}", self.bread, price=price, slug=f"bread-{price}")

    def page(self, url):
        return self.client.get(url).content.decode("utf-8")

    def header_screens(self, product):
        """머리글 배너를 확인할 화면: 상품 상세 · 장바구니(상품을 담은 상태) · 홈."""
        self.client.post(f"/cart/add/{product.slug}/", {"quantity": 1})
        return [f"/products/{product.slug}/", "/cart/", "/"]


class BasicPriceTest(PriceTestCase):
    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_sees_list_price(self):
        cases = [  # Given: (정가, 수량, 단가, 줄 금액)
            (4350, 2, "4,350원", "8,700원"),
            (2995, 3, "2,995원", "8,985원"),
        ]
        for price, quantity, unit, line in cases:
            with self.subTest(price=price, quantity=quantity):
                product = self.product(price)
                seen = screen_prices(self.client, product.slug, quantity=quantity, tier="basic")  # When
                self.assertEqual(  # Then: 다섯 화면에 정가, 배너 없음
                    seen,
                    {"list": unit, "detail": unit, "cart_unit": unit, "cart_line": line, "cart_total": line,
                     "order_unit": unit, "order_total": line, "banner": ""},
                )

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-002
    def test_p1_gold_differs_from_basic(self):
        product = self.product(4350)  # Given: 같은 상품
        seen = screen_prices(self.client, product.slug, tier="gold")  # When: 골드 등급
        self.assertEqual(  # Then: 골드는 회원가(장바구니 단가는 재현 테스트 C1이 맡는다)
            (seen["list"], seen["detail"], seen["order_unit"]), ("3,910원",) * 3
        )


class GoldPriceTest(PriceTestCase):
    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_gold_price_floors_to_10won(self):
        for price, expected in [(4350, "3,910원"), (5000, "4,500원"), (2990, "2,690원")]:  # Given
            with self.subTest(price=price):
                product = self.product(price)
                seen = screen_prices(self.client, product.slug, tier="gold")  # When
                self.assertEqual(  # Then: 목록 · 상세 · 주문 완료의 단가
                    (seen["list"], seen["detail"], seen["order_unit"]), (expected,) * 3
                )


class AmountTest(PriceTestCase):
    def fill_cart(self, tier, items):
        set_tier(self.client, tier)
        self.client.post("/cart/clear/")
        for price, quantity in items:
            self.client.post(f"/cart/add/{self.product_for(price).slug}/", {"quantity": quantity})

    def product_for(self, price):
        if price not in self.products:
            self.products[price] = self.product(price)
        return self.products[price]

    def setUp(self):
        super().setUp()
        self.products = {}

    def amounts(self, html, total_id):
        return {r["slug"]: r["line_total"] for r in _rows(html, "data-line")}, _text(html, total_id)

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_order_amounts(self):
        cases = [  # Given: ([(정가, 수량)], {상품: 줄 금액}, 주문 금액)
            ([(4350, 2)], {"bread-4350": "7,820원"}, "7,820원"),
            ([(4350, 2), (5000, 1)], {"bread-4350": "7,820원", "bread-5000": "4,500원"}, "12,320원"),
        ]
        for items, lines, total in cases:
            with self.subTest(items=items):
                self.fill_cart("gold", items)
                html = self.client.post("/order/", follow=True).content.decode("utf-8")  # When
                self.assertEqual(self.amounts(html, "order-total"), (lines, total))  # Then

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-002
    def test_p3_cart_amounts(self):
        cases = [  # Given: (등급, [(정가, 수량)], {상품: 줄 금액}, 합계)
            ("gold", [(5000, 2)], {"bread-5000": "9,000원"}, "9,000원"),
            ("basic", [(4350, 2), (5000, 1)], {"bread-4350": "8,700원", "bread-5000": "5,000원"}, "13,700원"),
        ]
        for tier, items, lines, total in cases:
            with self.subTest(tier=tier, items=items):
                self.fill_cart(tier, items)
                html = self.page("/cart/")  # When
                self.assertEqual(self.amounts(html, "cart-total"), (lines, total))  # Then


class BannerTest(PriceTestCase):
    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_rate(self):
        product = self.product(4350)  # Given: 할인율 10%(지금 설정)
        set_tier(self.client, "gold")
        for url in self.header_screens(product):
            with self.subTest(url=url):
                html = self.page(url)  # When
                self.assertEqual(_text(html, "member-banner"), "골드 회원 10% 할인")  # Then

    # 기능: 일반 등급에는 골드 할인 배너가 없다 (N1) · F-PRICING-009 · T-PRICING-009-FUNC-001
    def test_n1_no_banner_for_basic(self):
        product = self.product(4350)  # Given
        set_tier(self.client, "basic")
        for url in self.header_screens(product):
            with self.subTest(url=url):
                response = self.client.get(url)  # When
                self.assertNotContains(response, "골드 회원")  # Then
                self.assertNotContains(response, "% 할인")


class TierSelectTest(PriceTestCase):
    # 기능: 머리글에서 회원 등급을 고르면 그 등급이 적용된다 (N2) · F-COMMON-002 · T-COMMON-002-FUNC-001
    def test_n2_selected_tier_applies(self):
        product = self.product(4350)  # Given
        for tier, expected in [("gold", "3,910원"), ("basic", "")]:  # 골드 선택 → 이어서 일반 선택
            with self.subTest(tier=tier):
                set_tier(self.client, tier)  # When
                html = self.page(f"/products/{product.slug}/")
                self.assertEqual(_text(html, "member-price"), expected)  # Then: 빈 글자 = 회원가 없음
