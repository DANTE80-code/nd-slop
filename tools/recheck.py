"""3단계 고정 후보와 공통 원문 대조. 저장소 루트에서 실행."""
import csv
import re
import subprocess
import sys
import tempfile
from pathlib import Path

DATA = Path('docs/nd-slop/phase3')
SCRIPT = '.claude/skills/nd-slop/check_admin.py'


def pairs():
    with (DATA/'scores.csv').open(encoding='utf-8-sig') as stream:
        rows = list(csv.reader(stream))[1:]
    for n in range(1, 10):
        text = (DATA/f'{n}.md').read_text()
        parts = re.split(r'^## (.+)\n', text, flags=re.M)
        docs = {k: v.split('\n# 사후')[0].strip().replace('### ', '## ', 1)+'\n'
                for k, v in zip(parts[1::2], parts[2::2])}
        for mode in ['신규', '윤문']:
            keys = {r[4]: f'{mode} 후보 {r[3]}' for r in rows
                    if r[0] == str(n) and r[2] == mode}
            source = keys['A'] if mode == '신규' else '공통 원문'
            opts = ['--report'] if 2 <= n <= 7 else []
            if n == 3:
                opts.extend(['--name', '가람길', '--name', '누리길'])
            yield f'{n}{mode}', docs[source], docs[keys['C']], opts


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as temp:
        a, b = Path(temp)/'a.md', Path(temp)/'b.md'
        for key, orig, result, options in pairs():
            a.write_text(orig, encoding='utf-8')
            b.write_text(result, encoding='utf-8')
            r = subprocess.run([sys.executable, '-B', '-X', 'utf8', SCRIPT, b, '--orig', a, *options],
                               capture_output=True, text=True)
            if r.returncode not in (0, 1) or r.stderr:
                raise RuntimeError(r.stderr)
            print(key, r.returncode, *[s for s in r.stdout.splitlines()
                  if s.startswith(('[F', '확인 필요','INFO','REVIEW','BLOCK','PASS','판정'))], sep=' | ')
