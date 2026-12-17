"""읽기 전용 행정문서 검수. 문체는 참고, 원문 대조 차이는 확인 전 보류."""
import argparse
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SCRIPTS = HERE.parent / "slop-rewrite/scripts"
sys.path.insert(0, str(SCRIPTS))
import check_fidelity as fidelity  # noqa: E402

# 어미 전체를 고정하지 않고 상태 표지를 원문 순서대로 비교한다.
MARKERS = {
    "재량": r"(?:할|될|받을|줄|둘|갈|낼)\s*수\s*있",
    "의무": r"(?:하여|해|받아|되어|돼)야\s*(?:하|한|할|함|된|되)",
    "기대·전망": r"기대|전망|예상",
    "예정": r"예정|계획임|계획이다",
    "진행": r"(?:추진|진행|검토|시행|협의)\s*중",
    "검토 의견": r"검토 의견|검토안|검토 중|검토할|검토 필요|권고|제안",
    "결정": r"확정|의결|승인|결정",
    "적용 범위": r"대상자?만|에 한(?:함|정)|이내|이상|이하|초과|미만|한정|한하여",
    "완료": r"완료|달성했|달성하였",
    "예외": r"다만|제외|예외|한하여|한해",
    "고정": r"적극행정|지속가능경영|「[^」]+」|“[^”]+”|제\s*\d+\s*(?:조|항|호)",
}


# 상태 어미의 단순 반복은 같은 줄의 같은 대상에 한해 접는다.
def markers(text, label, pattern):
    if label != "진행":
        return re.findall(pattern, text)
    values = []
    for line in text.splitlines():
        previous = None
        for match in re.finditer(pattern, line):
            subject = [re.sub(r"(은|는|을|를)$", "", w) for w in line[:match.start()].split()[-2:]]
            key = (subject, match.group())
            if key != previous:
                values.append(match.group())
            previous = key
    return values


def bindings(text, names):
    """명시한 사업별로 다음 사업명 또는 줄 끝까지의 값을 모은다."""
    tokens = re.compile("|".join(map(re.escape, sorted(names, key=len, reverse=True))))
    facts = {name: [] for name in names}
    for line in text.splitlines():
        hits = list(tokens.finditer(line))
        for i, hit in enumerate(hits):
            end = hits[i+1].start() if i+1 < len(hits) else len(line)
            part = line[hit.end():end]
            numbers = re.findall(r"\d[\d,.]*\s*(?:억 원|만 원|만원|원|명|건|회|%p?|곳|개|일|월)?", part)
            values = [n.strip() for n in numbers]
            for label, pattern in MARKERS.items():
                values.extend(markers(part, label, pattern))
            facts[hit.group()].append(tuple(values))
    return facts


def changes(before, after, names=(), purposes=()):
    names = set(names)
    # 사업 순서 변경은 모든 표지가 명시된 사업 줄에 있을 때만 허용한다.
    def covered(text, pattern):
        for line in text.splitlines():
            if re.search(pattern, line) and not any(name in line for name in names):
                return False
        return True

    for label, pattern in MARKERS.items():
        # 사업 순서가 바뀌어도 사업별 결합은 아래에서 따로 확인한다.
        old_values = markers(before, label, pattern)
        new_values = markers(after, label, pattern)
        if len(names) > 1 and covered(before, pattern) and covered(after, pattern):
            old_values.sort()
            new_values.sort()
        if old_values != new_values:
            yield label
    if names:
        old, new = bindings(before, names), bindings(after, names)
        for name in sorted(names):
            if name not in before or before.count(name) != after.count(name):
                yield f"공식 명칭 {name}"
            elif sorted(old[name]) != sorted(new[name]):
                yield f"사업별 수치·상태 {name}"
    for purpose in purposes:
        if purpose not in before or purpose not in after:
            yield f"목적 문구 확인 {purpose}"
    for purpose in re.findall(r"(?m)^\s*(?:[○□-]\s*)?(?:추진\s*)?목적\s*[:：]\s*(.+)$", before):
        if purpose.strip() not in after:
            yield "목적 항목 변경 또는 누락"


def inspect(script, *args):
    result = subprocess.run([sys.executable, "-X", "utf8", str(script), *args],
                            cwd=ROOT, check=False)
    if result.returncode not in (0, 1):
        raise SystemExit(2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("text", type=Path)
    parser.add_argument("--orig", type=Path)
    parser.add_argument("--report", action="store_true")
    parser.add_argument("--name", action="append", default=[])
    parser.add_argument("--purpose", action="append", default=[])
    args = parser.parse_args()
    if any(not item.strip() for item in args.name + args.purpose):
        parser.error("명칭과 목적은 비워 둘 수 없습니다.")
    text = args.text.resolve()
    try:
        result = text.read_text(encoding="utf-8")
        original = args.orig.read_text(encoding="utf-8") if args.orig else None
    except (OSError, UnicodeError) as error:
        parser.error(str(error))
    if not result.strip() or (original is not None and not original.strip()):
        parser.error("빈 문서는 검사할 수 없습니다.")
    print("문체 참고용 · 문맥과 기존 양식 우선", flush=True)
    inspect(SCRIPTS / "check_ai_tells.py", "--genre",
            "개조식" if args.report else "줄글", str(text))
    if args.report:
        inspect(ROOT / "styleguides/report/scripts/check_report.py", str(text))
    if not args.orig:
        print("원문 대조 미실행")
        return 0
    od, pd, _ = fidelity.load_pair(str(args.orig), str(text), "md", False)
    findings, stats = fidelity.compare(od, pd)
    print(fidelity.fmt_text(findings, fidelity.summarize(findings), stats, od, pd))
    flags = list(changes(original, result, args.name, args.purpose))
    for flag in flags:
        print("확인 필요 ·", flag)
    if flags or findings:
        print("보류 · 원문과 대조하여 차이를 확인하세요.")
        return 1
    print("자동 탐지 차이 없음 · 목적과 의미는 별도로 대조하세요.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
