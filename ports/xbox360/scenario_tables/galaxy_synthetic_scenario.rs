// SPDX-License-Identifier: GPL-3.0-only
// Entirely invented diagnostic scenario identifiers and values; no retail content.
use nebula_import::cook::table::{TableIr,Column,Cell,Kind,column_hash};
use std::{path::PathBuf,fs};
fn col(n:&str,k:Kind)->Column{Column{hash:column_hash(n),mask:u32::MAX,kind:k,width:32}}
fn txt(s:&str)->Cell{Cell::Text(s.as_bytes().to_vec())}
fn emit(out:&PathBuf,n:&str,t:TableIr)->anyhow::Result<()>{let b=t.to_ntbl();assert_eq!(TableIr::from_ntbl(&b)?,t);fs::write(out.join(n),&b)?;println!("{n} {}",b.len());Ok(())}
fn main()->anyhow::Result<()>{
 let out=PathBuf::from(std::env::args_os().nth(1).unwrap());fs::create_dir_all(&out)?;
 let gal=TableIr{columns:vec![col("name",Kind::Text),col("PowerStarNum",Kind::Int),col("GrandGalaxyNo",Kind::Int)],rows:vec![vec![txt("DiagnosticBeta"),Cell::Bits(4),Cell::Bits(2)],vec![txt("DiagnosticAlpha"),Cell::Bits(1),Cell::Bits(1)]]};emit(&out,"GalaxyInfoTable.ntbl",gal)?;
 for (g,key) in [("DiagnosticAlpha",1),("DiagnosticBeta",2),("DiagnosticGamma",3)]{
  let zone_a=format!("{g}ZoneA");let zone_b=format!("{g}ZoneB");let scenario=TableIr{columns:vec![col("ScenarioNo",Kind::Int),col("IsHidden",Kind::Int),col("PowerStarId",Kind::Int),col(&zone_a,Kind::Int),col(&zone_b,Kind::Int),col("ProbeName",Kind::Text)],rows:vec![vec![Cell::Bits(1),Cell::Bits(0),Cell::Bits(key*10+1),Cell::Bits(1),Cell::Bits(2),txt("A")],vec![Cell::Bits(2),Cell::Bits(0),Cell::Bits(0),Cell::Bits(4),Cell::Bits(8),txt("")],vec![Cell::Bits(3),Cell::Bits(1),Cell::Bits(key*10+3),Cell::Bits(16),Cell::Bits(32),txt("B")]]};
  emit(&out,&format!("{g}Scenario.ntbl"),scenario)?;let zones=TableIr{columns:vec![col("ZoneName",Kind::Text)],rows:vec![vec![txt(&zone_a)],vec![txt(&zone_b)]]};emit(&out,&format!("{g}ZoneList.ntbl"),zones)?;
 }
 Ok(())
}
