<p align="center"><b>CONNECT AI LAB 이 만든 오픈소스</b> · <a href="https://www.youtube.com/@CONNECT-AI-LAB">유튜브</a> · <a href="https://www.aicitybuilders.com">aicitybuilders.com</a> · <a href="README.md">English</a></p>

# connect-ai-blender

**말로 부탁하면 Blender 가 장면을 짓고 렌더합니다.** 조명, 카메라 움직임, 재질, 지오메트리 노드, 3D 글자, 물리, 내가 가진 3D 파일이 작은 레시피 57개로 들어 있어요. 쓰고 싶은 것을 JSON 파일 하나에 한 줄씩 적으면, 키트가 Blender 를 창 없이 띄워 렌더하고, 나온 프레임을 스스로 검사합니다.

![완성 숏 세 개: 로고 인트로, 제품 턴테이블, 내 영상 속 3D 글자](docs/media/hero.webp)

```bash
npx connect-ai-blender demo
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

## 먼저 보기

| | 파일 | 볼 것 |
|---|---|---|
| 로고 인트로 | [logo-hero.mp4](docs/media/logo-hero.mp4) | `shots/logo-hero`: 거울 바닥에서 글자가 올라옴, 레시피 7줄 |
| 제품 | [gold-product.mp4](docs/media/gold-product.mp4) | `shots/gold-product`: 옆선 하나로 만든 병, 한 바퀴 돌고 이어짐 |
| 내 영상 속 | [in-my-video.mp4](docs/media/in-my-video.mp4) | `shots/in-my-video`: 제작자 옆의 금색 글자, 뒤 선반의 흐릿한 매듭. 사람은 다시 그리지 않음 |
| 카탈로그 | [docs/index.html](docs/index.html) | 레시피 57개가 전부 재생되는 페이지, 부탁하는 문장 포함 |
| 한 장 | [catalog_sheet.jpg](docs/media/catalog_sheet.jpg) | 레시피마다 스틸 한 장 |

## 해 보기

[Blender](https://www.blender.org/download/)(5.2 LTS 에서 시험, 4.2 이상)와 Node.js 18 이상이 필요해요. mp4 파일과 내 영상 합성에는 컴퓨터에 ffmpeg 가 있어야 합니다. 없어도 PNG 프레임은 나와요. 키트는 npm 의존 패키지가 없고 아무것도 내려받지 않습니다.

```bash
git clone https://github.com/wonseokjung/connect-ai-blender.git
cd connect-ai-blender
npx connect-ai-blender doctor        # Blender 를 찾았나, ffmpeg 를 찾았나
npx connect-ai-blender demo          # 로고 숏을 빠른 초안으로
npx connect-ai-blender catalog       # 레시피 전부
npx connect-ai-blender catalog camera/rack-focus   # 그 레시피의 칸과 예제
```

내 숏 만들기:

```bash
npx connect-ai-blender new my-intro --from text/build-reveal
# my-intro/shot.json 을 고칩니다: 내 글자, 내 색
npx connect-ai-blender render my-intro --draft     # 절반 크기, 프레임당 몇 초
npx connect-ai-blender render my-intro             # 최종 + 검사 + mp4
```

코딩 에이전트(Claude Code, Codex, Antigravity)와 쓰려면 `npx connect-ai-blender install-skill` 을 하고, "내 채널 3D 로고 인트로 만들어 줘" 또는 "내 영상에 금색 3D 물체를 내 뒤에 넣어 줘" 라고 부탁하세요.

## 카탈로그

`npx connect-ai-blender catalog` 로 전부 볼 수 있어요. 레시피마다 `catalog/<종류>/shot.json` 예제가 있고, [카탈로그 페이지](docs/index.html)의 클립은 그 예제를 그대로 렌더한 것입니다.

| 가족 | 수 | 레시피 |
|---|---|---|
| stage (무대) | 5 | infinity-cove, gloss-floor, pedestal, gradient-backdrop, shadow-catcher |
| object (물체) | 3 | primitive (모양 11가지), shader-ball, product-bottle |
| light (조명) | 7 | three-point, softbox-top, rim-gold, window-strips, sun-sky, hdri, gobo |
| camera (카메라) | 9 | still, turntable, orbit, dolly-in, crane-up, rack-focus, handheld, dolly-zoom, slide-macro |
| material (재질) | 10 | brushed-gold, satin-black, glass, ceramic, marble, concrete, car-paint, hologram-wire, clay, pbr-textures |
| geo (지오메트리 노드) | 7 | scatter, grid-wave, ring-array, curve-pipes, terrain, city-blocks, voxelize |
| text (글자) | 5 | extruded, engraved, on-curve, build-reveal, sign-board |
| physics (물리) | 3 | rigid-drop, dominoes, cloth-drape |
| asset (에셋) | 1 | model (glb, gltf, obj, fbx, stl, ply, usd, blend) |
| look (룩) | 4 | color, depth-of-field, motion-blur, haze |
| plate (내 영상 속) | 3 | camera, place, room-light |

레시피가 대신 해 주는 일:

- **카메라가 대상을 잡습니다.** `fill` 은 대상이 화면에서 차지하는 비율이에요. 카메라가 물체 크기를 재서 거리를 스스로 정합니다. 렌즈가 바뀌어도, 세로 영상이어도 됩니다.
- **조명이 크기에 맞춥니다.** 같은 `light/three-point` 가 반지에도 건물에도 맞아요.
- **지오메트리 노드를 코드가 짭니다.** `geo/` 레시피는 숫자로 노드 트리를 만들어서, `"count": 40` 으로 바꾸면 도시가 다시 지어집니다.
- **물리는 키프레임으로 굽습니다.** 한 번 시뮬레이션해서 저장하므로 같은 숏은 언제 렌더해도 같고, 한 프레임만 다시 렌더할 수 있어요.
- **검은 거울 바닥은 검게 남습니다.** `stage/gloss-floor` 는 라이트 링킹을 써서 조명이 바닥에 흰 얼룩으로 비치지 않고 물체만 비칩니다.

## 내가 가진 파일

```bash
npx connect-ai-blender assets model chair --library ~/my-3d-library
npx connect-ai-blender assets hdri studio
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

