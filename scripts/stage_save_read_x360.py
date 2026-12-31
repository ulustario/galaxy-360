#!/usr/bin/env python3
"""Read the native save through one owned descriptor; preserve desktop behavior."""
from pathlib import Path
import argparse

def one(text,old,new):
    if text.count(new)==1:return text
    if text.count(old)!=1:raise ValueError("Native save read anchor changed: "+repr(old[:80]))
    return text.replace(old,new,1)

def stage(text):
    text=one(text,'#include <system_error>','''#include <system_error>
#if defined(NEBULA_XBOX360)
#include <cerrno>
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>
#endif''')
    old='''        std::error_code error;
        if (!std::filesystem::is_regular_file(path, error)) {
            return kNoFile;
        }
        const std::uintmax_t size = std::filesystem::file_size(path, error);
        if (error || size > UINT32_MAX) {
            return kFailed;
        }
        if (length != nullptr) {
            *length = static_cast<std::uint32_t>(size);
        }
        if (size > capacity) {
            return kTooLarge;
        }
        std::ifstream in(path, std::ios::binary);
        in.read(static_cast<char*>(buffer), static_cast<std::streamsize>(size));
        return in && static_cast<std::uintmax_t>(in.gcount()) == size ? kDone : kFailed;'''
    native='''#if defined(NEBULA_XBOX360)
        // Il nome puo' risultare ancora presente a stat dopo delete (Xenia).
        // Aprire una volta e misurare/leggere lo stesso handle, non il nome.
        const int opened=::open(path.c_str(), O_RDONLY);
        if(opened<0){
            const int why=errno;
            return (why==ENOENT || why==EISDIR)?kNoFile:kFailed;
        }
        struct Owned {
            int fd;
            ~Owned(){if(fd>=0)(void)::close(fd);}
            bool close_checked(){const int handle=fd;fd=-1;return ::close(handle)==0;}
        } file{opened};
        struct stat info{};
        if(::fstat(file.fd,&info)!=0)return kFailed;
        if(!S_ISREG(info.st_mode))return kNoFile;
        if(info.st_size<0 || static_cast<std::uintmax_t>(info.st_size)>UINT32_MAX)return kFailed;
        const auto size=static_cast<std::uint32_t>(info.st_size);
        if(length)*length=size;
        if(size>capacity)return kTooLarge;
        if(size && !buffer)return kFailed;
        auto* dst=static_cast<char*>(buffer);
        std::uint32_t left=size;
        while(left){
            const std::size_t chunk=left>1024*1024?1024*1024:left;
            const ssize_t got=::read(file.fd,dst,chunk);
            if(got<0 && errno==EINTR)continue;
            if(got<=0 || static_cast<std::size_t>(got)>chunk)return kFailed;
            dst+=got;left-=static_cast<std::uint32_t>(got);
        }
        return file.close_checked()?kDone:kFailed;
#else
'''+old+'''
#endif'''
    return one(text,old,native)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tree",required=True,type=Path)
    a=p.parse_args()
    file=a.tree/"runtime/src/save_files.cpp"
    text=file.read_text(encoding="utf-8")
    out=stage(text)
    if stage(out)!=out:raise ValueError("Non-idempotent native save read")
    if out!=text:file.write_text(out,encoding="utf-8")
    print("GALAXY_NATIVE_SAVE_READ_STAGE PASS")
