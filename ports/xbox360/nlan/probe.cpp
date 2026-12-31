/* SPDX-License-Identifier: GPL-3.0-only */
// Actual sized original layout gate using only generated synthetic fixture.
#include <Game/Ui/Layout.hpp>
#include <Game/Ui/Pane.hpp>
#include <Game/Ui/DrawInfo.hpp>
#include <Game/Ui/Bounding.hpp>
#include <Game/Ui/Rect.hpp>
#include <Game/System/NebulaArena.hpp>
#include <nebula_module.h>
#if defined(GALAXY_NLYT_TARGET)
#include "arena_memory_x360.hpp"
#include <xsdk/log.h>
#else
#include <sys/mman.h>
#endif
#include "nlyt_plain.hpp"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include "synthetic_nlyt.hpp"

static void* allocate(void*,size_t n){return std::malloc(n);}
static void* reallocate(void*,void* p,size_t n){return std::realloc(p,n);}
static void deallocate(void*,void* p){std::free(p);}
static void* reserve(void*,uint64_t n){
#if defined(GALAXY_NLYT_TARGET)
    return n==galaxy360::arena::span_bytes?galaxy360::arena::reserve_game_span():galaxy360::arena::reserve(n);
#else
    auto p=mmap(nullptr,size_t(n),PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);return p==MAP_FAILED?nullptr:p;
#endif
}
static int commit(void*,void* p,uint64_t n){
#if defined(GALAXY_NLYT_TARGET)
    return galaxy360::arena::commit(p,n);
#else
    return mprotect(p,size_t(n),PROT_READ|PROT_WRITE)==0;
#endif
}
static bool release_ok=true;
static void release(void*,void* p,uint64_t n){
#if defined(GALAXY_NLYT_TARGET)
    release_ok=release_ok&&galaxy360::arena::release(p,n);
#else
    release_ok=release_ok&&munmap(p,size_t(n))==0;
#endif
}
static bool eq(float a,float b){return std::fabs(a-b)<1e-5f;}

static_assert(sizeof(UiLayoutHeader)==92&&sizeof(UiPaneData)==72&&sizeof(UiMaterialData)==296&&sizeof(UiFormData)==48);
static_assert(offsetof(UiLayoutHeader,mPaneTable)==72&&offsetof(UiPaneData,mPayload)==68&&offsetof(UiMaterialData,mForms)==104);
static_assert(sizeof(UiPictureData)==24&&sizeof(UiTextBoxData)==44&&sizeof(UiWindowData)==28&&sizeof(UiGroupData)==12&&sizeof(UiMapData)==6);

