#ifndef PROJECT1_FIXED_FIR_FILTER_H
#define PROJECT1_FIXED_FIR_FILTER_H

static const int FIR_TAPS = 37;
static const int FIR_GROUP_DELAY = (FIR_TAPS - 1) / 2;

// reset=true clears history, returns zero, and consumes no input sample.
// Otherwise one call consumes one sample and returns one causal FIR output.
// The 37 coefficients are internal compile-time constants.
float fir_filter(float input, bool reset = false);

#endif
