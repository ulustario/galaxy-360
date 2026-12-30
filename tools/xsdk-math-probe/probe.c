/* GPL-3.0-compatible test local to galaxy-360.
   Build the pinned Nebula math translation unit in place; no assets or
   copyrighted recordings/data and no copied vendor SDK source. */
#include <nebula_types.h>
#include <nebula_math.h>
#include <stdint.h>
#include <math.h>
#include <stdio.h>
#include <string.h>
#include <assert.h>

_Static_assert(sizeof(s8)==1 && sizeof(s16)==2 && sizeof(s32)==4 && sizeof(s64)==8,"Nebula fixed widths");
_Static_assert(sizeof(f32)==4 && sizeof(f64)==8,"IEEE binary32/binary64 required");
_Static_assert(sizeof(Vec)==12 && sizeof(Quaternion)==16 && sizeof(Mtx)==48 && sizeof(Mtx44)==64,"native geometry ABI");
#ifndef GALAXY_MATH_HOST
_Static_assert(sizeof(void*)==4 && __BYTE_ORDER__==__ORDER_BIG_ENDIAN__,"Xenon PPC32 BE");
#endif
#ifdef NDEBUG
#error "Regression asserts must remain active"
#endif

static void nearf(float got,float expected,float epsilon){
    assert(isfinite(got)&&fabsf(got-expected)<=epsilon);
}
static uint32_t bits(float v){
    uint32_t i;memcpy(&i,&v,sizeof i);return i;
}
int main(void){
    // Exact integer-valued affine reference, not a second implementation.
    Mtx a={{2,0,0,1},{0,3,0,-2},{0,0,4,5}};
    Mtx b={{0,-1,0,4},{1,0,0,2},{0,0,1,-1}};
    const Mtx want={{0,-2,0,9},{3,0,0,4},{0,0,4,1}};
    Mtx c,alias,inv;
    NebulaMtxConcat(a,b,c);
    for(unsigned i=0;i<3;i++)for(unsigned j=0;j<4;j++)assert(c[i][j]==want[i][j]);
    NebulaMtxCopy(a,alias);
    NebulaMtxConcat(alias,b,alias);
    assert(memcmp(c,alias,sizeof(Mtx))==0);
    NebulaMtxCopy(b,alias);
    NebulaMtxConcat(a,alias,alias);
    assert(memcmp(c,alias,sizeof(Mtx))==0);
    Vec p={1,2,3},v={0};
    NebulaMtxMultVec(c,&p,&v);
    assert(v.x==5&&v.y==7&&v.z==13);
    assert(NebulaMtxInverse(c,inv));
    NebulaMtxMultVec(inv,&v,&v);
    nearf(v.x,p.x,1e-5f);nearf(v.y,p.y,1e-5f);nearf(v.z,p.z,1e-5f);
    Mtx zero={{0}};
    memset(inv,0x55,sizeof inv);Mtx snapshot;memcpy(snapshot,inv,sizeof inv);
    assert(!NebulaMtxInverse(zero,inv)&&memcmp(snapshot,inv,sizeof inv)==0);
    Vec n={3,4,0};NebulaVecNormalize(&n,&n);
    nearf(n.x,0.6f,1e-6f);nearf(n.y,0.8f,1e-6f);
    nearf(NebulaVecMag(&n),1.0f,1e-6f);
    Quaternion q={0,0,0,1};NebulaMtxQuat(c,&q);
    NebulaMtxMultVec(c,&p,&v);
    assert(v.x==p.x&&v.y==p.y&&v.z==p.z);
    // Compare the actual large-angle 192-bit integer reducer against
    // an independent system libm, not Nebula's own replacement libm.
    uint32_t rng=0x21abcdefu;
    unsigned tested=0;
    for(unsigned i=0;i<2048;i++){
        rng=rng*1664525u+1013904223u;
        float angle;memcpy(&angle,&rng,sizeof angle);
        if(!isfinite(angle))continue;
        float s,c;NebulaSinCos(angle,&s,&c);
        nearf(s,(float)sin((double)angle),2.5e-7f);
        nearf(c,(float)cos((double)angle),2.5e-7f);
        ++tested;
    }
    assert(tested>=2000);
    const float angles[]={1.25f,3.0e35f,-2.5f};
    float ss[3],cc[3];
    NebulaSinCos3(angles[0],angles[1],angles[2],ss,cc);
    for(unsigned i=0;i<3;i++){
        float s,c;NebulaSinCos(angles[i],&s,&c);
        assert(bits(ss[i])==bits(s)&&bits(cc[i])==bits(c));
    }
    printf("GALAXY_NEBULA_NATIVE_MATH PASS: matrix ABI, aliases, inverse, quaternion, %u binary32 angles\n",tested);
    return 0;
}
