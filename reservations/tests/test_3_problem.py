"""문제 3 재현 테스트: 고치기 전에는 실패가 정상, 고친 뒤 통과(harness/CONTRACT-3.md 「재현 테스트」).

지금 = 2026-12-01(화) 14:00. 본점 08:00~20:00, 월요일 휴무, 호두 깜빠뉴 하루 한도 12개.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
MSG_CLOSED = "선택한 날(월요일)은 본점 휴무일입니다."
MSG_OVER = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."


class PickupProblemTest(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.product = make_product("호두 깜빠뉴", make_category("빵", "bread"), slug="walnut-campagne")
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)

    def _reserve(self, quantity, pickup_date, pickup_time):
        with frozen_now(NOW):
            return reserve(self.client, self.store, self.product.slug, quantity, pickup_date, pickup_time)

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    def test_c1_closed_weekday(self):
        for pickup_date, closed in [("2026-12-07", True), ("2026-12-06", False)]:
            with self.subTest(pickup_date=pickup_date):
                # Given: 빈 예약 목록, 월요일 · 일요일
                Reservation.objects.all().delete()
                # When: 11:00에 2개 예약하기
                result = self._reserve(2, pickup_date, "11:00")
                # Then: 월요일은 휴무 안내 · 저장 0건, 일요일은 접수
                if closed:
                    self.assertEqual(result["message"], MSG_CLOSED)
                    self.assertEqual(saved_counts(), {"reservations": 0, "notifications": 0})
                else:
                    self.assertTrue(result["ok"], result["message"])
                    self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_daily_limit_counts_whole_day(self):
        for prior_at, quantity, accepted in [
            ("2026-12-02 11:00", 3, False),  # 10 + 3 > 12
            ("2026-12-02 11:00", 2, True),  # 10 + 2 = 12
            ("2026-12-03 11:00", 10, True),  # 다른 날의 예약은 세지 않는다
        ]:
            with self.subTest(prior_at=prior_at, quantity=quantity):
                # Given: 한도 12개, 이미 10개
                Reservation.objects.all().delete()
                Reservation.objects.create(store=self.store, product=self.product, quantity=10,
                                           pickup_at=at(prior_at), created_at=at(NOW))
                # When: 12-02 12:00에 예약하기
                result = self._reserve(quantity, "2026-12-02", "12:00")
                # Then: 접수되면 1건 늘고 알림 1건, 거절이면 그대로
                if accepted:
                    self.assertTrue(result["ok"], result["message"])
                    self.assertEqual(saved_counts(), {"reservations": 2, "notifications": 1})
                else:
                    self.assertEqual(result["message"], MSG_OVER)
                    self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 0})
