#!/usr/bin/env python3
"""Due stage original J2D_PICTURE count=1; stesso compilatore e bundle V4X del gate materiale."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
XSDK='6fc921789543ca47eb869419dfef9fac35912999'
V4X='077b5e2a6e1d2944922e1402c712b5e50bcc3740'
def main():
    p=argparse.ArgumentParser()
    for arg in ('dxc','spirv-val','spirv-dis','xsdk','v4x','out'):p.add_argument('--'+arg,type=Path,required=True)
    a=p.parse_args()
    for path,pin in ((a.xsdk,XSDK),(a.v4x,V4X)):
        if subprocess.check_output(['git','-C',str(path),'rev-parse','HEAD'],text=True).strip()!=pin:raise ValueError('pin mismatch')
    a.out.mkdir(parents=True,exist_ok=True)
    spec=importlib.util.spec_from_file_location('v4x',a.v4x/'tools/build_shaders.py');v4x=importlib.util.module_from_spec(spec);spec.loader.exec_module(v4x)
    stages=[];paths=[];report=[]
    for stage,profile,source,bindings,offsets in (('vert','vs_6_0','picture_vs.hlsl',[0],list(range(0,112,16))),('frag','ps_6_0','picture_ps.hlsl',[1,2],[0,16,32,48,64])):
        out=a.out/f'picture.{stage}.spv';src=HERE/source
        cmd=[str(a.dxc),'-T',profile,'-E','main','-spirv','-fspv-target-env=vulkan1.0']
        if stage=='vert':cmd+=['-fvk-invert-y']
        subprocess.run(cmd+['-Fo',str(out),str(src)],check=True)
        subprocess.run([str(a.spirv_val),'--target-env','vulkan1.0',str(out)],check=True)
        dis=subprocess.check_output([str(a.spirv_dis),str(out)],text=True)
        sb=dict(re.findall(r'OpDecorate\s+(%\S+)\s+DescriptorSet\s+(\d+)',dis));bb=dict(re.findall(r'OpDecorate\s+(%\S+)\s+Binding\s+(\d+)',dis))
        off=sorted(map(int,re.findall(r'OpMemberDecorate\s+%\S+\s+\d+\s+Offset\s+(\d+)',dis)))
        if set(sb)!=set(bb) or any(v!='0' for v in sb.values()) or sorted(map(int,bb.values()))!=bindings or off!=offsets or re.search(r'OpTypeRuntimeArray|StorageBuffer|OpTypeSampler\b',dis):raise ValueError(f'{stage} ABI mismatch {off} {bb}')
        if len(re.findall(r'OpTypeSampledImage\b',dis))!=(stage=='frag'):raise ValueError('sampler mismatch')
        if (stage=='frag')!=('OpKill' in dis):raise ValueError('alpha discard missing or unexpected')
        spv=out.read_bytes();container,literals,res,clip=v4x.lower((a.xsdk/'xenos-toolchain').resolve(),spv,out,True,False)
        stages.append(dict(name=f'galaxy_picture_{stage}',spirv=spv,hash=v4x.fnv1a_64(spv),container=container,literals=literals,resources=res,clip_planes=clip,instanced=False));paths.append(out)
        report.append(dict(stage=stage,bindings=bindings,offsets=offsets,spirv_sha256=hashlib.sha256(spv).hexdigest(),xenos_sha256=hashlib.sha256(container).hexdigest()))
    v4x.write_outputs(a.out/'galaxy_picture_bundle',stages,paths,'v4x_shader_bundle')
    (a.out/'picture_manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    print('GALAXY_PICTURE_XOST PASS: 2 shader nativi, descriptor 0/1/2, UBO 112/80')
if __name__=='__main__':main()
