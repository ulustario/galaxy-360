// Host fault injection around actual staged save_files.cpp (no game data).
#include "galaxy/save_files.h"
#include <algorithm>
#include <array>
#include <cassert>
#include <cerrno>
#include <cstdarg>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <string>
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>

namespace {
enum class Fault { None, Missing, Denied, StatError, ShortEintr, PrematureEof, CloseError, UnlinkAfterOpen };
Fault fault=Fault::None;
std::string owned;
int tracked=-1;
unsigned opened=0,closed=0,read_calls=0;
constexpr char contents[]="owned-save-data";
}
extern "C" int __real_open(const char*,int,...);
extern "C" int __real_fstat(int,struct stat*);
extern "C" ssize_t __real_read(int,void*,size_t);
extern "C" int __real_close(int);
extern "C" int __wrap_open(const char* path,int flags,...){
    mode_t mode=0;
    if(flags&O_CREAT){va_list a;va_start(a,flags);mode=va_arg(a,mode_t);va_end(a);}
    const bool match=path && owned==path && (flags&O_ACCMODE)==O_RDONLY;
    if(match && fault==Fault::Missing){errno=ENOENT;return -1;}
    if(match && fault==Fault::Denied){errno=EACCES;return -1;}
    const int fd=(flags&O_CREAT)?__real_open(path,flags,mode):__real_open(path,flags);
    if(match && fd>=0){
        assert(tracked<0);tracked=fd;++opened;
        // A real POSIX unlink after successful open, still read the owned fd.
        if(fault==Fault::UnlinkAfterOpen)assert(::unlink(path)==0);
    }
    return fd;
}
extern "C" int __wrap_fstat(int fd,struct stat* info){
    if(fd==tracked && fault==Fault::StatError){errno=EIO;return -1;}
    return __real_fstat(fd,info);
}
extern "C" ssize_t __wrap_read(int fd,void* data,size_t n){
    if(fd==tracked){
        ++read_calls;
        if(fault==Fault::ShortEintr && read_calls==1){errno=EINTR;return -1;}
        if(fault==Fault::ShortEintr)n=std::min(n,size_t(2));
        if(fault==Fault::PrematureEof)return 0;
    }
    return __real_read(fd,data,n);
}
extern "C" int __wrap_close(int fd){
    const bool match=fd==tracked;
    if(match){tracked=-1;++closed;}
    const int rc=__real_close(fd);
    if(match && fault==Fault::CloseError){assert(rc==0);errno=EIO;return -1;}
    return rc;
}
int main(int argc,char** argv){
    assert(argc==2);
    namespace fs=std::filesystem;
    const fs::path folder=argv[1],path=folder/"owned-save.bin";
    owned=path.string();assert(!fs::exists(path));
    {std::ofstream out(path,std::ios::binary);out.write(contents,sizeof(contents)-1);assert(out);}
    std::array<char,32> data{};
    auto call=[&](Fault f,unsigned capacity,galaxy::saves::Result expected,bool owns){
        fault=f;read_calls=0;data.fill(0);std::uint32_t length=0xdeadbeef;
        const auto nopen=opened,nclose=closed;
        const auto result=galaxy::saves::read(folder,"owned-save.bin",data.data(),capacity,&length);
        assert(result==expected && tracked<0 && opened==nopen+(owns?1:0) && closed==nclose+(owns?1:0));
        if(expected==galaxy::saves::kDone||expected==galaxy::saves::kTooLarge)
            assert(length==sizeof(contents)-1);
        if(expected==galaxy::saves::kDone)assert(std::memcmp(data.data(),contents,sizeof(contents)-1)==0);
        if(f==Fault::Missing||f==Fault::Denied||f==Fault::StatError)assert(length==0xdeadbeef);
    };
    call(Fault::None,data.size(),galaxy::saves::kDone,true);
    call(Fault::None,2,galaxy::saves::kTooLarge,true);
    // Reproduce actual Xenia observation: pathname still exists, but open
    // returns ENOENT. It must not be confused with EACCES or failed I/O.
    assert(fs::exists(path));call(Fault::Missing,data.size(),galaxy::saves::kNoFile,false);
    assert(fs::exists(path));call(Fault::Denied,data.size(),galaxy::saves::kFailed,false);
    call(Fault::StatError,data.size(),galaxy::saves::kFailed,true);
    call(Fault::ShortEintr,data.size(),galaxy::saves::kDone,true);assert(read_calls>2);
    call(Fault::PrematureEof,data.size(),galaxy::saves::kFailed,true);
    call(Fault::CloseError,data.size(),galaxy::saves::kFailed,true);
    call(Fault::UnlinkAfterOpen,data.size(),galaxy::saves::kDone,true);assert(!fs::exists(path));
    call(Fault::None,data.size(),galaxy::saves::kNoFile,false);
    fault=Fault::None;std::uint32_t length=0;
    assert(galaxy::saves::read(folder,"../outside",data.data(),data.size(),&length)==galaxy::saves::kFailed);
    assert(opened==closed && tracked<0);
    std::printf("GALAXY_NATIVE_SAVE_READ_HOST PASS: ENOENT versus denied, owned fstat, EINTR/partial, EOF, close, unlink; opened=%u closed=%u\\n",opened,closed);
}
