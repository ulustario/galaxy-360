/* Conserva gli algoritmi/notice originali. GCC C non possiede __builtin_bit_cast.
 * La conversione tramite memcpy mantiene i bit su entrambe le endianità. */
#include "libm_scope.h"
#if !defined(__clang__)
#define __builtin_bit_cast(T, value) __extension__ ({ \
    __typeof__(value) src_ = (value); T dst_; \
    _Static_assert(sizeof(src_)==sizeof(dst_),"bit cast widths"); \
    __builtin_memcpy(&dst_, &src_, sizeof(dst_)); dst_; })
#endif
/* Impedisce che le chiamate esplicite ai builtin tornino al CRT. */
#define __builtin_trunc galaxy_nebula_trunc
#define __builtin_round galaxy_nebula_round
#include NEBULA_LIBM_SOURCE
