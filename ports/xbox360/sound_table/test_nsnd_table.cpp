#include "nsnd_fixture.hpp"
#include <cstdio>
#include <array>
#include <algorithm>
#ifdef __XSDK__
#include <xsdk/log.h>
#endif
using namespace galaxy::x360::nsnd;
int main(){
    const auto le=fixture::make(Order::Little),be=fixture::make(Order::Big);
    View v;std::array<U8,fixture::size> out{};
    if(!inspect(le.data(),le.size(),Order::Little,&v)||v.sections!=3||v.groups!=3||v.items!=5||v.names!=48||
       !inspect(be.data(),be.size(),Order::Big)||inspect(le.data(),le.size(),Order::Big)||
       !copy(le.data(),le.size(),out.data(),out.size(),Order::Little,Order::Big)||out!=be||
       !copy(be.data(),be.size(),out.data(),out.size(),Order::Big,Order::Little)||out!=le)return 1;
    std::size_t rejected=0,mutations=0,accepted=0;
    auto invalid=[&](const auto& data,std::size_t n,Order order){out.fill(0xa6);auto before=out;
        if(inspect(data.data(),n,order)||copy(data.data(),n,out.data(),out.size(),order,native_order())||before!=out)return false;
        ++rejected;return true;};
    for(std::size_t n=0;n<le.size();++n)if(!invalid(le,n,Order::Little)||!invalid(be,n,Order::Big))return 2;
    for(auto order:{Order::Little,Order::Big}){
        auto source=fixture::make(order);
        for(auto pair:std::array<std::pair<std::size_t,U32>,17>{{{0,0},{4,2},{8,257},{12,none},{16,none},{20,1},{24,1},{28,1},{32,47},{36,16},{40,4},{44,1},{v.section_at+4,1},{v.section_at+12,256},{v.group_at+4,2},{v.item_at+20,1},{v.item_at+16,3}}}){
            auto bad=source;w32(bad.data()+pair.first,pair.second,order);if(!invalid(bad,bad.size(),order))return 3;
        }
        auto bad=source;bad[v.item_at+1]=7;if(!invalid(bad,bad.size(),order))return 3;
        bad=source;bad[v.item_at]=0x20;if(!invalid(bad,bad.size(),order))return 3;
        bad=source;bad[v.item_at+14]=1;if(!invalid(bad,bad.size(),order))return 3;
        bad=source;bad.back()=1;if(!invalid(bad,bad.size(),order))return 3;
        auto alias=source;if(copy(alias.data(),alias.size(),alias.data(),alias.size(),order,order)||alias!=source)return 4;
        out.fill(0xc3);auto before=out;
        if(copy(source.data(),source.size(),out.data(),out.size()-1,order,order)||out!=before||
           copy(nullptr,source.size(),out.data(),out.size(),order,order)||out!=before||
           copy(source.data(),source.size(),nullptr,source.size(),order,order))return 4;
        std::array<U8,fixture::size+1> overlap{};
        std::copy(source.begin(),source.end(),overlap.begin());auto overlapBefore=overlap;
        if(copy(overlap.data(),source.size(),overlap.data()+1,source.size(),order,order)||overlap!=overlapBefore)return 4;
        for(std::size_t i=0;i<source.size();++i)for(U8 bit:{U8(1),U8(0x80)}){
            auto m=source;m[i]^=bit;++mutations;out.fill(0x55);auto beforeMutation=out;
            const bool valid=inspect(m.data(),m.size(),order);bool converted=copy(m.data(),m.size(),out.data(),out.size(),order,order==Order::Little?Order::Big:Order::Little);
            if(valid!=converted||(!valid&&out!=beforeMutation))return 5;
            if(valid){++accepted;std::array<U8,fixture::size> round{};
                if(!copy(out.data(),out.size(),round.data(),round.size(),order==Order::Little?Order::Big:Order::Little,order)||round!=m)return 5;}
        }
    }
    if(fixture::make(Order::Little)!=le||fixture::make(Order::Big)!=be)return 6;
#ifdef __XSDK__
    xsdk_log_write("GALAXY_NSND_TABLE PASS bytes=%u sections=%u groups=%u items=%u invalid=%u mutations=%u accepted=%u native_big=%d",
        unsigned(le.size()),v.sections,v.groups,v.items,unsigned(rejected),unsigned(mutations),unsigned(accepted),int(native_order()==Order::Big));
#else
    std::printf("GALAXY_NSND_TABLE PASS bytes=%zu sections=%u groups=%u items=%u invalid=%zu mutations=%zu accepted=%zu native_big=%d\n",le.size(),v.sections,v.groups,v.items,rejected,mutations,accepted,int(native_order()==Order::Big));
#endif
    return 0;
}
