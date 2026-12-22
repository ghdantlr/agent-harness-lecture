"""문제 2 재현 테스트: 고치기 전에는 실패가 정상, 고친 뒤 통과. 정답은 업무 규칙(docs/rules-2.md)으로 계산한 값이다."""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import describe_follow, follow_report, source_report


class MemberPriceProblemTest(TestCase):
    def setUp(self):
        bread = make_category("하드빵", "hard", display_order=1)
        self.product = make_product("호두 깜빠뉴", bread, price=4350, slug="walnut-campagne")

    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    def test_c1_cart_unit_equals_detail_price(self):
        seen = screen_prices(self.client, self.product.slug, quantity=2, tier="gold")  # Given · When
        self.assertEqual(  # Then: 장바구니 단가 = 상세 회원가, 합계 = 주문 금액
            (seen["detail"], seen["cart_unit"], seen["cart_total"], seen["order_total"]),
            ("3,910원", "3,910원", "7,820원", "7,820원"),
            f"장바구니 단가 {seen['cart_unit']} · 상세 회원가 {seen['detail']}",
        )

    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    def test_g1_screens_follow_setting(self):
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):  # Given: 테스트 안에서만 15%
            report = follow_report(screen_prices(self.client, self.product.slug, quantity=2, tier="gold"))  # When
        not_following = [name for name, (ok, _) in report.items() if not ok]
        self.assertEqual(not_following, [], describe_follow(report))  # Then

    # 기능: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    def test_g2_one_setting_read_no_literals(self):
        found = source_report()  # Given · When: 앱 코드를 읽는다
        self.assertEqual(  # Then: 설정 참조 1곳, 하드코딩 0곳
            (len(found["setting_reads"]), found["literals"]),
            (1, []),
            f"설정 참조 {len(found['setting_reads'])}곳 · 하드코딩 {len(found['literals'])}곳",
        )
