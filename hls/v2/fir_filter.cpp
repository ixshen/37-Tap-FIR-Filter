
#include "fir_filter.h"
#include "fir_coefficients.h"

// Optimization Version 2
// Complete partitioning, loop unrolling,
// parallel MAC, balanced reduction tree,
// and function pipelining.

float fir_filter(float input, bool reset) {

    #pragma HLS PIPELINE II=1

    static float history[FIR_TAPS] = {};
    #pragma HLS ARRAY_PARTITION variable=history complete dim=1

    float output = 0.0f;

    if (reset) {

        RESET_LOOP:
        for (int k = 0; k < FIR_TAPS; ++k) {
            #pragma HLS UNROLL
            history[k] = 0.0f;
        }

    } else {

        // Step 1: Shift sample history in parallel.
        SHIFT_LOOP:
        for (int k = FIR_TAPS - 1; k > 0; --k) {
            #pragma HLS UNROLL
            history[k] = history[k - 1];
        }

        history[0] = input;

        // Step 2: Calculate all 37 products in parallel.
        float products[FIR_TAPS];
        #pragma HLS ARRAY_PARTITION variable=products complete dim=1

        MULT_LOOP:
        for (int k = 0; k < FIR_TAPS; ++k) {
            #pragma HLS UNROLL
            products[k] = FIR_COEFFICIENTS[k] * history[k];
        }

        // Step 3: Balanced floating-point addition tree.
        // This arrangement is specific to FIR_TAPS = 37.

        float stage1[19];
        float stage2[10];
        float stage3[5];
        float stage4[3];
        float stage5[2];

        #pragma HLS ARRAY_PARTITION variable=stage1 complete dim=1
        #pragma HLS ARRAY_PARTITION variable=stage2 complete dim=1
        #pragma HLS ARRAY_PARTITION variable=stage3 complete dim=1
        #pragma HLS ARRAY_PARTITION variable=stage4 complete dim=1
        #pragma HLS ARRAY_PARTITION variable=stage5 complete dim=1

        // 37 -> 19
        REDUCE_1:
        for (int k = 0; k < 18; ++k) {
            #pragma HLS UNROLL
            stage1[k] = products[2*k] + products[2*k+1];
        }
        stage1[18] = products[36];

        // 19 -> 10
        REDUCE_2:
        for (int k = 0; k < 9; ++k) {
            #pragma HLS UNROLL
            stage2[k] = stage1[2*k] + stage1[2*k+1];
        }
        stage2[9] = stage1[18];

        // 10 -> 5
        REDUCE_3:
        for (int k = 0; k < 5; ++k) {
            #pragma HLS UNROLL
            stage3[k] = stage2[2*k] + stage2[2*k+1];
        }

        // 5 -> 3
        REDUCE_4:
        for (int k = 0; k < 2; ++k) {
            #pragma HLS UNROLL
            stage4[k] = stage3[2*k] + stage3[2*k+1];
        }
        stage4[2] = stage3[4];

        // 3 -> 2
        stage5[0] = stage4[0] + stage4[1];
        stage5[1] = stage4[2];

        // 2 -> 1
        output = stage5[0] + stage5[1];
    }

    return output;
}