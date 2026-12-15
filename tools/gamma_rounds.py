"""Gamma 무료 요금제(한 번에 10장)로 50장 발표를 만들기: 10장씩 다섯 회차 원고 점검 + Google Slides 병합 스크립트.

    python tools/gamma_rounds.py                      # tools/gamma_rounds/ 의 round-1.md ~ round-5.md 점검·빌드
    python tools/gamma_rounds.py --dir 다른/폴더

round-N.md 는 Gamma '파일 가져오기' 에 그대로 올리는 본문이다(카드 사이는 '---' 한 줄).
점검: 회차마다 정확히 10장, 카드마다 제목 줄(# 또는 ##), 화면 글머리 5줄 이하·표 6줄 이하·화면 글자 수,
      회차 사이 제목 겹침, 빠진 회차. '(발표자 메모)' 줄은 화면에 안 나오므로 세지 않는다.
빌드(문제가 0일 때만):
  round-N-instructions.txt  기본 지시문(tools/gamma_upload_instructions.txt) + 회차 한 줄
  merge.gs                  다섯 회차가 다 있을 때. Google Apps Script: 다섯 Slides 를 순서대로 이어 붙이고
                            50장의 제목 순서를 원고와 대조한다.
표준 라이브러리만 쓴다.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
ROUNDS = 5
PER_ROUND = 10
MAX_BULLETS = 5
MAX_TABLE_ROWS = 6
MAX_SCREEN_CHARS = 280          # 12-10 원고 31장 가운데 가장 긴 카드가 268자
MEMO = "(발표자 메모)"
SEP = re.compile(r"^---\s*$", re.M)
TABLE_RULE = re.compile(r"^\|[\s:|-]+\|$")


def split_cards(text: str) -> list[str]:
    """'---' 만 있는 줄로 카드를 나눈다. 표 머리줄(|---|---|)은 나누지 않는다."""
    return [c.strip() for c in SEP.split(text) if c.strip()]


def title_of(card: str) -> str:
    first = card.strip().split("\n", 1)[0]
    m = re.match(r"#{1,2}\s+(.+)", first)
    return re.sub(r"\*\*|`", "", m.group(1)).strip() if m else ""


def _screen_lines(card: str) -> list[str]:
    lines = [l for l in card.split("\n")[1:] if l.strip()]
    return [l for l in lines if not l.startswith(MEMO)]


def check_round(n: int, cards: list[str]) -> list[str]:
    probs = []
    if len(cards) != PER_ROUND:
        probs.append(f"{n}회차: {len(cards)}장 (정확히 {PER_ROUND}장이어야 함)")
    for i, c in enumerate(cards, 1):
        where = f"{n}회차 {i}번째 카드"
        if not title_of(c):
            probs.append(f"{where}: 첫 줄에 제목(# 또는 ##)이 없음")
            continue
        scr = _screen_lines(c)
        bullets = sum(1 for l in scr if l.lstrip().startswith("- "))
        rows = sum(1 for l in scr if l.startswith("|") and not TABLE_RULE.match(l.strip()))
        chars = len("".join(scr))
        if bullets > MAX_BULLETS:
            probs.append(f"{where} '{title_of(c)}': 글머리 {bullets}줄 (최대 {MAX_BULLETS})")
        if rows > MAX_TABLE_ROWS:
            probs.append(f"{where} '{title_of(c)}': 표 {rows}줄 (최대 {MAX_TABLE_ROWS})")
        if chars > MAX_SCREEN_CHARS:
            probs.append(f"{where} '{title_of(c)}': 화면 글자 {chars}자 (최대 {MAX_SCREEN_CHARS})")
    return probs


def round_files(folder: Path) -> dict[int, Path]:
    out = {}
    for p in folder.glob("round-*.md"):
        m = re.fullmatch(r"round-(\d+)\.md", p.name)
        if m:
            out[int(m.group(1))] = p
    return dict(sorted(out.items()))


def check_all(folder: Path) -> tuple[list[str], list[str]]:
    """(문제 목록, 회차 순서대로 모은 제목 목록)."""
    files = round_files(folder)
    probs, titles, seen = [], [], {}
    if not files:
        probs.append(f"{folder} 에 round-1.md 가 없음")
    for n in range(1, (max(files) if files else 0) + 1):
        if n not in files:
            probs.append(f"{n}회차 원고(round-{n}.md)가 없음 — 회차는 1부터 순서대로")
    for n in files:
        if n > ROUNDS:
            probs.append(f"round-{n}.md: 회차는 {ROUNDS}까지")
    for n, p in files.items():
        cards = split_cards(p.read_text(encoding="utf-8"))
        probs += check_round(n, cards)
        for i, c in enumerate(cards, 1):
            t = title_of(c)
            if t and t in seen:
                probs.append(f"{n}회차 {i}번째 카드 제목 '{t}' 가 {seen[t]} 와 겹침 (병합 뒤 순서 확인이 안 됨)")
            seen.setdefault(t, f"{n}회차 {i}번째")
            titles.append(t)
    return probs, titles


def instructions(base: str, n: int) -> str:
    a, b = (n - 1) * PER_ROUND + 1, n * PER_ROUND
    return (base.rstrip() + "\n\n[회차]\n"
            f"- 이 본문은 {ROUNDS * PER_ROUND}장 발표 가운데 {n}회차({a}~{b}장)야. 카드는 정확히 {PER_ROUND}장.\n"
            "- 표지·차례·마무리 카드를 새로 만들지 마. 본문에 있는 카드만 만들어.\n"
            "- 다섯 회차 모두 같은 테마를 써. 나중에 Google Slides 에서 한 파일로 합친다.\n")


MERGE_GS = """// Gamma 회차 다섯 개(각 10장)를 Google Slides 한 파일(50장)로 합치고 순서를 확인한다.
// tools/gamma_rounds.py 가 만든 파일. 고치려면 회차 원고를 고치고 다시 만든다.
// 쓰는 법: script.google.com → 새 프로젝트 → 이 파일 전체 붙여 넣기 → ROUND_IDS 에 1~5회차
//          Google Slides 주소(또는 ID)를 순서대로 → mergeRounds 실행 → 실행 로그의 주소와 확인 결과를 본다.
const ROUND_IDS = ['', '', '', '', ''];
const PER_ROUND = %(per)d;
const MERGED_NAME = %(name)s;
const TITLES = %(titles)s;

