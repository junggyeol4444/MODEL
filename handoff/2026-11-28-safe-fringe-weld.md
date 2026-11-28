# 2026-11-28 안전한 앞머리 경계 접합
- 시작 main 5e9cf1f1c02e602acd658c502cbcac5985e29ea2. 워크플로 목록은 contents/.github/workflows 경로에서 21개 확인(직접 actions/workflows 목록 조회는 400). 직전 46144950339 로그에서 면 388→384, 경계 430→240으로 AssertionError, exit 1 확인.
- 최신 성공 run 46144774604, artifact 15263064196 재다운로드, CRC 정상, BLENDER-v403 및 GLB 2 헤더 확인. 원본 ZIP 4장과 개별 PNG 바이트 일치 및 CRC 정상. 원본 시트와 최신 비교 렌더 직접 열람. 최신 모델의 검은 접힘/균열과 원본의 가는 가닥형 헤어 불일치 확인.
- 최신 shell 전체 씬을 입력으로 사용하되 시각적 실패 파츠 Hair_Frontal_Extracted만 run 46142705614의 수정 전 외부 표면으로 복구. 나머지 모델 유지. 면·루프·UV 서명 보존 및 3면 이상 공유 경계 증가 금지.
- scripts/refine_fringe_safe_weld.py 및 .github/workflows/xuanyuan-fringe-safe-weld.yml 신규 생성. commit 83e2142dac91038c28d7e270024abda91a824c32, run 46148659950 실패. 로그 AssertionError: ({'vertices':468,'faces':388,'boundary':430,'nonmanifold':430,'overfull':0,'loops':1164},0,176), exit 1. 로그 첫 조회 404 BlobNotFound, 작업 종료 후 재조회 성공.
- 접합 중간 단계에서 경계 동일 허용하도록 수정. commit d32055eaa1c58b704a9d3892d03da51e7fe04d13, run 46148739003. 면/UV 검증은 유지. 최종 아티팩트 및 전후 렌더를 다운로드해 검증하기 전 채택 금지.
- 남은 작업: 헤어 실루엣/장발 조형과 두피/얼굴/안구/입/손/의상/장식 분리 및 조형, 리토폴로지, UV/텍스처, 본/웨이트, 표정/립싱크, 물리, VRM/VRChat 실제 검증. 원본 ZIP은 Library에 존재하며 GitHub 원본 업로드 미완료. 전체 이전 대화 원문은 접근하지 못해 현재 대화 및 이전 인계 사용.
