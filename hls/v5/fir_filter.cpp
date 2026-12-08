#include "fir_filter.h"
#include "fir_coefficients.h"

// Shared symmetric pre-add + DSP multiply unit.
// Kept out-of-line so HLS time-multiplexes 19 symmetric taps onto 5 DSP48E2 slices.
static prod_t sym_dsp_mul(data_t a, data_t b, coeff_t c) {
#pragma HLS INLINE off
#pragma HLS PIPELINE II=1
    const pre_sum_t sum = pre_sum_t(a) + pre_sum_t(b);
    const prod_t prod = sum * c;
#pragma HLS BIND_OP variable=prod op=mul impl=dsp
    return prod;
}

// Optimized fixed-point symmetric FIR folded to II=4 (52.08 MSPS at 208.3 MHz / 4.80 ns).
data_t fir_filter(data_t input, bool reset) {
#pragma HLS PIPELINE II=4
#pragma HLS ALLOCATION function instances=sym_dsp_mul limit=5

    static data_t history[FIR_TAPS] = {};
#pragma HLS ARRAY_PARTITION variable=history complete dim=1

    if (reset) {
        for (int k = 0; k < FIR_TAPS; ++k) {
#pragma HLS UNROLL
            history[k] = data_t(0);
        }
    } else {
        for (int k = FIR_TAPS - 1; k > 0; --k) {
#pragma HLS UNROLL
            history[k] = history[k - 1];
        }
        history[0] = input;
    }

    prod_t prods[FIR_HALF_TAPS];
#pragma HLS ARRAY_PARTITION variable=prods complete dim=1

    for (int k = 0; k < FIR_HALF_TAPS - 1; ++k) {
#pragma HLS UNROLL
        prods[k] = sym_dsp_mul(history[k], history[FIR_TAPS - 1 - k], FIR_SYM_COEFFS[k]);
    }
    prods[FIR_HALF_TAPS - 1] = sym_dsp_mul(history[FIR_GROUP_DELAY], data_t(0), FIR_SYM_COEFFS[FIR_HALF_TAPS - 1]);

    // Balanced 5-level binary adder tree for 19 products.
    const acc_t s1_0 = acc_t(prods[0])  + acc_t(prods[1]);
    const acc_t s1_1 = acc_t(prods[2])  + acc_t(prods[3]);
    const acc_t s1_2 = acc_t(prods[4])  + acc_t(prods[5]);
    const acc_t s1_3 = acc_t(prods[6])  + acc_t(prods[7]);
    const acc_t s1_4 = acc_t(prods[8])  + acc_t(prods[9]);
    const acc_t s1_5 = acc_t(prods[10]) + acc_t(prods[11]);
    const acc_t s1_6 = acc_t(prods[12]) + acc_t(prods[13]);
    const acc_t s1_7 = acc_t(prods[14]) + acc_t(prods[15]);
    const acc_t s1_8 = acc_t(prods[16]) + acc_t(prods[17]);
    const acc_t s1_9 = acc_t(prods[18]);

    const acc_t s2_0 = s1_0 + s1_1;
    const acc_t s2_1 = s1_2 + s1_3;
    const acc_t s2_2 = s1_4 + s1_5;
    const acc_t s2_3 = s1_6 + s1_7;
    const acc_t s2_4 = s1_8 + s1_9;

    const acc_t s3_0 = s2_0 + s2_1;
    const acc_t s3_1 = s2_2 + s2_3;
    const acc_t s3_2 = s2_4;

    const acc_t s4_0 = s3_0 + s3_1;
    const acc_t acc  = s4_0 + s3_2;

    return reset ? data_t(0) : data_t(acc);
}
