"""Condensed version of fir_design.py for the report appendix.
Designs the 37-tap Hamming bandpass FIR, verifies SNR and exports coeffs.txt.
Full version (plots, CSV/JSON outputs, extra checks): python/fir_design.py.
Dependencies: numpy only."""
import numpy as np

FS, F0, NOISE_STD = 50e6, 10e6, 0.2          # sampling rate, tone, AWGN std
TAP_COUNTS = range(5, 102, 2)                # odd lengths only (integer delay)
HALF_BWS = (0.5e6, 1.0e6, 1.5e6)             # passband half-widths swept

def snr_db(y, ref):                          # same definition as sine_gen.py
    return 10 * np.log10(np.mean(ref**2) / np.mean((y - ref)**2))

def design_bandpass(taps, lo, hi):
    """Windowed-sinc bandpass (Hamming), unity gain at 10 MHz."""
    m = np.arange(taps) - (taps - 1) // 2
    h = 2*hi/FS*np.sinc(2*hi/FS*m) - 2*lo/FS*np.sinc(2*lo/FS*m)
    h *= np.hamming(taps)
    return h / np.sum(h * np.cos(2*np.pi*F0/FS*m))

def fir_stream(x, h):
    """Serial FIR: one sample in, one sample out (same structure as C++)."""
    hist, y = np.zeros(len(h)), np.zeros(len(x))
    for n, s in enumerate(x):
        hist[1:] = hist[:-1]; hist[0] = s
        y[n] = np.dot(h, hist)
    return y

clean = np.loadtxt("clean_data.txt")        # produced by sine_gen.py (unchanged)
noisy = np.loadtxt("signal_data.txt")
D_MAX = (max(TAP_COUNTS) - 1) // 2
start, stop = D_MAX, len(clean) - D_MAX      # common interval for all candidates

# 1. Sweep 147 candidates; expected SNR from the AWGN noise gain sum(h^2).
candidates = []
for bw in HALF_BWS:
    for taps in TAP_COUNTS:
        h, d = design_bandpass(taps, F0 - bw, F0 + bw), (taps - 1) // 2
        y = np.convolve(noisy, h)[:len(noisy)]
        measured = snr_db(y[start+d:stop+d], clean[start:stop])
        expected = 10*np.log10(0.5 / (NOISE_STD**2 * np.sum(h**2)))
        if measured > 20 and expected >= 22:  # 20 dB requirement + 2 dB margin
            candidates.append((taps, np.sum(h**2), bw))

# 2. Pick the fewest taps (then lowest noise gain) and export coefficients.
taps, _, bw = min(candidates)
h = design_bandpass(taps, F0 - bw, F0 + bw)
np.savetxt("coeffs.txt", h, fmt="%.17g")
h = np.loadtxt("coeffs.txt")

# 3. Verify with the serial filter, after the (taps-1)/2 group delay.
d = (taps - 1) // 2
y = fir_stream(noisy, h)
np.savetxt("filtered_data.txt", y, fmt="%.17g")
assert np.allclose(h, h[::-1])               # symmetric -> linear phase
snr = snr_db(y[taps-1:], clean[d:len(clean)-d])
print(f"Selected {taps} taps, band {(F0-bw)/1e6:g}-{(F0+bw)/1e6:g} MHz, delay {d} samples")
print(f"Input SNR {snr_db(noisy, clean):.4f} dB -> output SNR {snr:.4f} dB "
      f"({'PASS' if snr > 20 else 'FAIL'})")
