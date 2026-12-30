#pragma once
/* Compatibilita' C GCC limitata al bit-cast esistente nel sorgente pinned.
 * Non ridefinire il builtin C++/Clang, non alterare i bit endian. */
#if !defined(__cplusplus) && !defined(__clang__)
#define __builtin_bit_cast(T, value) __extension__ ({ \
    __typeof__(value) src_=(value); T dst_; \
    _Static_assert(sizeof(dst_)==sizeof(src_), "bit cast widths"); \
    __builtin_memcpy(&dst_, &src_, sizeof(dst_)); dst_; })
#endif
