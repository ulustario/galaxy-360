/* SPDX-License-Identifier: GPL-3.0-only */
// Actual option-driven Prepare screen. No mutation of actor state or internal frame counters.
#include "Game/Screen/NebulaPrepare.hpp"
#include "Game/Screen/LayoutActor.hpp"
#include "Game/Screen/LayoutManager.hpp"
#include "Game/Screen/LayoutPaneCtrl.hpp"
#include "Game/Screen/LayoutGroupCtrl.hpp"
#include "Game/Animation/LayoutAnmPlayer.hpp"
#include "Game/LiveActor/Spine.hpp"
#include "Game/NameObj/NameObjRegister.hpp"
#include "Game/Util/SingletonHolder.hpp"
#include "Game/System/Arenas.hpp"
#include "Game/System/LayoutHolder.hpp"
#include "Game/System/AssetFolder.hpp"
#include "sysinfo_window_fixture.hpp"
#include "settings_kits_fixture.hpp"
#include "Game/System/NebulaArena.hpp"
#include "Game/System/GameFrame.hpp"
#include "Game/Render/RenderTexture.hpp"
#include "Game/Ui/Layout.hpp"
#include "Game/Ui/TextBox.hpp"
#include "Game/Ui/Window.hpp"
#include "Game/Ui/Material.hpp"
#include "Game/Ui/Font.hpp"
#include <nebula_module.h>
#include <nebula_model.h>
#include "Game/Util/LayoutUtil.hpp"
#include <cstdio>
#include <cstring>
#include <cmath>
#include <initializer_list>
#if defined(__XSDK__)
#include <xsdk/log.h>
#endif
extern "C" int __real_GalaxyGameSystemPrepareCheckpoint(int,const void*,u32);
extern "C" LayoutActor* GalaxyPrepareScreenProbe(u32*,bool*);
extern "C" bool GalaxyClearPrepareScreen(LayoutActor*);
namespace {
namespace sw=galaxy::x360::sysinfo_window_fixture;namespace sk=galaxy::x360::settings_kits_fixture;
float progress_after(){float shown=0;for(unsigned i=0;i<18;++i)shown+=(.5f-shown)*.12f;return shown;}
bool near(float a,float b,float tolerance=.001f){return std::isfinite(a)&&std::fabs(a-b)<=tolerance;}
struct Rect{float x0,y0,x1,y1;};
// Computed only from documented stock layout units and invented source TPL 3x2 frame.
void expected_quad(unsigned group,unsigned q,float (&xy)[4],float (&uv)[8]){
 const float shown=progress_after();const float height=26+21*.52f+22+8+12+15.5f*.52f+26;
 const float width=group<2?360.f:group==2?288.f*6:288.f*shown*6;
 const float h=group<2?height:48.f;const float l=-width/2,t=-h/2,r=-l,b=-t;
 const float il=group<2?1.f:0.f,ir=group<2?2.f:0.f,it=group<2?3.f:0.f,ib=group<2?4.f:0.f;
 const Rect box[]={{l+3-il,t+2-it,r-3+ir,b-2+ib},{l,t,r-3,t+2},{r-3,t,r,b-2},{l+3,b-2,r,b},{l,t+2,l+3,b}};
 const float u=(width-3)/3,v=(h-2)/2;
 const float tex[][8]={{0,0,1,0,1,1,0,1},{0,0,u,0,u,1,0,1},{1,0,0,0,0,v,1,v},{u,1,0,1,0,0,u,0},{0,v,1,v,1,0,0,0}};
 xy[0]=box[q].x0;xy[1]=box[q].y0;xy[2]=box[q].x1;xy[3]=box[q].y1;std::memcpy(uv,tex[q],sizeof tex[q]);
}
struct Probe {
 static Probe* active;NebulaHostServices* host;
 decltype(NebulaHostServices::option) old_option;decltype(NebulaHostServices::sharp_2d) old_sharp;
 decltype(NebulaHostServices::texture_register) old_tex;decltype(NebulaHostServices::texture_free) old_free;
 decltype(NebulaHostServices::pipeline_register) old_pipe;decltype(NebulaHostServices::texture_table) old_table;decltype(NebulaHostServices::submit_frame) old_frame;
 uint32_t phase=0,progress=0,kind=2,sharp_on=0,sharp_off=0,frames=0,tex_n=0,free_n=0,pipe_n=0,table_n=0;
 const void* expected[3]{};const void* images[16]{};uint16_t freed=0;NebulaPipelineDesc pipes[32]{};NebulaFrameTexture tables[32]{};bool ok=true;
 explicit Probe(NebulaHostServices* h):host(h),old_option(h->option),old_sharp(h->sharp_2d),old_tex(h->texture_register),old_free(h->texture_free),old_pipe(h->pipeline_register),old_table(h->texture_table),old_frame(h->submit_frame){active=this;h->option=option;h->sharp_2d=sharp;h->texture_register=texture;h->texture_free=free_texture;h->pipeline_register=pipeline;h->texture_table=table;h->submit_frame=frame;}
 void finish_textures(){for(unsigned i=0;i<tex_n;++i)if(!(freed&(1u<<i))){auto at=reinterpret_cast<uintptr_t>(images[i]);RenderTexture::forget(at,at+1);}}
 ~Probe(){finish_textures();host->option=old_option;host->sharp_2d=old_sharp;host->texture_register=old_tex;host->texture_free=old_free;host->pipeline_register=old_pipe;host->texture_table=old_table;host->submit_frame=old_frame;active=nullptr;}
 static uint32_t option(void* u,uint32_t what){auto& a=*active;if(what==NEBULA_OPTION_PREPARATION)return a.phase;if(what==NEBULA_OPTION_PREPARE_PROGRESS)return a.progress;if(what==NEBULA_OPTION_PREPARE_KIND)return a.kind;return a.old_option(u,what);}
 static void sharp(void* u,uint32_t on){auto& a=*active;if(on==1)++a.sharp_on;else if(!on)++a.sharp_off;else a.ok=false;if(a.old_sharp)a.old_sharp(u,on);}
 static uint32_t texture(void*,const NebulaTextureImage* im){auto& a=*active;if(!im||!im->bytes||a.tex_n>=16){a.ok=false;return 0;}for(unsigned i=0;i<a.tex_n;++i)if(a.images[i]==im->bytes){a.ok=false;return 0;}
  if(a.tex_n>=3||im->bytes!=a.expected[a.tex_n]||im->format!=NEBULA_TEXTURE_IMAGE||im->levels!=1){a.ok=false;return 0;}
  a.images[a.tex_n]=im->bytes;auto* h=static_cast<const NebulaTexture*>(im->bytes);
  if(std::memcmp(h->magic,"NbTextur",8)||h->version!=3||h->size!=im->size||h->levels!=1||h->layout!=NEBULA_TEXTURE_RGBA8){a.ok=false;return 0;}
  const auto* px=static_cast<const uint8_t*>(im->bytes)+64;
  if(a.tex_n==1){if(im->width!=16||im->height!=8||im->size!=576||h->image_id!=0x1020304050607081ull||h->name_hash!=0x8877665544332212ull){a.ok=false;return 0;}for(unsigned y=0;y<8;++y)for(unsigned x=0;x<16;++x){uint8_t c[4]{};if(y>=2&&y<6&&x>=2&&x<6){c[0]=255;c[3]=255;}else if(y>=2&&y<6&&x>=8&&x<12){c[1]=c[2]=255;c[3]=128;}if(std::memcmp(px+4*(16*y+x),c,4)){a.ok=false;return 0;}}}
  else if(im->width!=3||im->height!=2||im->size!=88||h->image_id!=0x1122334455667788ull||h->name_hash!=0x8877665544332211ull||std::memcmp(px,sw::ColorTpl+224,24)){a.ok=false;return 0;}
  std::printf("PREP_TEXTURE %u %u %u %u id=%016llx layout=%u\n",a.tex_n+1,im->width,im->height,im->size,(unsigned long long)h->image_id,h->layout);return ++a.tex_n;}
 static void free_texture(void*,uint32_t id){auto& a=*active;if(!id||id>a.tex_n||(a.freed&(1u<<(id-1))))a.ok=false;else{a.freed|=1u<<(id-1);++a.free_n;}}
 static uint32_t pipeline(void*,const NebulaPipelineDesc* d,const NebulaLayoutInput* l){auto& a=*active;if(!d||a.pipe_n>=32||(d->input_count&&!l)){a.ok=false;return 0;}const bool glyph=a.pipe_n==1;if(a.pipe_n>1||d->vertex!=(glyph?0x8000000000000056ull:0x6a6515b720571d3dull)||d->pixel!=(glyph?0x8000000000000036ull:0x7230324e0d89e0a6ull)||d->state!=0x00020151||d->position_stride!=(glyph?48u:28u)||d->input_count!=(glyph?0u:1u)){a.ok=false;return 0;}
  if(!glyph&&(l[0].semantic!=NEBULA_INPUT_COORD0||l[0].stream||l[0].format!=1||l[0].offset!=20||l[0].stride!=28)){a.ok=false;return 0;}a.pipes[a.pipe_n]=*d;std::printf("PREP_PIPE %u %016llx %016llx state=%08x stride=%u input=%u\n",a.pipe_n+1,(unsigned long long)d->vertex,(unsigned long long)d->pixel,d->state,d->position_stride,d->input_count);return ++a.pipe_n;}
 static uint32_t table(void*,const NebulaFrameTexture* t,uint32_t n){auto& a=*active;if(!t||n!=1||!t->texture||t->texture>a.tex_n||a.table_n>=32){a.ok=false;return 0;}constexpr uint32_t ids[]={1,1,1,1,2,3,3,3,3,2};if(a.table_n>=10||t->texture!=ids[a.table_n]||t->wrap_s||t->wrap_t||t->min_linear!=1||t->mag_linear!=1||t->mip_filter||t->anisotropy||t->min_lod||t->max_lod||t->lod_bias){a.ok=false;return 0;}a.tables[a.table_n]=*t;std::printf("PREP_TABLE %u tex=%u wrap=%u,%u lin=%u,%u\n",a.table_n+1,t->texture,t->wrap_s,t->wrap_t,t->min_linear,t->mag_linear);return ++a.table_n;}
 static void frame(void*,NebulaFrameList* list){auto& a=*active;if(!list){a.ok=false;return;}++a.frames;
  const bool closed=a.frames==2;if(list->released||a.frames>2||!list->passes||(!closed&&!list->items)||list->pass_count!=(closed?2u:3u)||list->item_count!=(closed?0u:22u)||list->ring_vertex_bytes!=(closed?0u:2240u)||list->ring_index_count!=(closed?0u:120u)||list->instance_row_count!=(closed?0u:63u)){a.ok=false;list->released=1;return;}
  std::printf("PREP_FRAME %u passes=%u items=%u vertices=%llu indices=%u instance_rows=%u\n",a.frames,list->pass_count,list->item_count,(unsigned long long)list->ring_vertex_bytes,list->ring_index_count,list->instance_row_count);
  for(unsigned i=0;i<list->pass_count;++i){auto& p=list->passes[i];const unsigned kind=i==0?NEBULA_PASS_CLEAR:i==list->pass_count-1?NEBULA_PASS_SHOW:NEBULA_PASS_DRAW;
   if(p.kind!=kind||p.target||p.layer!=NEBULA_LAYER_SCREEN||p.first_item||p.item_count!=(kind==NEBULA_PASS_DRAW?22u:0u)||p.clear_channels!=(kind==NEBULA_PASS_CLEAR?(NEBULA_CLEAR_COLOR|NEBULA_CLEAR_DEPTH):0u)||p.clear_rgba||p.load||p.channels)a.ok=false;
   std::printf(" PREP_PASS %u kind=%u first=%u count=%u clear=%u\n",i,p.kind,p.first_item,p.item_count,p.clear_channels);}
  unsigned quad=0;for(unsigned i=0;i<list->item_count;++i){auto& it=list->items[i];bool glyph=i==10||i==21;unsigned group=quad/5,q=quad%5;
   const unsigned expectedTable=glyph?(i==10?5u:10u):group<2?group*2+1+(q?1:0):6+(group-2)*2+(q?1:0);
   std::printf(" PREP_ITEM %u pipe=%u tex=%u flag=%u mesh=%u ring=%u:%u first=%u count=%u\n",i,it.pipeline,it.textures,it.flags,it.mesh,it.ring_at,it.ring_count,it.first,it.count);
   if(it.pipeline!=(glyph?2u:1u)||it.textures!=expectedTable||it.pipeline>a.pipe_n||it.textures>a.table_n||it.block>=list->block_count||it.constants>=list->constants_count||it.view>=list->view_count||it.matrix||it.light_set!=NEBULA_NONE32){a.ok=false;continue;}
   auto& b=list->blocks[it.block];auto& r=list->constants[it.constants];auto& v=list->views[it.view];
   const float shown=progress_after(),x=glyph?0:group==0?4.5f:group==3?.75f*(-144+288*shown/2):0;
   const float y=glyph?(i==10?23.98f:-27.235f):group==0?-6.f:group==1?0.f:-6.43f;
   const float sx=glyph||group<2?.75f:.125f,sy=glyph||group<2?-1.f:-1.f/6;
   const float eye[3][4]={{sx,0,0,x},{0,sy,0,y},{0,0,1,0}};
   if(!b.joints||b.joint_count!=1||b.flags!=NEBULA_BLOCK_EYE_SPACE||b.model||b.camera!=NEBULA_NONE32||b.calc_mode!=1||b.normals_from!=NEBULA_NONE32||!b.scale_flags||!(b.scale_flags[0]&1))a.ok=false;
   else for(unsigned k=0;k<3;++k)for(unsigned j=0;j<4;++j)if(!near(b.joints[k][j],eye[k][j]))a.ok=false;
   constexpr float unit=NEBULA_FRAME_UNITS;const float vp[]={0.f,0.f,unit,unit,0.f,1.f},sc[]={0.f,0.f,unit,unit};
   if(v.orthographic!=1||std::memcmp(v.viewport,vp,sizeof vp)||std::memcmp(v.scissor,sc,sizeof sc)||!near(v.terms[0],2.f/608,.000001f)||!near(v.terms[2],2.f/456,.000001f))a.ok=false;
   if(!r.rows||r.vertex_rows!=(glyph?0u:2u)||r.pixel_rows!=(glyph?3u:2u)||r.slot!=NEBULA_NONE32)a.ok=false;
   else{std::printf("  PREP_ROWS %u/%u\n",r.vertex_rows,r.pixel_rows);const float gRows[3][4]={{0,0,0,0},{1,1,1,1},{0,0,0,0}};
    const float color[3]={group==2?203.f/255:group==3?111.f/255:0.f,group==2?214.f/255:group==3?166.f/255:0.f,group==2?235.f/255:group==3?234.f/255:0.f};
    const float wRows[4][4]={{1,0,0,0},{0,1,0,0},{color[0],color[1],color[2],0},{group<2?1.f:color[0],group<2?1.f:color[1],group<2?1.f:color[2],1}};
    for(unsigned j=0;j<r.vertex_rows+r.pixel_rows;++j){for(unsigned k=0;k<4;++k)if(!near(r.rows[j][k],glyph?gRows[j][k]:wRows[j][k],.000001f))a.ok=false;std::printf("  PREP_ROW %.4f,%.4f,%.4f,%.4f\n",r.rows[j][0],r.rows[j][1],r.rows[j][2],r.rows[j][3]);}}
   if(b.joints)std::printf("  PREP_EYE %.4f,%.4f,%.4f scale %.4f,%.4f,%.4f\n",b.joints[0][3],b.joints[1][3],b.joints[2][3],b.joints[0][0],b.joints[1][1],b.joints[2][2]);
   if(glyph){if(it.flags!=NEBULA_ITEM_INSTANCES||it.mesh!=3||it.ring_at!=(i==10?0u:54u)||it.ring_count!=(i==10?18u:3u)||it.first||it.count!=6||!list->instance_rows){a.ok=false;continue;}
    for(unsigned j=0;j<it.ring_count;++j){NebulaGlyphInstance g{};std::memcpy(&g,list->instance_rows+it.ring_at+3*j,sizeof g);const float size=i==10?21.f:15.5f,xscale=size*(24.3f/33)/6,spacing=size*.045f,width=it.ring_count*6*xscale+(it.ring_count-1)*spacing;const float left=-width/2-xscale+j*(6*xscale+spacing),top=-(7*size/6+size*.12f)/2+size/6;if(!near(g.left,left)||!near(g.right,left+5*xscale)||!near(g.top,top)||!near(g.bottom,top+size)||!std::isfinite(g.left)||!std::isfinite(g.top)||!std::isfinite(g.right)||!std::isfinite(g.bottom)||g.left>g.right||g.top>g.bottom||!near(g.s0,.0625f)||!near(g.t0,.125f)||!near(g.s1,.375f)||!near(g.t1,.875f))a.ok=false;for(auto color:g.colors)if(color!=0x4a5274ff)a.ok=false;std::printf("  PREP_GLYPH %.4f,%.4f,%.4f,%.4f uv=%.4f,%.4f,%.4f,%.4f color=%08x\n",g.left,g.top,g.right,g.bottom,g.s0,g.t0,g.s1,g.t1,g.colors[0]);}
   }else{if(it.flags!=(NEBULA_ITEM_RING|NEBULA_ITEM_INDEXED)||it.mesh!=28||it.ring_at!=quad*112||it.ring_count!=4||it.first!=quad*6||it.count!=6||!list->ring_vertices||!list->ring_indices){a.ok=false;continue;}
    float xy[4],uv[8];expected_quad(group,q,xy,uv);constexpr uint32_t idx[]={0,1,2,0,2,3};for(unsigned j=0;j<6;++j)if(list->ring_indices[it.first+j]!=idx[j])a.ok=false;
    for(unsigned j=0;j<4;++j){auto ptr=static_cast<const uint8_t*>(list->ring_vertices)+it.ring_at+j*28;float pos[3],tex[2];uint32_t m;std::memcpy(pos,ptr,12);std::memcpy(&m,ptr+16,4);std::memcpy(tex,ptr+20,8);if(m||!near(pos[0],xy[j==1||j==2?2:0])||!near(pos[1],xy[j>=2?3:1])||!near(pos[2],0)||!near(tex[0],uv[2*j])||!near(tex[1],uv[2*j+1]))a.ok=false;std::printf("  PREP_VERT %.4f,%.4f,%.4f uv=%.4f,%.4f matrix=%u\n",pos[0],pos[1],pos[2],tex[0],tex[1],m);}
    ++quad;
   }
  }if(quad!=(closed?0u:20u))a.ok=false;list->released=1;}

