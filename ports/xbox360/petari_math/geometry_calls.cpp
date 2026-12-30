#include <nebula_types.h>
#include <nebula_geometry.hpp>
// Esercita gli header originali dei game object; questo TU è anche rimappato
// perché setEulerX contiene davvero Angle::libSin/libCos.
extern "C" void petari_euler_x(float angle,Mtx m){
    Rot3f local;
    local.set(1,0,0,0,0,1,0,0,0,0,1,0);
    local.setEulerX(angle);
    NebulaMtxCopy(local,m);
}
// Stessa forma di builtin che UiCommon.hpp usa. Può generare sincosf.
extern "C" void petari_builtin_pair(float a,float* s,float* c){
    *s=__builtin_sinf(a);*c=__builtin_cosf(a);
}
