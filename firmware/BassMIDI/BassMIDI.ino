// =====================================================================
//  BassMIDI  -  5-string bass-to-MIDI converter for Teensy 4.0 / 4.1
//  For the x1 preamp (no gain resistor). See the top of Config.h.
// ---------------------------------------------------------------------
//  Board:     Teensy 4.0  (Teensyduino / Arduino IDE 2.x)
//  USB Type:  "Serial + MIDI"
//  CPU:       600 MHz
//
//  One magnetic coil per string -> one preamp per string -> A0..A4
//  Outputs:   USB-MIDI (class compliant)  +  5-pin DIN MIDI on Serial1 TX
//
//  Simple version: every note is a plain MIDI note on channel 1.
//  No pitch bend, no per-string/MPE mode.
//
//  Controls
//    MODE   button short press : POLY <-> MONO
//    OCTAVE button short press : transpose 0 -> +12 -> +24 -> -12 -> 0
//    hold MODE 2 s             : noise calibration (mute the strings)
//    hold OCTAVE 2 s           : string calibration (pluck each string in turn)
//    hold both at power-up     : factory reset
//    SENS pot                  : pluck sensitivity (left = less sensitive)
//
//  Serial Monitor (115200 baud) does the same without buttons:
//    c = noise calibration      x = string calibration (levels + crosstalk)
//    m = POLY/MONO              o = next octave
//    t = AUTO <-> MANUAL settings (AUTO: c and x set trigger, note-off,
//        string volumes and velocity; MANUAL: the Config.h numbers)
//    + / - = more / less sensitive (only when USE_SENS_POT is 0)
//    l = level meters   n = note printing   s = status   h = help
//    a = audio monitor: hear one string on the Mac (needs USB Type
//        "Serial + MIDI + Audio"; type again for the next string / off)
//    w = save the sensitivity set with + / -
//
//  Per-string gain, trigger, sustain, hold and the velocity floor are set in
//  Config.h: change them there and upload again.
//  The Teensy's on-board orange LED mirrors the status LED blinks.
//
//  Per-string sensitivity:
//    * 'c' measures the noise on EACH string and gives each its own trigger
//      level, so one noisy channel no longer makes every string deaf.
//    * 'x' measures how loud each string is and turns the quiet ones up
//      (up to 4x) so all strings look the same size to the tracker. This
//      matters for playing two strings at once: a quiet string is no longer
//      mistaken for leakage from its louder neighbour.
// =====================================================================
#include <EEPROM.h>
#include <stdarg.h>
#include "Config.h"
#include "StringTracker.h"

using namespace bassmidi;

// ---------------------------------------------------------------------
//  Persistent settings
// ---------------------------------------------------------------------
// The calibration values below are stored in RAW units (no software gain),
// so they work in both AUTO and MANUAL mode and you can switch with 't'.
struct Settings {
  uint32_t magic;
  uint8_t  mode;                       // 0 = poly, 1 = mono
  int8_t   octave;                     // -1..+2
  uint8_t  stringsCalibrated;          // 1 after a successful 'x'
  uint8_t  autoMode;                   // 1 = AUTO (from c and x), 0 = MANUAL (Config.h)
  uint8_t  noiseCalibrated;            // 1 after a successful 'c'
  uint8_t  pad[3];
  float    noiseThr[NUM_STRINGS];      // AUTO trigger level per string (raw, before volume match)
  float    offRatio[NUM_STRINGS];      // AUTO note-off level, as a fraction of the trigger level
  float    level[NUM_STRINGS];         // AUTO volume match per string (from 'x')
  float    xt[NUM_STRINGS][NUM_STRINGS];  // leakage between coils (raw units)
  float    humK[NUM_STRINGS];          // how much of the hum coil to subtract per string
  float    velFloor;                   // AUTO: level that gives velocity 1 (0 = trigger level)
  float    velRangeDb;                 // AUTO: dB from velFloor up to velocity 127
};

// MANUAL settings (from Config.h) and the sensitivity, saved on the Teensy.
// Defined up here, before any function, because the Arduino IDE adds its
// own function declarations above the first function, and
// manualIsValid(const ManualSettings&) needs this type to exist by then.
struct ManualSettings {
  uint32_t magic;
  uint32_t defaultsHash;               // which Config.h numbers these started from
  float    gain[NUM_STRINGS];          // GAIN_x
  float    thresh[NUM_STRINGS];        // THRESH_x
  float    sustain[NUM_STRINGS];       // SUSTAIN_x
  uint16_t holdMs[NUM_STRINGS];        // HOLD_MS_x (used in AUTO too)
  float    velFloor;                   // VEL_FLOOR
  float    sens;                       // '+' / '-' sensitivity (threshold multiplier)
};
// NO-GAIN build: different magic, so calibration saved by the x101 build
// (wrong by ~100x for this hardware) is discarded and it starts fresh.
static const uint32_t SETTINGS_MAGIC = 0xBA55E100 + NUM_STRINGS;   // E1: no-gain build
Settings settings;

enum Mode : uint8_t { MODE_POLY = 0, MODE_MONO = 1 };
static const float MAX_LEVEL_GAIN = 4.0f;
// AUTO mode limits
static const float AUTO_OFF_NOISE_X   = 1.5f;   // note off when the level falls to 1.5x the noise
static const float AUTO_OFF_MIN       = 0.10f;  // note-off level: 10%..60% of the trigger level
static const float AUTO_OFF_MAX       = 0.60f;
static const float AUTO_VEL_MEDIUM    = 90.0f;  // a medium pluck in 'x' maps to about this velocity
static const float AUTO_VEL_RANGE_MIN = 12.0f;  // dB
static const float AUTO_VEL_RANGE_MAX = 60.0f;

bool finiteInRange(float v, float lo, float hi) {
  return v == v && v >= lo && v <= hi;  // rejects NaN and infinities as well
}

bool settingsAreValid() {
  if (settings.magic != SETTINGS_MAGIC || settings.mode > MODE_MONO ||
      settings.octave < -1 || settings.octave > 2 || settings.stringsCalibrated > 1 ||
      settings.autoMode > 1 || settings.noiseCalibrated > 1) return false;
  if (!finiteInRange(settings.velFloor, 0.0f, 1.0f)) return false;
  if (!finiteInRange(settings.velRangeDb, AUTO_VEL_RANGE_MIN, AUTO_VEL_RANGE_MAX)) return false;
  for (int s = 0; s < NUM_STRINGS; s++) {
    if (!finiteInRange(settings.noiseThr[s], MIN_ON_THRESHOLD, 1.0f)) return false;
    if (!finiteInRange(settings.offRatio[s], AUTO_OFF_MIN, AUTO_OFF_MAX)) return false;
    if (!finiteInRange(settings.level[s], 1.0f, MAX_LEVEL_GAIN)) return false;
    if (!finiteInRange(settings.humK[s], -3.0f, 3.0f)) return false;
    for (int o = 0; o < NUM_STRINGS; o++)
      if (!finiteInRange(settings.xt[s][o], -2.5f, 2.5f)) return false;
  }
  return true;
}

