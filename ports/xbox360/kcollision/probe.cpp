#include "galaxy_math_abi.h"
#include "Game/Map/KCollision.hpp"
#include <cassert>
#include <cmath>
#include <cstdio>

static void near(float v,float ref,float eps=2e-5f){
    assert(std::isfinite(v) && std::abs(v-ref)<=eps);
}
int main(){
    // Modello nativo costruito come DynamicCollisionObj, non un file NCOL simulato.
    const float h=0.7071067811865475f;
    Vec3f vertices[]={{0,0,0}};
    Vec3f normals[]={{0,0,1},{-1,0,0},{0,-1,0},{h,h,0.f}};
    KC_PrismData prisms[]={{},{4*h,0,0,{1,2,3},0}};
    const u32 octree[]={0x80000000u};
    const u32 lists[]={0,1,0};
    KCLFile model{};
    model.mPos=vertices;model.mNorms=normals;model.mPrisms=prisms;
    model.mOctree=octree;model.mLists=lists;
    model.mMin.set(-8,-8,-8);
    model.mXMask=model.mYMask=model.mZMask=~15;
    model.mBlockWidthShift=4; model.mBlockXShift=model.mBlockXYShift=-1;
    model.mThickness=2;model.mTriangleNum=1;
    KCollisionServer server;
    assert(server.mapInfo && server.mapInfo->getNumEntries()==0 && server.mFile==nullptr);
    server.setModel(&model);
    assert(server.getTriangleNum()==1 && server.getPrismData(0)==&prisms[1] && server.toIndex(&prisms[1])==0);
    for(int i=0;i<3;i++){
        const Vec3f v=server.getPos(&prisms[1],i);
        near(v.x,i==1?4.f:0.f);near(v.y,i==2?4.f:0.f);near(v.z,0);
    }
    for(int i=1;i<=3;i++) for(int j=1;j<=3;j++){
        const float x=0.5f*i,y=0.5f*j;
        Vec3f inside(x,y,-0.5f); float d=-1;
        assert(server.checkPoint(&inside,1,&d)==&prisms[1]);near(d,0.5f);
        Vec3f above(x,y,0.1f); assert(server.checkPoint(&above,1,&d)==nullptr);
        Vec3f out(x,y,-2.25f); assert(server.checkPoint(&out,1,&d)==nullptr);
        Vec3f origin(x,y,2.f); Vec3f ray(0,0,-4); u8 part=0; u32 count=0;
        assert(server.checkArrow(origin,ray,&d,&part,&count,nullptr,1)==&prisms[1]);
        near(d,0.5f); assert(part==1);
        Vec3f away(0,0,4); assert(server.checkArrow(origin,away,&d,&part,&count,nullptr,1)==nullptr);
        KC_PrismData* hits[1]={nullptr}; float ds[1]={-1}; u8 parts[1]={0};
        Vec3f centre(x,y,0.25f);
        assert(server.checkSphere(&centre,0.5f,1,1,hits,ds,parts)==1);
        assert(hits[0]==&prisms[1] && parts[0]==1);near(ds[0],0.25f);
        centre.z=0.75f;assert(server.checkSphere(&centre,0.5f,1,1,hits,ds,parts)==0);
    }
    float d=-1; Vec3f outside(-1.f,1.f,-0.5f), far(20.f,1.f,-0.5f);
    assert(server.checkPoint(&outside,1,&d)==nullptr);
    assert(server.checkPoint(&far,1,&d)==nullptr);
    KC_PrismData* hit[1]={nullptr};
    Vec3f min(-0.2f,-0.2f,-0.2f),max(0.2f,0.2f,0.2f);
    assert(server.checkArea3D(&min,&max,hit,1)==1 && hit[0]==&prisms[1]);
    min.set(-4,-4,-4);max.set(-2,-2,-2);assert(server.checkArea3D(&min,&max,hit,1)==0);
    // Vero edge/corner branch, con riferimento geometrico indipendente.
    u8 p=0; Vec3f edge(-0.1f,1.f,0.25f);
    assert(server.hitSpherePrism(&prisms[1],&edge,0.5f,2,&d,&p,false)&&p==2);
    near(d,std::sqrt(0.25f-0.01f)-0.25f);
    Vec3f corner(-0.1f,-0.1f,0.25f);
    assert(server.hitSpherePrism(&prisms[1],&corner,0.5f,2,&d,&p,false)&&p==5);
    near(d,std::sqrt(0.25f-0.02f)-0.25f);
    delete server.mapInfo; // il tipo originale non ha distruttore proprietario.
    std::puts("GALAXY_KCOLLISION PASS: native triangle, prism, octree, 9 point/arrow/sphere samples, area, edge and corner");
}
