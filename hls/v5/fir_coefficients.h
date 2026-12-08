// Half-table of the 37 symmetric linear-phase coefficients from Task 1.
// coeffs.txt is read by the testbench to verify symmetry and these 19 values.
#ifndef PROJECT1_OPTIMIZED_FIR_COEFFICIENTS_H
#define PROJECT1_OPTIMIZED_FIR_COEFFICIENTS_H

#include "fir_filter.h"

static const coeff_t FIR_SYM_COEFFS[FIR_HALF_TAPS] = {
    coeff_t(-0.0054814194394046311),
    coeff_t(-0.0061119344627123219),
    coeff_t(0.0029601141540084672),
    coeff_t(0.012869711280754573),
    coeff_t(0.0053760694757769515),
    coeff_t(-0.018673700684135937),
    coeff_t(-0.024104257805132735),
    coeff_t(0.011545045936864421),
    coeff_t(0.045566310378195515),
    coeff_t(0.016738262502202242),
    coeff_t(-0.050880499020867186),
    coeff_t(-0.057814179229507594),
    coeff_t(0.02459625324017705),
    coeff_t(0.087017358622524799),
    coeff_t(0.028885698567829972),
    coeff_t(-0.079889536013392409),
    coeff_t(-0.083047778898326527),
    coeff_t(0.032462583532624108),
    coeff_t(0.10586007586956897)
};

#endif