키트는 뒤에서 렌더하고, 열어 둔 Blender 는 건드리지 않습니다. 숏을 눈으로 보고 싶고 [MCP for Blender](https://github.com/ahujasid/mcp-for-blender) 를 쓰고 있다면, `npx connect-ai-blender live my-intro` 가 같은 숏을 열린 장면에 짓는 파이썬을 출력해요. 에이전트가 MCP 의 코드 실행 도구로 보내면 됩니다.

새 장면을 짓는 대신 완성된 세계 안에서 놀고 싶다면 먼저 만든 저장소 [blender-mcp-vibecoding](https://github.com/wonseokjung/blender-mcp-vibecoding) 을 보세요. 완성 장면 6개, 실습 프롬프트, 매일 자동 렌더가 들어 있습니다.

## 장면을 다른 곳으로

```bash
npx connect-ai-blender export my-intro --blend     # out/my-intro.glb + out/my-intro.blend
npx connect-ai-blender render my-shot --layer      # 편집 프로그램용 투명 ProRes 4444 .mov (투명 숏)
```

`.glb` 는 웹 페이지, three.js, AR 뷰어에서 열려요. 모양, 단순한 재질, 카메라, 키프레임 움직임은 따라가고, 절차적 셰이더와 조명은 따라가지 않습니다. `.blend` 는 Blender 에서 열어 손으로 이어 갈 수 있어요.

## 솔직한 한계

- 내 영상 합성은 삼각대 숏만 됩니다. 카메라 추적은 아직 없어요.
- 사람 매트 자동 생성은 맥에서만 됩니다.
- 애플 실리콘 맥과 Blender 5.2 LTS 에서 시험했습니다. 윈도와 리눅스 경로는 코드만 있고 직접 돌려 보지 못했어요.
- Blender 의 Metal 백엔드는 렌더 커널을 컴파일하다가 가끔 멈춥니다. 키트가 다시 띄우고(세 번까지) 이미 나온 프레임은 그대로 둡니다.
- 캐릭터, 리그, 모델 생성은 없습니다. 이 키트는 조명을 치고, 찍고, 놓는 도구이지 조각하는 도구가 아니에요.
- 전부 3D 로 할 필요는 없습니다. 화면 위의 제목, 숫자, 설명은 2D 모션그래픽의 일이에요([connect-ai-video-motion](https://github.com/wonseokjung/connect-ai-video-motion)).

## 만든 곳

**CONNECT AI LAB**, 모두를 위한 AI 교육. 이 키트는 AI 멘토 제이의 비주얼 바이브코딩 강의 8강과 9강의 도구입니다.

- 유튜브: [youtube.com/@CONNECT-AI-LAB](https://www.youtube.com/@CONNECT-AI-LAB)
- 강의: [aicitybuilders.com](https://www.aicitybuilders.com)

MIT License. [LICENSE](LICENSE) 와 [NOTICE.md](NOTICE.md) 를 보세요.