void resetSettings() {
  memset(&settings, 0, sizeof(settings));
  settings.magic = SETTINGS_MAGIC;
  settings.mode = MODE_POLY;
  settings.octave = 0;
  settings.autoMode = MANUAL_SETTINGS ? 0 : 1;   // starting mode; 't' switches
  settings.velFloor = 0.0f;
  settings.velRangeDb = 36.0f;
  for (int s = 0; s < NUM_STRINGS; s++) {
    settings.noiseThr[s] = DEFAULT_ON_THRESHOLD;
    settings.offRatio[s] = 0.4f;
    settings.level[s] = 1.0f;
  }
}

void loadSettings() {
  EEPROM.get(0, settings);
  if (!settingsAreValid()) resetSettings();
}
void saveSettings() { EEPROM.put(0, settings); }

// ---------------------------------------------------------------------
//  MANUAL settings (from Config.h) and the sensitivity, saved on the Teensy
// ---------------------------------------------------------------------
// Kept apart from the calibration above (own EEPROM slot), so changing them
// never touches what c and x measured. Config.h gives the starting values.
// (struct ManualSettings is defined near the top, next to struct Settings)
static const uint32_t MANUAL_MAGIC = 0x4D4E4700 + NUM_STRINGS;
// Teensy 4.0 has only 1080 bytes of EEPROM (4.1: 4284). The old address 1024
// cut MANUAL saves off past byte 1079 on a Teensy 4.0, so they never loaded
// after a restart. Settings uses ~200 bytes at 0, so 256 is clear of it.
static const int MANUAL_EEPROM_ADDR = 256;
ManualSettings man, manSaved;                 // in use / as stored in EEPROM

// Limits
static const float MAN_GAIN_MIN = 0.1f,    MAN_GAIN_MAX = 20.0f;
static const float MAN_THR_MIN  = 0.0005f, MAN_THR_MAX  = 2.0f;
static const float MAN_SUS_MIN  = 0.05f,   MAN_SUS_MAX  = 0.95f;
static const int   MAN_HOLD_MIN = 10,      MAN_HOLD_MAX = 1000;
static const float MAN_VF_MIN   = 0.0f,    MAN_VF_MAX   = 1.0f;
static const float SENS_MIN     = 0.4f,    SENS_MAX     = 3.0f;

uint32_t configDefaultsHash() {          // FNV-1a over the Config.h numbers
  uint32_t h = 2166136261u;
  auto mix = [&h](const void* p, size_t n) {
    const uint8_t* b = (const uint8_t*)p;
    for (size_t i = 0; i < n; i++) { h ^= b[i]; h *= 16777619u; }
  };
  const float vf = VEL_FLOOR;
  mix(STRING_GAIN, sizeof(STRING_GAIN)); mix(MANUAL_THRESHOLD, sizeof(MANUAL_THRESHOLD));
  mix(STRING_SUSTAIN, sizeof(STRING_SUSTAIN)); mix(STRING_HOLD_MS, sizeof(STRING_HOLD_MS));
  mix(&vf, sizeof(vf));
  return h;
}

void manualFromConfig() {
  const float keepSens = (man.magic == MANUAL_MAGIC) ? man.sens : 1.0f;
  memset(&man, 0, sizeof(man));
  man.magic = MANUAL_MAGIC;
  man.defaultsHash = configDefaultsHash();
  for (int s = 0; s < NUM_STRINGS; s++) {
    man.gain[s] = STRING_GAIN[s];
    man.thresh[s] = MANUAL_THRESHOLD[s];
    man.sustain[s] = STRING_SUSTAIN[s];
    man.holdMs[s] = (uint16_t)clampv(STRING_HOLD_MS[s], MAN_HOLD_MIN, MAN_HOLD_MAX);
  }
  man.velFloor = VEL_FLOOR;
  man.sens = finiteInRange(keepSens, SENS_MIN, SENS_MAX) ? keepSens : 1.0f;
}

bool manualIsValid(const ManualSettings& m) {
  if (m.magic != MANUAL_MAGIC || m.defaultsHash != configDefaultsHash()) return false;
  if (!finiteInRange(m.velFloor, MAN_VF_MIN, MAN_VF_MAX) || !finiteInRange(m.sens, SENS_MIN, SENS_MAX)) return false;
  for (int s = 0; s < NUM_STRINGS; s++) {
    if (!finiteInRange(m.gain[s], MAN_GAIN_MIN, MAN_GAIN_MAX)) return false;
    if (!finiteInRange(m.thresh[s], MAN_THR_MIN, MAN_THR_MAX)) return false;
    if (!finiteInRange(m.sustain[s], MAN_SUS_MIN, MAN_SUS_MAX)) return false;
    if (m.holdMs[s] < MAN_HOLD_MIN || m.holdMs[s] > MAN_HOLD_MAX) return false;
  }
  return true;
}

// Returns false if the saved values were missing or Config.h has changed.
bool loadManual() {
  ManualSettings m;
  EEPROM.get(MANUAL_EEPROM_ADDR, m);
  if (manualIsValid(m)) { man = m; manSaved = m; return true; }
  manualFromConfig();
  manSaved = man;            // nothing different from Config.h, so nothing unsaved
  return false;
}
void saveManual() { EEPROM.put(MANUAL_EEPROM_ADDR, man); manSaved = man; }
bool manualUnsaved() { return memcmp(&man, &manSaved, sizeof(man)) != 0; }

// ---------------------------------------------------------------------
//  Sampling: 5 kHz per string in a timer interrupt -> lock-free FIFO
// ---------------------------------------------------------------------
IntervalTimer sampleTimer;
static const int FIFO_LEN = 512;                 // ~100 ms of slack
static const int NUM_CH = NUM_STRINGS + (USE_HUM_REF ? 1 : 0);
volatile uint16_t fifo[FIFO_LEN][NUM_CH];
volatile uint32_t fifoHead = 0, fifoTail = 0, fifoOverruns = 0;
volatile uint16_t potRaw = 512;      // the pot is read here too: never call
                                     // analogRead() from loop() while the ISR runs
