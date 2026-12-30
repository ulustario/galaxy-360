#pragma once
#include <nebula_types.h>
#include <nebula_math.h>
#include <float.h>
#include <stddef.h>
#include <limits.h>
#if defined(__cplusplus)
#define GALAXY_ABI_ASSERT(c,m) static_assert(c,m)
extern "C" {
#else
#define GALAXY_ABI_ASSERT(c,m) _Static_assert(c,m)
#endif
/* ABI reale condivisa da C e C++: nessuna struttura dati serializzata direttamente. */
GALAXY_ABI_ASSERT(CHAR_BIT==8 && sizeof(s32)==4 && sizeof(s64)==8,"integer ABI");
GALAXY_ABI_ASSERT(sizeof(f32)==4 && sizeof(f64)==8 && FLT_RADIX==2 && FLT_MANT_DIG==24 && DBL_MANT_DIG==53,"float ABI");
GALAXY_ABI_ASSERT(sizeof(Vec)==12 && offsetof(Vec,z)==8 && sizeof(Quaternion)==16 && offsetof(Quaternion,w)==12,"vector ABI");
GALAXY_ABI_ASSERT(sizeof(Mtx)==48 && sizeof(Mtx44)==64,"matrix ABI");
#if defined(GALAXY_XENON_NATIVE_MATH)
GALAXY_ABI_ASSERT(sizeof(void*)==4 && sizeof(long)==4 && __BYTE_ORDER__==__ORDER_BIG_ENDIAN__,"PPC32 big-endian ABI");
#if defined(__SSE2__) || defined(__ARM_NEON) || defined(_M_ARM64)
#error "Native Xenon math must use the scalar implementation"
#endif
#endif
/* Symboli privati: il CRT dell'host/XDK mantiene le proprie funzioni standard. */
double galaxy_nebula_trunc(double);
double galaxy_nebula_floor(double);
double galaxy_nebula_round(double);
double galaxy_nebula_sin(double);
double galaxy_nebula_cos(double);
double galaxy_nebula_tan(double);
double galaxy_nebula_atan(double);
double galaxy_nebula_atan2(double,double);
double galaxy_nebula_asin(double);
double galaxy_nebula_acos(double);
double galaxy_nebula_pow(double,double);
float galaxy_nebula_sinf(float);
float galaxy_nebula_cosf(float);
float galaxy_nebula_tanf(float);
float galaxy_nebula_atanf(float);
float galaxy_nebula_asinf(float);
float galaxy_nebula_acosf(float);
float galaxy_nebula_floorf(float);
float galaxy_nebula_ceilf(float);
float galaxy_nebula_atan2f(float,float);
float galaxy_nebula_powf(float,float);
float galaxy_nebula_fmodf(float,float);
long galaxy_nebula_lround(double);
#ifdef __cplusplus
}
#endif
#undef GALAXY_ABI_ASSERT
