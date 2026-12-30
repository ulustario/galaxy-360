#include "galaxy_math_abi.h"
#include "Game/Particle/ParticleMath.hpp"
#include "Game/Map/RailPart.hpp"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstdint>
#include <cstring>
extern "C" void petari_euler_x(float,Mtx);
extern "C" void petari_builtin_pair(float,float*,float*);
static void near(float a,float b,float e=2e-6f){assert(std::isfinite(a)&&std::abs(a-b)<=e);}
static uint32_t bits(float v){uint32_t r;std::memcpy(&r,&v,sizeof r);return r;}
int main(){
    static_assert(sizeof(Vec3f)==12 && sizeof(Mtx34f)==48,"game object ABI");
    Mtx m;
    ParticleMath::xyzRotateMtx(0,0,0,m);
    for(int i=0;i<3;i++)for(int j=0;j<4;j++)near(m[i][j],i==j?1.0f:0.0f);
    ParticleMath::yzRotateMtx(16384,0,m);
    Vec z={0,0,1};NebulaMtxMultVec(m,&z,&z);near(z.x,1);near(z.y,0);near(z.z,0);
    Vec3f to(0,1,0);ParticleMath::dirMtx(to,m);z={0,0,1};NebulaMtxMultVec(m,&z,&z);near(z.x,0);near(z.y,1);near(z.z,0);
    const Mtx a={{2,0,0,3},{0,3,0,4},{0,0,0,5}};
    Vec3f scale,translation;ParticleMath::splitSRT(a,m,&scale,&translation);
    near(scale.x,2);near(scale.y,3);near(scale.z,0);near(translation.x,3);near(translation.y,4);near(translation.z,5);
    assert(m[0][0]==1&&m[1][1]==1&&m[2][2]==1);
    const float keys[]={0,2,0,0,4,10,0,0};
    near(ParticleMath::keyValue(-1,2,keys),2);near(ParticleMath::keyValue(2,2,keys),6);near(ParticleMath::keyValue(5,2,keys),10);
    LinearRailPart rail;rail.set(Vec3f(1,2,3),Vec3f(4,6,3));near(rail.mLength,5);
    near(rail.getNearestParam(Vec3f(2.5f,4.0f,3.0f),0),0.5f);near(rail.getNearestParam(Vec3f(-2,-2,3),0),0);near(rail.getNearestParam(Vec3f(7,10,3),0),1);
    rail.set(Vec3f(1,2,3),Vec3f(1,2,3));near(rail.getNearestParam(Vec3f(4,6,3),0),0);
    for(int i=-128;i<=128;i++){
        const float angle=i/32.0f;
        petari_euler_x(angle,m);
        near(m[2][1],std::sin(angle));near(m[1][1],std::cos(angle));
        // Bit uguali alla libm isolata del modulo originale.
        assert(bits(m[2][1])==bits(galaxy_nebula_sinf(angle))&&bits(m[1][1])==bits(galaxy_nebula_cosf(angle)));
        float sn,cs;petari_builtin_pair(angle,&sn,&cs);
        assert(bits(sn)==bits(galaxy_nebula_sinf(angle))&&bits(cs)==bits(galaxy_nebula_cosf(angle)));
    }
    std::puts("GALAXY_PETARI_MATH PASS: original particle and rail objects, Hermite, geometry private libm");
}
