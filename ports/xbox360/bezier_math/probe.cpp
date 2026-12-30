#include "galaxy_math_abi.h"
#include "Game/Map/BezierRail.hpp"
#include "Game/Map/RailPart.hpp"
#include "Game/Util/Tunable.hpp"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstdint>
static void near(float v,float ref,float eps=2e-6f){assert(std::isfinite(v)&&std::abs(v-ref)<=eps);}
static void vec(const Vec3f& p,float x,float y,float z){near(p.x,x);near(p.y,y);near(p.z,z);}
// Integrale analitico della velocità (3,6t,0), indipendente dal Simpson del gioco.
// Il TU originale dimezza deliberatamente i pesi agli estremi: sottraiamo
// il relativo contributo dal vero integrale, con passo t/(2*10).
static double analytic_stock_length(double t){
    const double arc=1.5*t*std::sqrt(1.0+4.0*t*t)+0.75*std::asinh(2.0*t);
    const double ends=(t/20.0)*(3.0+3.0*std::sqrt(1.0+4.0*t*t))/6.0;
    return arc-ends;
}
int main(){
    static_assert(sizeof(BezierRailPart)==52 && sizeof(Vec3f)==12,"rail geometry layout");
    // Questa curva cubica è esattamente (3t,3t²,0).
    const Vec3f p0(0,0,0),p1(1,0,0),p2(2,1,0),p3(3,3,0);
    BezierRailPart curve;
    curve.set(p0,p1,p2,p3);
    for(int i=0;i<=16;i++){
        const float t=i/16.0f;
        Vec3f p,v;curve.calcPos(&p,t);curve.calcVelocity(&v,t);
        vec(p,3*t,3*t*t,0);vec(v,3,6*t,0);
        const float len=curve.getLength(0,t,10);
        near(len,(float)analytic_stock_length(t),2.0f/1024);
        // Il valore originale è quantizzato a 1/1024.
        assert(len*1024==(int)(len*1024));
    }
    const float full=curve.getLength(0,1,10);
    near(curve.mLength,full,0);
    near(curve.getParam((float)analytic_stock_length(0.5)),0.5f,0.004f);
    near(curve.getNearestParam(Vec3f(1.5f,0.75f,0.0f),0.125f),0.5f,0);
    // Dispatch effettivo RailPart su parte Bezier reale; stack, niente allocatore fittizio.
    RailPart rail;
    rail.mRailPartBezier=&curve;
    Vec3f p,v;rail.calcPos(&p,0.5f);rail.calcVelocity(&v,0.5f);
    vec(p,1.5f,0.75f,0);vec(v,3,3,0);
    near(rail.getTotalLength(),full,0);near(rail.getLength(0,1,10),full,0);
    near(rail.getParam((float)analytic_stock_length(0.5)),0.5f,0.004f);
    near(rail.getNearestParam(Vec3f(1.5f,0.75f,0.0f),0.125f),0.5f,0);
    // Il caso stock di una rotaia di lunghezza zero.
    BezierRailPart degenerate;degenerate.set(p0,p0,p0,p0);
    near(degenerate.mLength,0,0);near(degenerate.getParam(10),0,0);
    degenerate.calcPos(&p,0.5f);degenerate.calcVelocity(&v,0.5f);
    vec(p,0,0,0);vec(v,0,0,0);
    // Veri record della TU BezierRail, nessuna modifica dei loro valori.
    const char* names[]={"BezierRail.cLengthSegments","BezierRail.cParamTolerance","BezierRail.cParamIterations","BezierRail.cDirectionStep","BezierRail.cNearestSampleStep"};
    const double expected[]={10,(double)0.01f,5,(double)0.01f,100};
    for(unsigned i=0;i<5;i++){
        double now=0,original=0;
        assert(nebula::getTunable(names[i],&now,&original)&&now==expected[i]&&original==expected[i]);
    }
    std::printf("GALAXY_BEZIER_RAIL PASS: 17 analytic curve samples, velocity, quantized length=%.6f, nearest, dispatch, 5 stock records\n",full);
}
