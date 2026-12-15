"""render.ps1 이 뽑은 PNG 를 네 장씩 한 그림(2x2)으로 묶는다. 장 번호를 왼쪽 위에 빨간 글씨로 쓴다.

    python slides/src/sheet.py <PNG 폴더> <저장 앞이름>            # 모든 장 → 앞이름-1.png, 앞이름-2.png …
    python slides/src/sheet.py <PNG 폴더> <저장 앞이름> 3 7 12     # 고친 장만 → 앞이름-1.png

PowerPoint 가 만드는 파일 이름(슬라이드1.PNG, Slide1.PNG …)은 언어마다 달라서 끝의 숫자로 순서를 정한다.
"""
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw


def slides(folder):
    found = {}
    for p in Path(folder).iterdir():
        m = re.search(r"(\d+)\.png$", p.name, re.I)
        if m:
            found[int(m.group(1))] = p
    return found


def main(argv):
    folder, prefix, picks = argv[0], argv[1], [int(a) for a in argv[2:]]
    found = slides(folder)
    ids = picks or sorted(found)
    outs = []
    for g in range(0, len(ids), 4):
        sheet = Image.new("RGB", (1600, 900), "gray")
        for k, i in enumerate(ids[g:g + 4]):
            x, y = (k % 2) * 804, (k // 2) * 452
            sheet.paste(Image.open(found[i]).convert("RGB").resize((796, 448)), (x, y))
            ImageDraw.Draw(sheet).text((x + 5, y + 5), str(i), fill="red")
        out = f"{prefix}-{g // 4 + 1}.png"
        sheet.save(out)
        outs.append(out)
    print("\n".join(outs))


if __name__ == "__main__":
    main(sys.argv[1:])
