#include "galaxy_math_abi.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstdint>
#include <cstring>
static void near(double a,double b,double e){assert(std::isfinite(a)&&std::abs(a-b)<=e);}
template<class T,class U> static T bits(U a){static_assert(sizeof(T)==sizeof(U));T b;std::memcpy(&b,&a,sizeof b);return b;}
int main(){
    // Il riferimento è ancora la libm del sistema, non il symbolo isolato.
    for(int i=-256;i<=256;i++){
        const double a=i/32.0;
        near(galaxy_nebula_sin(a),std::sin(a),2e-14);
        near(galaxy_nebula_cos(a),std::cos(a),2e-14);
        near(galaxy_nebula_atan(a),std::atan(a),2e-14);
        near(galaxy_nebula_pow(1.25,a),std::pow(1.25,a),1e-12);
        near(galaxy_nebula_floor(a),std::floor(a),0);
        near(galaxy_nebula_round(a),std::round(a),0);
    }
    assert(bits<std::uint64_t>(galaxy_nebula_trunc(-0.25))==UINT64_C(0x8000000000000000));
    assert(bits<std::uint32_t>(galaxy_nebula_fmodf(-4.0f,2.0f))==UINT32_C(0x80000000));
    assert(std::isnan(galaxy_nebula_pow(-2.0,0.5)));
    assert(std::isnan(galaxy_nebula_asin(2.0)));
    near(galaxy_nebula_atan2(-0.0,-1.0),std::atan2(-0.0,-1.0),0);
    // C++ -> funzioni C reali, che a loro volta usano la libm Nebula isolata.
    Mtx m;Vec z={0,0,1};Vec p={1,0,0};
    const float pi=3.14159265358979323846f;
    NebulaMtxRotAxisRad(m,&z,pi/2);
    NebulaMtxMultVec(m,&p,&p);near(p.x,0,1e-6);near(p.y,1,1e-6);near(p.z,0,1e-6);
    Quaternion a={0,0,0,1},b={0,0,1,0},q={};
    NebulaQuatSlerp(&a,&b,&q,0.5f);
    near(q.z,std::sqrt(0.5),1e-6);near(q.w,std::sqrt(0.5),1e-6);
    Mtx44 projection;NebulaMtxPerspective(projection,90,2,1,100);
    near(projection[0][0],0.5,1e-6);near(projection[1][1],1,1e-6);
    std::puts("GALAXY_NEBULA_MATH_CLOSURE PASS: scoped libm, C/C++ ABI, rotation, slerp, perspective");
    return 0;
}
