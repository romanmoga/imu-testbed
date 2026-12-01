#include <Wire.h>
#include <math.h>

const uint8_t IMU = 0x68;
const uint8_t CONFIG = 0x1A, GYRO_CONFIG = 0x1B, ACCEL_CONFIG = 0x1C,
              ACCEL_CONFIG2 = 0x1D, ACCEL_XOUT_H = 0x3B, PWR_MGMT_1 = 0x6B;
const float ACC_LSB = 16384.0, GYR_LSB = 131.0;

// M2 calibration, Nov 26 (offset in g, scale = g per 1 g)
const float ACC_OFF[3]   = {0.0053, -0.0006, 0.0662};
const float ACC_SCALE[3] = {0.9980,  1.0013, 1.0055};
float gyroBias[3] = {0, 0, 0};          // re-measured at every startup

const unsigned long PERIOD_US = 5000;   // 200 Hz tick
const float DT = PERIOD_US * 1e-6;      // seconds per tick
const float ALPHA = 0.98;               // trust in gyro
const float RAD2DEG = 57.29578;

float pitch = 0, roll = 0;
uint32_t seq = 0;                       // tick number
unsigned long nextT, prevBusy = 0;

void writeReg(uint8_t reg, uint8_t val) {
  Wire.beginTransmission(IMU); Wire.write(reg); Wire.write(val); Wire.endTransmission();
}

bool readRaw(int16_t v[7]) {            // ax ay az temp gx gy gz
  Wire.beginTransmission(IMU);
  Wire.write(ACCEL_XOUT_H);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(IMU, (uint8_t)14) != 14) return false;
  for (int i = 0; i < 7; i++) {
    uint8_t hi = Wire.read(), lo = Wire.read();
    v[i] = (int16_t)((hi << 8) | lo);
  }
  return true;
}

void accelG(const int16_t v[7], float a[3]) {
  for (int i = 0; i < 3; i++) a[i] = (v[i] / ACC_LSB - ACC_OFF[i]) / ACC_SCALE[i];
}

void measureGyroBias(int n) {           // board must be still
  long sum[3] = {0, 0, 0};
  int16_t v[7];
  int got = 0;
  while (got < n) {
    if (readRaw(v)) { for (int i = 0; i < 3; i++) sum[i] += v[i + 4]; got++; }
    delay(5);
  }
  for (int i = 0; i < 3; i++) gyroBias[i] = (sum[i] / (float)n) / GYR_LSB;
}

void setup() {
  Serial.begin(1000000);
  Wire.begin();
  Wire.setClock(400000);                // fast I2C so a read takes ~0.5 ms
  Wire.setWireTimeout(3000, true);
  writeReg(PWR_MGMT_1, 0x80); delay(100);   // reset
  writeReg(PWR_MGMT_1, 0x01); delay(50);    // wake
  writeReg(CONFIG, 0x03);  writeReg(GYRO_CONFIG, 0x00);
  writeReg(ACCEL_CONFIG, 0x00); writeReg(ACCEL_CONFIG2, 0x03);
  delay(100);

  Serial.println(F("# keep still: measuring gyro bias (2 s)"));
  measureGyroBias(400);
  Serial.print(F("# gyro bias dps: "));
  for (int i = 0; i < 3; i++) { Serial.print(gyroBias[i], 4); Serial.print(' '); }
  Serial.println();

  int16_t v[7]; float a[3];             // start angles from gravity
  if (readRaw(v)) {
    accelG(v, a);
    roll  = atan2(a[1], a[2]) * RAD2DEG;
    pitch = atan2(-a[0], sqrt(a[1] * a[1] + a[2] * a[2])) * RAD2DEG;
  }
  Serial.println(F("seq,t_us,ax,ay,az,temp,gx,gy,gz,pitch_cdeg,roll_cdeg,prev_busy_us"));
  nextT = micros() + PERIOD_US;
}

void loop() {
  while ((long)(micros() - nextT) < 0) {}          // wait for the tick
  unsigned long t = micros();
  while ((long)(t - nextT) >= (long)PERIOD_US) {   // missed ticks -> skip (shows as dropped)
    nextT += PERIOD_US; seq++;
  }
  nextT += PERIOD_US;

  int16_t v[7];
  if (readRaw(v)) {
    float a[3], g[3];
    accelG(v, a);
    for (int i = 0; i < 3; i++) g[i] = v[i + 4] / GYR_LSB - gyroBias[i];
    float rollAcc  = atan2(a[1], a[2]) * RAD2DEG;
    float pitchAcc = atan2(-a[0], sqrt(a[1] * a[1] + a[2] * a[2])) * RAD2DEG;
    roll  = ALPHA * (roll  + g[0] * DT) + (1 - ALPHA) * rollAcc;
    pitch = ALPHA * (pitch + g[1] * DT) + (1 - ALPHA) * pitchAcc;

    Serial.print(seq); Serial.print(',');
    Serial.print(t);   Serial.print(',');
    for (int i = 0; i < 7; i++) { Serial.print(v[i]); Serial.print(','); }
    Serial.print((long)(pitch * 100)); Serial.print(',');
    Serial.print((long)(roll * 100));  Serial.print(',');
    Serial.println(prevBusy);
  }
  seq++;
  prevBusy = micros() - t;              // how long this tick's work took
}