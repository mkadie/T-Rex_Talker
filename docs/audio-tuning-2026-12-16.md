> **Unreviewed ADHD slop / Brain Dump post AI assistant pass**

# Audio tuning — CLONE_18 bench unit (2026-12-16)

Method: the talker played swept sines, tones and speech from the REPL
(and later through the real `AudioPlayer`); two bench mics recorded at
48 kHz (USB condenser + RØDE VideoMic NTG, ~30 cm). Analysis: sweep
deconvolution (1/6-octave), tone THD, speech loudness (A-weighted, active
speech only) and speech SNDR (signal vs. whatever a 600-tap linear FIR
from the source cannot explain: distortion + noise + late reverb).

## 1. Codec clocking bug (biggest fix)
`adafruit_tlv320` in BCLK mode (Fruit Jam Peripherals sets mclk_freq = 0)
loads PLL dividers for BCLK (P=1 R=4 J=38 NDAC=19 MDAC=1 DOSR=256 at
22.05 kHz) but leaves the PLL input mux (page 0 reg 4) on **MCLK**, a
15 MHz PWM. The PLL is asked for ~2.3 GHz and saturates; the DAC ran at
**~28.6 kHz** (measured from where a known biquad notch landed) whatever
the file's rate, so every sound was resampled by dropping/repeating
samples.

| Test (44.1 kHz file: 3 kHz + 15 kHz tones) | at boot (old) | `codec_clock` |
|---|---|---|
| 15 kHz reproduced | no (83 dB, floor) | yes (132 dB) |
| false tone at 7.05 kHz (alias) | **152 dB** (above the 3 kHz tone) | 83 dB (floor) |
| notch designed at 2.5 kHz lands at | 1.62 kHz | 2.52 kHz |

Fix: `codec_clock.py` runs the PLL from BCLK with dividers searched per
file rate (16/22.05/24/32/44.1/48 kHz; 8 and 11.025 kHz fall back to the
library's MCLK mode). The DAC then has no clock between sounds, and the
PLL relocking clicked (~-9 dB re speech peak); fixed by switching the
speaker amp on 20 ms after the stream starts and off before it stops
(AudioPlayer.play and the emergency fast path). No isolated clicks remain,
including the first sound after a sleep/wake.

## 2. Speaker response
Relative to 1 kHz (mean of both mics, sweep): -12..-14 dB at 500-700 Hz,
**+16..+19 dB at 1.6-2.0 kHz** (driver/cabinet resonance), +5..+9 dB
plateau 2.5-6 kHz, rising above 6 kHz.

## 3. Overload
1 kHz tone at -16 dBFS digital: THD 115% (NTG) / 28% (cond) at
speaker_gain 24 — the old setting; 13% / 6.5% at gain 18. 700 Hz
overloads at any useful level. A high-pass at 800 Hz took 1 kHz THD at
gain 18 from 32% to 10%.

## 4. EQ (codec biquads, `codec_eq.py`, per-rate)
Coefficients verified on the bench: designed -18 dB notch measured -17.5
to -18 dB at the designed frequency. Deep fit (HP 450, -15 dB @ 1.75 kHz,
+3 @ 926) flattened 800 Hz-7 kHz from 5.1 to 2.0 dB rms, but cost
14 dB of loudness. Shipped (gentler):
`[("hp",800,0,.707), ("peak",1780,-8,1.95), ("hs",5500,-3,.7)]`

## 5. Level choice — speech (NTG, A-weighted)
| Setting | Loudness | Speech SNDR |
|---|---|---|
| old: dac -10, gain 24, no EQ, broken clock | -12.0 dBA | 9.9 dB |
| clock fix only | -11.7 | 10.7 |
| EQ, dac 0, gain 18 (loud option) | -13.8 | 11.3 |
| **EQ, dac -4, gain 18 (shipped)** | **-16.2** | **15.0** |
| deep EQ, dac -10, gain 18 | -26.0 | 18.1 |

Through the real app the shipped setting measured -16.1 dBA / 15.1 dB.
For more volume: `dac_volume = 0` in config.txt (same EQ). All three
(`dac_volume`, `speaker_gain`, `speaker_eq_enabled`, `codec_clock_fix`)
can be set in config.txt for A/B.

## 6. Second unit (FRUITJAM_CLONE_18_A4, UID 21F5C34F3D14325B, CP 10.1.4)
Same levels and EQ in its profile. Speech through the real app, same mics:

| | Loudness (NTG) | SNDR (NTG) | SNDR (cond) |
|---|---|---|---|
| before (685e55f code, -10/24) | -11.1 dBA | 10.2 dB | 5.9 dB |
| after | -15.1 dBA | 17.1 dB | 7.0 dB |

No isolated clicks in normal playback or the emergency path.

Not checked: headphone route (EQ is bypassed there), by-ear listening.
