
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

# Locate files in the same directory as this Python script
folder = Path(__file__).resolve().parent

# 1. Load Python and C++ filtered outputs
python_output = np.loadtxt(folder / "filtered_data.txt")
cpp_output = np.loadtxt(folder / "cpp_filtered_data.txt")

# 2. Check the number of samples
if len(python_output) != len(cpp_output):
    raise ValueError("Python and C++ sample counts do not match!")

# 3. Calculate differences
difference = cpp_output - python_output
abs_error = np.abs(difference)

max_error = np.max(abs_error)
mean_error = np.mean(abs_error)
rmse = np.sqrt(np.mean(difference ** 2))

tolerance = 1e-5
mismatches = np.count_nonzero(abs_error > tolerance)

# 4. Print verification results
print("===== TASK 2: FUNCTIONAL VERIFICATION =====")
print(f"Total samples: {len(python_output)}")
print(f"Maximum absolute error: {max_error:.12e}")
print(f"Mean absolute error:    {mean_error:.12e}")
print(f"RMSE:                   {rmse:.12e}")
print(f"Tolerance:              {tolerance:.1e}")
print(f"Mismatched samples:     {mismatches}")

if mismatches == 0:
    print("RESULT: PASS")
else:
    print("RESULT: FAIL")

# 5. Plot the comparison
fs = 50e6

# Zoom in on samples 100 to 200 for clearer visualization
start = 100
stop = min(200, len(python_output))

sample_indices = np.arange(start, stop)
time_us = sample_indices / fs * 1e6

fig, axes = plt.subplots(2, 1, figsize=(12, 8))

# Top: Python vs C++ output waveform
axes[0].plot(
    time_us, python_output[start:stop],
    label="Python FIR Output",
    color="blue", linewidth=2
)

axes[0].plot(
    time_us, cpp_output[start:stop],
    label="C++ FIR Output",
    color="red", linestyle="--", linewidth=1.5
)

axes[0].set_title("Python vs C++ FIR Filter Output")
axes[0].set_xlabel("Time (microseconds)")
axes[0].set_ylabel("Amplitude")
axes[0].legend()
axes[0].grid(True)

# Bottom: Absolute error for ALL samples
axes[1].plot(
    np.arange(len(abs_error)),
    abs_error,
    color="purple",
    label="Absolute Error"
)

axes[1].axhline(
    tolerance, color="red",
    linestyle="--", label="Tolerance (1e-5)"
)

axes[1].set_title("Absolute Error Between Python and C++")
axes[1].set_xlabel("Sample Index")
axes[1].set_ylabel("Absolute Error")
axes[1].legend()
axes[1].grid(True)

plt.tight_layout()

# Save the figure for the report
plt.savefig(folder / "task2_functional_comparison.png", dpi=300)

plt.show()