void audioMonitorTick();             // audio monitor clock (defined further down)
void sampleISR() {
  audioMonitorTick();
  static uint8_t potDiv = 0;
#if USE_SENS_POT
  if (++potDiv >= 50) { potDiv = 0; potRaw = analogRead(PIN_POT_SENS); }   // 100 Hz
#else
  (void)potDiv;                      // no pot fitted: pin 20 is left floating
#endif
  uint32_t h = fifoHead;
  if (h - fifoTail >= FIFO_LEN) { fifoOverruns++; return; }
  volatile uint16_t* f = fifo[h % FIFO_LEN];
  for (int s = 0; s < NUM_STRINGS; s++) f[s] = analogRead(STRING_PINS[s]);
#if USE_HUM_REF
  f[NUM_STRINGS] = analogRead(PIN_HUM_REF);
#endif
  fifoHead = h + 1;
}

// ---------------------------------------------------------------------
//  Tracker
// ---------------------------------------------------------------------
TrackerConfig cfg;
BassTracker   tracker;
float dcOffset[NUM_CH];
float humRef = 0;          // latest hum-coil sample (DC removed, normalised)
float chanGain[NUM_STRINGS];   // software gain in use: GAIN_x (MANUAL) or volume match (AUTO)

// Push gains, thresholds, note-off levels, velocity scale and the crosstalk
// matrix into the tracker, from Config.h (MANUAL) or from c / x (AUTO).
void applyStringSettings() {
  const bool aut = settings.autoMode;
  for (int s = 0; s < NUM_STRINGS; s++) {
    tracker.string(s).setLostTimeout((int)(man.holdMs[s] * kSampleRate / 1000.0f));
    if (aut) {
      // AUTO: everything measured by 'c' (threshold, note-off) and 'x'
      // (volume match, velocity scale).
      chanGain[s] = settings.level[s];
      tracker.string(s).setThreshold(settings.noiseThr[s] * settings.level[s]);
      tracker.string(s).setOffRatio(settings.offRatio[s]);
      tracker.string(s).setVelocityFloor(settings.velFloor);
    } else {
      // MANUAL: straight from Config.h.
      chanGain[s] = man.gain[s];
      tracker.string(s).setThreshold(man.thresh[s]);
      tracker.string(s).setOffRatio(man.sustain[s]);
      tracker.string(s).setVelocityFloor(man.velFloor);
    }
  }
  cfg.velRangeDb = aut ? settings.velRangeDb : 36.0f;
  // Leakage is stored in raw units: convert it for the gains in use.
  for (int s = 0; s < NUM_STRINGS; s++)
    for (int o = 0; o < NUM_STRINGS; o++)
      // (a GAIN of 0 would give 0/0 = NaN here and silence every string)
      tracker.xt_[s][o] = (s == o || chanGain[o] <= 0.0f) ? 0.0f : settings.xt[s][o] * chanGain[s] / chanGain[o];
  // Once leakage has been measured and subtracted, a real second string can
  // be much softer than the first and still count as a note.
  tracker.xtalkLevel = settings.stringsCalibrated ? XTALK_GATE_CALIBRATED : XTALK_GATE_UNCALIBRATED;
}

// ---------------------------------------------------------------------
//  MIDI output (USB + DIN)
// ---------------------------------------------------------------------
void dinSend(uint8_t a, uint8_t b, uint8_t c) { Serial1.write(a); Serial1.write(b); Serial1.write(c); }

void midiNoteOn(uint8_t note, uint8_t vel, uint8_t ch) {
  usbMIDI.sendNoteOn(note, vel, ch);
  dinSend(0x90 | (ch - 1), note, vel);
}
void midiNoteOff(uint8_t note, uint8_t ch) {
  usbMIDI.sendNoteOff(note, 0, ch);
  dinSend(0x80 | (ch - 1), note, 0);
}
void midiCC(uint8_t cc, uint8_t val, uint8_t ch) {
  usbMIDI.sendControlChange(cc, val, ch);
  dinSend(0xB0 | (ch - 1), cc, val);
}
void midiAllNotesOff() { midiCC(123, 0, MIDI_CHANNEL); }

// printf to the Serial Monitor.
void logf(const char* fmt, ...) {
  char tmp[300];
  va_list ap; va_start(ap, fmt); vsnprintf(tmp, sizeof(tmp), fmt, ap); va_end(ap);
  Serial.print(tmp);
}

// ---------------------------------------------------------------------
//  Note routing (POLY / MONO, both on MIDI_CHANNEL)
// ---------------------------------------------------------------------
int8_t  stringNote[NUM_STRINGS];      // MIDI note currently sent per string (-1 none)
uint8_t noteRefCount[128];            // poly mode: same note on two strings
uint32_t stringStartTime[NUM_STRINGS];
int8_t  monoNote = -1;  int8_t monoString = -1;

int transposed(int n) { return clampv(n + 12 * settings.octave, 0, 127); }

void releaseAll() {
  midiAllNotesOff();
  for (int s = 0; s < NUM_STRINGS; s++) stringNote[s] = -1;
  memset(noteRefCount, 0, sizeof(noteRefCount));
  monoNote = -1; monoString = -1;
}

bool debugLevels = false, debugNotes = false;

// Note names for the Serial Monitor, written with flats (Eb, not D#).
static const char* const NOTE_NAMES[12] = {"C","Db","D","Eb","E","F","Gb","G","Ab","A","Bb","B"};

// Legato note change (hammer-on / pull-off / slide): send the new Note On
// BEFORE the old Note Off, so legato synths glide instead of retriggering.
bool handleLegato(const Event& e) {
  const int s = e.string;
  const uint8_t ch = MIDI_CHANNEL;
  if (stringNote[s] < 0) return false;
  uint8_t old = stringNote[s], n = transposed(e.note);
  if (debugNotes) Serial.printf("string %s  LEGATO -> %s%d (%d)  %+d cents\n", STRING_NAMES[s],
                                NOTE_NAMES[e.note % 12], e.note / 12 - 1, e.note,
                                (int)lroundf(100.0f * (tracker.string(s).lastPitch() - e.note)));
  if (settings.mode == MODE_POLY) {
    if (noteRefCount[n]++ == 0) midiNoteOn(n, e.velocity, ch);
    if (noteRefCount[old] > 0 && --noteRefCount[old] == 0) midiNoteOff(old, ch);
    stringNote[s] = n;
    return true;
  }
  // MONO
  stringNote[s] = n;
  if (s != monoString) return true;           // another string has the voice
  if (n != monoNote) { midiNoteOn(n, e.velocity, ch); midiNoteOff(monoNote, ch); }
  monoNote = n;
  return true;
}

