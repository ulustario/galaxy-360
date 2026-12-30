// The genuine stock host returns 2 on absent game.pak, before attach or writes.
// Validate that negative boot without shipping/mapping any game data.
#include "arena_memory_x360.hpp"
#include <nebula_module.h>
#include <sys/stat.h>
#include <cerrno>
#include <cstdio>
#ifdef __XSDK__
#include <xsdk/log.h>
#endif
int galaxy_native_host_main(int argc,char** argv);
namespace {
bool absent(const char* path){struct stat info{};errno=0;return ::stat(path,&info)==-1 && errno==ENOENT;}
int fail(const char* reason,int code){
#ifdef __XSDK__
    xsdk_log_write("GALAXY_NATIVE_HOST_MISSING_DATA FAIL: %s",reason);
#else
    std::printf("GALAXY_NATIVE_HOST_MISSING_DATA FAIL: %s\n",reason);
#endif
    return code;
}
}
int main(){
    // The test runner supplies only this XEX in a new game:/ directory.
    constexpr char pak[]="game:/data/game.pak";
    char save[]="game:/__galaxy_missing_data_probe__/save";
    if(!absent(pak)||!absent(save))return fail("fixture path not absent",1);
    if(nebula_host()!=nullptr)return fail("game attached before actual host",2);
    const auto before=galaxy360::arena::stats();
    char app[]="galaxy_native_host_missing_data",flag[]="--saves";
    char* argv[]={app,flag,save,nullptr};
    const int rc=galaxy_native_host_main(3,argv);
    const auto after=galaxy360::arena::stats();
    if(rc!=2||nebula_host()!=nullptr)return fail("actual host did not reject missing game before attach",3);
    if(!absent(save)||before.regions!=after.regions||before.reserved!=after.reserved||
       before.committed!=after.committed)return fail("negative startup changed owned data/VM",4);
#ifdef __XSDK__
    xsdk_log_write("GALAXY_NATIVE_HOST_MISSING_DATA PASS: actual host rc=2, native path/store, module not attached, no save or arena mutation");
#else
    std::puts("GALAXY_NATIVE_HOST_MISSING_DATA_HOST PASS: actual host rc=2, native path/store, module not attached, no save or arena mutation");
#endif
    return 0;
}
