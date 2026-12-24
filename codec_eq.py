"""Speaker EQ for the TLV320DAC3100 (Fruit Jam): biquads in the codec.

The codec runs its DAC through programmable biquads (processing block
PRB_P1: three per channel, A-C on page 8). This module designs them on the
device (RBJ cookbook) and loads them with the codec's adaptive double
buffer, so the EQ can change between sounds while the DAC is running.

The filters run at the DAC's sample rate, and that follows each file's rate
(44.1 kHz phrases, 24 kHz emergency, 22.05 kHz WAVs), so the coefficients
are recomputed for every new rate -- a few dozen I2C bytes, cached per rate.

Coefficient format (TLV320 family, 1.15 two's complement, MSB first):
    H(z) = (N0 + 2*N1 z^-1 + N2 z^-2) / (32768 - 2*D1 z^-1 - D2 z^-2)
so N1 and D1 are stored halved and D1/D2 negated against the usual
a1/a2 form. Checked on the bench against measured notches.

Bands are tuples (kind, freq_hz, gain_db, q):
    ("hp", f, 0, q)   high-pass       ("lp", f, 0, q)  low-pass
    ("peak", f, g, q) peaking EQ      ("hs", f, g, q)  high shelf
    ("ls", f, g, q)   low shelf
"""

import math

_PAGE_COEF = 8
_LEFT_BASE = (2, 12, 22, 32, 42, 52)        # biquads A-F, left channel
_RIGHT_BASE = (66, 76, 86, 96, 106, 116)    # biquads A-F, right channel
_N_BIQUADS = 3                              # PRB_P1 (the codec default)


def design(kind, f0, gain_db, q, fs):
    """RBJ biquad -> normalised (b0, b1, b2, a1, a2)."""
    a = 10 ** (gain_db / 40.0)
    w0 = 2 * math.pi * f0 / fs
    cw, sw = math.cos(w0), math.sin(w0)
    alpha = sw / (2 * q)
    if kind == "hp":
        b0, b1, b2 = (1 + cw) / 2, -(1 + cw), (1 + cw) / 2
        a0, a1, a2 = 1 + alpha, -2 * cw, 1 - alpha
    elif kind == "lp":
        b0, b1, b2 = (1 - cw) / 2, 1 - cw, (1 - cw) / 2
        a0, a1, a2 = 1 + alpha, -2 * cw, 1 - alpha
    elif kind == "peak":
        b0, b1, b2 = 1 + alpha * a, -2 * cw, 1 - alpha * a
        a0, a1, a2 = 1 + alpha / a, -2 * cw, 1 - alpha / a
    elif kind in ("hs", "ls"):
        sa = 2 * math.sqrt(a) * alpha
        if kind == "hs":
            b0 = a * ((a + 1) + (a - 1) * cw + sa)
            b1 = -2 * a * ((a - 1) + (a + 1) * cw)
            b2 = a * ((a + 1) + (a - 1) * cw - sa)
            a0 = (a + 1) - (a - 1) * cw + sa
            a1 = 2 * ((a - 1) - (a + 1) * cw)
            a2 = (a + 1) - (a - 1) * cw - sa
        else:
            b0 = a * ((a + 1) - (a - 1) * cw + sa)
            b1 = 2 * a * ((a - 1) - (a + 1) * cw)
            b2 = a * ((a + 1) - (a - 1) * cw - sa)
            a0 = (a + 1) + (a - 1) * cw + sa
            a1 = -2 * ((a - 1) + (a + 1) * cw)
            a2 = (a + 1) + (a - 1) * cw - sa
    else:
        raise ValueError("unknown band kind: {}".format(kind))
    return (b0 / a0, b1 / a0, b2 / a0, a1 / a0, a2 / a0)


def _q15(v):
    i = int(round(v * 32768))
    return max(-32768, min(32767, i)) & 0xFFFF


