// =====================================================================
//  Config.h  -  everything you might want to change lives here
// =====================================================================
#pragma once

// ---- Preamp ---------------------------------------------------------------
// Each op-amp is a x1 buffer (100 kOhm + 1 nF feedback, no gain resistor), so
// the signal reaching the Teensy is small. The firmware:
//   1. Multiplies every sample by INPUT_BOOST in software (in floating point,
//      after the ADC, so it can't clip). Levels, THRESH, VEL_FLOOR and the
//      'l' meter are all in these boosted units.
//   2. Averages ADC_AVERAGING readings per sample to lower the ADC's own noise.
// The 'l' meter's "raw" column is the real, un-boosted ADC swing: expect small
// numbers there (around 0.01-0.05).
// After uploading, run 'c' then 'x'.
#define NO_GAIN_BUILD   1
#define INPUT_BOOST     24.0f   // raise (try 36 or 48) if everything is quiet in 'l'
#define ADC_AVERAGING   4       // 1, 4, 8, 16 or 32. Higher = less noise, more time in the interrupt

// ---- Strings ----------------------------------------------------------------
// Set up for a 5-string bass in standard tuning (B0 E1 A1 D2 G2).
// 1 = read this string, 0 = ignore it (its coil can stay wired).
// Upload again after changing, then run 'c' and 'x' again. The Serial
// Monitor names strings (B, E, A, D, G), so switching one off doesn't change
// what the others are called.
//
//   string   chip pins (+/-/out)   Teensy pin
//   B (B0)   U1 12/13/14           18 (A4)
//   E (E1)   U1 3/2/1              14 (A0)
//   A (A1)   U1 5/6/7              15 (A1)
//   D (D2)   U1 10/9/8             16 (A2)
//   G (G2)   U2 3/2/1              17 (A3)
#define READ_B 1
#define READ_E 1
#define READ_A 1
#define READ_D 1
#define READ_G 1

#define NUM_STRINGS (READ_B + READ_E + READ_A + READ_D + READ_G)

// MIDI note numbers of the open strings. Change these for other tunings.
static const int OPEN_NOTES[NUM_STRINGS] = {
#if READ_B
  23,
#endif
#if READ_E
  28,
#endif
#if READ_A
  33,
#endif
#if READ_D
  38,
#endif
#if READ_G
  43,
#endif
};
static const int STRING_PINS[NUM_STRINGS] = {
#if READ_B
  A4,
#endif
#if READ_E
  A0,
#endif
#if READ_A
  A1,
#endif
#if READ_D
  A2,
#endif
#if READ_G
  A3,
#endif
};
static const char* const STRING_NAMES[NUM_STRINGS] = {
#if READ_B
  "B",
#endif
#if READ_E
  "E",
#endif
#if READ_A
  "A",
#endif
#if READ_D
  "D",
#endif
#if READ_G
  "G",
#endif
};

// The pickup has no hum-reference coil. Leave this at 0.
#define USE_HUM_REF 0
#define PIN_HUM_REF A5       // pin 19 (unused)

// ---- AUTO / MANUAL string settings ----------------------------------------
// Type 't' in the Serial Monitor to switch any time (saved, no upload needed).
//   AUTO:   'c' (strings muted) sets each string's trigger level and note-off
//           level from its noise; 'x' (pluck each string) sets the string
//           volume match, the velocity scale and the crosstalk.
//   MANUAL: the GAIN_x, THRESH_x, SUSTAIN_x and VEL_FLOOR numbers below.
//           Upload again after changing them.
//   HOLD_MS_x is used in both modes.
// 'c' and 'x' always measure and save the AUTO values, even in MANUAL mode.
// Starting mode after a reset: 1 = MANUAL, 0 = AUTO.
#define MANUAL_SETTINGS 0

// GAIN: software boost for that string. 1.0 = none, 3.0 = 3x. Boost a quiet
//   string so it looks as big as the others (matters most for chords).
//   Never use 0: to switch a string off, use READ_x 0.
// THRESH: trigger level. A pluck must go above it to make a note.
//   Lower = more sensitive. Too low = notes you didn't play.
//   Must be smaller than GAIN. Easiest: run 'c' and copy the "suggested"
//   THRESH it prints for each string.
#define GAIN_B    1.0f
#define THRESH_B  0.05f
#define GAIN_E    1.0f
#define THRESH_E  0.05f
#define GAIN_A    1.0f
#define THRESH_A  0.05f
#define GAIN_D    1.0f
#define THRESH_D  0.05f
#define GAIN_G    1.0f
#define THRESH_G  0.05f

