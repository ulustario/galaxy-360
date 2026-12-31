#include "nlyt_plain.hpp"
#include "nlan_plain.hpp"
#include "pointer_fixture.hpp"
#include <array>
#include <cassert>
#include <cstdio>
#include <cstring>
using namespace galaxy::x360::pointer_fixture;
template<size_t N> void layout(const uint8_t (&le)[N],const uint8_t (&be)[N]){
    std::array<uint8_t,N> out{};galaxy360::nlyt::PlainLayout plan;
    assert(galaxy360::nlyt::inspect(le,N,plan)==galaxy360::nlyt::Result::Ok);
    assert(galaxy360::nlyt::normalize(le,N,out.data(),N,galaxy360::nlyt::Order::BigEndian)==galaxy360::nlyt::Result::Ok&&!std::memcmp(out.data(),be,N));
}
int main(){layout(DPDPointer,DPDPointer_be);layout(DPDPointerSub,DPDPointerSub_be);layout(CommandStream,CommandStream_be);layout(DPDPointerNumber,DPDPointerNumber_be);layout(PointerGuidance,PointerGuidance_be);std::array<uint8_t,sizeof Position> out{};assert(galaxy_nlan::validate(Position,sizeof Position)&&galaxy_nlan::clone(Position,sizeof Position,out.data(),out.size(),true)&&!std::memcmp(out.data(),Position_be,out.size()));std::puts("GALAXY_POINTER_PROFILES_PURE PASS layouts=5 animation=1 independent_be=6");}
