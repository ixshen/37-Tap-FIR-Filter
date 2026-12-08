# 37-Tap Symmetric FIR Filter — Python → C++ → Vitis HLS → Vivado

SEEL4673 DSP Architectures, Group Project 1 (UTM, Session 2026/2027-1).
Group members: Chan Jia Ming ; Joshua looi Kin-U ; Lim Wei Quan

A causal 37-tap Hamming-windowed bandpass FIR recovers a 10 MHz sine buried in
AWGN (sampled at 50 MSPS). The filter is designed in Python, re-implemented in
C++, synthesised with AMD Vitis HLS 2026.1 and implemented in Vivado 2026.1 on a
Kintex UltraScale+ `xcku3p-ffva676-3-e`. Six hardware versions go from a
sequential floating-point baseline (100 MHz) to a DSP-shared, symmetric,
fixed-point design (V5, 208.33 MHz) that meets the target with only 5 DSP slices.

## Requirements and final result (V5)

| Requirement | Target | V5 |
|---|---|---|
| Output SNR | > 20 dB | **22.71 dB** |
| Throughput | > 50 MSPS | **52.08 MSPS** (II = 4 @ 208.33 MHz) |
| Match vs Python golden output | ≤ 5e-4 (16-bit fixed point) | max error 2.9e-4, 0 / 1001 mismatches |
| Post-route timing @ 4.8 ns | met | WNS +2.194 ns, WHS +0.033 ns |
| Resources (post-route) | minimise | 636 LUT, 1,051 FF, **5 DSP**, 0 BRAM |

V4 (II = 1, 100 MSPS @ 100 MHz, 30 DSP) is kept as the fastest version.

## Repository layout

```
python/      fir_design.py (Task 1 design + 147-candidate sweep), fir_design_appendix.py (59-line
             condensed version for the report), compare_outputs.py (Task 2 check),
             sine_gen.py (input generator, provided by the course lecturer, unmodified), results/
data/        signal_data.txt (noisy input), clean_data.txt (SNR reference only),
             coeffs.txt (37 coefficients), filtered_data.txt (Python golden output)
hls/         baseline, v1 … v5 — each has fir_filter.cpp (+ header/testbench copies)
             and an hls_config.cfg using relative paths
vivado/      fir_clock.xdc (10 ns clock), fir_clock_v5.xdc (4.8 ns clock, V5),
             make_viv_v1_v2.tcl (scripted Vivado flow)
reports/     hls/ (csim logs, csynth and cosim reports), vivado/ (routed timing, utilization, power)
benchmark/   gpp_bench.py / gpp_bench.cpp — CPU throughput of the same filter
figures/     time/frequency plots, tap sweep, Python-vs-C++ comparison, v5_screenshots/
```

For baseline–V4 only `fir_filter.cpp` differs; header, testbench and data are
identical. V5 also changes the header (16-bit `ap_fixed` ports), the coefficient
file (19-value half table) and the testbench tolerance (5e-4); the data are unchanged.

## Hardware versions

| Version | Change | Latency | II | Throughput |
|---|---|---:|---:|---:|
| Baseline | Sequential float shift + MAC, no pragmas | 371 | 372 | 0.27 MSPS |
| V1 | History `ARRAY_PARTITION` + unrolled shift | 298 | 299 | 0.33 MSPS |
| V2 | `PIPELINE II=1`, 37 parallel products, balanced adder tree | 26 | 1 | 100 MSPS |
| V3 | V2 + coefficient symmetry (37 → 19 multipliers) | 26 | 1 | 100 MSPS |
| V4 | V3 with `ap_fixed` internal datapath, float interface | 4 | 1 | 100 MSPS |
| V5 | 16-bit DSP-fitted widths; 19 taps time-multiplexed on 5 shared DSPs (`ALLOCATION`), 4.8 ns clock | 8 | 4 | 52.08 MSPS |

Baseline–V4 run at 100 MHz; V5 runs at 208.33 MHz.

### Vivado post-route results

| | Baseline | V1 | V2 | V3 | V4 | V5 |
|---|---:|---:|---:|---:|---:|---:|
| Clock (ns) | 10 | 10 | 10 | 10 | 10 | 4.8 |
| WNS (ns) | +6.198 | +6.131 | +5.655 | +5.351 | +3.158 | +2.194 |
| LUT | 390 | 653 | 8,449 | 7,399 | 2,440 | 636 |
| FF | 512 | 2,810 | 13,116 | 11,256 | 2,090 | 1,051 |
| DSP48E2 | 5 | 5 | 183 | 129 | 30 | 5 |
| Total power (est.) | 0.486 W | 0.506 W | 0.872 W | 0.786 W | 0.591 W | 0.532 W |

Power figures are vectorless Vivado estimates (confidence: Low). All six
versions meet their clock after routing. Timing covers the internal clock only; external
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
`vivado/fir_clock.xdc` (`vivado/fir_clock_v5.xdc` for V5). For V1/V2,
`vivado/make_viv_v1_v2.tcl` scripts this.

**CPU benchmark:**
```
cd benchmark
python gpp_bench.py
g++ -O2 -std=c++17 -I../hls/baseline gpp_bench.cpp ../hls/baseline/fir_filter.cpp -o gpp_bench && ./gpp_bench
```
