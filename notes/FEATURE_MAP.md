# 기능–코드–테스트 매핑

파일을 고쳤을 때 어느 테스트를 먼저 돌릴지 여기서 찾는다(선별 규칙은 `CLAUDE.md` 「공통 규칙」). 한 행 = 기능 하나다. ID 규칙은 `CLAUDE.md` 「이름 규칙」을 따른다. 수정이 생길 때마다 코드 칸과 테스트 칸을 고쳐 적는다.

## 「공용」 파일 — 바뀌면 전체 테스트를 돌린다

모든 화면이 실행하는 파일이다. 아래 표에 없는 앱 파일이 바뀌어도 전체를 돌린다.

| 파일 | 하는 일 |
|---|---|
| `templates/base.html` (공용) | 모든 화면의 틀 |
| `templates/partials/header_extra.html` (공용) | 회원 등급 선택과 할인 배너 |
| `templates/partials/nav_extra.html` (공용) | 장바구니 · 픽업 예약 메뉴 |
| `catalog/context_processors.py` (공용) | 모든 화면에 회원 등급 · 장바구니 수를 넘긴다 |
| `catalog/templatetags/member.py` (공용) | 할인율 · 회원가 계산. 머리글 배너(`header_extra.html`)가 모든 화면에서 읽는다 |
| `bakery/settings.py` (공용) | 설정값(할인율 · 예약 규칙 숫자) |
| `bakery/urls.py` · `catalog/urls.py` (공용) | 주소 연결 |

