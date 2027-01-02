# CLAUDE.md

horibee: GitHub 조직 horilab의 드론 레포. 방 안을 나는 작은 드론에 카메라를 달아 SLAM으로 집 전체 지도를 만드는 것을 목표로 한다. 옆 폴더의 horibot 팔(`../horibot`, github.com/horilab/horibot)과 데이터를 주고받는다. 문서는 모두 한국어로 쓴다.

이 레포는 이 레포에서 연 세션이 맡는다. jenga 세션은 맡지 않는다 (2026-12-22 사용자).

RC카 레포 horicar(`../horicar`)는 그 레포에서 연 세션이 맡는다 (2026-12-28 사용자).

## 세션을 시작하면

1. [docs/intent.md](docs/intent.md)를 읽는다. 사용자의 의도다. 설계와 검토는 먼저 이 문서와 맞는지 본다.
2. [docs/status.md](docs/status.md)를 읽고 지금 단계와 다음 할 일을 확인한다. 순서와 결과는 [docs/steps.md](docs/steps.md), 부품 사양과 배선은 [docs/design.md](docs/design.md)에 있다. "더 논의할 것" 가운데 지금 단계를 막는 것이 있으면 그것부터 사용자와 이야기한다.
3. horibot의 [CLAUDE.md](../horibot/CLAUDE.md)를 읽는다. 이 레포도 그 "작업 방식"과 "문서 쓰는 법"을 따르고, 다른 것만 아래에 적는다.

## 이 레포만의 규칙

- 사용자가 실물로 하는 일은 [docs/steps.md](docs/steps.md)의 순서대로 한 걸음씩 안내한다. 값이나 사진을 받으면 그 단계의 결과 표를 채우고, 합격인지와 다음 걸음을 말한다.
- 결과가 설계의 값을 바꾸면 [docs/design.md](docs/design.md)의 그 값도 고친다.
- 사진과 영상 파일은 `records/`에 둔다 (git에서 뺀다).
- 내려받은 도구는 `tools/local/`에 둔다 (git에서 뺀다). PC에 깔린 Arduino는 OpenRB-150용이라 건드리지 않는다.

## 자주 쓰는 명령

레포 맨 위 폴더에서 돌린다.

- 카메라 보드 프로그램 만들기: `tools/local/arduino-cli/arduino-cli.exe --config-file firmware/arduino-cli.yaml compile firmware/camera-board/sensor-bridge`
- 넣기: 카메라 보드를 [맞는 USB 선](docs/design.md#2-카메라-보드와-카메라)으로 꽂은 뒤, 같은 앞부분에 `board list`로 포트를 찾고 `upload -p <포트> firmware/camera-board/sensor-bridge`로 넣는다. 단추는 누르지 않아도 된다. 포트가 안 열리면 선부터 바꾸고, 그래도 안 되면 `PWR-BTN`을 길게 눌러 프로그램 받는 상태로 둔다 (같은 곳의 표).
- 새 PC에서는 먼저 [arduino-cli 1.6.1](https://github.com/arduino/arduino-cli/releases/tag/v1.6.1)의 압축을 `tools/local/arduino-cli/`에 푼다. 보드 패키지(내려받는 양 1.8 GB)는 처음 만들 때 저절로 받는다.
- 바닥 센서 값 재기: `uv run tools/sensor_log.py <포트>`
- 드론에서 파일 하나 돌리기: `uvx mpremote connect <포트> resume run <파일>`. 배터리 플러그를 뺀 채 USB-C만 꽂는다. 켜질 때 모터가 하나씩 움찔하므로 프로펠러에서 손을 뗀다. 다시 켜기는 `uvx mpremote connect <포트> reset`이고, 9초쯤 기다린 뒤 쓴다.
- 커밋 전 검사: `uvx ruff format tools tests`, `uvx ruff check tools tests`, `uv run --no-project --with pytest python -m pytest`, `uv run --no-project --with pyright --with pytest --with pyserial --with types-pyserial pyright`

## 문서 쓰는 법

horibot과 같다 ([conventions.md](../horibot/docs/conventions.md)): 결정, 근거, 사실만 쓰고, 정보는 한 곳에만 쓰고 다른 곳에서는 링크하며, 지금 유효한 것만 둔다. 공개 저장소라서 대화를 옮기거나 개인에 대한 서술을 넣지 않는다: 누가 정했는지와 뜻만 적고, 말 그대로의 기록은 git 밖에 둔다. 커밋에 그런 줄이 들어가면 훅이 막는다 (jenga의 `tools/quotes.py`, PC마다 한 번 `install --repo`로 건다). 결정 기록은 `docs/decisions/NNNN-영어-제목.md`이고 번호는 이 레포에서 0001부터 센다. 문서에서 horibot 문서는 GitHub 주소로 링크한다 (`https://github.com/horilab/horibot/blob/main/docs/...`).
