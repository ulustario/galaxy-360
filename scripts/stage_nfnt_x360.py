#!/usr/bin/env python3
"""Strictly stage bounded canonical LE NFNT loads in the native 360 source tree."""
from pathlib import Path
import argparse
import shutil
import hashlib

def one(s,old,new):
    if s.count(new)==1:return s
    if s.count(old)!=1:raise ValueError('NFNT anchor differs: '+repr(old[:100]))
    return s.replace(old,new,1)

def stage(root,header):
    base=root/'native/petari'
    paths={}
    def edit(rel,old,new):
        p=base/rel
        paths[p]=one(paths.get(p,p.read_text()),old,new)
    h='include/Game/Ui/ResFont.hpp'; c='src/Game/Ui/ResFont.cpp'; holder='src/Game/System/GameSystemFontHolder.cpp'; text='src/Game/Ui/TextBox.cpp'; layout='src/Game/System/LayoutHolder.cpp'
    edit(h,'        bool SetResource(void* pBuffer);','''        bool SetResourceSized(const void* pBuffer, u32 bytes);
        // The native target always requires the authoritative asset length.
        bool SetResource(void*) { return false; }''')
    edit(h,'        void RemoveResource();','''        void RemoveResource();
    private:
        void* mOwnedResource = nullptr;
        u32 mOwnedBytes = 0;''')
    edit(c,'#include "Game/Render/RenderTexture.hpp"','''#include "Game/Render/RenderTexture.hpp"
#include "Game/System/NebulaArena.hpp"
#include "Game/Ui/NfntNative360.hpp"''')
    edit(c,'    ResFont::~ResFont() {\n    }','''    ResFont::~ResFont() {
        if (mOwnedResource) RemoveResource();
    }''')
    old=(base/c).read_text(); signature='    bool ResFont::SetResource(' 
    old_method=old[old.index(signature):old.index('\n    void ResFont::RemoveResource()')] if signature in old else None
    if old_method is not None and hashlib.sha256(old_method.encode()).hexdigest() != 'ccb1774d9bd2533e7d2c4c4058c5d681e999aeef00e467a5d93149884a6c72ac': raise ValueError('NFNT original SetResource changed')
    if old_method is not None: edit(c,old_method,'''    bool ResFont::SetResourceSized(const void* pBuffer, u32 bytes) {
        if (!IsManaging(NULL)) return false;
        galaxy::nfnt::Plan plan{};
        if (!galaxy::nfnt::inspect(pBuffer, bytes, plan)) return false;
        auto* arena = NebulaArena::findFromRoot(this);
        if (!arena) return false;
        void* copy = arena->alloc(bytes, 32);
        if (!copy) return false;
        if (!galaxy::nfnt::normalize(pBuffer, bytes, copy, bytes)) {
            arena->free(copy);
            return false;
        }
        mOwnedResource = copy;
        mOwnedBytes = bytes;
        SetResourceBuffer(copy, static_cast<FontFile*>(copy));
        InitReaderFunc(GetEncoding());
        return true;
    }
''')
    edit(c,'        RemoveResourceBuffer();','''        RemoveResourceBuffer();
        if (mOwnedResource) {
            const uintptr_t start = reinterpret_cast<uintptr_t>(mOwnedResource);
            RenderTexture::forget(start, start + mOwnedBytes);
            NebulaArena::free(mOwnedResource, nullptr);
            mOwnedResource = nullptr;
            mOwnedBytes = 0;
        }''')
    edit(holder,'    mEmbeddedMessageFont->SetResource(mEmbeddedFontFolder->getResource("MessageFont26.brfnt"));','''    const void* data = mEmbeddedFontFolder->getResource("MessageFont26.brfnt");
    if (!data || !mEmbeddedMessageFont->SetResourceSized(data, mEmbeddedFontFolder->getResSize(data))) {
        NEBULA_PANIC("Invalid embedded NFNT asset");
    }''')
    edit(holder,'    mEmbeddedFontFolder = pArchive->getSubFolder(embeddedFontPath, pArena);','''    if (!pArchive || !pArena) NEBULA_PANIC("Missing embedded font archive");
    mEmbeddedFontFolder = pArchive->getSubFolder(embeddedFontPath, pArena);
    if (!mEmbeddedFontFolder) NEBULA_PANIC("Missing embedded font folder");''')
    edit(holder,'        pFont->SetResource(pArchive->getResource(pName));','''        const void* data = pArchive ? pArchive->getResource(pName) : nullptr;
        if (!data || !pFont->SetResourceSized(data, pArchive->getResSize(data))) {
            delete pFont;
            NEBULA_PANIC("Invalid NFNT asset");
        }''')
    edit(text,'''        if (Font* pFont = resBlockSet.pResAccessor->GetFont(fontName)) {''','''        u32 fontBytes = 0;
        if (Font* pFont = resBlockSet.pResAccessor->GetFont(fontName)) {''')
    edit(text,"GetResource('font', fontName, 0)","GetResource('font', fontName, &fontBytes)")
    edit(text,'''                pResFont->SetResource(fontRes);
                mpFont = pResFont;
                mBits.bAllocFont = true;''','''                if (pResFont->SetResourceSized(fontRes, fontBytes)) {
                    mpFont = pResFont;
                    mBits.bAllocFont = true;
                } else {
                    pResFont->~ResFont();
                    Layout::FreeMemory(pMem);
                    NEBULA_PANIC("Invalid layout NFNT asset");
                }''')
    edit(layout,'            *pResourceInfo = static_cast< u32* >(pResource)[1];','''            *pResourceInfo = resourceKind == 'font' ? mArchive->getResSize(pResource) : static_cast< u32* >(pResource)[1];''')
    for p,s in paths.items():p.write_text(s)
    shutil.copyfile(header,base/'include/Game/Ui/NfntNative360.hpp')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--header',type=Path,default=Path(__file__).resolve().parents[1]/'ports/xbox360/nfnt/nfnt.hpp');a=p.parse_args();stage(a.source,a.header)
