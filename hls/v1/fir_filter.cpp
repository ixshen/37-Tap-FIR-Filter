#include "fir_filter.h"
#include "fir_coefficients.h"

// Optimization Version 1:
// Complete array partitioning + shift-loop unrolling.
// MAC loop remains unchanged for comparison.

float fir_filter(float input, bool reset) {

    static float history[FIR_TAPS] = {};

    // Optimization 1: Partition the history array completely.
    #pragma HLS ARRAY_PARTITION variable=history complete dim=1

    if (reset) {
        RESET_LOOP:
        for (int k = 0; k < FIR_TAPS; ++k) {
            history[k] = 0.0f;
        }
        return 0.0f;
    }

    // Optimization 2: Unroll the sample-history shift.
    SHIFT_LOOP:
    for (int k = FIR_TAPS - 1; k > 0; --k) {
        #pragma HLS UNROLL
        history[k] = history[k - 1];
    }

    history[0] = input;

    // Original sequential MAC calculation.
    float accumulator = 0.0f;

    MAC_LOOP:
    for (int k = 0; k < FIR_TAPS; ++k) {
        const float product =
            FIR_COEFFICIENTS[k] * history[k];

        accumulator = accumulator + product;
    }

    return accumulator;
}

