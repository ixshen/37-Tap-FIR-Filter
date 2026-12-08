// Testbench only: reads files, calls the optimized FIR, and checks the results.
// Vitis runs main() for C simulation and C/RTL co-simulation.
#include "fir_filter.h"
#include "fir_coefficients.h"
#include <cmath>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

// Each input file contains one number per line.
std::vector<double> read_file(const std::string& filename) {
    std::ifstream file(filename.c_str());
    if (!file) throw std::runtime_error("Cannot open " + filename);
    std::vector<double> values;
    double value;
    while (file >> value) {
        if (!std::isfinite(value)) throw std::runtime_error("Nonfinite value in " + filename);
        values.push_back(value);
    }
    if (!file.eof() || values.empty()) {
        throw std::runtime_error("Empty or invalid file: " + filename);
    }
    return values;
}

int main() {
    try {
        // 1. Read the existing Task 1 data. No new sine or noise is generated.
        const std::vector<double> input = read_file("signal_data.txt");
        const std::vector<double> clean = read_file("clean_data.txt");
        const std::vector<double> python = read_file("filtered_data.txt");
        const std::vector<double> coefficients = read_file("coeffs.txt");
        if (input.size() != clean.size() || input.size() != python.size()
            || input.size() < FIR_TAPS || coefficients.size() != FIR_TAPS) {
            throw std::runtime_error("File lengths do not match the 37-tap filter");
        }

        // 2. Check symmetry in coeffs.txt and exact match with FIR_SYM_COEFFS.
        for (int k = 0; k < FIR_HALF_TAPS; ++k) {
            if (std::fabs(coefficients[k] - coefficients[FIR_TAPS - 1 - k]) > 1e-12) {
                throw std::runtime_error("coeffs.txt is not symmetric");
            }
            if (coeff_t(coefficients[k]) != FIR_SYM_COEFFS[k]) {
                throw std::runtime_error("fir_coefficients.h differs from coeffs.txt");
            }
        }

        // 3. Clear the history once. A reset call does not consume a sample.
        fir_filter(data_t(0), true);
        double max_error = 0.0;
        double signal_power = 0.0;
        double error_power = 0.0;
        const double tolerance = 5e-4;  // Fixed-point ap_fixed<16,3> vs float64 Python.
        unsigned mismatches = 0;

        // Export the actual C++ FIR output for comparison with Python.
        std::ofstream cpp_file("cpp_filtered_data.txt");
        if (!cpp_file) {
            throw std::runtime_error("Cannot create cpp_filtered_data.txt");
        }
        cpp_file << std::setprecision(9);

        // 4. Feed one sample per call and compare EVERY output with Python.
        for (std::size_t n = 0; n < input.size(); ++n) {
            const double output = fir_filter(data_t(input[n]), false).to_double();
            cpp_file << output << '\n';
            if (!std::isfinite(output)) throw std::runtime_error("Nonfinite FIR output");
            const double difference = std::fabs(output - python[n]);
            if (difference > max_error) max_error = difference;
            if (difference > tolerance) ++mismatches;

            // 5. Measure steady-state SNR, correcting the 18-sample delay.
            if (n >= FIR_TAPS - 1) {
                const double reference = clean[n - FIR_GROUP_DELAY];
                const double error = output - reference;
                signal_power += reference * reference;
                error_power += error * error;
            }
        }

        cpp_file.close();
        if (!cpp_file) {
            throw std::runtime_error("Failed writing cpp_filtered_data.txt");
        }

        const double snr = 10.0 * std::log10(signal_power / error_power);
        const bool passed = mismatches == 0 && snr > 20.0;
        std::cout << std::setprecision(12)
                  << "Input samples: " << input.size() << '\n'
                  << "Taps: " << FIR_TAPS << " (symmetric half-taps: " << FIR_HALF_TAPS << ")\n"
                  << "Group delay: " << FIR_GROUP_DELAY << " samples\n"
                  << "Maximum error vs Python: " << max_error << '\n'
                  << "Comparison tolerance: " << tolerance << '\n'
                  << "Mismatched samples: " << mismatches << '\n'
                  << "Steady-state SNR: " << snr << " dB\n"
                  << (passed ? "PASS" : "FAIL") << '\n';

        // 6. Vitis uses this return value to decide whether verification passed.
        return passed ? 0 : 1;
    } catch (const std::exception& error) {
        std::cerr << "FAIL: " << error.what() << '\n';
        return 1;
    }
}
