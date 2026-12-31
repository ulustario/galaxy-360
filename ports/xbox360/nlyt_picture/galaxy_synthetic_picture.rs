// SPDX-License-Identifier: GPL-3.0-only
// Actual upstream cooker used only on synthetic BRLYT; no disc content.
use nebula_import::cook::{ui_layout, material::layout, programs as gen};
use std::{path::PathBuf, fs};
fn main() -> anyhow::Result<()> {
    let mut args=std::env::args_os().skip(1);let source=fs::read(args.next().unwrap())?;let out=PathBuf::from(args.next().unwrap());fs::create_dir_all(&out)?;
    let ir=ui_layout::read_layout(&source)?;
    assert_eq!(ir.panes.len(),2);assert_eq!(ir.materials.len(),1);assert_eq!(ir.textures,["Color.tpl"]);
    let native=ui_layout::write_layout(&ir)?;fs::write(out.join("synthetic.nlyt"),&native)?;
    let shaders=layout::file_programs(&source)?;assert_eq!(shaders.len(),4);
    for (i,p) in shaders.iter().enumerate(){
        let form=layout::form(p)?;assert_eq!(form,ir.materials[0].forms[i]);
        let material=gen::material_from_program(p);let mut text=gen::generate(&material,gen::Form::default(),false,&gen::layout_registers())?;
        gen::finish_text("",gen::Form{replace:0,normal_coord:true,..gen::Form::default()},&mut text);
        assert_eq!(gen::text_hash(&text.vertex),form.vertex);assert_eq!(gen::text_hash(&text.pixel),form.pixel);
        fs::write(out.join(format!("form{i}.vs.hlsl")),text.vertex)?;fs::write(out.join(format!("form{i}.ps.hlsl")),text.pixel)?;
        println!("FORM {i} vertex={:016x} pixel={:016x} rows={:?} vertex_rows={} textures={:?} inputs={:?} flags={}",form.vertex,form.pixel,form.rows,form.vertex_rows,form.textures,form.inputs,form.flags);
    }
    println!("GALAXY_ACTUAL_LAYOUT_COOK PASS bytes={} panes=2 material=1 forms=4",native.len());Ok(())
}
