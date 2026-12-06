
#include "fir_filter.h"
#include "fir_coefficients.h"

// Optimization Version 3
// Symmetric 37-tap FIR filter
//
// Optimizations:
// 1. Complete history array partitioning
// 2. Fully unrolled reset and shift loops
// 3. Coefficient symmetry: 37 -> 19 multipliers
// 4. Parallel floating-point operations
// 5. Balanced reduction tree
// 6. Function pipeline with target II = 1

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

        // Step 1: Shift the history registers in parallel.
        SHIFT_LOOP:
        for (int k = FIR_TAPS - 1; k > 0; --k) {
            #pragma HLS UNROLL
            history[k] = history[k - 1];
        }

        history[0] = input;

        // Step 2: Symmetric pair pre-addition and
        // multiplication.
        //
        // h[k] * (history[k] + history[36-k])
        // for k = 0 to 17.
        //
        // Center tap:
        // h[18] * history[18]

        float products[19];
        #pragma HLS ARRAY_PARTITION variable=products complete dim=1

        SYMMETRIC_MAC_LOOP:
        for (int k = 0; k < 18; ++k) {
            #pragma HLS UNROLL

            float pair_sum =
                history[k] + history[FIR_TAPS - 1 - k];

            products[k] =
                FIR_COEFFICIENTS[k] * pair_sum;
        }

        products[18] =
            FIR_COEFFICIENTS[18] * history[18];

        // Step 3: Balanced addition tree
        // for the 19 multiplication results.

        float stage1[10];
        float stage2[5];
        float stage3[3];
        float stage4[2];

        #pragma HLS ARRAY_PARTITION variable=stage1 complete dim=1
        #pragma HLS ARRAY_PARTITION variable=stage2 complete dim=1
        #pragma HLS ARRAY_PARTITION variable=stage3 complete dim=1
        #pragma HLS ARRAY_PARTITION variable=stage4 complete dim=1

        // 19 -> 10
        REDUCE_1:
        for (int k = 0; k < 9; ++k) {
            #pragma HLS UNROLL
            stage1[k] =
                products[2*k] + products[2*k+1];
        }
        stage1[9] = products[18];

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

    return output;
}
