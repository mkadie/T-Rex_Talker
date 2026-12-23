> **Unreviewed ADHD slop / Brain Dump post AI assistant pass**

# Power measurements — CLONE_18 bench unit (2026-12-16)

Unit: Fruit Jam clone, UID 62AB3604F4D0B8E6, `variant = FRUITJAM_CLONE_18`,
stock Adafruit CircuitPython 11.0.0-alpha.2 (has `alarm`, incl. deep sleep).
No battery fitted. Meter: inline USB-C tester on the 5 V USB feed, read by
webcam; resolution 10 mA. USB data connected (CircuitPython only *simulates*
deep sleep then), so these are A/B numbers, not battery-lead sleep current.

## Pin map (step 0), verified on the bench
| Signal | Pin | Notes |
|---|---|---|
| Rail enable (3V3_SWITCHED) | D10 = GPIO10 | **active HIGH**, external **pull-UP**: released = rail ON |
| Encoder button | BUTTON1 = GPIO0 | high at rest, OK as a PinAlarm |
| Encoder A/B | D8/D9 = GPIO8/9 | read low with no pull: not used for wake |
| A4 (GPIO44) | — | does not switch the rail on this unit |

## A/B results (5 V USB)
| State | Current |
|---|---|
| Awake, menu shown, codec up | 0.13–0.15 A |
| Rail off, 150 MHz | 0.04 A |
| Rail off, 24 MHz, display bus still alive (old software idle) | 0.03–0.04 A |
| Rail off, 24 MHz, display released + LCD lines LOW (new software idle) | **0.00 A (<10 mA)** |
| Rail off, 24 MHz, LCD CS/DC/RST driven HIGH | 0.03 A (back-feed into the dead panel) |
| PERIPH_RESET low vs high | no difference at 10 mA resolution |
| Light sleep on USB, rail off | 0.04 A (no gain over the poll at 150 MHz) |
| Simulated deep sleep (pins reset after code ends) | 0.13 A — **rail back ON via D10 pull-up** |

## Consequences
- Software idle now parks the display (release + lines low) before the rail
  is cut: ~30–40 mA less while asleep. Wake rebuilds the panel in place.
- Real deep sleep is implemented (`sleep_mode = deep`) but refused on
  CLONE_18 (`full_power_pull = "up"`): every pin is reset before deep sleep,
  so the pull-up would switch the rail (~90 mA) on for the whole sleep.
  Fix: make R22 a pull-down or remove it (the TPS22917 pulls ON low itself),
  then set `full_power_pull = "down"` and `sleep_mode = "deep"`.
- Still to measure: battery-lead sleep current with a sub-mA meter and USB
  data disconnected; PERIPH_RESET low vs release at µA level.
