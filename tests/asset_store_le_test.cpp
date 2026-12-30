#include "../ports/xbox360/asset_store_le.hpp"
#include <cassert>
#include <array>
#include <algorithm>
#include <utility>
#include <vector>
#include <cstdio>
using namespace galaxy360::pak;
static void put32(std::uint8_t* p,std::uint32_t x){for(unsigned i=0;i<4;i++){p[i]=std::uint8_t(x);x>>=8;}}
static void put64(std::uint8_t* p,std::uint64_t x){for(unsigned i=0;i<8;i++){p[i]=std::uint8_t(x);x>>=8;}}
static std::uint64_t fnv(const char* p){std::uint64_t h=0xcbf29ce484222325ull;for(;*p;++p){auto c=std::uint8_t(*p);if(c>='A'&&c<='Z')c+=32;h=(h^c)*0x100000001b3ull;}return h;}
static void node(std::uint8_t* p,std::uint64_t pos,std::uint64_t len,std::uint32_t name,std::uint32_t parent,std::uint32_t flags,std::uint32_t first,std::uint32_t children){put64(p,pos);put64(p+8,len);put32(p+16,name);put32(p+20,parent);put32(p+24,flags);put32(p+28,first);put32(p+32,children);}
int main(){
    // Buffer intenzionalmente disallineati e offset file sopra i 4 GiB.
    constexpr std::uint64_t file_payload=0x100000020ull,index_at=0x100001000ull;
    constexpr unsigned count=3;constexpr unsigned nbytes=count*40,hbytes=count*16;
    const char names[]={'\0','F','\0','b','i','n','\0'};
    std::array<std::uint8_t,65> hdr{};auto* p=hdr.data()+1;
    std::vector<std::uint8_t> disk(1+nbytes+hbytes+sizeof(names));auto* i=disk.data()+1;
    constexpr auto idxsize=nbytes+hbytes+sizeof(names);constexpr auto filesize=index_at+idxsize;
    std::memcpy(p,"NBSTORE\0",8);put32(p+8,18);put32(p+12,count);put64(p+16,index_at);put64(p+24,index_at+nbytes);put64(p+32,index_at+nbytes+hbytes);put64(p+40,sizeof(names));p[55]=7;
    node(i,file_payload,32,0,0,1,1,1);node(i+40,file_payload,32,1,0,3,2,1);node(i+80,file_payload,32,3,1,0x500,0,0);
    std::array<std::pair<std::uint64_t,std::uint32_t>,count> hashes{{{fnv(""),0},{fnv("F"),1},{fnv("F/bin"),2}}};
    std::sort(hashes.begin(),hashes.end());
    for(unsigned n=0;n<count;n++){put64(i+nbytes+16*n,hashes[n].first);put32(i+nbytes+16*n+8,hashes[n].second);}
    std::memcpy(i+nbytes+hbytes,names,sizeof(names));
    IndexView v;auto open=[&](){return v.open(p,64,filesize,4096,i,idxsize);};
    assert(open());assert(v.header().nodes==index_at&&v.header().revision==7);
    Node n{};Hash h{};assert(v.node(2,n)&&n.position==file_payload&&n.size==32&&n.flags==0x500);
    assert(!std::strcmp(v.name(1),"F")&&!std::strcmp(v.name(2),"bin"));
    std::uint32_t value=99;assert(v.find_hash(fnv("F/bin"),value)&&value==2);
    assert(!v.find_hash(0,value)&&!v.node(3,n)&&!v.hash(3,h));
    assert(v.read_range(file_payload,32,64,value)&&value==32);
    assert(!v.read_range(file_payload,0x100000000ull,64,value));
    assert(!v.read_range(UINT64_MAX,1,64,value)&&!v.read_range(index_at-3,4,64,value));
    assert(!v.open(p,63,filesize,4096,i,idxsize)&&!v.name(0));
    assert(!v.open(p,64,filesize,idxsize-1,i,idxsize));
    assert(!v.open(p,64,filesize,4096,i,idxsize-1));
    auto reject32=[&](std::uint8_t* at,std::uint32_t bad){auto prior=le32(at);put32(at,bad);assert(!open()&&!v.name(0));put32(at,prior);};
    auto reject64=[&](std::uint8_t* at,std::uint64_t bad){auto prior=le64(at);put64(at,bad);assert(!open()&&!v.name(0));put64(at,prior);};
    reject32(p+8,17);reject32(p+12,UINT32_MAX);reject64(p+16,UINT64_MAX);reject64(p+24,index_at);reject64(p+40,UINT64_MAX);
    reject32(i+80+16,2);reject32(i+80+20,2);reject32(i+40+28,1);reject32(i+40+32,UINT32_MAX);
    reject64(i+80,index_at);reject64(i+80+8,UINT64_MAX);reject32(i+nbytes+8,3);
    reject64(i+nbytes+16,hashes[0].first);reject64(i+40+8,16);i[idxsize-1]=1;assert(!open());i[idxsize-1]=0;assert(open());
    std::puts("GALAXY_NBSTORE_LE PASS: NBSTORE v18, unaligned index, offsets >4 GiB, bounded read and malformed rejection");
}
