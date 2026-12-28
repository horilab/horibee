"""tools/sensor_log.py가 센서의 묶음을 옳게 푸는지 본다.

기준 바이트는 센서 회사의 웹 페이지에서 얻었다 (MicoAssistant 1.0.9, 2026-12-23): 페이지가
VALUES_FRAME을 VALUES로 화면에 보였고, PAGE_HEARTBEAT를 센서에 보냈다.
"""

from tools.sensor_log import (
    MSG_HEARTBEAT,
    MSG_RANGE_SENSOR,
    RANGE_SENSOR,
    Reading,
    heartbeat,
    summarize,
    take_frames,
)

VALUES_FRAME = bytes.fromhex(
    "ef 0f 00 51 2a 14 40 e2 01 00 d2 04 00 00 c9 03 01 00 c7 ff 59 00 b1 01 00 00 24"
)
VALUES = Reading(
    time_ms=123456,
    distance_mm=1234,
    strength=201,
    precision_cm=3,
    distance_ok=1,
    flow_x_cm_s=-57,
    flow_y_cm_s=89,
    flow_quality=177,
    flow_ok=1,
)
PAGE_HEARTBEAT = bytes.fromhex("ef 01 00 01 00 0d 37 b8 a1 a0 00 00 01 00 01 00 00 00 00 30")


def test_reads_the_values_the_maker_page_shows() -> None:
    [(kind, payload)] = take_frames(bytearray(VALUES_FRAME))
    assert kind == MSG_RANGE_SENSOR
    assert Reading(*RANGE_SENSOR.unpack(payload)) == VALUES


def test_heartbeat_is_the_same_as_the_page_sends() -> None:
    assert heartbeat(time_ms=0xA0A1B837, seq=0) == PAGE_HEARTBEAT
    assert take_frames(bytearray(PAGE_HEARTBEAT))[0][0] == MSG_HEARTBEAT


def test_frame_split_over_reads_comes_out_once() -> None:
    buffer = bytearray()
    found = []
    for byte in VALUES_FRAME * 3:
        buffer.append(byte)
        found += take_frames(buffer)
    assert len(found) == 3
    assert not buffer


def test_boot_text_and_broken_frames_are_skipped() -> None:
    broken = bytearray(VALUES_FRAME)
    broken[8] ^= 0x01
    too_long = bytes([0xEF, 1, 2, 3, 4, 200])
    stream = b"ESP-ROM:esp32s3\r\n" + broken + too_long + VALUES_FRAME
    assert [kind for kind, _ in take_frames(bytearray(stream))] == [MSG_RANGE_SENSOR]


def test_summary_uses_the_sensor_clock() -> None:
    readings = [Reading(1000 + 20 * i, 600 + i, 200, 2, 1, 0, 0, 180, 1) for i in range(51)]
    text = summarize(readings)
    assert "값 51번, 1초에 50.0번" in text
    assert "거리 (mm): 가운데 625, 600 ~ 650" in text


def test_summary_tells_wobble_and_repeats() -> None:
    distances = [0, 0, 300, 300, 300, 302, 298, 300]
    readings = [Reading(1000 + 20 * i, d, 200, 2, 1, 0, 0, 180, 1) for i, d in enumerate(distances)]
    text = summarize(readings)
    assert "흔들림 (표준편차): 1.2 mm" in text  # 모르는 값(0)은 빼고 셈한다
    assert "거리를 모른 것 (0): 2번, 같은 거리가 이어진 가장 긴 횟수: 3번" in text


def test_summary_without_any_known_distance() -> None:
    readings = [Reading(1000 + 20 * i, 0, 0, 0, 0, 0, 0, 0, 0) for i in range(5)]
    assert "흔들림 (표준편차): 모름" in summarize(readings)
