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
            if sorted(filter(bool, old[name])) != sorted(filter(bool, new[name])):
                yield f"사업별 수치·상태 {name}"
    for purpose in purposes:
        if purpose not in before or purpose not in after:
            yield f"목적 문구 확인 {purpose}"
    for purpose in re.findall(r"(?m)^\s*(?:[○□-]\s*)?(?:추진\s*)?목적\s*[:：]\s*(.+)$", before):
        if purpose.strip() not in after:
            yield "목적 항목 변경 또는 누락"


LEVELS = ("PASS", "INFO", "REVIEW", "BLOCK")


def title_grade(before, after):
    pattern = r"금지|불가|제한|폐지|중단|잠정|미확정|취소"
    def protected(text):
        return re.findall(pattern, " ".join(re.findall(r"(?m)^#{1,6} .+$", text)))
    return "INFO" if protected(before) == protected(after) else "REVIEW"


def finding_grade(f, before, after):
    if f.rule in {"F1", "F2"} or f.severity == "S1":
        return "BLOCK"
    if f.rule == "F4":
        return title_grade(before, after)
    if f.rule == "F5":
        # 내용까지 크게 줄어들면 형식 변경으로 단정하지 않는다.
        return "INFO" if len(after.strip()) >= .8 * len(before.strip()) else "REVIEW"
    if f.rule == "F3":
        if f.detail.endswith(": 이상") and f.excerpt.startswith("이상으로 "):
            return "INFO"
        if (f.detail.endswith(": 감면") and f.excerpt.startswith("#")
                and "감면" in before and "감면" in after):
            return "INFO"
        # 본문 조건을 그대로 둔 채 붙인 짧은 항목 표지
        if (f.side == "polished" and f.excerpt.endswith("경우")
                and f.excerpt.split(" 경우")[0] in before
                and any(line.strip() in after and f.excerpt.split(" 경우")[0] in line
                        for line in before.splitlines() if len(line) > len(f.excerpt))):
            return "INFO"
    return "REVIEW"


def flag_grade(label, before, after):
    if label.startswith("사업별"):
        return "BLOCK"
    if label.startswith("공식 명칭 "):
        name = label.removeprefix("공식 명칭 ")
        if name not in before:
            return "REVIEW"
        if name in after and before.count(name) > after.count(name):
            return "INFO" if re.sub(r"\s+", "", before.replace(name, "")) == re.sub(
                r"\s+", "", after.replace(name, "")) else "REVIEW"
        return "BLOCK"
    if label not in MARKERS:
        return "REVIEW"
    pattern = MARKERS[label]
    old, new = markers(before, label, pattern), markers(after, label, pattern)
    if label == "고정" and set(old) == set(new) and any(after.count(x) > before.count(x)
                             for x in ("적극적인 행정", "지속 가능한 경영")):
        return "REVIEW"
    if label == "고정" and set(old) == set(new) and len(new) < len(old):
        # 조직명 반복만 허용. 법령·인용문 개수는 계속 대조한다.
        if all(old.count(x) == new.count(x) or x in ("적극행정", "지속가능경영")
               for x in set(old)):
            return "INFO"
    if label == "검토 의견":
        # 의견을 표시한 문장 머리를 같은 의견의 소제목으로 옮긴 경우
        def simplify(text):
            return re.sub(r"(?m)^(?:□ 검토 의견$|○ 검토 의견은 )", "", text)
        if "권고" in before and "권고" in after and (
                markers(simplify(before), label, pattern) == markers(simplify(after), label, pattern)):
            return "INFO"
    if label in ("기대·전망", "검토 의견", "적용 범위"):
        def body(text):
            return re.sub(r"(?m)^(?:□\s*(?:기대효과(?: 및 후속 검토)?|검토 의견)\s*$|이상으로 )", "", text)
        if markers(body(before), label, pattern) == markers(body(after), label, pattern):
            return "INFO"
    if label == "재량":
        # 편의 설명의 가능 표현. 권한·자격·금지 문구는 계속 검토한다.
        optional = r"(?:편리하게|손쉽게)\s+(?:\w+[을를]\s+)?\w+할\s*수\s*있도록"
        if (not re.search(r"허가|승인|법령|규정|재량|금지|지원|감면|면제|부과|지급|선정|취소", before + after)
                and markers(re.sub(optional, "", before), label, pattern)
                == markers(re.sub(optional, "", after), label, pattern)):
            return "INFO"
        if not re.search(r"지원|허가|승인|감면|면제|부과|지급|규정|선정|취소", before+after):
            return "REVIEW"
    if label in ("진행", "예정", "검토 의견", "기대·전망") and set(old) == set(new):
        return "REVIEW"
    return "BLOCK"


def inspect(script, *args):
    if script not in (SCRIPTS / "check_ai_tells.py", ROOT / "styleguides/report/scripts/check_report.py"):
        raise ValueError("허용되지 않은 검사기")
    result = subprocess.run([sys.executable, "-I", "-S", "-B", "-X", "utf8", str(script), *args],
                            cwd=ROOT, check=False, capture_output=True, encoding="utf-8")
    print(result.stdout, end="")
    if result.stderr:
        print(result.stderr, file=sys.stderr)
        raise SystemExit(2)
    if result.returncode not in (0, 1):
        raise SystemExit(2)
    return bool(re.search(r"(?m)^[- ]*H\d+|^.*\[AT-\d+", result.stdout))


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
    style = inspect(SCRIPTS / "check_ai_tells.py", "--genre",
            "개조식" if args.report else "줄글", str(text))
    if args.report:
        style |= inspect(ROOT / "styleguides/report/scripts/check_report.py", str(text))
    grades = ["INFO" if style else "PASS"]
    if not args.orig:
        print("판정", grades[0])
        print("원문 대조 미실행")
        return 0
    od, pd, _ = fidelity.load_pair(str(args.orig), str(text), "md", False)
    findings, stats = fidelity.compare(od, pd)
    print(fidelity.fmt_text(findings, fidelity.summarize(findings), stats, od, pd))
    headings = r"(?m)^#{1,6} .+$"
    if (re.findall(headings, original) != re.findall(headings, result)
            and not any(f.rule == "F4" for f in findings)):
        grade = title_grade(original, result)
        grades.append(grade)
        print(grade, "표제 구성 변경")
    flags = list(changes(original, result, args.name, args.purpose))
    for f in findings:
        grade = finding_grade(f, original, result)
        grades.append(grade)
        print(grade, f.rule, f.detail)
    for flag in flags:
        grade = flag_grade(flag, original, result)
        grades.append(grade)
        print(grade, flag)
    level = max(grades, key=LEVELS.index)
    print("판정", level)
    if level in ("BLOCK", "REVIEW"):
        print("보류 · 원문과 자료를 재검토하고 수정한 경우 재검사하세요.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
