#include "fir_filter.h"
#include "fir_coefficients.h"

// Fixed-coefficient float baseline. No HLS optimization pragmas or file I/O.
// Preserve this direct form as the reference for later optimized experiments.
float fir_filter(float input, bool reset) {
    static float history[FIR_TAPS] = {};

    if (reset) {
        for (int k = 0; k < FIR_TAPS; ++k) {
            history[k] = 0.0f;
        }
        return 0.0f;
    }

    for (int k = FIR_TAPS - 1; k > 0; --k) {
        history[k] = history[k - 1];
    }
    history[0] = input;

    float accumulator = 0.0f;
    for (int k = 0; k < FIR_TAPS; ++k) {
        const float product = FIR_COEFFICIENTS[k] * history[k];
        accumulator = accumulator + product;
    }
    return accumulator;
}
