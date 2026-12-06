// GPP throughput benchmark for the baseline C++ fir_filter() (hls/baseline).
// Build: g++ -O2 -std=c++17 -I../hls/baseline gpp_bench.cpp ../hls/baseline/fir_filter.cpp -o gpp_bench
// Processing time only; file I/O excluded.
#include "fir_filter.h"
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <vector>

static std::vector<double> rd(const char* f){std::ifstream i(f);std::vector<double>v;double d;while(i>>d)v.push_back(d);return v;}

int main(){
    auto x=rd("../data/signal_data.txt"), c=rd("../data/clean_data.txt");
    const int N=(int)x.size(), REPS=2000, RUNS=7, D=FIR_GROUP_DELAY;
    std::vector<float> xf(x.begin(),x.end()), y(N);
    volatile float sink=0; std::vector<double> t;
    for(int r=0;r<RUNS;++r){
        auto t0=std::chrono::steady_clock::now();
        for(int k=0;k<REPS;++k){ fir_filter(0.0f,true); for(int n=0;n<N;++n) y[n]=fir_filter(xf[n]); sink=sink+y[N-1]; }
        auto t1=std::chrono::steady_clock::now();
        t.push_back(std::chrono::duration<double>(t1-t0).count()/REPS);
    }
    std::sort(t.begin(),t.end()); double tm=t[RUNS/2];
    double ps=0,pn=0; for(int n=FIR_TAPS-1;n<N;++n){double cc=c[n-D];ps+=cc*cc;pn+=(y[n]-cc)*(y[n]-cc);}
    std::printf("C++ serial fir_filter -O2 : %10.2f us / %d samples | %8.4f MSPS | %9.2f ns/sample | SNR %.4f dB\n",
        tm*1e6,N,N/tm/1e6,tm/N*1e9,10*std::log10(ps/pn));
}
