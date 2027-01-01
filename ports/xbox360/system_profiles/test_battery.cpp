#include "battery_fixture.hpp"
#include "nlyt_plain.hpp"
#include <cassert>
#include <array>
#include <cstring>
#include <cstdio>
int main(){
 using namespace galaxy::x360::battery_fixture;
 using namespace galaxy360::nlyt;
 std::array<unsigned char,sizeof(BatteryInfo)> out{};PlainLayout plan;
 assert(inspect(BatteryInfo,sizeof(BatteryInfo),plan)==Result::Ok);
 assert(normalize(BatteryInfo,sizeof(BatteryInfo),out.data(),out.size(),Order::BigEndian)==Result::Ok&&!memcmp(out.data(),BatteryInfo_be,sizeof(BatteryInfo)));
 assert(normalize(BatteryInfo,sizeof(BatteryInfo),out.data(),out.size())==Result::Ok);
 const uint16_t endian=0x0102;const bool big=*reinterpret_cast<const unsigned char*>(&endian)==1;
 assert(!memcmp(out.data(),big?BatteryInfo_be:BatteryInfo,sizeof(BatteryInfo)));
 for(unsigned i=0;i<sizeof(BatteryInfo);++i)assert(inspect(BatteryInfo,i,plan)!=Result::Ok);
 std::puts("GALAXY_BATTERY_PURE PASS bytes=420 truncations=420 native_exact=1 independent_be=1");
}
