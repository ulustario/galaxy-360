// SPDX-License-Identifier: GPL-3.0-only
use nebula_import::cook::ui_layout;
use std::{path::PathBuf, fs};
fn main() -> anyhow::Result<()> {
  let mut args=std::env::args_os().skip(1); let src=fs::read(args.next().unwrap())?;let dst=PathBuf::from(args.next().unwrap());
  let ir=ui_layout::read_animation(&src)?;assert_eq!(ir.contents.len(),2);assert_eq!(ir.frame_size,20);assert!(ir.looped);assert!(ir.files.is_empty());
  let native=ui_layout::write_animation(&ir)?;fs::write(dst,&native)?;println!("GALAXY_ACTUAL_ANIM_COOK PASS bytes={} contents=2 loop=1",native.len()); Ok(())
}
