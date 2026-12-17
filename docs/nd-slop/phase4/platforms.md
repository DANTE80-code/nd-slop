# 설치와 실행 경로

제품별 ZIP 하나에 공통 엔진과 네 환경의 진입 자료가 들어 있다. 같은 프로젝트에서는 한 제품만 사용한다. 설치 후 quick.md의 합성 요청으로 신규 작성과 검토 전용을 각각 시험한다.

| 환경 | 적용 순서 | 검증 범위 |
|---|---|---|
| ChatGPT 프로젝트 | ZIP을 풀어 ChatGPT.md를 프로젝트 파일에 추가한다. 프로젝트 지침에 “문서 요청 시 ChatGPT.md의 ND-SLOP 지침을 먼저 적용하고 자동 검사 실행 여부를 구분한다”를 입력한다. | 단일 문서 경로 확인. 실제 프로젝트 미검증 |
| Claude Skills | 사용자 지정 스킬을 허용한 환경에서 제품 ZIP을 업로드한다. 최상위 단일 폴더의 SKILL.md에 name과 description이 있다. Claude Code는 그 폴더를 프로젝트 .claude/skills/ 아래 둔다. | 형식과 로컬 상대 경로 확인. Claude 등록·실행 미검증 |
| Gemini | Gemini.md의 내용을 Gem 지침 또는 대화 첫 입력으로 넣고 자료와 요청을 제공한다. | 지침 파일 확인. 서비스 미검증 |
| Codex | 제품 폴더를 프로젝트 .agents/skills/ 아래 복사한다. 세션을 다시 시작해 스킬 이름으로 호출한다. | 임시 프로젝트의 동일 경로에서 Python 실행 확인. 자동 발견·호출 미검증 |

ChatGPT와 Gemini의 문서만으로 Python 검사가 실행되지는 않는다. 별도 실행 환경이 없으면 수동 대조로 한정한다. 호스트별 관리자 설정, 파일 제한, 업로드 정책, 도구 지원은 설치 전 확인한다.

관리자용 실행 점검은 압축을 푼 제품 폴더에서 Python 3.12로 수행한다. 검사 대상은 UTF-8 텍스트 또는 Markdown이다.

    python -I -S -B -X utf8 scripts/skills/nd-slop/check_admin.py 후보.md --orig 원문.md --report

줄글은 --report를 뺀다. 원문이 없으면 대조 미실행으로 취급한다. 종료 0은 PASS 또는 INFO, 1은 REVIEW 또는 BLOCK, 2는 입력·검사 오류다. 예외나 비정상 종료는 검사 실패로 처리한다.
