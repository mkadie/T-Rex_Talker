# What is under which licence

The hardware and the firmware are both open source.

| Part | Folders and file types | Licence |
|---|---|---|
| Hardware | `hardware/` and `case/`: schematics (`.sch`), board layouts (`.brd`), EasyEDA projects (`.epro`), netlists (`.xlsx`), pin maps, CAD (`.f3z`, `.step`) and hardware notes. Also `custom_processor_description.md` | [CC BY-SA 3.0](LICENSE-HARDWARE.txt) |
| Firmware, software and everything else | All other folders and files, and the scripts in `hardware/tools/` | [MIT](LICENSE) |

The third-party material listed below keeps its own licence.

- **Hardware:** build it, change it, sell it. Give credit, and share changed design files under the same licence.
- **Firmware and software:** use it for anything, including commercially. Keep the copyright notice.

Hardware copyright (c) 2025-2026 Michael Kadie, except for the parts that come from Adafruit and others.
Source: <https://github.com/mkadie/T-Rex_Talker>

## The base board is adapted from the Adafruit Fruit Jam

`AssistiveBaseFruit JamCompatible` (`.sch` and `.brd`) is a changed version of the
[Adafruit Fruit Jam](https://github.com/adafruit/Adafruit-Fruit-Jam-PCB), designed by Limor Fried/Ladyada for
Adafruit Industries and published under Creative Commons Attribution/Share-Alike 3.0. Our version has parts removed,
moved and added. It is not made or endorsed by Adafruit.

Adafruit asks that the text of its README goes with any copy. It is in
[`hardware/ADAFRUIT-FRUIT-JAM-README.md`](hardware/ADAFRUIT-FRUIT-JAM-README.md).

## Third-party material

| Where | What | Licence or terms |
|---|---|---|
| `AssistiveBaseFruit JamCompatible` files | Adafruit Fruit Jam design | CC BY-SA 3.0 |
| Library parts inside the `.sch` and `.brd` files | SparkFun parts | CC BY-SA 3.0 or 4.0, as stated in the files |
| Library parts inside the `.sch` and `.brd` files | microBuilder parts | Public domain, as stated in the files |
| Library parts inside the `.sch`, `.brd` and `.epro` files | A SamacSys part, and Adafruit, Autodesk/EAGLE and EasyEDA library parts | Their owners' terms |
| `case/Pocket/` | 3D models of bought parts, such as connectors, a rotary encoder and resistors (EasyEDA models), shown for fit | Their owners' terms |
| `fruit_jam_720p/lib/adafruit_fruitjam/peripherals.py` | Adafruit library by Tim Cocks, changed here | MIT |
| `button_sounds/`, `menus/sounds/` and other voice files | English made with Google Text-to-Speech (gTTS), Thai made with poppop.ai | Those services' terms |

CircuitPython and its libraries are installed separately. They have their own licences.
