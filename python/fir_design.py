"""Design and verify a causal FIR using the lecturer's existing text files.

Run this file in PyCharm. Dependencies: numpy and matplotlib (no SciPy needed).
The input files are located relative to this script, not the working directory.
The generator is never imported/run, and the input files are never overwritten.
"""

from pathlib import Path
import argparse
import csv
import hashlib
import json

import numpy as np
import matplotlib

matplotlib.use("Agg")  # Save figures without blocking on plot windows.
import matplotlib.pyplot as plt


FS = 50e6
F_SIGNAL = 10e6
NOISE_STD = 0.2
SNR_REQUIREMENT_DB = 20.0
EXPECTED_SNR_TARGET_DB = 22.0  # An engineering margin, not a lecturer requirement.
TAP_COUNTS = tuple(range(5, 102, 2))
HALF_BANDWIDTHS_HZ = (0.5e6, 1.0e6, 1.5e6)
BASE = Path(__file__).resolve().parent


def calculate_snr(signal, reference):
    """Same mean-square SNR definition as sine_gen.py, with input checks."""
    signal = np.asarray(signal, dtype=np.float64)
    reference = np.asarray(reference, dtype=np.float64)
    if signal.shape != reference.shape or reference.size == 0:
        raise ValueError("SNR arrays must be nonempty and have identical shapes.")
    p_signal = np.mean(reference ** 2)
    p_noise = np.mean((signal - reference) ** 2)
    return float(10 * np.log10(p_signal / p_noise)) if p_noise else float("inf")


def design_bandpass(numtaps, low_hz, high_hz):
    """Windowed-sinc bandpass, equivalent to a scaled Hamming firwin design.

    np.sinc(z) = sin(pi*z)/(pi*z). The ideal bandpass impulse response is
    the high-cutoff ideal lowpass minus the low-cutoff ideal lowpass.
    An odd length gives integer group delay and symmetric coefficients.
    """
    if numtaps < 3 or numtaps % 2 != 1:
        raise ValueError("Use an odd tap count of at least three.")
    if not 0 < low_hz < F_SIGNAL < high_hz < FS / 2:
        raise ValueError("Band must contain 10 MHz and lie below Nyquist.")
    delay = (numtaps - 1) // 2
    m = np.arange(numtaps, dtype=np.float64) - delay
    h = (2 * high_hz / FS * np.sinc(2 * high_hz / FS * m)
         - 2 * low_hz / FS * np.sinc(2 * low_hz / FS * m))
    h *= np.hamming(numtaps)
    # Remove linear phase to evaluate the real response at exactly 10 MHz.
    gain = np.sum(h * np.cos(2 * np.pi * F_SIGNAL / FS * m))
    if abs(gain) < 1e-12:
        raise ValueError("Cannot normalize a near-zero center-frequency gain.")
    return h / gain


def fir_stream(samples, coefficients, dtype=np.float64):
    """One input and one output per iteration; zero-initialized FIR history.

    Explicit multiply/accumulate order is suitable as a future C++ baseline.
    The float32 option rounds each product and accumulation to float32.
    """
    coefficients = np.asarray(coefficients, dtype=dtype)
    state = np.zeros(len(coefficients), dtype=dtype)
    output = np.zeros(len(samples), dtype=dtype)
    for n, sample in enumerate(samples):
        state[1:] = state[:-1].copy()
        state[0] = dtype(sample)
        acc = dtype(0)
        for k, coefficient in enumerate(coefficients):
            acc = dtype(acc + dtype(coefficient * state[k]))
        output[n] = acc
    return output


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def magnitude_db(values, floor_db=-120):
    return 20 * np.log10(np.maximum(np.abs(values), 10 ** (floor_db / 20)))