def to_registers(bq):
    """(b0, b1, b2, a1, a2) -> 10 register bytes, N0 N1 N2 D1 D2."""
    b0, b1, b2, a1, a2 = bq
    # Numerator must fit 1.15: scale down if any |b| would overflow and
    # say so (the loss is applied as plain attenuation).
    words = (_q15(b0), _q15(b1 / 2), _q15(b2), _q15(-a1 / 2), _q15(-a2))
    out = []
    for w in words:
        out += [(w >> 8) & 0xFF, w & 0xFF]
    return out


def coefficients(bands, fs):
    """Register bytes for up to three biquads (the rest pass through)."""
    regs = []
    headroom = 1.0
    for band in bands[:_N_BIQUADS]:
        bq = design(band[0], band[1], band[2], band[3], fs)
        peak = max(abs(bq[0]), abs(bq[1]) / 2, abs(bq[2]))
        if peak > 0.9999:                  # keep the numerator in range
            s = 0.9999 / peak
            headroom *= s
            bq = (bq[0] * s, bq[1] * s, bq[2] * s, bq[3], bq[4])
        regs.append(to_registers(bq))
    while len(regs) < _N_BIQUADS:
        regs.append([0x7F, 0xFF] + [0] * 8)   # pass-through
    return regs, headroom


class CodecEQ:
    """Loads speaker EQ into the TLV320DAC3100 behind Fruit Jam Peripherals."""

    def __init__(self, dac, bands):
        self._dev = dac._device
        self._bands = list(bands or [])
        self._cache = {}
        self._rate = None

    def _write(self, page, reg, data):
        with self._dev as dev:
            dev.write(bytes([0x00, page]))
            dev.write(bytes([reg] + list(data)))
            dev.write(bytes([0x00, 0x00]))   # leave page 0 selected

    def _read(self, page, reg, n=1):
        buf = bytearray(n)
        with self._dev as dev:
            dev.write(bytes([0x00, page]))
            dev.write_then_readinto(bytes([reg]), buf)
            dev.write(bytes([0x00, 0x00]))
        return buf

    def _load_buffer(self, regs):
        for k, r in enumerate(regs):
            self._write(_PAGE_COEF, _LEFT_BASE[k], r)
            self._write(_PAGE_COEF, _RIGHT_BASE[k], r)

    def apply(self, fs):
        """Program the EQ for sample rate fs. Cheap if fs is unchanged."""
        fs = int(fs)
        if fs == self._rate:
            return False
        if fs not in self._cache:
            self._cache[fs] = coefficients(self._bands, fs)
        regs, headroom = self._cache[fs]
        import time
        # Adaptive mode: writes land in the buffer the DAC is not using;
        # switch, then write the same set into the other buffer so both
        # agree (the DAC may be powered or not -- this works either way).
        ctl = self._read(_PAGE_COEF, 1)[0]
        self._write(_PAGE_COEF, 1, [ctl | 0x04])
        self._load_buffer(regs)
        self._write(_PAGE_COEF, 1, [(ctl | 0x04) | 0x01])
        # The switch happens on the next DAC sample; with the PLL on BCLK
        # and no stream yet it stays pending until playback starts, and the
        # second write below still lands in the buffer that becomes active.
        for _ in range(5):
            if not self._read(_PAGE_COEF, 1)[0] & 0x01:
                break
            time.sleep(0.002)
        self._load_buffer(regs)
        self._rate = fs
        return True

    def bypass(self):
        """All biquads pass-through (A/B testing)."""
        saved = self._bands
        self._bands = []
        self._rate = None
        self._cache.pop(-1, None)
        regs, _ = coefficients([], 1)
        ctl = self._read(_PAGE_COEF, 1)[0] | 0x04
        self._write(_PAGE_COEF, 1, [ctl])
        self._load_buffer(regs)
        self._write(_PAGE_COEF, 1, [ctl | 0x01])
        import time
        time.sleep(0.01)
        self._load_buffer(regs)
        self._bands = saved