#include "NlanFixture.hpp"
#include "Game/Ui/NlanPlain360.hpp"
bool prove(const uint8_t* bytes){
    Ui::Layout layout,second;
    if(!layout.BuildPlainSized(bytes,sizeof synthetic_nlyt,nullptr)||!second.BuildPlainSized(bytes,sizeof synthetic_nlyt,nullptr))return false;
    auto* a=layout.FindPane("panel"); auto* marker=layout.FindPane("marker"); auto* duplicate=layout.GetOrder().mPanes[3];
    alignas(16) uint8_t anim[sizeof synthetic_nlan];std::memcpy(anim,synthetic_nlan,sizeof anim);
    if(layout.CreatePlainAnimSized(anim,sizeof anim-1))return false;
    anim[216]='x';if(layout.CreatePlainAnimSized(anim,sizeof anim))return false;
    anim[216]=synthetic_nlan[216];
    auto* t=layout.CreatePlainAnimSized(anim,sizeof anim);
    auto* t2=second.CreatePlainAnimSized(anim,sizeof anim);
    if(!t||!t2||t->mpRes==t2->mpRes||t->mpRes==reinterpret_cast<const UiAnimationHeader*>(anim)||
       t->GetFrameSize()!=20||!t->IsLoopData()||std::memcmp(anim,synthetic_nlan,sizeof anim))return false;
    std::memset(anim,0xa5,sizeof anim); // prove clone lifetime, no borrow of input
    layout.BindAnimation(t);second.BindAnimation(t2);
    auto test=[&](float f,float x,float y,bool visible){t->mFrame=f;layout.Animate(0);return eq(a->mTranslate.x,x)&&eq(a->mTranslate.y,y)&&marker->IsVisible()==visible&&duplicate->mTranslate.x==7.f&&second.FindPane("panel")->mTranslate.x==-12.5f;};
    if(!test(-1,-12.5,20.25,false)||!test(0,-12.5,20.25,false)||!test(2.5,-9.375,22.75,false)||!test(5,-2.5,25.25,false)||!test(10,7.5,30.25,true)||!test(15,17.5,35.25,true)||!test(25,27.5,40.25,false))return false;
    layout.SetAnimationEnable(t,false);t->mFrame=0;layout.Animate(0);if(a->mTranslate.x!=27.5f)return false;
    layout.SetAnimationEnable(t,true);if(!test(10,7.5,30.25,true))return false;
    layout.UnbindAnimation(t);t->mFrame=0;layout.Animate(0);if(a->mTranslate.x!=7.5f)return false;
    t2->mFrame=20;second.Animate(0);if(second.FindPane("panel")->mTranslate.x!=27.5f||a->mTranslate.x!=7.5f)return false;
    Ui::DrawInfo info;layout.CalculateMtx(info);if(!eq(a->mWorldMtx.mMtx[0][3],17.5f))return false;
    return true;
}
int main(){
    static_assert(sizeof synthetic_nlyt==632);
    alignas(16) uint8_t bytes[sizeof synthetic_nlyt],before[sizeof synthetic_nlyt];
    std::memcpy(bytes,synthetic_nlyt,sizeof bytes);
    std::memcpy(before,bytes,sizeof bytes);
    alignas(16) uint8_t native[sizeof synthetic_nlyt];
    uint16_t endian=0x0102;const bool big=*reinterpret_cast<const uint8_t*>(&endian)==1;
#if defined(GALAXY_NLYT_TARGET)
    if(!big||sizeof(void*)!=4)return 10;
#endif
    if(galaxy360::nlyt::normalize(bytes,sizeof bytes,native,sizeof native)!=galaxy360::nlyt::Result::Ok||
       std::memcmp(native,big?synthetic_nlyt_be:synthetic_nlyt,sizeof native)||std::memcmp(bytes,before,sizeof bytes))return 11;
    alignas(16) uint8_t an[sizeof synthetic_nlan];if(!galaxy_nlan::clone(synthetic_nlan,sizeof synthetic_nlan,an,sizeof an,big)||std::memcmp(an,big?synthetic_nlan_be:synthetic_nlan,sizeof an))return 12;
    bool ok=false;
    NebulaHostServices services{};services.version=NEBULA_GAME_API_VERSION;services.size=sizeof services;
    services.heap_alloc=allocate;services.heap_realloc=reallocate;services.heap_free=deallocate;
    services.memory_reserve=reserve;services.memory_commit=commit;services.memory_release=release;
    if(nebula_game_attach(&services)!=NEBULA_GAME_API_VERSION||nebula_host()!=&services)return 4;
    auto* root=NebulaArena::create(nullptr);if(!root)return 5;
    ok=prove(bytes)&&std::memcmp(bytes,before,sizeof bytes)==0;
    NebulaArena::destroy(root);
    if(!ok||!release_ok)return 6;
#if defined(GALAXY_NLYT_TARGET)
    xsdk_log_write("GALAXY_NLAN_NATIVE PASS actual Layout AnimTransformBasic pane translations=2 visibility=1 frames=8 clamp=1 duplicate_lookup=1 copies=2 disabled=1 unbound=1 invalid=2 source_destroyed=1 be_exact=1");
#else
    std::puts("GALAXY_NLAN_HOST PASS actual Layout AnimTransformBasic pane translations=2 visibility=1 frames=8 clamp=1 duplicate_lookup=1 copies=2 disabled=1 unbound=1 invalid=2 source_destroyed=1 native_exact=1");
#endif
    return 0;
}
