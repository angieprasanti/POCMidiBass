# BassMIDI: user guide

This guide covers using BassMIDI after assembly. To build it, see [BUILD_GUIDE.md](BUILD_GUIDE.md).

Firmware: `firmware/BassMIDI/BassMIDI.ino`.

---

## Connect and play

1. Plug the box into your computer or phone with USB. It shows up as **Teensy MIDI**. No driver needed.
2. In your music app (GarageBand, Logic, Ableton…), pick Teensy MIDI as the MIDI input and choose an instrument.
3. Play. Notes go out on **MIDI channel 1**, over USB and the 5-pin DIN socket (if fitted) at the same time.

## Calibrate (first time, after a new upload, or in a new room)

1. **Noise calibration (`c`):** mute all strings and keep still for 4 seconds. Each string gets its own trigger level. The Teensy's orange light blinks 3 times when it's saved; 5 blinks means it was too noisy and the old settings were kept.
2. **String calibration (`x`):** pluck each open string with a normal medium pluck when asked, muting the others. This balances the string levels and measures the crosstalk between strings. Chords need this calibration.

Calibration is saved in the Teensy and stays there when you unplug it.

## Change the settings (optional)

Calibration is enough for normal use. Change these only to adjust how the pickup responds.

Mode, octave and sensitivity are changed by typing a letter in the Serial Monitor (see the table below).

The settings for each string are at the top of `firmware/BassMIDI/Config.h`:

| Setting | What it does |
|---|---|
| `GAIN_x` | Software boost for a quiet string |
| `THRESH_x` | Trigger level: how loud a pluck must be to make a note |
| `SUSTAIN_x` | When the note stops. Lower rings longer |
| `HOLD_MS_x` | How long the note survives when the pitch can't be read |
| `VEL_FLOOR` | The level that gives the softest note |

`x` is the string: `B`, `E`, `A`, `D` or `G`. After a change, click **Upload** again in Arduino IDE.

- In **AUTO** (the normal mode), gain, trigger level, sustain and velocity floor come from calibration, and only `HOLD_MS_x` is read from `Config.h`.
- To use your own numbers for all of them, type `t` to switch to **MANUAL**.
- For a starting point, calibrate, stay in AUTO and type `s`. It lists each string's gain, trigger level, note-off level and hold. Copy the gain, trigger and hold as they are. For `SUSTAIN_x`, divide the note-off level by the trigger level.

## Modes

| Mode | What it does | Use it for |
|---|---|---|
| **POLY** | Every string plays its own note, so chords work | Keys, pads, drums, most synths |
| **MONO** | One note at a time, last note wins | Mono synths, leads |

**Octave:** 0 → +12 → +24 → −12 → 0 semitones.

## Serial Monitor commands

In Arduino IDE, *Tools → Serial Monitor*, 115200 baud. Type a letter and press Enter.

| Key | Does |
|---|---|
| `c` | Noise calibration (mute all strings first) |
| `x` | String calibration (pluck each string when asked) |
| `m` | POLY ↔ MONO |
| `o` | Next octave |
| `+` / `-` | More / less sensitive |
| `w` | Save the sensitivity, so it's kept after unplugging |
| `t` | AUTO ↔ MANUAL settings |
| `l` | Level meters on / off |
| `n` | Note printing on / off |
| `s` | Status |
| `a` | Audio monitor: hear one string on the computer (needs *USB Type → Serial + MIDI + Audio*; type again for the next string or off) |
| `h` | Help |

## Troubleshooting

| Problem | Try |
|---|---|
| No notes at all | Check the app's MIDI input is Teensy MIDI. Run `c` then `x` |
| Notes you didn't play | Run `c` again where you're playing, or type `-` |
| Soft notes are missed | Type `+`. If everything is quiet in the `l` meter, raise the pickup a little (keep 1.5 mm under the strings) |
| One string isn't heard in `x` | Pluck it harder, or lower `XCAL_PLUCK_NOISE_X` in `Config.h` and upload again |
| Ghost notes from other strings | Run `x` again, or turn the sensitivity down |
| Notes cut off too soon | Raise that string's `HOLD_MS_x` in `Config.h`, or lower its `SUSTAIN_x` (MANUAL only), and upload again |
| Sensitivity lost after unplugging | Type `w` after changing it |
| Hum in your bass amp while USB is connected | A ground loop between the computer and the amp. Use a USB isolator, or play over DIN with the box on a phone charger or power bank |

For anything else, see the troubleshooting table at the end of your build guide.
