// SPDX-License-Identifier: GPL-3.0-only
use nebula_import::cook::{formats,native_data,Stats};
use std::{path::PathBuf,fs};
fn main()->anyhow::Result<()>{let mut a=std::env::args_os().skip(1);let source=fs::read(a.next().unwrap())?;let dest=PathBuf::from(a.next().unwrap());let mut stats=Stats::default();let cooked=formats::bti(&source,"Blur",&mut stats)?;let native=native_data::bti_host(&cooked)?;fs::write(dest,&native)?;println!("GALAXY_ACTUAL_BTI_COOK PASS bytes={}",native.len());Ok(())}
