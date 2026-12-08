#ifndef PROJECT1_OPTIMIZED_FIR_FILTER_H
#define PROJECT1_OPTIMIZED_FIR_FILTER_H

#include <ap_fixed.h>

static const int FIR_TAPS = 37;
static const int FIR_HALF_TAPS = (FIR_TAPS + 1) / 2;
static const int FIR_GROUP_DELAY = (FIR_TAPS - 1) / 2;

// Fixed-point quantization sized for DSP48E2 (27-bit pre-adder, 27x18 mult, 48-bit acc).
typedef ap_fixed<16, 3> data_t;     // Q3.13: range [-4, +4)
typedef ap_fixed<16, 1> coeff_t;    // Q1.15: range [-1, +1)
typedef ap_fixed<17, 4> pre_sum_t;  // Exact sum of two data_t samples
typedef ap_fixed<22, 5> prod_t;     // Narrowed product (17 fractional bits)
typedef ap_fixed<24, 6> acc_t;      // Accumulator for 19 products (no overflow)

// reset=true clears history, returns zero, and consumes no input sample.
// Otherwise one call consumes one sample and returns one causal FIR output.
data_t fir_filter(data_t input, bool reset = false);

#endif
