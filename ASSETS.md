# 에셋 출처 (ASSETS)

유료 자료와 유료 API는 쓰지 않았습니다.

## 외부에서 가져온 것

| 자료 | 쓰인 곳 | 라이선스 | 출처 |
|---|---|---|---|
| MakeHuman 기본 인체 메시, 형태 변형(타깃), 골격 가중치 | 모든 인물의 머리와 손, 옷 안쪽 몸 | CC0 1.0 | MakeHuman 커뮤니티(Data Collection AB, Joel Palmius, Jonas Hauquier). npm 패키지 `ara3d-data` 1.4.0에 재배포된 파일을 사용 |
| MakeHuman 피부·눈·눈썹·속눈썹 텍스처, 짧은 머리(`short02`), 구두(`shoes02`) | 인물 | CC0 1.0 | 위와 같음 |
| 올림머리 `rehmanpolanski_hair_bun_brown` | 기모노 여성, 러시아 여성 | CC0 1.0 | MakeHuman 커뮤니티 hair01 팩 (RehmanPolanski), 위 패키지에 포함 |

`ara3d-data`의 `assets/LICENSE.txt`에 CC0 표기가 있습니다. 같은 패키지에 든 CMU 모션 캡처 기반 동작은 CC0가 아니어서 **쓰지 않았습니다**.

### 글꼴 (CC0가 아니라 SIL OFL 1.1)
글꼴은 요청의 CC0 대상(재질·HDRI·모델·소리)에 들지 않아 무료 배포가 허용된 OFL 글꼴을 썼습니다.
- 나눔명조 (`@fontsource/nanum-myeongjo`), 송명 (`@fontsource/song-myung`), Old Standard TT (`@fontsource/old-standard-tt`)
- 텍스처 속 글자(역 표지판, 시계, 지도)를 그릴 때 Liberation Serif(OFL)와 문천역 정흑(WenQuanYi Zen Hei, GPL v2 + 글꼴 포함 예외)으로 그림을 만들었습니다. 글꼴 파일 자체는 저장소에 없습니다.

## 직접 만든 것 (이 저장소의 코드가 생성)

| 자료 | 만드는 코드 |
|---|---|
| 외투, 군복, 프록코트, 기모노, 바지, 장화, 모자, 수염, 소총, 군도, 악기 | `tools/garments.py`, `tools/outfits.py`, `tools/build_chars.py` (주름은 Blender 천 시뮬레이션) |
| 돌바닥, 벽, 나무, 벽돌, 자갈, 철판, 연기, 표지판, 시계, 철도 지도, 천 | `tools/build_textures.py` |
| 하얼빈역, 찻집, 열차, 권총, 트레일러용 방 | `src/world/*.ts` |
| 인물 동작 전부 | `src/chars/clips.ts`, `src/chars/hero.ts` |
| 하늘과 조명 (HDRI 미사용) | `src/gfx/globals.ts`, `src/world/look.ts` |
| 효과음, 행진곡, 음악, "코레아 우라" 음성 | `tools/synth.py`, `tools/build_trailer_audio.py` |

## 라이브러리
three.js(MIT), Vite(MIT), TypeScript(Apache-2.0). 제작 도구로 Blender `bpy`(GPL), NumPy, SciPy, Pillow, FFmpeg, Playwright를 썼으며 게임 배포물에는 들어가지 않습니다.
