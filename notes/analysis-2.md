# 원인 분석 2 — 골드 회원 금액이 화면마다 다르다

코드는 고치지 않았다. 근거는 코드(파일:줄)와 `harness/CONTRACT-2.md` 「재현」 표, `harness/measure.py 2 --label repro`의 출력이다.

## 1. 요청을 따라간 순서

| 화면 | 주소 | 뷰 | 템플릿 | 회원가를 계산하는 곳 |
|---|---|---|---|---|
| 목록 | `catalog/urls.py:9` | `views.py:27-46` | `product_list.html:22` | `templatetags/member.py:14-18` — 설정을 읽고 버림 |
| 상세 | `catalog/urls.py:10` | `shop_views.py:14-28` | `product_detail.html:9` | `shop_views.py:17-19` — 설정을 읽고 버림 |
| 장바구니 | `catalog/urls.py:12` | `shop_views.py:59-75` | `cart.html:13-15,20` | `shop_views.py:70` — 0.9 직접, 반올림 |
| 주문 | `catalog/urls.py:15-16` | `shop_views.py:78-106` | `order_complete.html:12-19` | `shop_views.py:92` — 0.9 직접, 버림 |
| 머리글 배너 | 모든 화면 | `context_processors.py:6-13`(등급) | `base.html:57` → `header_extra.html:11` | 「10%」 글자를 직접 적음 |

모델(`models.py:90-103`)은 주문 때의 단가와 금액을 저장만 하고 계산하지 않는다.

## 2. 원인

회원가 계산이 네 곳에 따로 있고, 장바구니만 반올림한다.

| 화면 | 계산 (정가 4,350원, 2개) | 결과 | 측정값 |
|---|---|---|---|
| 목록 · 상세 | 4,350 × (100 − 10) // 100 = 3,915 → 3,915 − 5 | 3,910원 | 3,910원 |
| 장바구니 | 4,350 × 0.9 = 3915.0 → 10원 단위 ROUND_HALF_UP | 3,920원, × 2 = 7,840원 | 3,920원 / 7,840원 |
| 주문 | int(3915.0) // 10 × 10 | 3,910원, × 2 = 7,820원 | 7,820원 |

상세 3,910원과 장바구니 3,920원이 모두 계산으로 나오므로 원인으로 본다.

- 정가 0~100,000원을 1원 단위로 넣어 보면 장바구니 식은 규칙과 50,000개에서 다르다(버릴 금액이 5원 이상인 정가). 주문 식은 이 범위에서 규칙과 모두 같았다.
- 두 번째 문제: 장바구니 · 주문 · 배너는 설정(`bakery/settings.py:69`)을 읽지 않는다.

## 3. 걸러 낸 원인 후보

| 후보 | 판단 | 근거 |
|---|---|---|
| 표시 형식 필터 `won` | 아님 | `bakery_format.py:9-12` — 받은 정수에 쉼표와 「원」만 붙인다 |
| 상세 · 목록의 버림 식 | 아님 | 3,910원으로 규칙 P2와 같다 |
| 주문의 부동소수점 버림 | 이번 차이의 원인 아님 | `shop_views.py:92` — 3,910원. 다만 설정을 따르지 않는다 |
| 장바구니 세션에 저장된 옛 가격 | 아님 | `shop_views.py:47-49` — 세션에는 slug와 수량만 있다 |
| 등급이 화면마다 다르게 읽힘 | 아님 | 모두 `session["member_tier"]`, 기본 `basic` |

## 4. 고치는 방법 두 가지

