// Audit host dell'ABI Nt* con mmap reale; non e' un test del kernel console.
#include <xsdk/kernel.h>
#include <sys/mman.h>
#include <cassert>
#include <cstdint>
#include <cstdio>
namespace {
struct Mapping{void* base;std::uint32_t size;};Mapping slots[16]{};unsigned reserves=0,releases=0,commits=0,decommits=0;bool fail=false;
void* adjacent_base=nullptr;std::uint32_t adjacent_size=0;
}
extern "C" NTSTATUS NtAllocateVirtualMemory(void** base,std::uint32_t* size,std::uint32_t type,std::uint32_t protection,std::uint32_t debug){
    assert(size&&*size&&(*size%4096)==0&&protection==PAGE_READWRITE&&!debug);
    if(type==MEM_RESERVE){
        assert(!*base&&reserves<2);
        // Riproduce il caso consentito dal kernel: due riserve adiacenti.
        // Mappa una sola regione host e ne concede due metà, liberate
        // separatamente da NtFreeVirtualMemory(MEM_RELEASE).
        if(!reserves){adjacent_size=*size;adjacent_base=mmap(nullptr,std::size_t(*size)*2,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(adjacent_base==MAP_FAILED)return STATUS_NO_MEMORY;}
        else assert(*size==adjacent_size);
        auto* p=static_cast<std::uint8_t*>(adjacent_base)+std::size_t(reserves)*adjacent_size;
        slots[reserves]={p,*size};*base=p;++reserves;return 0;
    }
    assert(type==MEM_COMMIT&&*base);if(fail){fail=false;return STATUS_NO_MEMORY;}if(mprotect(*base,*size,PROT_READ|PROT_WRITE)!=0)return STATUS_NO_MEMORY;++commits;return 0;
}
extern "C" NTSTATUS NtFreeVirtualMemory(void** base,std::uint32_t* size,std::uint32_t type,std::uint32_t debug){
    assert(base&&*base&&size&&!debug);
    if(type==MEM_RELEASE){assert(!*size);for(auto& r:slots)if(r.base==*base){if(munmap(r.base,r.size)!=0)return STATUS_INVALID_PARAMETER;r={};++releases;return 0;}return STATUS_INVALID_PARAMETER;}
    assert(type==MEM_DECOMMIT&&*size&&*size%4096==0);if(mprotect(*base,*size,PROT_NONE)||madvise(*base,*size,MADV_DONTNEED))return STATUS_INVALID_PARAMETER;++decommits;return 0;
}
extern "C" void GalaxyArenaNtFailCommit(){fail=true;}
extern "C" void GalaxyArenaNtVerify(){assert(reserves==releases&&reserves==2&&commits==4&&decommits==2);std::printf("GALAXY_ARENA_NT_HOST PASS: reserve/release %u/%u commit runs %u decommit runs %u (raw kernel calls mocked, adjacent reservations)\n",reserves,releases,commits,decommits);}
