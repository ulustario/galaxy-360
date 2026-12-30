#include "galaxy_math_abi.h"
// Se GCC fonde sin/cos, usa le due implementazioni originali isolate,
// non il sincos del CRT. La ABI segue GNU C (ordine: seno, coseno).
extern "C" void galaxy_nebula_sincos(double a,double* s,double* c){
    *s=galaxy_nebula_sin(a);*c=galaxy_nebula_cos(a);
}
extern "C" void galaxy_nebula_sincosf(float a,float* s,float* c){
    *s=galaxy_nebula_sinf(a);*c=galaxy_nebula_cosf(a);
}
