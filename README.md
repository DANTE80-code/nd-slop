# ND-SLOP

공공기관 행정문서의 초안을 작성하고 기존 글을 다듬는 한국어 AI 스킬입니다. 공문, 계획서, 업무보고서, 검토보고서 등 문서 유형에 맞춰 표현을 정리하고 원문과 대조해 수치나 행정적 의미가 달라진 곳을 짚습니다.

> **v2.0.0-beta.1 · 사용자 시험용**
> 공단 공식 배포용으로 확정된 버전이 아닙니다. 가상 자료로 시험하세요. 개인정보, 비공개 업무자료, 인증정보는 입력하지 마세요.

## 다운로드

| 제품 | 용도 | 설치 파일 |
|---|---|---|
| Enterprise | 기관 공통 문체를 적용합니다. 개인 취향을 읽거나 저장하지 않습니다. | [기관용 ZIP](packages/nd-slop-enterprise.zip) |
| Personal | 행정문서와 일반 한국어 글을 다듬습니다. 요청하면 개인 문체 메모를 적용합니다. | [개인용 ZIP](packages/nd-slop-personal.zip) |

원하는 ZIP을 열고 **Download raw file**을 눌러 저장하세요. [SHA-256 확인값](packages/SHA256SUMS)과 대조한 뒤 한 제품만 설치하세요.

[직원용 간편 안내](docs/nd-slop/phase4/quick.md) · [설치 및 사용 지침](docs/nd-slop/phase4/platforms.md) · [관리자 보안·라이선스 검토](docs/nd-slop/phase4/admin.md)

## 설치

| 환경 | 설정 방법 |
|---|---|
| ChatGPT 프로젝트 | 압축을 풀어 ChatGPT.md를 프로젝트 파일로 추가하고, 문서 작업 시 이 지침을 먼저 적용하도록 설정합니다. |
| Claude | 사용자 지정 스킬 설정에서 ZIP을 업로드합니다. Claude Code에서는 제품 폴더를 `.claude/skills/` 아래에 둡니다. |
| Gemini | Gemini.md 내용을 Gem 지침이나 대화 첫 입력에 넣습니다. |
| Codex | 압축을 푼 제품 폴더를 `.agents/skills/` 아래에 두고 새 세션에서 스킬을 호출합니다. |

## 처음 써 보기

**신규 작성**

> “상담 예약 누락을 줄이려고 8월부터 방문 전날 안내 문자를 보낼 예정입니다. 부서장 보고용 추진계획을 작성해 주세요.”

**사후 윤문**

> “아래 보고서에서 중복을 줄여 주세요. 사업명과 수치, 추진 단계는 유지해 주세요.”

**검토 전용**

> “문장은 고치지 말고 기대효과를 이미 달성한 성과처럼 쓴 곳만 짚어 주세요.”

AI가 문맥을 검토하고 Python 검사기가 원문과 후보의 차이를 찾습니다. 지침 파일만 사용하는 환경에서는 자동 검사가 실행되지 않습니다. 담당자가 최종 문서의 사실관계와 법적 의미를 원자료와 대조해 주세요.

## 시험 결과와 개발 기록

두 제품의 Python 검사기를 로컬에서 시험했습니다. 실제 서비스별 스킬 등록과 자동 호출, 독립적인 직원 평가는 아직 검증하지 않았습니다.

- [행정문체 가이드](.claude/skills/nd-slop/guide.md) · [검사기 소스](.claude/skills/nd-slop/check_admin.py)
- [9개 문서 유형 비교 자료](docs/nd-slop/phase3/README.md) · [4단계 시험 결과](docs/nd-slop/phase4/README.md) · [변경 이력](docs/nd-slop/phase4/CHANGELOG.md)

## 원저작자와 라이선스

ND-SLOP는 Byungjun Jang의 [slop-rewrite](https://github.com/byungjunjang/slop-rewrite)를 바탕으로 개발했습니다. 최초 포크 상태는 `archive/original-fork` 브랜치에 보존했습니다.

Copyright (c) 2026 Byungjun Jang · [MIT License 전문](LICENSE)

`styleguides/*/corpus/`의 수집 원문과 가이드에 인용된 예문은 MIT 적용 대상에서 제외됩니다. 각 자료의 권리는 원저작자에게 있습니다.
