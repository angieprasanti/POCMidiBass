# Third-party notices

## csg.js

`3d/stl/generator/csg.py` is a Python port of [csg.js](https://github.com/evanw/csg.js), used under the MIT licence:

> Copyright (c) 2011 Evan Wallace (http://madebyevan.com/)
>
> Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

## Teensy libraries

This repository doesn't include any Teensy library code. When you compile the firmware, the Arduino IDE adds these from your Teensy installation:

- [Teensy core](https://github.com/PaulStoffregen/cores): mostly PJRC's MIT-style licence. `Stream` and `WString` are LGPL 2.1 or later.
- [EEPROM](https://github.com/PaulStoffregen/EEPROM): LGPL 2.1 or later.
- [Audio](https://github.com/PaulStoffregen/Audio): MIT-style. Only used if you choose the *Serial + MIDI + Audio* USB type.

If you share a compiled copy of the firmware, follow those licences too.
