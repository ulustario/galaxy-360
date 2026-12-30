#include "Game/Util/Tunable.hpp"
#include <cassert>
#include <cstdio>
#include <cstdint>
#include <cstring>
extern "C" {extern const nebula::Tunable __start_nebtun[],__stop_nebtun[];}
#if defined(GALAXY_TUNABLE_XENON)
static_assert(sizeof(void*)==4 && sizeof(nebula::Tunable)==24 && alignof(nebula::Tunable)==4 && __BYTE_ORDER__==__ORDER_BIG_ENDIAN__,"PPC32 BE record ABI");
#endif
int main(){
    const auto begin=reinterpret_cast<uintptr_t>(__start_nebtun);
    const auto end=reinterpret_cast<uintptr_t>(__stop_nebtun);
    assert(end>=begin && (begin%alignof(nebula::Tunable))==0);
    assert(end-begin==5*sizeof(nebula::Tunable));
    double v=0,g=0;
    assert(nebula::getTunable("ProbeA.cCounter",&v,&g)&&v==12&&g==12);
    assert(nebula::getTunable("ProbeA.cSpeeds[2]",&v,&g)&&v==4&&g==4);
    assert(nebula::getTunable("ProbeB.cWeight",&v,&g)&&v==1.25&&g==1.25);
    assert(nebula::getTunable("ProbeB.exeWalk.1",&v,&g)&&v==7&&g==7);
    assert(nebula::getTunable("ProbeB.cFlag",&v,&g)&&v==1&&g==1);
    // Enumerazione reale: 5 record, 7 posti (lista da 3). Nessun setter:
    // i valori originali/stock non vengono modificati.
    unsigned seen=0;
    for(s32 i=0;i<7;i++){
        const char* file=nullptr;const char* name=nullptr;s32 place=-2;u32 kind=0;
        assert(nebula::tunableAt(i,&file,&name,&place,&kind,&g,&v)&&v==g);
        if(!std::strcmp(file,"ProbeA.cpp")&&!std::strcmp(name,"cCounter")){assert(place==-1&&kind==nebula::TunableKind_S32&&v==12);seen|=1;}
        else if(!std::strcmp(file,"ProbeA.cpp")&&!std::strcmp(name,"cSpeeds")){assert(place>=0&&place<3&&kind==nebula::TunableKind_F32&&v==(1<<place));seen|=2u<<place;}
        else if(!std::strcmp(file,"ProbeB.cpp")&&!std::strcmp(name,"cWeight")){assert(place==-1&&kind==nebula::TunableKind_F64&&v==1.25);seen|=16;}
        else if(!std::strcmp(file,"ProbeB.cpp")&&!std::strcmp(name,"cFlag")){assert(place==-1&&kind==nebula::TunableKind_Bool&&v==1);seen|=32;}
        else if(!std::strcmp(file,"ProbeB.cpp")&&!std::strcmp(name,"exeWalk.1")){assert(place==-1&&kind==nebula::TunableKind_U8&&v==7);seen|=64;}
        else assert(false);
    }
    const char* file=nullptr;const char* name=nullptr;s32 place=0;u32 kind=0;
    assert(seen==127&&!nebula::tunableAt(7,&file,&name,&place,&kind,&g,&v));
    printf("GALAXY_TUNABLE_ABI PASS: record=%zu section=%zu alignment=%zu slots=7\n",sizeof(nebula::Tunable),size_t(end-begin),alignof(nebula::Tunable));
}
