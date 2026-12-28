# horibee

방 안을 날아다니는 작은 드론. 작은 카메라를 달아 와이파이로 영상을 PC에 보내고, SLAM으로 집 전체 지도를 만드는 것을 목표로 한다. 같은 SLAM을 RC카 [horicar](https://github.com/horilab/horicar)에도 써 보고, 로봇 팔 [horibot](https://github.com/horilab/horibot)과 데이터를 주고받는다. GitHub 조직 horilab의 레포다. 이름은 드론이라는 말이 원래 수벌을 뜻하는 데서 왔다.

무엇부터 하는지와 그 결과는 [순서와 결과](docs/steps.md)에, 지금 단계는 [진행 상황](docs/status.md)에 있다.

## 문서

| 문서 | 내용 |
|---|---|
| [steps.md](docs/steps.md) | 만드는 순서, 단계마다 할 일과 결과 표 |
| [status.md](docs/status.md) | 지금 단계, 할 일, 더 논의할 것 |
| [intent.md](docs/intent.md) | 사용자의 의도 |
| [design.md](docs/design.md) | 전체 그림: 부품 사양, 배선, 무게와 힘, 프로그램 |
| [flight-firmware.md](docs/flight-firmware.md) | 드론에 든 공식 비행 펌웨어의 안쪽: 변수의 자리와 읽고 쓰는 법 |
| [height-fix.md](docs/height-fix.md) | 드론이 제 높이를 잘못 아는 것을 바닥 센서로 바로잡는 방법 |
| [bom.md](docs/bom.md) | 부품표 |
| [decisions/](docs/decisions/) | 결정 기록 |

## 폴더

| 폴더 | 내용 |
|---|---|
| [docs/](docs/) | 문서 |
| [firmware/](firmware/) | 보드에 올리는 프로그램 |
| [tools/](tools/) | PC에서 돌리는 짧은 도구 |
| [tests/](tests/) | 도구의 시험 |

문서·코드·테스트·git 규칙은 horibot의 [conventions.md](https://github.com/horilab/horibot/blob/main/docs/conventions.md)를 따른다. 이 레포만의 것은 [CLAUDE.md](CLAUDE.md)에 있다.

## 라이선스

[MIT](LICENSE)
