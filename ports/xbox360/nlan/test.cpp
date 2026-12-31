#include "nlan_plain.hpp"
#include "NlanFixture.hpp"
#include <array>
#include <cassert>
#include <cstdio>
int main(){std::array<uint8_t,232> x{},out{},be{};std::memcpy(x.data(),synthetic_nlan,x.size());assert(galaxy_nlan::validate(x.data(),x.size()));assert(galaxy_nlan::clone(x.data(),x.size(),out.data(),out.size(),false)&&out==x);assert(galaxy_nlan::clone(x.data(),x.size(),be.data(),be.size(),true));assert(std::memcmp(be.data(),synthetic_nlan_be,be.size())==0);for(size_t n=0;n<x.size();n++){out.fill(0x5a);assert(!galaxy_nlan::clone(x.data(),n,out.data(),out.size(),true));for(auto p:out)assert(p==0x5a);}out.fill(0x5a);assert(!galaxy_nlan::clone(x.data(),x.size(),out.data(),out.size()-1,true));for(auto p:out)assert(p==0x5a);size_t rejected=0;for(size_t i=0;i<x.size();i++){auto m=x;m[i]^=0xff;out.fill(0x5a);if(!galaxy_nlan::clone(m.data(),m.size(),out.data(),out.size(),true)){++rejected;for(auto p:out)assert(p==0x5a);}}assert(!galaxy_nlan::clone(x.data(),x.size(),x.data(),x.size(),true));printf("GALAXY_NLAN_PURE PASS bytes=%zu truncations=%zu mutations=%zu rejected=%zu\n",x.size(),x.size(),x.size(),rejected);}