def make_plots(folder, clean, noisy, filtered, h, rows, selected, start, stop):
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False,
                         "axes.spines.right": False, "figure.dpi": 130})
    delay = selected["group_delay_samples"]
    # A magnified, correctly aligned excerpt shows the five samples per cycle.
    indices = np.arange(start, min(start + 100, stop))
    t = indices / FS * 1e6
    fig, axes = plt.subplots(2, 1, figsize=(11, 7), constrained_layout=True)
    axes[0].plot(t, noisy[indices], color="#b8b8b8", label="Noisy input", lw=1)
    axes[0].plot(t, clean[indices], "o-", color="#154b77", ms=2.5,
                 label="Clean reference", lw=1.2)
    axes[0].plot(t, filtered[indices + delay], color="#d06320", lw=1.2,
                 label=f"Filtered (advanced by {delay} samples for display)")
    axes[0].set(title="Your exact data: steady-state, delay-aligned comparison",
                xlabel="Reference time (microseconds)", ylabel="Amplitude")
    axes[0].legend(loc="upper right", fontsize=8)
    axes[1].plot(t, noisy[indices] - clean[indices], color="#999999",
                 label="Input error")
    axes[1].plot(t, filtered[indices + delay] - clean[indices], color="#d06320",
                 label="Output error")
    axes[1].set(xlabel="Reference time (microseconds)", ylabel="Error",
                title="Residual error on the same reference samples")
    axes[1].legend()
    for ax in axes:
        ax.grid(alpha=0.25)
    fig.savefig(folder / "time_domain.png")
    plt.close(fig)

    nfft = 65536
    f = np.fft.rfftfreq(nfft, d=1 / FS)
    response = np.fft.rfft(h, n=nfft)
    fig, axes = plt.subplots(2, 1, figsize=(11, 7), constrained_layout=True)
    axes[0].plot(f / 1e6, magnitude_db(response), color="#154b77")
    axes[0].axvspan(selected["design_low_hz"] / 1e6,
                   selected["design_high_hz"] / 1e6, alpha=0.15, color="#15856b",
                   label="Specified design band")
    axes[0].axvline(10, color="#d06320", ls="--", lw=1, label="10 MHz tone")
    axes[0].set(xlim=(0, 25), ylim=(-100, 3), xlabel="Frequency (MHz)",
                ylabel="Gain (dB)", title=f"Selected {len(h)}-tap FIR magnitude response")
    axes[0].legend(fontsize=8)
    window = np.hanning(stop - start)
    for values, label, color in [(noisy[start:stop], "Noisy input", "#999999"),
                                 (clean[start:stop], "Clean reference", "#154b77"),
                                 (filtered[start + delay:stop + delay], "Filtered output", "#d06320")]:
        amplitude = 2 * np.abs(np.fft.rfft(values * window, nfft)) / np.sum(window)
        amplitude[0] /= 2
        amplitude[-1] /= 2
        axes[1].plot(f / 1e6, magnitude_db(amplitude), label=label, color=color,
                     alpha=0.85, lw=1)
    axes[1].set(xlim=(0, 25), ylim=(-100, 5), xlabel="Frequency (MHz)",
                ylabel="Amplitude (dB re 1)",
                title="Same steady-state interval; Hann-windowed spectra")
    axes[1].legend(fontsize=8)
    for ax in axes:
        ax.grid(alpha=0.25)
    fig.savefig(folder / "frequency_response.png")
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(12, 5), constrained_layout=True)
    for half_bw, color in zip(HALF_BANDWIDTHS_HZ, ["#154b77", "#d06320", "#15856b"]):
        band_rows = [r for r in rows if r["design_half_bandwidth_hz"] == half_bw]
        taps = [r["numtaps"] for r in band_rows]
        label = f"{(F_SIGNAL-half_bw)/1e6:g}-{(F_SIGNAL+half_bw)/1e6:g} MHz"
        axes[0].plot(taps, [r["snr_common_db"] for r in band_rows], label=label, color=color)
        axes[1].plot(taps, [r["expected_snr_db"] for r in band_rows], label=label, color=color)
    axes[0].axhline(SNR_REQUIREMENT_DB, ls="--", color="black", lw=1, label="20 dB requirement")
    axes[1].axhline(EXPECTED_SNR_TARGET_DB, ls="--", color="black", lw=1, label="22 dB design target")
    axes[0].scatter(selected["numtaps"], selected["snr_common_db"], color="#d02020", s=60,
                    zorder=5, label="Selected")
    axes[1].scatter(selected["numtaps"], selected["expected_snr_db"], color="#d02020", s=60, zorder=5)
    axes[0].set_title(f"Measured on your data (identical {stop-start}-sample interval)")
    axes[1].set_title("Expected from nominal AWGN power")
    for ax in axes:
        ax.set(xlabel="Number of taps", ylabel="SNR (dB)")
        ax.legend(fontsize=8)
        ax.grid(alpha=0.25)
    fig.savefig(folder / "tap_comparison.png")
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4), constrained_layout=True)
    axes[0].stem(np.arange(len(h)), h, basefmt=" ")
    axes[0].set(xlabel="Coefficient index k", ylabel="h[k]", title="Symmetric FIR coefficients")
    count = min(100, len(clean) - delay)
    axes[1].plot(np.arange(count) / FS * 1e6, filtered[delay:delay + count],
                 color="#d06320", label="Delay-aligned output")
    axes[1].plot(np.arange(count) / FS * 1e6, clean[:count], color="#154b77",
                 alpha=0.6, label="Clean reference")
    axes[1].axvspan(0, delay / FS * 1e6, color="#d06320", alpha=0.12,
                    label="Startup region excluded from steady-state SNR")
    axes[1].set(xlabel="Reference time (microseconds)", ylabel="Amplitude", title="Startup is retained in filtered_data.txt")
    axes[1].legend(fontsize=7)
    for ax in axes:
        ax.grid(alpha=0.25)
    fig.savefig(folder / "coefficients_and_startup.png")
    plt.close(fig)


