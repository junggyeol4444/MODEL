# 2026-11-28 앞머리 실제 제작 및 원본 재확보 인계
## 원본 4장
Library 파일 목록(2026-11-26, images)에서 정확한 이름을 찾아 다운로드하고 시각적으로 열람했다. 기존 원본 ZIP도 확보하여 4장 모두 개별 PNG와 바이트 일치 및 ZIP CRC 정상 확인.
- 78be861f-0a4c-4973-9a72-0036aac3e0d1(1).png: file_000000008bdc81faa62f8b87779a394e (1448x1086)
- 6441cdb1-1bfd-443a-af25-dd90dbdcd214(1).png: file_000000006fac81fa8e5d8875c49699c5 (1448x1086)
- image(20261126-065408).png: file_00000000d3a08230807a7c44f7e3012e (1536x864)
- 다운로드(1).png: file_00000000797c820dbf121a2aae8981d2 (325x638)
- Xuanyuan_original_4_images.zip: file_000000000e1481faa58b35434ca4fed4
저장소에는 작은 압축 사본만 존재한다. 위 ID는 파일 라이브러리의 원본 검색 및 재다운로드 기준이며 원본 이미지의 GitHub 업로드를 완료한 것은 아니다.
## 제작
이전 성공 run 46142705614 / artifact 15261963508을 실제 다운로드, 렌더 열람, GLB 구조 확인. 머리카락 15개와 결합 메시 1개, 스킨·모프 없음. 원본은 뾰족하고 흐르는 머리카락, 선명한 눈매 및 비대칭 녹색/검정 의상과 금색 문양을 보여주는데 현재 렌더는 뭉친 머리와 흐린 얼굴이 크게 다르다. 과거 대화 전체가 아니라 검색 가능한 관련 기록 및 현재 지시를 확인했다.
- scripts/refine_fringe_shell.py, .github/workflows/xuanyuan-fringe-shell.yml
- 제작 commit 816a2c71ea592dd160a067338bf23bcfb6aa973c, run 46144774604 성공, artifact 15263064196. 다운로드 및 CRC 정상, BLEND/GLB 헤더 정상.
- 앞머리 열린 경계 430→0, 비정상 경계 430→14. 실제 렌더 비교에서 검은 접힘/균열 증가, 시각적 품질 실패. 채택 보류. Draco 라이브러리 미탑재 메시지 있으나 일반 GLB 내보내기는 성공.
- 대체 scripts/weld_fringe_seams.py, .github/workflows/xuanyuan-fringe-weld.yml, commit 72505a0c1063fa008fa157396c7fd72451db1403, run 46144907585. 최초 시각 기준 모델 46142705614에서 접합만 수행하는 방식. 위 실행 결과 확인 후 실제 렌더를 비교하여 채택 여부 판단.
- weld 스크립트 report의 max_surface_move_world 값은 실제 측정 이동량이 아니라 weld 허용거리임을 주의.
## 남은 범위
원본과 일치하는 앞머리 및 정수리/장발 조형과 얼굴 구조·눈·코·입, 피부, 결합 메시의 신체/의상/손/신발/장식 분리 및 재조형, UV/텍스처, 리토폴로지, 본/웨이트, 표정/립싱크, 물리, 실제 VRM·VRChat 검증. 현재 모델은 상용 완성품 아님.
다음: 대체 run의 로그, 아티팩트, 렌더 확인 후 검은 접힘 및 비정상 연결의 잔존 여부를 우선 수정. 성공 실행과 시각적 채택을 구분한다.

## 재실행 오류 수정
run 46144907585 실패: `python: can't open file '/home/runner/work/MODEL/MODEL/scripts/refine_fringe_weld.py': [Errno 2] No such file or directory`, exit 2. 실제 코드 경로 scripts/weld_fringe_seams.py로 워크플로 수정(commit 97efeaf79afb69728594d45adbb51d29a1fce7d4), 새 run 46144950339 실행. 결과 검증 전까지 채택 금지.
