#include "wipe_fixture.hpp"
#include "nlyt_plain.hpp"
#include <cassert>
#include <array>
#include <cstring>
#include <cstdio>
int main(){
 using namespace galaxy::x360::wipe_fixture;
 using namespace galaxy360::nlyt;
 std::array<unsigned char,sizeof(WipeRing)> out{};PlainLayout plan;
 assert(inspect(WipeRing,sizeof(WipeRing),plan)==Result::Ok);
 assert(normalize(WipeRing,sizeof(WipeRing),out.data(),out.size(),Order::BigEndian)==Result::Ok&&!memcmp(out.data(),WipeRing_be,sizeof(WipeRing)));
 assert(normalize(WipeRing,sizeof(WipeRing),out.data(),out.size())==Result::Ok);
 const uint16_t endian=0x0102;const bool big=*reinterpret_cast<const unsigned char*>(&endian)==1;
 assert(!memcmp(out.data(),big?WipeRing_be:WipeRing,sizeof(WipeRing)));
 for(unsigned i=0;i<sizeof(WipeRing);++i)assert(inspect(WipeRing,i,plan)!=Result::Ok);
 std::puts("GALAXY_WIPE_PURE PASS bytes=304 truncations=304 native_exact=1 independent_be=1");
}
