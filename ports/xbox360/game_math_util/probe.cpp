#include "galaxy_math_abi.h"
#include "Game/Util/MathUtil.hpp"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstdint>
#include <cstring>
static void near(float v,float ref,float eps=2e-6f){assert(std::isfinite(v)&&std::abs(v-ref)<=eps);}
static void vec(const Vec3f& p,float x,float y,float z){near(p.x,x);near(p.y,y);near(p.z,z);}
static uint32_t bits(float v){uint32_t r;std::memcpy(&r,&v,sizeof r);return r;}
int main(){
    static_assert(sizeof(Vec3f)==12,"geometry ABI");
    const Vec3f a(0,0,0),b(4,0,0),up(0,1,0);
    Vec3f p(0,0,0),v(0,0,0);
    near(MR::calcPerpendicFootToLine(&p,Vec3f(2,3,1),a,b),0.5f);vec(p,2,0,0);
    near(MR::calcPerpendicFootToLine(&p,Vec3f(-2,3,1),a,b),-0.5f);vec(p,-2,0,0);
    near(MR::calcPerpendicFootToLineInside(&p,Vec3f(-2,3,1),a,b),0);vec(p,0,0,0);
    near(MR::calcPerpendicFootToLineInside(&p,Vec3f(8,3,1),a,b),1);vec(p,4,0,0);
    // Tangency stock: perpendicolare che cade sul segmento accettata,
    // oltre gli estremi l'uguaglianza è esclusa (rami originali < vs <=).
    assert(MR::checkHitSegmentSphere(Vec3f(2,1,0),a,b,1,&v));vec(v,0,1,0);
    assert(!MR::checkHitSegmentSphere(Vec3f(2,2,0),a,b,1,&v));
    assert(!MR::checkHitSegmentSphere(Vec3f(-1,0,0),a,b,1,&v));
    assert(!MR::checkHitSegmentSphere(Vec3f(5,0,0),a,b,1,&v));
    assert(MR::checkHitSegmentSphere(Vec3f(-0.5f,0.0f,0.0f),a,b,1,&v));vec(v,-1,0,0);
    assert(MR::checkHitSegmentSphere(Vec3f(4.5f,0.0f,0.0f),a,b,1,&v));vec(v,1,0,0);
    assert(MR::checkHitSegmentSphere(Vec3f(2,0,0),a,b,1,&v));vec(v,0,0,0);
    // Il ray-plane originale è orientato: normale verso il raggio opposta.
    assert(MR::checkHitSemilinePlane(&p,Vec3f(2,3,1),Vec3f(0,-2,0),a,up));vec(p,2,0,1);
    assert(!MR::checkHitSemilinePlane(&p,Vec3f(2,3,1),Vec3f(0,2,0),a,up));
    v.set(2,-4,6);assert(MR::calcReboundVelocity(&v,up,0.5f));vec(v,2,2,6);
    v.set(2,-4,6);assert(MR::calcReboundVelocity(&v,up,0.5f,0.25f));vec(v,0.5f,2,1.5f);
    v.set(2,4,6);assert(!MR::calcReboundVelocity(&v,up,0.5f));vec(v,2,4,6);
    v.set(0.6f,-0.8f,0.0f);assert(MR::calcReflectionVector(&v,up,1,0.5f));vec(v,0.6f,0.8f,0);
    v.set(0.6f,-0.25f,0.0f);assert(!MR::calcReflectionVector(&v,up,1,0.5f));vec(v,0.6f,0,0);
    v.set(3,4,0);assert(!MR::normalizeOrZero(&v));vec(v,0.6f,0.8f,0);
    v.set(0,0,0);assert(MR::normalizeOrZero(&v));vec(v,0,0,0);
    // Modulo del codice reale MR, necessario a rotaie chiuse e angoli.
    for(int i=-100;i<=100;i++){
      const float x=i/8.0f;
      near(MR::mod(x,3.0f),std::fmod(x,3.0f),0);
      assert(bits(MR::mod(x,3.0f))==bits(galaxy_nebula_fmodf(x,3.0f)));
    }
    near(MR::getEaseInOutValue(0,2,6,4),2);
    near(MR::getEaseInOutValue(2,2,6,4),4);
    near(MR::getEaseInOutValue(4,2,6,4),6);
    // Chiamata reale al setEuler della geometria: libm fusa del TU MathUtil.
    for(int i=-20;i<=20;i++){
        const float angle=i/16.0f;
        Quat4f q;MR::makeQuatRotateRadian(&q,Vec3f(0.0f,0.0f,angle));
        near(q.x,0);near(q.y,0);
        near(q.z,std::sin(angle*0.5f));near(q.w,std::cos(angle*0.5f));
        assert(bits(q.z)==bits(galaxy_nebula_sinf(angle*0.5f)));
        assert(bits(q.w)==bits(galaxy_nebula_cosf(angle*0.5f)));
    }
    std::puts("GALAXY_GAME_MATH_UTIL PASS: original projections, sphere/plane hits, rebound, normalize, modulo, easing and quaternion");
}
