# ND-SLOP 4단계 변경 이력

기준 커밋 609d99c에서 nd-slop/phase4를 분기했다. b441346에 1단계 기준선·CI 로그·설계안을 별도 보존했다. 작업 전후 해시와 민감정보 포함 여부를 확인했다.

- check_admin.py와 test_admin.py에 네 등급, 제목과 반복 조정, 허용 검사기 경로, 기존 위험 사례 차단 회귀 검사를 추가했다. 제목 일부 변경이 누락되던 시험을 보완했다.
- SKILL.md와 guide.md에 직원 응답 절차, 검토 전용 제약, 계획·실적분석·경영평가의 문맥 판단 기준을 반영했다.
- check_ai_tells.py는 공통 metrics.py를 형제 스킬의 상대 경로에서 읽는다. 루트 .claude 경로에 종속되지 않는다.
- tools/recheck.py는 3단계 후보를 읽어 재검사한다. tools/package_nd.py가 개인용·기관용 검토본을 만들고 tools/test_packages.py가 엔진 동일성과 변조 검출을 확인한다.
- 기존 AGENTS.md, MIT LICENSE, 3단계 비교 문서와 사용자 평가표를 변경하지 않았다.
