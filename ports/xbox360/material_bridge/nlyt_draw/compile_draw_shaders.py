#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
import argparse,hashlib,importlib.util,json,re,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
PINS={'xsdk':'6fc921789543ca47eb869419dfef9fac35912999','v4x':'077b5e2a6e1d2944922e1402c712b5e50bcc3740'}
FORMS={('0','vs'):0x6a6515b720571d3d,('0','ps'):0x7230324e0d89e0a6,('1','vs'):0x1d68dfd5b18dffb7,('1','ps'):0xf6590e19fef03d5d}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('dxc','spirv-val','spirv-dis','xsdk','v4x','out'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    for key,pin in PINS.items():
        if subprocess.check_output(['git','-C',str(getattr(a,key)),'rev-parse','HEAD'],text=True).strip()!=pin:raise ValueError('Wrong compiler pin '+key)
    subprocess.run([sys.executable,HERE/'lower_singleton.py','--cooked',HERE/'cooker_generated','--out',a.out],check=True)
    spec=importlib.util.spec_from_file_location('v4x',a.v4x/'tools/build_shaders.py');v4x=importlib.util.module_from_spec(spec);spec.loader.exec_module(v4x)
    manifest={'pins':PINS,'shaders':[]};shaders=[];outputs=[]
    for (form,stage),identity in FORMS.items():
        src=a.out/f'form{form}.{stage}.hlsl';out=a.out/f'form{form}.{stage}.spv';vert=stage=='vs'
        cmd=[str(a.dxc),'-T',stage+'_6_0','-E','program_'+stage,'-spirv','-fspv-target-env=vulkan1.0','-fspv-entrypoint-name=main','-I',str(a.out)]
        if vert:cmd+=['-fvk-invert-y']
        subprocess.run(cmd+['-Fo',str(out),str(src)],check=True);subprocess.run([str(a.spirv_val),'--target-env','vulkan1.0',str(out)],check=True)
        asm=subprocess.check_output([str(a.spirv_dis),str(out)],text=True)
        sets=dict(re.findall(r'OpDecorate\s+(%\S+)\s+DescriptorSet\s+(\d+)',asm));binds=dict(re.findall(r'OpDecorate\s+(%\S+)\s+Binding\s+(\d+)',asm))
        if set(sets)!=set(binds) or any(x!='0' for x in sets.values()) or sorted(map(int,binds.values()))!=([0,1] if vert else [2,3]) or re.search(r'OpTypeRuntimeArray|StorageBuffer|\bPushConstant\b|OpTypeSampler\b',asm):raise ValueError('Unsupported actual specialized shader resources')
        if ' \"main\"' not in asm.split('OpEntryPoint',1)[1].split('\n',1)[0] or len(re.findall(r'OpTypeSampledImage\b',asm))!=int(not vert):raise ValueError('Missing singleton combined sampler')
        spv=out.read_bytes();container,literals,resources,clip=v4x.lower((a.xsdk/'xenos-toolchain').resolve(),spv,out,True,False)
        expected=[('uniform',0,0,0,7,0,0),('uniform',0,1,8,2,0,0)] if vert else [('uniform',0,2,0,2,0,0),('sampler',0,3,3,1,0,0)]
        if resources!=expected or clip:raise ValueError('Unexpected Xenos resource map')
        name=f'galaxy_nlyt{form}_{"vert" if vert else "frag"}'
        shaders.append({'name':name,'spirv':spv,'hash':v4x.fnv1a_64(spv),'container':container,'literals':literals,'resources':resources,'clip_planes':clip,'instanced':False});outputs.append(out)
        manifest['shaders'].append({'form':int(form),'stage':stage,'actual_cooker_identity':f'{identity:016x}','cooker_source_sha256':hashlib.sha256((HERE/'cooker_generated'/f'form{form}.{stage}.hlsl').read_bytes()).hexdigest(),'specialized_source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'spirv_sha256':hashlib.sha256(spv).hexdigest(),'xenos_sha256':hashlib.sha256(container).hexdigest(),'resources':resources})
    v4x.write_outputs(a.out/'galaxy_nlyt_draw_bundle',shaders,outputs,'v4x_shader_bundle')
    (a.out/'nlyt_draw_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('GALAXY_NLYT_DRAW_XOST PASS actual cooker forms0/1 four native stages, exact singleton descriptor and UBO ABI')
if __name__=='__main__':main()
