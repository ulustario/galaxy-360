// SPDX-License-Identifier: GPL-3.0-only
// Fixture strutturale indipendente, non contiene grafica originale.
use nebula_import::cook::ui_layout;
use std::{path::PathBuf,fs};
fn main()->anyhow::Result<()>{
    let mut args=std::env::args_os().skip(1);
    let source=PathBuf::from(args.next().unwrap());let dest=PathBuf::from(args.next().unwrap());
    let ir=ui_layout::read_layout(&fs::read(source)?)?;
    assert!(ir.has_group_container&&ir.materials.is_empty()&&ir.textures.is_empty()&&ir.fonts.is_empty());
    assert_eq!(ir.panes.len(),3);assert!(ir.groups.is_empty());
    let out=ui_layout::write_layout(&ir)?;fs::write(dest,&out)?;
    println!("BatteryInfo panes={} groups={} bytes={}",ir.panes.len(),ir.groups.len(),out.len());
    Ok(())
}
