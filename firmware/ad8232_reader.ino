// Arduino Uno bench test only. Send one ADC count per line, no headers.
const unsigned long PERIOD_US = 1000000UL / 250;
unsigned long nextSample;

void setup() {
  Serial.begin(115200);
  nextSample = micros();
}

void loop() {
  unsigned long now = micros();
  if ((long)(now - nextSample) < 0) return;
  nextSample += PERIOD_US;
  // Skip missed slots instead of producing a burst of stale samples.
  if ((long)(now - nextSample) >= 0) nextSample = now + PERIOD_US;
  Serial.println(analogRead(A0));
}
