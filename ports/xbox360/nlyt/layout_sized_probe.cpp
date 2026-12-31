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

bool prove(const uint8_t* bytes){
    Ui::Layout layout,second;
    if(layout.BuildPlainSized(bytes,sizeof synthetic_nlyt-1,nullptr)||layout.mpRootPane||layout.mpGroupContainer)return false;
    alignas(16) uint8_t bad[sizeof synthetic_nlyt];std::memcpy(bad,bytes,sizeof bad);
    const auto at=galaxy360::nlyt::le32(bad+72);
    bad[at+5*4]=0; // rompe first slot root in canonical hash
    if(layout.BuildPlainSized(bad,sizeof bad,nullptr)||layout.mpRootPane||layout.mpGroupContainer)return false;
    if(!second.BuildPlainSized(bytes,sizeof synthetic_nlyt,nullptr)||!second.FindPane("panel"))return false;
    // The test fixture contains ONLY plain/bounding panes and groups.
    // No material/font/texture accessor is required or faked.
    if(!layout.BuildPlainSized(bytes,sizeof synthetic_nlyt,nullptr)||layout.BuildPlainSized(bytes,sizeof synthetic_nlyt,nullptr)||!layout.mpRootPane||!layout.mpGroupContainer||layout.mOriginType!=Ui::ORIGINTYPE_CENTER||
       layout.mLayoutSize.width!=320||layout.mLayoutSize.height!=180)return false;
    const auto& order=layout.GetOrder();
    if(order.mNum!=5||order.mPanes[0]!=layout.mpRootPane)return false;
    const uint32_t parents[]{Ui::Layout::Order::cNoParent,0,1,0,0},ends[]{5,3,3,4,5};
    for(unsigned i=0;i<5;++i){
        if(order.mParent[i]!=parents[i]||order.mEnd[i]!=ends[i]||order.mPanes[i]->GetId()!=i)return false;
    }
    auto* a=layout.FindPane("panel"),*hit=layout.FindPane("hit"),*mark=layout.FindPane("marker");
    if(a!=order.mPanes[1]||hit!=order.mPanes[2]||mark!=order.mPanes[4]||layout.FindPane("not-present")||
       Ui::PaneCast<Ui::Bounding>(hit)!=hit||hit->GetParent()!=a||mark->IsVisible()||
       std::memcmp(a->mUserData,"BRANCH01",8)!=0||a->mBasePosition!=4||a->mTranslate.x!=-12.5f)return false;
    unsigned groups=0;
    for(auto* g:layout.mpGroupContainer->mGroupList){
        if(groups==0){
            if(std::strcmp(g->GetName(),"g_primary"))return false;
            const unsigned want[]{1,2,4};unsigned count=0;
            for(auto* member:g->GetPaneList())if(count>=3||member->mTarget!=order.mPanes[want[count++]])return false;
            if(count!=3)return false;
        }else if(groups==1){
            if(std::strcmp(g->GetName(),"g_empty"))return false;
            for(auto* member:g->GetPaneList()){(void)member;return false;}
        }else return false;
        ++groups;
    }
    if(groups!=2)return false;
    Ui::DrawInfo info;
    layout.CalculateMtx(info);
    const auto& m=hit->mWorldMtx.mMtx;
    if(!eq(m[0][3],3.5f)||!eq(m[1][3],17.25f)||!eq(m[2][3],1.f)||
       a->mGlbAlpha!=100||hit->mGlbAlpha!=25||order.mPanes[3]->mGlbAlpha!=200||mark->mWorldVersion!=0)return false;
    a->SetName("panel_renamed");
    if(layout.FindPane("panel")!=order.mPanes[3]||layout.FindPane("panel_renamed")!=a||
       !second.FindPane("panel")||second.FindPane("panel_renamed")||second.FindPane("panel")==a)return false;
    mark->SetVisible(true);layout.CalculateMtx(info);
    if(!mark->mWorldVersion||!eq(mark->mWorldMtx.mMtx[0][3],11.f))return false;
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
    xsdk_log_write("GALAXY_NLYT_NATIVE PASS panes=5 groups=2 duplicate_lookup=1 tree=1 world=1 alpha=1 visibility=1 rename=1 copies=2 invalid=2 raw_unchanged=1 be_exact=1");
#else
    std::puts("GALAXY_NLYT_SIZED_HOST PASS panes=5 groups=2 duplicate_lookup=1 tree=1 world=1 alpha=1 visibility=1 rename=1 copies=2 invalid=2 raw_unchanged=1 native_exact=1");
#endif
    return 0;
}
