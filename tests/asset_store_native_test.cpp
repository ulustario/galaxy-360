// Test sintetico dell'interfaccia Nebula reale, nessun asset gioco.
#include "galaxy/asset_store.h"
#include <array>
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <thread>
#include <vector>
using galaxy::assets::AssetStore;
#ifdef GALAXY_ASSET_NT_TEST
extern "C" void GalaxyVerifyNtHostIo();
extern "C" void GalaxyNtFailQueryOnce();
extern "C" void GalaxyNtFailReadOnce();
#endif
namespace {
using U8=std::uint8_t;using U32=std::uint32_t;using U64=std::uint64_t;
void p32(U8* p,U32 x){for(unsigned i=0;i<4;i++){p[i]=U8(x);x>>=8;}}
void p64(U8* p,U64 x){for(unsigned i=0;i<8;i++){p[i]=U8(x);x>>=8;}}
U64 hash(const char* s){U64 h=0xcbf29ce484222325ull;for(;*s;s++){unsigned char c=*s;if(c>='A'&&c<='Z')c+='a'-'A';h=(h^c)*0x100000001b3ull;}return h;}
void node(U8* p,U64 pos,U64 sz,U32 name,U32 parent,U32 flags,U32 first,U32 children){p64(p,pos);p64(p+8,sz);p32(p+16,name);p32(p+20,parent);p32(p+24,flags);p32(p+28,first);p32(p+32,children);}
struct Fixture {
    U64 at;std::array<U8,64> header{};std::vector<U8> index;std::array<U8,128> payload{};
    Fixture(U64 position,U8 value,const char* file):at(position){
        const std::string name=file;const std::string names=std::string("\0Dir\0",5)+name+'\0';index.resize(3*40+3*16+names.size());
        const auto ix=at+payload.size();std::memcpy(header.data(),"NBSTORE\0",8);p32(header.data()+8,18);p32(header.data()+12,3);p64(header.data()+16,ix);p64(header.data()+24,ix+120);p64(header.data()+32,ix+168);p64(header.data()+40,names.size());std::memcpy(header.data()+48,"TEST01",6);header[55]=7;
        node(index.data(),at,payload.size(),0,0,1,1,1);node(index.data()+40,at,payload.size(),1,0,1,2,1);node(index.data()+80,at,payload.size(),5,1,0,0,0);
        std::array<std::pair<U64,U32>,3> keys{{{hash(""),0},{hash("Dir"),1},{hash((std::string("Dir/")+file).c_str()),2}}};std::sort(keys.begin(),keys.end());
        for(unsigned n=0;n<3;n++){p64(index.data()+120+n*16,keys[n].first);p32(index.data()+128+n*16,keys[n].second);}std::memcpy(index.data()+168,names.data(),names.size());payload.fill(value);
    }
    void file(const char* path)const {std::ofstream f(path,std::ios::binary|std::ios::trunc);assert(f);f.write(reinterpret_cast<const char*>(header.data()),header.size());f.seekp(static_cast<std::streamoff>(at));f.write(reinterpret_cast<const char*>(payload.data()),payload.size());f.write(reinterpret_cast<const char*>(index.data()),index.size());assert(f);}
    std::vector<U8> memory()const {assert(at<4096);std::vector<U8>b(at+payload.size()+index.size());std::memcpy(b.data(),header.data(),64);std::memcpy(b.data()+at,payload.data(),payload.size());std::memcpy(b.data()+at+payload.size(),index.data(),index.size());return b;}
};
}
int main(){
    const char* main_path="galaxy_store_fixture_main.bin",*overlay_path="galaxy_store_fixture_overlay.bin",*extra_path="galaxy_store_fixture_extra.bin";
    // Host fixture sparso: 4GiB+64 senza scrivere tutto lo spazio vuoto.
    // Il gate PPC usa file piccolo: supporto offset fisici va misurato su target.
#ifdef GALAXY_PACK_SMALL_FILE
    constexpr U64 pos=128;
#else
    constexpr U64 pos=0x100000040ull;
#endif
    Fixture base(pos,0x6a,"base.dat"),over(128,0x92,"base.dat"),extra(128,0xeb,"extra.dat");
    base.file(main_path);over.file(overlay_path);extra.file(extra_path);
#ifdef GALAXY_ASSET_NT_TEST
    {AssetStore failure;GalaxyNtFailQueryOnce();assert(!failure.open(main_path)&&!failure.entry(0));assert(failure.open(main_path));GalaxyNtFailReadOnce();assert(!failure.map_private(pos,128));auto* recovered=failure.map_private(pos,128);assert(recovered&&recovered[0]==0x6a);failure.unmap_private(recovered,128);}
#endif
    {
        AssetStore store;assert(store.open(main_path));assert(store.game_id()=="TEST01"&&store.revision()==7);
        auto e=store.find("/DIR/./base.dat");assert(e&&e->position==pos&&e->length==128);
        assert(!store.find("Dir/base.dat/")&&!store.find("Dir/missing"));assert(store.child(0,0)->folder);assert(store.child(1,0)->index==e->index);assert(store.find("Dir/../Dir/base.dat")->index==e->index);
        std::array<U8,128> read{};assert(store.read(pos,read.size(),read.data()));assert(read[0]==0x6a&&read.back()==0x6a);assert(!store.read(UINT64_MAX,1,read.data()));
        const U8* first=store.map(pos,128);assert(first&&first[0]==0x6a&&store.map(pos+17,10)==first+17);assert((reinterpret_cast<std::uintptr_t>(first)&127)==(pos&127));
        auto* private1=store.map_private(pos,128);auto* private2=store.map_private(pos,128);assert(private1&&private2&&private1!=private2);private1[0]=1;assert(first[0]==0x6a&&private2[0]==0x6a);
        store.unmap_private(private1,128);store.unmap_private(private2,128);
        for(int i=0;i<4100;i++){auto* p=store.map_private(pos+1,8);assert(p);store.unmap_private(p,8);} // recupero regioni
        std::vector<U8*> live;for(unsigned i=0;i<4095;i++){auto* p=store.map_private(pos+1,8);assert(p);live.push_back(p);} // + una map read-only
        assert(!store.map_private(pos+1,8));
        for(auto* p:live)store.unmap_private(p,8);
        auto* recovered=store.map_private(pos+1,8);assert(recovered);store.unmap_private(recovered,8);
        std::thread a([&]{for(int n=0;n<64;n++){U8 b=0;assert(store.read(pos+n,1,&b)&&b==0x6a);}}),b([&]{for(int n=0;n<64;n++){U8 c=0;assert(store.read(pos+127-n,1,&c)&&c==0x6a);}});a.join();b.join();
        assert(store.attach_overlay(overlay_path));auto winner=store.find("Dir/base.dat");assert(winner&&winner->position>pos);assert(store.map(winner->position,1)[0]==0x92&&first[0]==0x6a);
        auto* overlay_private=store.map_private(winner->position,128);assert(overlay_private&&overlay_private[0]==0x92);store.unmap_private(overlay_private,128);
        assert(store.attach_overlay(extra_path));auto added=store.find("Dir/extra.dat");assert(added&&store.map(added->position,1)[0]==0xeb);
        // Allocazione richiesta oltre budget: deve fallire, non leggere 96 MiB.
        assert(!store.map_private(0,100u*1024u*1024u));
        {AssetStore add_only;assert(add_only.open(main_path)&&add_only.attach_overlay(extra_path));auto added_child=add_only.added_child("Dir",0);assert(added_child&&std::strcmp(added_child->name,"extra.dat")==0&&add_only.map(added_child->position,1)[0]==0xeb);}
        auto memory=over.memory();assert(store.load(memory.data(),memory.size()));assert(store.map(128,1)==memory.data()+128);
        auto* copy=store.map_private(128,1);assert(copy&&copy[0]==0x92);copy[0]=0;assert(memory[128]==0x92);store.unmap_private(copy,1);
        memory[0]=0;assert(!store.load(memory.data(),memory.size()));assert(!store.entry(0)&&!store.map(0,1));
    }
    assert(std::remove(main_path)==0&&std::remove(overlay_path)==0&&std::remove(extra_path)==0);
#ifdef GALAXY_ASSET_NT_TEST
    GalaxyVerifyNtHostIo();
#endif
#ifdef __XSDK__
    std::puts("GALAXY_XSDK_NATIVE_IO PASS: kernel positional u64 API, small-file fixture (large file hardware untested)");
#endif
    std::puts("GALAXY_NATIVE_ASSET_STORE PASS: real API, checked file read, pinned map, private release, overlay, concurrent cursor and close");
}
