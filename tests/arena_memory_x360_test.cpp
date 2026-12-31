#include "../ports/xbox360/arena_memory_x360.hpp"
#include <cassert>
#include <cstdio>
#include <cstdint>
using namespace galaxy360::arena;
#ifdef GALAXY_ARENA_NT_TEST
extern "C" void GalaxyArenaNtFailCommit();
extern "C" void GalaxyArenaNtVerify();
extern "C" void GalaxyArenaNtVerifyLarge();
#endif
int main(){
    const auto base=stats();assert(!reserve(1ull<<32)&&!reserve(0)&&!reserve(3));
    auto* a=static_cast<std::uint8_t*>(reserve(span_bytes));auto* b=static_cast<std::uint8_t*>(reserve(span_bytes));
    assert(a&&b&&a!=b&&stats().reserved==base.reserved+2*span_bytes&&stats().committed==base.committed);
    const auto invalid_before=stats();
    // Due riserve possono essere contigue: a+span puo' essere l'inizio
    // VERO della regione b. L'API riceve solo un indirizzo, non il suo owner.
    // Richiedere invece due pagine da ultima pagina di a: non entra in
    // alcuna singola regione, anche se b segue a senza gap.
    auto* crossing=reinterpret_cast<void*>(reinterpret_cast<std::uintptr_t>(a)+std::uintptr_t(span_bytes-page_bytes));
    std::printf("GALAXY_ARENA VM ranges: a=%p b=%p crossing=%p reserved=%llu committed=%llu regions=%u\n",a,b,crossing,(unsigned long long)invalid_before.reserved,(unsigned long long)invalid_before.committed,invalid_before.regions);
    const bool misaligned=commit(a+1,page_bytes);
    std::printf("GALAXY_ARENA VM invalid alignment result=%d\n",int(misaligned));assert(!misaligned);
    const bool crossed=commit(crossing,2*page_bytes);
    std::printf("GALAXY_ARENA VM invalid cross-region result=%d\n",int(crossed));assert(!crossed);
    const bool wrong_release=release(a,span_bytes-1);
    std::printf("GALAXY_ARENA VM wrong release result=%d\n",int(wrong_release));assert(!wrong_release);
    const auto invalid_after=stats();
    std::printf("GALAXY_ARENA VM invalid baseline: reserved=%llu committed=%llu regions=%u failures_delta=%u\n",(unsigned long long)invalid_after.reserved,(unsigned long long)invalid_after.committed,invalid_after.regions,invalid_after.failures-invalid_before.failures);
    assert(invalid_after.reserved==invalid_before.reserved&&invalid_after.committed==invalid_before.committed&&invalid_after.regions==invalid_before.regions&&invalid_after.failures-invalid_before.failures==3);
#ifdef GALAXY_ARENA_NT_TEST
    assert(reinterpret_cast<std::uintptr_t>(b)==reinterpret_cast<std::uintptr_t>(a)+std::uintptr_t(span_bytes));
    // Prova negativa del vecchio oracolo: l'indirizzo one-past di a
    // e' esattamente il base effettivo di b, quindi deve funzionare.
    auto* adjacent=reinterpret_cast<void*>(reinterpret_cast<std::uintptr_t>(a)+std::uintptr_t(span_bytes));
    assert(commit(adjacent,page_bytes)&&stats().committed==invalid_before.committed+page_bytes);
    assert(decommit(adjacent,page_bytes)&&stats().committed==invalid_before.committed);
    std::puts("GALAXY_ARENA_NT_HOST adjacency: one-past A is valid B base");
#endif
    assert(commit(a,2*page_bytes));for(unsigned i=0;i<2*page_bytes;i++)assert(!a[i]);
    a[0]=0x9a;a[page_bytes]=0xbb;
    assert(commit(a+page_bytes,2*page_bytes)&&a[page_bytes]==0xbb&&a[2*page_bytes]==0);
    assert(stats().committed==base.committed+3*page_bytes);
    assert(decommit(a+page_bytes,2*page_bytes)&&stats().committed==base.committed+page_bytes);
    assert(commit(a+page_bytes,page_bytes)&&a[page_bytes]==0&&a[0]==0x9a);
    assert(!commit(b,committed_limit));
#ifdef GALAXY_ARENA_NT_TEST
    GalaxyArenaNtFailCommit();assert(!commit(b,page_bytes));assert(!commit(a+2*page_bytes,page_bytes));
#endif
    assert(release(b,span_bytes));assert(release(a,span_bytes));assert(!release(a,span_bytes));
    assert(stats().reserved==base.reserved&&stats().committed==base.committed&&stats().regions==base.regions);
#ifdef GALAXY_ARENA_NT_TEST
    GalaxyArenaNtVerify();
#endif
    // Sette span Boot contemporanei (root/permanent/game/sceneFiles/scene/speaker/sound).
    // E' capacita' virtuale; il commit resta 1 MiB per span.
    const auto large_before=stats();
    constexpr std::uint64_t step=1024*1024;
    std::uint8_t* spans[7]{};
    for(unsigned i=0;i<7;++i){
        spans[i]=static_cast<std::uint8_t*>(reserve_game_span());
        assert(spans[i]&&reinterpret_cast<std::uintptr_t>(spans[i])%game_page_bytes==0);
        const auto start=reinterpret_cast<std::uintptr_t>(spans[i]);
        for(unsigned j=0;j<i;++j){
            const auto prior=reinterpret_cast<std::uintptr_t>(spans[j]);
            assert(start>=prior+game_span_bytes||prior>=start+game_span_bytes);
        }
        assert(stats().committed==large_before.committed+i*step);
        const auto reserved=stats();
        assert(!commit(spans[i],page_bytes));
        assert(!decommit(spans[i]+page_bytes,game_page_bytes));
        assert(stats().committed==reserved.committed&&stats().reserved==reserved.reserved&&
               stats().failures==reserved.failures+2);
        assert(commit(spans[i],step));
        for(unsigned j=0;j<step;++j)assert(spans[i][j]==0);
        spans[i][0]=std::uint8_t(0x20+i);
        spans[i][step-1]=std::uint8_t(0x60+i);
        assert(commit(spans[i],step)&&spans[i][0]==std::uint8_t(0x20+i));
    }
    const auto full=stats();
    assert(full.regions==large_before.regions+7&&full.reserved==large_before.reserved+7*game_span_bytes&&
           full.committed==large_before.committed+7*step);
    assert(decommit(spans[2],step));
    assert(commit(spans[2],step)&&spans[2][0]==0&&spans[2][step-1]==0);
    for(unsigned i=0;i<7;++i)if(i!=2){
        assert(spans[i][0]==std::uint8_t(0x20+i)&&spans[i][step-1]==std::uint8_t(0x60+i));
    }
    std::printf("GALAXY_ARENA_LARGE_SPANS PASS regions=7 reserved_delta=%llu committed_delta=%llu granularity=%u\n",
       (unsigned long long)(full.reserved-large_before.reserved),
       (unsigned long long)(full.committed-large_before.committed),unsigned(game_page_bytes));
    for(unsigned i=7;i-->0;)assert(release(spans[i],game_span_bytes));
    const auto large_after=stats();
    assert(large_after.regions==large_before.regions&&large_after.reserved==large_before.reserved&&
           large_after.committed==large_before.committed&&large_after.failures==large_before.failures+14);
#ifdef GALAXY_ARENA_NT_TEST
    GalaxyArenaNtVerifyLarge();
#endif
    std::puts("GALAXY_ARENA_VM PASS: bounded reservation, commit/decommit zero, overlap, cap, exact release");
}
