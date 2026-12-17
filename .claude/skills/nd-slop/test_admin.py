"""합성 자료만 쓰는 ND-SLOP 회귀 검사."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).with_name("check_admin.py").resolve()


class AdminTests(unittest.TestCase):
    def run_pair(self, source, draft, *options):
        with tempfile.TemporaryDirectory() as folder:
            a = Path(folder) / "가상 자료.md"
            b = Path(folder) / "검토 후보.md"
            a.write_text(source, encoding="utf-8")
            b.write_text(draft, encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-X", "utf8", SCRIPT, b, "--orig", a, *options],
                capture_output=True, encoding="utf-8", cwd=folder)
            self.assertEqual(a.read_text(encoding="utf-8"), source)
            self.assertEqual(b.read_text(encoding="utf-8"), draft)
            self.assertEqual(set(Path(folder).iterdir()), {a, b})
            return result

    def test_hold(self):
        for a, b, reason in [
            ("기관은 비용을 지원할 수 있다.", "기관은 비용을 지원해야 한다.", "재량"),
            ("처리기간 단축이 기대된다.", "처리기간을 단축했다.", "기대"),
            ("사업비는 3천만 원이다.", "사업비는 5천만 원이다.", "F1"),
            ("지원 대상은 10명 이하이다.", "지원 대상은 10명 미만이다.", "F3"),
            ("점검 추진 중", "점검 완료", "진행"),
            ("다만, 섬 지역은 제외함", "섬 지역도 포함함", "예외"),
            ("「가상법」 제3조", "「가상법」 제4조", "고정"),
            ("푸른마당 추진", "초록마당 추진", "공식 명칭"),
            ("적극행정 교육", "적극적인 행정 교육", "고정"),
        ]:
            with self.subTest(a=a):
                r = self.run_pair(a, b, "--name", "푸른마당")
                self.assertEqual(r.returncode, 1, r.stderr)
                self.assertIn(reason, r.stdout)
                self.assertIn("보류", r.stdout)
                self.assertIn("판정 BLOCK", r.stdout, r.stdout)

    def test_keep(self):
        sample = "○ 지속가능경영 내재화를 위한 교육 추진\n○ 적극행정 지원 체계 구축"
        r = self.run_pair(sample, sample, "--report")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("반드시 고칠 것", r.stdout)

    def test_projects(self):
        a = "가람 10건 완료\n누리 20건 예정"
        for b in ("가람 20건 완료\n누리 10건 예정", "가람 10건 예정\n누리 20건 완료"):
            r = self.run_pair(a, b, "--name", "가람", "--name", "누리")
            self.assertIn("사업별 수치·상태", r.stdout)
            self.assertIn("판정 BLOCK", r.stdout)
            self.assertEqual(r.returncode, 1)
        r = self.run_pair(a, "누리 20건 예정\n가람 10건 완료",
                          "--name", "가람", "--name", "누리")
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_meaning(self):
        for a, b, tag in [
            ("지급 검토 중", "지급 확정", "결정"),
            ("목적: 누락 방지\n문자 발송", "문자 발송", "목적"),
            ("입주자에 한정", "입주자", "적용 범위"),
            ("지원을 권고함", "지원을 의결함", "검토 의견"),
        ]:
            with self.subTest(a=a):
                r = self.run_pair(a, b)
                self.assertEqual(r.returncode, 1)
                self.assertIn(tag, r.stdout)
        r = self.run_pair("누락 방지를 위해 발송", "발송", "--purpose", "누락 방지")
        self.assertIn("목적 문구", r.stdout)

    def test_repetition(self):
        a = "○ 현재 안내판 교체 작업을 진행 중이며, 현재까지 교체 작업은 진행 중임"
        r = self.run_pair(a, "○ 현재까지 안내판 교체 진행 중")
        self.assertEqual(r.returncode, 0, r.stdout)
        r = self.run_pair("설계 진행 중, 시공 진행 중", "설계 진행 중")
        self.assertEqual(r.returncode, 1)

    def test_grades(self):
        for a, b, grade in [
            ("접수 마감", "접수 마감", "PASS"),
            ("## 조사 안내", "## 자료실 조사 안내", "INFO"),
            ("## 출입 금지", "## 출입", "REVIEW"),
            ("이상으로 안내를 마칩니다.\n접수 마감", "접수 마감", "INFO"),
            ("편리하게 반납할 수 있도록 설치", "반납 편의를 위해 설치", "INFO"),
            ("지원할 수 있다.", "지원해야 한다.", "BLOCK"),
            ("처리기간 단축이 기대된다.", "처리기간을 단축했다.", "BLOCK"),
            ("접수 10건", "접수 20건", "BLOCK"),
            ("10명 이상", "10명 이하", "BLOCK"),
            ("실적 검토 중", "실적 확정", "BLOCK"),
            ("적극행정 적극행정 교육", "적극행정 교육", "INFO"),
        ]:
            with self.subTest(a=a):
                r = self.run_pair(a, b)
                self.assertIn("판정 " + grade, r.stdout, r.stdout)
                self.assertEqual(r.returncode, int(grade in ("REVIEW", "BLOCK")))

    def test_empty(self):
        self.assertEqual(self.run_pair("점검 예정", "").returncode, 2)


if __name__ == "__main__":
    unittest.main()
