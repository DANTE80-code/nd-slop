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

    def test_keep(self):
        sample = "○ 지속가능경영 내재화를 위한 교육 추진\n○ 적극행정 지원 체계 구축"
        r = self.run_pair(sample, sample, "--report")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("반드시 고칠 것", r.stdout)

    def test_empty(self):
        self.assertEqual(self.run_pair("점검 예정", "").returncode, 2)


if __name__ == "__main__":
    unittest.main()
