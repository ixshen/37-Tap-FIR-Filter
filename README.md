# 37-Tap Symmetric FIR Filter — Python → C++ → Vitis HLS → Vivado

SEEL4673 DSP Architectures, Group Project 1 (UTM, Session 2026/2027-1).
Group members: Chan Jia Ming ; Joshua looi Kin-U ; Lim Wei Quan

A causal 37-tap Hamming-windowed bandpass FIR recovers a 10 MHz sine buried in
AWGN (sampled at 50 MSPS). The filter is designed in Python, re-implemented in
C++, synthesised with AMD Vitis HLS 2026.1 and implemented in Vivado 2026.1 on a
Kintex UltraScale+ `xcku3p-ffva676-3-e` at 100 MHz. Five hardware versions go
from a sequential floating-point baseline to a fully pipelined, symmetric,
fixed-point design.

## Requirements and final result (V4)

| Requirement | Target | V4 |
|---|---|---|
| Output SNR | > 20 dB | **22.71 dB** |
| Throughput | > 50 MSPS | **100 MSPS** (II = 1 @ 100 MHz) |
| Match vs Python golden output | ≤ 1e-5 | max error 7.5e-7, 0 / 1001 mismatches |
| Post-route timing @ 10 ns | met | WNS +3.158 ns, WHS +0.020 ns |

## Repository layout

```
python/      fir_design.py (Task 1 design + 147-candidate sweep), compare_outputs.py (Task 2 check),
             sine_gen.py (input generator, provided by the course lecturer, unmodified), results/
data/        signal_data.txt (noisy input), clean_data.txt (SNR reference only),
             coeffs.txt (37 coefficients), filtered_data.txt (Python golden output)
hls/         baseline, v1 … v4 — each has fir_filter.cpp (+ shared-identical header/testbench copies)
             and an hls_config.cfg using relative paths
vivado/      fir_clock.xdc (10 ns clock), make_viv_v1_v2.tcl (scripted Vivado flow)
reports/     hls/ (csim logs, csynth and cosim reports), vivado/ (routed timing, utilization, power)
benchmark/   gpp_bench.py / gpp_bench.cpp — CPU throughput of the same filter
figures/     time/frequency plots, tap sweep, Python-vs-C++ comparison
```

Only `fir_filter.cpp` differs between hardware versions; header, testbench and
data are identical so every version is checked against the same test.

## Hardware versions

| Version | Change | Latency | II | Throughput @100 MHz |
|---|---|---:|---:|---:|
| Baseline | Sequential float shift + MAC, no pragmas | 371 | 372 | 0.27 MSPS |
| V1 | History `ARRAY_PARTITION` + unrolled shift | 298 | 299 | 0.33 MSPS |
| V2 | `PIPELINE II=1`, 37 parallel products, balanced adder tree | 26 | 1 | 100 MSPS |
| V3 | V2 + coefficient symmetry (37 → 19 multipliers) | 26 | 1 | 100 MSPS |
| V4 | V3 with `ap_fixed` internal datapath, float interface | 4 | 1 | 100 MSPS |

### Vivado post-route results

| | Baseline | V1 | V2 | V3 | V4 |
|---|---:|---:|---:|---:|---:|
| WNS (ns) | +6.198 | +6.131 | +5.655 | +5.351 | +3.158 |
| LUT | 390 | 653 | 8,449 | 7,399 | 2,440 |
| FF | 512 | 2,810 | 13,116 | 11,256 | 2,090 |
| DSP48E2 | 5 | 5 | 183 | 129 | 30 |
| Total power (est.) | 0.486 W | 0.506 W | 0.872 W | 0.786 W | 0.591 W |

Power figures are vectorless Vivado estimates (confidence: Low). All five
versions meet the 10 ns clock after routing. Timing covers the internal 10 ns clock; external
I/O delays were not constrained and no physical board was used.

## How to run

**Python** (numpy, matplotlib):
```
cd python
python fir_design.py --data-dir ../data --output-dir out
```
`sine_gen.py` is *not* needed — rerunning it generates a new random noise
realisation and would invalidate all comparisons.

**Vitis HLS:** create an HLS component from `hls/<version>/hls_config.cfg`,
then run C Simulation → C Synthesis → C/RTL Co-simulation → Package.
(Paths in the configs are relative to the config file. The original project
used absolute Windows paths; adjust if your Vitis version resolves them differently.)

**Vivado:** add the packaged IP repository, create a block design with
`fir_filter`, make all ports external, create the HDL wrapper and add
`vivado/fir_clock.xdc`. For V1/V2, `vivado/make_viv_v1_v2.tcl` scripts this.

**CPU benchmark:**
```
cd benchmark
python gpp_bench.py
g++ -O2 -std=c++17 -I../hls/baseline gpp_bench.cpp ../hls/baseline/fir_filter.cpp -o gpp_bench && ./gpp_bench
```