| | A. 새 모듈 `catalog/pricing.py`에 계산을 모음 | B. 기존 필터 모듈 `templatetags/member.py`를 계산의 한 곳으로 씀 |
|---|---|---|
| 방법 | `pricing.py`에 `discount_rate` · `member_price`를 두고 뷰 · 필터가 부른다. 배너 숫자는 context processor가 넘긴다 | `member.py`에 `discount_rate` 필터를 더하고 `member_price`는 할인율 0이면 정가. 뷰가 import해 부르고, 배너 템플릿은 `{% load member %}` 후 필터를 쓴다 |
| 바꾸는 파일 | `pricing.py`, `member.py`, `shop_views.py`, `context_processors.py`, `header_extra.html` (5개. 배너를 필터로 하면 4개) | `member.py`, `shop_views.py`, `header_extra.html` (3개) |
| 예상 결과 | 설정 반영 5/5, 설정 참조 1곳, 하드코딩 0곳, 15%로 바꿀 곳 1곳 | 같음(계산상 예상, 실행 확인 전) |
| 단점 | 바꾸는 파일이 많고 공용 파일이 늘어난다 | 뷰가 템플릿 필터 모듈에서 계산을 가져오는 구조가 된다 |

**추천: B.** 제약 1 · 2를 지키고 화면의 금액 형식과 구성이 그대로이며 바꾸는 파일이 적다.

### B에서 지킬 점

- 할인율이 0이면 정가를 그대로 돌려준다(P1). 지금 식을 그대로 쓰면 일반 등급 정가의 일의 자리가 잘린다.
- 설정 접근 코드는 `discount_rate` 한 줄뿐이어야 한다. docstring에도 설정 참조 표기나 할인 숫자를 적지 않는다(`source_report()`가 센다).
- 장바구니 · 주문의 옛 주석(`shop_views.py:69`, `:92`)과 안 쓰게 되는 import(`Decimal`, `settings`)를 지운다.
- 설정값 10은 바꾸지 않는다(제약 3).

## 5. 수정 범위

| 구분 | 파일 |
|---|---|
| 수정 파일 | `catalog/templatetags/member.py`, `catalog/shop_views.py`, `templates/partials/header_extra.html` |
| 건드리지 않을 파일 | `bakery/settings.py`, `catalog/context_processors.py`, `catalog/views.py`, `catalog/models.py`, `templates/catalog/`, `templates/base.html`, `reservations/`, `docs/`, `harness/`의 `.py`, 제공 테스트 도구, seed |

## 6. 영향을 받는 기능

| 바꿀 코드 | 쓰는 곳 | 영향을 받는 기능 |
|---|---|---|
| `member.py:member_price` | `product_list.html:22`, (수정 후) `shop_views.py` | 목록의 골드 회원가 칸(P2), 정가(P1) |
| `member.py:discount_rate`(새로 만듦) | (수정 후) `member.py:member_price`, `header_extra.html` | 배너 숫자(P4), 회원가의 할인율(P2) |
| `shop_views.py:product_detail` | `urls.py:10` | 상세의 회원가(P1 · P2) |
| `shop_views.py:cart_view` | `urls.py:12` | 장바구니 단가 · 금액 · 합계(P1~P3) |
| `shop_views.py:order_create` | `urls.py:15` | 주문 때 저장되는 단가 · 금액 · 합계(P1~P3) |
| `header_extra.html` | `base.html:57` | 모든 화면의 배너(P4), 일반 등급에 배너 없음, 회원 등급 선택 |

지킬 기능 후보는 P1~P4와 새 기능 2개(일반 등급에는 배너가 없음, 회원 등급 선택), 문제 1의 「골드만 회원가 칸」(F-PRICING-008)이다. 이미 저장된 과거 주문의 금액은 `order_complete`를 고치지 않으므로 그대로다.

## 7. 15%로 바꿀 때 고칠 곳

| 시점 | 곳 수 | 위치 |
|---|---|---|
| 지금 | 4곳 | `bakery/settings.py:69`, `catalog/shop_views.py:70`, `catalog/shop_views.py:92`, `templates/partials/header_extra.html:11` |
| B로 고친 뒤(예상) | 1곳 | `bakery/settings.py:69` |

목록(`member.py:16`)과 상세(`shop_views.py:17`)는 지금도 설정을 따른다.