## 매핑

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-001-FUNC-001 → test_r1_only_active_products | 문제 1 R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-002-FUNC-001 → test_r2_order_by_category_then_name | 문제 1 R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | `catalog/models.py:Product.ingredient_names` · `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-003-FUNC-001 → test_r3_three_ingredients_all_shown<br>T-CATALOG-003-FUNC-002 → test_r3_fourth_ingredient_is_folded | 문제 1 R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | `catalog/models.py:Product.stock_total` · `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-004-FUNC-001 → test_r4_sums_only_open_stores<br>T-CATALOG-004-FUNC-002 → test_r4_closed_store_only_is_sold_out<br>T-CATALOG-004-FUNC-003 → test_r4_zero_and_one<br>T-CATALOG-004-FUNC-004 → test_r4_reviews_do_not_change_stock | 문제 1 R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 | `catalog/models.py:Product.rating_summary` · `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-005-FUNC-001 → test_r5_excludes_hidden_and_rounds_half_up<br>T-CATALOG-005-FUNC-002 → test_r5_no_visible_review<br>T-CATALOG-005-FUNC-003 → test_r5_single_review | 문제 1 R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | `templates/catalog/product_list.html` · `catalog/shop_views.py:product_detail` · `templates/catalog/product_detail.html` | T-CATALOG-006-FUNC-001 → test_r6_name_links_to_detail | 문제 1 R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | `catalog/views.py:product_list` · `catalog/models.py:Product.stock_total` · `catalog/models.py:Product.rating_summary` | T-CATALOG-007-FUNC-001 → test_r7_stock_change_visible_next_request<br>T-CATALOG-007-FUNC-002 → test_r7_review_change_visible_next_request | 문제 1 R7 |
| F-CATALOG-008 | 종류를 고르면 그 종류의 상품만 보인다 | `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-008-FUNC-001 → test_n1_category_filter | 문제 1 N1 |
| F-CATALOG-009 | 상품 수는 판매 중인 상품만 센다(제목과 종류 버튼) | `catalog/views.py:category_nav` · `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-009-FUNC-001 → test_n2_product_counts | 문제 1 N2 |
| F-PRICING-008 | 골드 회원이면 회원가 칸이 보이고, 일반 회원이면 없다 | `catalog/templatetags/member.py:member_price` · `templates/catalog/product_list.html` · `catalog/shop_views.py:set_tier` · `catalog/context_processors.py:member`(공용) | T-PRICING-008-FUNC-001 → test_n3_member_price_column | 문제 1 N3 |
| F-CATALOG-010 | 상품 상세의 별점도 목록과 같게 보인다 | `catalog/models.py:Product.rating_summary` · `catalog/shop_views.py:product_detail` · `templates/catalog/product_detail.html` | T-CATALOG-010-FUNC-001 → test_n4_detail_rating | 문제 1 N4 |
| F-CATALOG-011 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | `catalog/views.py:product_list` · `catalog/models.py:Product` | T-CATALOG-011-REG-001 → test_g1_query_count_does_not_grow | 문제 1 G1 |
| F-COMMON-001 | 홈 · 상품 목록 · 상품 상세 화면이 열린다 | `catalog/views.py:home` · `catalog/views.py:product_list` · `catalog/shop_views.py:product_detail` · `catalog/templatetags/member.py:member_price` | T-COMMON-001-FUNC-001 → test_pages_open | 공통 |
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | `catalog/templatetags/member.py:member_price` · `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `templates/catalog/product_list.html` · `templates/catalog/product_detail.html` · `templates/catalog/cart.html` · `templates/catalog/order_complete.html` | T-PRICING-001-FUNC-001 → test_p1_basic_sees_list_price<br>T-PRICING-001-FUNC-002 → test_p1_gold_differs_from_basic | 문제 2 P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | `catalog/templatetags/member.py:member_price` · `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `templates/catalog/product_list.html` | T-PRICING-002-FUNC-001 → test_p2_gold_price_floors_to_10won | 문제 2 P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `templates/catalog/cart.html` · `templates/catalog/order_complete.html` | T-PRICING-003-FUNC-001 → test_p3_order_amounts<br>T-PRICING-003-FUNC-002 → test_p3_cart_amounts | 문제 2 P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | `templates/partials/header_extra.html`(공용) · `catalog/templatetags/member.py:discount_rate` | T-PRICING-004-FUNC-001 → test_p4_banner_rate | 문제 2 P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 | `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `catalog/shop_views.py:product_detail` · `catalog/templatetags/member.py:member_price` | T-PRICING-005-REG-001 → test_c1_cart_unit_equals_detail_price | 문제 2 C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | `catalog/templatetags/member.py` · `catalog/shop_views.py` · `templates/partials/header_extra.html`(공용) | T-PRICING-006-REG-001 → test_g1_screens_follow_setting | 문제 2 G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | `catalog/templatetags/member.py` · `catalog/shop_views.py` · `templates/partials/header_extra.html`(공용) | T-PRICING-007-REG-001 → test_g2_one_setting_read_no_literals | 문제 2 G2 |
| F-PRICING-009 | 일반 등급에는 골드 할인 배너가 없다 | `templates/partials/header_extra.html`(공용) | T-PRICING-009-FUNC-001 → test_n1_no_banner_for_basic | 문제 2 N1 |
| F-COMMON-002 | 머리글에서 회원 등급을 고르면 그 등급이 적용된다 | `catalog/shop_views.py:set_tier` · `templates/partials/header_extra.html`(공용) · `catalog/context_processors.py:member`(공용) | T-COMMON-002-FUNC-001 → test_n2_selected_tier_applies | 문제 2 N2 |
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | `reservations/views.py:reservation_new` · `templates/reservations/done.html` | T-PICKUP-001-FUNC-001 → test_ok_valid_reservation_is_saved_with_notification | 문제 3 OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-002-FUNC-001 → test_rp2_pickup_time_within_hours | 문제 3 RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-003-FUNC-001 → test_rp3_lead_time | 문제 3 RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-004-FUNC-001 → test_rp4_within_seven_days | 문제 3 RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-005-FUNC-001 → test_rp5_quantity_one_to_ten | 문제 3 RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | `reservations/views.py:reservation_new` | T-PICKUP-006-FUNC-001 → test_rp6_same_time_over_daily_limit | 문제 3 RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | `reservations/views.py:reservation_new` | T-PICKUP-007-FUNC-001 → test_prio_shows_highest_priority_message_only | 문제 3 PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-008-REG-001 → test_c1_closed_weekday | 문제 3 C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 | `reservations/views.py:reservation_new` | T-PICKUP-009-REG-001 → test_c2_daily_limit_counts_whole_day | 문제 3 C2 |
| F-COMMON-003 | 예약 화면을 열면 내일 11:00, 1개가 기본값이다 | `reservations/views.py:reservation_new` · `templates/reservations/new.html` | T-COMMON-003-FUNC-001 → test_n1_form_defaults | 문제 3 N1 |
| F-COMMON-004 | 입력을 읽지 못하면 「입력을 확인해 주세요」를 보이고 저장하지 않는다 | `reservations/views.py:reservation_new` | T-COMMON-004-FUNC-001 → test_n2_unreadable_input | 문제 3 N2 |
| F-COMMON-005 | 저장된 예약을 날짜 · 매장 · 상품별로 더해 「예약 현황」 표에 보인다 | `reservations/status.py:daily_status` · `reservations/views.py:reservation_new` · `templates/reservations/_status.html` | T-COMMON-005-FUNC-001 → test_n3_status_table_sums_reservations | 문제 3 N3 |
