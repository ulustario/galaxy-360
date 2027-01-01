// SPDX-License-Identifier: GPL-3.0-only
#include "scenario_fixture.hpp"
#include "cooked_data.hpp"
#include <cassert>
#include <array>
#include <cstring>
#include <cstdio>
namespace cd=galaxy::x360::cooked;using namespace galaxy::x360::scenario_fixture;
template<size_t N> void check(const unsigned char(&raw)[N],const unsigned char(&be)[N],size_t rows){
 cd::TableShape s;std::array<unsigned char,N> out{};
 assert(cd::table_shape(raw,N,s)&&s.rows==rows&&cd::convert_table(raw,N,out.data(),N,cd::Order::Big)&&!memcmp(out.data(),be,N));
 assert(cd::convert_table(raw,N,out.data(),N)&&!memcmp(out.data(),cd::native_order==cd::Order::Big?be:raw,N));
 for(size_t n=0;n<N;++n)assert(!cd::table_shape(raw,n,s));
}
int main(){check(GalaxyInfoTable,GalaxyInfoTable_be,2);check(DiagnosticAlphaScenario,DiagnosticAlphaScenario_be,3);check(DiagnosticBetaScenario,DiagnosticBetaScenario_be,3);check(DiagnosticGammaScenario,DiagnosticGammaScenario_be,3);check(DiagnosticAlphaZoneList,DiagnosticAlphaZoneList_be,2);check(DiagnosticBetaZoneList,DiagnosticBetaZoneList_be,2);check(DiagnosticGammaZoneList,DiagnosticGammaZoneList_be,2);std::puts("GALAXY_SCENARIO_TABLES_PURE PASS tables=7 truncations=992 independent_be=7 native_exact=7");}
