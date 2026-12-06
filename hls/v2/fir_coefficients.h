// Fixed 37-tap coefficients selected in Task 1.
// The f suffix means a 32-bit floating-point value.
// coeffs.txt is read by the testbench to verify this table.
#ifndef PROJECT1_FIXED_FIR_COEFFICIENTS_H
#define PROJECT1_FIXED_FIR_COEFFICIENTS_H

#include "fir_filter.h"

static const float FIR_COEFFICIENTS[FIR_TAPS] = {
    -0.00548141962f,
    -0.00611193432f,
    0.00296011404f,
    0.012869711f,
    0.00537606934f,
    -0.0186737012f,
    -0.024104258f,
    0.0115450462f,
    0.0455663092f,
    0.016738262f,
    -0.0508804992f,
    -0.0578141809f,
    0.0245962534f,
    0.0870173573f,
    0.0288856979f,
    -0.0798895359f,
    -0.0830477774f,
    0.032462582f,
    0.105860077f,
    0.032462582f,
    -0.0830477774f,
    -0.0798895359f,
    0.0288856979f,
    0.0870173573f,
    0.0245962534f,
    -0.0578141809f,
    -0.0508804992f,
    0.016738262f,
    0.0455663092f,
    0.0115450462f,
    -0.024104258f,
    -0.0186737012f,
    0.00537606934f,
    0.012869711f,
    0.00296011404f,
    -0.00611193432f,
    -0.00548141962f
};

#endif
