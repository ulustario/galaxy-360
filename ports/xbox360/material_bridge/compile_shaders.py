#!/usr/bin/env python3
"""Build original rigid material shaders: DXC -> SPIR-V 1.0 -> pinned xost bundle."""
import argparse
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
XSDK="6fc921789543ca47eb869419dfef9fac35912999"
V4X="077b5e2a6e1d2944922e1402c712b5e50bcc3740"

def pinned(path,sha):
    actual=subprocess.check_output(["git","-C",str(path),"rev-parse","HEAD"],text=True).strip()
    if actual!=sha:raise ValueError(f"{path}: wrong pinned revision {actual}")

def reflect(binary,dis,program,stage):
    text=subprocess.check_output([str(dis),str(binary)],text=True)
    sets=dict(re.findall(r"OpDecorate\s+(%\S+)\s+DescriptorSet\s+(\d+)",text))
    binds=dict(re.findall(r"OpDecorate\s+(%\S+)\s+Binding\s+(\d+)",text))
    if set(sets)!=set(binds) or any(v!="0" for v in sets.values()):
        raise ValueError(f"{binary}: descriptor sets != explicit set0")
    expected=[0] if stage=="vert" else [1,2] if program=="texmod" else []
    if sorted(int(v) for v in binds.values())!=expected:
        raise ValueError(f"{binary}: binding mismatch")
    offsets=sorted(int(v) for v in re.findall(r"OpMemberDecorate\s+%\S+\s+\d+\s+Offset\s+(\d+)",text))
    expected_offsets=list(range(0,128,16)) if stage=="vert" else [0] if program=="texmod" else []
    if offsets!=expected_offsets or re.search(r"OpTypeRuntimeArray|OpTypeArray|StorageBuffer|OpTypeSampler\b",text):
        raise ValueError(f"{binary}: UBO offsets or unsupported array/storage/sampler")
    if len(re.findall(r"OpTypeSampledImage\b",text))!=(1 if program=="texmod" and stage=="frag" else 0):
        raise ValueError(f"{binary}: combined sampler not singleton")
    if program=="texmod" and stage=="frag" and "OpKill" not in text:
        raise ValueError(f"{binary}: original alpha discard missing")
    return expected,offsets

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--dxc",type=Path,required=True)
    p.add_argument("--spirv-val",type=Path,required=True)
    p.add_argument("--spirv-dis",type=Path,required=True)
    p.add_argument("--xsdk",type=Path,required=True)
    p.add_argument("--v4x",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--spirv-only",action="store_true",help="explicit host shader validation only; not a Xenos bundle")
    a=p.parse_args()
    pinned(a.xsdk,XSDK);pinned(a.v4x,V4X)
    a.out.mkdir(parents=True,exist_ok=True)
    spec=importlib.util.spec_from_file_location("v4x_bundle",a.v4x/"tools/build_shaders.py")
    v4x=importlib.util.module_from_spec(spec);spec.loader.exec_module(v4x)
    report={"xsdk":XSDK,"v4x":V4X,"spirv_only":a.spirv_only,"shaders":[]}
    shaders=[];sources=[]
    for program,define in (("flat",0),("texmod",1)):
        for stage,source,profile in (("vert",HERE/"rigid_vs.hlsl","vs_6_0"),("frag",HERE/"material_ps.hlsl","ps_6_0")):
            output=a.out/f"{program}.{stage}.spv"
            command=[str(a.dxc),"-T",profile,"-E","main","-spirv","-fspv-target-env=vulkan1.0",f"-DGALAXY_TEX_MODULATE={define}"]
            if stage=="vert":command+=["-fvk-invert-y"]
            subprocess.run(command+["-Fo",str(output),str(source)],check=True)
            subprocess.run([str(a.spirv_val),"--target-env","vulkan1.0",str(output)],check=True)
            bindings,offsets=reflect(output,a.spirv_dis,program,stage)
            spv=output.read_bytes()
            row={"program":program,"stage":stage,"bindings":bindings,"ubo_offsets":offsets,
                 "source_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),"spirv_sha256":hashlib.sha256(spv).hexdigest()}
            if not a.spirv_only:
                container,literals,resources,clip=v4x.lower((a.xsdk/"xenos-toolchain").resolve(),spv,output,True,False)
                row["xenos_sha256"]=hashlib.sha256(container).hexdigest()
                row["xenos_resources"]=resources
                shaders.append({"name":f"galaxy_{program}_{stage}","spirv":spv,"hash":v4x.fnv1a_64(spv),
                    "container":container,"literals":literals,"resources":resources,"clip_planes":clip,"instanced":False})
                sources.append(output)
            report["shaders"].append(row)
    if not a.spirv_only:
        v4x.write_outputs(a.out/"galaxy_material_bundle",shaders,sources,"galaxy_material_bundle")
    (a.out/"material_manifest.json").write_text(json.dumps(report,indent=2)+"\n")
    print("GALAXY_MATERIAL_SPIRV PASS: 4 stages, exact singleton descriptor and UBO ABI")
    if not a.spirv_only:print("GALAXY_MATERIAL_XOST PASS: 4 native Xenos stages")
if __name__=="__main__":
    main()
