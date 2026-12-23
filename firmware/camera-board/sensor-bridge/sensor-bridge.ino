// 바닥 센서(MTF-02)와 PC를 잇는 다리.
//
// 센서에는 USB가 없다. 카메라 보드(Stamp-S3Bat)가 센서에 전기를 주고, 시리얼로 오가는
// 바이트를 USB로 그대로 옮긴다. 숫자를 풀어 보여 주는 일은 PC가 한다: 센서 회사의 웹 페이지
// https://micoair.com/assistant/
//
// 배선과 하는 순서는 docs/steps.md의 4-2에 있다.

#include <M5PM1.h>
#include <Wire.h>
#include <class/cdc/cdc_device.h>

#if ARDUINO_USB_MODE || !ARDUINO_USB_CDC_ON_BOOT
#error "USBMode=default,CDCOnBoot=cdc로 빌드한다 (sketch.yaml). 까닭은 sendToPc 위에 있다"
#endif

constexpr int PIN_SENSOR_RX = 7;  // 센서의 Tx가 들어온다
constexpr int PIN_SENSOR_TX = 6;  // 센서의 Rx로 나간다
constexpr uint32_t SENSOR_BAUD = 115200;
constexpr uint32_t SENSOR_BOOT_MS = 3000;  // 전기를 준 뒤 센서를 기다리는 가장 긴 시간
constexpr uint32_t SILENCE_MS = 500;       // 센서는 1초에 50번 보낸다. 이만큼 없으면 멈춘 것이다

enum class Light { NoSensor, Quiet, Flowing };

M5PM1 pm1;  // 전원 칩. 5 V 출력과 보드의 불이 여기에 달려 있다
HardwareSerial &sensor = Serial1;
bool sensorFound = false;
uint32_t lastByteMs = 0;

// USB는 TinyUSB 방식(USBMode=default)이다. 다른 방식(hwcdc)은 PC가 포트를 여닫을 때 바뀌는
// DTR과 RTS가 칩의 다시 켜기 회로에 이어져 있어, 그때 보드가 멈출 수 있다.
// Serial.write는 PC가 DTR을 켜지 않으면 글자를 버린다. 켜는지는 PC 프로그램마다 다르므로
// TinyUSB에 바로 쓴다.
void sendToPc(const uint8_t *data, size_t size) {
  tud_cdc_write(data, size);
  tud_cdc_write_flush();
}

// 초록은 쓰지 않는다. 이 보드에서 초록은 프로그램을 받는 상태다.
void showLight(Light light) {
  constexpr uint8_t ON = 64;
  switch (light) {
    case Light::NoSensor: pm1.setLedColor(0, ON, 0, 0); break;      // 빨강
    case Light::Quiet: pm1.setLedColor(0, ON, ON / 2, 0); break;    // 노랑
    case Light::Flowing: pm1.setLedColor(0, 0, 0, ON); break;       // 파랑
  }
  pm1.refreshLeds();
}

void startPowerChip() {
  // 이 라이브러리는 하는 일을 USB로 찍는 것이 기본이다. 센서 값 사이에 섞이지 않게 끈다.
  M5PM1::setLogLevel(M5PM1_LOG_LEVEL_NONE);
  while (pm1.begin(&Wire, M5PM1_DEFAULT_ADDR, SDA, SCL, M5PM1_I2C_FREQ_100K) != M5PM1_OK) {
    const char message[] = "power chip (M5PM1) does not answer\r\n";
    sendToPc(reinterpret_cast<const uint8_t *>(message), sizeof(message) - 1);
    delay(1000);
  }
  pm1.pinMode(M5PM1_GPIO_NUM_0, M5PM1_OTHER);  // G0이 불에 보내는 신호다
  pm1.setLedEnLevel(true);
  pm1.setLedCount(1);
}

// 5 V 출력은 처음에 꺼져 있다. 전원 칩의 G1이 스위치다.
void turnOnSensorPower() {
  pm1.gpioSetFunc(M5PM1_GPIO_NUM_1, M5PM1_GPIO_FUNC_GPIO);
  pm1.gpioSetMode(M5PM1_GPIO_NUM_1, M5PM1_GPIO_MODE_OUTPUT);
  pm1.gpioSetDrive(M5PM1_GPIO_NUM_1, M5PM1_GPIO_DRIVE_PUSHPULL);
  pm1.gpioSetOutput(M5PM1_GPIO_NUM_1, true);
}

// 센서가 켜져 있고 선이 맞으면 센서의 Tx가 이 핀을 3.3 V로 올린다. 시리얼을 열면 핀이 저절로
// 올라가 구별할 수 없으므로, 열기 전에 본다. 튀는 값에 속지 않게 여러 번 센다.
bool waitForSensor() {
  pinMode(PIN_SENSOR_RX, INPUT_PULLDOWN);
  int highs = 0;
  for (uint32_t start = millis(); millis() - start < SENSOR_BOOT_MS; delay(1)) {
    if (digitalRead(PIN_SENSOR_RX) == HIGH && ++highs >= 20) return true;
  }
  return false;
}

void setup() {
  startPowerChip();
  showLight(Light::NoSensor);
  turnOnSensorPower();
  sensorFound = waitForSensor();
  sensor.setRxBufferSize(1024);
  sensor.begin(SENSOR_BAUD, SERIAL_8N1, PIN_SENSOR_RX, PIN_SENSOR_TX);
}

void loop() {
  static Light shown = Light::NoSensor;
  uint8_t buffer[256];

  if (const size_t size = sensor.read(buffer, sizeof(buffer))) {
    sendToPc(buffer, size);
    sensorFound = true;
    lastByteMs = millis();
  }
  if (const size_t size = Serial.read(buffer, sizeof(buffer))) {
    sensor.write(buffer, size);
  }

  const bool flowing = lastByteMs != 0 && millis() - lastByteMs < SILENCE_MS;
  const Light light = flowing ? Light::Flowing : sensorFound ? Light::Quiet : Light::NoSensor;
  if (light != shown) {
    showLight(light);
    shown = light;
  }
  delay(1);
}
