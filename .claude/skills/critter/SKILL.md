---
name: critter
description: 책 표지·쪽 그림에 쓸 파란 볼펜 선화 동물 캐릭터를 tools/critters.py 에 테스트 먼저 방식으로 추가하고, 투명 PNG 부품으로 저장한다. 표지 합성은 make_cover.py --critters 가 따로 한다. "캐릭터 추가", "동물 그려줘", "표지 캐릭터", "/critter" 요청에 쓴다.
---

# 캐릭터 만들기 (/critter)

캐릭터는 **부품 만들기**(tools/critters.py)와 **합성하기**(tools/make_cover.py --critters)로 나뉜다.
이 스킬은 부품만 만든다. make_cover.py 는 critters.py 를 부르지 않고 부품 폴더의 PNG 만 읽는다.

## 지킬 것

- 응답은 한글.
- **창작 동물만** 그린다. 사람 캐릭터, 이미 알려진 캐릭터(만화·게임·회사 마스코트)와 닮은 그림은 만들지 않고, 창작 동물을 제안한다.
- 닮지 않기 점검표: 알려진 캐릭터의 이름, 대표 색 조합, 상징 소품, 특징적 얼굴 비율을 따라 하지 않는다.
- 그림 방식은 지금 동물과 같게: 파란 볼펜 선(PEN), 크림색 채움(FILL), 베지어 점 목록, 씨앗 고정 떨림(Pen 의 `random.Random(name)`). 바깥 그림 파일을 쓰지 않는다.
- 동물 하나에 표정 하나(부품 1장).
- 테스트를 먼저 쓰고 빨강을 본 뒤 구현한다.

## 순서

### 1. 요청 정리

동물, 표정(한 단어, 예: 멍함·억울함·귀찮음), 쓰임(표지·쪽 그림)을 확인한다. 빠진 것이 있으면 묻는다.

### 2. 테스트 먼저 (빨강)

`tests/test_critters.py` 의 RegistryTest 에 새 이름과 표정을 넣는다.

```python
self.assertEqual(
    {k: a.mood for k, a in C.ANIMALS.items()},
    {"hamster": "멍함", "cat": "억울함", "bear": "귀찮음", "〈새 동물〉": "〈표정〉"},
)
```

```powershell
python -m unittest tests.test_critters -v
```

새 이름이 `ANIMALS` 에 없어 실패하는 것을 확인한다. PartTest(투명 모서리·채움 비율·PEN·FILL 색·같은 입력 같은 그림)는 모든 동물에 자동으로 돈다.

### 3. 그리기 (초록)

`tools/critters.py` 에 `def 〈동물〉(p: Pen):` 을 쓰고(독스트링에 표정과 그 표정을 만드는 특징), `ANIMALS` 에 `Animal(함수, "표정", (가로, 세로))` 로 등록한다.

- 몸·머리는 `ellipse` 나 `bezier` 점 목록으로 `p.blob`(채우고 선), 눈·입은 `p.curve`·`p.solid`, 털은 `p.fur`.
- 좌표는 부품 상자 안의 점(상자 크기는 등록한 값).

테스트가 모두 초록이 될 때까지 고친다.

### 4. 보여 주기

```powershell
python tools/critters.py --sheet 작게보기.png
```

시트 그림을 열어 사용자에게 보여 주고 표정이 읽히는지 묻는다. 시트는 assets 밖(임시 폴더)에 둔다.

### 5. 부품 저장 (사용자가 "좋아" 한 뒤)

```powershell
python tools/critters.py --parts assets/critters
```

### 6. 표지에 넣기 (따로 승인)

표지에 넣으려면 `tools/make_cover.py` 의 `PLACES` 에 자리(왼쪽 x, 바닥 y, 가로)를 넣고 `tests/test_make_cover.py` 를 돌린다. 글자 상자와 겹치면 add_extras 가 멈춘다. 새 표지는 `assets/cover-v2.png` 처럼 새 이름으로 만든다(book-publish 스킬 5절).

## 끝나면

- 바꾼 파일, 테스트 수, 시트·부품 경로를 보고한다.
- 커밋·push 는 사용자가 한다.
