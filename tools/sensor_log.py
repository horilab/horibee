# /// script
# requires-python = ">=3.12"
# dependencies = ["pyserial>=3.5"]
# ///
"""바닥 센서(MTF-02)의 값을 몇 초 받아 요약한다.

카메라 보드에 firmware/camera-board/sensor-bridge를 넣고 센서를 꽂은 뒤 PC에서 돌린다.
웹 페이지(MicoAssistant)를 쓰고 있었으면 거기서 Disconnect를 먼저 누른다. 포트는 한 번에
하나만 열 수 있다.

    uv run tools/sensor_log.py COM5                # 10초 받아 요약
    uv run tools/sensor_log.py COM5 --listen-only  # 말을 걸지 않고 센서가 스스로 내는 것만 본다
    uv run tools/sensor_log.py COM5 --csv records/sensor/desk-30cm.csv
"""

import argparse
import csv
import struct
import time
from dataclasses import asdict, dataclass
from itertools import groupby
from pathlib import Path
from statistics import median, pstdev

HEAD = 0xEF
MSG_HEARTBEAT = 0x01
MSG_RANGE_SENSOR = 0x51
MAX_PAYLOAD = 64
RANGE_SENSOR = struct.Struct("<IIBBBxhhBBxx")


@dataclass(frozen=True)
class Reading:
    """센서가 한 번에 보내는 값. 광류는 1 m 높이로 셈한 것이라 높이(m)를 곱해야 실제 속도다."""

    time_ms: int
    distance_mm: int  # 0이면 거리를 모른다
    strength: int
    precision_cm: int
    distance_ok: int
    flow_x_cm_s: int
    flow_y_cm_s: int
    flow_quality: int
    flow_ok: int


def take_frames(buffer: bytearray) -> list[tuple[int, bytes]]:
    """다 들어온 묶음을 (종류, 내용)으로 꺼내며 buffer에서 지운다. 깨진 것은 버린다."""
    frames: list[tuple[int, bytes]] = []
    while (start := buffer.find(HEAD)) >= 0:
        del buffer[:start]
        if len(buffer) < 6:
            return frames
        size = 6 + buffer[5] + 1
        if buffer[5] <= MAX_PAYLOAD:
            if len(buffer) < size:
                return frames
            if sum(buffer[: size - 1]) & 0xFF == buffer[size - 1]:
                frames.append((buffer[3], bytes(buffer[6 : size - 1])))
                del buffer[:size]
                continue
        del buffer[0]  # 묶음의 머리가 아니었다. 다음 0xEF부터 다시 본다
    buffer.clear()
    return frames


def heartbeat(time_ms: int, seq: int) -> bytes:
    """PC가 있다고 알리는 묶음. 웹 페이지가 1초마다 보내는 것과 같다."""
    payload = struct.pack("<IBBBBBI", time_ms & 0xFFFFFFFF, 0, 0, 1, 0, 1, 0)
    body = bytes([HEAD, 1, 0, MSG_HEARTBEAT, seq & 0xFF, len(payload)]) + payload
    return body + bytes([sum(body) & 0xFF])


def read_sensor(port: str, seconds: float, talk: bool) -> tuple[list[Reading], bytes]:
    """seconds 동안 받는다. 푼 값과, 받은 바이트 그대로를 돌려준다."""
    import serial  # 시험은 포트 없이 돌아서 여기서 부른다

    readings: list[Reading] = []
    raw = bytearray()
    buffer = bytearray()
    beats = 0
    with serial.serial_for_url(port, 115200, timeout=0.05) as link:
        link.reset_input_buffer()
        start = time.monotonic()
        while (elapsed := time.monotonic() - start) < seconds:
            if talk and elapsed >= beats:
                link.write(heartbeat(round(elapsed * 1000), beats))
                beats += 1
            chunk = link.read(link.in_waiting or 1)
            raw += chunk
            buffer += chunk
            for kind, payload in take_frames(buffer):
                if kind == MSG_RANGE_SENSOR and len(payload) == RANGE_SENSOR.size:
                    readings.append(Reading(*RANGE_SENSOR.unpack(payload)))
    return readings, bytes(raw)


def summarize(readings: list[Reading]) -> str:
    """받은 값의 요약. 빠르기는 센서의 시계로 셈한다."""

    def spread(name: str) -> str:
        values = [getattr(r, name) for r in readings]
        return f"가운데 {median(values):g}, {min(values)} ~ {max(values)}"

    distances = [r.distance_mm for r in readings]
    known = [d for d in distances if d]  # 0은 거리를 모른다는 뜻이다
    wobble = f"{pstdev(known):.1f} mm" if known else "모름"
    # 드론은 같은 값이 길게 이어지면 센서가 굳은 것으로 본다 (docs/height-fix.md). 멀쩡한 센서를
    # 가만히 두었을 때 얼마나 이어지는지 알아야 그 횟수를 정한다.
    longest = max(len(list(same)) for _, same in groupby(distances))
    span_ms = readings[-1].time_ms - readings[0].time_ms
    rate = f"1초에 {(len(readings) - 1) * 1000 / span_ms:.1f}번" if span_ms > 0 else "빠르기 모름"
    return "\n".join(
        [
            f"값 {len(readings)}번, {rate}",
            f"거리 (mm): {spread('distance_mm')}",
            f"거리의 흔들림 (표준편차): {wobble}",
            f"거리를 모른 것 (0): {len(distances) - len(known)}번, "
            f"같은 거리가 이어진 가장 긴 횟수: {longest}번",
            f"광류 x (1 m에서 cm/s): {spread('flow_x_cm_s')}",
            f"광류 y (1 m에서 cm/s): {spread('flow_y_cm_s')}",
            f"광류 품질 (0 ~ 255): {spread('flow_quality')}",
            f"못 쓴다고 한 것: 거리 {sum(not r.distance_ok for r in readings)}번, "
            f"광류 {sum(not r.flow_ok for r in readings)}번",
        ]
    )


def write_csv(path: Path, readings: list[Reading]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(Reading.__dataclass_fields__))
        writer.writeheader()
        writer.writerows(asdict(r) for r in readings)


def main() -> None:
    parser = argparse.ArgumentParser(description="바닥 센서의 값을 몇 초 받아 요약한다")
    parser.add_argument("port", help="카메라 보드의 포트 (예: COM5)")
    parser.add_argument("--seconds", type=float, default=10.0)
    parser.add_argument("--listen-only", action="store_true", help="센서에 말을 걸지 않는다")
    parser.add_argument("--csv", type=Path, help="받은 값을 이 파일에 남긴다")
    args = parser.parse_args()

    readings, raw = read_sensor(args.port, args.seconds, talk=not args.listen_only)
    print(f"받은 바이트 {len(raw)}")
    if readings:
        print(summarize(readings))
        if args.csv:
            write_csv(args.csv, readings)
            print(f"남긴 곳: {args.csv}")
    elif raw:
        # 다른 꼴(MAVLink, MSP)로 말하는 것일 수 있다. 앞부분을 보고 가린다.
        print("아는 꼴의 값이 없다. 앞 96바이트:")
        print(raw[:96].hex(" "))


if __name__ == "__main__":
    main()
