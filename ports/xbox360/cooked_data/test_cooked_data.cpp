/* SPDX-License-Identifier: GPL-3.0-only */
#include "cooked_fixture.hpp"
#include <array>
#include <initializer_list>
#include <cstdio>
#include <cstring>
#ifdef __XSDK__
#include <xsdk/log.h>
#endif

using namespace galaxy::x360::cooked;
using namespace galaxy::x360::cooked::fixture;
namespace {
int checks=0,negatives=0;
bool ok(bool condition,const char* what){
    if(condition){++checks;return true;}
#ifdef __XSDK__
    xsdk_log_write("GALAXY_COOKED_DATA FAIL %s",what);
#else
    std::printf("GALAXY_COOKED_DATA FAIL %s\n",what);
#endif
    return false;
}
template<std::size_t N>
bool unchanged(const Bytes<N>& a,U8 expected){
    for(U8 n:a)if(n!=expected)return false;
    return true;
}
template<std::size_t N,typename Converter>
bool rejected(const Bytes<N>& data,std::size_t size,Converter conv,const char* why){
    Bytes<N> out;out.fill(0xa7);
    const auto copy=data;
    if(!ok(!conv(data.data(),size,out.data(),out.size(),Order::Big)&&
           unchanged(out,0xa7)&&data==copy,why))return false;
    ++negatives;return true;
}
bool positive(){
    const auto t=table(Order::Little),tbe=table(Order::Big);
    const auto m=messages(Order::Little),mbe=messages(Order::Big);
    Bytes<table_size> tc{},tl{};Bytes<message_size> mc{},ml{};
    if(!ok(convert_table(t.data(),t.size(),tc.data(),tc.size(),Order::Big)&&tc==tbe,"NTBL BE bytes")||
       !ok(convert_table(t.data(),t.size(),tl.data(),tl.size(),Order::Little)&&tl==t,"NTBL LE bytes")||
       !ok(convert_message(m.data(),m.size(),mc.data(),mc.size(),Order::Big)&&mc==mbe,"NMSG BE bytes")||
       !ok(convert_message(m.data(),m.size(),ml.data(),ml.size(),Order::Little)&&ml==m,"NMSG LE bytes"))return false;
    if(!ok(message_index_shape(t.data(),t.size(),2),"MessageId sorted/index contract"))return false;
    Bytes<64> empty_table{},empty_table_out{};
    std::memcpy(empty_table.data(),"NTBL",4);
    put(empty_table,12,4,32,Order::Little);put(empty_table,16,4,32,Order::Little);put(empty_table,20,4,1,Order::Little);
    Bytes<48> empty_message{},empty_message_out{};
    std::memcpy(empty_message.data(),"NMSG",4);
    for(auto at:{8u,16u,24u,32u})put(empty_message,at,4,48,Order::Little);
    if(!ok(convert_table(empty_table.data(),empty_table.size(),empty_table_out.data(),empty_table_out.size()),
           "canonical empty NTBL")||
       !ok(convert_message(empty_message.data(),empty_message.size(),empty_message_out.data(),empty_message_out.size()),
           "canonical empty NMSG"))return false;
    // Unaligned input: il decoder non dereferenzia strutture host.
    Bytes<table_size+1> tu{};Bytes<message_size+1> mu{};
    std::memcpy(tu.data()+1,t.data(),t.size());std::memcpy(mu.data()+1,m.data(),m.size());
    if(!ok(convert_table(tu.data()+1,t.size(),tc.data(),tc.size())&&
           tc==(native_order==Order::Big?tbe:t),"NTBL unaligned native")||
       !ok(convert_message(mu.data()+1,m.size(),mc.data(),mc.size())&&
           mc==(native_order==Order::Big?mbe:m),"NMSG unaligned native"))return false;
    U32 rows=0,hash0=0,index=0,bits=0,event=0,nobranch=0;
    U16 camera=0,head=0,tag=0,param0=1,param1=0,omega=0;
    std::memcpy(&rows,tc.data()+4,4);std::memcpy(&hash0,tc.data()+32,4);
    std::memcpy(&index,tc.data()+132,4);std::memcpy(&bits,tc.data()+124,4);
    std::memcpy(&camera,mc.data()+52,2);std::memcpy(&head,mc.data()+76,2);
    std::memcpy(&tag,mc.data()+78,2);std::memcpy(&param0,mc.data()+80,2);
    std::memcpy(&param1,mc.data()+82,2);std::memcpy(&omega,mc.data()+84,2);
    std::memcpy(&event,mc.data()+140,4);std::memcpy(&nobranch,mc.data()+156,4);
    float f=0;std::memcpy(&f,&bits,4);
    if(!ok(rows==2&&hash0==hash("MessageId")&&index==1&&f==1.5f,"native Table fields")||
       !ok(camera==0x0123&&tag_group(head)==2&&tag_bytes(head)==10&&tag==0x3456&&
           param0==0&&param1==0x1234&&omega==0x03a9&&event==0x12345678&&nobranch==no_node,
           "native Message tags and nodes")||
       !ok(t==table(Order::Little)&&m==messages(Order::Little),"input bytes unchanged"))return false;
#ifdef __XSDK__
    static_assert(sizeof(void*)==4 && native_order==Order::Big,"Actual PPC32 BE target required");
#endif
    return true;
}
bool negative(){
    const auto t=table(Order::Little);const auto m=messages(Order::Little);
    for(std::size_t n=0;n<t.size();++n)if(!rejected(t,n,convert_table,"truncated NTBL"))return false;
    for(std::size_t n=0;n<m.size();++n)if(!rejected(m,n,convert_message,"truncated NMSG"))return false;
    auto bad=t;
    for(auto at:{4u,8u,12u,16u,20u}){
        bad=t;put(bad,at,4,0xffffffff,Order::Little);
        if(!rejected(bad,bad.size(),convert_table,"NTBL overflow/header"))return false;
    }
    for(auto at:{24u,42u,191u}){bad=t;bad[at]=1;if(!rejected(bad,bad.size(),convert_table,"NTBL reserved/padding"))return false;}
    bad=t;bad[40]=4;if(!rejected(bad,bad.size(),convert_table,"NTBL bad kind"))return false;
    bad=t;bad[41]=16;if(!rejected(bad,bad.size(),convert_table,"NTBL bad width"))return false;
    bad=t;put(bad,104,4,12,Order::Little);if(!rejected(bad,bad.size(),convert_table,"NTBL bad word offset"))return false;
    bad=t;put(bad,104,4,2,Order::Little);if(!rejected(bad,bad.size(),convert_table,"NTBL interior word"))return false;
    bad=t;bad[163]='x';if(!rejected(bad,bad.size(),convert_table,"NTBL no terminator"))return false;
    // NTBL generica valida non implica la tabella MessageId valida.
    bad=t;put(bad,32,4,hash("Other"),Order::Little);
    if(!ok(!message_index_shape(bad.data(),bad.size(),2),"missing MessageId column"))return false;
    bad=t;put(bad,44,4,hash("MessageId"),Order::Little);
    if(!ok(!message_index_shape(bad.data(),bad.size(),2),"duplicate ID hash"))return false;
    bad=t;put(bad,104,4,7,Order::Little);put(bad,128,4,1,Order::Little);
    if(!ok(!message_index_shape(bad.data(),bad.size(),2),"unsorted ID table"))return false;
    bad=t;put(bad,132,4,2,Order::Little);
    if(!ok(!message_index_shape(bad.data(),bad.size(),2),"out-of-range message number"))return false;
    bad=t;put(bad,132,4,0xffffffff,Order::Little);
    if(!ok(message_index_shape(bad.data(),bad.size(),2),"valid signed -1 index sentinel"))return false;
    negatives+=4;
    auto invalid=m;
    for(auto at:{4u,8u,12u,16u,20u,24u,28u,32u}){
        invalid=m;put(invalid,at,4,0xffffffff,Order::Little);
        if(!rejected(invalid,invalid.size(),convert_message,"NMSG overflow/header"))return false;
    }
    for(auto at:{36u,98u,102u}){invalid=m;invalid[at]=1;if(!rejected(invalid,invalid.size(),convert_message,"NMSG reserved/padding"))return false;}
    invalid=m;put(invalid,48,4,13,Order::Little);if(!rejected(invalid,invalid.size(),convert_message,"NMSG text offset"))return false;
    for(U16 h:{U16(0x0205),U16(0x0204),U16(0x02fe)}){
        invalid=m;put(invalid,76,2,h,Order::Little);
        if(!rejected(invalid,invalid.size(),convert_message,"NMSG malformed tag length"))return false;
    }
    invalid=m;for(auto at:{86u,94u,96u})put(invalid,at,2,1,Order::Little);
    if(!rejected(invalid,invalid.size(),convert_message,"NMSG no text terminator"))return false;
    for(auto at:{104u,108u,128u,136u,148u}){
        invalid=m;put(invalid,at,4,0x7fffffff,Order::Little);
        if(!rejected(invalid,invalid.size(),convert_message,"NMSG out-of-range nested reference"))return false;
    }
    // Buffer troppo piccolo, alias esatto o parziale, null: non mutare.
    Bytes<table_size> out;out.fill(0xa7);auto alias=t;
    if(!ok(!convert_table(t.data(),t.size(),out.data(),out.size()-1)&&unchanged(out,0xa7),"short destination")||
       !ok(!convert_table(alias.data(),alias.size(),alias.data(),alias.size())&&alias==t,"same buffer")||
       !ok(!convert_table(alias.data(),alias.size(),alias.data()+1,alias.size())&&alias==t,"overlap")||
       !ok(!convert_table(nullptr,t.size(),out.data(),out.size())&&unchanged(out,0xa7),"null source"))return false;
    negatives+=4;
    return true;
}
} // namespace
int main(){
    if(!positive()||!negative())return 1;
    const unsigned native_big=native_order==Order::Big?1:0;
#ifdef __XSDK__
    xsdk_log_write("GALAXY_COOKED_DATA counts=%d malformed=%d native_big=%u",checks,negatives,native_big);
    xsdk_log_write("GALAXY_COOKED_DATA PASS NTBL+NMSG bounded endian conversion");
#else
    std::printf("GALAXY_COOKED_DATA counts=%d malformed=%d native_big=%u\n",checks,negatives,native_big);
    std::puts("GALAXY_COOKED_DATA_HOST PASS NTBL+NMSG bounded endian conversion");
#endif
    return 0;
}
