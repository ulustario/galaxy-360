// SPDX-License-Identifier: GPL-3.0-only
#include "sysinfo_fixture.hpp"
#include "nlyt_plain.hpp"
#include "nlan_plain.hpp"
#include "cooked_data.hpp"
#include <array>
#include <cassert>
#include <cstring>
#include <cstdio>
int main(){
 using namespace galaxy::x360::sysinfo_fixture;
 namespace ly=galaxy360::nlyt; namespace cd=galaxy::x360::cooked;
 std::array<unsigned char,sizeof(IconAButton)> l{};std::array<unsigned char,sizeof(Appear)> a{};
 std::array<unsigned char,sizeof(GameMessage)> m{};std::array<unsigned char,sizeof(GameMessageId)> t{};
 ly::PlainLayout plan;cd::MessageShape ms;cd::TableShape ts;
 assert(ly::inspect(IconAButton,sizeof(IconAButton),plan)==ly::Result::Ok&&plan.panes==3);
 assert(ly::normalize(IconAButton,sizeof(IconAButton),l.data(),l.size(),ly::Order::BigEndian)==ly::Result::Ok&&!memcmp(l.data(),IconAButton_be,l.size()));
 assert(galaxy_nlan::clone(Appear,sizeof(Appear),a.data(),a.size(),true)&&!memcmp(a.data(),Appear_be,a.size()));
 assert(cd::message_shape(GameMessage,sizeof(GameMessage),ms)&&ms.messages==4&&ms.nodes==3&&ms.branches==3);
 assert(cd::message_index_shape(GameMessageId,sizeof(GameMessageId),ms.messages)&&cd::table_shape(GameMessageId,sizeof(GameMessageId),ts)&&ts.rows==4);
 assert(cd::convert_message(GameMessage,sizeof(GameMessage),m.data(),m.size(),cd::Order::Big)&&!memcmp(m.data(),GameMessage_be,m.size()));
 assert(cd::convert_table(GameMessageId,sizeof(GameMessageId),t.data(),t.size(),cd::Order::Big)&&!memcmp(t.data(),GameMessageId_be,t.size()));
 for(size_t n=0;n<sizeof(IconAButton);++n)assert(ly::inspect(IconAButton,n,plan)!=ly::Result::Ok);
 for(size_t n=0;n<sizeof(Appear);++n)assert(!galaxy_nlan::validate(Appear,n));
 for(size_t n=0;n<sizeof(GameMessage);++n)assert(!cd::message_shape(GameMessage,n,ms));
 for(size_t n=0;n<sizeof(GameMessageId);++n)assert(!cd::message_index_shape(GameMessageId,n,4));
 assert(ly::normalize(IconAButton,sizeof(IconAButton),l.data(),l.size())==ly::Result::Ok&&galaxy_nlan::clone(Appear,sizeof(Appear),a.data(),a.size(),cd::native_order==cd::Order::Big)&&cd::convert_message(GameMessage,sizeof(GameMessage),m.data(),m.size())&&cd::convert_table(GameMessageId,sizeof(GameMessageId),t.data(),t.size()));
 const bool big=cd::native_order==cd::Order::Big;
 assert(!memcmp(l.data(),big?IconAButton_be:IconAButton,l.size())&&!memcmp(a.data(),big?Appear_be:Appear,a.size())&&!memcmp(m.data(),big?GameMessage_be:GameMessage,m.size())&&!memcmp(t.data(),big?GameMessageId_be:GameMessageId,t.size()));
 std::puts("GALAXY_SYSINFO_DEPENDENCIES_PURE PASS layouts=1 animations=1 message_records=4 index_rows=4 truncations=992 independent_be=4 native_exact=4");
}
