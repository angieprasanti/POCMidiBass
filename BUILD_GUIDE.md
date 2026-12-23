# BassMIDI build guide: cable version

This guide covers building a MIDI pickup for a 5-string electric bass. The pickup detects the note played on each string and sends it to a computer as MIDI over USB. It works with any music software that accepts MIDI input.

No electronics experience is assumed. You need access to a 3D printer and basic soldering skills. Steps include a **check** to confirm the result before you continue.

## Overview

The pickup cable is **fixed into the pickup bar**, clamped and glued, and connects to a control box on the back of the bass. The bar is 9.0 mm tall at the ends and 11.5 mm at its highest point, under the A string.

![Exploded view of the pickup](3d/enclosed_pickup_exploded.png)

---

## Contents

1. [Overview](#overview)
1. [How it works](#how-it-works)
1. [Before you start](#before-you-start)
1. [Required and optional](#required-and-optional)
1. [Shopping list](#shopping-list)
1. [Tools and software](#tools-and-software)
1. [Step 1: Measure your bass](#step-1-measure-your-bass)
1. [Step 2: Print the parts](#step-2-print-the-parts)
1. [Step 3: Set up the Teensy](#step-3-set-up-the-teensy)
1. [Step 4: Build the preamp on breadboards](#step-4-build-the-preamp-on-breadboards)
1. [Step 5: Wind one coil and test it](#step-5-wind-one-coil-and-test-it)
1. [Step 6: Wind and wax the remaining coils](#step-6-wind-and-wax-the-remaining-coils)
1. [Step 7: Assemble the pickup](#step-7-assemble-the-pickup)
1. [Step 8: Fit the pickup to the bass](#step-8-fit-the-pickup-to-the-bass)
1. [Step 9: Connect, calibrate and test](#step-9-connect-calibrate-and-test)
1. [Part 2: The control box](#part-2-the-control-box)
    - [Step 10: Add the MIDI DIN output (optional)](#step-10-add-the-midi-din-output-optional)
    - [Step 11: Print the box and test-fit it](#step-11-print-the-box-and-test-fit-it)
    - [Step 12: Move the preamp to perfboard](#step-12-move-the-preamp-to-perfboard)
    - [Step 13: Assemble the control box](#step-13-assemble-the-control-box)
    - [Step 14: Fit the box to the bass and test](#step-14-fit-the-box-to-the-bass-and-test)
1. [Operation](#operation)
1. [Troubleshooting](#troubleshooting)
1. [Glossary](#glossary)
1. [Reference](#reference)

---

## How it works

```
  pickup bar on the bass ──cable──► preamp on breadboards ──► Teensy ──USB──► computer
  (one coil per string)             (cleans up the signal)    (detects the note)  (plays the sound)
```

- A small 3D-printed **bar** sits under the strings, between the bridge and the bridge pickup. It holds **five coils**, one under each string (B, E, A, D, G).
- Each coil has a magnet inside. When a string vibrates, it makes a small voltage in the coil under it.
- A **preamp** (a buffer circuit, first built on breadboards) passes each coil's signal to a **Teensy**, a small computer board.
- The Teensy detects which note each string is playing and sends it to your computer over **USB** as MIDI.

The bass is not modified. No drilling or soldering on the bass is required. The bar sits on two feet attached with thin double-sided tape. The coils are not connected to the bass's own pickups, so its normal output is unaffected.

---

## Before you start

**Your bass.** The pickup is made for a **5-string bass** with the strings about **17.6 mm apart** at the bridge (for example a Sire Marcus Miller P7). You need at least **23.5 mm** of flat body between the bridge and the bridge pickup, and ideally about **53.5 mm** from the saddles to the pickup. Step 1 shows you how to check. If your bass is different, see the note at the end of Step 1.

**Your computer.** A Mac or Windows PC with a USB port. This guide uses GarageBand on a Mac. Any music app that accepts MIDI works.

**Skill level.** Beginner. The build includes soldering small wires and handling very thin (0.063 mm) wire.

**Cost.** About £60–70 (US$75–90) plus filament. Tools are not included.

**Rules**

- **Unplug the USB cable while you wire.** Only plug it in when a step says **CHECK**, then unplug again.
- **Never connect anything to the Teensy's VIN or 5V pins.** Everything runs from the **3V3** pin.
- **Don't skip a check.** If a check fails, fix it before you continue.

---

## Required and optional

The minimum build is the pickup, the breadboard preamp and the Teensy, connected over USB (Part 1, Steps 1–9). Everything marked optional can be left out without changing the firmware.

| Item | Status | Notes |
|---|---|---|
| Pickup: coils, magnets, wax, printed bar, feet, screened cable | **Required** | Steps 1, 2 and 5–8 |
| Teensy 4.0 and USB data cable | **Required** | Step 3 |
| Preamp: two MCP6004 chips with their resistors and capacitors | **Required** | Step 4. The op-amps are ×1 buffers and VREF needs one of them, so the chips can't be left out |
| Noise calibration (`c`) and string calibration (`x`) | **Required** | Step 9. Without `x`, playing two strings at once is unreliable |
| Hardware gain (a gain resistor on each op-amp) | **Not used** | Don't add one. The firmware applies the gain. See [The circuit](#the-circuit) |
| Control box and perfboard | Optional | Part 2, Steps 11–14. The pickup also works from the breadboards |
| MIDI DIN output: socket, 10 Ω and 33 Ω resistors | Optional | Step 10. Only for hardware with a 5-pin MIDI IN. USB MIDI works without it |
| MIDI DIN buffer and transistor (SN74LVC1G06 and 2N3904) | Optional | Only an addition to the MIDI DIN output, for extra protection. The DIN output works without them. See [Optional MIDI DIN buffer](#optional-midi-din-buffer) |
| Copper foil shielding in the control box | Optional | Step 13a. The shield of the pickup cable is still required |
| Per-string settings in `Config.h` (gain, trigger level, sustain, hold) | Optional | Calibration sets the gain, trigger level and sustain. The default hold works as a starting point |
| Buttons, sensitivity knob and external LED | **Not used** | The firmware supports them, but this guide doesn't fit them |

---

## Shopping list

Parts are grouped by function. Tables 1–5 are **required** and cover Part 1, the pickup and breadboard preamp. Table 6 is **optional** and covers Part 2, the control box. It can be bought later.

### 1. Coils (required)

Parts for winding the five coils (Steps 5 and 6).

| Qty | Part | Notes |
|---|---|---|
| 1 small spool | 42 AWG (0.063 mm) enamelled copper wire, **solderable (polyurethane)** | Guitar-pickup winding wire. One spool is enough. Avoid plain enamel and Formvar: solder won't strip them |
| 5 + spares | Neodymium rod magnets, 4 mm diameter × 6 mm long, N35 | One per coil. Buy 10 to allow for spares |
| 1 | M4 × 30 mm bolt + 2 nuts | Holds a bobbin in the drill while you wind |
| | Thin superglue | One drop on each coil's finish lead (also holds the bus wire while you solder) |
| about 100 g | Paraffin wax + a little beeswax (about 4:1), or plain beeswax | For dipping the coils (Step 6). Paraffin candles work |

### 2. Pickup bar (required)

The printed bar that holds the coils, and the wiring inside it (Steps 2 and 7).

| Qty | Part | Notes |
|---|---|---|
| | PETG filament | About 50 g for all the pickup parts |
| 10 | M2 × 6 mm self-tapping screws, **countersunk**, stainless steel | Six hold the base on, from underneath: four at the ends, two in the middle. The middle two sit near the magnets, and stainless is barely magnetic. Four hold the removable ears |
| 1 | Small cable tie, 2.5 mm wide, strap about 1 mm thick | Goes round the cable's jacket inside the bar, so the cable can't be pulled out |
| 10 cm | 22 AWG (0.64 mm) bare tinned copper wire, solid | The COMMON **bus wire** along the front of the lid. Bare copper also works: it is tinned before fitting |
| | Small heat-shrink, about 1.5–3 mm across | Covers the joints on the header strip at the far end of the cable |
| | 5-minute epoxy or E6000 glue | Bonds the cable's jacket and cores into the bar |
| 30 mm | Heat-shrink about 6 mm across, 2:1 | Bend-relief sleeve where the cable leaves the bar |

### 3. Feet (required)

These hold the pickup on the bass.

| Qty | Part | Notes |
|---|---|---|
| 2 + 4 | M3×20 countersunk screws + M3 hex nuts | One screw up through each pad, one nut in each thumbwheel. M3×16 is enough if the bar sits low (lift up to 4.5 mm) |
| | Thin double-sided tape (about 0.15 mm, e.g. 3M 9088) | Sticks the two pads to the bass. Avoid thick foam tape |

### 4. Pickup cable (required)

| Qty | Part | Notes |
|---|---|---|
| 0.5–1 m | 6-core **screened** alarm cable (6 × 0.22 mm², foil and drain wire), 4.2 mm thick | Five signals + COMMON, and the shield. **Measure its diameter**: the bar is made for 4.2 mm (see Step 7a). Its own cores run all the way to the coils, so measure one core too: up to 1.1 mm over its coloured insulation |

### 5. Electronics (required)

The preamp and Teensy are built and tested on breadboards first (Steps 3, 4 and 9). If you build Part 2, they then move into the control box.

**Teensy and USB**

| Qty | Part | Notes |
|---|---|---|
| 1 | **Teensy 4.0** with header pins | From PJRC or an official reseller |
| 1 | USB **data** cable: micro-USB to your computer's port | A charge-only cable won't work |

**Preamp** (one channel per string, plus VREF; no gain resistors are needed)

| Qty | Part | Notes |
|---|---|---|
| 2 | **MCP6004-I/P** quad op-amp chip (14 legs) | |
| 6 | 100 Ω resistor | brown, black, brown |
| 5 | 1 kΩ resistor | brown, black, red |
| 2 | 10 kΩ resistor | brown, black, orange |
| 5 | 100 kΩ resistor | brown, black, yellow |
| 5 | 1 MΩ resistor | brown, black, green |
| 5 | 1 nF ceramic capacitor | printed **102** |
| 5 | 150 nF ceramic capacitor | printed **154** |
| 2 | 100 nF ceramic capacitor | printed **104** |
| 1 | 10 µF capacitor | |

> **102 and 104 look almost the same.** 102 (1 nF) is for the channels and 104 (100 nF) is for power. Keep them in separate piles.

**Breadboard build** (for building and testing before the box)

| Qty | Part | Notes |
|---|---|---|
| 3 | Full-size (830-hole) breadboards | One for the Teensy, one for each chip |
| 1 box | Solid-core jumper wires | Short pre-cut wires are recommended |
| 2 | Crocodile-clip leads | For the first coil test only |
| 1 | 1 × 8 male header strip | Plugs the pickup cable into the breadboard |

### 6. Control box (optional)

Buy these after the breadboard version works. The steps are in Part 2 (Steps 10–14). If you build the control box, you need the first two tables. The MIDI DIN output and shielding are optional additions.

**Box and clamp** (required for the control box)

| Qty | Part | Notes |
|---|---|---|
| 1 | USB-C panel-mount cable, USB-C socket to micro-B plug, 30 cm (Adafruit / Premier Cable C12984) | The USB-C socket in the box wall. Comes with 2 × M3×12 screws and nuts |
| 2 + 2 | M4×12 screws with washers, M4 hex nuts | The clamp that holds the box on the back of the bass |
| 3 | M3×10 **machine** screws, pan or socket head + 3 M3 hex nuts | Hold the clamp (holder A) to the box, from outside. Not longer than 10 mm, or they reach the board |
| 10 | M3×10 **countersunk** self-tapping screws | Lids |
| 4 | M2×4 self-tapping screws | Perfboard |
| 1 | Small cable tie | Holds the spare USB cable in the bay |
| | Self-adhesive felt, about 1 mm | Under the box floor, on the clamp's inner face, on top of the jaw's foot |
| | PETG filament | For the box, lids and clamp |
| 2 | M3×8 pan-head self-tapping screws | The pickup-cable crimp clamp |
| 1 | Small cable tie, 2.5 mm wide | The pickup cable's stop inside the crimp clamp |
| 30 mm | Heat-shrink about 6 mm across | Bend relief where the pickup cable enters the box |

**Perfboard** (required for the control box; replaces the breadboards)

| Qty | Part | Notes |
|---|---|---|
| 1 | 70 × 50 mm perfboard + 0.1" headers | |
| 2 | DIP-14 sockets | For the two MCP6004 chips |
| | Hookup wire (stranded), heat-shrink | |

**MIDI DIN output (optional)**

Only needed to play hardware synths through a round 5-pin MIDI cable. USB MIDI works without it. Step 10 builds it. The buffer and transistor for it are a separate option and aren't listed here: see [Optional MIDI DIN buffer](#optional-midi-din-buffer).

| Qty | Part | Notes |
|---|---|---|
| 1 | Deltron 651-0500 5-pin DIN chassis socket (180°) | MIDI OUT. The box is cut for it |
| 1 | 10 Ω resistor | Teensy pin 1 → DIN pin 5 |
| 1 | 33 Ω resistor, **0.5 W** | 3V3 → DIN pin 4 |
| 1 | 5-pin MIDI cable | To test it with a synth or MIDI interface |

**Shielding (optional)**

| Qty | Part | Notes |
|---|---|---|
| 1 roll | Copper foil tape, about 25 mm wide, **conductive adhesive** | Lines the inside of the box and lids. Overlap the seams and solder across them. Connect it to **GND** at one point (the same point as the cable shield), never to COMMON/VREF |
| | Kapton or electrical tape | Covers any copper that the perfboard, the Teensy or a connector pin could touch |

---

## Tools and software

**Tools:** 3D printer, soldering iron with a fine tip (temperature controlled), thin solder (0.5–0.8 mm), flux pen, multimeter with a continuity test, digital calipers, flush cutters, wire strippers, craft knife with fresh blades, a sewing pin, masking tape and a fine marker, isopropyl alcohol and cotton buds, a cordless drill, and a 1.5 mm drill bit (used as a gauge, not for drilling).

**Software (all free):**

- **Bambu Studio**, or the slicer for your printer.
- **Arduino IDE 2.x** with Teensy support. In Arduino IDE open *Settings*, paste `https://www.pjrc.com/teensy/package_teensy_index.json` into *Additional boards manager URLs*, then open *Boards Manager*, search for **Teensy** and click *Install*.
- **GarageBand** (Mac), or any music app with software instruments.

**Files you need, all in this folder:**

| Folder | What's in it |
|---|---|
| `3d/stl/` | The parts to print |
| `3d/enclosed_pickup_layout_cable.png` | Map of the pickup's wiring. Keep it open while you build the pickup |
| `3d/control_box_inside.png` | The control box with everything in it. Keep it open during Step 13 |
| `firmware/BassMIDI/` | The program for the Teensy |

---

## Part 1: The pickup and the breadboard preamp

Steps 1–9 build the pickup and a breadboard preamp, and test them with GarageBand over USB. Part 2 moves the preamp into the control box.

---

## Step 1: Measure your bass

Do this before you buy any parts.

1. - [ ] Put a strip of masking tape on the body between the bridge saddles and the bridge pickup, about **39 mm** from the saddles towards the neck. This is the recommended position for the line of coils.
2. - [ ] **Front-to-back room.** Measure from the saddles to the bridge-side edge of the pickup. The bar and its feet reach 9 mm from the line of coils towards the bridge and 14 mm towards the neck.
    - **53.5 mm or more:** the coils can sit on the 39 mm mark.
    - **Less than that:** move the mark towards the bridge until the feet clear the pickup. The signal gets weaker nearer the bridge.
    - The bar needs at least **23.5 mm** of flat body. If the bridge plate sticks out past the saddles, measure that from the edge of the plate.
3. - [ ] **String spacing.** At the tape, measure from the centre of the B string to the centre of the G string and divide by 4. It should be about **17.6 mm**.
4. - [ ] **Height under each string.** Hold one string down at the last fret. Use the depth rod on the end of the calipers to measure from the body to the underside of the string, at the tape. Do all five strings.
5. - [ ] Compare your heights with this table:

| String | You need at least |
|---|---|
| B and G | **10.9 mm** |
| E and D | **12.8 mm** |
| A | **13.4 mm** |

These are for the bar at its **lowest** setting: ears resting straight on the foot pads, bar 0.4 mm above the body, plus 1.5 mm of air under each string. If your strings are higher, the feet raise the bar to match (up to about 8.5 mm above the body). See Step 8.

**✅ CHECK:** all three measurements are OK.

> **If a measurement is out of range,** you can change the parts and make new STL files. See [Changing a dimension](#changing-a-dimension) in the Reference.
>
> - **Strings too low, or not enough flat body:** this design won't fit your bass as it is.
> - **Different string spacing:** change `spacing`.

---

## Step 2: Print the parts

All parts are PETG with **100 % infill**. Each STL file opens the right way up, so don't rotate anything.

| Part | File | Layer | Supports |
|---|---|---|---|
| Lid | `3d/stl/pickup_enclosed_lid_cable.stl` | 0.12 mm | None |
| Base | `3d/stl/pickup_enclosed_base_cable.stl` | 0.12 mm | None |
| Two removable ears | `3d/stl/pickup_ears_cable.stl` | 0.12 mm | None |
| Feet (2 pads, 4 thumbwheels) | `3d/stl/pickup_feet_pads_wheels.stl` | 0.12 mm | None |
| Foot shims (2 sets of 0.5, 1, 2 and 2 mm) | `3d/stl/pickup_feet_shims.stl` | 0.12 mm (0.5 mm shims are 4 layers) | None |
| One test bobbin | `3d/stl/pickup_bobbin_single.stl` | 0.08 mm | None |
| Bobbins (8: five for the coils, three spare) | `3d/stl/pickup_bobbins.stl` | 0.08 mm | None. Print after the test bobbin fits |

The lid and base are made for a **4.2 mm** cable. Measure yours with calipers before you print, and see Step 7a if it's different.

The lid is solid and prints open side down, so its face with the solder holes comes out flat on the plate.

After printing:

1. - [ ] Scrape any stringing out of the coil bores, and clear each solder hole with a 1.8 mm drill bit turned by hand.
2. - [ ] Check that your cable presses into the toothed cradle at the end of the **base**, and lies in the smooth channel at the end of the lid. Don't sand the teeth in the base: they need their sharp edges.
3. - [ ] **Ears.** Each ear only fits its own end. Hold it against the corner of the lid and fit its two M2×6 screws from the back until snug and flush. They cut their own thread, so don't force them.
4. - [ ] **Magnet test.** Push a magnet into the test bobbin by hand. The hole is 4.5 mm for a 4 mm magnet, so expect a loose fit: a dot of superglue holds the magnet later. If your printer makes the hole so tight that you have to force it, stop, because the wall is very thin. Set `magnet_tol` to `0.6` (see [Changing a dimension](#changing-a-dimension)) and reprint.
5. - [ ] **Seat test.** With the lid upside down, push the test bobbin into one of the bores, notched end facing you. It should slide in freely until it touches the roof. If it binds, scrape the inside of the bore with the knife.
6. - [ ] **Feet.** Press an M3 nut into the hex pocket of each of the four wheels (secure it with a small amount of superglue). Screw an M3×20 countersunk screw up through each pad from underneath until its head is flush with the pad's underside. It cuts its own thread. The screws are the posts the bar sits on.
7. - [ ] Print the 8 bobbins.

**✅ CHECK:** the base sits flat on the lid and all the screw holes line up.

> **Test-fit now (recommended).** Screw the base onto the lid with no coils inside. Slacken the strings, slide the bar under them at your tape mark and retune. Hold each string at the last fret: a 1.5 mm drill bit must slide between the string and the bar without touching. Then take the bar out again.

---

## Step 3: Set up the Teensy

Do this with **nothing** wired to the Teensy, so that any fault can be traced to the software or the USB connection.

1. - [ ] If the Teensy has no header pins: push the two header strips (long side down) into a breadboard, sit the Teensy on top and solder every pin. Then take it out.
2. - [ ] Plug the Teensy into the computer with the data cable.
3. - [ ] In Arduino IDE, open `firmware/BassMIDI/BassMIDI.ino`. The `Config.h` tab opens with it.
4. - [ ] In the **`Config.h`** tab, check that the five `READ_` lines all say `1`. (If a string's coil isn't wired yet, set its line to `0` for now.)
   ```
   #define READ_B 1
   #define READ_E 1
   #define READ_A 1
   #define READ_D 1
   #define READ_G 1
   ```
5. - [ ] In the *Tools* menu, set:
   - *Board* → **Teensy 4.0**
   - *USB Type* → **Serial + MIDI**
   - *CPU Speed* → **600 MHz**
6. - [ ] Click **Upload** (the arrow button). If a small Teensy window asks, press the white button on the Teensy. If the Mac asks whether to allow the accessory, click **Allow**.
7. - [ ] Open *Tools → Serial Monitor* and set it to **115200 baud**. Type `h` and press Enter. You should see a list of commands.
8. - [ ] Open GarageBand. Choose *Empty Project → Software Instrument → Create*. Pick any instrument from the library on the left (try *Bass → Fingerstyle Bass*).
9. - [ ] Open *GarageBand → Settings → Audio/MIDI*. It should say **MIDI input detected**.

**✅ CHECK:** the upload works, `h` shows the command list, and GarageBand sees a MIDI input.

GarageBand and the Serial Monitor can both stay open. They use different parts of the USB connection.

---

## Step 4: Build the preamp on breadboards

The preamp is the same circuit repeated five times, once per string, plus a section that generates a steady **1.65 V** reference voltage. This guide calls that voltage **VREF**.

### 4a. Breadboard layout

- The holes are joined in short lines of 5, on each side of the centre gap. This guide calls one of those lines a **row**. Anything in the same row is connected.
- The long lines along the edges are **rails**. Each rail is connected along its whole length. Some rails are split in the middle: test each one with the multimeter's continuity test. If the two ends aren't connected, bridge the gap with a jumper.
- When a chip straddles the centre gap, each leg has its own row with 4 free holes. **"U1 pin 6" means any free hole in the row of U1's pin 6.** The same goes for the Teensy: "Teensy pin 15" means any hole in the row of that pin.
- **Push every leg in firmly.** A partly inserted leg is the most common cause of faults.

### 4b. Chip pinout

Stick a tape label on one MCP6004 saying **U1** and the other **U2**. Hold each chip with the half-moon notch at the top:

```
              notch
          ┌─────∪─────┐
   pin 1  │●          │  pin 14
   pin 2  │           │  pin 13
   pin 3  │           │  pin 12
   pin 4  │   MCP     │  pin 11
   pin 5  │   6004    │  pin 10
   pin 6  │           │  pin 9
   pin 7  │           │  pin 8
          └───────────┘
```

Count **down** the left side from 1 to 7, then **up** the right side from 8 to 14. Pin 4 is power (3.3 V) and pin 11 is ground (GND).

### 4c. Set up the three boards

Label the boards **TEENSY**, **U1** and **U2** with tape.

1. - [ ] Put the Teensy on board TEENSY, straddling the centre gap, USB socket at the edge.
2. - [ ] Put U1 on board U1 and U2 on board U2, straddling the centre gap. Press until flat and check that no leg is folded under. Put a marker dot on the board next to pin 1 of each chip.
3. - [ ] **Board TEENSY rails:** jumper from **Teensy GND** to the blue rail (label it GND). Jumper from **Teensy 3V3** to the red rail (label it 3V3).
4. - [ ] **Boards U1 and U2 rails:** on these two boards, **all red rails are VREF** and **all blue rails are GND**. Label them. If a board has rails on both long edges, join red to red and blue to blue with long jumpers.
5. - [ ] Jumper a U1 red rail to a U2 red rail (VREF to VREF).
6. - [ ] Jumper a U1 blue rail to a U2 blue rail (GND to GND).
7. - [ ] Jumper the TEENSY GND rail to a U1 GND rail.

> **The red rails on U1 and U2 are VREF, not 3.3 V.** 3.3 V reaches the chips by the wires in the next steps only.

### 4d. Power the chips

8. - [ ] Jumper from the **TEENSY 3V3 rail** to **U1 pin 4**.
9. - [ ] Jumper from **U1 pin 4** to **U2 pin 4**.
10. - [ ] Jumper from **U2 pin 4** to an empty row on board U2. Label it **3V3**.
11. - [ ] Jumper from **U1 pin 11** to the U1 GND rail, and from **U2 pin 11** to the U2 GND rail.
12. - [ ] **100 nF (104)** from **U1 pin 4** to the GND rail. Another from **U2 pin 4** to the GND rail.

### 4e. Build VREF (on board U2)

13. - [ ] Pick an empty row and label it **MID**.
14. - [ ] **10 kΩ** from the **3V3** row to **MID**.
15. - [ ] **10 kΩ** from **MID** to the **GND rail**.
16. - [ ] **10 µF** from **MID** to the **GND rail**. If it has a stripe, the striped leg goes to GND.
17. - [ ] Jumper from **MID** to **U2 pin 10**.
18. - [ ] Jumper from **U2 pin 9** to **U2 pin 8**.
19. - [ ] **100 Ω** from **U2 pin 8** to the **VREF rail**.

### 4f. Tie off the two spare op-amps on U2

Each chip holds four amplifiers ("op-amps"). U2 has two unused ones. An unconnected op-amp can oscillate and add noise, so tie off each one with two jumpers:

20. - [ ] Jumper **U2 pin 5** to the VREF rail, and **U2 pin 6** to **U2 pin 7**.
21. - [ ] Jumper **U2 pin 12** to the VREF rail, and **U2 pin 13** to **U2 pin 14**.

**✅ CHECK 1: VREF.** Plug in USB. Multimeter on DC volts, black probe on any GND rail. Every red rail on U1 and U2 should read about **1.65 V** (1.60–1.70 is fine). So should U2 pins 7 and 14. Unplug USB.

| You read | What's wrong |
|---|---|
| 0 V everywhere | No power. Check steps 8–10 and step 14 |
| 3.3 V on a VREF rail | A 3.3 V wire is on a red rail by mistake, or step 15 is missing |
| OK on U2, 0 V on U1 | Step 5 is missing |

### 4g. Build the five channels

All five channels use the same circuit. Build one, check it, then build the next.

**Circuit for one channel** (the pins for each string are in the table below):

1. **100 kΩ** from the **out** pin to the **−** pin.
2. **1 nF (102)** from the **out** pin to the **−** pin, alongside the 100 kΩ.
3. **1 MΩ** from the **+** pin to the **VREF rail**.
4. Pick an empty row, label it **COIL-** and the string name (for example COIL-E). **100 Ω** from the **+** pin to that row.
5. Jumper from the **out** pin to an empty row on board **TEENSY**. Label it **OUT-** and the string name.
6. On board TEENSY: **1 kΩ** from the **OUT** row to the **Teensy pin**.
7. On board TEENSY: **150 nF (154)** from the **Teensy pin** to the **GND rail**.

| String | Chip | **+** pin | **−** pin | **out** pin | Teensy pin |
|---|---|---|---|---|---|
| **E** | U1 | 3 | 2 | 1 | **14** (A0) |
| **A** | U1 | 5 | 6 | 7 | **15** (A1) |
| **D** | U1 | 10 | 9 | 8 | **16** (A2) |
| **G** | U2 | 3 | 2 | 1 | **17** (A3) |
| **B** | U1 | 12 | 13 | 14 | **18** (A4) |

> **E, A, D and G sit on pins 14–17, and B goes on pin 18.** This matches the program, so the four main strings stay on the same pins whether or not B is switched on. B uses the last free op-amp on U1, but its output still goes to Teensy pin 18.
>
> **Adjacent pins:** to fit a resistor between two pins next to each other, stand it upright and bend one leg back down alongside the body.

**✅ CHECK after each channel:** plug in USB. The **out** pin should read about **1.65 V**. Unplug.

**✅ CHECK 2: all together.** Plug in USB. All five out pins read about 1.65 V: **U1 pins 1, 7, 8, 14** and **U2 pin 1**. Then check each one reaches the right Teensy pin: E → 14, A → 15, D → 16, G → 17, B → 18. Unplug.

| You read | What's wrong |
|---|---|
| 0 V or 3.3 V | A part in that channel is on the wrong pin. Count again from the notch. Most often the 1 MΩ doesn't reach VREF, or the 100 kΩ is on the wrong pair |
| The voltage drifts | A leg isn't pushed in fully |
| A channel you already checked is now wrong | A new part went into a row that belongs to another channel |

Only Teensy pins 14–18 are used for the strings. Pins 2, 3, 4, 19 and 20 stay empty: this build has no buttons, knob or external LED. It is controlled from the computer.

---

## Step 5: Wind one coil and test it

Wind and test one coil before you wind the others.

### Mark the magnets

1. - [ ] Stack all the magnets into one column. Put a marker dot on the top. Slide them off one at a time and put a dot on each one's top face. Every coil gets its magnet **dot side up**, so they all face the same way.

### Wind the coil

2. - [ ] Push the M4 bolt through a bobbin (no magnet yet), lock it with the two nuts and tighten the bolt in the drill.
3. - [ ] Put the wire spool on a pencil so it turns freely. Let the wire run through a folded tissue held between your thumb and finger. This keeps the tension light and even.
4. - [ ] Feed about 10 cm of wire through one notch in the bobbin's bottom flange. Tape the end to the drill's **chuck** (the part that spins), not the drill body. This is the **start** lead.
5. - [ ] **Time your turns.** Stick a flag of tape on the chuck, run the drill slowly for 10 seconds and count the turns. For example, 50 turns in 10 s means 1,700 turns takes 5 minutes 40 seconds.
6. - [ ] Wind **1,700 turns** at that speed, moving the wire slowly back and forth so it builds up evenly. Stop before the wire reaches the edge of the flanges. After the first 20–30 turns, untape the start lead from the chuck.
7. - [ ] Bring the **finish** lead out through the other notch, leaving 10 cm spare. Put one drop of thin superglue on the last few turns, so the finish lead can't unravel.
8. - [ ] **Strip the leads.** The wire is coated in clear enamel. Set the iron to 360–380 °C, melt a blob of solder on it and hold the last 5 mm of each lead in it until it turns shiny silver.
9. - [ ] Push a magnet in, **dot side up**, with a dot of superglue if it's loose. Coil the leads loosely and tape them to the bobbin.

> **Hold the bobbin, not the wire.** 42 AWG wire is 0.063 mm thick and breaks easily.

**✅ CHECK 3:** multimeter on the 2 kΩ range, one probe on each lead: about **200–250 Ω**. Write the number on the bobbin.

- Reads **OL** or nothing: the wire is broken. Rewind it.
- Much lower than 200 Ω: turns are touching each other. Rewind it.

### Test it on the bass

10. - [ ] Clip one crocodile lead from a coil lead to the **COIL-E** row. Clip the other lead from the second coil lead to a **VREF rail**. Either way round. **Never connect a coil to GND.**
11. - [ ] Push the coil, magnet up, into the **E** bore of the lid (the second from the B end), with the lid upside down. Tape the base on without screws, slide the bar under the strings and tape it lightly in place.
12. - [ ] Twist the crocodile leads together and keep them away from the USB cable. If you're using a laptop, run it on battery: chargers add hum.
13. - [ ] In `Config.h`, set `READ_B`, `READ_A`, `READ_D` and `READ_G` to `0` and leave `READ_E` at `1`. The inputs without a coil pick up hum and can make the noise calibration fail. Plug in USB, click **Upload** and open the Serial Monitor.
14. - [ ] Mute all the strings with your hand. Type `c` and press Enter, and keep muting for 4 seconds. This measures the background noise.
15. - [ ] Type `l` (level meter). Pluck the open E string softly, then hard. The E level should rise. On a medium pluck the **raw** number should reach about **0.03** or more. If it stays well below that, check the coil and move it closer to the string before you wind four more.
16. - [ ] Type `l` again to stop the meter, then `n` (note printing). Play some notes on the E string. Each one should print with the right name, for example `string E ON E1`.
17. - [ ] Bring GarageBand to the front and play the E string. You should hear the instrument.

**✅ CHECK 4:** the E string plays the correct notes in GarageBand.

> **Missed or extra notes:** type `+` a few times if soft plucks are missed. Type `-` if you get notes you didn't play.

---

## Step 6: Wind and wax the remaining coils

1. - [ ] Wind four more coils the same way. Turn the drill the same direction every time.
2. - [ ] Measure each one. All five must be within about 10 % of each other (for example, all between 210 and 240 Ω).
3. - [ ] Fit a magnet in each one, dot side up.

### Wax the coils

Soaking a coil in wax is called potting. The wax fills the gaps between the turns so the wire can't vibrate. An unpotted coil is microphonic: tapping or touching the bar creates a signal that the Teensy can detect as a note. Wax also protects the fine wire.

The superglue drop from Step 5 isn't enough on its own. It only soaks into the outer turns, and it sets hard and brittle. Wax soaks right through all 1,700 turns and stays slightly soft. Use both: the glue holds the finish lead, and the wax holds the winding.

4. - [ ] Melt the wax in a clean tin can standing in a pan of hot water (a double boiler). **Never heat wax directly on the hob**: it can catch fire. Keep it at **60–65 °C**, checked with a kitchen thermometer, and never above 70 °C, because the PETG bobbin starts to soften near 80 °C.
5. - [ ] Tape each coil's two leads up onto the bobbin, out of the way. Lower the coils (magnets in) into the wax on a loop of wire. Small bubbles come up as the air leaves the winding. Leave them in until the bubbles stop, about 10–15 minutes.
6. - [ ] Lift them out and let them drip over the can. While the wax is still soft, wipe it off the **outside of the flanges** with a paper towel: the bobbin is a close fit in its bore, and a film of wax can make it stick.
7. - [ ] When cool, measure each coil again. It should read the same as before.

Wax doesn't stop you soldering the leads later: the solder blob burns through it like the enamel.

**✅ CHECK 5:** five waxed coils, all within 10 % of each other, all with magnets dot side up, and each one drops freely into a bore in the lid.

---

## Step 7: Assemble the pickup

All the wiring sits **inside the lid, next to the coils**. The base is a cover with no wiring in it. Wire the pickup with the lid upside down on the bench.

Keep the wiring map open while you build:

![Wiring map](3d/enclosed_pickup_layout_cable.png)

**How the lid is laid out**

- **Bores:** each coil drops into its own bore, notched flange facing you and the other flange against the roof. Its two solder holes are tucked into the gaps between the bores, with 1 mm of solid plastic in between: the COMMON hole at the front on the B side, the signal hole at the back on the cable side. Each lead comes out of the open end of the bore and is bent over that solid gap into its hole.
- **Back (signal) side:** the coil's back lead and one of the cable's own cores share one solder hole. The cable's five signal cores lie in the **back wire channel** (1.4 mm wide, 5.5 mm of room) and run straight from the cable to their coils, with no joints in between. A small notch leads each bared core end from the channel into its hole.
- **Front (COMMON) side:** no loose wires. One **bus wire** (a bare 22 AWG copper wire) lies in a shallow groove along the front, over the five COMMON holes. Each coil's front lead is soldered to the bus in its own hole. The bus ends in the **junction hole** (3 mm) just past the G coil, where the cable's COMMON core is soldered to it.
- **Cable chamber:** the space past the G coil. It holds the cable tie and a loop of slack in every core.

> **Bare bus wire:** the bus carries COMMON, which sits at 1.65 V (VREF), a safe low voltage. Every hole on the front side is COMMON, so the bus can't short to another signal there. The signal joints are on the other side of the coils, about 14 mm away. Once the base is on, the bus is sealed in plastic and can't touch the strings or anything metal.

**How the cable is held**

The cores go straight to the coils, so a pull on the cable must not reach them. These features hold the cable, in this order:

1. **Sharp teeth** in the base's cradle bite up to 0.45 mm into the jacket when the base is screwed on, while the smooth lid presses the cable down onto them. They slope towards the mouth, so they hold harder when the cable is pulled.
2. **A cable tie**, tight round the jacket just inside the end wall, is too big to be pulled out through the channel.
3. **Glue** bonds the jacket to the lid.
4. **Slack loops** in the cores, inside the chamber.
5. **A dab of glue** on the cores where they enter the back channel, so any remaining movement stops there and not at the thin coil leads.

A flared mouth and a heat-shrink sleeve stop the cable kinking where it leaves the bar.

### 7a. Prepare the lid and the cable

![The pickup with its cable](3d/pickup_cable_version.png)

1. - [ ] **Check the sizes.** Measure your cable with calipers. The STL files are made for a **4.2 mm** cable. If yours is different, set `cable_d` in `enclosed_parts.py` to your size and run `python3 enclosed_parts.py lid base` to make new files. Above 4.6 mm there's no room for the cable tie, so choose a thinner cable. Then measure one core over its coloured insulation: up to **1.1 mm** fits the back channel, and 1.2 mm only just does. If yours is thicker, make `wire_w` bigger.
2. - [ ] **Dry-fit.** Lay the lid upside down. Drop a bare bobbin into a bore: it should slide in freely until its flange touches the roof. If it binds, scrape the bore with a knife; if it's far off, change `tube_clear` in `enclosed_parts.py` (0.1 by default) and regenerate the lid. Put the base on: its posts go into the bores and its keeper ridge into the back channel. Check that all six screws start.
3. - [ ] **Clear the holes.** Turn a 1.8 mm drill bit by hand in each of the ten solder holes, and a 3 mm bit in the junction hole. Run the tip of a craft knife along the bus groove and the five notches to clear any stringing.
4. - [ ] **Make the bus.** Cut 22 AWG bare copper wire about 85 mm long. Straighten it: clamp one end in pliers and pull the other end firmly. Tin its whole length with the iron so solder takes instantly later. Press it into the groove, starting just before the B hole, with the far end bent down into the junction hole. It should sit at or below the face. A tiny drop of superglue at each end holds it while you work.
5. - [ ] **Strip the cable.** Remove **100 mm** of the outer jacket without nicking the cores. Cut the foil, the drain wire and the rip cord off flush with the end of the jacket, and put one turn of tape over the cut: at the pickup end the shield connects to **nothing** (it's grounded at the breadboard end only). If your cable has spare cores, cut them off here too.
6. - [ ] **Bend relief.** Slide 30 mm of heat-shrink onto the cable so it starts **12 mm from the cut end of the jacket**, and shrink it.
7. - [ ] **Cable tie.** Put the cable tie round the jacket **1.5 mm from its cut end**. Pull it as tight as you can with pliers and trim the tail flush.
8. - [ ] **Lay it in.** Press the cable into the smooth channel in the lid, with the tie inside the chamber, right up against the end wall, and its head towards the **back** channel. The jacket ends about 4 mm inside the chamber, and the heat-shrink starts at the mouth.
9. - [ ] **Choose the colours.** Pick one core for each string and one for COMMON, and write them down:

| Signal | Your cable's core colour |
|---|---|
| B | |
| E | |
| A | |
| D | |
| G | |
| COMMON | |
| Shield | (connected at the breadboard end only) |

10. - [ ] **Run the cores.** Do B first, then E, A, D and G, so B lies deepest in the back channel. For each one, leave a small S-bend in the chamber (about 3 mm of spare length), lay the core along the channel to its coil's back solder hole, and cut it about 4 mm past the hole. Strip the last 4 mm, twist and tin it, and bend it through the notch into the hole. Only bare wire goes in the notch. Do the same with COMMON along the short front slot into the junction hole.
11. - [ ] **Check the core order.** At the far end of the cable, test continuity from each core to its hole.

### 7b. Wire the coils

1. - [ ] **Coils.** Drop each bobbin into its bore with the notched flange facing you, so the other flange rests against the roof. Turn it so one notch points to its COMMON hole and the other to its signal hole. Don't glue the coils in.
2. - [ ] **Solder.** PETG softens near 80 °C and the walls round the holes are thin, so work quickly and let each joint cool before the next. The cable's cores are thicker than the coil leads and soak up more heat, which is why you tinned them first. Try one joint on a spare or failed print first. If the hole melts, solder the lead and core together outside the hole, let the joint cool, then tuck it in. Burn the enamel off the last 5 mm of each 42 AWG lead with a blob of solder first (360–380 °C). Then:
   - **Back:** bring the back lead out of the bore, over the solid gap, and push it into the back hole beside the cable core. Add solder from the top for a second or two at most, so the lead and core become one small blob, flush with the face.
   - **Front:** bring the front lead out the same way and push it into the front hole, under the bus. Touch the iron to the bus right over the hole and feed a little solder: the lead, the bus and the hole fill in one joint.
   - **Junction:** fill the junction hole with solder so the end of the bus and the COMMON core are joined.
   - Leave a small slack loop in each 42 AWG lead, lying flat. Trim the extra. Which lead is "start" doesn't matter.
3. - [ ] **Test the coils.** At the far end of the cable, measure from each string's core (B, E, A, D, G) to the COMMON core: about 200–250 Ω, all within 10 % of each other. There should be no continuity between any two of B, E, A, D and G. Correct any faults before you glue.
4. - [ ] **Glue.** Use 5-minute epoxy (or E6000), on the **lid only**. Put a bead round the jacket where it meets the inner face of the end wall, and a small dab on the cores where they enter the back channel and the front slot. Keep the S-bends free of glue. Keep glue out of the two sloping slots beside the cable (the base's cradle walls go in there) and off the base, so you can still open the bar later. Let it set.
5. - [ ] **Far end.** Remove about 40 mm of the outer jacket and strip 3 mm off each core. Solder the cores and the shield (the drain wire) to seven pins of the 8-pin header strip in this order: **1 B, 2 E, 3 A, 4 D, 5 G, 6 COMMON, 7 shield**, with heat-shrink on each joint. The eighth pin stays empty. Label the header pins.
6. - [ ] **Pull test** (after the base is on, in 7c). Hold the bar and pull the cable firmly. Then measure each string at the far end again: still 200–250 Ω.

> **Swapping the cable later** means unsoldering its cores right beside the thin coil leads. Take the base off, cut the cable tie, and heat each back joint only briefly.

### 7c. Close the pickup

1. - [ ] **Base on.** Nothing may stand proud of the lid's open face: file any solder blob flat. Lay the base on, posts down into the bores: they push every coil up against the roof. Its two pegs press into matching holes in the lid and line everything up. Its keeper ridge slides into the back channel and holds the signal cores in, and its toothed cradle closes round the cable. The cable tie's strap drops into the pocket beside the cradle. If the base won't go on, a core is standing too high out of its channel, or the tie's head isn't on the back side: push the core down with a toothpick or turn the tie. Fit the six M2×6 **countersunk** screws up through the base, the two middle ones first, until their heads are flush and snug. They cut their own thread in the PETG and strip if forced. To repair a joint or replace a coil later, remove the base.

**✅ CHECK 6:** at the header, each string pin measures **200–250 Ω** to COMMON, all within 10 % of each other. There is no continuity between any two string cores. The cable doesn't move when you pull it.

---

## Step 8: Fit the pickup to the bass

![Thumbwheel feet](3d/enclosed_pickup_feet.png)

The bar has a removable **ear** at each end. Each ear sits on the screw (**post**) that stands up from a small **pad**, and an **upper wheel** clamps it down. What goes *under* the ear sets the height. There are two ranges:

| Range | Under each ear | Bar above the body | Pad underside to lid top: B/G · E/D · A |
|---|---|---|---|
| **Low** | Nothing, or slotted shims (0.5 / 1 / 2 / 2 mm) | **0.4 mm** (no shims) to 5.9 mm (all shims) | 9.4 · 11.3 · 11.9 mm with no shims |
| **High** | A lower thumbwheel | 3.8 mm to 8.5 mm | 12.8 · 14.7 · 15.2 mm (lowest) to 17.5 · 19.4 · 20.0 mm |

Both hold the bar equally firmly: the ear is always clamped between solid plastic and the upper wheel. Use the low range unless your strings are high. Shims are quicker to adjust, because you don't have to take anything off: slacken the upper wheel, slide a shim in from the side and tighten again.

![How the ears go on](3d/pickup_ears.png)

**Taking the ears off and on:** take out the two M2×6 screws and pull the ear off. To put it back, turn each screw backwards until you feel it click into its old thread, then tighten until just snug. This keeps the plastic threads from wearing. With the ears off, you can keep the screws in their holes; they stand out about 2 mm.

1. - [ ] **Choose the range.** Measure the gap you need under each end (your string height from Step 1, minus 1.5 mm, minus the bar height above). Under about 4 mm: low range (shims). Over that: run a lower wheel all the way down onto each post (nut pocket up).
2. - [ ] Slacken the strings a little. Drop the bar's ears over the two posts and screw an upper wheel (nut pocket down) loosely onto each.
3. - [ ] Slide the bar under the strings so the line of coils sits on your tape mark. Centre each coil under its string. Retune.
4. - [ ] **Set the height.** Low range: add or remove shims under each ear, open side of the shim towards the end of the bar. High range: turn the lower wheels (about 0.5 mm per turn). Hold each string down at the last fret: the 1.5 mm drill bit must slide between the string and the bar without touching, on all five strings. Use the same thickness at both ends unless your strings are lower on one side.
5. - [ ] Tighten the upper wheels down onto the ears to lock the height. If the screws stick up a long way above the upper wheels, cut them shorter.
6. - [ ] At the lowest setting the underside of the bar is only 0.4 mm above the body. Check it doesn't touch anywhere along its length. If it does, add a 0.5 mm shim.
7. - [ ] Play for a few minutes to make sure the bar doesn't get in the way of your hand.
8. - [ ] When the position and height are correct, clean the body under the pads with a slightly damp cloth, dry it, put thin double-sided tape under each pad and press them down.

To take the pickup off, unscrew the two upper wheels and lift the bar off. The pads stay on the bass.

> **Keep at least 1.5 mm** between every string and the bar. Magnets too close to the strings can make the pitch waver and shorten the sustain.

---

## Step 9: Connect, calibrate and test

### Plug in the pickup

1. - [ ] **USB unplugged.** Push the cable's header strip into board U1 so each of its pins is in a different row. Label each of the seven wired rows with its core's name.
2. - [ ] Jumper each core's row to where it belongs:

| Cable core | Jumper to |
|---|---|
| **B** | COIL-B |
| **E** | COIL-E |
| **A** | COIL-A |
| **D** | COIL-D |
| **G** | COIL-G (on board U2) |
| **COMMON** | a **VREF rail**. **Never GND** |
| **Shield** | a **GND rail** |

**✅ CHECK 7:** USB still unplugged. Multimeter on Ω, one probe on a VREF rail. Touch each COIL row in turn: each reads about **200–250 Ω**. Then plug in USB: all five out pins still read about 1.65 V.

### Calibrate

Do this where you normally play, with the bass, cable and computer set up the way you'll use them. Keep the breadboards on a cloth or in a plastic tub, away from metal and mains cables.

3. - [ ] In `Config.h`, set all five `READ_` lines back to `1` and upload. Then open the Serial Monitor (115200 baud).
4. - [ ] **Noise.** Mute all five strings with your forearm. Type `c` and keep muting for 4 seconds. The Teensy's orange light blinks **3 times** when it's saved. **5 blinks** means it was too noisy and nothing was saved (see Troubleshooting).
5. - [ ] **Strings.** Type `x`. The Serial Monitor asks for each string by name, starting with B. Keep the other strings muted and pluck the open string it asks for at medium strength, let it ring for a second, then mute it. Do all five when asked. This evens out the volume of the strings and teaches the Teensy how much each string leaks into its neighbours. Chords need this calibration.
6. - [ ] Type `s`. It should say **strings calibrated: yes**.

Your calibration is saved inside the Teensy and stays there when you unplug it.

### Test

7. - [ ] Type `n` and play. Every note should print with the right name. Try two strings at once.
8. - [ ] Bring GarageBand to the front, select your instrument track and play across all five strings.
9. - [ ] Press GarageBand's **Record** button and play. Double-click the recording afterwards to confirm that the notes were recorded as MIDI.

**✅ FINAL CHECK:** every string plays the right note, muted strings stay quiet, and there are no false or missed notes in 30 minutes of playing.

---

## Part 2: The control box

**Part 2 is optional.** It moves the electronics from the breadboards into a box that clamps onto the back of the bass. Within Part 2, the 5-pin **MIDI DIN** socket (Step 10) and the copper shielding (Step 13a) are also optional.

![The control box](3d/enclosure_slim.png)

Do the steps in order, and keep the breadboard version working until Step 13 passes, so you can compare against it. All parts are in table 6 of the shopping list.

---

## Step 10: Add the MIDI DIN output (optional)

**Optional.** Skip this step if you only use USB. The circuit is the two-resistor MIDI output that PJRC, the maker of the Teensy, recommends for 3.3 V boards. The firmware already sends every note out of Teensy pin 1 as well as over USB, so no firmware change is needed. No buffer chip or transistor is needed either.

**Find the pins.** On the back of the DIN socket the pin numbers are moulded next to each tag. Seen from the back, the order round the half-circle is:

```
        2            (2 is the middle one, at the top of the arc)
    4       5
  1           3
```

You use only pins **4, 2 and 5**. Pins 1 and 3 stay empty.

1. - [ ] **Attach leads to the socket.** Cut three 12–15 cm stranded wires (for example pin 4 red, pin 2 black, pin 5 yellow). Slide heat-shrink on, solder each to its tag, shrink it. Tin the far ends (or solder a header pin on each) so they push into the breadboard. Label them DIN 4, DIN 2, DIN 5.
2. - [ ] **Check the leads.** Use the continuity test: each wire connects only to its own socket hole (a straightened paper clip helps reach in from the front), and no two wires are connected.
3. - [ ] USB unplugged. On board TEENSY:
   - **10 Ω** from **Teensy pin 1** to an empty row. Plug **DIN 5** into that row.
   - **33 Ω (0.5 W)** from the **3V3 rail** to another empty row. Plug **DIN 4** into that row.
   - **DIN 2** into the **GND rail**.

```
Teensy pin 1 (TX1) ── 10 Ω ──────► DIN pin 5
3V3 ── 33 Ω (0.5 W) ─────────────► DIN pin 4
GND ─────────────────────────────► DIN pin 2
```

> **Never connect pin 1 to the socket without the 10 Ω**, not even to test. Keep the pin 1 wire away from the preamp inputs.

4. - [ ] **Test.** MIDI cable from the socket to a synth's (or a USB MIDI interface's) **MIDI IN**, not OUT or THRU. To confirm that the notes come through the DIN cable and not USB, power the Teensy from a phone charger or power bank instead of the computer. Play: the synth sounds. All notes go out on **MIDI channel 1** (set the synth to channel 1 or omni, or change `MIDI_CHANNEL` in `Config.h`).

**✅ CHECK 8:** notes arrive over the DIN cable with the Teensy on a phone charger, and the Serial Monitor (`n`) still shows clean notes over USB.

| Problem | Fix |
|---|---|
| Nothing arrives | Cable in the synth's MIDI OUT/THRU instead of IN. Or DIN 4 and DIN 5 are swapped (the most common mistake; it doesn't damage anything) |
| Lights flicker but no sound | The synth listens on another channel. Set it to 1 or omni |
| New false notes since adding it | The pin 1 wire is too close to the preamp inputs. Move it away |
| The 33 Ω gets warm | Wiring mistake: unplug and check. 3V3 must never reach GND through less than the 33 Ω |

---

## Step 11: Print the box and test-fit it

Print in PETG, textured plate, no supports, each file as it imports. All files are in `3d/stl/`. General settings are in the Reference at the end of this guide.

| File | Orientation | Settings |
|---|---|---|
| Box: `enclosure_slim_box.stl` | Open side up. The cable cleat stands on the plate beside the box | 0.20 mm, 3 walls, 20 % infill |
| Lids: `enclosure_slim_lid.stl` + `enclosure_slim_lid_raised.stl` | Flat face down, lip up | Same as the box |
| Pickup-cable clamp: `enclosure_slim_cable_clamp.stl` | Flat face down, groove up | 0.12 mm (sharper ribs), 100 % infill |
| Clamp, holder A: `enclosure_holder_a.stl` | Flat (body side) face down, serrations up | 0.20 mm, **5 walls, 40 % infill** |
| Clamp, holder B: `enclosure_holder_b.stl` | On its side: the L shape lies flat, the part stands 56 mm tall | 0.20 mm, **5 walls, 40 % infill**. Add a brim if the plate is cold |

1. - [ ] **Measure first.** The USB-C panel cable's body, just behind the flange: if it's thicker than 8.2 mm, the cut-out needs to be bigger (`usbp_cut_h`, see the Reference). Your USB and MIDI cables' diameters set the cleat (`cleat_usb_d`, `cleat_midi_d`, default 4.0 and 6.0 mm). The box and its cable clamp are made for a **4.2 mm** pickup cable: if yours is different, set `cable_d` in `enclosure_slim_parts.py` and make both again.
2. - [ ] **Test-fit, box empty.** USB-C body through its cut-out from outside, two M3×12 screws and nuts. DIN socket in its 16 mm hole, key at the top, nut on (lid off: the nut needs the full bay height). Push the pickup cable through the far end hole and into the clamp saddle. Check both lids drop in, the raised lid first. Sand any tight hole rather than forcing it.

**✅ CHECK 9:** every connector fits its hole and both lids close.

---

## Step 12: Move the preamp to perfboard

This is the same circuit as Step 4, soldered onto perfboard. Build and check one section at a time.

**Plan first.** Draw the 70 × 50 mm board on squared paper.

- The **Teensy** sits with its micro-USB socket at the **connector-bay end** of the board, centred in the board's 50 mm width, so the USB-C panel cable's micro-B plug reaches it.
- Nothing may stand more than **9.5 mm** above the board. Lay the 10 µF capacitor flat. Socketed chips (about 8–9.5 mm) fit; soldering the chips straight in saves height.
- Keep the five input points (where the pickup cores land) **short and away from the Teensy and from pin 1**. Run one solid ground wire along the board.

1. - [ ] **Teensy.** Solder it on its header pins with the black plastic spacer, as planned.
2. - [ ] **Power.** Solder the two DIP-14 sockets. Wire 3V3 to pin 4 and GND to pin 11 of each socket, with a 100 nF (104) right across pins 4 and 11.
3. - [ ] **Power check, no chips in, USB unplugged.** Test continuity between 3V3 and GND: there must be **none**. Plug in USB: 3V3 to GND reads about 3.3 V. Unplug.
4. - [ ] **VREF and the spare op-amps** on U2, exactly as Steps 4e and 4f: the two 10 kΩ and the 10 µF making MID, MID to pin 10, pin 9 to pin 8, 100 Ω from pin 8 to the VREF line. Pin 5 to VREF and 6 to 7; pin 12 to VREF and 13 to 14.
5. - [ ] **The five channels**, each the same circuit as Step 4g, with the same pins:

| String | Chip | **+** pin | **−** pin | **out** pin | Teensy pin |
|---|---|---|---|---|---|
| **E** | U1 | 3 | 2 | 1 | **14** (A0) |
| **A** | U1 | 5 | 6 | 7 | **15** (A1) |
| **D** | U1 | 10 | 9 | 8 | **16** (A2) |
| **G** | U2 | 3 | 2 | 1 | **17** (A3) |
| **B** | U1 | 12 | 13 | 14 | **18** (A4) |

   Each channel: 100 kΩ and 1 nF (102) side by side from out to −; 1 MΩ from + to VREF; 100 Ω from + to the channel's **COIL point**; 1 kΩ from out to the Teensy pin; 150 nF (154) from the Teensy pin to GND.
6. - [ ] **DIN (if you did Step 10).** Near the Teensy's pin 1 end, away from the inputs: 10 Ω from pin 1 to a pad for DIN 5, 33 Ω (0.5 W) from 3V3 to a pad for DIN 4, and a GND pad for DIN 2. You'll solder the socket's leads on in Step 13.
7. - [ ] **Inspect.** Look at every joint under a bright light (a zoomed phone camera helps) for solder bridges. Check that each Teensy pin 14–18 measures about 1 kΩ to its op-amp's out pin.
8. - [ ] **Chips in,** notch the right way. Plug in USB. All five out pins (U1 pins 1, 7, 8, 14 and U2 pin 1) read about **1.65 V**, and so does the VREF line.

**✅ CHECK 10:** there is no continuity between 3V3 and GND, VREF and all five out pins read about 1.65 V, and the Teensy still shows up and answers `h` in the Serial Monitor.

---

## Step 13: Assemble the control box

The picture shows the layout of the finished box. The small parts on the perfboard are shown in one layout that fits; yours can differ. For the connections, follow Step 12.

![Inside the control box](3d/control_box_inside.png)

### 13a. Box and clamp

1. - [ ] **Nuts for the clamp.** Inside the box, on the wall next to the MIDI socket, there are three small posts with a slot in the top. Drop an M3 nut into each, one corner down, and push it to the bottom with a small screwdriver. Hold it with a tiny drop of superglue at the edge, not in the thread.
2. - [ ] **Holder A.** Press the two M4 nuts into the hex pockets on its flat face, then stick felt over that face below the box line, covering the nuts. Hold it against the outside of the long wall with **three small holes** (the wall the MIDI socket is next to), top edges level, and fit three M3×10 machine screws **from outside** into the nuts. Their heads sink into holder A.
3. - [ ] Stick felt strips on the box floor and on top of holder B's foot.
4. - [ ] **Shielding (optional).** Line the inside walls and floor of the box, and the inside of both lids, with copper tape. Overlap the seams and dab solder across each. Join the lid linings to the box lining with a short flexible wire. Cover any copper the perfboard, Teensy or connector pins could touch with Kapton or electrical tape. You'll connect it to GND in 13d.

### 13b. Board and connectors

1. - [ ] Screw the perfboard onto the standoffs with four M2×4 self-tapping screws. They cut their own thread, so stop when snug.
2. - [ ] Fit the USB-C panel cable (two M3×12 and nuts). Loop the spare cable once or twice in the bay, hold it with a small cable tie, and plug the micro-B into the Teensy.
3. - [ ] DIN (if fitted): push the socket in from outside, key at the top, tighten its nut with the flats top and bottom. Solder DIN 4, DIN 5 and DIN 2 to their pads with a little slack.

### 13c. Bring in the pickup cable

The cable is held in three ways, so a pull is taken by the box and not by a solder joint: a ribbed **crimp clamp** grips the jacket, a **cable tie** round the jacket can't pass through the clamp, and a **heat-shrink sleeve** outside stops it bending sharply at the wall.

1. - [ ] Unplug the cable from the breadboard. Cut the header strip off the far end.
2. - [ ] Slide 30 mm of 6 mm heat-shrink onto the cable and shrink it so it will start right at the outside of the end wall.
3. - [ ] Push the free end in through the far end wall, about 10 cm.
4. - [ ] The jacket should end about 3 mm past the board side of the clamp, about **15 mm in from the inner face of the end wall**. Mark it there and remove the jacket beyond the mark. Twist the shield into one tail.
5. - [ ] Fit a small cable tie tight round the jacket just inside the clamp (board side), head turned to the side. Trim its tail.
6. - [ ] Pull the cable back until the tie touches the clamp. Fit the clamp bar and tighten its two M3×8 screws evenly: firm, not crushing.
7. - [ ] Solder the cores straight to the perfboard, each with a little slack: **B, E, A, D, G** to their channel's COIL point (the 100 Ω on the coil side), **COMMON to VREF**, **shield to GND**. Use your colour table from Step 7.
8. - [ ] **Pull test.** Hold the box and pull the cable firmly. Nothing inside should move.

### 13d. Check and close

1. - [ ] **Shield to ground.** If you lined the box with copper, solder one short wire from the lining to the same GND point as the cable shield. One point only.
2. - [ ] **Check before power.** At the board, each COIL point measures **200–250 Ω** to VREF, all within 10 %. There is no continuity between 3V3 and GND. The cable shield has continuity to GND but **not** to VREF.
3. - [ ] **Retest.** Plug in USB, run `c` (strings muted) and `x`, and play: notes in GarageBand over USB, and over the DIN cable if you fitted it.
4. - [ ] Lids on: the raised lid first, then the low lid (ten M3×10 countersunk screws).

**✅ CHECK 11:** the boxed unit passes the same tests as the breadboard version, plus DIN if fitted. You can now take the breadboards apart.

---

## Step 14: Fit the box to the bass and test

The box clamps to the edge of the body, on the **back** of the bass. Holder B is an L-shaped jaw: its foot hooks under the front face of the body and its leg slides up holder A. Matching serrations lock it once the two M4 screws are tight. It fits bodies **31 to 52 mm** thick.

1. - [ ] Put a towel down and lay the bass face down. Put the box on the back with holder A against the side of the body. Suggested position on the P7: the lower bout behind the bridge, low down, with the **USB and MIDI sockets towards the tail strap button**. The cables then hang down and away from you while you play. Holder A is a flat plate 90 mm wide, so choose the straightest stretch of edge you can.
2. - [ ] Fit holder B from outside: foot under the front face, leg over holder A, an M4×12 + washer through each slot into the nuts. Leave them loose.
3. - [ ] Push holder B up until the foot is snug against the front and the box presses onto the back. Let the serrations drop into the nearest notch and tighten both screws evenly: firm, not crushing (PETG creeps, and so can the finish under the felt).
4. - [ ] Try to rock the box by hand. It shouldn't move. Play for a few minutes to check that it isn't uncomfortable and doesn't catch the strap.
5. - [ ] **Cables.** Plug in, bring each cable round the corner of the box in a loose loop and press it into its channel in the cleat on the box's outside wall (USB in the lower channel, MIDI in the upper; the cleat is on the wall away from the clamp). A pull on the cable is then taken by the box, not the plug.
6. - [ ] The pickup may have moved, so run `c` (strings muted) and `x` again.

**✅ FINAL CHECK:** play for 30 minutes with the Serial Monitor open and `n` on. No notes when you're not playing, no missed notes, and no `sample overruns` that keep counting up.

**Taking the box off the bass.** Undo the three M3 screws near the top of holder A. The box lifts off, and the clamp stays on the bass, still set to the right height. Or loosen the two M4 screws to take everything off. Either way the lids stay closed. Do the M3 screws up snug, not hard: the nuts sit in plastic.

Check the clamp screws after the first few hours. PETG softens in heat, so don't leave the bass in a hot car with the box on. To use Velcro or Dual Lock instead of the clamp, take holder B off (two M4) and holder A off (three M3×10 from outside): the box floor is flat.

---

## Operation

Calibrating, changing the settings, modes and every Serial Monitor command are in **[USER_GUIDE.md](USER_GUIDE.md)**.

---

## Troubleshooting

| Problem | Try this |
|---|---|
| Teensy not found, or upload fails | Use a USB **data** cable (many are charge-only). Plug straight into the computer, not through a hub. Press the white button on the Teensy |
| No Teensy MIDI in GarageBand | *USB Type* wasn't **Serial + MIDI** when you uploaded. Set it and upload again |
| Notes print in the Serial Monitor, but GarageBand is silent | Select the track. It must be a **Software Instrument** track, not Audio. Check *Settings → Audio/MIDI* shows a MIDI input |
| An out pin reads 0 V or 3.3 V | A wiring mistake on that channel. Count the pins again from the notch |
| One string is dead | Measure that core to COMMON at the header (should be 200–250 Ω). A broken coil wire or a joint that let go in its solder hole |
| A string prints under the wrong name (e.g. plucking G shows B) | Two channels go to the wrong Teensy pins. It must be E 14, A 15, D 16, G 17, B 18 |
| Two strings always play together | Two solder blobs, wires or cable-core joints are touching. Find the short with the continuity test |
| Crackling or cutting out | A loose jumper on the breadboard (most common), or a poor solder joint inside the pickup |
| `c` gives 5 blinks | Too much noise. Check the shield goes to GND, keep wires short and twisted, move away from chargers and mains cables, run the laptop on battery |
| Notes you didn't play | Run `c` again where you're playing, or type `-` |
| Soft notes are missed | Type `+`. If everything is quiet in the `l` meter, raise the bar a little (wheels or shims) so the coils are closer to the strings (keep 1.5 mm clearance) |
| Everything is still too quiet | In `Config.h`, raise `INPUT_BOOST` (try 36 or 48) and upload again, then run `c` and `x` |
| The pitch wavers through the amp | The bar is too close to the strings. Lower it a little (wheels or shims) |
| Low notes feel slightly late | Normal. The Teensy has to hear at least one full wave of the note, and low B is slow. Close other audio apps, and listen on headphones from the computer |
| Magnet won't go into a bobbin | Don't force it. Raise `magnet_tol` in `3d/stl/generator/parts.py` from 0.5 to 0.6, make the STL again and reprint |
| One string is much noisier than the others | Swap its cable jumper with a neighbour's. If the noise moves, it's the coil or its joint. If it stays, it's that channel on the breadboard |

**To switch a string off** while you fix it, set its `READ_` line in `Config.h` to `0` (for example `#define READ_A 0`), upload, and run `c` and `x` again.

---

## Glossary

| Word | Meaning |
|---|---|
| **Bobbin** | The small printed spool that a coil is wound on |
| **Coil** | 1,700 turns of very thin wire around a magnet. One per string |
| **COMMON** | The shared connection that every coil's second lead goes to |
| **Bus wire** | The single bare 22 AWG wire along the front of the lid that links the five coils' COMMON leads |
| **Op-amp** | An amplifier circuit. Each MCP6004 chip has four |
| **VREF** | A steady 1.65 V, halfway between 0 and 3.3 V. The coils and channels work around it |
| **GND** | Ground, 0 V |
| **Row** | A line of 5 connected holes on a breadboard |
| **Rail** | A long line of connected holes along the edge of a breadboard |
| **COMMON junction** | The hole just past the G coil where the end of the bus wire and the one COMMON wire to the cable are soldered together |
| **Solder hole** | One of two small holes beside each coil, where the coil's lead is soldered to its cable core (back) or to the bus wire (front) |
| **Potting** | Soaking a coil in wax so its turns can't vibrate and pick up taps |
| **Tin** | Coat a wire or pad with a thin layer of solder before joining it |
| **MIDI** | The standard protocol for sending note data between music devices. It carries the note and its velocity, not audio |
| **Teensy** | The small computer board that turns string vibrations into MIDI notes |

---

## Reference

Background and design details. These are not needed to complete the steps.

### How the tracking works

Each coil's magnet magnetises the steel string above it. When the string vibrates it induces a small voltage in the coil, typically tens of millivolts. Each channel's op-amp buffers that signal, and the Teensy samples all five channels, averaging 4 ADC readings per sample and multiplying by `INPUT_BOOST` (24) in software.

The firmware removes DC from each channel, low-pass filters it to suit that string's range, and watches for a pluck. Once it sees one, it runs a YIN pitch detector every 2 ms on the audio since the pluck, and sends the note when the estimates agree. High notes trigger quickly; low notes take longer, because a pitch can't be measured until at least one full cycle has arrived, and one cycle of low B lasts 32 ms.

- **Octave check:** a coil near the bridge often hears the 2nd harmonic more strongly than the fundamental, so the firmware checks whether the signal really repeats at twice the detected period.
- **Crosstalk:** `x` calibration learns how much each string leaks into its neighbours and subtracts it. A gate also ignores "notes" that are just a quiet copy of a louder string.
- **Legato:** when the pitch moves, it re-measures using only the audio after the change, so a hammer-on from fret 5 to 7 doesn't produce a phantom fret 6.
- **Noise:** there's no hum-cancelling coil. The shielded cable, short wiring, the per-string filters and `c` calibration (which sets each string's trigger level above the noise where you play) keep hum out.

### The circuit

One channel (build five, one per string):

```
                                 100k
                           ┌────/\/\/\────┐
                           ├─────||───────┤  1 nF
                           │              │
                           └───|-\        │        1k
                               |  >───────┴──────/\/\/\────┬────► Teensy pin
  coil ───/\/\/\─────┬─────────|+/                         ═══ 150 nF
           100Ω      │         MCP6004                     │
                    1M                                    GND
                     │
  coil's other lead ── VREF (COMMON, shared by all five coils)
```

Each op-amp is a ×1 buffer. **Hardware gain isn't needed:** the firmware applies it (`INPUT_BOOST` in `Config.h`). Don't add a gain resistor. In earlier tests on a bass, the signal clipped with one and the notes tracked better without it. The 1 kΩ and 150 nF make a low-pass corner near 1 kHz before the ADC, while the highest fundamental (about 392 Hz) passes untouched. The coils return to VREF (1.65 V), not ground, which biases each input at mid-supply with no extra parts.

VREF:

```
 3V3 ──/\/\/\──┬──/\/\/\── GND
       10k     │   10k
               ├── 10 µF ── GND
               └──► U2 pin 10 (+)    U2 pin 9 (−) ── U2 pin 8 (out) ── 100Ω ──► VREF
```

Decouple each MCP6004 with 100 nF from pin 4 (3V3) to pin 11 (GND). Both run from the Teensy's 3.3 V pin.

| Op-amp | Job |
|---|---|
| U1 A, B, C, D (out pins 1, 7, 8, 14) | E, A, D, B strings |
| U2 A (out pin 1) | G string |
| U2 B, U2 D | Spares, tied off: + to VREF, − to out |
| U2 C (out pin 8) | VREF buffer |

### Teensy pins

| Teensy pin | Connects to |
|---|---|
| 14 / A0 | E channel |
| 15 / A1 | A channel |
| 16 / A2 | D channel |
| 17 / A3 | G channel |
| 18 / A4 | B channel |
| 1 (TX1) | 10 Ω → DIN pin 5 (optional MIDI DIN) |
| 3V3 | Op-amp power; VREF divider; 33 Ω (0.5 W) → DIN pin 4 |
| GND | Op-amp grounds; DIN pin 2; cable shield; copper lining |
| 2, 3, 4, 19, 20 | Leave empty. Not used by this build |

**Pickup cable order at the header strip:** 1 B, 2 E, 3 A, 4 D, 5 G, 6 COMMON (VREF), 7 shield (GND, at this end only).

**MIDI DIN:** the two-resistor circuit in Step 10 is PJRC's 3.3 V MIDI OUT and meets the MIDI spec. The Teensy pin carries the 5 mA loop current itself, which it handles easily. The buffer below is optional.

### Optional MIDI DIN buffer

Not needed for the MIDI DIN output to work, and not part of the tested build. It replaces the direct connection from Teensy pin 1 in Step 10, so that the transistor carries the MIDI current and a cable fault is less likely to damage the Teensy. The firmware stays the same.

| Qty | Extra part |
|---|---|
| 1 | SN74LVC1G06 on a breakout board |
| 1 | 2N3904 NPN transistor |
| 1 | 1 kΩ resistor |
| 1 | 100 kΩ resistor |
| 1 | 100 nF ceramic capacitor (104) |

```
Teensy pin 1 ──► SN74LVC1G06 A    Y ──► 2N3904 base
                                  2N3904 collector ── 10 Ω ──► DIN pin 5
                                  2N3904 emitter ──► GND
3V3 ── 33 Ω (0.5 W) ─────────────────────────────────────────► DIN pin 4
GND ─────────────────────────────────────────────────────────► DIN pin 2
```

- SN74LVC1G06 VCC to 3V3 and GND to GND, with the 100 nF capacitor across them.
- 100 kΩ from A to 3V3, and 1 kΩ from the 2N3904 base to 3V3.
- Use the buffer and transistor together. The transistor alone inverts the MIDI signal.
- Check the 2N3904 datasheet from your supplier for the pin order.
- The control box picture doesn't show these parts, so plan space for them on the perfboard.

### The pickup bar

- **Size:** 18.7 mm front to back (22.7 mm with the feet), about 106 mm long (about 131 mm with the foot ears). The roof follows a 9.5-inch fretboard radius, so the bar is 9.0 mm tall at B and G, 10.9 mm at E and D, and 11.5 mm at A. The roof is 0.72 mm thick over B, E, D and G, and 0.6 mm over A.
- **Coils:** 42 AWG, about 1,700 turns on a 12 mm bobbin, 4 × 6 mm N35 magnet core, about 200–250 Ω. Keep all five within 10 % of each other.
- **Feet:** each ear sits on an M3 screw standing up from a taped-on pad. Under the ear: nothing or slotted shims (low range, 0.4–5.9 mm above the body), or a lower thumbwheel (high range, 3.8–8.5 mm). An upper wheel clamps the ear. The pads and screws stay on the bass when you lift the bar off.
- **Interference:** the solder holes and thin wires add no noticeable noise; the coils pick up far more hum than the wiring. The main risk is a poor joint, which causes crackling or dropouts.
- The bass's own pickups and preamp aren't affected: BassMIDI's coils only listen and aren't connected to them.

### The control box

The box is 136.9 mm long, 64.4 mm wide and 17.9 mm tall (29.4 mm over the connector bay), plus the 8 mm cable cleat.

- **Connector bay (USB end):** the USB-C panel cable (13.6 × 8.6 mm cut-out, 6 mm above the floor, 46 mm in from the rim-side wall) and the Deltron 651-0500 DIN (16 mm hole with a 3.2 mm key slot, 12.5 mm above the floor, 13 mm in). 25 mm tall inside, for the DIN nut and the USB cable loop.
- **Low section:** the 70 × 50 mm perfboard on 2.0 mm standoffs, with about 9.5 mm of room above the board.
- **Far end wall:** the pickup cable comes in through a crimp clamp.
- **Clamp:** holder A screws to the rim-side wall, the long wall next to the MIDI socket; holder B is an L-shaped jaw with serrations that lock against holder A. Fits bodies 31–52 mm thick, in 1.5 mm steps. Three M3×10 screws go in from outside, into nuts held in the box wall, so the clamp comes off without opening the lids.
- **Cleat:** two snap-in ribbed channels on the wall opposite the clamp grip the USB (4.0 mm) and MIDI (6.0 mm) cables. Right-angle plugs are optional.

### Changing a dimension

The parts are made by Python scripts in `3d/stl/generator/` (Python 3 with numpy and matplotlib: `pip3 install numpy matplotlib`). Change the value at the top of the script, then run the command below from that folder. It takes a minute or two and writes the STLs into `3d/stl/`, already the right way up. If it reports a few `bad_edges`, let Bambu Studio repair the file when it offers to. Files that are already in `3d/stl/` get overwritten, so keep a copy if you want the standard size back.

| What | Where | Run |
|---|---|---|
| String spacing (`spacing`, 17.6), fretboard radius (`fb_radius`), bobbin fit in its bore (`tube_clear`, 0.1), cable diameter (`cable_d`, 4.2) | `enclosed_parts.py` | `python3 enclosed_parts.py lid base ears` · Feet: `python3 enclosed_parts.py feet shims` |
| Bobbins: magnet hole (`magnet_tol`, 0.5) | `parts.py` | `python3 parts.py .. pickup_bobbins pickup_bobbin_single` |
| USB-C cut-out (`usbp_cut_w`, `usbp_cut_h`), DIN position (`din_y`, `din_z`), cable cleat (`cleat_usb_d`, `cleat_midi_d`), lid fit (`fit`), clamp range | `enclosure_parts.py` | `python3 parts.py .. enclosure_slim_box enclosure_slim_lid enclosure_slim_lid_raised enclosure_holder_a enclosure_holder_b` |
| Box: pickup cable (`cable_d`, 4.2), crimp clamp grip (`cc_squeeze`, `cc_rib_h`), standoffs | `enclosure_slim_parts.py` | `python3 parts.py .. enclosure_slim_box enclosure_slim_lid enclosure_slim_lid_raised enclosure_slim_cable_clamp` |

**Leave the coil height (`coil_h`, 6.2) as it is.** The magnet, the wire channel and the ear screws are sized for it, and a lower lid would have holes in its top.

### Printing tips (Bambu P1S, PETG)

- Use the **Textured PEI plate**. Don't print PETG straight onto a smooth plate: it can bond hard enough to tear the surface. If a smooth plate is all you have, use glue stick.
- In Bambu Studio choose *Bambu Lab P1S 0.4 nozzle*, *Textured PEI Plate* and your PETG profile (*Bambu PETG HF / Basic* or *Generic PETG*). Leave temperatures and speeds at the profile's values. Keep the door and top glass closed.
- Import each STL as it is; it's already the right way up. Settings for each part are in Step 2 and Step 11.
- Wipe the plate with soap and water or isopropyl alcohol first, and watch the first layer.
- Let the plate cool fully, then flex it to pop the parts off.
- **Stringing:** small amounts are normal for PETG; trim them. Lots of stringing, popping or bubbles means wet filament: dry it.
- **Corners lifting:** clean the plate; add a brim (*Others → Brim type → Outer brim only*).
- **Bobbins print slowly:** that's correct, tiny layers need time to cool. Printing all 8 together helps.
- **Lid too tight on the box:** sand the lip lightly, or set `fit = 0.4` in `enclosure_parts.py` and reprint the lid.
- PETG softens in heat: don't leave the bass in a hot car or direct sun with the parts on it.
