# Talker V2 boards (October 2025)

These boards are the second hardware release of the T-Rex Talker, kept here for reference. **To build a Talker, use the V3 boards** in
[`../boards-routed-2026-12-05/`](../boards-routed-2026-12-05/). We made a lot of improvements between V2 and V3.

| File | What it is |
|---|---|
| `T-Rex-Talker-V2-base.epro` | Base board, marked "V 2.0 2025/10/8": schematic and board layout |
| `T-Rex-Talker-V2-daughterboard.epro` | Daughterboard for the screen, rotary encoder and speakers. It is marked "V 1.0 2025/7/8" because it was the first version of that board |

These are EasyEDA Pro project files. Import them into [EasyEDA Pro](https://pro.easyeda.com) to open them. Both boards are
56.1 x 76.2 mm with two copper layers.

## What changed in V3

| | V2 | V3 |
|---|---|---|
| Processor | Raspberry Pi Pico 2 module soldered onto the base board | RP2350B chip on the base board, with 16 MB flash |
| Sound | MAX98357A speaker amplifier | TLV320DAC3100 audio chip, with a headphone jack |
| USB | The Pico's own connector | USB-C on the base board |
| Add-ons | Pin headers | Pin headers, a STEMMA QT connector and a debug connector |
| Copper layers | 2 | 4 |
| Base board size | 56.1 x 76.2 mm | 54.0 x 85.7 mm |
| Based on | Our own board around a Pico | Adafruit Fruit Jam |
| Design files | EasyEDA Pro (`.epro`) | EAGLE (`.sch` and `.brd`) |

Both versions have extra PSRAM memory, a microSD slot and a battery charger (on the daughterboard in V3). The V2 base
also has a motion sensor (LSM6DSL) and a battery gauge (BQ27220), which the V3 boards do not have.

"V2" here means the hardware release, not version 2.0 of the software.

Licence: [CC BY-SA 3.0](../../LICENSE-HARDWARE.txt). Library parts keep their owners' terms; see
[NOTICE.md](../../NOTICE.md).
