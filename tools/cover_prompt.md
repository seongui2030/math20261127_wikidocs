# 표지 만들기 프롬프트 — 「수학 비서 1권」

이 저장소의 표지 `assets/cover.png` 는 `tools/make_cover.py` 가 그립니다. 이 문서는 같은 표지를 **다른 도구**(이미지 생성 AI, Canva, Figma 등)로 만들거나 고쳐 달라고 할 때 붙여 넣는 지시문입니다. 「수학 비서 2권」은 같은 디자인에 **위쪽 라벨과 배지만** 다릅니다(맨 아래 "2권으로 바꿀 때").

```powershell
python tools/make_cover.py --book 1                          # -> assets/cover.png (이 저장소)
python tools/make_cover.py --book 1 --preview 작게.png       # 154x200 썸네일도 함께 (assets 밖에 저장)
```

## 1. 그대로 붙여 넣을 프롬프트 (한국어)

```
922 x 1200 px 세로형 전자책 표지를 만들어 줘. 책 이름은 「수학 비서 1권」.

[느낌] 갈색 크래프트지 위에 파란 볼펜으로 쓱쓱 그린 수업 노트. 손그림·아날로그·따뜻한 느낌.
[바탕] 크래프트지 베이지 #E8C086, 은은한 종이 결(밝은 반점 #F4D6A0)과 접힌 자국(세로 2줄·가로 1줄, 밝은 선).
[선화] 모든 그림은 파란 볼펜 #343CB2 의 손그림 선(굵기 3~7px, 살짝 떨리는 선). 색칠하지 않고 선만.
  - 위쪽(y 150~560)에 방 안을 보는 듯한 원근선: 천장 모서리 사선 두 개 + 가로선, 양쪽 세로 기둥.
  - 그 안에 아이콘 5개 (서로 겹치지 않게):
      왼쪽 위   좌표축과 포물선, 옆에 "y=x²"
      가운데 위 세로 사다리 가로대 3칸, 오른쪽에 아래부터 "하" "중" "상", 그 옆에 위로 가는 화살표
      오른쪽 위 휴대폰: 보기 ①~⑤ 다섯 줄, ③ 에 초록(#28964A) 체크 표시, 아래에 동그란 버튼
      왼쪽 아래 펼친 공책(왼쪽 쪽에 줄 3개, 오른쪽 쪽에 "∑")과 비스듬한 연필
      오른쪽 아래 삼각자(안쪽 작은 삼각형)와 반원 각도기(눈금)
  - 아이콘 사이를 짧은 파란 점선으로 이어 하나의 흐름처럼 보이게.
  - 로봇·사람·회사 로고·사진은 넣지 않음. 캐릭터는 tools/critters.py 의 세 동물(멍한 햄스터·억울한 고양이·귀찮은 곰)만,
    같은 파란 볼펜 선으로, 글자를 가리지 않는 자리(위쪽 벽 위, 물결선 위)에 작게.
[위쪽 라벨] 왼쪽 위(x 60, y 52), 짙은 갈색 #422C32 둥근 알약 안에 베이지 글자 "데이터부터 배포까지" (굵은 고딕 약 28px).
[제목] y 약 590, 왼쪽 정렬(x 60): "수학 비서" — 짙은 갈색 #422C32, 아주 굵은 고딕 약 140px,
       오른쪽 아래로 8px 쌓은 갈색 #96704F 입체 그림자.
[배지] 제목 바로 오른쪽, 제목 아래쪽 선에 맞춰: 연두 형광펜 #96DE46 띠 위에 "1권" (같은 갈색, 굵은 고딕 약 72px, 그림자 4px).
[부제목] y 약 830, 두 줄, 짙은 갈색 굵은 고딕 약 38px:
       "적응형 문항 엔진과 결정형 채점으로"  ← 이 줄 뒤에 연두 형광펜 #96DE46 띠(글자 아래쪽 절반)
       "만드는 학교 AI 튜터"
[아래 장식] y 약 1000 에 화면 폭 전체를 가로지르는 파란 볼펜 물결선 한 줄.
[맨 아래] y 약 1070, 가운데 정렬, 상자·칸·띠 없이 글자만:
       "초등학교  ∞  중학교  ∞  고등학교" — 짙은 갈색 굵은 고딕 약 46px,
       사이의 ∞ 두 개는 글자가 아니라 파란 볼펜으로 그린 무한대 고리(학교급을 잇는 연결 고리).
[글꼴] 맑은 고딕 Bold 또는 비슷한 굵은 한글 고딕.
[주의] 위에 적은 한글을 한 글자도 바꾸지 말 것. 저자명·출판사명·영문 장식 글자를 넣지 말 것.
       글자가 가장자리에서 잘리지 않게(좌우 여백 60px 이상). 154x200 썸네일에서도 "수학 비서" 가 읽혀야 함.
```