void handleEvent(const Event& e) {
  const int s = e.string;
  const uint8_t ch = MIDI_CHANNEL;
  if (debugNotes) {
    if (e.type == Event::NOTE_ON) {
      Serial.printf("string %s  ON  %s%d (%d) vel %d  %+d cents\n", STRING_NAMES[s], NOTE_NAMES[e.note % 12],
                    e.note / 12 - 1, e.note, e.velocity,
                    (int)lroundf(100.0f * (tracker.string(s).lastPitch() - e.note)));
      // Another string was already sounding: show why this wasn't taken as leakage.
      const BassTracker::Diag& g = tracker.diag[s];
      if (e.fresh && g.other >= 0)
        Serial.printf("    (string %s sounding %s%d: this one %.2fx as loud, repeats at its pitch %.2f, at own pitch %.2f)\n",
                      STRING_NAMES[g.other], NOTE_NAMES[g.otherNote % 12], g.otherNote / 12 - 1,
                      g.ratio, g.rOther, g.rMine);
    }
    else if (e.type == Event::NOTE_OFF)
      Serial.printf("string %s  OFF %s%d (%d)\n", STRING_NAMES[s], NOTE_NAMES[e.note % 12], e.note / 12 - 1, e.note);
  }
  if (settings.mode == MODE_POLY) {
    if (e.type == Event::NOTE_ON || e.type == Event::NOTE_OFF) {
      if (stringNote[s] >= 0) {                  // end what this string played
        uint8_t old = stringNote[s];
        if (noteRefCount[old] > 0 && --noteRefCount[old] == 0) midiNoteOff(old, ch);
        stringNote[s] = -1;
      }
    }
    if (e.type == Event::NOTE_ON) {
      uint8_t n = transposed(e.note);
      if (noteRefCount[n]++ == 0) midiNoteOn(n, e.velocity, ch);
      stringNote[s] = n;
    }
    return;
  }
  // MONO: last-note priority, falls back to a string that is still ringing
  if (e.type == Event::NOTE_ON) {
    uint8_t n = transposed(e.note);
    stringNote[s] = n; stringStartTime[s] = millis();
    if (monoNote >= 0 && monoNote != n) midiNoteOff(monoNote, ch);
    if (monoNote != n) midiNoteOn(n, e.velocity, ch);
    monoNote = n; monoString = s;
  } else if (e.type == Event::NOTE_OFF) {
    stringNote[s] = -1;
    if (s == monoString) {
      int best = -1; uint32_t bt = 0;
      for (int o = 0; o < NUM_STRINGS; o++)
        if (stringNote[o] >= 0 && stringStartTime[o] >= bt) { best = o; bt = stringStartTime[o]; }
      midiNoteOff(monoNote, ch);
      if (best >= 0) { monoNote = stringNote[best]; monoString = best; midiNoteOn(monoNote, 80, ch); }
      else { monoNote = -1; monoString = -1; }
    }
  }
}

// ---------------------------------------------------------------------
//  LED feedback
// ---------------------------------------------------------------------
int blinkCount = 0; uint32_t blinkNext = 0; bool blinkState = false;
void blink(int n) { blinkCount = n * 2; blinkNext = millis(); }
void updateLed(bool anyNote) {
  uint32_t now = millis();
  if (blinkCount > 0) {
    if ((int32_t)(now - blinkNext) >= 0) {
      blinkState = !blinkState; blinkCount--; blinkNext = now + 150;
    }
    digitalWrite(PIN_LED, blinkState);
    digitalWrite(LED_BUILTIN, blinkState);   // on-board LED mirrors the blinks
  } else {
    digitalWrite(PIN_LED, anyNote);
    digitalWrite(LED_BUILTIN, anyNote);
  }
}
void ledSolid(bool on) { digitalWrite(PIN_LED, on); digitalWrite(LED_BUILTIN, on); }

// ---------------------------------------------------------------------
//  Audio monitor: hear one string's signal on the Mac
// ---------------------------------------------------------------------
//  Needs Tools -> USB Type -> "Serial + MIDI + Audio". The Teensy then shows
//  up as a sound input on the Mac. Type 'a' to pick a string (off -> E -> A
//  -> D -> G -> off). You hear exactly what the tracker gets for that string:
//  after DC removal and after its GAIN, before pitch detection.
//  With any other USB Type the firmware still works; 'a' just says so.
#if defined(__has_include)
#if __has_include(<usb_desc.h>)
#include <usb_desc.h>
#endif
#endif

int8_t monitorString = -1;            // -1 = off
static const int MON_RING = 2048;     // ~400 ms at 5 kHz
volatile float monRing[MON_RING];
volatile uint32_t monWrite = 0;

#if defined(AUDIO_INTERFACE)
#include <Audio.h>
// Resamples the 5 kHz string signal up to the USB audio rate.
class AudioMonitorSource : public AudioStream {
 public:
  AudioMonitorSource() : AudioStream(0, NULL) {}
  virtual void update(void) {
    audio_block_t* b = allocate();
    if (!b) return;
    const double step = (double)kSampleRate / AUDIO_SAMPLE_RATE_EXACT;   // ~0.113
    const uint32_t w = monWrite;
    // Stay ~60 ms behind the newest sample; re-centre if the clocks drift.
    double lag = (double)w - readPos;
    if (monitorString < 0 || lag < 40.0 || lag > 700.0) readPos = (double)w - 300.0;
    for (int i = 0; i < AUDIO_BLOCK_SAMPLES; i++) {
      float v = 0.0f;
      if (monitorString >= 0 && readPos >= 1.0) {
        uint32_t i0 = (uint32_t)readPos;
        float fr = (float)(readPos - (double)i0);
        float a = monRing[i0 % MON_RING], c = monRing[(i0 + 1) % MON_RING];
        v = a + (c - a) * fr;
      }
      readPos += step;
      lp += (v - lp) * 0.25f;                     // soften resampling buzz (~2 kHz)
      float s = lp * AUDIO_MONITOR_GAIN * 32767.0f;
      b->data[i] = (int16_t)clampv(s, -32767.0f, 32767.0f);
    }
    transmit(b, 0);
    release(b);
  }
  // On Teensy 4 the USB audio output never runs the audio library by itself
  // (it waits for another audio object, e.g. an I2S codec, to do it). We
  // have none, so the firmware provides the clock: one update per
  // 128-sample block, i.e. ~345 times a second.
  void startClock() { update_setup(); clockOn = true; }
  void kick() { if (clockOn) update_all(); }
 private:
  double readPos = 0;
  float lp = 0;
  volatile bool clockOn = false;
};
AudioMonitorSource monitorSource;
AudioOutputUSB     monitorUsbOut;
AudioConnection    monitorPatchL(monitorSource, 0, monitorUsbOut, 0);
AudioConnection    monitorPatchR(monitorSource, 0, monitorUsbOut, 1);
static const bool kAudioMonitorAvailable = true;

