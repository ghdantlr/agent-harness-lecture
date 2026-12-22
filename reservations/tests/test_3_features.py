"""문제 3 회귀 테스트: 픽업 예약에서 고친 뒤에도 그대로여야 하는 기능(harness/CONTRACT-3.md 「지킬 기능」).

지금 = 2026-12-01(화) 14:00. 픽업 날짜는 화~토요일로 잡는다(월 · 일은 재현 테스트 C1이 맡는다).
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
URL = "/reservations/new/"
MSG_HOURS = "픽업 시각은 08:00~19:30 사이여야 합니다."
MSG_LEAD = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
MSG_DAYS = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
MSG_QUANTITY = "한 번에 1~10개까지 예약할 수 있습니다."
MSG_OVER = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."
MSG_INPUT = "입력을 확인해 주세요(매장, 상품, 수량, 날짜, 시각)."
DONE = None  # 접수돼야 하는 행


class PickupFeatureTest(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.product = make_product("호두 깜빠뉴", make_category("빵", "bread"), slug="walnut-campagne")
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)

    def _reserve(self, quantity, pickup_date, pickup_time):
        with frozen_now(NOW):
            return reserve(self.client, self.store, self.product.slug, quantity, pickup_date, pickup_time)

    def _check(self, quantity, pickup_date, pickup_time, refusal):
        """한 행 = 빈 예약 목록에서 예약 한 번. refusal이 DONE이면 접수, 아니면 그 안내로 거절."""
        Reservation.objects.all().delete()
        result = self._reserve(quantity, pickup_date, pickup_time)
        if refusal is DONE:
            self.assertRegex(result["message"], r"^예약 완료: 확인 번호 P\d{5}$")
            self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})
        else:
            self.assertEqual(result["message"], refusal)
            self.assertEqual(saved_counts(), {"reservations": 0, "notifications": 0})

    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_valid_reservation_is_saved_with_notification(self):
        # Given: 수요일 11:00, 2개 / When: 예약하기 / Then: 완료 안내, 예약 1건 · 알림 1건
        self._check(2, "2026-12-02", "11:00", DONE)

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    def test_rp2_pickup_time_within_hours(self):
        for pickup_time, refusal in [("19:30", DONE), ("19:31", MSG_HOURS), ("08:00", DONE), ("07:59", MSG_HOURS)]:
            with self.subTest(pickup_time=pickup_time):
                # Given: 수요일의 그 시각 / When: 예약하기 / Then: 접수 또는 영업시간 안내
                self._check(2, "2026-12-02", pickup_time, refusal)

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    def test_rp3_lead_time(self):
        for pickup_time, refusal in [("16:00", DONE), ("15:59", MSG_LEAD)]:
            with self.subTest(pickup_time=pickup_time):
                # Given: 지금 14:00, 오늘 그 시각 / When: 예약하기 / Then: 접수 또는 2시간 안내
                self._check(2, "2026-12-01", pickup_time, refusal)

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    def test_rp4_within_seven_days(self):
        for pickup_date, refusal in [("2026-12-08", DONE), ("2026-12-09", MSG_DAYS)]:
            with self.subTest(pickup_date=pickup_date):
                # Given: 7일째 · 8일째 날 / When: 예약하기 / Then: 접수 또는 날짜 안내
                self._check(2, pickup_date, "11:00", refusal)

    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    def test_rp5_quantity_one_to_ten(self):
        for quantity, refusal in [(1, DONE), (10, DONE), (0, MSG_QUANTITY), (11, MSG_QUANTITY)]:
            with self.subTest(quantity=quantity):
                # Given: 그 수량 / When: 예약하기 / Then: 접수 또는 수량 안내
                self._check(quantity, "2026-12-02", "11:00", refusal)

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_same_time_over_daily_limit(self):
        for quantity, refusal in [(2, DONE), (3, MSG_OVER)]:
            with self.subTest(quantity=quantity):
                # Given: 한도 12개, 같은 시각에 이미 10개
                Reservation.objects.all().delete()
                Reservation.objects.create(store=self.store, product=self.product, quantity=10,
                                           pickup_at=at("2026-12-02 11:00"), created_at=at(NOW))
                # When: 같은 시각에 예약하기
                result = self._reserve(quantity, "2026-12-02", "11:00")
                # Then: 접수되면 1건 늘고 알림 1건, 거절이면 그대로
                if refusal is DONE:
                    self.assertTrue(result["ok"], result["message"])
                    self.assertEqual(saved_counts(), {"reservations": 2, "notifications": 1})
                else:
                    self.assertEqual(result["message"], refusal)
                    self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 0})

    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    def test_prio_shows_highest_priority_message_only(self):
        # Given: 수량 11개 + 8일째 + 07:59 / When: 예약하기 / Then: 수량 안내 하나만
        self._check(11, "2026-12-09", "07:59", MSG_QUANTITY)

    # 기능: 예약 화면을 열면 내일 11:00, 1개가 기본값이다 (N1) · F-COMMON-003 · T-COMMON-003-FUNC-001
    def test_n1_form_defaults(self):
        # Given: 지금 2026-12-01 14:00 / When: 화면 열기
        with frozen_now(NOW):
            response = self.client.get(URL)
        # Then: 날짜 · 시각 · 수량 칸의 값
        for field in [
            '<input type="date" name="pickup_date" id="pickup_date" value="2026-12-02">',
            '<input type="time" name="pickup_time" id="pickup_time" value="11:00">',
            '<input type="number" name="quantity" id="quantity" value="1" style="width:80px">',
        ]:
            self.assertContains(response, field, html=True)

    # 기능: 입력을 읽지 못하면 「입력을 확인해 주세요」를 보이고 저장하지 않는다 (N2) · F-COMMON-004 · T-COMMON-004-FUNC-001
    def test_n2_unreadable_input(self):
        # Given: 수량 「abc」 / When: 예약하기
        result = self._reserve("abc", "2026-12-02", "11:00")
        # Then: 입력 안내, 저장 0건
        self.assertEqual(result["message"], MSG_INPUT)
        self.assertEqual(saved_counts(), {"reservations": 0, "notifications": 0})

    # 기능: 저장된 예약을 날짜 · 매장 · 상품별로 더해 「예약 현황」 표에 보인다 (N3) · F-COMMON-005 · T-COMMON-005-FUNC-001
    def test_n3_status_table_sums_reservations(self):
        # Given: 한도 12개, 같은 날 같은 시각에 10개 + 2개
        for quantity in (10, 2):
            self._reserve(quantity, "2026-12-02", "11:00")
        # When: 화면 열기
        with frozen_now(NOW):
            response = self.client.get(URL)
        # Then: 한 줄에 합계 12개 · 한도 12개 · 정상
        self.assertContains(response, '<td class="num" data-col="total">12개</td>', count=1, html=True)
        self.assertContains(response, '<td class="num" data-col="limit">12개</td>', count=1, html=True)
        self.assertContains(response, '<td data-col="state">정상</td>', count=1, html=True)
