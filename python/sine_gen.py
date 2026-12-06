import numpy as np
import matplotlib.pyplot as plt

# function to calculate SNR
def calculate_snr(signal, reference):
    # Noise is the difference between the processed signal and the original clean signal
    # Note: We must ensure they are aligned in time (accounting for filter delay)
    noise = signal - reference

    p_signal = np.mean(reference ** 2)
    p_noise = np.mean(noise ** 2)

    snr_db = 10 * np.log10(p_signal / p_noise)
    return snr_db

# --- 1. Configuration ---
fs = 50e6              # Sampling Frequency (50 MHz)
f_signal = 10e6        # Sine Wave Frequency (10 MHz)
duration = 20e-6      # Signal duration in seconds
amplitude = 1.0        # Amplitude of the sine wave
noise_std = 0.2        # Standard deviation of Gaussian noise

# --- 2. Generate Time and Signal ---
# Create the time axis
t = np.arange(0, duration, 1/fs)

# Generate the pure 10 MHz sine wave
# Formula: y = A * sin(2 * pi * f * t)
clean_signal = amplitude * np.sin(2 * np.pi * f_signal * t)
samples_ori = len(clean_signal)

# Generate Gaussian White Noise
noise = np.random.normal(0, noise_std, len(t))

# Combine to create the noisy signal
noisy_signal = clean_signal + noise
samples_sig = len(noisy_signal)

# calculate SNR of noisy signal
snr_noisy = calculate_snr(noisy_signal, clean_signal)

# --- 3. Save to Text File ---
# Saving with 6 decimal places for precision
np.savetxt('clean_data.txt', clean_signal, fmt='%.6f')
np.savetxt('signal_data.txt', noisy_signal, fmt='%.6f')

print(f"Signal generation complete.")
print(f"Samples generated for clean and noisy signals")
print("Number of samples original data: ", samples_ori)
print("Number of samples signal data: ", samples_sig)
print(f"SNR of Noisy Signal:    {snr_noisy:.2f} dB")

# --- 4. Optional: Quick Visualization ---
# We use t * 1e6 to convert the x-axis to microseconds
plt.figure(figsize=(12, 6))
# Plot the noisy signal (the one saved to the file)
plt.plot(t * 1e6, noisy_signal, color='green',
         alpha=0.5, label='Noisy Signal (Input)')

plt.plot(t * 1e6, clean_signal, color='blue',
         linewidth=1, label='Clean 10MHz Sine')
plt.title('Comparison: Clean vs. Noisy 10 MHz Sine Wave')
plt.xlabel('Time (microseconds)')
plt.ylabel('Amplitude')
plt.legend(loc='upper right')
plt.grid(True, which='both', linestyle='--', alpha=0.5)
# Adding a horizontal line at 0 for reference
plt.axhline(0, color='black', linewidth=1)
plt.tight_layout()
plt.show()