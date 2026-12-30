// Implementazione target Nebula AssetStore, separata dal backend mmap desktop.
// Formato v18 verificato da asset_store_le.hpp; nessun contenuto di gioco incorporato.
#include "galaxy/asset_store.h"
#include "galaxy/asset_store_le.hpp"
#include <algorithm>
#include <array>
#include <cctype>
#include <cstdio>
#include <cstring>
#include <limits>
#include <mutex>
#include <new>
#include <utility>
#if defined(__XSDK__) || defined(GALAXY_ASSET_NT_TEST)
#include <fcntl.h>
#include <xsdk/kernel.h>
// ABI interna del pin xsdk 6fc921789543ca47eb869419dfef9fac35912999:
// path_private.h + file_private.h (29+519+1). Riutilizzare il resolver reale
// preserva dispositivi DOS, cwd, FATX/exFAT e separatori come open().
extern "C" int xsdk_path_resolve(int,const char*,char*);
extern "C" void xsdk_path_attributes(const char*,ANSI_STRING*,OBJECT_ATTRIBUTES*);
#elif !defined(_MSC_VER)
#include <sys/types.h>
#endif

namespace galaxy::assets {
namespace {
using galaxy360::pak::span_ok;
// Limiti conservativi provvisori, condivisi da store e overlay. Non sono
// misure di memoria disponibile. Map restituisce puntatori stabili sino a close.
constexpr std::size_t kIndexBudget=24u*1024u*1024u, kResidentBudget=96u*1024u*1024u;
constexpr unsigned kRegionLimit=4096, kOverlayLimit=8;
constexpr std::size_t kAlignment=128;
unsigned char lower(unsigned char c){return c>='A'&&c<='Z'?c+('a'-'A'):c;}
bool equal_ascii(std::string_view a,std::string_view b){return a.size()==b.size()&&std::equal(a.begin(),a.end(),b.begin(),[](char x,char y){return lower(x)==lower(y);});}
bool archive(std::string_view part){return part.size()>4&&(equal_ascii(part.substr(part.size()-4),".arc")||equal_ascii(part.substr(part.size()-4),".szs"));}
#if defined(__XSDK__) || defined(GALAXY_ASSET_NT_TEST)
// off_t xsdk e' signed 32 bit. Niente lseek/fstat: questi possono
// troncare posizioni e dimensioni oltre 2 GiB anche con FileSlot u64.
class NativeFile {
    HANDLE handle_=0;
public:
    NativeFile()=default;NativeFile(const NativeFile&)=delete;
    ~NativeFile(){if(handle_)NtClose(handle_);}
    bool open(const std::filesystem::path& path,std::uint64_t& size){
        char resolved[29+519+1]{};
        if(xsdk_path_resolve(AT_FDCWD,path.c_str(),resolved)!=0)return false;
        ANSI_STRING name{};OBJECT_ATTRIBUTES attrs{};xsdk_path_attributes(resolved,&name,&attrs);
        IO_STATUS_BLOCK io{};HANDLE handle=0;
        const auto status=NtCreateFile(&handle,std::uint32_t(GENERIC_READ)|SYNCHRONIZE,&attrs,&io,nullptr,FILE_ATTRIBUTE_NORMAL,
                                       FILE_SHARE_READ,FILE_OPEN,FILE_SYNCHRONOUS_IO_NONALERT|FILE_NON_DIRECTORY_FILE);
        if(!NT_SUCCESS(status)||!handle)return false;
        handle_=handle; // anche query fallita lascia la close unica al RAII
        FILE_NETWORK_OPEN_INFORMATION info{};io={};
        if(!NT_SUCCESS(NtQueryInformationFile(handle_,&io,&info,sizeof(info),FILE_NETWORK_OPEN_INFORMATION_CLASS)))return false;
        size=info.end_of_file;return true;
    }
    bool read(std::uint64_t at,std::size_t length,void* dest){
        if(!handle_)return false;
        auto* p=static_cast<std::uint8_t*>(dest);
        while(length){const std::uint32_t chunk=std::uint32_t(std::min<std::size_t>(length,1024u*1024u));IO_STATUS_BLOCK io{};
            const auto status=NtReadFile(handle_,0,nullptr,nullptr,&io,p,chunk,&at);
            if(!NT_SUCCESS(status)||!io.information||io.information>chunk)return false;
            p+=io.information;length-=io.information;at+=io.information;
        }
        return true;
    }
};
#else
#if defined(_MSC_VER)
using Offset=__int64;
bool seek(std::FILE* f,std::uint64_t at,int from){return at<=std::uint64_t(std::numeric_limits<Offset>::max())&&_fseeki64(f,static_cast<Offset>(at),from)==0;}
Offset tell(std::FILE* f){return _ftelli64(f);}
std::FILE* open_file(const std::filesystem::path& path){return _wfopen(path.c_str(),L"rb");}
#else
using Offset=off_t;
bool seek(std::FILE* f,std::uint64_t at,int from){return at<=std::uint64_t(std::numeric_limits<Offset>::max())&&::fseeko(f,static_cast<Offset>(at),from)==0;}
Offset tell(std::FILE* f){return ::ftello(f);}
std::FILE* open_file(const std::filesystem::path& path){return std::fopen(path.c_str(),"rb");}
#endif
class NativeFile {
    std::FILE* file_=nullptr;
public:
    NativeFile()=default;NativeFile(const NativeFile&)=delete;
    ~NativeFile(){if(file_)std::fclose(file_);}
    bool open(const std::filesystem::path& path,std::uint64_t& size){
        file_=open_file(path);if(!file_||!seek(file_,0,SEEK_END))return false;
        const auto end=tell(file_);if(end<0)return false;size=std::uint64_t(end);return true;
    }
    bool read(std::uint64_t at,std::size_t length,void* dest){
        if(!file_||!seek(file_,at,SEEK_SET))return false;
        auto* p=static_cast<std::uint8_t*>(dest);
        while(length){const auto chunk=std::min<std::size_t>(length,1024u*1024u);const auto got=std::fread(p,1,chunk,file_);if(!got)return false;p+=got;length-=got;}
        return true;
    }
};
#endif
}

struct AssetStore::NativeBudget {
    std::mutex lock;
    std::size_t used=0;unsigned regions=0;
    bool acquire(std::size_t bytes,bool region){std::lock_guard<std::mutex> g(lock);if(bytes>kResidentBudget-used||(region&&regions>=kRegionLimit))return false;used+=bytes;regions+=region?1:0;return true;}
    void release(std::size_t bytes,bool region){std::lock_guard<std::mutex> g(lock);used-=bytes;regions-=region?1:0;}
};
struct AssetStore::NativeState {
    struct Region {
        std::uint64_t offset;std::size_t size,charge;bool writable;
        std::unique_ptr<std::uint8_t[]> storage;std::uint8_t* data;
    };
    std::shared_ptr<NativeBudget> pool;std::mutex io,cache;
    NativeFile file;const std::uint8_t* image=nullptr;std::uint64_t size=0;
    std::unique_ptr<std::uint8_t[]> index;std::size_t index_charge=0;
    galaxy360::pak::IndexView view;
    std::vector<Region> regions;
    NativeState(std::shared_ptr<NativeBudget> b):pool(std::move(b)){}
    ~NativeState(){view.close();for(auto& r:regions){r.storage.reset();pool->release(r.charge,true);}regions.clear();index.reset();if(index_charge)pool->release(index_charge,false);}
    bool read(std::uint64_t at,std::size_t length,void* dest){
        if(!span_ok(at,length,size)||(length&&!dest))return false;
        if(!length)return true;
        if(image){std::memcpy(dest,image+std::size_t(at),length);return true;}
        std::lock_guard<std::mutex> g(io);
        return file.read(at,length,dest);
    }
    std::uint8_t* map(std::uint64_t at,std::size_t length,bool writable){
        if(!span_ok(at,length,size))return nullptr;
        std::lock_guard<std::mutex> g(cache);
        // Nessuna eviction: il chiamante originale non rilascia map() e
        // conserva i puntatori. Dedup anche sottointervalli gia residenti.
        if(!writable)for(auto& r:regions)if(!r.writable&&at>=r.offset&&span_ok(at-r.offset,length,r.size))return r.data+std::size_t(at-r.offset);
        const std::size_t want=std::max<std::size_t>(length,1);
        if(want>kResidentBudget-kAlignment)return nullptr;
        const std::size_t charge=want+kAlignment-1;
        if(!pool->acquire(charge,true))return nullptr;
        std::unique_ptr<std::uint8_t[]> storage(new(std::nothrow) std::uint8_t[charge]);
        if(!storage){pool->release(charge,true);return nullptr;}
        // Mantiene i bit bassi dell'offset come una mapping page-aligned.
        const auto base=reinterpret_cast<std::uintptr_t>(storage.get());
        auto* data=storage.get()+std::size_t((at-base)&(kAlignment-1));
        if(!read(at,length,data)){pool->release(charge,true);return nullptr;}
        try{regions.push_back({at,length,charge,writable,std::move(storage),data});}
        catch(const std::bad_alloc&){pool->release(charge,true);return nullptr;}
        return data;
    }
    bool unmap(void* data,std::size_t length){
        std::lock_guard<std::mutex> g(cache);
        for(auto it=regions.begin();it!=regions.end();++it)if(it->writable&&it->data==data&&it->size==length){const auto charge=it->charge;regions.erase(it);pool->release(charge,true);return true;}
        return false;
    }
};

AssetStore::AssetStore()=default;
AssetStore::~AssetStore(){close();}
void AssetStore::close(){overlay_.reset();native_.reset();count_=0;game_id_.clear();revision_=0;}
std::string store_path(std::string_view path){
    const auto root=path.find_first_not_of('/');std::string result(path.substr(0,root==std::string_view::npos?path.size():root));if(root==std::string_view::npos)return result;
    std::vector<std::string_view> parts;for(auto rest=path.substr(root);;){const auto slash=rest.find('/');parts.push_back(rest.substr(0,slash));if(slash==std::string_view::npos)break;rest.remove_prefix(slash+1);}
    const bool stage=parts.size()>2&&equal_ascii(parts[0],"StageData")&&!archive(parts[1])&&archive(parts[2]);
    for(std::size_t i=0;i<parts.size();++i){if(stage&&i==1)continue;if(i)result+='/';auto part=parts[i];result.append(archive(part)?part.substr(0,part.size()-4):part);}
    return result;
}
bool AssetStore::open_impl(const std::filesystem::path& path,std::shared_ptr<NativeBudget> budget){
    close();try{
        auto state=std::make_unique<NativeState>(std::move(budget));
        if(!state->file.open(path,state->size))return false;
        std::uint8_t bytes[64];galaxy360::pak::Header h{};
        if(!state->read(0,sizeof(bytes),bytes)||!galaxy360::pak::decode_header(bytes,sizeof(bytes),state->size,kIndexBudget,h))return false;
        const auto index_size=std::size_t(h.index_size);if(!state->pool->acquire(index_size,false))return false;state->index_charge=index_size;
        state->index.reset(new(std::nothrow) std::uint8_t[index_size]);
        if(!state->index||!state->read(h.nodes,index_size,state->index.get())||!state->view.open(bytes,sizeof(bytes),state->size,kIndexBudget,state->index.get(),index_size))return false;
        game_id_=h.game_id;revision_=h.revision;count_=h.count;native_=std::move(state);return true;
    }catch(const std::bad_alloc&){close();return false;}
}
bool AssetStore::open(const std::filesystem::path& path){close();try{return open_impl(path,std::make_shared<NativeBudget>());}catch(const std::bad_alloc&){return false;}}
bool AssetStore::load(const std::uint8_t* data,std::size_t length){
    close();try{
        galaxy360::pak::Header h{};if(!galaxy360::pak::decode_header(data,length,length,kIndexBudget,h))return false;
        auto state=std::make_unique<NativeState>(std::make_shared<NativeBudget>());state->image=data;state->size=length;
        if(!state->view.open(data,length,length,kIndexBudget,data+std::size_t(h.nodes),std::size_t(h.index_size)))return false;
        game_id_=h.game_id;revision_=h.revision;count_=h.count;native_=std::move(state);return true;
    }catch(const std::bad_alloc&){close();return false;}
}
bool AssetStore::attach_overlay(const std::filesystem::path& path){
    if(!native_)return false;
    try{
        std::uint64_t total=count_;unsigned depth=0;auto* last=this;
        while(last->overlay_){last=last->overlay_.get();total+=last->count_;++depth;}
        if(depth>=kOverlayLimit)return false;
        auto next=std::make_unique<AssetStore>();
        if(!next->open_impl(path,native_->pool)||total+next->count_>std::uint64_t(std::numeric_limits<std::int32_t>::max()))return false;
        last->overlay_=std::move(next);return true;
    }catch(const std::bad_alloc&){return false;}
}
bool AssetStore::read(std::uint64_t at,std::size_t length,void* dest)const{
    if(at>=kOverlayPosition)return overlay_&&overlay_->read(at-kOverlayPosition,length,dest);
    return native_&&native_->read(at,length,dest);
}
const std::uint8_t* AssetStore::map(std::uint64_t at,std::size_t length)const{
    if(at>=kOverlayPosition)return overlay_?overlay_->map(at-kOverlayPosition,length):nullptr;
    if(!native_||!span_ok(at,length,native_->size))return nullptr;
    if(native_->image)return native_->image+std::size_t(at);
    return native_->map(at,length,false);
}
std::uint8_t* AssetStore::map_private(std::uint64_t at,std::size_t length)const{
    if(at>=kOverlayPosition)return overlay_?overlay_->map_private(at-kOverlayPosition,length):nullptr;
    return native_?native_->map(at,length,true):nullptr;
}
void AssetStore::unmap_private(void* data,std::size_t length)const{if(native_&&native_->unmap(data,length))return;if(overlay_)overlay_->unmap_private(data,length);}
std::optional<Entry> AssetStore::entry(std::int32_t index)const{
    if(index<0||!native_)return std::nullopt;
    if(std::uint32_t(index)>=count_){auto e=overlay_?overlay_->entry(index-static_cast<std::int32_t>(count_)):std::nullopt;if(e){e->index+=std::int32_t(count_);e->position+=kOverlayPosition;}return e;}
    galaxy360::pak::Node n{};if(!native_->view.node(std::uint32_t(index),n))return std::nullopt;
    Entry e{};e.index=index;e.folder=n.folder();e.archive=(n.flags&2)!=0;e.kind=std::uint8_t(n.flags>>8);e.position=n.position;e.length=n.size;e.children=n.folder()?n.children:0;e.name=native_->view.name(std::uint32_t(index));return e;
}
std::optional<Entry> AssetStore::child(std::int32_t folder,std::uint32_t index)const{
    if(folder<0||!native_)return std::nullopt;
    if(std::uint32_t(folder)>=count_){auto e=overlay_?overlay_->child(folder-std::int32_t(count_),index):std::nullopt;if(e){e->index+=std::int32_t(count_);e->position+=kOverlayPosition;}return e;}
    galaxy360::pak::Node n{};if(!native_->view.node(std::uint32_t(folder),n)||!n.folder()||index>=n.children)return std::nullopt;return entry(std::int32_t(n.first+index));
}
std::optional<Entry> AssetStore::find_own(std::string_view path)const{
    if(!native_)return std::nullopt;
    std::array<std::string_view,16> parts{};std::size_t depth=0;const bool folder_only=path.size()>1&&path.back()=='/';
    while(!path.empty()){const auto slash=path.find('/');const auto part=path.substr(0,slash);path=slash==std::string_view::npos?std::string_view{}:path.substr(slash+1);if(part.empty()){depth=0;continue;}if(part==".")continue;if(part==".."){if(depth)--depth;continue;}if(depth==parts.size())return std::nullopt;parts[depth++]=part;}
    std::uint64_t hash=0xcbf29ce484222325ull;const auto add=[&](unsigned char c){hash=(hash^lower(c))*0x100000001b3ull;};
    for(std::size_t i=0;i<depth;i++){if(i)add('/');for(char c:parts[i])add(c);}
    std::uint32_t result=0;if(!native_->view.find_hash(hash,result))return std::nullopt;
    // Non fidarsi di una chiave numerica corrotta: verificare il vero path
    // attraversando parent (BFS garantisce che l'indice decresce).
    std::uint32_t at=result;for(std::size_t d=depth;d>0;--d){galaxy360::pak::Node n{};if(!at||!native_->view.node(at,n)||!equal_ascii(native_->view.name(at),parts[d-1]))return std::nullopt;at=n.parent;}if(at)return std::nullopt;
    auto e=entry(std::int32_t(result));return e&&(!folder_only||e->folder)?e:std::nullopt;
}
std::optional<Entry> AssetStore::find(std::string_view path)const{
    if(overlay_){auto e=overlay_->find(path);if(e&&(!e->folder||e->archive||!find_own(path))){e->index+=std::int32_t(count_);e->position+=kOverlayPosition;return e;}}return find_own(path);
}
std::optional<Entry> AssetStore::added_child(std::string_view path,std::uint32_t index)const{
    if(!overlay_||!find_own(path))return std::nullopt;
    auto folder=overlay_->find_own(path);if(!folder||!folder->folder)return std::nullopt;
    std::string base(path);if(base.empty()||base.back()!='/')base+='/';std::uint32_t added=0;
    for(std::uint32_t i=0;i<folder->children;++i){auto e=overlay_->child(folder->index,i);if(!e||find_own(base+e->name))continue;if(added++==index){e->index+=std::int32_t(count_);e->position+=kOverlayPosition;return e;}}return std::nullopt;
}
std::vector<std::string> AssetStore::language_folders()const{
    std::vector<std::string> folders;constexpr std::string_view regions[]={"Us","Eu","Jp","Kr","Cn","Tw"};
    for(std::uint32_t i=0;;++i){auto e=child(0,i);if(!e)return folders;if(!e->folder)continue;const std::string_view name=e->name;
        for(auto r:regions)if(name.size()>r.size()&&name.substr(0,r.size())==r&&std::isupper(static_cast<unsigned char>(name[r.size()]))&&std::all_of(name.begin()+r.size(),name.end(),[](char c){return std::isalpha(static_cast<unsigned char>(c))!=0;})){folders.emplace_back(name);break;}}
}
} // namespace galaxy::assets
