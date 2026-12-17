"""Correct TLV320DAC3100 clocking on the Fruit Jam: PLL from BCLK.

Why: adafruit_tlv320 in BCLK mode (mclk_freq = 0, as Fruit Jam Peripherals
sets it) loads PLL dividers meant for BCLK but leaves the PLL input mux on
MCLK -- a 15 MHz PWM. The PLL is then asked for ~2.3 GHz, runs wherever it
saturates, and the DAC ends up at ~28.6 kHz (measured) whatever the file's
rate. Every sound was resampled by dropping/repeating samples: aliasing and
grit on the 44.1 kHz phrases. See docs/audio-tuning-2026-12-16.md.

Here the PLL is fed from BCLK (16-bit stereo I2S: BCLK = 32 * fs), so the
DAC runs locked to the stream at exactly the file's rate. Dividers are
searched per rate within the datasheet limits. Rates whose BCLK is too slow
for the PLL (8 kHz) fall back to the library's 15 MHz MCLK mode.
"""

_BITS_PER_FRAME = 32
_RES_CLASS = 8          # PRB_P1


def _search(fs):
    """(P, R, J, NDAC, MDAC, DOSR) for PLL-from-BCLK at fs, or None."""
    bclk = fs * _BITS_PER_FRAME
    best = None
    for p in (1, 2):
        if not 512_000 <= bclk / p <= 20_000_000:
            continue
        for r in range(1, 5):
            for j in range(4, 64):
                pll = bclk * r * j / p
                if not 80e6 <= pll <= 110e6:
                    continue
                for dosr in range(256, 7, -8):
                    mod = fs * dosr
                    if not 2.8e6 <= mod <= 6.2e6:
                        continue
                    nm = pll / mod
                    if abs(nm - round(nm)) > 1e-6:
                        continue
                    nm = int(round(nm))
                    for mdac in range(1, 129):
                        if nm % mdac:
                            continue
                        ndac = nm // mdac
                        if not 1 <= ndac <= 128:
                            continue
                        if pll / ndac > 48e6:            # DAC_CLK limit
                            continue
                        if mdac * dosr < 32 * _RES_CLASS:
                            continue
                        cand = (p, r, j, ndac, mdac, dosr)
                        # Prefer high DOSR (better filtering), then lower PLL.
                        key = (dosr, -pll)
                        if best is None or key > best[0]:
                            best = (key, cand)
    return best[1] if best else None


class CodecClock:
    """Sets the DAC clocks for each new sample rate."""

    def __init__(self, dac):
        self._dac = dac
        self._dev = dac._device
        self._rate = None
        self._cache = {}

    def _w(self, reg, val):
        with self._dev as dev:
            dev.write(bytes([0x00, 0x00]))
            dev.write(bytes([reg, val]))

    def _r(self, reg):
        buf = bytearray(1)
        with self._dev as dev:
            dev.write(bytes([0x00, 0x00]))
            dev.write_then_readinto(bytes([reg]), buf)
        return buf[0]

    def set_rate(self, fs):
        """Clock the DAC for fs. Returns True if anything changed."""
        fs = int(fs)
        if fs == self._rate:
            return False
        if fs not in self._cache:
            self._cache[fs] = _search(fs)
        cfg = self._cache[fs]
        if cfg is None:
            # BCLK too slow for the PLL (8 kHz): the library's MCLK mode
            # (15 MHz PWM on I2S_MCLK) is a valid configuration there.
            self._dac.mclk_freq = 15_000_000
            self._dac.configure_clocks(sample_rate=fs, bit_depth=16)
            self._dac.mclk_freq = 0
            self._rate = fs
            print("Codec: {} Hz via MCLK".format(fs))
            return True
        p, r, j, ndac, mdac, dosr = cfg
        import time
        self._w(11, ndac & 0x7F)                 # NDAC off while changing
        self._w(12, mdac & 0x7F)                 # MDAC off
        self._w(5, ((p & 7) << 4) | (r & 0x0F))  # PLL off, P, R
        self._w(4, 0x07)                         # PLL_CLKIN=BCLK, CODEC_CLKIN=PLL
        self._w(6, j)
        self._w(7, 0)
        self._w(8, 0)
        self._w(13, (dosr >> 8) & 0x03)
        self._w(14, dosr & 0xFF)
        self._w(5, 0x80 | ((p & 7) << 4) | (r & 0x0F))   # PLL on
        time.sleep(0.01)                         # PLL lock
        self._w(11, 0x80 | (ndac & 0x7F))
        self._w(12, 0x80 | (mdac & 0x7F))
        self._rate = fs
        print("Codec: {} Hz, PLL from BCLK P={} R={} J={} NDAC={} MDAC={} DOSR={}"
              .format(fs, p, r, j, ndac, mdac, dosr))
        return True
