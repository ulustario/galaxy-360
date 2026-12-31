#!/usr/bin/env python3
"""Stage size-checked target-native copies for the actual MessageData boundary."""
from pathlib import Path
import argparse
import hashlib

def blob(text):
    data=text.encode("utf-8")
    return hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()

def one(text,old,new):
    if text.count(old)!=1:
        raise ValueError("MessageData anchor changed: "+repr(old[:100]))
    return text.replace(old,new,1)

def stage_message(text):
    marker='#include "X360CookedData.hpp"'
    if marker in text:
        if text.count(marker)!=1:raise ValueError("Duplicate cooked data stage")
        return text
    if blob(text)!="17a708c40db0bc3784a2dc8ec3ebef11f1634f28":
        raise ValueError("Original MessageHolder.cpp blob differs")
    text=one(text,'#include "Game/System/AssetFolder.hpp"',
        '#include "Game/System/AssetFolder.hpp"\n#include "Game/System/NebulaArena.hpp"\n'+marker)
    text=one(text,'''    AssetFolder* pArchive = MR::getArchive(pArchiveName);

    u8* msgData = (u8*)pArchive->getResource("Message.bmg");
    u8* mapData = (u8*)pArchive->getResource("MessageId.tbl");

    mIDTable = new Table();''','''    AssetFolder* pArchive = MR::getArchive(pArchiveName);
    if(!pArchive)NEBULA_PANIC("%s: message archive missing",pArchiveName);
    const auto* rawMessage=pArchive->getResource("Message.bmg");
    const auto* rawTable=pArchive->getResource("MessageId.tbl");
    const u32 messageSize=rawMessage?pArchive->getResSize(rawMessage):0;
    const u32 tableSize=rawTable?pArchive->getResSize(rawTable):0;
    auto* owner=NebulaArena::findFromRoot(this);
    galaxy::x360::cooked::MessageShape shape{};
    if(!owner||!galaxy::x360::cooked::message_shape(rawMessage,messageSize,shape)||
       !galaxy::x360::cooked::message_index_shape(rawTable,tableSize,shape.messages))
        NEBULA_PANIC("%s: invalid bounded NMSG/NTBL data",pArchiveName);
    // Il cooker emette LE. Le due copie native sono dell'arena del
    // MessageData; i file originali mappati restano intatti. Non cambiare
    // Table::attach sui chiamanti che non forniscono dimensioni verificate.
    auto* msgData=new (owner,4) u8[messageSize];
    auto* mapData=new (owner,4) u8[tableSize];
    if(!msgData||!mapData||
       !galaxy::x360::cooked::convert_message(rawMessage,messageSize,msgData,messageSize)||
       !galaxy::x360::cooked::convert_table(rawTable,tableSize,mapData,tableSize))
        NEBULA_PANIC("%s: native NMSG/NTBL conversion failed",pArchiveName);

    mIDTable = new Table();''')
    text=one(text,'''TalkNode* MessageData::getNode(u32 index) const {
    return &mNodes[index];
}

TalkNode* MessageData::getBranchNode(u32 index) const {
    return &mNodes[mBranches[index]];
}

bool MessageData::isValidBranchNode(u32 index) const {
    return mBranches[index] != cNoNode;
}''','''TalkNode* MessageData::getNode(u32 index) const {
    return index<mFile->mNodeNum?&mNodes[index]:nullptr;
}

TalkNode* MessageData::getBranchNode(u32 index) const {
    return index<mFile->mBranchNum?getNode(mBranches[index]):nullptr;
}

bool MessageData::isValidBranchNode(u32 index) const {
    return getBranchNode(index)!=nullptr;
}''')
    return text

def stage_tag_header(text):
    if 'return static_cast<u16>(mMessage[0]) >> 8;' in text:return text
    if blob(text)!="05a1b0b49c6e3ef87192e5835fc701c06366212f":
        raise ValueError("Original MessageEditorMessageTag header differs")
    text=one(text,'return reinterpret_cast< const u8* >(mMessage)[1];',
        'return static_cast<u16>(mMessage[0]) >> 8;')
    return one(text,'return reinterpret_cast< const u8* >(mMessage)[1] == group && mMessage[1] == tag;',
        'return getGroup() == group && getTag() == tag;')

def stage_tag_source(text):
    mark='length = static_cast<u16>(mMessage[0]) & 0xFF;'
    if mark in text:
        if text.count(mark)!=2:raise ValueError("Incomplete tag length stage")
        return text
    if blob(text)!="a21fb115a63be034948d8fca282205faf9525669":
        raise ValueError("Original MessageTagSkipTagProcessor.cpp blob differs")
    for kind in ("u32","s32"):
        text=one(text,f'const {kind} length = reinterpret_cast< const u8* >(mMessage)[0];',
            f'const {kind} length = static_cast<u16>(mMessage[0]) & 0xFF;')
    return text

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tree",required=True,type=Path)
    parser.add_argument("--reader",required=True,type=Path)
    a=parser.parse_args()
    base=a.tree/"native/petari"
    for path,transform in (
        ("src/Game/System/MessageHolder.cpp",stage_message),
        ("include/Game/Screen/MessageTagSkipTagProcessor.hpp",stage_tag_header),
        ("src/Game/Screen/MessageTagSkipTagProcessor.cpp",stage_tag_source)):
        file=base/path
        text=file.read_text(encoding="utf-8")
        out=transform(text)
        if transform(out)!=out:raise ValueError("Non-idempotent message data stage")
        if out!=text:file.write_text(out,encoding="utf-8")
    header=base/"src/Game/System/X360CookedData.hpp"
    data=a.reader.read_bytes()
    if header.exists() and header.read_bytes()!=data:raise ValueError("Existing reader differs")
    if not header.exists():header.write_bytes(data)
    print("GALAXY_NATIVE_MESSAGE_ENDIAN_STAGE PASS")

if __name__=="__main__":main()
