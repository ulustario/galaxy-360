#pragma once
// Lettore indipendente dell'indice NBSTORE v18 (pin Nebula 4f40d958).
// Nessun cast da record disco a struttura CPU e nessuna mappatura del pak intero.
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>

namespace galaxy360::pak {
constexpr std::uint64_t header_bytes=64, node_bytes=40, hash_bytes=16;
constexpr std::uint32_t version=18;
constexpr std::uint64_t overlay_position=std::uint64_t{1}<<50;
inline bool span_ok(std::uint64_t pos,std::uint64_t len,std::uint64_t end) {
    return pos<=end && len<=end-pos;
}
inline std::uint32_t le32(const std::uint8_t* p) {
    return std::uint32_t(p[0]) | std::uint32_t(p[1])<<8 | std::uint32_t(p[2])<<16 | std::uint32_t(p[3])<<24;
}
inline std::uint64_t le64(const std::uint8_t* p) {
    return std::uint64_t(le32(p)) | std::uint64_t(le32(p+4))<<32;
}
struct Header {
    std::uint32_t count=0;
    std::uint64_t nodes=0,hashes=0,names=0,names_size=0,file_size=0,index_size=0;
    char game_id[7]{};
    std::uint8_t disc=0,revision=0;
};
// Il budget residente viene deciso dal port, non dal file. Nessun budget
// misurato su hardware e nessuna troncatura size_t/offset oltre i 4 GiB.
inline bool decode_header(const std::uint8_t* p,std::size_t n,std::uint64_t file_size,
                          std::uint64_t budget,Header& result) {
    result={};
    if(!p||n<header_bytes||file_size<header_bytes||file_size>=overlay_position||
       std::memcmp(p,"NBSTORE\0",8)!=0||le32(p+8)!=version)return false;
    Header h{};h.count=le32(p+12);h.nodes=le64(p+16);h.hashes=le64(p+24);
    h.names=le64(p+32);h.names_size=le64(p+40);h.file_size=file_size;
    // Gli indici pubblici sono int32, non unsigned illimitati.
    if(!h.count||h.count>std::uint32_t(std::numeric_limits<std::int32_t>::max())||h.nodes<header_bytes||
       !span_ok(h.nodes,std::uint64_t(h.count)*node_bytes,file_size)||
       h.hashes!=h.nodes+std::uint64_t(h.count)*node_bytes||
       !span_ok(h.hashes,std::uint64_t(h.count)*hash_bytes,file_size)||
       h.names!=h.hashes+std::uint64_t(h.count)*hash_bytes||!h.names_size||
       !span_ok(h.names,h.names_size,file_size)||h.names+h.names_size!=file_size)return false;
    h.index_size=file_size-h.nodes;
    if(h.index_size>budget||h.index_size>std::numeric_limits<std::uint32_t>::max()||
       h.index_size>std::numeric_limits<std::size_t>::max())return false;
    std::memcpy(h.game_id,p+48,6);h.disc=p[54];h.revision=p[55];result=h;return true;
}
struct Node {
    std::uint64_t position=0,size=0;
    std::uint32_t name=0,parent=0,flags=0,first=0,children=0,reserved=0;
    bool folder()const{return (flags&1)!=0;}
};
struct Hash { std::uint64_t value=0;std::uint32_t node=0,reserved=0; };
class IndexView {
    Header h_{};const std::uint8_t* bytes_=nullptr;
    bool raw_node(std::uint32_t i,Node& n)const {
        if(!bytes_||i>=h_.count)return false;
        const auto* p=bytes_+std::size_t(i)*node_bytes;
        n={le64(p),le64(p+8),le32(p+16),le32(p+20),le32(p+24),le32(p+28),le32(p+32),le32(p+36)};
        return true;
    }
    bool raw_hash(std::uint32_t i,Hash& h)const {
        if(!bytes_||i>=h_.count)return false;
        const auto* p=bytes_+std::size_t(h_.hashes-h_.nodes)+std::size_t(i)*hash_bytes;
        h={le64(p),le32(p+8),le32(p+12)};return true;
    }
    const std::uint8_t* names()const{return bytes_+std::size_t(h_.names-h_.nodes);}
    bool validate()const {
        if(names()[0]!=0||names()[std::size_t(h_.names_size-1)]!=0)return false;
        std::uint32_t next_child=1;
        std::uint64_t next_name=1,previous_hash=0;
        for(std::uint32_t i=0;i<h_.count;i++) {
            Node n{};Hash hash{};raw_node(i,n);raw_hash(i,hash);
            if(n.reserved||hash.reserved||hash.node>=h_.count||(i&&hash.value<=previous_hash)||
               n.parent>=h_.count||n.name>=h_.names_size||
               (n.flags&~std::uint32_t{0x0000ff03})!=0||((n.flags&2)!=0&&!n.folder()))return false;
            previous_hash=hash.value;
            // Il cooker enumera i nomi in ordine BFS. Ogni nome scansito
            // una sola volta: evita O(n^2) su offset corrotti ripetuti.
            if(i==0){if(!n.folder()||n.parent||n.name)return false;}
            else {
                if(n.parent>=i||n.name!=next_name||next_name>=h_.names_size)return false;
                const auto* end=static_cast<const std::uint8_t*>(std::memchr(names()+std::size_t(next_name),0,std::size_t(h_.names_size-next_name)));
                if(!end||end==names()+std::size_t(next_name))return false;
                next_name=std::uint64_t(end-names())+1;
                Node parent{};raw_node(n.parent,parent);
                if(!parent.folder()||i<parent.first||i-parent.first>=parent.children)return false;
                if((n.position||n.size)&&(n.position<parent.position||!span_ok(n.position-parent.position,n.size,parent.size)))return false;
            }
            // Cartelle vuote: (0,0). File e cartelle non vuote devono
            // riferirsi ai payload precedenti all'indice, non a header/tabelle.
            if(n.position==0&&n.size==0){if(!n.folder())return false;}
            else if(n.position<header_bytes||!span_ok(n.position,n.size,h_.nodes))return false;
            if(!n.folder()&&(n.first||n.children))return false;
            if(n.children) {
                if(!n.folder()||n.first!=next_child||n.children>h_.count-next_child)return false;
                next_child+=n.children;
            }else if(n.first)return false;
        }
        return next_child==h_.count&&next_name==h_.names_size;
    }
public:
    // Header va sempre ottenuto da decode_header. Ricontrollo completo dei
    // limiti prima di costruire puntatori anche se il chiamante lo modifica.
    bool open(const std::uint8_t* hdr,std::size_t hdr_size,std::uint64_t file_size,
              std::uint64_t budget,const std::uint8_t* index,std::size_t size) {
        close();Header h{};
        if(!decode_header(hdr,hdr_size,file_size,budget,h)||!index||size!=h.index_size)return false;
        h_=h;bytes_=index;
        if(!validate()){close();return false;}return true;
    }
    void close(){h_={};bytes_=nullptr;}
    const Header& header()const{return h_;}
    bool node(std::uint32_t i,Node& n)const{return raw_node(i,n);}
    bool hash(std::uint32_t i,Hash& h)const{return raw_hash(i,h);}
    const char* name(std::uint32_t i)const {
        Node n{};if(!raw_node(i,n))return nullptr;
        return reinterpret_cast<const char*>(names()+std::size_t(n.name));
    }
    // La lookup semantica dei percorsi resta da integrare. Questa ricerca
    // verifica soltanto che la chiave numerica esista nell'indice ordinato.
    bool find_hash(std::uint64_t key,std::uint32_t& result)const {
        if(!bytes_)return false;
        std::uint32_t lo=0,hi=h_.count;
        while(lo<hi){const auto mid=lo+(hi-lo)/2;Hash h{};raw_hash(mid,h);
            if(h.value<key)lo=mid+1;else hi=mid;}
        Hash h{};if(!raw_hash(lo,h)||h.value!=key)return false;result=h.node;return true;
    }
    // Offset assoluto resta u64 (es. pak >4 GiB). Lunghezza del singolo
    // trasferimento e buffer sono limitati dal chiamante e da PPC32.
    bool read_range(std::uint64_t offset,std::uint64_t length,std::uint32_t max_read,std::uint32_t& bytes)const {
        if(!bytes_||offset<header_bytes||length>max_read||!span_ok(offset,length,h_.nodes))return false;
        bytes=std::uint32_t(length);return true;
    }
};
} // namespace galaxy360::pak
