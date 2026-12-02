#!/usr/bin/env python3
"""Reference (slow, CPU) implementation of the OpenOffice.org 2.4 PDF /ID computation.
Source read: vcl/source/gdi/pdfwriter_impl.cxx rev 1.122 (PDFWriterImpl::setDocInfo),
filter/source/pdf/pdffilter.cxx rev 1.14 (export goes to a utl::TempFile),
unotools/source/ucbhelper/tempfile.cxx rev 1.27 (name = "sv" + base26(u % 17576) + ".tmp"),
desktop/source/app/appinit.cxx (per-session temp sub-directory), sal/osl/w32/time.c rev 1.5
(osl_getSystemTime uses GetSystemTime -> millisecond resolution).

/ID = MD5( Seconds(u32 LE) || Nanosec(u32 LE, = ms*1_000_000) || URL as UTF-16LE || info )
info = "FEFF"+hex(UTF-16BE(Creator)) + "FEFF"+hex(UTF-16BE(Producer)) + CreationDate string
       (Title/Author/Subject/Keywords are empty in all three files and are skipped)
URL  = file:///<tempdir>/sv<a>.tmp/sv<b>.tmp   a,b in base 26 (digits 0-9a-p), 0..17575, b = a+k

Port the inner loop to the GPU for real use; this file only fixes the byte layout.
"""
import hashlib, struct, calendar, sys

PDFS = {  # name: (ID hex, CreationDate string, UTC epoch of that local time)
 'draft_2008-10-03': ('BBD1C86BA0031ECDEFBD1FEDE45329B2', "D:20081003134958-07'00'", calendar.timegm((2008,10,3,20,49,58))),
 'bohm_2008-11-11':  ('693BFE527899A65C197B4CD42561A6C4', "D:20081111080034-08'00'", calendar.timegm((2008,11,11,16,0,34))),
 'final_2009-03-24': ('CA1B0A44BD542453BEF918FFCD46DC04', "D:20090324113315-06'00'", calendar.timegm((2009,3,24,17,33,15))),
}
def uhex(s): return 'FEFF' + ''.join('%04X' % ord(c) for c in s)
def info(date): return (uhex('Writer') + uhex('OpenOffice.org 2.4') + date).encode('ascii')
def b26(n):
    d='0123456789abcdefghijklmnop'; s=''
    while True:
        s=d[n%26]+s; n//=26
        if not n: return s
def candidates_ms(lattice=False):
    return sorted({int(k*15.625) for k in range(64)}) if lattice else range(1000)
def search(tempdir_url, pdf, kmax=64, lattice=True, a_range=range(17576)):
    """tempdir_url e.g. 'file:///C:/DOCUME~1/Owner/LOCALS~1/Temp' (no trailing slash)."""
    want, date, sec = PDFS[pdf]; want=bytes.fromhex(want); tail=info(date)
    for a in a_range:
        for k in range(1,kmax+1):
            url=('%s/sv%s.tmp/sv%s.tmp'%(tempdir_url,b26(a),b26((a+k)%17576))).encode('utf-16-le')+tail
            for s in (sec, sec+1):
                for ms in candidates_ms(lattice):
                    if hashlib.md5(struct.pack('<II',s,ms*1000000)+url).digest()==want:
                        return (a,k,s,ms)
    return None
if __name__=='__main__':
    # layout self-test only (tiny range); a real search belongs on the box/GPU
    print(info(PDFS['draft_2008-10-03'][1]))
    print(search(sys.argv[1] if len(sys.argv)>1 else 'file:///C:/DOCUME~1/Owner/LOCALS~1/Temp','draft_2008-10-03',kmax=2,a_range=range(3)))