// VELOCITY: one shared scale for every string, so the same loudness gives the
// same velocity on every string.
// VEL_FLOOR = level (as in the 'l' meter) that gives velocity 1.
//   Everything too loud / always 127: raise it.
//   Everything too soft: lower it.
//   0 = scale each string by its own THRESH instead.
#define VEL_FLOOR 0.10f

// HOW LONG NOTES LAST (note off). Two things end a note:
// SUSTAIN: the note stops when the level falls below THRESH x this.
//   Lower = rings longer (try 0.2-0.3). Too low = notes hang on after muting.
// HOLD_MS: the note stops if the pitch can't be read for this long (ms).
//   Higher = rides through fret buzz and slides (try 120-250).
//   Too high = slow to stop after muting.
#define SUSTAIN_B  0.2f
#define HOLD_MS_B  250
#define SUSTAIN_E  0.2f
#define HOLD_MS_E  250
#define SUSTAIN_A  0.2f
#define HOLD_MS_A  150
#define SUSTAIN_D  0.2f
#define HOLD_MS_D  150
#define SUSTAIN_G  0.5f
#define HOLD_MS_G  60

static const float STRING_SUSTAIN[NUM_STRINGS] = {
#if READ_B
  SUSTAIN_B,
#endif
#if READ_E
  SUSTAIN_E,
#endif
#if READ_A
  SUSTAIN_A,
#endif
#if READ_D
  SUSTAIN_D,
#endif
#if READ_G
  SUSTAIN_G,
#endif
};
static const int STRING_HOLD_MS[NUM_STRINGS] = {
#if READ_B
  HOLD_MS_B,
#endif
#if READ_E
  HOLD_MS_E,
#endif
#if READ_A
  HOLD_MS_A,
#endif
#if READ_D
  HOLD_MS_D,
#endif
#if READ_G
  HOLD_MS_G,
#endif
};
static const float STRING_GAIN[NUM_STRINGS] = {
#if READ_B
  GAIN_B,
#endif
#if READ_E
  GAIN_E,
#endif
#if READ_A
  GAIN_A,
#endif
#if READ_D
  GAIN_D,
#endif
#if READ_G
  GAIN_G,
#endif
};
static const float MANUAL_THRESHOLD[NUM_STRINGS] = {
#if READ_B
  THRESH_B,
#endif
#if READ_E
  THRESH_E,
#endif
#if READ_A
  THRESH_A,
#endif
#if READ_D
  THRESH_D,
#endif
#if READ_G
  THRESH_G,
#endif
};

// ---- Optional panel controls ------------------------------------------------
// The build guides don't fit these: everything is controlled from the
// computer. If you add a SENS pot on pin 20, set USE_SENS_POT to 1 (then
// '+' / '-' stop working). Buttons go from the pin to GND.
#define PIN_POT_SENS   A6    // 10k pot wiper (pin 20)
#define USE_SENS_POT   0
#define PIN_BTN_MODE   2     // momentary to GND
#define PIN_BTN_OCTAVE 3     // momentary to GND
#define PIN_LED        4     // status LED (+ 330R to GND)

// ---- MIDI ---------------------------------------------------------------
// Every note goes out over USB and over 5-pin DIN (Serial1 TX, pin 1) at the
// same time. DIN wiring: pin 1 -> 10 Ohm -> DIN 5, 3V3 -> 33 Ohm -> DIN 4,
// GND -> DIN 2. Never connect pin 1 straight to the socket.
// All notes on one channel, no pitch bend.
#define MIDI_CHANNEL          1

// ---- Audio monitor ('a' in the Serial Monitor) ---------------------------
// Needs Tools -> USB Type -> "Serial + MIDI + Audio". Volume of what you hear
// on the computer. Raise it if it's too quiet, lower it if it crackles.
#define AUDIO_MONITOR_GAIN    0.5f

// ---- Sensitivity --------------------------------------------------------
#define DEFAULT_ON_THRESHOLD  0.05f   // per string, until you run 'c' (boosted units)
#define MIN_ON_THRESHOLD      0.004f
#define NOISE_MARGIN          4.0f    // trigger level = this x the string's measured noise

// Playing two strings at once: a new pluck is ignored as leakage if it is
// smaller than this fraction of a louder string that's already ringing.
#define XTALK_GATE_UNCALIBRATED  0.30f  // before 'x' has been run
#define XTALK_GATE_CALIBRATED    0.20f  // after 'x' (leakage is subtracted). If real
                                        // chord notes get dropped, lower it

// ---- String calibration ('x') -------------------------------------------
// How far above its own noise a string must rise before 'x' counts it as
// plucked. Lower it if a weak coil isn't heard with a normal pluck.
// 0 = off: only the "sudden jump" rule is used (the string must still jump
// to about 4x its noise and rise more than the other strings).
#define XCAL_PLUCK_NOISE_X  4.0f