// Called from sampleISR at 5 kHz: fires an audio update every 128 output samples.
void audioMonitorTick() {
  static float phase = 0.0f;
  phase += (AUDIO_SAMPLE_RATE_EXACT / AUDIO_BLOCK_SAMPLES) / kSampleRate;   // ~0.069
  if (phase >= 1.0f) { phase -= 1.0f; monitorSource.kick(); }
}
#else
static const bool kAudioMonitorAvailable = false;
void audioMonitorTick() {}
#endif

inline void monitorPush(const float* x) {
  if (monitorString < 0) return;
  monRing[monWrite % MON_RING] = x[monitorString];
  monWrite = monWrite + 1;
}

void monitorNext() {
  if (!kAudioMonitorAvailable) {
    logf("Audio monitor needs Tools -> USB Type -> \"Serial + MIDI + Audio\". Change it and upload again.\n");
    return;
  }
  monitorString = monitorString + 1 >= NUM_STRINGS ? -1 : monitorString + 1;
  if (monitorString < 0) logf("Audio monitor: OFF\n");
  else logf("Audio monitor: string %s (Teensy audio input on the Mac)\n", STRING_NAMES[monitorString]);
}

// ---------------------------------------------------------------------
//  Frame acquisition
// ---------------------------------------------------------------------
// Pops one frame, removes DC, applies per-string gain. False if FIFO empty.
bool skipHumCancel = false;
float rawPeak[NUM_STRINGS + 1];   // raw ADC swing BEFORE GAIN_x (1.0 = full scale), for the 'l' meter
bool popFrame(float* x) {
  if (fifoTail == fifoHead) return false;
  volatile uint16_t* f = fifo[fifoTail % FIFO_LEN];
  for (int c = 0; c < NUM_CH; c++) {
    float raw = (float)f[c];
    dcOffset[c] += (raw - dcOffset[c]) * 0.0005f;          // ~0.3 s time constant
    // NO-GAIN build: software boost replaces the removed x101 hardware gain.
    float v = (raw - dcOffset[c]) * (INPUT_BOOST / 2048.0f);
    if (c < NUM_STRINGS) {
      // distance to the nearer ADC rail, so lopsided clipping is caught too
      float r = max(raw, 4095.0f - raw) / 2048.0f - 1.0f;
      if (r > rawPeak[c]) rawPeak[c] = r;
    }
    if (c < NUM_STRINGS) x[c] = v * chanGain[c];
    else humRef = v;
  }
#if USE_HUM_REF
  // The hum coil hears the same mains field as the string coils but no
  // string, so a learned amount of it is subtracted.
  if (!skipHumCancel)
    for (int s = 0; s < NUM_STRINGS; s++) x[s] -= settings.humK[s] * humRef * chanGain[s];
#endif
  fifoTail++;
  return true;
}

// ---------------------------------------------------------------------
//  Calibration routines (blocking, LED shows progress)
// ---------------------------------------------------------------------
void calibrateNoise() {
  releaseAll();
  const Settings previousSettings = settings;
  ledSolid(true);
  // A huge sensitivity factor so nothing triggers; just record envelopes.
  const float savedK = cfg.onThreshold;
  cfg.onThreshold = 1.0e4f;
  float x[NUM_STRINGS]; Event ev[16];
  float maxEnv[NUM_STRINGS] = {0};
  uint32_t t0;
#if USE_HUM_REF
  // Phase 1 (1.5 s): least-squares fit of each string coil against the hum coil.
  skipHumCancel = true;
  double accXR[NUM_STRINGS] = {0}, accRR = 0;
  t0 = millis();
  while (millis() - t0 < 1500) {
    while (popFrame(x)) {
      if (millis() - t0 < 300) continue;               // let DC trackers settle
      accRR += (double)humRef * humRef;
      for (int s = 0; s < NUM_STRINGS; s++) accXR[s] += (double)(x[s] / chanGain[s]) * humRef;
    }
  }
  for (int s = 0; s < NUM_STRINGS; s++)
    settings.humK[s] = accRR > 1e-9 ? clampv((float)(accXR[s] / accRR), -3.0f, 3.0f) : 0.0f;
  skipHumCancel = false;
  logf("Hum cancel factors:");
  for (int s = 0; s < NUM_STRINGS; s++) logf(" %.3f", settings.humK[s]);
  logf("\n");
#endif
  // Phase 2 (2.5 s): measure the noise left on EACH string.
  t0 = millis();
  while (millis() - t0 < 2500) {
    while (popFrame(x)) {
      tracker.processFrame(x, ev, 16);
      if (millis() - t0 > 500)                         // let filters settle
        for (int s = 0; s < NUM_STRINGS; s++) maxEnv[s] = max(maxEnv[s], tracker.string(s).envelope());
    }
  }
  cfg.onThreshold = savedK;
  ledSolid(false);

  // AUTO values (always measured and saved, used when AUTO mode is on):
  //   trigger level = NOISE_MARGIN x noise
  //   note-off level = AUTO_OFF_NOISE_X x noise (as long as notes can ring
  //   without hanging on the noise / mains hum)
  bool ok = true;
  float rawNoise[NUM_STRINGS], th[NUM_STRINGS];
  for (int s = 0; s < NUM_STRINGS; s++) {
    rawNoise[s] = maxEnv[s] / chanGain[s];             // remove the software gain in use
    th[s] = max(MIN_ON_THRESHOLD, NOISE_MARGIN * rawNoise[s]);
    if (!finiteInRange(th[s], MIN_ON_THRESHOLD, 1.0f)) ok = false;
  }
  if (!ok) {
    settings = previousSettings;
    applyStringSettings();
    blink(5);
    logf("Noise calibration rejected: a string is far too noisy. Check hum, grounding and pickup wiring, then retry.\n");
    return;
  }
  for (int s = 0; s < NUM_STRINGS; s++) {
    settings.noiseThr[s] = th[s];
    settings.offRatio[s] = clampv(AUTO_OFF_NOISE_X * rawNoise[s] / th[s], AUTO_OFF_MIN, AUTO_OFF_MAX);
  }
  settings.noiseCalibrated = 1;
  saveSettings();
  applyStringSettings();
  blink(3);

  if (!settings.autoMode) {
    // MANUAL: your Config.h numbers are still in charge; report to help pick them.
    logf("MANUAL mode: your MANUAL settings are unchanged. Measured noise (after your GAIN):\n");
    for (int s = 0; s < NUM_STRINGS; s++)
      logf("  string %s: noise %.5f   your trigger (%s) %.4f   suggested %.4f%s\n",
                    STRING_NAMES[s], maxEnv[s], STRING_NAMES[s], man.thresh[s],
                    max(MIN_ON_THRESHOLD, NOISE_MARGIN * maxEnv[s]),
                    man.thresh[s] < 2.0f * maxEnv[s] ? "   <- too low, expect false notes" : "");
    logf("AUTO-mode values were measured and saved too (type t to switch to AUTO).\n");
    return;
  }
  logf("AUTO: noise calibration saved.\n");
  for (int s = 0; s < NUM_STRINGS; s++)
    logf("  string %s: noise %.5f -> trigger %.5f, note off below %.5f (%.0f%% of trigger)\n",
                  STRING_NAMES[s], maxEnv[s], tracker.string(s).threshold(),
                  tracker.string(s).threshold() * settings.offRatio[s], 100.0f * settings.offRatio[s]);
  if (!settings.stringsCalibrated) logf("Now run x (string calibration).\n");
}

