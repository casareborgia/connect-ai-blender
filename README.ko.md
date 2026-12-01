<p align="center">
  <b>CONNECT AI LAB</b> · AI education for everyone · 모두를 위한 AI 교육<br>
  <a href="https://wonseokjung.github.io/connect-ai-blender/"><b>라이브 카탈로그</b></a> · <a href="https://www.youtube.com/@CONNECT-AI-LAB">YouTube: CONNECT AI LAB</a> · <a href="https://www.aicitybuilders.com/vibecoding">강의: 비주얼 바이브코딩</a> · <a href="README.md">English</a>
</p>

# connect-ai-blender · Blender AI 에이전트

**한 문장을 말하면 완성된 Blender 영상이 나와요.** Blender AI 에이전트는 그 문장에 맞는 가장 좋은 바탕부터 찾아요(우리 예제, 라이선스를 확인한 커뮤니티 Blender 작품 122개, 또는 GitHub 에서 새로 찾은 것). 그걸 내 것으로 만들고, 16:9 와 9:16 으로 렌더하고(프레임 정확 H.264, BT.709), 자기 결과물을 프레임마다 검사하고, 바탕이 된 작품의 출처를 적어요.

그 아래에는 레시피 60개(조명, 카메라 움직임, 재질, 지오메트리 노드, 3D 글자, 물리, 내 3D 파일)와 JSON 숏 파일 하나가 있어요. Blender 는 창 없이 띄우고(`blender -b`), 직접 보고 싶으면 열려 있는 Blender 에 MCP 로 연결해요.

