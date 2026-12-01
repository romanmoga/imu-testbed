#include <Wire.h>

const uint8_t IMU = 0x68;
// MPU-6500 registers
const uint8_t CONFIG = 0x1A, GYRO_CONFIG = 0x1B, ACCEL_CONFIG = 0x1C,
              ACCEL_CONFIG2 = 0x1D, ACCEL_XOUT_H = 0x3B, PWR_MGMT_1 = 0x6B;
const float ACC_LSB_PER_G   = 16384.0;  // +/-2 g range
const float GYR_LSB_PER_DPS = 131.0;    // +/-250 deg/s range

bool streaming = true;

void writeReg(uint8_t reg, uint8_t val) {
  Wire.beginTransmission(IMU);
  Wire.write(reg);
  Wire.write(val);
  Wire.endTransmission();
}

// Read 14 bytes from 0x3B: ax ay az temp gx gy gz (each high byte, low byte)
bool readRaw(int16_t v[7]) {
  Wire.beginTransmission(IMU);
  Wire.write(ACCEL_XOUT_H);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(IMU, (uint8_t)14) != 14) return false;
  for (int i = 0; i < 7; i++) {
    uint8_t hi = Wire.read();
    uint8_t lo = Wire.read();
    v[i] = (int16_t)((hi << 8) | lo);
  }
  return true;
}

void toUnits(const int16_t v[7], float x[6]) {
  for (int i = 0; i < 3; i++) x[i]     = v[i]     / ACC_LSB_PER_G;    // g
  for (int i = 0; i < 3; i++) x[i + 3] = v[i + 4] / GYR_LSB_PER_DPS;  // deg/s
}

// Collect n samples at 200 Hz; print mean and std of each axis (Welford method)
void capture(int n) {
  float mean[6] = {0}, m2[6] = {0}, tSum = 0;
  int16_t v[7]; float x[6];
  int got = 0, fails = 0;
  unsigned long next = micros();
  while (got < n) {
    next += 5000;                                   // 5000 us = 200 Hz
    while ((long)(micros() - next) < 0) {}
    if (!readRaw(v)) { fails++; continue; }
    toUnits(v, x);
    got++;
    for (int i = 0; i < 6; i++) {
      float d = x[i] - mean[i];
      mean[i] += d / got;
      m2[i]   += d * (x[i] - mean[i]);
    }
    tSum += v[3] / 333.87 + 21.0;                   // MPU-6500 temp in C
  }
  const char* name[6] = {"ax[g]", "ay[g]", "az[g]", "gx[dps]", "gy[dps]", "gz[dps]"};
  Serial.println("---- CAPTURE (1000 samples @ 200 Hz) ----");
  for (int i = 0; i < 6; i++) {
    Serial.print(name[i]); Serial.print("  mean "); Serial.print(mean[i], 4);
    Serial.print("  std ");  Serial.println(sqrt(m2[i] / (got - 1)), 4);
  }
  Serial.print("temp[C] mean "); Serial.print(tSum / got, 2);
  Serial.print("   read fails "); Serial.println(fails);
  Serial.println("----------------------------------------");
}

void setup() {
  Serial.begin(115200);
  Wire.begin();
  Wire.setWireTimeout(3000, true);
  writeReg(PWR_MGMT_1, 0x80);   // reset chip
  delay(100);
  writeReg(PWR_MGMT_1, 0x01);   // wake up, best clock source
  delay(50);
  writeReg(CONFIG, 0x03);       // gyro low-pass ~41 Hz
  writeReg(GYRO_CONFIG, 0x00);  // +/-250 deg/s
  writeReg(ACCEL_CONFIG, 0x00); // +/-2 g
  writeReg(ACCEL_CONFIG2, 0x03);// accel low-pass ~45 Hz
  delay(100);
  Serial.println("Live: ax ay az [g] | gx gy gz [dps].  c = capture, s = live on");
}

void loop() {
  if (Serial.available()) {
    char c = Serial.read();
    if (c == 'c') { streaming = false; delay(1500); capture(1000); }  // 1.5 s to let it settle
    if (c == 's') streaming = true;
  }
  static unsigned long last = 0;
  if (streaming && millis() - last >= 200) {
    last = millis();
    int16_t v[7]; float x[6];
    if (!readRaw(v)) { Serial.println("read error"); return; }
    toUnits(v, x);
    for (int i = 0; i < 6; i++) {
      Serial.print(x[i], 3);
      Serial.print(i == 2 ? "  |  " : "  ");
    }
    Serial.println();
  }
}