# 원인 분석 1 — 상품 목록이 점점 느려진다

코드는 고치지 않았다. 근거는 코드(파일:줄)와 `harness/CONTRACT-1.md` 「재현」 표, 화면의 `&sql=1` 보기(케이크)다.

## 1. 요청을 따라간 순서

| 단계 | 위치 | 하는 일 |
|---|---|---|
| 주소 | `catalog/urls.py:9` | `/products/` → `views.product_list` |
| 뷰 | `catalog/views.py:27-40` | 판매 중 상품을 종류 순서·상품명 순으로 고른다. 연결 데이터는 함께 가져오지 않는다 |
| 템플릿 | `templates/catalog/product_list.html:17-31` | 상품마다 종류·재료·재고·별점을 읽는다 |
| 모델 | `catalog/models.py:51-72` | 재료·재고·별점 속성이 부를 때마다 새로 조회한다 |

## 2. 원인

상품 1개를 그릴 때 쿼리가 5번 나간다(N+1 쿼리).

| 템플릿 | 읽는 것 | 조회하는 곳 | 쿼리 |
|---|---|---|---|
| `product_list.html:20` | `product.category.name` | `views.py:29` (`select_related` 없음) | 1 |
| `product_list.html:23` | `product.ingredient_names` | `models.py:54` | 1 |
| `product_list.html:24` | `product.stock_total` | `models.py:62` | 1 |
| `product_list.html:27` | `product.rating_summary` 2번 | `models.py:68` | 2 |

고정 쿼리는 상품 목록(`views.py:29`), 종류 버튼(`views.py:9-13`), 종류를 고른 때의 종류 조회(`views.py:34`)다.

| 화면 | 계산 | 측정값 |
|---|---|---|
| 케이크 | 3 + 20 × 5 = 103 | 103 |
| 식빵·하드빵 | 3 + 120 × 5 = 603 | 603 |
| 전체 | 2 + 600 × 5 = 3,002 | 3,002 |

세 값이 모두 같으므로 원인으로 본다.

## 3. 걸러 낸 원인 후보

| 후보 | 판단 | 근거 |
|---|---|---|
| 회원가 계산 | 아님 | `templatetags/member.py:14-18` — 조회 없는 계산 |
| 머리글·공통 정보 | 아님 | `context_processors.py` — 세션만 읽는다. 위 계산에 남는 쿼리가 없다 |
| 종류 버튼의 상품 수 | 아님 | `views.py:9-13` — 한 번에 센다 |

## 4. 고치는 방법 두 가지

| | A. 연결 데이터를 미리 가져오고 속성에서 계산 | B. DB에서 합계를 계산해 상품에 붙임 |
|---|---|---|
| 방법 | 뷰에 `select_related("category")`와 `prefetch_related`(재료, 재고+매장, 리뷰). 모델 속성 3개는 `.all()`로 받은 데이터를 거른다 | 뷰에서 재고 합·리뷰 합·리뷰 수를 하위 쿼리로 `annotate`, 재료는 `prefetch_related` |
| 바꾸는 파일 | `catalog/views.py`, `catalog/models.py` | `catalog/views.py`, `templates/catalog/product_list.html`, `catalog/models.py`(별점 표시 형식 공유) |
| 쿼리 수(계산) | 케이크 6, 전체 5 | 케이크 4, 전체 3 |
| 단점 | 리뷰·재고 행을 모두 읽어 Python에서 계산한다 | 목록과 상세의 별점 계산 경로가 갈라지기 쉽다 |

**추천: A.** 바꾸는 파일이 적고, 템플릿을 고치지 않으며, 별점 반올림 코드를 그대로 쓴다. G1의 「8개 이하, 증가 0」은 계산상 만족한다. 시간이 얼마나 줄지는 재지 않았다(추측: 쿼리가 줄어 빨라진다).

### A에서 지킬 점

- 속성 안에서 `order_by`·`filter`·`aggregate`를 쓰면 미리 가져온 데이터를 쓰지 않는다. `.all()` 뒤 Python에서 거른다.
- 휴업 매장 제외(R4), 숨김 리뷰 제외(R5), `ROUND_HALF_UP`(R5)을 유지한다.
- 저장해 두고 다시 보여 주는 방법(캐시)은 쓰지 않는다(제약 2, R7).

## 5. 수정 범위

| 구분 | 파일 |
|---|---|
| 수정 파일 | `catalog/views.py`, `catalog/models.py` |
| 건드리지 않을 파일 | `templates/catalog/product_list.html`, `templates/catalog/product_detail.html`, `catalog/shop_views.py`, `catalog/templatetags/`, `reservations/`, `docs/`, `harness/`의 `.py`, seed |

## 6. 영향을 받는 기능

| 바꿀 코드 | 쓰는 곳(`catalog/`·`templates/`·`reservations/`·`bakery/` 검색) | 영향을 받는 기능 |
|---|---|---|
| `views.py:product_list` | `urls.py:9` | 목록의 행, 순서, 종류 선택, 상품 수 표시, 상품명 링크, 골드 회원가 칸 |
| `models.py:ingredient_names` | `product_list.html:23` | 목록의 「주요 재료」 칸 |
| `models.py:stock_total` | `product_list.html:24` | 목록의 「재고」 칸 |
| `models.py:rating_summary` | `product_list.html:27`, `product_detail.html:21` | 목록의 「평균 별점」 칸, **상품 상세의 별점** |

`category_nav()`(`views.py:9`)는 홈도 쓰지만 고치지 않는다.

`stock_total`·`rating_summary`처럼 같은 값을 다시 계산하는 코드가 바뀌므로, 지킬 기능 후보는 R1~R7과 새 기능 4개(상품 상세의 별점, 종류 선택, 상품 수 표시, 골드 회원가 칸)다.
