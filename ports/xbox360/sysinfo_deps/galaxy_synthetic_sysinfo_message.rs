// SPDX-License-Identifier: GPL-3.0-only
// Four invented diagnostic messages; no original game text.
use nebula_import::cook::{message::{Nmsg, Message, Node},table::{TableIr,Column,Cell,Kind,column_hash}};
use std::{path::PathBuf,fs};
fn main()->anyhow::Result<()>{
 let out=PathBuf::from(std::env::args_os().nth(1).unwrap());fs::create_dir_all(&out)?;
 let mut n=Nmsg::default();
 n.messages=vec![Message{text:0,camera_set:0x4321,bytes:[0xfe,2,3,4,0x80,0xff]},Message{text:8,camera_set:0x1234,bytes:[1,5,6,7,8,9]},Message{text:13,camera_set:0,bytes:[0;6]},Message{text:15,camera_set:0,bytes:[0;6]}];
 n.text=vec![0x47,0x001a,0x020a,0x3456,0,0x1234,0x03a9,0,0x5a,0xd83d,0xde80,0,0,0x41,0,0x3f,0];
 n.nodes=vec![Node{kind:1,group:12,index:0,next:1,next_group:0x5678},Node{kind:2,group:1,index:0,next:0x100,next_group:0},Node{kind:3,group:5,index:2,next:0x12345678,next_group:0}];
 n.branches=vec![0,2,u32::MAX];let nb=n.to_bytes();assert_eq!(Nmsg::from_nmsg(&nb)?,n);
 let mut t=TableIr::default();
 let names=["MessageId","Index","Signed8","Signed16","Field","Float"];
 let kinds=[Kind::Text,Kind::Int,Kind::Int,Kind::Int,Kind::Field,Kind::Float]; let widths=[32,32,8,16,32,32];let masks=[u32::MAX,u32::MAX,0xff,0xffff,0x3f,u32::MAX];
 for i in 0..6{t.columns.push(Column{hash:column_hash(names[i]),mask:masks[i],kind:kinds[i],width:widths[i]});}
 let entries=[("Gamma",[0,0xf2,0xff81,0x2a,0x3fc00000]),("System_Save00_No",[2,0,0,0,0]),("System_Save00_Yes",[3,0,0,0,0]),("Zeta",[1,0x80,0x7fff,0,0xbf800000])];
 for (id,bits) in entries{let mut cells=vec![Cell::Text(id.as_bytes().to_vec())];cells.extend(bits.into_iter().map(Cell::Bits));t.rows.push(cells);}
 let tb=t.to_ntbl();assert_eq!(TableIr::from_ntbl(&tb)?,t);fs::write(out.join("GameMessage.nmsg"),&nb)?;fs::write(out.join("GameMessage.ntbl"),&tb)?;
 println!("synthetic NMSG records={} bytes={} NTBL rows={} bytes={}",n.messages.len(),nb.len(),t.rows.len(),tb.len());Ok(())
}
