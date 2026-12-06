
#include "fir_filter.h"
#include "fir_coefficients.h"
#include <ap_fixed.h>

// Optimization Version 4:
// Symmetric FIR with fixed-point internal arithmetic.
//
// Retained from V3:
// - 37-tap symmetric architecture
// - Fully unrolled shift and reset loops
// - Parallel multiplications
// - Balanced adder tree
// - Pipeline target II = 1
//
// New:
// - Fixed-point history and coefficients
// - Fixed-point pre-addition, multiplication,
//   and accumulation
// - Float input/output interface retained

typedef ap_fixed<28, 6, AP_RND_CONV, AP_SAT> sample_t;
typedef ap_fixed<24, 2, AP_RND_CONV, AP_SAT> coeff_t;
typedef ap_fixed<29, 7> pair_t;
typedef ap_fixed<42, 10> product_t;
typedef ap_fixed<46, 14> accum_t;

float fir_filter(float input, bool reset) {

    #pragma HLS PIPELINE II=1

    static sample_t history[FIR_TAPS] = {};
    #pragma HLS ARRAY_PARTITION variable=history complete dim=1

    accum_t output = 0;

    if (reset) {

        RESET_LOOP:
        for (int k = 0; k < FIR_TAPS; ++k) {
            #pragma HLS UNROLL
            history[k] = 0;
        }

    } else {

        // Step 1: Shift the sample history.
        SHIFT_LOOP:
        for (int k = FIR_TAPS - 1; k > 0; --k) {
            #pragma HLS UNROLL
            history[k] = history[k - 1];
        }

        // Convert the external float input to fixed-point.
        history[0] = (sample_t)input;

        // Step 2: Symmetric pre-addition and multiplication.
        // 18 symmetric pairs + 1 center tap.

        product_t products[19];
        #pragma HLS ARRAY_PARTITION variable=products complete dim=1

        SYMMETRIC_MAC_LOOP:
        for (int k = 0; k < 18; ++k) {
            #pragma HLS UNROLL

            pair_t pair_sum =
                (pair_t)(history[k] +
                         history[FIR_TAPS - 1 - k]);

            coeff_t coefficient =
                (coeff_t)FIR_COEFFICIENTS[k];

            products[k] =
                (product_t)(pair_sum * coefficient);
        }

        // Center coefficient.
        coeff_t center_coefficient =
            (coeff_t)FIR_COEFFICIENTS[18];

        products[18] =
            (product_t)(history[18] * center_coefficient);

        // Step 3: Balanced fixed-point addition tree.

        accum_t stage1[10];
        accum_t stage2[5];
        accum_t stage3[3];
        accum_t stage4[2];

        #pragma HLS ARRAY_PARTITION variable=stage1 complete dim=1
        #pragma HLS ARRAY_PARTITION variable=stage2 complete dim=1
        #pragma HLS ARRAY_PARTITION variable=stage3 complete dim=1
        #pragma HLS ARRAY_PARTITION variable=stage4 complete dim=1

        // 19 -> 10
        REDUCE_1:
        for (int k = 0; k < 9; ++k) {
            #pragma HLS UNROLL
            stage1[k] =
                (accum_t)products[2*k] +
                (accum_t)products[2*k+1];
        }
        stage1[9] = (accum_t)products[18];

        // 10 -> 5
        REDUCE_2:
        for (int k = 0; k < 5; ++k) {
            #pragma HLS UNROLL
            stage2[k] =
                stage1[2*k] + stage1[2*k+1];
        }

        // 5 -> 3
        stage3[0] = stage2[0] + stage2[1];
        stage3[1] = stage2[2] + stage2[3];
        stage3[2] = stage2[4];

        // 3 -> 2
        stage4[0] = stage3[0] + stage3[1];
        stage4[1] = stage3[2];

        // 2 -> 1
        output = stage4[0] + stage4[1];
    }

    // Convert fixed-point output back to float.
    return output.to_float();
}