// Pluck each open string alone. Learns (1) how loud each string is, so the
// quiet ones get turned up, and (2) how much each string leaks into the
// others, so that leakage is subtracted.
void calibrateStrings() {
  releaseAll();
  const Settings previousSettings = settings;
  float x[NUM_STRINGS]; Event ev[16];
  float rms[NUM_STRINGS] = {0};
  float peak[NUM_STRINGS] = {0};       // loudest envelope of each pluck (for the velocity scale)
  bool allStringsLearned = true;

  // Learn everything without the old level gains / crosstalk matrix.
  for (int s = 0; s < NUM_STRINGS; s++) {
    settings.level[s] = 1.0f;
    for (int o = 0; o < NUM_STRINGS; o++) settings.xt[s][o] = 0.0f;
  }
  settings.stringsCalibrated = 0;
  applyStringSettings();

  for (int src = 0; src < NUM_STRINGS; src++) {
    blink(src + 1);
    uint32_t tb = millis();
    while (millis() - tb < (uint32_t)(400 + 300 * (src + 1))) { popFrame(x); updateLed(false); }
    ledSolid(true);
    logf("Mute the other strings, then pluck the open %s string (a normal medium pluck, let it ring)...\n",
                  STRING_NAMES[src]);
    bool started = false; uint32_t t0 = millis();
    double acc = 0; uint32_t cnt = 0;
    // Pluck detection that doesn't depend on gain resistors or GAIN_x:
    //  - the string must rise well above its own noise (from 'c' if it has
    //    been run, otherwise the trigger level in use), and
    //  - it must JUMP up compared with its own level a moment ago, much more
    //    than any other string does. A string that is simply still ringing
    //    (or ringing in sympathy) no longer blocks a quieter coil.
    float base[NUM_STRINGS], floorLvl[NUM_STRINGS];
    for (int s = 0; s < NUM_STRINGS; s++) {
      floorLvl[s] = settings.noiseCalibrated ? 0.25f * settings.noiseThr[s] * chanGain[s]   // ~ measured noise
                                             : 0.25f * tracker.string(s).threshold();
      floorLvl[s] = max(floorLvl[s], 1e-6f);
      base[s] = max(tracker.string(s).envelope(), floorLvl[s]);
    }
    const float trig = XCAL_PLUCK_NOISE_X * floorLvl[src];   // must be this many x the noise (Config.h)
    while (millis() - t0 < 15000) {
      if (!popFrame(x)) continue;
      tracker.processFrame(x, ev, 16);
      if (!started) {
        float rise[NUM_STRINGS], env[NUM_STRINGS];
        for (int s = 0; s < NUM_STRINGS; s++) {
          env[s] = tracker.string(s).envelope();
          rise[s] = env[s] / base[s];
        }
        float strongestOther = 0.0f, biggestOtherRise = 0.0f;
        for (int o = 0; o < NUM_STRINGS; o++)
          if (o != src) { strongestOther = max(strongestOther, env[o]); biggestOtherRise = max(biggestOtherRise, rise[o]); }
        const bool loudEnough = env[src] > trig;
        const bool jumped     = rise[src] > 4.0f && rise[src] > 2.0f * biggestOtherRise;
        const bool loudest    = env[src] > 1.2f * strongestOther;    // the old rule still works too
        if (loudEnough && (jumped || loudest)) {
          started = true; t0 = millis(); tracker.learnBegin(src);
          peak[src] = env[src];
        }
        // slow-moving "level a moment ago" (~0.3 s), never below the noise
        for (int s = 0; s < NUM_STRINGS; s++)
          base[s] = max(floorLvl[s], base[s] + (env[s] - base[s]) * 0.0007f);
      } else {
        tracker.learnSample(x);
        acc += (double)x[src] * x[src]; cnt++;
        peak[src] = max(peak[src], tracker.string(src).envelope());
        if (millis() - t0 > 1000) break;
      }
    }
    ledSolid(false);
    if (!started || cnt == 0) {
      allStringsLearned = false;
      logf("String calibration failed: no pluck detected on the %s string "
                    "(it must be clearly louder than any string still ringing: mute them first).\n", STRING_NAMES[src]);
      break;
    }
    tracker.learnEnd();
    rms[src] = sqrtf((float)(acc / cnt));
    // Let the string die down / be muted before the next one.
    uint32_t tw = millis(); while (millis() - tw < 600) popFrame(x);
  }

  if (!allStringsLearned) {
    settings = previousSettings;
    applyStringSettings();
    logf("Calibration not saved (old settings kept). Pluck harder, or check that string's level with 'l'.\n");
    blink(5);
    return;
  }

  // Work in RAW units (remove the software gain that was in use while learning),
  // so the results are valid in both AUTO and MANUAL mode.
  float rawRms[NUM_STRINGS], rawPeak[NUM_STRINGS], loudestRaw = 0, loudestShown = 0;
  for (int s = 0; s < NUM_STRINGS; s++) {
    rawRms[s] = rms[s] / chanGain[s];
    rawPeak[s] = peak[s] / chanGain[s];
    loudestRaw = max(loudestRaw, rawRms[s]);
    loudestShown = max(loudestShown, rms[s]);
  }
  // 1) Volume match: turn every string up to the loudest one (max 4x).
  for (int s = 0; s < NUM_STRINGS; s++)
    settings.level[s] = rawRms[s] > 1e-7f ? clampv(loudestRaw / rawRms[s], 1.0f, MAX_LEVEL_GAIN) : MAX_LEVEL_GAIN;
  // 2) Leakage between coils, in raw units: x_s = k * x_o  ->  k = learned * g_o / g_s.
  for (int s = 0; s < NUM_STRINGS; s++)
    for (int o = 0; o < NUM_STRINGS; o++)
      settings.xt[s][o] = (s == o) ? 0.0f
                        : clampv(tracker.xt_[s][o] * chanGain[o] / chanGain[s], -2.5f, 2.5f);
  // 3) Velocity scale (after volume match): the trigger level gives a soft
  //    velocity and your medium pluck gives about AUTO_VEL_MEDIUM.
  float thrSum = 0, peakSum = 0;
  for (int s = 0; s < NUM_STRINGS; s++) {
    thrSum  += settings.noiseThr[s] * settings.level[s];
    peakSum += rawPeak[s] * settings.level[s];
  }
  const float autoThr = thrSum / NUM_STRINGS, autoPeak = peakSum / NUM_STRINGS;
  settings.velFloor = clampv(autoThr, 0.0f, 1.0f);
  const float spanDb = 20.0f * log10f(max(autoPeak / max(autoThr, 1e-6f), 1.01f));
  settings.velRangeDb = clampv(spanDb * 126.0f / (AUTO_VEL_MEDIUM - 1.0f), AUTO_VEL_RANGE_MIN, AUTO_VEL_RANGE_MAX);

  settings.stringsCalibrated = 1;
  saveSettings();
  applyStringSettings();

  if (settings.autoMode) {
    logf("AUTO: string volumes (1.0 = loudest):\n");
    for (int s = 0; s < NUM_STRINGS; s++)
      logf("  string %s: %.2f  -> turned up x%.2f%s\n", STRING_NAMES[s], rawRms[s] / loudestRaw, settings.level[s],
                    settings.level[s] >= MAX_LEVEL_GAIN - 0.01f ? "  (MAX: this coil is very weak, see guide)" : "");
    logf("AUTO: velocity scale set: a pluck like these gives about velocity %.0f "
                  "(range %.0f dB from the trigger level to 127)\n", AUTO_VEL_MEDIUM, settings.velRangeDb);
    if (!settings.noiseCalibrated) logf("Tip: run c (noise calibration) too, then x again.\n");
  } else {
    logf("MANUAL: string loudness with your GAIN_x values (1.0 = loudest). Aim for all about 0.7-1.0:\n");
    for (int s = 0; s < NUM_STRINGS; s++)
      logf("  string %s: %.2f%s\n", STRING_NAMES[s], rms[s] / loudestShown,
                    rms[s] / loudestShown < 0.5f ? "   <- quiet: raise its GAIN" : "");
    logf("AUTO-mode volume and velocity values were measured and saved too (type t to switch to AUTO).\n");
  }
  logf("Crosstalk (row = string hearing, column = string plucked):\n ");
  for (int o = 0; o < NUM_STRINGS; o++) logf("%7s", STRING_NAMES[o]);
  logf("\n");
  for (int s = 0; s < NUM_STRINGS; s++)
    for (int o = 0; o < NUM_STRINGS; o++)
      logf("%s%7.3f%s", o == 0 ? (const char*)STRING_NAMES[s] : "", settings.xt[s][o], o == NUM_STRINGS - 1 ? "\n" : "");
  blink(3);
  logf("String calibration complete and saved.\n");
}

