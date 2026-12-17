# ND-SLOP 관리자 검토 안내

두 ZIP은 4단계 검토본이다. 공식 Release, 보안 인증, 플랫폼 승인 상태가 아니다. 두 제품 중 하나만 설치한다. [플랫폼 경로](platforms.md)와 [직원 안내](quick.md)를 참고한다.

## 배포 목록과 경계

제품별 최상위 폴더 이름은 nd-slop-personal 또는 nd-slop-enterprise다. 각각 13개 파일을 포함한다.

| 파일 | 용도 |
|---|---|
| SKILL.md | Claude와 Codex 진입점, 제품별 정책 및 공통 가이드 |
| ChatGPT.md, Gemini.md | 개별 플랫폼용 독립 지침과 MIT 전문 |
| quick.md, platforms.md | 직원용 예시와 설치 방법 |
| scripts/skills/nd-slop/check_admin.py | 읽기 전용 통합 검사 |
| scripts/skills/slop-rewrite/scripts/check_ai_tells.py, check_fidelity.py | 표현 탐지 및 원문 대조 |
| scripts/skills/styleguide-builder/scripts/metrics.py | 문장 분리 공통 모듈 |
| styleguides/report/scripts/check_report.py | 개조식 검사 |
| principles/ai-tells-ko.md | 실행용 규칙 71개와 표 헤더. 원문 예문은 제거 |
| LICENSE, SHA256SUMS | 원본 MIT 전문과 내부 파일 해시 |

다섯 Python 파일은 두 제품에서 바이트 단위로 같다. Personal은 일반 글쓰기와 사용자가 선택한 문체 메모를 지침으로 관리한다. 피드백을 자동 기록하거나 여러 대화 사이에 자동 동기화하지 않는다. Enterprise에는 개인용 지침이 없으며 수집기·발행기·개인 원장·등록기·외부 라이브러리는 두 제품 모두 넣지 않았다. 전체 개발 저장소에는 기존 개인용 도구가 남아 있으므로 ZIP만 배포 대상으로 삼는다.

검사기는 미리 지정한 표현·보고서 스크립트만 하위 프로세스로 호출하고 충실도 모듈은 직접 가져온다. 설정에서 임의 명령을 읽지 않는다. 호스트 AI의 웹 도구나 네트워크를 막는 장치가 아니다. 기관에서 승인한 계정·모델·작업 폴더와 입력 등급을 확인한다. 원문·결과·상세 로그에는 문서 내용이 포함될 수 있으므로 저장소나 외부 지원 채널에 올리지 않는다.

## 빌드 및 검증

신뢰하는 개발 커밋에서 아래 명령을 실행한다. 첫 명령은 packages 아래 검토본을 다시 쓴다. 받은 파일을 검증할 때는 두 번째 명령부터 실행한다.

    python -B tools/package_nd.py
    python -B tools/package_nd.py --verify-only
    python -B tools/test_packages.py

별도로 보관한 신뢰 가능한 해시와 ZIP을 먼저 비교한다. Linux에서는 packages 폴더에서 sha256sum -c SHA256SUMS를 실행한다. 압축 해제 후 각 제품 폴더에서도 같은 명령을 실행한다. SHA256SUMS는 자기 자신을 제외한다. 해시 파일까지 교체할 수 있는 공격에는 해시만으로 출처가 보증되지 않는다. 배포 전 기관의 서명 또는 승인 경로로 해시를 전달하고 설치본은 읽기 전용으로 관리한다.

검증 도구는 파일명과 중복, ZIP CRC, 승인 소스에서 생성한 바이트를 대조한 다음 임시 경로에서 실행한다. 도구는 검증에 성공한 뒤에도 호스트의 향후 변경을 감시하지 않는다.

## 라이선스와 최종 확인

Copyright (c) 2026 Byungjun Jang 및 원본 MIT 허가문을 보존한다. 수집 원문, 출처 목록, 사례집, HTML 표본, 이미지와 개인 가이드는 포함하지 않는다. 규칙표는 실행 정의만 쓰고 설명표 예문을 비웠다. 보고서 진단문에 있던 외부 제목 예시도 빌드에서 제외했다. 차기 규칙 변경 시 표 내부의 권리와 새 의존성을 다시 검토한다.

공식 배포 전에 설치 대상별 권한과 업로드 형식, 실제 스킬 호출, 사용자 평가, 기관 보안·법무 검토, 해시 전달 경로, 이전 버전 복원 절차를 확인한다. 자동 검사가 실행되지 않는 환경에서 검사 완료로 표시하지 않는지도 점검한다.