 void draw(){GameFrame::begin();NebulaPrepare::draw();GameFrame::end();}
};Probe* Probe::active=nullptr;
template<class T> void destroy_owned(T* p){if(!p)return;p->~T();NebulaArena::free(p,nullptr);}
void dispose(LayoutActor* actor){
 auto* lm=actor->mLayoutManager;
 if(lm){for(u32 j=0;j<lm->mPaneStateNum;++j){auto& st=lm->mPaneStates[j];if(st.mPaneCtrl){for(int k=0;k<st.mPaneCtrl->mAnmPlayerArray.size();++k)destroy_owned(st.mPaneCtrl->mAnmPlayerArray[k]);destroy_owned(st.mPaneCtrl);}for(auto* link=st.mGroupCtrlLink;link;){auto* next=link->mNext;destroy_owned(link);link=next;}NebulaArena::free(st.mMtxRef,nullptr);}
  for(u32 j=0;j<lm->mGroupCtrlCount;++j)if(auto* g=lm->mGroupCtrlList[j]){for(int k=0;k<g->mAnmPlayerArray.size();++k)destroy_owned(g->mAnmPlayerArray[k]);destroy_owned(g);}
  NebulaArena::free(lm->mPaneStates,nullptr);NebulaArena::free(lm->mGroupCtrlList,nullptr);NebulaArena::free(lm->mAnimTransList,nullptr);NebulaArena::free(lm->mLayoutName,nullptr);destroy_owned(lm->mLayout);destroy_owned(lm);actor->mLayoutManager=nullptr;
 }
 destroy_owned(actor->mSpine);actor->mSpine=nullptr;destroy_owned(actor);
}
void print_pane(Ui::Layout& l,const char* name){auto* p=l.FindPane(name);if(!p){std::printf("PREP_PANE missing %s\n",name);return;}std::printf("PREP_PANE %s pos=%.4f,%.4f size=%.4f,%.4f scale=%.4f,%.4f alpha=%u global=%u visible=%u\n",name,p->mTranslate.x,p->mTranslate.y,p->mSize.width,p->mSize.height,p->mScale.x,p->mScale.y,p->mAlpha,p->mGlbAlpha,p->IsVisible());if(auto* t=Ui::PaneCast<Ui::TextBox>(p)){std::printf(" PREP_TEXT %s len=%u: ",name,t->mTextLen);for(unsigned i=0;i<t->mTextLen;++i)std::printf("%04x,",unsigned(t->mTextBuf[i]));std::printf("\n");}}
}
extern "C" int __wrap_GalaxyGameSystemPrepareCheckpoint(int status,const void* instance,u32 count){
 int base=__real_GalaxyGameSystemPrepareCheckpoint(status,instance,count);if(base)return base;
 auto* h=const_cast<NebulaHostServices*>(nebula_host());auto* reg=SingletonHolder<NameObjRegister>::get();if(!h||!reg||!reg->mHolder||reg->mHolder->find("NebulaPrepare"))return 90;
 NebulaArena::CurrentScope owner(Arenas::permanent());Probe p(h);NebulaPrepare::init();u32 count2=0;bool valid=false;auto* actor=GalaxyPrepareScreenProbe(&count2,&valid);if(!actor||!valid||count2!=21||reg->mHolder->find("NebulaPrepare")!=actor)return 91;
 p.phase=2;p.progress=5000;for(unsigned i=0;i<29;++i)NebulaPrepare::update();if(!actor->mFlag.mIsDead||p.sharp_on)return 92;
 NebulaPrepare::update();if(actor->mFlag.mIsDead||p.sharp_on!=1)return 93;
 for(unsigned i=0;i<17;++i)NebulaPrepare::update();
 auto* l=actor->getLayoutManager()->mLayout;
 for(auto name:{"RpRoot","RpWindow","RpShadow","RpPanel","RpTrack","RpFill","RpTitle","RpPercent"})print_pane(*l,name);
 const auto* root=l->FindPane("RpRoot");const auto* window=l->FindPane("RpWindow");auto* shadow=Ui::PaneCast<Ui::Window>(l->FindPane("RpShadow"));auto* panel=Ui::PaneCast<Ui::Window>(l->FindPane("RpPanel"));auto* track=Ui::PaneCast<Ui::Window>(l->FindPane("RpTrack"));auto* fill=Ui::PaneCast<Ui::Window>(l->FindPane("RpFill"));auto* title=Ui::PaneCast<Ui::TextBox>(l->FindPane("RpTitle"));auto* percent=Ui::PaneCast<Ui::TextBox>(l->FindPane("RpPercent"));
 if(!root||!window||!shadow||!panel||!track||!fill||!title||!percent||root->mAlpha!=255||!near(root->mScale.x,.75f)||!near(window->mScale.x,1)||title->mTextLen!=18||percent->mTextLen!=3||std::memcmp(title->mTextBuf,u"Preparing graphics",36)||std::memcmp(percent->mTextBuf,u"44%",6)||title->mpFont!=percent->mpFont)return 96;
 auto image=[](Ui::Window* w){auto* a=w->GetContentMaterial();auto* b=w->GetFrameMaterial(0);return a&&b&&a!=b&&a->GetTextureNum()==1&&b->GetTextureNum()==1&&a->GetTexture(0).mImage==b->GetTexture(0).mImage?a->GetTexture(0).mImage:nullptr;};
 auto* sysImg=image(shadow);auto* miniImg=image(track);Ui::Glyph glyph{};title->mpFont->GetGlyph(&glyph,'?');
 auto* sysH=actor->mLayoutManager->mLayoutHolder;auto* miniH=MR::createAndAddLayoutHolder("SysInfoWindowMini");
 if(!sysImg||!miniImg||!glyph.pTexture||sysImg==miniImg||image(panel)!=sysImg||image(fill)!=miniImg||!sysH||!miniH||NebulaArena::findFromRoot(sysImg)!=NebulaArena::findFromRoot(sysH)||NebulaArena::findFromRoot(miniImg)!=NebulaArena::findFromRoot(miniH)||shadow->GetContentMaterial()->mpFile==track->GetContentMaterial()->mpFile||NebulaArena::findFromRoot(const_cast<void*>(glyph.pTexture))!=NebulaArena::findFromRoot(const_cast<Ui::Font*>(title->mpFont)))return 96;
 const void* rawSys=sysH->mArchive->getResource("SysInfoWindow.brlyt");const void* rawMini=miniH->mArchive->getResource("SysInfoWindowMini.brlyt");if(!rawSys||!rawMini||std::memcmp(rawSys,sw::SysInfoWindow,sizeof sw::SysInfoWindow)||std::memcmp(rawMini,sk::SysInfoWindowMini,sizeof sk::SysInfoWindowMini))return 96;
 const uint16_t endian=1;bool big=*reinterpret_cast<const uint8_t*>(&endian)==0;
 const auto* sysNative=shadow->GetContentMaterial()->mpFile;const auto* miniNative=track->GetContentMaterial()->mpFile;
 if(NebulaArena::findFromRoot(const_cast<void*>(static_cast<const void*>(sysNative)))!=Arenas::permanent()||NebulaArena::findFromRoot(const_cast<void*>(static_cast<const void*>(miniNative)))!=Arenas::permanent()||std::memcmp(sysNative,big?sw::SysInfoWindow_be:sw::SysInfoWindow,sizeof sw::SysInfoWindow)||std::memcmp(miniNative,big?sk::SysInfoWindowMini_be:sk::SysInfoWindowMini,sizeof sk::SysInfoWindowMini)||panel->GetContentMaterial()->mpFile!=sysNative||fill->GetContentMaterial()->mpFile!=miniNative)return 96;
 p.expected[0]=sysImg;p.expected[1]=glyph.pTexture;p.expected[2]=miniImg;
 p.draw();p.phase=0;unsigned steps=0;while(NebulaPrepare::isHolding()&&steps<160){NebulaPrepare::update();++steps;}std::printf("PREP_CLOSE steps=%u dead=%u holding=%u sharp=%u,%u\n",steps,actor->mFlag.mIsDead,NebulaPrepare::isHolding(),p.sharp_on,p.sharp_off);
 p.draw();if(!actor->mFlag.mIsDead||NebulaPrepare::isHolding()||p.sharp_on!=1||p.sharp_off!=1||steps!=55)return 94;
 p.finish_textures();if(!p.ok||p.frames!=2||p.tex_n!=3||p.free_n!=3||p.pipe_n!=2||p.table_n!=10||std::memcmp(rawSys,sw::SysInfoWindow,sizeof sw::SysInfoWindow)||std::memcmp(rawMini,sk::SysInfoWindowMini,sizeof sk::SysInfoWindowMini)||std::memcmp(sysNative,big?sw::SysInfoWindow_be:sw::SysInfoWindow,sizeof sw::SysInfoWindow)||std::memcmp(miniNative,big?sk::SysInfoWindowMini_be:sk::SysInfoWindowMini,sizeof sk::SysInfoWindowMini))return 95;
 bool cleared=GalaxyClearPrepareScreen(actor);reg->mHolder->clearArray();dispose(actor);bool still=false;u32 zero=0;if(!cleared||GalaxyPrepareScreenProbe(&zero,&still)||still||reg->mHolder->find("NebulaPrepare"))return 95;
#if defined(__XSDK__)
 xsdk_log_write("GALAXY_PREPARE_FRAME_NATIVE PASS actual phase2 wait30 appear18 progress44 percent, 20 window quads and 21 glyphs, source textures3 freed3, phase0 outro55 no draw, no title");
#else
 std::puts("GALAXY_PREPARE_FRAME_HOST PASS actual phase2 wait30 appear18 progress44 percent, 20 window quads and 21 glyphs, source textures3 freed3, phase0 outro55 no draw, no title");
#endif
 return 0;
}
