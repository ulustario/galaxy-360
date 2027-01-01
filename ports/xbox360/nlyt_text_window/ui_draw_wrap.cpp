/* SPDX-License-Identifier: GPL-3.0-only */
#include "Game/System/GameSystem.hpp"
#include "Game/System/GameSystemFontHolder.hpp"
#include "Game/System/LayoutHolder.hpp"
#include "Game/System/AssetFolder.hpp"
#include "Game/System/NebulaArena.hpp"
#include "Game/System/GameFrame.hpp"
#include "Game/Render/FrameList.hpp"
#include "Game/Render/RenderTexture.hpp"
#include "Game/Ui/Layout.hpp"
#include "Game/Ui/TextBox.hpp"
#include "Game/Ui/Window.hpp"
#include "Game/Ui/Material.hpp"
#include "Game/Ui/Font.hpp"
#include "Game/Ui/DrawInfo.hpp"
#include "Game/Util/LayoutUtil.hpp"
#include "Game/Util/DrawUtil.hpp"
#include <nebula_module.h>
#include "synthetic_text_window.hpp"
#include "synthetic_tpl.hpp"
#include <cstdio>
#include <cstring>
#include <cmath>
#if defined(__XSDK__)
#include <xsdk/log.h>
#endif
#if defined(GALAXY_UI_GPU_CAPTURE)
extern bool galaxy_ui_gpu_sink(bool,const NebulaFrameList&,const NebulaPipelineDesc&,const NebulaLayoutInput&,const NebulaFrameTexture (&)[2],const NebulaTextureImage&);
#endif
namespace tw=galaxy::x360::text_window_fixture;
extern "C" int __real_GalaxyGameSystemFontsCheckpoint(int,const void*,u32);
namespace {
int fail(unsigned step){std::printf("GALAXY_NATIVE_TEXT_WINDOW_HOST FAIL step=%u\n",step);return 77;}
template<size_t N> bool same(const void* ptr,const uint8_t (&le)[N],const uint8_t (&be)[N]){
 const uint16_t endian=1;bool big=*reinterpret_cast<const uint8_t*>(&endian)==0;return ptr&&!std::memcmp(ptr,big?be:le,N);}
template<size_t N> bool raw_info(LayoutHolder* holder,const char* name,const uint8_t (&le)[N],const void*& raw){
 if(!holder||!holder->mArchive)return false;
 auto* entry=holder->mLayoutRes.findFileInfo(name);raw=holder->GetResource('blyt',name,nullptr);
 return entry&&entry->mData==raw&&entry->mResource==raw&&entry->mSize==N&&holder->mArchive->getResSize(raw)==N&&!std::memcmp(raw,le,N);}
struct Capture {
 static Capture* active;
 const void* expected[3]{};unsigned expected_count=0,registered=0,freed=0,frames=0,pipes=0,tables=0,mask=0;
 NebulaPipelineDesc pipe[16]{};NebulaFrameTexture table[16]{};const void* image[3]{};
#if defined(GALAXY_UI_GPU_CAPTURE)
 NebulaTextureImage gpu_image{};NebulaLayoutInput gpu_layout{};
#endif
 bool ok=true;bool glyph=false;
 static uint32_t texture(void*,const NebulaTextureImage* x){auto& a=*active;if(!x||!x->bytes||x->levels!=1||x->format!=NEBULA_TEXTURE_IMAGE||a.registered>=3){a.ok=false;return 0;}
  bool match=false;for(unsigned i=0;i<a.expected_count;++i)match=match||x->bytes==a.expected[i];
  for(unsigned i=0;i<a.registered;++i)if(x->bytes==a.image[i])match=false;
  if(!match){a.ok=false;return 0;}
  auto* h=static_cast<const NebulaTexture*>(x->bytes);
  if(std::memcmp(h->magic,"NbTextur",8)||h->version!=3||h->size!=x->size||h->layout!=NEBULA_TEXTURE_RGBA8||h->levels!=1){a.ok=false;return 0;}
  if(a.glyph){
   if(x->width!=16||x->height!=8||x->size!=576||h->image_id!=0x1020304050607081ull||h->name_hash!=0x8877665544332212ull){a.ok=false;return 0;}
   auto* bytes=static_cast<const uint8_t*>(x->bytes)+64;
   for(unsigned y=0;y<8;++y)for(unsigned i=0;i<16;++i){uint8_t expected[4]{};if(y>=2&&y<6&&i>=2&&i<6){expected[0]=255;expected[3]=255;}else if(y>=2&&y<6&&i>=8&&i<12){expected[1]=expected[2]=255;expected[3]=128;}
    if(std::memcmp(bytes+4*(16*y+i),expected,4)){a.ok=false;return 0;}}
  }else if(x->width!=3||x->height!=2||x->size!=88||h->image_id!=0x1122334455667788ull||h->name_hash!=0x8877665544332211ull||std::memcmp(static_cast<const uint8_t*>(x->bytes)+64,synthetic_tpl+224,24)){a.ok=false;return 0;}
  a.image[a.registered]=x->bytes;
#if defined(GALAXY_UI_GPU_CAPTURE)
  a.gpu_image=*x;
#endif
  std::printf("UI_TEXTURE %u %u %u %u\n",a.registered+1,x->width,x->height,x->size);return ++a.registered;}
 static void free(void*,uint32_t id){auto& a=*active;if(!id||id>a.registered||(a.mask&(1u<<(id-1))))a.ok=false;else{a.mask|=1u<<(id-1);++a.freed;}}
 static uint32_t pipeline(void*,const NebulaPipelineDesc* d,const NebulaLayoutInput* l){auto& a=*active;if(!d||d->input_count>16||(d->input_count&&!l)||a.pipes==16){a.ok=false;return 0;}if(d->state!=0x00020151||d->vertex!=(a.glyph?0x8000000000000056ull:0x6a6515b720571d3dull)||d->pixel!=(a.glyph?0x8000000000000036ull:0x7230324e0d89e0a6ull)||d->position_stride!=(a.glyph?48u:28u)||d->input_count!=(a.glyph?0u:1u)){a.ok=false;return 0;}
  if(!a.glyph&&(l[0].semantic!=NEBULA_INPUT_COORD0||l[0].stream||l[0].format!=1||l[0].offset!=20||l[0].stride!=28)){a.ok=false;return 0;}
  a.pipe[a.pipes]=*d;
#if defined(GALAXY_UI_GPU_CAPTURE)
  if(d->input_count==1)a.gpu_layout=l[0];
#endif
  std::printf("UI_PIPE %u %016llx %016llx %08x stride=%u inputs=%u\n",a.pipes+1,(unsigned long long)d->vertex,(unsigned long long)d->pixel,d->state,d->position_stride,d->input_count);return ++a.pipes;}
 static uint32_t tex_table(void*,const NebulaFrameTexture* t,uint32_t n){auto& a=*active;if(!t||n!=1||!t->texture||t->texture>a.registered||a.tables==16){a.ok=false;return 0;}a.table[a.tables]=*t;return ++a.tables;}
 static void frame(void*,NebulaFrameList* list){auto& a=*active;if(!list){a.ok=false;return;}if(list->released||++a.frames!=1||!list->items||!list->passes||!list->item_count||list->item_count>8){a.ok=false;list->released=1;return;}
  const uint8_t kinds[]={NEBULA_PASS_CLEAR,NEBULA_PASS_DRAW,NEBULA_PASS_SHOW};
  if(list->pass_count!=3||list->item_count!=(a.glyph?1u:5u)||list->ring_vertex_bytes!=(a.glyph?0u:560u)||list->ring_index_count!=(a.glyph?0u:30u)||list->instance_row_count!=(a.glyph?6u:0u)){a.ok=false;list->released=1;return;}
  for(unsigned j=0;j<3;++j){const auto& p=list->passes[j];if(p.kind!=kinds[j]||p.target||p.layer!=NEBULA_LAYER_SCREEN||p.first_item||p.item_count!=(j==1?list->item_count:0u)||p.clear_channels!=(j==0?(NEBULA_CLEAR_COLOR|NEBULA_CLEAR_DEPTH):0u)||p.clear_rgba||p.load||p.channels)a.ok=false;}
  std::printf("UI_FRAME glyph=%u passes=%u items=%u vertices=%llu indices=%u instance_rows=%u\n",a.glyph,list->pass_count,list->item_count,(unsigned long long)list->ring_vertex_bytes,list->ring_index_count,list->instance_row_count);
  for(unsigned i=0;i<list->pass_count;++i)std::printf("UI_PASS %u kind=%u first=%u count=%u target=%u\n",i,list->passes[i].kind,list->passes[i].first_item,list->passes[i].item_count,list->passes[i].target);
  for(unsigned i=0;i<list->item_count;++i){
   const auto& it=list->items[i];if(!it.pipeline||it.pipeline>a.pipes||!it.textures||it.textures>a.tables||it.matrix||it.constants>=list->constants_count||it.block>=list->block_count||it.view>=list->view_count){a.ok=false;continue;}
   std::printf("UI_ITEM %u pipe=%u tex=%u flags=%u mesh=%u ring=%u:%u first=%u count=%u\n",i,it.pipeline,it.textures,it.flags,it.mesh,it.ring_at,it.ring_count,it.first,it.count);
   if(a.glyph){if(it.flags!=NEBULA_ITEM_INSTANCES||it.mesh!=3||it.count!=6||!list->instance_rows||it.ring_at>list->instance_row_count||it.ring_count>(list->instance_row_count-it.ring_at)/3){a.ok=false;continue;}
    for(unsigned j=0;j<it.ring_count;++j){NebulaGlyphInstance g{};memcpy(&g,list->instance_rows+it.ring_at+j*3,sizeof g);std::printf("UI_GLYPH %.4f,%.4f,%.4f,%.4f UV %.4f,%.4f,%.4f,%.4f\n",g.left,g.top,g.right,g.bottom,g.s0,g.t0,g.s1,g.t1);std::printf(" UI_COL %08x %08x %08x %08x\n",g.colors[0],g.colors[1],g.colors[2],g.colors[3]);
     constexpr float exp[2][8]={{-4.5f,-13.f/3,5.f/6,11.f/3,.5f,.125f,.75f,.875f},{-3.5f,-13.f/3,19.f/6,11.f/3,.0625f,.125f,.375f,.875f}};
     float got[]={g.left,g.top,g.right,g.bottom,g.s0,g.t0,g.s1,g.t1};if(it.ring_at!=0||it.ring_count!=2||j>=2)a.ok=false;else for(unsigned k=0;k<8;++k)if(!std::isfinite(got[k])||std::fabs(got[k]-exp[j][k])>0.00001f)a.ok=false;
     if(g.colors[0]!=0xff4040ff||g.colors[1]!=0xff4040ff||g.colors[2]!=0x4080ffff||g.colors[3]!=0x4080ffff)a.ok=false;}
   }else if(!(it.flags&NEBULA_ITEM_RING)||!list->ring_vertices||!list->ring_indices||it.ring_at>list->ring_vertex_bytes||it.ring_count*28>list->ring_vertex_bytes-it.ring_at){a.ok=false;}
   else{
    // Independent source geometry: 96x64 centered, 3x2 frame, inflation 1/2/3/4.
    constexpr float box[5][4]={{-46,-33,47,34},{-48,-32,45,-30},{45,-32,48,30},{-45,30,48,32},{-48,-30,-45,32}};
    constexpr float uvexp[5][8]={{0,0,1,0,1,1,0,1},{0,0,31,0,31,1,0,1},{1,0,0,0,0,31,1,31},{31,1,0,1,0,0,31,0},{0,31,1,31,1,0,0,0}};
    constexpr uint32_t indices[]={0,1,2,0,2,3};
    if(it.flags!=(NEBULA_ITEM_RING|NEBULA_ITEM_INDEXED)||it.mesh!=28||it.ring_at!=112*i||it.ring_count!=4||it.first!=6*i||it.count!=6||it.textures!=(i?2u:1u)||it.first+6>list->ring_index_count){a.ok=false;continue;}
    for(unsigned j=0;j<6;++j)if(list->ring_indices[it.first+j]!=indices[j])a.ok=false;
    for(unsigned j=0;j<it.ring_count;++j){auto* v=static_cast<const uint8_t*>(list->ring_vertices)+it.ring_at+j*28;float pos[3],uv[2];uint32_t m;memcpy(pos,v,12);memcpy(&m,v+16,4);memcpy(uv,v+20,8);std::printf(" UI_VERT %.4f %.4f %.4f matrix=%u uv %.4f %.4f\n",pos[0],pos[1],pos[2],m,uv[0],uv[1]);if(m||pos[0]!=box[i][j==1||j==2?2:0]||pos[1]!=box[i][j>=2?3:1]||pos[2]||uv[0]!=uvexp[i][2*j]||uv[1]!=uvexp[i][2*j+1])a.ok=false;}}
   const auto& c=list->constants[it.constants];
   constexpr float gt[3][4]={{0,0,0,0},{1,1,1,1},{0,0,0,0}},wt[4][4]={{1,0,0,0},{0,1,0,0},{0,0,0,0},{1,1,1,1}};
   if(!c.rows||c.vertex_rows!=(a.glyph?0u:2u)||c.pixel_rows!=(a.glyph?3u:2u))a.ok=false;
   else for(unsigned r=0;r<c.vertex_rows+c.pixel_rows;++r)for(unsigned j=0;j<4;++j)if(c.rows[r][j]!=(a.glyph?gt[r][j]:wt[r][j]))a.ok=false;
   std::printf(" UI_CONST rows=%u/%u\n",c.vertex_rows,c.pixel_rows);
   for(unsigned j=0;c.rows&&j<c.vertex_rows+c.pixel_rows;++j)std::printf("  UI_ROW %.4f %.4f %.4f %.4f\n",c.rows[j][0],c.rows[j][1],c.rows[j][2],c.rows[j][3]);
   const auto& b=list->blocks[it.block];const float eye[3][4]={{1,0,0,a.glyph?-64.f:32.f},{0,1,0,a.glyph?24.f:-16.f},{0,0,1,0}};
   if(!b.joints||b.joint_count!=1||b.flags!=NEBULA_BLOCK_EYE_SPACE)a.ok=false;
   else for(unsigned r=0;r<3;++r)for(unsigned j=0;j<4;++j)if(b.joints[r][j]!=eye[r][j])a.ok=false;
   if(b.joints)std::printf(" UI_EYE %.4f %.4f\n",b.joints[0][3],b.joints[1][3]);
  }
#if defined(GALAXY_UI_GPU_CAPTURE)
  if(a.ok&&a.registered==1&&a.pipes==1&&a.tables==(a.glyph?1u:2u)){
   const NebulaFrameTexture tables[]{a.table[0],a.table[1]};
   a.ok=galaxy_ui_gpu_sink(a.glyph,*list,a.pipe[0],a.gpu_layout,tables,a.gpu_image);
  }else a.ok=false;
#endif
  list->released=1;
 }
 bool draw(Ui::Layout& layout,bool is_glyph){
  auto* s=const_cast<NebulaHostServices*>(nebula_host());if(!s||active)return false;
  auto tr=s->texture_register;auto tf=s->texture_free;auto pr=s->pipeline_register;auto tt=s->texture_table;auto sf=s->submit_frame;
  active=this;glyph=is_glyph;s->texture_register=texture;s->texture_free=free;s->pipeline_register=pipeline;s->texture_table=tex_table;s->submit_frame=frame;
  GameFrame::begin();MR::setupDrawForLayout();Ui::DrawInfo info;layout.CalculateMtx(info);layout.Draw(info);GameFrame::end();
  for(unsigned i=0;i<registered;++i){auto at=reinterpret_cast<uintptr_t>(image[i]);RenderTexture::forget(at,at+1);}
  s->texture_register=tr;s->texture_free=tf;s->pipeline_register=pr;s->texture_table=tt;s->submit_frame=sf;active=nullptr;
  return ok&&frames==1&&registered==1&&freed==1&&pipes==1&&tables==(glyph?1u:2u);
 }
};Capture* Capture::active=nullptr;
}
extern "C" int __wrap_GalaxyGameSystemFontsCheckpoint(int status,const void* instance,u32 count){
 const int base=__real_GalaxyGameSystemFontsCheckpoint(status,instance,count);if(base)return base;
 auto* game=static_cast<const GameSystem*>(instance);if(!game||!game->mFontHolder)return fail(1);
 auto* font=game->mFontHolder->getMessageFont();if(!font||!font->HasGlyph('A')||!font->HasGlyph('?'))return fail(2);
 auto* th=MR::createAndAddLayoutHolder("SyntheticText");auto* wh=MR::createAndAddLayoutHolder("SyntheticWindow");
 const void *tr=nullptr,*wr=nullptr;if(!raw_info(th,"SyntheticText.brlyt",tw::SyntheticText,tr)||!raw_info(wh,"SyntheticWindow.brlyt",tw::SyntheticWindow,wr))return fail(3);
 auto* to=NebulaArena::findFromRoot(th);auto* wo=NebulaArena::findFromRoot(wh);if(!to||!wo||th->GetFont("MessageFont26.brfnt")!=font)return fail(4);
 {NebulaArena::CurrentScope scope(to);auto* l=new Ui::Layout();if(!l||!l->BuildTextWindowSized(tr,sizeof tw::SyntheticText,th))return fail(5);
  auto* p=Ui::PaneCast<Ui::TextBox>(l->FindPane("Text"));if(!p||l->GetOrder().mNum!=2||p->mTextLen!=2||p->GetStringBufferLength()!=5||!p->mTextBuf||p->mTextBuf[0]!='A'||p->mTextBuf[1]!='?'||p->mTextBuf[2]||p->mpFont!=font||p->mBits.bAllocFont)return fail(6);
  auto* m=p->GetMaterial();if(!m||m->mpFile==tr||!same(m->mpFile,tw::SyntheticText,tw::SyntheticText_be))return fail(7);
  Ui::Glyph a{},q{};font->GetGlyph(&a,'A');font->GetGlyph(&q,'?');Capture cap;cap.expected[0]=a.pTexture;cap.expected[1]=q.pTexture;cap.expected_count=2;
  if(!a.pTexture||!q.pTexture||!cap.draw(*l,true))return fail(8);
  if(memcmp(tr,tw::SyntheticText,sizeof tw::SyntheticText)||!same(m->mpFile,tw::SyntheticText,tw::SyntheticText_be))return fail(9);
  delete l;
 }
 {NebulaArena::CurrentScope scope(wo);auto* entry=wh->mResOther.findFileInfo("Color.tpl");if(!entry||entry->mSize!=sizeof synthetic_tpl||memcmp(entry->mData,synthetic_tpl,sizeof synthetic_tpl))return fail(10);
  auto* l=new Ui::Layout();if(!l||!l->BuildTextWindowSized(wr,sizeof tw::SyntheticWindow,wh))return fail(11);
  auto* p=Ui::PaneCast<Ui::Window>(l->FindPane("Window"));if(!p||l->GetOrder().mNum!=2||p->mFrameNum!=1||!p->mFrames||p->mFrames[0].textureFlip)return fail(12);
  auto* c=p->GetContentMaterial();auto* f=p->GetFrameMaterial(0);if(!c||!f||c==f||c->GetTextureNum()!=1||f->GetTextureNum()!=1||c->mpFile!=f->mpFile||c->mpFile==wr||!same(c->mpFile,tw::SyntheticWindow,tw::SyntheticWindow_be))return fail(13);
  auto* img=c->GetTexture(0).mImage;if(!img||img!=f->GetTexture(0).mImage||NebulaArena::findFromRoot(img)!=wo)return fail(14);
  Capture cap;cap.expected[0]=img;cap.expected_count=1;if(!cap.draw(*l,false))return fail(15);
  if(memcmp(wr,tw::SyntheticWindow,sizeof tw::SyntheticWindow)||memcmp(entry->mData,synthetic_tpl,sizeof synthetic_tpl)||!same(c->mpFile,tw::SyntheticWindow,tw::SyntheticWindow_be))return fail(16);
  delete l;
 }
#if defined(__XSDK__)
 xsdk_log_write("GALAXY_TEXT_WINDOW_DRAW_NATIVE PASS original TextBox glyphs=2 Window quads=5 vertices=20 indices=30 texture_owner=1 raw_exact=3 native_exact=2");
#else
 std::puts("GALAXY_TEXT_WINDOW_DRAW_HOST PASS original TextBox glyphs=2 Window quads=5 vertices=20 indices=30 texture_owner=1 raw_exact=3 native_exact=2");
#endif
 return 0;
}
