// Solo audit host della frontiera Nt*. L'I/O usa file POSIX reali, non un
// emulator kernel: verifica che il backend passi gli offset u64 senza cast.
#include <xsdk/kernel.h>
#include <sys/stat.h>
#include <unistd.h>
#include <fcntl.h>
#include <algorithm>
#include <atomic>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstring>
namespace {
std::atomic<unsigned> opened{0},closed{0},high_reads{0},short_reads{0};
std::atomic<bool> fail_query{false},fail_read{false};
int descriptor(HANDLE handle){return int(handle)-1;}
}
extern "C" int xsdk_path_resolve(int dir,const char* path,char* resolved){
    if(dir!=AT_FDCWD||!path||!*path||std::strlen(path)>=549)return 1;
    std::strcpy(resolved,path);return 0;
}
extern "C" void xsdk_path_attributes(const char* path,ANSI_STRING* name,OBJECT_ATTRIBUTES* attrs){
    const auto len=std::strlen(path);*name={std::uint16_t(len),std::uint16_t(len+1),path};*attrs={0,name,0};
}
extern "C" NTSTATUS NtCreateFile(HANDLE* handle,std::uint32_t access,const OBJECT_ATTRIBUTES* attrs,IO_STATUS_BLOCK* io,const std::uint64_t*,std::uint32_t,std::uint32_t share,std::uint32_t disposition,std::uint32_t options){
    assert(access==(std::uint32_t(GENERIC_READ)|SYNCHRONIZE)&&share==FILE_SHARE_READ&&disposition==FILE_OPEN&&options==(FILE_SYNCHRONOUS_IO_NONALERT|FILE_NON_DIRECTORY_FILE));
    const int fd=::open(attrs->name->pointer,O_RDONLY);if(fd<0)return STATUS_OBJECT_NAME_NOT_FOUND;
    *handle=HANDLE(fd+1);*io={0,0};++opened;return 0;
}
extern "C" NTSTATUS NtQueryInformationFile(HANDLE handle,IO_STATUS_BLOCK* io,void* out,std::uint32_t size,std::uint32_t cls){
    assert(size==sizeof(FILE_NETWORK_OPEN_INFORMATION)&&cls==FILE_NETWORK_OPEN_INFORMATION_CLASS);
    if(fail_query.exchange(false))return STATUS_INVALID_HANDLE;
    struct stat s{};if(fstat(descriptor(handle),&s)!=0)return STATUS_INVALID_HANDLE;
    auto* n=static_cast<FILE_NETWORK_OPEN_INFORMATION*>(out);n->end_of_file=std::uint64_t(s.st_size);*io={0,size};return 0;
}
extern "C" NTSTATUS NtReadFile(HANDLE handle,HANDLE event,void* apc,void* context,IO_STATUS_BLOCK* io,void* out,std::uint32_t size,const std::uint64_t* at){
    assert(!event&&!apc&&!context&&at&&size>0&&size<=1024*1024);
    if(fail_read.exchange(false))return STATUS_INVALID_HANDLE;
    if(*at>0xffffffffull)++high_reads;
    const auto wanted=std::min<std::uint32_t>(size,7); // forza letture parziali
    const auto n=pread(descriptor(handle),out,wanted,static_cast<off_t>(*at));
    if(n<0)return STATUS_INVALID_HANDLE;
    if(n==0){*io={STATUS_END_OF_FILE,0};return STATUS_END_OF_FILE;}
    if(std::uint32_t(n)<size)++short_reads;
    *io={0,std::uint32_t(n)};return 0;
}
extern "C" NTSTATUS NtClose(HANDLE handle){if(::close(descriptor(handle))!=0)return STATUS_INVALID_HANDLE;++closed;return 0;}
extern "C" void GalaxyNtFailQueryOnce(){fail_query=true;}
extern "C" void GalaxyNtFailReadOnce(){fail_read=true;}
extern "C" void GalaxyVerifyNtHostIo(){assert(opened==closed&&opened>=4&&high_reads>0&&short_reads>0);std::printf("GALAXY_NT_HOST_IO PASS: actual host sparse reads above 4GiB=%u, short reads=%u, exact close=%u/%u (raw kernel calls mocked)\n",high_reads.load(),short_reads.load(),closed.load(),opened.load());}
