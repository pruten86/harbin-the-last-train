# HARBIN : THE LAST TRAIN (하얼빈 : 마지막 열차)

가상 게임 콘셉트의 플레이 가능한 3D 데모와 3분 트레일러입니다. 플레이어는 안중근이 되어 1909년 10월 26일 아침 하얼빈역에서 임무를 수행합니다. 실제로 출시되는 게임이 아닙니다.

> 역사는 한순간에 바뀌지 않는다. 누군가의 결단으로 바뀐다.

![기준 화면](docs/keyframe.jpg)

## 실행 방법

필요한 것: Node.js 20 이상, WebGL2가 되는 최신 크롬·엣지·파이어폭스, 외장 또는 최신 내장 그래픽

```bash
npm install
```

```bash
npm run dev
```

터미널에 나오는 주소(보통 `http://127.0.0.1:5173`)를 브라우저로 엽니다. 배포용으로 묶으려면 `npm run build` 뒤에 `npm run preview`를 실행합니다. 결과는 `dist/`에 있고 어느 정적 서버에나 올릴 수 있습니다(파일을 더블클릭해서는 열리지 않습니다).

| 주소 뒤에 붙이기 | 하는 일 |
|---|---|
| `?q=low`, `?q=medium`, `?q=high` | 화질 지정 (게임 중 F2로도 바뀜) |
| `?trailer=1` | 트레일러를 실시간으로 재생. 클릭하면 소리와 함께 시작 (`&t=135`로 시작 시각 지정) |
| `?mute=1` | 소리 끄기 |

화면이 느리면 내부 해상도가 자동으로 내려갑니다. 그래도 느리면 `?q=low`를 쓰세요.

## 조작

| 키 | 동작 |
|---|---|
| W A S D / 마우스 | 이동 / 시점 |
| Shift | 빠르게 (경비가 보면 의심을 산다) |
| Q | 집중 시야. 경비와 단서가 강조된다 |
| E | 앉기, 기둥에 기대기, 일어서기 |
| C | 와이드 시네마틱 카메라 |
| 우클릭 / 좌클릭 | 조준 / 첫 발 (마지막 단계에서만) |
| Space | 브리핑·연출 넘기기 |
| R | 엔딩 뒤 처음부터 다시 |
| Esc | 일시정지 |

게임패드의 두 스틱과 왼쪽 어깨 버튼(집중 시야)도 이동과 시점에 쓸 수 있지만, 상호작용과 사격은 키보드·마우스가 필요합니다.

## 트레일러 영상

- 위치: [`trailer/harbin_trailer.mp4`](trailer/harbin_trailer.mp4) (1920x1080, 30fps, 180초)
- 다시 만들기: 아래 두 명령을 차례로 실행합니다. Playwright(크로미움), FFmpeg, 파이썬(NumPy, SciPy)이 필요합니다. GPU 없는 4코어 CPU에서 1시간 반쯤 걸립니다. 중간에 멈춰도 이어서 됩니다.

```bash
cd tools && python3 build_trailer_audio.py && cd ..
```

```bash
tools/render_all.sh 4 1
```

## 에셋 교체 위치

같은 이름의 파일로 덮어쓰면 코드 수정 없이 바뀝니다.

| 바꾸고 싶은 것 | 위치 | 참고 |
|---|---|---|
| **"코레아 우라" 음성** | `public/assets/audio/shout.mp3` | 지금은 합성음. 성우 녹음으로 바꾸기를 가장 권함. 트레일러에 넣으려면 `tools/build_trailer_audio.py`의 `shout`를 녹음 파일로 바꾸고 다시 믹스 |
| 효과음과 음악 | `public/assets/audio/*.mp3` | `march` 군악대, `gunshot` 총성, `train_in` 열차, `heartbeat` 심장, `clock` 시계, `wind` 바람, `crowd` 군중, `music_*` 음악 |
| 바닥·벽·열차 재질 | `public/assets/tex/이름_c`(색), `_n`(노멀), `_o`(그늘/거칠기/금속) | 이음매 없는 정사각 이미지. 재질별 크기는 `src/world/materials.ts` |
| 표지판, 시계, 지도, 천 | `public/assets/tex/sign.jpg`, `clock.jpg`, `railmap.jpg`, `flag.jpg` | |
| 인물의 얼굴과 옷 색 | `public/assets/chars/이름_s.jpg`(피부), `_c.jpg`(옷), `_n.jpg`(주름), `_h.webp`(털) | UV 배치는 기존 그림을 참고 |
| 인물의 생김새와 옷 형태 | `tools/build_chars.py` | 나이, 키, 얼굴 특징, 외투 길이 등을 숫자로 조정하고 다시 생성 |
| 화면 문구 | `src/text.ts` | 모든 자막과 목표 문구가 모여 있음 |
| 빛, 안개, 색감 | `src/world/look.ts` | |
| 트레일러 장면과 카메라 | `src/trailer/director.ts` | |

인물을 다시 만들 때는 CC0 인체 데이터를 `tools/.data/mh`에 풀어 둡니다.

```bash
mkdir -p tools/.data && cd tools/.data && npm pack ara3d-data@1.4.0 && tar xzf ara3d-data-1.4.0.tgz && mv package/assets mh && cd .. && pip install bpy numpy scipy pillow && python3 build_chars.py ahn
```

## 시험

```bash
npm run test:play
```

규칙 시험은 `npm run test:rules`, 배포 빌드 입력 시험은 `npm run test:input`입니다.

자동 플레이어가 실제 입력(이동, 시점, 버튼)만으로 브리핑부터 타이틀까지 진행하고, 오류가 없는지와 남은 탄약이 1발인지 확인합니다. `-- --caught`를 붙이면 일부러 발각돼 체크포인트로 돌아가는 흐름도 확인합니다.

## 대용량 파일

GitHub는 100MB가 넘는 파일을 거부합니다. 그래서 `.gitignore`가 `*.mp4`, `*.mov` 같은 영상과 렌더링 중간 파일(`render/`)을 모두 제외하고, 100MB 미만인 `trailer/harbin_trailer.mp4` 하나만 예외로 올립니다. 더 큰 영상은 GitHub Releases에 올리세요.

## 알려진 부족한 점

- 인물 얼굴은 표정이 거의 없고, 가까이서 보면 실사에 미치지 못합니다. 같은 얼굴이 군중에 여러 번 나옵니다.
- "코레아 우라"는 합성음이라 사람의 외침처럼 들리지 않을 수 있습니다.
- GPU가 없는 환경에서 만들어 실제 그래픽카드의 성능은 재지 못했습니다.
- 안중근 의사 사진(`refs/ahn.jpg`)과 목표 화면(`refs/keyframe.png`)이 저장소에 없어 대조하지 못했습니다.
- 고증은 검색 요약 수준으로만 확인했습니다. [FACTS.md](FACTS.md)의 "확인 필요" 항목을 원전으로 검증해야 합니다.

## 문서

- [DECISIONS.md](DECISIONS.md) 결정과 이유
- [FACTS.md](FACTS.md) 고증: 확인한 것, 확인 필요, 연출
- [ASSETS.md](ASSETS.md) 에셋 출처와 라이선스
- [PROGRESS.md](PROGRESS.md) 진행 상황과 다음 할 일
