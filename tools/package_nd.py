"""Build and verify reproducible review archives from an explicit source list."""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / '.claude/skills'
ADMIN = SKILLS / 'nd-slop'
DOCS = ROOT / 'docs/nd-slop/phase4'
DEST = ROOT / 'packages'
ENTRY = 'scripts/skills/nd-slop/check_admin.py'
PRODUCTS = ('personal', 'enterprise')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checksums(files):
    return ''.join(f'{digest(data)}  {key}\n' for key, data in sorted(files.items())).encode()


def rules():
    # Keep executable rule definitions, never the teaching examples or sources.
    source = (ROOT / 'principles/ai-tells-ko.md').read_text(encoding='utf-8')
    def table(prefix):
        return next(t for t in source.split('\n\n') if t.startswith(prefix)).strip()

    patterns = table('| ID | 범주 | 패턴 |')
    ids = re.findall(r'^\| (AT-\d+) \|', patterns, re.M)
    if len(set(ids)) != 71:
        raise ValueError('규칙 수나 표 형식 변경. 배포 전 검토 필요')
    header = table('| ID | 판정 질문 | 지양 예').splitlines()[:2]
    notes = '\n'.join(header + [f'| {rid} | 문맥 확인 | | | | | |' for rid in ids])
    return '\n\n'.join(['버전: nd4\n규칙 수: 71', table('| 왼쪽 헤더 |'), patterns, notes])+'\n'


def contents(product):
    name = 'nd-slop-' + product
    guide = (ADMIN/'guide.md').read_text(encoding='utf-8')
    policy = (DOCS/f'{product}.md').read_text(encoding='utf-8')
    source = (ADMIN/'SKILL.md').read_text(encoding='utf-8')
    header, body = source.split('---\n', 2)[1:]
    header = header.replace('name: nd-slop', 'name: '+name)
    if product == 'personal':
        header = header.replace('description: ', 'description: 일반 한국어 윤문과 개인 문체 선택 및 ')
    body = re.sub(r'## 제품별 적용.*?(?=## 장문 대조)', '', body, flags=re.S)
    body = body.replace('이 폴더의 guide.md와 루트의 principles/invariants.md를 읽는다.',
                        '아래 가이드에 따라 인용문·표·고정 양식과 사실관계를 보존한다.')
    body = body.replace('../slop-rewrite/references/modes.md의 동사와 금지 조건',
                        '요청한 작업과 명시적인 수정 금지 조건')
    body = body.replace('.taste.', '.edited.').replace('루트에서', 'SKILL.md가 있는 폴더에서')
    body = body.replace('python -X utf8 .claude/skills/nd-slop/check_admin.py',
                        'python -I -S -B -X utf8 '+ENTRY)
    body = body.replace(' --name "가상 사업명"', '')
    body += '\n'+policy+'\n'+guide
    standalone = re.sub(r'SKILL.md가 있는 폴더에서.*?(?=실행이 불가능하면)',
                        '이 지침만으로는 자동 검사를 실행할 수 없다. 수동으로 대조한다.\n\n',
                        body, flags=re.S)
    standalone = re.sub(r' --name에는.*?있다\.', '', standalone)
    standalone += '\n---\n\n'+(ROOT/'LICENSE').read_text(encoding='utf-8')
    files = {
        'SKILL.md': ('---\n'+header+'---\n'+body).encode(),
        'Gemini.md': standalone.encode(), 'ChatGPT.md': standalone.encode(),
        'LICENSE': (ROOT/'LICENSE').read_bytes(),
        'principles/ai-tells-ko.md': rules().encode(),
        'quick.md': (DOCS/'quick.md').read_bytes(),
        'platforms.md': (DOCS/'platforms.md').read_bytes(),
    }
    for script in ('nd-slop/check_admin.py','slop-rewrite/scripts/check_ai_tells.py',
                   'slop-rewrite/scripts/check_fidelity.py','styleguide-builder/scripts/metrics.py'):
        files['scripts/skills/'+script] = (SKILLS/script).read_bytes()
    report = 'styleguides/report/scripts/check_report.py'
    files[report] = (ROOT/report).read_text(encoding='utf-8').replace(
        "(예: '금속연맹, 전국 동시 시한부 파업 추진')", '').encode()
    files['SHA256SUMS'] = checksums(files)
    return {name+'/'+k:v for k,v in files.items()}


def archive(product):
    return DEST/f'nd-slop-{product}.zip'


def build():
    DEST.mkdir(exist_ok=True)
    for product in PRODUCTS:
        with zipfile.ZipFile(archive(product),'w') as z:
            for path, data in sorted(contents(product).items()):
                z.writestr(zipfile.ZipInfo(path),data,compress_type=zipfile.ZIP_DEFLATED)
    (DEST/'SHA256SUMS').write_bytes(checksums({archive(p).name:archive(p).read_bytes()
                                             for p in PRODUCTS}))


def verify(product):
    path = archive(product)
    expected = contents(product)
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(path) as z:
        if sorted(z.namelist()) != sorted(expected) or z.testzip():
            raise ValueError('ZIP 목록 또는 CRC 불일치')
        for file,data in expected.items():
            if z.read(file) != data:
                raise ValueError(file)
        for location in ('.agents/skills', '.claude/skills'):
            dest = Path(tmp)/location
            z.extractall(dest)
            root = dest/path.stem
            skill = (root/'SKILL.md').read_text(encoding='utf-8')
            if not skill.startswith('---\nname: '+path.stem+'\ndescription: ') or ENTRY not in skill:
                raise ValueError('진입점 불일치')
            if product == 'enterprise':
                for file,data in expected.items():
                    if re.search(rb'check_taste|taste/|check_all\.py|urlopen|import requests|import socket|collect\.py|to_artifact', data):
                        raise ValueError(file)
            a,b = Path(tmp)/'원문.md',Path(tmp)/'검토 결과.md'
            a.write_text('사업비 30만 원',encoding='utf-8')
            for text,opts,code in [('사업비 30만 원',[],0),('사업비 40만 원',['--report'],1)]:
                b.write_text(text,encoding='utf-8')
                r = subprocess.run([sys.executable,'-I','-S','-B','-X','utf8',ENTRY,b,'--orig',a,*opts],
                                   cwd=root,capture_output=True,encoding='utf-8')
                if r.returncode != code or (code and '판정 BLOCK' not in r.stdout):
                    raise RuntimeError(r.stderr+r.stdout)
            print(product,location,'OK',len(expected),'files')
    return path.name,path.read_bytes()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--verify-only',action='store_true')
    if not parser.parse_args().verify_only:
        build()
    verified = dict(verify(p) for p in PRODUCTS)
    if checksums(verified) != (DEST/'SHA256SUMS').read_bytes():
        raise ValueError('ZIP 해시 불일치')
