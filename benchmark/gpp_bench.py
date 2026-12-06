"""GPP throughput benchmark for the 37-tap FIR (Python).
Run from this folder:  python gpp_bench.py
Measures processing time only (file I/O excluded)."""
import time, statistics
import numpy as np

x = np.loadtxt("../data/signal_data.txt")
clean = np.loadtxt("../data/clean_data.txt")
h = np.loadtxt("../data/coeffs.txt")
N, T, D = len(x), len(h), (len(h) - 1) // 2

def fir_serial(samples):
    """Serial, one sample in / one sample out (same structure as fir_filter())."""
    hist = [0.0] * T
    hl = h.tolist()
    out = []
    for s in samples:
        hist.insert(0, s); hist.pop()
        acc = 0.0
        for k in range(T):
            acc += hl[k] * hist[k]
        out.append(acc)
    return out

def snr(y):
    yc, cc = np.asarray(y)[T-1:], clean[T-1-D:N-D]
    return 10*np.log10(np.sum(cc**2) / np.sum((yc-cc)**2))

def bench(fn, reps, runs=7):
    ts = []
    for _ in range(runs):
        t0 = time.perf_counter()
        for _ in range(reps): y = fn()
        ts.append((time.perf_counter() - t0) / reps)
    return statistics.median(ts), y

xs = x.tolist()
t_ser, y_ser = bench(lambda: fir_serial(xs), 5)
t_vec, y_vec = bench(lambda: np.convolve(x, h)[:N], 2000)

for name, t, y in [("Python serial loop", t_ser, y_ser), ("NumPy convolve (block)", t_vec, y_vec)]:
    print(f"{name:24s}: {t*1e6:10.2f} us / {N} samples | {N/t/1e6:8.4f} MSPS | "
          f"{t/N*1e9:9.2f} ns/sample | SNR {snr(y):.4f} dB")
