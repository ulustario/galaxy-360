#include "audio_meta_fixture.hpp"
#include <cstdio>
#include <array>
#ifdef __XSDK__
#include <xsdk/log.h>
#endif
using namespace galaxy::x360::audio_meta;
using namespace galaxy::x360::audio_meta::fixture;
int main(){
    std::size_t positives=0,negatives=0,mutations=0,accepted=0;
    auto verify=[&](const auto& le,const auto& be,auto valid,auto convert){
        using A=typename std::decay<decltype(le)>::type;
        A out{};
        if(!valid(le.data(),le.size(),Order::Little)||!valid(be.data(),be.size(),Order::Big)||
           !convert(le.data(),le.size(),out.data(),out.size(),Order::Little,Order::Big)||out!=be||
           !convert(be.data(),be.size(),out.data(),out.size(),Order::Big,Order::Little)||out!=le)return false;
        ++positives;
        for(auto order:{Order::Little,Order::Big}){
            const auto& src=order==Order::Little?le:be;
            for(std::size_t n=0;n<src.size();++n){
                out.fill(0xf1);auto prior=out;
                if(valid(src.data(),n,order)||convert(src.data(),n,out.data(),out.size(),order,order)||out!=prior)return false;
                ++negatives;
            }
            for(std::size_t i=0;i<src.size();++i)for(U8 b:{U8(1),U8(0x80)}){
                auto m=src;m[i]^=b;++mutations;out.fill(0x55);auto prior=out;
                const bool validMut=valid(m.data(),m.size(),order);
                const Order other=order==Order::Little?Order::Big:Order::Little;
                bool ok=convert(m.data(),m.size(),out.data(),out.size(),order,other);
                if(ok!=validMut||(!ok&&prior!=out))return false;
                if(ok){++accepted;A round{};if(!convert(out.data(),out.size(),round.data(),round.size(),other,order)||round!=m)return false;}
            }
        }
        return true;
    };
    for(auto which:{Kind::Speaker,Kind::Me}){
        auto valid=[&](const U8* p,std::size_t n,Order o){return named(p,n,o,which,nullptr,2);};
        auto copy=[&](const U8* p,std::size_t n,U8* dst,std::size_t cap,Order from,Order to){return copy_named(p,n,dst,cap,from,to,which,2);};
        if(which==Kind::Speaker){if(!verify(table<Kind::Speaker>(Order::Little),table<Kind::Speaker>(Order::Big),valid,copy))return 1;}
        else if(!verify(table<Kind::Me>(Order::Little),table<Kind::Me>(Order::Big),valid,copy))return 2;
    }
    if(!verify(waves(Order::Little),waves(Order::Big),[](const U8* p,std::size_t n,Order o){return silent_csw(p,n,o);},copy_silent_csw))return 3;
    if(!verify(empty_me(Order::Little),empty_me(Order::Big),empty_nmes,copy_empty_nmes))return 4;
    if(!verify(empty_chord(Order::Little),empty_chord(Order::Big),empty_cit,copy_empty_cit))return 5;
    // Cases of same wave with alias offsets, and zero entries.
    std::array<U8,36> alias{};w32(alias.data(),36,Order::Little);w32(alias.data()+4,2,Order::Little);w32(alias.data()+8,16,Order::Little);w32(alias.data()+12,16,Order::Little);w32(alias.data()+16,8,Order::Little);
    std::array<U8,36> out{};if(!copy_silent_csw(alias.data(),alias.size(),out.data(),out.size(),Order::Little,Order::Big)||!silent_csw(out.data(),out.size(),Order::Big))return 6;
    auto before=out;auto invalid=alias;invalid[28]=1;if(copy_silent_csw(invalid.data(),invalid.size(),out.data(),out.size(),Order::Little,Order::Big)||before!=out)return 7;
    ++negatives;
#ifdef __XSDK__
    xsdk_log_write("GALAXY_AUDIO_META PASS formats=%u invalid=%u mutations=%u accepted=%u silence=1 native_big=%d",
        unsigned(positives),unsigned(negatives),unsigned(mutations),unsigned(accepted),
        int(galaxy::x360::nsnd::native_order()==Order::Big));
#else
    std::printf("GALAXY_AUDIO_META PASS formats=%zu invalid=%zu mutations=%zu accepted=%zu silence=1 native_big=%d\n",
        positives,negatives,mutations,accepted,int(galaxy::x360::nsnd::native_order()==Order::Big));
#endif
    return 0;
}
