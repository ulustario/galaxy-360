#include "nfnt.hpp"
#include <cassert>
#include <fstream>
#include <iterator>
#include <vector>
#include <cstdio>
int main(int argc,char** argv){assert(argc==2);std::ifstream f(argv[1],std::ios::binary);std::vector<uint8_t> v((std::istreambuf_iterator<char>(f)),{});using namespace galaxy::nfnt;Plan q{};assert(inspect(v.data(),v.size(),q));assert(q.glyph_count==2&&q.block_count==2);std::vector<uint8_t> be(v.size(),0xaa),le(v.size());assert(normalize(v.data(),v.size(),be.data(),be.size(),true));assert(normalize(v.data(),v.size(),le.data(),le.size(),false));assert(le==v);assert(be[7]==1&&be[q.pages+6]==0&&be[q.pages+7]==1&&be[q.glyphs+6]==255);assert(be[q.sheets+31]==0);assert(be[q.sheets+32]==0x10&&be[q.sheets+39]==0x80);assert(std::memcmp(be.data()+q.sheets+64,v.data()+q.sheets+64,q.stride-64)==0);assert(!normalize(v.data(),v.size(),v.data(),v.size(),true));for(size_t n=0;n<v.size();++n)assert(!inspect(v.data(),n,q));for(size_t o:{size_t(8),size_t(28),size_t(44),size_t(48),size_t(60),size_t(q.pages+1),size_t(q.blocks+1),size_t(q.glyphs+1),size_t(q.sheets+12),size_t(q.sheets+24)}){auto m=v;m[o]^=0x80;assert(!inspect(m.data(),m.size(),q));}std::vector<uint8_t> un(v.size()+1);std::memcpy(un.data()+1,v.data(),v.size());assert(inspect(un.data()+1,v.size(),q));puts("NFNT_BOUNDED_ENDIAN PASS");}