[![완성 숏 세 개: 로고 인트로, 제품 턴테이블, 내 영상 속 3D 글자](docs/media/hero.webp)](https://wonseokjung.github.io/connect-ai-blender/)

```bash
npx github:wonseokjung/connect-ai-blender install   # AI 에이전트 설치 + 로컬 런타임 저장
npx github:wonseokjung/connect-ai-blender demo      # 로고 숏을 빠른 초안으로 렌더
```

숏 하나는 레시피 목록이에요. 한 줄을 바꾸면 장면의 그 부분만 바뀝니다.

```json
{
  "render": {"size": [1920, 1080], "fps": 24, "seconds": 5, "samples": 128},
  "steps": [
    {"use": "stage/gloss-floor"},
    {"use": "text/build-reveal", "id": "logo", "text": "CONNECT AI LAB", "material": "material/brushed-gold"},
    {"use": "light/rim-gold", "target": "logo"},
    {"use": "camera/dolly-in", "target": "logo", "fill": 0.8, "fstop": 2.8}
  ]
}
```

종합격투기가 여러 무술의 좋은 기술을 모아 함께 쓰이게 했듯이, 이 키트는 렌더러나 애드온을 새로 만들지 않아요. 이미 깔려 있는 Blender 를 부르고, 열려 있는 Blender 를 보고 싶을 때는 [MCP for Blender](https://github.com/ahujasid/mcp-for-blender) 로 말을 걸고, 이미 받아 둔 CC0 자료를 읽습니다. 그 위에 한 겹만 얹었어요. 공통 숏 형식, 대상 크기에 맞춰 스스로 자리를 잡는 카메라와 조명, 프레임을 읽는 검사입니다.

> **라이선스.** 이 키트는 MIT 입니다. Blender 는 들어 있지 않아요. Blender 는 직접 설치하고(무료, GPL) 키트는 그것을 프로그램으로 실행합니다. Blender 나 애드온의 코드는 이 저장소에 한 줄도 없습니다. Blender 안에서 도는 파이썬 파일은 MIT 이고, MIT 는 GPL 과 호환됩니다. 렌더한 결과물과 저장한 .blend 파일에는 Blender 의 라이선스가 적용되지 않습니다. 가져다 쓴 모델, 질감, 영상의 권리는 원래대로예요. 자세한 내용은 [NOTICE.md](NOTICE.md).

## 한 문장에서 영상까지

| | 이렇게 말하면 | 바탕 · 출처 |
|---|---|---|
| <img src="examples/01-logo-film/preview.jpg" width="260" alt="금색 로고 필름"> | 내 채널 오프닝 만들어 줘. 검은 거울 바닥에서 내 이름이 한 글자씩 금색으로 솟아오르고, 빛 한 줄이 글자 위를 쓸고 지나가고, 카메라는 천천히 다가오게. | 우리 레시피 · [mominbot999/blender-studio-skills](https://github.com/mominbot999/blender-studio-skills)(MIT) 아이디어 |
| <img src="examples/02-night-shop/preview.jpg" width="260" alt="비 오는 밤 가게 미니어처"> | 우리 가게 밤 오프닝 영상 만들어 줘. 검은 받침 위 비 오는 미니어처 거리, 금색으로 빛나는 우리 가게 간판, 웅덩이 있는 젖은 도로, 가로등이랑 세워 둔 차, 카메라는 천천히 돌게. | 우리 scene.py · [JiaYang-BUAA/blender-code-dioramas](https://github.com/JiaYang-BUAA/blender-code-dioramas)(MIT)에서 영감, 코드 복사 없음 |
| <img src="examples/03-gold-fractal/preview.jpg" width="260" alt="금색 프랙탈"> | 내 AI 강의 타이틀 배경 만들어 줘. 구멍이 끝없이 이어지는 금색 프랙탈 큐브가 어둠 속에서 천천히 돌고, 그 사이로 빛줄기가 새어 나오고, 카메라가 빛나는 가운데 구멍으로 다가가게. | 우리 scene.py · Blender CC0 데모 파일 Repeat Zone Raymarch Fractal 아이디어 |
| <img src="examples/04-pocket-watch/preview.jpg" width="260" alt="앤티크 회중시계"> | 우리 시계 가게 고급 제품 영상 만들어 줘. 검은 받침대 위에 세워 둔 앤티크 회중시계, 금빛 테두리 조명, 카메라가 천천히 옆으로 돌고, 케이스 위로 은은한 빛이 지나가게. | Poly Haven [Vintage Pocket Watch](https://polyhaven.com/a/vintage_pocket_watch), Tal Swicegood(CC0, 한 번 받기) |

```bash
npx github:wonseokjung/connect-ai-blender examples                          # 예제 4개, 문장과 출처
npx github:wonseokjung/connect-ai-blender find "비 오는 밤 우리 카페 간판"      # 우리 예제 · 도서관 · GitHub 에서 순위
npx github:wonseokjung/connect-ai-blender example night-shop --copy my-shop  # 내 것으로: my-shop/shot.json 의 "sign" 을 바꾸기
npx github:wonseokjung/connect-ai-blender validate my-shop                  # Blender 없이 0.1초 사전 검사
npx github:wonseokjung/connect-ai-blender render my-shop --draft            # 절반 크기로 빠르게
npx github:wonseokjung/connect-ai-blender render my-shop                    # 16:9 최종 + 검사 + mp4
npx github:wonseokjung/connect-ai-blender render my-shop --9x16             # 같은 숏을 1080x1920 쇼츠로
npx github:wonseokjung/connect-ai-blender example logo-film --video logo.mp4 # 키트 예제를 그대로 영상으로
```

코딩 에이전트(Claude Code, Codex, Antigravity, Cursor, Gemini CLI)와 함께: `npx github:wonseokjung/connect-ai-blender install` 하고 새 대화에서 문장을 말하면 돼요. 설치 시 키트를 `~/.connect-ai/connect-ai-blender/<version>/` 에 영구 복사해 두므로 npm 임시 캐시가 비워져도 끊기지 않아요. 에이전트도 같은 순서로 일해요: 찾기, 바탕 고르기(이유 한 줄), 만들기, 검증, 초안, 16:9 · 9:16 영상, 검사, 출처.

## 커뮤니티 도서관

`npx github:wonseokjung/connect-ai-blender library` 는 Blender 작품 122개를 보여 줘요. 작품마다 저장소, 라이선스(GitHub 표시가 아니라 라이선스 본문을 읽은 값), 쓸 수 있는 방법(레인)이 있어요. 확인했지만 뺀 117개도 이유와 함께 [catalog/rejected.json](catalog/rejected.json) 에 있어요(가장 많은 이유: 출처 표시가 필요한 CC BY 에셋, 라이선스 없음).

| 레인 | 개수 | 할 수 있는 것 |
|---|---|---|
| adapt | 56 | MIT · Apache-2.0 · BSD · ISC · Zlib · Unlicense · CC0 코드: `fetch` 가 라이선스 본문, SOURCES.md 와 함께 내 폴더로 복사, 아무것도 실행하지 않음 |
| install | 30 | GPL 애드온(Sverchok, FLIP Fluids, Gaffer …): Blender 에 직접 설치해서 쓰기, 코드는 복사하지 않음 |
| assets | 25 | CC0 자료실과 Blender 공식 데모 파일: 내가 고를 때 받고, 라이선스 메모를 같이 보관 |
| inspired | 11 | 사람들이 공개한 프롬프트: 아이디어만 쓰고 코드는 에이전트가 새로, "inspired by" 로 출처 |

| 분류 | 개수 | 예 |
|---|---|---|
| 지오메트리 노드 · 절차적 생성 | 25 | Sverchok, Building Tools, tree-gen |
| 에이전트 · MCP 도구 | 22 | MCP for Blender, Blender Agent Skills |
| 블렌더 공식 데모 파일 | 16 | Classroom, Fishy Cat |
| 공개 프롬프트 | 11 | 용이 있는 로우폴리 던전, 스튜디오 조명과 아이소메트릭 카메라 |
| 빛 · 하늘 · 룩 | 9 | Gaffer, HDRI Sun Aligner |
| 무료 에셋 (CC0) | 9 | Poly Haven, ambientCG, Kenney |
| 물리 · 시뮬레이션 | 7 | FLIP Fluids, Molecular Nodes |
| 글자 · 로고 | 6 | Animation Nodes, Commotion |
| 코드로 만든 디오라마 · 영상 | 6 | MIDIAnimator, Blender Code Dioramas |
| 제품 · 브랜드 | 5 | Blender studio skills, 제품 영상 스킬 |
| 카메라 · 연출 | 3 | Camera Shakify, AutoCam Free |
| 세계 · 자연 | 3 | Infinigen, earth-sim |

## 찾기와 가져오기

- `find "<문장>"`: 문장을 Blender 낱말로 바꾸고(한국어도), 우리 예제 · 도서관 · 새 GitHub 저장소(`blender … stars:>5 pushed:>12mo`)의 순위를 매기고, 다음 명령을 알려 줘요. GPL 저장소는 install 레인으로, 라이선스 없는 저장소는 이름과 함께 건너뛰어요. `--offline` 은 도서관만.
- `fetch <owner/repo> --to <폴더>`: 임시 폴더에 얕게 받아 라이선스 본문을 읽고, 코드 파일만 복사하고(.blend · 모델 · 질감 · 영상은 크레딧을 읽고 `--with-assets` 를 줄 때만), `LICENSE-<저장소>.txt` 와 `SOURCES.md` 를 쓰고, 저장소의 어떤 것도 실행하지 않아요.
- 브라우저 모드(에이전트 스킬 안): [ELDO 브라우저](https://eldobrowser.com)나 Ego Lite 가 있으면 X 와 Threads 에서 새 Blender 작품과 공개 프롬프트도 읽어요. 읽기만, 에이전트 자기 탭 공간에서.

## 먼저 보기

| | 파일 | 볼 것 |
|---|---|---|
| 예제 | [night-shop](docs/media/ex-night-shop.mp4) · [9:16](docs/media/ex-night-shop-9x16.mp4) · [logo-film](docs/media/ex-logo-film.mp4) · [gold-fractal](docs/media/ex-gold-fractal.mp4) · [pocket-watch](docs/media/ex-pocket-watch.mp4) | 위 예제 4개, 6초씩, `example <이름> --video` 로 렌더(1280 폭 사본) |
| 로고 인트로 | [logo-hero.mp4](docs/media/logo-hero.mp4) | `shots/logo-hero`: 거울 바닥에서 글자가 올라옴, 레시피 7줄 |
| 제품 | [gold-product.mp4](docs/media/gold-product.mp4) | `shots/gold-product`: 옆선 하나로 만든 병, 한 바퀴 돌고 이어짐 |
| 내 영상 속 | [in-my-video.mp4](docs/media/in-my-video.mp4) | `shots/in-my-video`: 제작자 옆의 금색 글자, 뒤 선반의 흐릿한 매듭. 사람은 다시 그리지 않음 |
| 카탈로그 | [wonseokjung.github.io/connect-ai-blender](https://wonseokjung.github.io/connect-ai-blender/) | 레시피 60개가 전부 재생되는 페이지, 부탁하는 문장 포함 |
| 한 장 | [catalog_sheet.jpg](docs/media/catalog_sheet.jpg) | 레시피마다 스틸 한 장 |

## 해 보기

[Blender](https://www.blender.org/download/)(5.2 LTS 에서 시험, 4.2 이상)와 Node.js 18 이상이 필요해요. mp4 파일과 내 영상 합성에는 컴퓨터에 ffmpeg 가 있어야 합니다. 없어도 PNG 프레임은 나와요. 키트는 npm 의존 패키지가 없고 아무것도 내려받지 않습니다.

```bash
git clone https://github.com/wonseokjung/connect-ai-blender.git
cd connect-ai-blender
node bin/cli.mjs doctor                      # Blender 를 찾았나, ffmpeg 를 찾았나
node bin/cli.mjs demo                        # 로고 숏을 빠른 초안으로
node bin/cli.mjs catalog                     # 레시피 전부
node bin/cli.mjs catalog camera/rack-focus   # 그 레시피의 칸과 예제
```

내 숏 만들기:

```bash
node bin/cli.mjs new my-intro --from text/build-reveal
# my-intro/shot.json 을 고칩니다: 내 글자, 내 색
node bin/cli.mjs validate my-intro           # 레시피·칸·색·파일을 즉시 확인
node bin/cli.mjs render my-intro --draft     # 절반 크기, 프레임당 몇 초
node bin/cli.mjs render my-intro             # 최종 + 검사 + mp4
```

코딩 에이전트(Claude Code, Codex, Antigravity, Cursor, Gemini CLI)와 쓰려면 `npx github:wonseokjung/connect-ai-blender install` 을 하고, "내 채널 3D 로고 인트로 만들어 줘" 또는 "내 영상에 금색 3D 물체를 내 뒤에 넣어 줘" 라고 부탁하세요.

## 카탈로그

`npx github:wonseokjung/connect-ai-blender catalog` 로 전부 볼 수 있어요. 레시피마다 `catalog/<종류>/shot.json` 예제가 있고, [라이브 카탈로그 페이지](https://wonseokjung.github.io/connect-ai-blender/)의 클립은 그 예제를 그대로 렌더한 것입니다.

| 가족 | 수 | 레시피 |
|---|---|---|
| stage (무대) | 5 | infinity-cove, gloss-floor, pedestal, gradient-backdrop, shadow-catcher |
| object (물체) | 3 | primitive (모양 11가지), shader-ball, product-bottle |
| light (조명) | 8 | three-point, softbox-top, rim-gold, window-strips, sun-sky, hdri, gobo, sweep |
| camera (카메라) | 9 | still, turntable, orbit, dolly-in, crane-up, rack-focus, handheld, dolly-zoom, slide-macro |
| material (재질) | 10 | brushed-gold, satin-black, glass, ceramic, marble, concrete, car-paint, hologram-wire, clay, pbr-textures |
| geo (지오메트리 노드) | 7 | scatter, grid-wave, ring-array, curve-pipes, terrain, city-blocks, voxelize |
| text (글자) | 5 | extruded, engraved, on-curve, build-reveal, sign-board |
| physics (물리) | 3 | rigid-drop, dominoes, cloth-drape |
| asset (에셋) | 1 | model (glb, gltf, obj, fbx, stl, ply, usd, blend) |
| scene (장면 스크립트) | 1 | script (`scene.py` 의 `build(ctx, **args)`) |
| look (룩) | 5 | color, depth-of-field, motion-blur, haze, rain |
| plate (내 영상 속) | 3 | camera, place, room-light |

레시피가 대신 해 주는 일:

- **카메라가 대상을 잡습니다.** `fill` 은 대상이 화면에서 차지하는 비율이에요. 카메라가 물체 크기를 재서 거리를 스스로 정합니다. 렌즈가 바뀌어도, 세로 영상이어도 됩니다.
- **조명이 크기에 맞춥니다.** 같은 `light/three-point` 가 반지에도 건물에도 맞아요.
- **지오메트리 노드를 코드가 짭니다.** `geo/` 레시피는 숫자로 노드 트리를 만들어서, `"count": 40` 으로 바꾸면 도시가 다시 지어집니다.
- **물리는 키프레임으로 굽습니다.** 한 번 시뮬레이션해서 저장하므로 같은 숏은 언제 렌더해도 같고, 한 프레임만 다시 렌더할 수 있어요.
- **검은 거울 바닥은 검게 남습니다.** `stage/gloss-floor` 는 라이트 링킹을 써서 조명이 바닥에 흰 얼룩으로 비치지 않고 물체만 비칩니다.
- **한글·CJK 3D 글자가 바로 나옵니다.** `text/*` 레시피와 `cab.make.text()` 는 한글·일본어·중국어가 들어 있으면 컴퓨터에 깔린 시스템 폰트를 자동으로 골라 빈 글자 없이 렌더해요(`"font"` 로 직접 지정도 가능).

## 내가 가진 파일

```bash
npx github:wonseokjung/connect-ai-blender assets model chair --library ~/my-3d-library
npx github:wonseokjung/connect-ai-blender assets hdri studio
```

도서관의 `index.json`(이름, 종류, 라이선스, 경로)을 읽거나 폴더를 그냥 훑어요. 기본으로는 출처 표기가 필요 없는 파일(CC0, 퍼블릭 도메인, 내 것)만 보여 주고, `--any` 를 붙이면 나머지도 보여 줍니다. 아무것도 내려받지 않아요. 예제가 전부 돌도록 [Poly Haven](https://polyhaven.com) 의 작은 CC0 파일 3개가 `assets/cc0/` 에 들어 있습니다.

## 내 영상 속 3D

![제작자 옆, 어깨 조금 뒤에 떠 있는 금색 매듭](docs/media/plate-place.webp)

```json
{
  "plate": {"video": "input/talk.mp4", "start": 12, "seconds": 4},
  "steps": [
    {"use": "plate/camera", "lens": 50, "focus": 1.55, "fstop": 2.0},
    {"use": "object/primitive", "id": "knot", "shape": "knot", "material": "material/brushed-gold"},
    {"use": "plate/place", "what": "knot", "px": [1450, 480], "depth": 1.75, "size": 0.3, "spin": 0.35},
    {"use": "plate/room-light", "lamps": [{"px": [165, 430], "depth": 3.2, "color": "#FFB067", "power": 700}]}
  ]
}
```

1. **`plate/camera`** 는 실제 카메라를 옮깁니다. 렌즈, 초점 거리, 조리개. 렌즈가 같으니 멀리 있는 것은 실제 방처럼 흐려져요.
2. **`plate/place`** 는 영상의 픽셀 한 점과 렌즈에서의 거리(미터)로 물체를 놓습니다. 나보다 조금 멀면 바로 내 뒤입니다.
3. **`plate/room-light`** 는 영상 한 프레임을 주변 환경으로 바꿉니다. 반사와 빛 색이 내 방에서 와요. 화면에 보이는 조명은 한 줄씩 적습니다.
4. 렌더를 영상 위에 얹은 다음 **내 픽셀을 원본 그대로 다시 위에 복사합니다.** 사람은 다시 그리지 않고, 필터도 보정도 하지 않아요. 키트가 쓰는 프레임에서 매트가 사람이라고 한 픽셀은 전부 원본 영상의 픽셀이고, 검사가 다른 픽셀 수를 셉니다(0 이어야 함). mp4 는 그 프레임을 H.264 로 한 번 인코딩한 것입니다.

예제는 제작자의 5초 클립을 씁니다. 이 클립은 저장소(`docs/sample/`)에만 있고 npm 패키지에는 없어요. 내 영상으로 하려면 `render <숏> --video my-clip.mp4`.

맥에서는 사람 매트와 얼굴 영역을 Apple Vision 이 만들어 줍니다(내장). 윈도와 리눅스에서는 매트(`--matte <회색 PNG 폴더, 흰색 = 사람>`, 예를 들어 [rembg](https://github.com/danielgatis/rembg) 로 만든 것)와 얼굴 상자(`--face x,y,w,h`)를 직접 주세요.

움직이지 않는 카메라(삼각대 숏)에서 됩니다. 움직이는 카메라는 카메라 솔브가 필요한데, 이 버전은 하지 않아요.

## 스스로 하는 검사

렌더가 끝날 때마다 프레임을 디스크에서 읽어 `out/report.md` 에 문장으로 적습니다.

| 이렇게 말합니다 | 언제 |
|---|---|
| Frame 37 is black. Render again, alone: `render --frames 37` | 프레임이 검을 때(애플 GPU 에서 렌더 두 개를 같이 돌리면 오류 없이 이렇게 됩니다) |
| Frame 12 is far darker than the frames before and after it | 중간에 숨은 실패 프레임 |
| "logo" is cut by the edge of the frame | 대상이 화면 밖으로 나감 |
| "logo" takes only 3% of the frame. Small reads as unfinished | 주인공이 너무 작음 |
| The text "tag" is 11 px tall … cannot be read | 장면 속 글자가 너무 작음 |
| A frame takes 74 s (your budget is 30 s). Lower "samples" from 256 to 128 | 프레임당 시간이 예산을 넘음 |
| The render shows inside the face area | 내 영상 합성: 얼굴 위에 무언가 있음 → ERROR |
| N pixels of the person differ from the original video | 내 영상 합성: 0 이어야 함 → ERROR |

렌더는 한 번에 하나만 돕니다(락 파일). GPU 렌더 두 개를 나란히 돌리는 것이 검은 프레임의 원인이기 때문이에요.

## 열려 있는 Blender 와 (MCP)

키트는 뒤에서 렌더하고, 열어 둔 Blender 는 건드리지 않습니다. 숏을 눈으로 보고 싶고 [MCP for Blender](https://github.com/ahujasid/mcp-for-blender) 를 쓰고 있다면, `npx github:wonseokjung/connect-ai-blender live my-intro` 가 같은 숏을 열린 장면에 짓는 파이썬을 출력해요. 에이전트가 MCP 의 코드 실행 도구로 보내면 됩니다.

새 장면을 짓는 대신 완성된 세계 안에서 놀고 싶다면 먼저 만든 저장소 [blender-mcp-vibecoding](https://github.com/wonseokjung/blender-mcp-vibecoding) 을 보세요. 완성 장면 6개, 실습 프롬프트, 매일 자동 렌더가 들어 있습니다.

## 장면을 다른 곳으로

```bash
npx github:wonseokjung/connect-ai-blender export my-intro --blend     # out/my-intro.glb + out/my-intro.blend
npx github:wonseokjung/connect-ai-blender render my-shot --layer      # 편집 프로그램용 투명 ProRes 4444 .mov (투명 숏)
```

`.glb` 는 웹 페이지, three.js, AR 뷰어에서 열려요. 모양, 단순한 재질, 카메라, 키프레임 움직임은 따라가고, 절차적 셰이더와 조명은 따라가지 않습니다. `.blend` 는 Blender 에서 열어 손으로 이어 갈 수 있어요.

## 솔직한 한계

- 내 영상 합성은 삼각대 숏만 됩니다. 카메라 추적은 아직 없어요.
- 사람 매트 자동 생성은 맥에서만 됩니다.
- 애플 실리콘 맥과 Blender 5.2 LTS 에서 시험했습니다. 윈도와 리눅스 경로는 코드만 있고 직접 돌려 보지 못했어요.
- 애플 GPU 에서 Blender 가 가끔 멈춰요(커널 컴파일 중단, "Command buffer not completed" GPU 오류, 멈춤). 키트가 다시 띄우고 이미 나온 프레임은 그대로 둬요. 5분 동안 아무 출력이 없으면 멈춘 것으로 보고 끝내요. 계속 오류가 나는 맥은 `CAB_METALRT=off` 로 하드웨어 레이 트레이싱을 꺼요.
- 도서관은 2026-11-30 에 확인한 목록이에요. 라이선스와 저장소는 바뀔 수 있어요. `fetch` 는 복사할 때 라이선스를 다시 읽어요.
- 캐릭터, 리그, 모델 생성은 없습니다. 이 키트는 조명을 치고, 찍고, 놓는 도구이지 조각하는 도구가 아니에요.
- 전부 3D 로 할 필요는 없습니다. 화면 위의 제목, 숫자, 설명은 2D 모션그래픽의 일이에요([connect-ai-video-motion](https://github.com/wonseokjung/connect-ai-video-motion)).

<!-- team:start -->
## CONNECT AI LAB의 AI 에이전트들 · ELDO 브라우저

AI 에이전트를 오픈소스로 하나씩 만들고 있어요. 에이전트가 모이면 팀이 되고, 팀이 모이면 AI 기업이 돼요. 필요한 에이전트부터 데려가 쓰거나, [ELDO 브라우저](https://eldobrowser.com)와 [`wonseokjung/eldo`](https://github.com/wonseokjung/eldo)로 ELDO 세트 14개를 한 번에 설치할 수 있어요(Blender AI 에이전트는 아직 세트 밖) (`npx github:wonseokjung/eldo`).

<table>
<tr><td width="34%" valign="top"><b>ELDO 브라우저 · 통합 허브</b><br><a href="https://eldobrowser.com"><code>eldobrowser.com</code></a> · <a href="https://github.com/wonseokjung/eldo"><code>eldo</code></a></td><td valign="top">AI 에이전트가 일하는 무료 브라우저(macOS 공증 · Windows). 로그인은 한 번, 실행은 AI 에이전트가 맡고 결제와 인증은 대표님께 넘겨요.</td></tr>
<tr><td width="34%" valign="top"><b>AI 자율 회사 본사</b><br><a href="https://github.com/wonseokjung/connect-ai-autonomous-company"><code>connect-ai-autonomous-company</code></a></td><td valign="top">삶과 AI 에이전트, 오토메이션, ELDO 브라우저를 하나로 연결하는 로컬 AI 자율 회사 OS예요.</td></tr>
<tr><td width="34%" valign="top"><b>개발 AI 에이전트</b><br><a href="https://github.com/wonseokjung/connect-ai-developer"><code>connect-ai-developer</code></a></td><td valign="top">한 문장 주면 가입, DB, 테스트 결제까지 붙은 서비스를 만들고 GitHub와 배포까지 연결해요.</td></tr>
<tr><td width="34%" valign="top"><b>세무회계 AI 에이전트</b><br><a href="https://github.com/wonseokjung/connect-ai-accountant"><code>connect-ai-accountant</code></a></td><td valign="top">홈택스, 카드, 통장, 메일 영수증을 모아 월 비용표와 세무사님께 드릴 폴더를 만들어요.</td></tr>
<tr><td width="34%" valign="top"><b>마케팅 AI 에이전트</b><br><a href="https://github.com/wonseokjung/connect-ai-marketer"><code>connect-ai-marketer</code></a></td><td valign="top">내 브라우저에서 24시간 댓글, 리스닝, 유튜브 업로드 마무리를 맡는 마케팅 AI 에이전트예요.</td></tr>
<tr><td width="34%" valign="top"><b>글쓰기 AI 에이전트</b><br><a href="https://github.com/wonseokjung/connect-ai-writer"><code>connect-ai-writer</code></a></td><td valign="top">영상이나 주제 하나로 리서치하고 플랫폼마다 내 말투로 글과 그림 초안을 써 줘요.</td></tr>
<tr><td width="34%" valign="top"><b>사업 분석 AI 에이전트</b><br><a href="https://github.com/wonseokjung/reversebusiness"><code>reversebusiness</code></a></td><td valign="top">사업 웹사이트 주소 하나 주면 수익 구조를 6칸으로 해부하고 내 버전을 기획해요.</td></tr>
<tr><td width="34%" valign="top"><b>이미지 AI 에이전트</b><br><a href="https://github.com/wonseokjung/connect-ai-image"><code>connect-ai-image</code></a></td><td valign="top">로컬 ComfyUI + FLUX 무료 우선, 브라우저 Gemini/ChatGPT로 플랫폼별 이미지 시리즈를 그려요.</td></tr>
<tr><td width="34%" valign="top"><b>발표 자료 AI 에이전트</b><br><a href="https://github.com/wonseokjung/connect-ai-slides-web"><code>connect-ai-slides-web</code></a></td><td valign="top">몇 줄 메모나 기존 PPT를 3D 모션 웹 슬라이드와 실제 파워포인트(.pptx) 파일로 만들어요.</td></tr>
<tr><td width="34%" valign="top"><b>Web 3D AI 에이전트</b><br><a href="https://github.com/wonseokjung/connect-ai-three"><code>connect-ai-three</code></a></td><td valign="top">한 문장 주면 커뮤니티 최고 three.js 작품까지 찾아서 16:9와 9:16 영상으로 만들고 출처까지 적어요.</td></tr>
<tr><td width="34%" valign="top"><b>Blender AI 에이전트</b> · <b>지금 보는 에이전트</b><br><a href="https://github.com/wonseokjung/connect-ai-blender"><code>connect-ai-blender</code></a></td><td valign="top">한 문장 주면 커뮤니티 최고 Blender 작품을 바탕으로 16:9와 9:16 영상을 렌더하고 스스로 검사하고 출처까지 적어요.</td></tr>
<tr><td width="34%" valign="top"><b>모션그래픽 AI 에이전트</b><br><a href="https://github.com/wonseokjung/connect-ai-motion"><code>connect-ai-motion</code></a></td><td valign="top">글 몇 줄 주면 촬영 없이 83종 씬으로 16:9와 9:16 모션그래픽 영상을 만들어 줘요.</td></tr>
<tr><td width="34%" valign="top"><b>영상 편집 AI 에이전트</b><br><a href="https://github.com/wonseokjung/connect-ai-video-motion"><code>connect-ai-video-motion</code></a></td><td valign="top">내 영상을 주면 얼굴과 손을 피해서 빈자리에 80종 모션그래픽을 알아서 넣어 줘요.</td></tr>
<tr><td width="34%" valign="top"><b>XR AI 에이전트</b><br><a href="https://github.com/wonseokjung/connect-ai-xr"><code>connect-ai-xr</code></a></td><td valign="top">한 문장 주면 메타 퀘스트에서 패스스루 AR과 VR로 열리는 WebXR 앱을 만들어 줘요.</td></tr>
<tr><td width="34%" valign="top"><b>상품 사진 AI 에이전트</b><br><a href="https://github.com/wonseokjung/connect-ai-product-photo"><code>connect-ai-product-photo</code></a></td><td valign="top">폰 상품 사진 폴더를 넣으면 원본 라벨은 선명하게 살린 플랫폼별 상품컷이 나와요.</td></tr>
<tr><td width="34%" valign="top"><b>번역 AI 에이전트</b><br><a href="https://github.com/wonseokjung/connect-ai-localizer"><code>connect-ai-localizer</code></a></td><td valign="top">한국어 글과 영상 자막을 내 말투 그대로 영어, 일본어, 스페인어 네이티브 글로 다시 써요.</td></tr>
</table>
<!-- team:end -->

---

이런 도구를 내 AI 에이전트와 함께 만드는 법은 [비주얼 바이브코딩](https://www.aicitybuilders.com/vibecoding) 강의에서 가르쳐요.

<table><tr>
<td width="140" valign="top"><img src="docs/brand/jay.jpg" width="128" alt="AI 멘토 제이"></td>
<td valign="top"><b>만든 사람: AI 멘토 제이</b> · CONNECT AI LAB<br>
AI 에이전트를 하나씩 오픈소스로 공개하고, 에이전트에서 팀으로, 팀에서 AI 기업으로 키워 가는 과정을 유튜브와 강의에서 보여 드릴게요.<br>
<a href="https://www.youtube.com/@CONNECT-AI-LAB">유튜브</a> · <a href="https://www.aicitybuilders.com/vibecoding">비주얼 바이브코딩</a> · <a href="https://github.com/wonseokjung">다른 오픈소스</a></td>
</tr></table>

MIT · CONNECT AI LAB · [LICENSE](LICENSE) · [NOTICE.md](NOTICE.md)