// ---------------------------------------------------------------------
//  Buttons
// ---------------------------------------------------------------------
struct Button {
  int pin; bool down = false; uint32_t since = 0; bool longFired = false;
  // returns 1 = short press (on release), 2 = long press (fires at 2 s)
  int poll() {
    bool d = digitalRead(pin) == LOW;
    uint32_t now = millis();
    int r = 0;
    if (d && !down) { down = true; since = now; longFired = false; }
    else if (d && down && !longFired && now - since > 2000) { longFired = true; r = 2; }
    else if (!d && down) { if (!longFired && now - since > 30) r = 1; down = false; }
    return r;
  }
};
Button btnMode{PIN_BTN_MODE}, btnOct{PIN_BTN_OCTAVE};

void printStatus() {
  logf("NO-GAIN build: input boost x%.1f, ADC averaging %d\n", INPUT_BOOST, ADC_AVERAGING);
  logf("mode %d (%s)  octave %+d  sens x%.2f  strings calibrated: %s\n", settings.mode,
                settings.mode == MODE_POLY ? "POLY" : "MONO", settings.octave, cfg.onThreshold,
                settings.stringsCalibrated ? "yes" : "NO (run x)");
  if (settings.autoMode)
    logf("  settings: AUTO (from c and x)   noise calibrated: %s   velocity range %.0f dB\n",
                  settings.noiseCalibrated ? "yes" : "NO (run c)", settings.velRangeDb);
  else
    logf("  settings: MANUAL (Config.h)%s   velocity floor %.4f\n",
                  manualUnsaved() ? "  NOT SAVED: type w to save" : "", man.velFloor);
  for (int s = 0; s < NUM_STRINGS; s++) {
    const float off = settings.autoMode ? settings.offRatio[s] : man.sustain[s];
    logf("  string %s: trigger %.4f  note off below %.4f  gain x%.2f  hold %d ms\n", STRING_NAMES[s],
                  tracker.string(s).threshold(), tracker.string(s).threshold() * off, chanGain[s], man.holdMs[s]);
  }
  logf("  (type t to switch AUTO <-> MANUAL)\n");
}

// Switch between AUTO (c / x measure everything) and MANUAL (Config.h numbers).
void toggleAutoManual() {
  releaseAll();
  settings.autoMode = settings.autoMode ? 0 : 1;
  saveSettings();
  applyStringSettings();
  blink(settings.autoMode ? 2 : 1);
  if (settings.autoMode) {
    logf("Settings -> AUTO: trigger level, note-off level, string volumes and velocity come from c and x.\n");
    if (!settings.noiseCalibrated || !settings.stringsCalibrated)
      logf("  Not calibrated yet: mute the strings and type c, then type x.\n");
  } else {
    logf("Settings -> MANUAL: using the MANUAL gain, trigger, sustain and velocity floor from Config.h.\n");
  }
  printStatus();
}