function idOf_(s) {
  const m = String(s).match(/\\/d\\/([A-Za-z0-9_-]+)/);
  return m ? m[1] : String(s).trim();
}

function mergeRounds() {
  if (ROUND_IDS.some(function (s) { return !String(s).trim(); })) {
    throw new Error('ROUND_IDS 다섯 칸을 1회차부터 순서대로 모두 채우세요');
  }
  const srcs = ROUND_IDS.map(function (s, r) {
    const p = SlidesApp.openById(idOf_(s));
    const n = p.getSlides().length;
    if (n !== PER_ROUND) throw new Error((r + 1) + '회차가 ' + n + '장입니다(' + PER_ROUND + '장이어야 함)');
    return p;
  });
  const out = SlidesApp.create(MERGED_NAME);
  const blank = out.getSlides()[0];
  srcs.forEach(function (p) {
    p.getSlides().forEach(function (sl) { out.appendSlide(sl, SlidesApp.SlideLinkingMode.NOT_LINKED); });
  });
  blank.remove();
  Logger.log(out.getUrl());
  Logger.log(checkOrder_(out));
}

function slideText_(slide) {
  return slide.getShapes().map(function (sh) {
    try { return sh.getText().asString(); } catch (e) { return ''; }
  }).join('\\n');
}

function norm_(s) { return String(s).replace(/\\s+/g, ' ').trim(); }

function checkOrder_(pres) {
  const slides = pres.getSlides();
  const bad = [];
  if (slides.length !== TITLES.length) bad.push('장 수 ' + slides.length + ' (원고 ' + TITLES.length + ')');
  slides.forEach(function (sl, i) {
    if (i < TITLES.length && norm_(slideText_(sl)).indexOf(norm_(TITLES[i])) < 0) {
      bad.push((i + 1) + '장 제목이 다름: 원고 "' + TITLES[i] + '"');
    }
  });
  return bad.length ? '확인할 것 ' + bad.length + '\\n' + bad.join('\\n')
                    : TITLES.length + '장, 순서·제목 모두 같음';
}
"""


def merge_script(titles: list[str], name: str = "수학 비서 1권 발표 (50장)") -> str:
    return MERGE_GS % {"per": PER_ROUND, "name": json.dumps(name, ensure_ascii=False),
                       "titles": json.dumps(titles, ensure_ascii=False)}


def build(folder: Path, base: str | None = None) -> int:
    probs, titles = check_all(folder)
    for p in probs:
        print("고칠 것:", p)
    if probs:
        print(f"\n고칠 것 {len(probs)} — 만들지 않음")
        return 1
    if base is None:
        base = (ROOT / "tools" / "gamma_upload_instructions.txt").read_text(encoding="utf-8")
    files = round_files(folder)
    for n in files:
        out = folder / f"round-{n}-instructions.txt"
        out.write_text(instructions(base, n), encoding="utf-8")
        print(f"{n}회차: {PER_ROUND}장 OK → {out.name}")
    if len(files) == ROUNDS:
        (folder / "merge.gs").write_text(merge_script(titles), encoding="utf-8")
        print(f"merge.gs: {len(titles)}장 제목 순서 포함")
    else:
        print(f"merge.gs: {ROUNDS}회차가 다 모이면 만듦 (지금 {len(files)}회차)")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Gamma 10장 회차 원고 점검과 Google Slides 병합 스크립트")
    ap.add_argument("--dir", type=Path, default=ROOT / "tools" / "gamma_rounds")
    a = ap.parse_args(argv)
    return build(a.dir)


if __name__ == "__main__":
    sys.exit(main())
