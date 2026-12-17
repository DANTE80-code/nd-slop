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
    "예정": r"예정|계획임",
    "진행": r"(?:추진|진행|검토|시행|협의)\s*중",
    "완료": r"완료|달성했|달성하였",
    "예외": r"다만|제외|예외|한하여|한해",
    "고정": r"적극행정|지속가능경영|「[^」]+」|“[^”]+”|제\s*\d+\s*(?:조|항|호)",
}


def changes(before, after, names=()):
    for label, pattern in MARKERS.items():
        if re.findall(pattern, before) != re.findall(pattern, after):
            yield label
    for name in names:
        if before.count(name) != after.count(name):
            yield f"공식 명칭 {name}"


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
    args = parser.parse_args()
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
    flags = list(changes(original, result, args.name))
    for flag in flags:
        print("확인 필요 ·", flag)
    if flags or findings:
        print("보류 · 원문과 대조하여 차이를 확인하세요.")
        return 1
    print("자동 탐지 차이 없음 · 목적과 의미는 별도로 대조하세요.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