// ---------------------------------------------------------------------
void setup() {
  pinMode(PIN_BTN_MODE, INPUT_PULLUP);
  pinMode(PIN_BTN_OCTAVE, INPUT_PULLUP);
  pinMode(PIN_LED, OUTPUT);
  pinMode(LED_BUILTIN, OUTPUT);
  Serial.begin(115200);
  Serial1.begin(31250);                      // DIN MIDI
  static uint8_t dinTxBuf[512];
  Serial1.addMemoryForWrite(dinTxBuf, sizeof(dinTxBuf));

  analogReadResolution(12);   // pot is therefore 0..4095 as well
  analogReadAveraging(ADC_AVERAGING);   // NO-GAIN build: small signal, so average out ADC noise
#if defined(AUDIO_INTERFACE)
  AudioMemory(8);             // audio monitor buffers ('a' command)
  monitorSource.startClock(); // the firmware drives the audio library (see AudioMonitorSource)
#endif

  loadSettings();
  const bool manualLoaded = loadManual();
  delay(50);
  if (digitalRead(PIN_BTN_MODE) == LOW && digitalRead(PIN_BTN_OCTAVE) == LOW) {
    resetSettings(); saveSettings();
    manualFromConfig(); saveManual();
    for (int i = 0; i < 10; i++) { ledSolid(i & 1); delay(80); }
    while (digitalRead(PIN_BTN_MODE) == LOW || digitalRead(PIN_BTN_OCTAVE) == LOW) {}
  }

  cfg.onThreshold = 1.0f;                    // sensitivity factor (pot / '+' '-')
  tracker.init(OPEN_NOTES, NUM_STRINGS, &cfg);
  applyStringSettings();
  for (int c = 0; c < NUM_CH; c++) dcOffset[c] = 2048;
  for (int s = 0; s < NUM_STRINGS; s++) stringNote[s] = -1;

  sampleTimer.begin(sampleISR, 1000000.0f / kSampleRate);   // 200 us
  delay(400);                                // DC trackers settle
  fifoTail = fifoHead;
  releaseAll();
  blink(settings.mode + 1);
  if (!manualLoaded)
    logf("MANUAL settings: using the Config.h numbers (none saved yet, or Config.h changed).\n");
}


void loop() {
  static uint32_t lastUi = 0;
  float x[NUM_STRINGS];
  Event ev[16];

  // 1) Drain audio and track pitch
  int guard = 64;
  while (guard-- > 0 && popFrame(x)) {
    monitorPush(x);
    int n = tracker.processFrame(x, ev, 16);
    for (int i = 0; i < n; i++) {
      // A NOTE_OFF immediately followed by a legato NOTE_ON on the same
      // string is a hammer-on / pull-off / slide step: send it overlapped.
      if (i + 1 < n && ev[i].type == Event::NOTE_OFF && ev[i + 1].type == Event::NOTE_ON &&
          !ev[i + 1].fresh && ev[i + 1].string == ev[i].string && handleLegato(ev[i + 1])) { i++; continue; }
      handleEvent(ev[i]);
    }
  }

  // 2) UI every 10 ms
  uint32_t now = millis();
  if (now - lastUi >= 10) {
    lastUi = now;
#if USE_SENS_POT
    // Sensitivity pot: 0.4x .. 3x of the calibrated thresholds
    static float potSmooth = 2048;
    potSmooth += ((float)potRaw - potSmooth) * 0.1f;
    float k = powf(3.0f / 0.4f, 1.0f - potSmooth / 4095.0f) * 0.4f;   // right = more sensitive
#else
    float k = man.sens;     // set with + / -
#endif
    cfg.onThreshold = k;

    int bm = btnMode.poll(), bo = btnOct.poll();
    while (Serial.available()) {
      char c = Serial.read();
      if (c == 'm') bm = 1;
      else if (c == 'o') bo = 1;
      else if (c == 'c') { logf("Noise calibration: keep ALL strings muted for 4 s...\n"); bm = 2; }
      else if (c == 'x') { logf("String calibration: pluck each string when asked.\n"); bo = 2; }
      else if (c == 'a') monitorNext();
#if !USE_SENS_POT
      else if (c == '+' || c == '-') {
        man.sens = clampv(c == '+' ? man.sens / 1.25f : man.sens * 1.25f, SENS_MIN, SENS_MAX);
        logf("Sensitivity: threshold x%.2f (%s)  (type w to keep it after a restart)\n", man.sens,
                      man.sens < 0.99f ? "more sensitive" : man.sens > 1.01f ? "less sensitive" : "default");
      }
#endif
      else if (c == 'l') debugLevels = !debugLevels;
      else if (c == 'n') {
        debugNotes = !debugNotes;
        if (debugNotes && !settings.stringsCalibrated)
          logf("Note: strings not calibrated yet. Run 'c' then 'x', or two strings at once will misbehave.\n");
      }
      else if (c == 's') printStatus();
      else if (c == 'w') { saveManual(); logf("Sensitivity saved.\n"); }
      else if (c == 't') { toggleAutoManual(); }
      else if (c == 'h' || c == '?') {
        logf("c noise calibration | x string calibration | m POLY/MONO | o octave | "
                      "+/- sensitivity | l levels | n notes | s status | a audio monitor | t AUTO/MANUAL settings | "
                      "w save sensitivity\n");
      }
    }
    if (bm == 1) {
      settings.mode = settings.mode == MODE_POLY ? MODE_MONO : MODE_POLY;
      logf("Mode -> %s\n", settings.mode == MODE_POLY ? "POLY" : "MONO");
      releaseAll(); saveSettings(); blink(settings.mode + 1);
    }
    if (bo == 1) {
      releaseAll();
      settings.octave = settings.octave >= 2 ? -1 : settings.octave + 1;
      logf("Octave -> %+d\n", settings.octave);
      saveSettings(); blink(settings.octave + 2);   // -1:1 blink, 0:2, +1:3, +2:4
    }
    if (bm == 2) { calibrateNoise(); fifoTail = fifoHead; }
    if (bo == 2) { calibrateStrings(); fifoTail = fifoHead; }

    bool any = false;
    for (int s = 0; s < NUM_STRINGS; s++) if (stringNote[s] >= 0) any = true;
    updateLed(any);

    static uint32_t lastLevels = 0;
    if (debugLevels && now - lastLevels > 100) {
      lastLevels = now;
      for (int s = 0; s < NUM_STRINGS; s++) {
        float e = tracker.string(s).envelope();
        int bars = clampv((int)(e / tracker.string(s).threshold() * 4.0f), 0, 40);
        Serial.printf("%s %6.4f  raw %4.2f%s |", STRING_NAMES[s], e, rawPeak[s],
                      rawPeak[s] > 0.95f ? " CLIP" : "     ");
        rawPeak[s] = 0;
        for (int b = 0; b < bars; b++) Serial.print(b == 4 ? '!' : '#');   // '!' = this string's trigger level
        Serial.print("\n");
      }
      Serial.print("\n");
    }

    // Report only when the count has gone UP since the last report.
    static uint32_t lastOverrunReport = 0, lastOverrunCount = 0;
    uint32_t overruns = fifoOverruns;
    if (overruns != lastOverrunCount && now - lastOverrunReport > 2000) {
      logf("WARNING: %lu new sample overruns (total %lu)\n",
                    (unsigned long)(overruns - lastOverrunCount), (unsigned long)overruns);
      lastOverrunCount = overruns;
      lastOverrunReport = now;
    }
  }

  // Read and ignore incoming USB MIDI, so the computer never blocks
  while (usbMIDI.read()) {}
}
