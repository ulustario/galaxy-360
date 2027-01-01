// SPDX-License-Identifier: GPL-3.0-only
use nebula_import::cook::ui_layout;
use std::{path::PathBuf,fs};
fn main()->anyhow::Result<()>{
 let mut a=std::env::args_os().skip(1);let source=PathBuf::from(a.next().unwrap());let dest=PathBuf::from(a.next().unwrap());
 let ir=ui_layout::read_layout(&fs::read(source)?)?;assert!(ir.has_group_container&&ir.materials.len()==2&&ir.panes.len()==13&&ir.fonts.len()==1&&ir.textures.len()==1);
 for (i,p) in ir.panes.iter().enumerate(){println!("{i}: {} parent={:?}",p.name,p.parent);}
 let cooked=ui_layout::write_layout(&ir)?;fs::write(dest,&cooked)?;println!("Synthetic SysInfoWindow constructor profile {} bytes",cooked.len());Ok(())
}