def main(data_dir, output_dir):
    input_paths = {name: data_dir / name for name in ("clean_data.txt", "signal_data.txt")}
    input_hashes = {name: sha256(path) for name, path in input_paths.items()}
    clean = np.loadtxt(input_paths["clean_data.txt"], dtype=np.float64)
    noisy = np.loadtxt(input_paths["signal_data.txt"], dtype=np.float64)
    if clean.ndim != 1 or noisy.shape != clean.shape or not np.isfinite([clean, noisy]).all():
        raise ValueError("Input files must contain equal-length, finite, single-column arrays.")
    max_delay = (max(TAP_COUNTS) - 1) // 2
    if len(clean) <= 2 * max_delay:
        raise ValueError("Input is too short for the selected tap-count sweep.")
    # Fixed clean-reference interval for ALL tap counts; no candidate-specific
    # choice of favorable data. y[n+D] is compared against clean[n].
    start, stop = max_delay, len(clean) - max_delay
    reference = clean[start:stop]
    snr_input = calculate_snr(noisy, clean)
    snr_input_common = calculate_snr(noisy[start:stop], reference)
    rows = []
    for half_bw in HALF_BANDWIDTHS_HZ:
        for taps in TAP_COUNTS:
            h = design_bandpass(taps, F_SIGNAL - half_bw, F_SIGNAL + half_bw)
            delay = (taps - 1) // 2
            # Causal, zero-state FIR; the convolution tail is outside the record.
            y = np.convolve(noisy, h, mode="full")[:len(noisy)]
            measured = calculate_snr(y[start + delay:stop + delay], reference)
            noise_gain = float(np.sum(h ** 2))
            expected = float(10 * np.log10(0.5 / (NOISE_STD ** 2 * noise_gain)))
            rows.append({"numtaps": taps, "order": taps - 1,
                         "design_half_bandwidth_hz": half_bw,
                         "design_low_hz": F_SIGNAL - half_bw,
                         "design_high_hz": F_SIGNAL + half_bw,
                         "group_delay_samples": delay,
                         "group_delay_us": delay / FS * 1e6,
                         "noise_gain_sum_h_squared": noise_gain,
                         "expected_snr_db": expected,
                         "snr_common_db": measured,
                         "improvement_common_db": measured - snr_input_common,
                         "passes_measured_20db": measured > SNR_REQUIREMENT_DB,
                         "passes_expected_22db": expected >= EXPECTED_SNR_TARGET_DB,
                         "symmetric_multiplications_per_sample": (taps + 1) // 2})
    measured_passes = [r for r in rows if r["passes_measured_20db"]]
    if not measured_passes:
        raise RuntimeError("No tested filter passed 20 dB on the supplied data.")
    # Select by tap count and model-based noise gain, not by maximizing this
    # particular recording's SNR. Measured SNR is a mandatory verification gate.
    eligible = [r for r in measured_passes if r["passes_expected_22db"]]
    if not eligible:
        raise RuntimeError("No tested filter met the 22 dB expected-SNR margin.")
    key = lambda r: (r["numtaps"], r["noise_gain_sum_h_squared"])
    selected = min(eligible, key=key)
    minimum_measured = min(measured_passes, key=key)
    taps, delay = selected["numtaps"], selected["group_delay_samples"]
    h = design_bandpass(taps, selected["design_low_hz"], selected["design_high_hz"])
    output_dir.mkdir(parents=True, exist_ok=True)
    folder = output_dir / "fir_results"
    folder.mkdir(exist_ok=True)
    coeff_path = output_dir / "coeffs.txt"
    # One coefficient per line, no header; order is h[0] through h[L-1].
    np.savetxt(coeff_path, h, fmt="%.17g")
    h = np.loadtxt(coeff_path)  # Verify/export output with exactly the saved values.
    filtered = fir_stream(noisy, h)
    convolution = np.convolve(noisy, h)[:len(noisy)]
    np.testing.assert_allclose(filtered, convolution, rtol=1e-12, atol=1e-12)
    np.testing.assert_allclose(h, h[::-1], rtol=0, atol=1e-14)
    tone_gain = abs(np.sum(h * np.exp(-2j * np.pi * F_SIGNAL / FS * np.arange(taps))))
    np.testing.assert_allclose(tone_gain, 1.0, rtol=0, atol=1e-12)
    filtered32 = fir_stream(noisy, h, dtype=np.float32)
    steady_clean = clean[delay:len(clean) - delay]
    steady_y = filtered[taps - 1:]
    snr_steady = calculate_snr(steady_y, steady_clean)
    snr32 = calculate_snr(filtered32[taps - 1:], steady_clean)
    startup_snr = calculate_snr(filtered[delay:], clean[:len(clean) - delay])
    if snr_steady <= SNR_REQUIREMENT_DB or snr32 <= SNR_REQUIREMENT_DB:
        raise RuntimeError("Final serial FIR failed its SNR verification.")
    np.savetxt(output_dir / "filtered_data.txt", filtered, fmt="%.17g")
    np.savetxt(folder / "filtered_float32_data.txt", filtered32, fmt="%.9g")
    write_csv(folder / "tap_comparison.csv", rows)
    aligned_rows = [{"reference_sample": i, "output_sample": i + delay,
                     "reference_time_us": i / FS * 1e6, "clean": float(clean[i]),
                     "noisy": float(noisy[i]), "filtered": float(filtered[i + delay]),
                     "output_error": float(filtered[i + delay] - clean[i])}
                    for i in range(delay, len(clean) - delay)]
    write_csv(folder / "aligned_data.csv", aligned_rows)
    f = np.fft.rfftfreq(262144, 1 / FS)
    response = np.abs(np.fft.rfft(h, 262144))
    response_bands = {}
    for level in (-1, -3, -6):
        indices = np.flatnonzero(response >= 10 ** (level / 20))
        response_bands[f"minus_{abs(level)}db_band_mhz"] = [float(f[indices[0]] / 1e6),
                                                            float(f[indices[-1]] / 1e6)]
    summary = {"sampling_frequency_hz": FS, "tone_frequency_hz": F_SIGNAL,
               "num_input_samples": len(clean), "input_sha256": input_hashes,
               "input_snr_whole_db": snr_input, "input_snr_common_db": snr_input_common,
               "common_reference_slice_zero_based_stop_exclusive": [start, stop],
               "common_evaluation_samples": stop - start,
               "search": {"window": "symmetric Hamming", "tap_counts": TAP_COUNTS,
                          "half_bandwidths_hz": HALF_BANDWIDTHS_HZ,
                          "candidates": len(rows), "expected_snr_target_db": EXPECTED_SNR_TARGET_DB},
               "selected": selected, "minimum_measured_passing": minimum_measured,
               "selected_steady_state_snr_db": snr_steady,
               "selected_steady_state_samples": len(steady_clean),
               "selected_steady_state_input_snr_db": calculate_snr(noisy[delay:len(clean)-delay], steady_clean),
               "selected_float32_steady_state_snr_db": snr32,
               "startup_inclusive_delay_aligned_snr_db": startup_snr,
               "float32_max_absolute_difference_from_float64": float(np.max(np.abs(filtered32 - filtered))),
               "stream_vs_convolution_max_absolute_error": float(np.max(np.abs(filtered - convolution))),
               "gain_at_10mhz": float(tone_gain),
               "coefficient_sum_absolute": float(np.sum(np.abs(h))),
               "response_bands": response_bands}
    (folder / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    make_plots(folder, clean, noisy, filtered, h, rows, selected, start, stop)
    report = make_report(summary, rows, data_dir)
    (folder / "FIR_solution.md").write_text(report, encoding="utf-8")
    for name, path in input_paths.items():
        if sha256(path) != input_hashes[name]:
            raise RuntimeError(f"Input changed during execution: {name}")
    lines = [f"Input samples: {len(clean)}",
             f"Input SNR (whole record): {snr_input:.6f} dB",
             f"Tested {len(rows)} Hamming bandpass designs on {stop-start} common reference samples.",
             f"Recommended: {taps} taps, order {taps-1}, design band {selected['design_low_hz']/1e6:g}-{selected['design_high_hz']/1e6:g} MHz",
             f"Delay: {delay} samples = {delay/FS*1e6:.3f} us",
             f"Expected SNR (nominal AWGN model): {selected['expected_snr_db']:.6f} dB",
             f"Output SNR (common interval): {selected['snr_common_db']:.6f} dB",
             f"Output SNR (all {len(steady_clean)} steady-state samples): {snr_steady:.6f} dB",
             f"Output SNR (float32 serial arithmetic): {snr32:.6f} dB",
             f"Output SNR (startup included, delay aligned): {startup_snr:.6f} dB",
             f"Minimum measured passing design: {minimum_measured['numtaps']} taps, SNR {minimum_measured['snr_common_db']:.6f} dB",
             f"Coefficients: {coeff_path}", f"Plots and explanation: {folder}",
             "PASS: causal streaming agrees with convolution; coefficients round-trip; symmetry and tone gain verified; input hashes unchanged."]
    console = "\n".join(lines) + "\n"
    (folder / "console_summary.txt").write_text(console, encoding="utf-8")
    print(console)


def make_report(s, rows, data_dir):
    r = s["selected"]
    minimum = s["minimum_measured_passing"]
    common_start, common_stop = s["common_reference_slice_zero_based_stop_exclusive"]
    table = ["| Taps | 9.5-10.5 MHz measured | 9-11 MHz measured | 8.5-11.5 MHz measured | 9.5-10.5 MHz expected |",
             "|---:|---:|---:|---:|---:|"]
    for taps in (19, 21, 25, 31, 35, 37, 41, 51, 81, 101):
        band_rows = [next(row for row in rows if row["numtaps"] == taps
                          and row["design_half_bandwidth_hz"] == bw) for bw in HALF_BANDWIDTHS_HZ]
        table.append(f"| {taps} | " + " | ".join(f"{row['snr_common_db']:.3f}" for row in band_rows)
                     + f" | {band_rows[0]['expected_snr_db']:.3f} |")
    bands = s["response_bands"]
    return f"""# FIR filter solution using your exact input data

## Result

Recommended: **{r['numtaps']}-tap symmetric Hamming bandpass FIR**, order {r['order']},
design band {r['design_low_hz']/1e6:g}-{r['design_high_hz']/1e6:g} MHz, center 10 MHz,
sample rate 50 MHz, unity gain at 10 MHz.
Input SNR: **{s['input_snr_whole_db']:.6f} dB** on {s['num_input_samples']} saved samples.
Output SNR: **{s['selected_steady_state_snr_db']:.6f} dB** on all
{s['selected_steady_state_samples']} valid, delay-aligned steady-state samples.
For fair tap comparisons, every candidate uses the SAME {s['common_evaluation_samples']} reference samples;
the selected filter gives **{r['snr_common_db']:.6f} dB** on that interval.

## 1. Coefficients, taps, and causality

The FIR implements y[n] = sum(h[k] * x[n-k], k=0,...,L-1).
A coefficient h[k] is the weight applied to the input delayed by k samples.
L taps means L coefficients, order L-1, and L-1 sample delays.
The output uses only the current and previous inputs; clean_data.txt is never
used to construct the output. It is used only for verification.
The design coefficients depend on the known signal frequency, sample rate,
bandwidth, and tap count, not on a fit to the saved random noise.

The code constructs the ideal bandpass impulse response as the difference of
two ideal lowpass impulse responses:

    m = k - (L-1)/2
    h_ideal[k] = (2*f_high/fs)*sinc(2*f_high*m/fs)
                 - (2*f_low/fs)*sinc(2*f_low*m/fs)

NumPy sinc(z) means sin(pi*z)/(pi*z). Multiplying by a symmetric Hamming
window truncates the ideal infinite response and reduces sidelobes.
Finally h is divided by its real, delay-compensated gain at exactly 10 MHz.
This is the standard windowed-sinc construction used by a Hamming firwin
bandpass design, implemented explicitly so the script needs no SciPy install.

## 2. Selecting the frequency band

The sine is exactly 10 MHz, whereas AWGN occupies the full sampled spectrum.
Compare design bands 9.5-10.5, 9-11, and 8.5-11.5 MHz. A narrower response
can reject more noise. This project gives no required frequency-drift tolerance
or flat-band ripple specification, so a narrow band around the exact tone is
appropriate. If the lecturer adds such specifications, redesign against them.

The specified design band is NOT a brick-wall passband. With a short filter,
transition regions overlap and normalization changes the actual edge gain.
Do not label the selected 9.5/10.5 MHz design edges as measured -6 dB points.
The measured response of the selected filter is approximately:

| Response level | Lower frequency (MHz) | Upper frequency (MHz) |
|---|---:|---:|
| -1 dB | {bands['minus_1db_band_mhz'][0]:.4f} | {bands['minus_1db_band_mhz'][1]:.4f} |
| -3 dB | {bands['minus_3db_band_mhz'][0]:.4f} | {bands['minus_3db_band_mhz'][1]:.4f} |
| -6 dB | {bands['minus_6db_band_mhz'][0]:.4f} | {bands['minus_6db_band_mhz'][1]:.4f} |

Noise inside the response remains; an FIR cannot remove all AWGN while
preserving the signal. A narrower requested design band also does not give
unlimited improvement at a fixed tap count.

## 3. SNR and alignment

Use the lecturer's definition:

    SNR = 10*log10(mean(reference**2) / mean((output-reference)**2))

This error includes remaining noise and any gain/phase distortion.
Do not rescale the measured output to improve the SNR, reconstruct an ideal
sine from the clean file, or apply a second forward/backward filtering pass.

For odd, symmetric L, the group delay D=(L-1)/2 is an integer. Here D is
{r['group_delay_samples']} samples = {r['group_delay_us']:.3f} microseconds.
Output y[n] is compared to clean[n-D], not clean[n].
This signal delay is different from a future HLS implementation's clock-cycle latency.

With zero-initialized state, all taps have real input history at output n=L-1.
For the final filter, the complete steady-state calculation is:

    D = (len(h) - 1) // 2
    output_valid = filtered[len(h)-1:]
    reference_valid = clean[D:len(clean)-D]
    snr = calculate_snr(output_valid, reference_valid)

For an unbiased comparison across different lengths, the sweep uses a common
reference slice clean[{common_start}:{common_stop}] and candidate output
y[{common_start}+D:{common_stop}+D]. Every filter
has settled by its first evaluated output, and every candidate is compared
against the identical clean reference samples. The input SNR on this common
interval is {s['input_snr_common_db']:.6f} dB, so the selected filter improves
SNR by {r['improvement_common_db']:.6f} dB there.

The final filter's all-steady-state input SNR is
{s['selected_steady_state_input_snr_db']:.6f} dB; its corresponding output SNR is
{s['selected_steady_state_snr_db']:.6f} dB. The two output figures differ because
they average over different sample intervals, not because the filter changes.
If startup is included after delay alignment, SNR is
{s['startup_inclusive_delay_aligned_snr_db']:.6f} dB.
The complete causal output, including startup, is retained in filtered_data.txt.

## 4. Tap-count and bandwidth comparison

All measured numbers below use the common interval, in dB.
The script evaluates {s['search']['candidates']} designs: all odd lengths 5 through 101,
for each of the three design bands. See tap_comparison.csv for every result.

{chr(10).join(table)}

The smallest tested odd-length design that passes on this recording has
**{minimum['numtaps']} taps**, with **{minimum['snr_common_db']:.6f} dB** measured SNR
and **{minimum['expected_snr_db']:.6f} dB** expected SNR under the nominal noise model.
Its small measured margin is sensitive to a different AWGN realization or
later coefficient quantization. It is a minimum measured passing candidate,
not the recommended final export.

Selection rule for the recommended design:

1. Require actual common-interval SNR strictly above 20 dB.
2. Require model-based expected SNR at least 22 dB (a chosen 2 dB margin).
3. Minimize tap count; break ties by lower theoretical output noise power.

For white noise of variance sigma^2, output noise power is
sigma^2 * sum(h[k]^2). With a unity-gain unit-amplitude sine, expected signal
power is 0.5, giving:

    expected_SNR = 10*log10(0.5 / (0.2**2 * sum(h**2)))

This predicts {r['expected_snr_db']:.6f} dB for the selected filter without
using the particular saved noise values. Finite-record measured SNR varies;
22 dB expected SNR is not a guarantee for every future random recording.
The recommendation is the smallest qualifying design in this Hamming,
odd-length, three-band search, not a proof of the globally smallest FIR.

## 5. Python implementation and verification

Run fir_design.py in PyCharm. Input/output paths default to the directory
containing the script, so the PyCharm working-directory setting does not matter.
Only NumPy and Matplotlib are required; both were already available in your
project virtual environment when this solution was run.

The sweep uses full linear convolution truncated to the input length; this is
a causal zero-state FIR, not centered 'same' convolution. The final output is
generated again with an explicit one-sample-at-a-time shift register and MAC.
Its maximum difference from convolution is
{s['stream_vs_convolution_max_absolute_error']:.3g}.
Symmetry, unity gain, coefficient export/reload, and unchanged input hashes
are checked automatically. A serial float32 implementation gives
{s['selected_float32_steady_state_snr_db']:.6f} dB and differs from the float64
output by at most {s['float32_max_absolute_difference_from_float64']:.3g}.
This is a floating-point check, not a fixed-point or FPGA verification.

## 6. Coefficient export and the C++ handoff

coeffs.txt contains exactly {r['numtaps']} lines, h[0] through h[{r['numtaps']-1}],
with 17 significant decimal digits and no header. In the direct-form MAC,
h[0] multiplies the current input and h[k] multiplies the input k samples old.
Read one coefficient per line into the C++ testbench. For synthesis, place
these same values in a constant array or a suitable coefficient interface;
file I/O belongs in the testbench. filtered_data.txt contains one output per
original input sample in original causal order, with zero initial history.
Use it as the full Python golden output, including startup, for C++ comparison.
The float32 output is also supplied for a float-based serial C++ baseline.
Match precision and accumulation order, and report numerical error tolerances.

There are {r['numtaps']} multiplications per sample in a naive direct form.
Because h[k]=h[L-1-k], pair symmetric samples before multiplying: an odd-length
filter requires only (L+1)/2 = {r['symmetric_multiplications_per_sample']} coefficient
multiplications per sample, plus additions. This is an operation count, NOT a
prediction of DSP block usage: HLS can share or duplicate operators, and
floating-point multipliers may use multiple DSPs.
Compared with 41 taps, {r['numtaps']} taps reduce naive multiplication count by
{100*(41-r['numtaps'])/41:.1f} percent and symmetry-based count from 21 to
{r['symmetric_multiplications_per_sample']} per sample.
Actual LUT/DSP/FF/BRAM counts and >=50 MSPS throughput must be established
later using HLS and Vivado, with the required one-sample input/output interface.

## Output files

- coeffs.txt: recommended final coefficients, no header.
- filtered_data.txt: complete float64 causal output, {s['num_input_samples']} samples.
- fir_results/filtered_float32_data.txt: serial float32 output.
- fir_results/tap_comparison.csv: all {s['search']['candidates']} candidate measurements.
- fir_results/aligned_data.csv: all valid final steady-state comparisons with explicit indices.
- fir_results/summary.json: exact metrics, settings, response bands, and input SHA-256 hashes.
- fir_results/time_domain.png: clean/noisy/filtered comparison and residual error.
- fir_results/frequency_response.png: actual filter response and signal spectra.
- fir_results/tap_comparison.png: tap-count tradeoffs for all three bands.
- fir_results/coefficients_and_startup.png: coefficients and startup behavior.
- fir_results/console_summary.txt: concise run results.

Spectra are Hann-windowed and zero-padded for a smooth display. Zero-padding
does not add frequency resolution. Time plots show discrete samples; there
are only five samples per sine period.

## Reproduce

In PyCharm, open fir_design.py and select Run. Do not rerun sine_gen.py if you
want to keep this exact random recording. To use other folders:

    python fir_design.py --data-dir "path/to/input" --output-dir "path/to/output"

Inputs for this run: {data_dir}

Input SHA-256 hashes (also checked unchanged after processing):

    clean_data.txt: {s['input_sha256']['clean_data.txt']}
    signal_data.txt: {s['input_sha256']['signal_data.txt']}

## Primary references

- SciPy FIR window design and normalization:
  https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.firwin.html
- SciPy causal filtering difference equation:
  https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.lfilter.html
"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=BASE)
    parser.add_argument("--output-dir", type=Path, default=BASE)
    args = parser.parse_args()
    main(args.data_dir.resolve(), args.output_dir.resolve())
