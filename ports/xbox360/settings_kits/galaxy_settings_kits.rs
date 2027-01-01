// SPDX-License-Identifier: GPL-3.0-only
use nebula_import::cook::ui_layout;
use std::{path::PathBuf,fs};
fn main()->anyhow::Result<()>{let mut a=std::env::args_os().skip(1);let source=PathBuf::from(a.next().unwrap());let dest=PathBuf::from(a.next().unwrap());fs::create_dir_all(&dest)?;
 for (name,panes,materials,fonts) in [("InformationWindow",3,2,1),("SysInfoWindowMini",2,1,0),("BackButton",14,1,0)]{
  let ir=ui_layout::read_layout(&fs::read(source.join(format!("{name}.rlyt")))?)?;assert!(ir.has_group_container&&ir.materials.len()==materials&&ir.panes.len()==panes&&ir.fonts.len()==fonts&&ir.textures.len()==1);
  let cooked=ui_layout::write_layout(&ir)?;fs::write(dest.join(format!("{name}.brlyt")),&cooked)?;println!("{name} panes={panes} materials={materials} bytes={}",cooked.len());
 }
 Ok(())}
