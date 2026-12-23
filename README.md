# POCMidiBass

A MIDI pickup for 5-string bass. A 3D-printed bar with one hand-wound coil per string sits under the strings. A Teensy 4.0 detects the note played on each string and sends it as MIDI over USB and, optionally, a 5-pin DIN socket.

- No modification to the bass. The pickup sits on two feet attached with double-sided tape.
- Each string is tracked separately, so chords are supported.
- Class-compliant USB MIDI. No drivers needed on Mac or Windows.

![Exploded view of the pickup](3d/enclosed_pickup_exploded.png)

**Tested configuration:** the build in this guide, without hardware gain and without the MIDI DIN buffer.

## Required and optional

- **Required:** the pickup, the preamp, a Teensy 4.0 and a USB connection.
- **Optional:** the control box, the 5-pin MIDI DIN output, the MIDI buffer and transistor, and the copper shielding in the box.
- **Not needed:** hardware gain. The firmware applies it.

The [full table](BUILD_GUIDE.md#required-and-optional) is in the build guide.

## Getting started

1. Read [BUILD_GUIDE.md](BUILD_GUIDE.md). It has the shopping list, every step with checks, and troubleshooting.
2. Once it's built, [USER_GUIDE.md](USER_GUIDE.md) covers calibration, settings and operation.

| Path | What it is |
|---|---|
| `3d/stl/` | The parts to print |
| `3d/` | Wiring map and pictures |
| `3d/stl/generator/` | Python scripts that make the parts, if you need to change a size |
| `firmware/BassMIDI/` | The Teensy program. Open `BassMIDI.ino`; settings are in `Config.h` |

The guides, the firmware and the lettering on the box lid call the project BassMIDI. It isn't connected to the BASSMIDI audio library or the BassMidi VSTi plugin.

## Licence

You can build it, change it and share it with credit, but you can't sell it or use it commercially without permission.

- **Firmware and Python scripts:** [PolyForm Noncommercial 1.0.0](LICENSE-CODE.md)
- **3D parts, guides and pictures:** [Creative Commons Attribution-NonCommercial 4.0](LICENSE-DESIGN.txt)
- **Other people's code:** see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)
