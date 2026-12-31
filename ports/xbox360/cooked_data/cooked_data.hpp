/* SPDX-License-Identifier: GPL-3.0-only */
#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>

namespace galaxy::x360::cooked {
using U8=std::uint8_t;
using U16=std::uint16_t;
using U32=std::uint32_t;
enum class Order { Little, Big };
#if defined(__BYTE_ORDER__) && __BYTE_ORDER__ == __ORDER_BIG_ENDIAN__
constexpr Order native_order=Order::Big;
#elif defined(__BYTE_ORDER__) && __BYTE_ORDER__ == __ORDER_LITTLE_ENDIAN__
constexpr Order native_order=Order::Little;
#else
#error "Ordine dei byte del target non verificato"
#endif
constexpr U32 no_node=0xffffffff;
inline U16 le16(const U8* p){return U16(U16(p[0])|(U16(p[1])<<8));}
inline U32 le32(const U8* p){return U32(p[0])|(U32(p[1])<<8)|(U32(p[2])<<16)|(U32(p[3])<<24);}
inline void word16(U8* dst,U16 n,Order order){
    if(order==Order::Big){dst[0]=U8(n>>8);dst[1]=U8(n);}
    else {dst[0]=U8(n);dst[1]=U8(n>>8);}
}
inline void word32(U8* dst,U32 n,Order order){
    for(unsigned i=0;i<4;++i)dst[order==Order::Big?3-i:i]=U8(n>>(i*8));
}
// Moltiplicazione e somma limitate alla dimensione effettiva del file.
// Valide anche su PPC32, dove size_t puo' essere largo 32 bit.
inline bool extent(std::size_t start,std::size_t count,std::size_t stride,
                   std::size_t size,std::size_t& end){
    if(!stride||start>size||count>(size-start)/stride)return false;
    end=start+count*stride;
    return true;
}
inline bool zeroes(const U8* p,std::size_t count){
    for(std::size_t i=0;i<count;++i)if(p[i])return false;
    return true;
}
inline bool separate(const void* src,const void* dst,std::size_t size){
    if(!src||!dst)return false;
    const auto a=reinterpret_cast<std::uintptr_t>(src),b=reinterpret_cast<std::uintptr_t>(dst);
    return a<b ? b-a>=size : a-b>=size;
}
// Il testo NTBL puo' contenere byte Shift-JIS non convertibili (il cooker
// li conserva). Non si impone una codifica UTF-8 piu' stretta del sorgente.
struct TableShape{
    std::size_t rows,cols,cells,rows_at,text_at,text_size;
};
inline bool table_shape(const void* input,std::size_t size,TableShape& result){
    const auto* p=static_cast<const U8*>(input);
    if(!p||size<32||std::memcmp(p,"NTBL",4)||!zeroes(p+24,8))return false;
    const std::size_t rows=le32(p+4),cols=le32(p+8),rows_at=le32(p+12),
        text_at=le32(p+16),text_size=le32(p+20);
    // getNumEntries/getNumFields e gli indici della classe Table sono s32.
    if(rows>0x7fffffff||cols>0x7fffffff)return false;
    std::size_t col_end=0,cell_end=0,text_end=0;
    if(!extent(32,cols,12,size,col_end)||rows_at!=col_end)return false;
    if(!cols&&rows)return false;
    if(rows&&cols>(size-rows_at)/4/rows)return false;
    const std::size_t cells=rows*cols;
    if(cells>0x7fffffff||!extent(rows_at,cells,4,size,cell_end)||cell_end!=text_at||
       !text_size||!extent(text_at,text_size,1,size,text_end))return false;
    // Il cooker completa ogni NTBL al multiplo di 32 con padding zero.
    const std::size_t padding=(32-text_end%32)%32;
    if(size-text_end!=padding||!zeroes(p+text_end,padding)||p[text_at]||p[text_end-1])return false;
    for(std::size_t c=0;c<cols;++c){
        const auto* col=p+32+c*12;
        const U8 kind=col[8],width=col[9];
        if(kind>3||!zeroes(col+10,2)||
           (kind==0 ? (width!=8&&width!=16&&width!=32) : width!=32))return false;
    }
    for(std::size_t i=0;i<cells;++i)
        if(p[32+(i%cols)*12+8]==3){
            const std::size_t off=le32(p+rows_at+i*4);
            // Il cooker conserva la stringa vuota a 0 e ogni altra parola
            // inizia subito dopo un terminatore. L'ultimo byte e' verificato.
            if(off>=text_size||(off&&p[text_at+off-1]))return false;
        }
    result={rows,cols,cells,rows_at,text_at,text_size};
    return true;
}
// L'uso originale di MessageId.tbl richiede ricerca binaria su MessageId
// e lettura firmata di Index; non si applica questa politica alle altre NTBL.
inline U32 table_hash(const char* name){
    U32 hash=0;while(*name)hash=hash*31+U8(*name++);return hash;
}
inline bool message_index_shape(const void* input,std::size_t size,std::size_t message_count){
    TableShape shape{};
    if(!table_shape(input,size,shape))return false;
    const auto* p=static_cast<const U8*>(input);
    std::size_t id=shape.cols,index=shape.cols;
    U8 width=0;
    for(std::size_t c=0;c<shape.cols;++c){
        const auto* column=p+32+c*12;
        const U32 hash=le32(column);
        if(hash==table_hash("MessageId")){
            if(id!=shape.cols||column[8]!=3)return false;
            id=c;
        }else if(hash==table_hash("Index")){
            if(index!=shape.cols||column[8]!=0)return false;
            index=c;width=column[9];
        }
    }
    if(id==shape.cols||index==shape.cols)return false;
    const U32 mask=width==32?0xffffffff:((U32(1)<<width)-1);
    const U32 sign=U32(1)<<(width-1);
    const char* previous=nullptr;
    for(std::size_t r=0;r<shape.rows;++r){
        const auto* row=p+shape.rows_at+4*r*shape.cols;
        const auto* text=reinterpret_cast<const char*>(p+shape.text_at+le32(row+4*id));
        if(previous&&std::strcmp(previous,text)>0)return false;
        previous=text;
        const U32 value=le32(row+4*index)&mask;
        // Index=-1 e' il sentinel di ricerca fallita della classe originale.
        if(value!=mask&&((value&sign)||value>=message_count))return false;
    }
    return true;
}
struct MessageShape{
    std::size_t messages,message_at,text_units,text_at,nodes,node_at,branches,branch_at;
};
// La seconda unita' del tag contiene il gruppo nei bit 15:8 e la
// lunghezza del tag in byte nei bit 7:0; dipende dal valore, non dal layout RAM.
constexpr U8 tag_group(U16 head){return U8(head>>8);}
constexpr U8 tag_bytes(U16 head){return U8(head);}
inline bool text_terminated(const U8* text,std::size_t units,std::size_t at){
    while(at<units){
        const U16 unit=le16(text+2*at);
        if(!unit)return true;
        if(unit==0x1a){
            if(units-at<3)return false;
            const U8 bytes=tag_bytes(le16(text+2*(at+1)));
            if(bytes<6||(bytes&1)||bytes/2>units-at)return false;
            at+=bytes/2; // zero interni ai parametri del tag non terminano il testo
        }else ++at;
    }
    return false;
}
inline bool message_shape(const void* input,std::size_t size,MessageShape& result){
    const auto* p=static_cast<const U8*>(input);
    if(!p||size<48||std::memcmp(p,"NMSG",4)||!zeroes(p+36,12))return false;
    const std::size_t nm=le32(p+4),ma=le32(p+8),nt=le32(p+12),ta=le32(p+16),
        nn=le32(p+20),na=le32(p+24),nb=le32(p+28),ba=le32(p+32);
    std::size_t end=0;
    if(ma!=48||!extent(ma,nm,12,size,end)||ta!=end||!extent(ta,nt,2,size,end))return false;
    const std::size_t pad=(4-end%4)%4;
    if(pad>size-end||na!=end+pad||!zeroes(p+end,pad)||
       !extent(na,nn,16,size,end)||ba!=end||!extent(ba,nb,4,size,end)||end!=size)return false;
    for(std::size_t i=0;i<nm;++i){
        const std::size_t at=le32(p+ma+i*12);
        // Il terminatore deve essere raggiungibile nei limiti del payload,
        // saltando correttamente i parametri (anche zero) dei tag.
        if(at>=nt||!text_terminated(p+ta,nt,at))return false;
    }
    for(std::size_t i=0;i<nn;++i){
        const auto* node=p+na+i*16;
        if(!zeroes(node+2,2))return false;
        const U8 kind=node[0];
        const U32 index=le32(node+4),next=le32(node+8),group=le32(node+12);
        // La tabella FLW1 conserva anche eventuali record non riconosciuti:
        // non interpretarli qui. Validare tutti i puntatori dei tre tipi usati.
        if(kind==1&&(index>=nm||(next!=no_node&&next>=nn)))return false;
        if(kind==2&&(group>=nb||nb-group<2))return false;
        if(kind==3&&index>=nb)return false;
    }
    for(std::size_t i=0;i<nb;++i){
        const U32 node=le32(p+ba+i*4);
        if(node!=no_node&&node>=nn)return false;
    }
    result={nm,ma,nt,ta,nn,na,nb,ba};
    return true;
}
// Conversione in una copia di pari dimensione; ogni controllo precede
// la prima scrittura. I byte originali mappati possono restare read-only.
inline bool convert_table(const void* input,std::size_t size,void* output,std::size_t capacity,Order order=native_order){
    TableShape shape{};
    if(capacity<size||!separate(input,output,size)||!table_shape(input,size,shape))return false;
    const auto* src=static_cast<const U8*>(input);auto* dst=static_cast<U8*>(output);
    std::memcpy(dst,src,size);
    for(std::size_t at=4;at<32;at+=4)word32(dst+at,le32(src+at),order);
    for(std::size_t c=0;c<shape.cols;++c){
        const std::size_t at=32+c*12;
        word32(dst+at,le32(src+at),order);
        word32(dst+at+4,le32(src+at+4),order);
    }
    for(std::size_t i=0;i<shape.cells;++i){
        const std::size_t at=shape.rows_at+4*i;
        word32(dst+at,le32(src+at),order);
    }
    return true;
}
inline bool convert_message(const void* input,std::size_t size,void* output,std::size_t capacity,Order order=native_order){
    MessageShape shape{};
    if(capacity<size||!separate(input,output,size)||!message_shape(input,size,shape))return false;
    const auto* src=static_cast<const U8*>(input);auto* dst=static_cast<U8*>(output);
    std::memcpy(dst,src,size);
    for(std::size_t at=4;at<48;at+=4)word32(dst+at,le32(src+at),order);
    for(std::size_t i=0;i<shape.messages;++i){
        const std::size_t at=shape.message_at+i*12;
        word32(dst+at,le32(src+at),order);
        word16(dst+at+4,le16(src+at+4),order);
    }
    for(std::size_t i=0;i<shape.text_units;++i){
        const std::size_t at=shape.text_at+i*2;
        word16(dst+at,le16(src+at),order);
    }
    for(std::size_t i=0;i<shape.nodes;++i)
        for(std::size_t field=4;field<16;field+=4){
            const std::size_t at=shape.node_at+i*16+field;
            word32(dst+at,le32(src+at),order);
        }
    for(std::size_t i=0;i<shape.branches;++i){
        const std::size_t at=shape.branch_at+i*4;
        word32(dst+at,le32(src+at),order);
    }
    return true;
}
} // namespace galaxy::x360::cooked