## 2. 이미지 생성 AI 용 (영문)

이미지 생성 AI 는 한글을 틀리게 그리는 경우가 많습니다. **그림만 영문 프롬프트로 만들고, 글자는 Canva·Figma 에서 1절의 위치에 얹는 것**을 권합니다.

```
Portrait e-book cover background, 922x1200, no text at all.
Warm brown kraft paper (#E8C086) with subtle paper grain and faint fold lines.
Hand-drawn blue ballpoint pen line art (#343CB2), slightly wobbly strokes, outline only, no fill:
a room seen in perspective in the upper half (ceiling corner lines and two side pillars),
inside it five math-class icons that do not overlap: coordinate axes with a parabola,
a three-rung ladder with an upward arrow, a smartphone showing five answer lines with a green check mark,
an open notebook with a sigma sign and a pencil, a set square and a protractor.
Short dashed blue lines connect the icons. A single wavy blue pen line across the lower part.
Leave the area from y=580 to y=960 and the bottom 140px empty for title text.
No robots, no people, no characters, no logos, no letters.
```

## 3. 정확히 맞출 글자

```
"데이터부터 배포까지"
"수학 비서"   "1권"
"적응형 문항 엔진과 결정형 채점으로"
"만드는 학교 AI 튜터"
"초등학교"   "중학교"   "고등학교"    (사이에 그린 ∞ 두 개)
```

## 4. 색

| 쓰임 | 색 |
|---|---|
| 바탕(크래프트지) | `#E8C086` |
| 종이 결·접힌 자국 | `#F4D6A0` |
| 볼펜 선화·물결선·∞ | `#343CB2` |
| 제목·부제·라벨 바탕·학교급 글자 | `#422C32` |
| 제목 입체 그림자 | `#96704F` |
| 형광펜(배지·부제 첫 줄) | `#96DE46` |
| 휴대폰 체크 | `#28964A` |

## 5. 다 만든 뒤 확인

- [ ] 한글이 3절과 한 글자도 다르지 않다
- [ ] 하단 학교급에 상자·칸이 없고, 사이가 ∞ 고리로 이어져 있다
- [ ] 로봇·사람·로고가 없다(아이콘은 사다리·휴대폰·그래프·삼각자·각도기·공책·연필, 캐릭터는 critters.py 세 동물만)
- [ ] QR 을 넣었다면 휴대폰으로 찍어 책 주소가 열린다(make_cover.py 는 "QR 다시 읽기: 같음" 을 출력)
- [ ] 154x200 썸네일에서 "수학 비서" 와 "1권" 이 읽힌다
- [ ] 2권 표지와 나란히 놓았을 때 라벨과 배지만 다르다

## 2권으로 바꿀 때

1절 프롬프트에서 아래 세 곳만 바꿉니다. 2권 저장소 `tools/cover_prompt.md` 에 2권용 전체 프롬프트가 있습니다.

| 바꿀 곳 | 1권 | 2권 |
|---|---|---|
| 책 이름 | 「수학 비서 1권」 | 「수학 비서 2권」 |
| 위쪽 라벨 | "데이터부터 배포까지" | "압축파일 하나로 따라 하는 교사 연수" |
| 배지 | "1권" | "2권" |
