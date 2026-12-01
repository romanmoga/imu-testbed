#include <Wire.h>

const uint8_t WHO_AM_I = 0x75;   // "who are you?" register

// Read one byte from register 'reg' of the chip at address 'addr'
uint8_t readReg(uint8_t addr, uint8_t reg) {
  Wire.beginTransmission(addr);
  Wire.write(reg);                                   // which register
  if (Wire.endTransmission(false) != 0) return 0xFF; // no answer
  Wire.requestFrom(addr, (uint8_t)1);                // ask for 1 byte
  return Wire.available() ? Wire.read() : 0xFF;
}

void setup() {
  Serial.begin(115200);
  Wire.begin();
  Wire.setWireTimeout(3000, true);  // don't freeze if the bus is stuck
  delay(100);

  Serial.println("I2C scan:");
  uint8_t imu = 0;
  for (uint8_t a = 1; a < 127; a++) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission() == 0) {
      Serial.print("  device at 0x"); Serial.println(a, HEX);
      if (a == 0x68 || a == 0x69) imu = a;
    }
  }
  if (!imu) { Serial.println("No IMU at 0x68/0x69 -> check wiring"); return; }

  Serial.print("IMU address 0x"); Serial.print(imu, HEX);
  Serial.print("  WHO_AM_I = 0x"); Serial.println(readReg(imu, WHO_AM_I), HEX);
}

void loop() {}