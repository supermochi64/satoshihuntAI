/* PDF /ID oracle search for OpenOffice.org 2.4 exports (CPU, OpenMP).
   /ID = MD5( Seconds(u32 LE) || Nanosec(u32 LE) || URL as UTF-16LE || info )            (vcl/source/gdi/pdfwriter_impl.cxx, setDocInfo, OOH680_m17 lines 1694-1699)
   URL  = <tempdir>/sv<a>.tmp/sv<b>.tmp       a, b written in radix 26 (digits 0-9 a-p, no padding), b = (a + k) mod 17576     (unotools tempfile.cxx)
   info = "FEFF"+hex(UTF-16BE "Writer") + "FEFF"+hex(UTF-16BE "OpenOffice.org 2.4") + CreationDate string
   Windows: Nanosec = milliseconds * 1e6 (GetSystemTime).  The second system-time call may fall in the next second.
   usage: pdfid_search IDHEX "D:20081003134958-07'00'" UTCSEC KMAX MSMODE < tempdirs.txt
          MSMODE: 64 = only the 1/64 s tick lattice, 1000 = every millisecond
          stdin: one temp-directory URL per line, e.g. file:///C:/DOCUME~1/Owner/LOCALS~1/Temp   (no trailing slash)
   prints HIT lines; exit code 0.   build: gcc -O3 -march=native -fopenmp -o pdfid_search pdfid_search.c */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <omp.h>

static const uint32_t Kc[64] = {
0xd76aa478,0xe8c7b756,0x242070db,0xc1bdceee,0xf57c0faf,0x4787c62a,0xa8304613,0xfd469501,0x698098d8,0x8b44f7af,0xffff5bb1,0x895cd7be,0x6b901122,0xfd987193,0xa679438e,0x49b40821,
0xf61e2562,0xc040b340,0x265e5a51,0xe9b6c7aa,0xd62f105d,0x02441453,0xd8a1e681,0xe7d3fbc8,0x21e1cde6,0xc33707d6,0xf4d50d87,0x455a14ed,0xa9e3e905,0xfcefa3f8,0x676f02d9,0x8d2a4c8a,
0xfffa3942,0x8771f681,0x6d9d6122,0xfde5380c,0xa4beea44,0x4bdecfa9,0xf6bb4b60,0xbebfbc70,0x289b7ec6,0xeaa127fa,0xd4ef3085,0x04881d05,0xd9d4d039,0xe6db99e5,0x1fa27cf8,0xc4ac5665,
0xf4292244,0x432aff97,0xab9423a7,0xfc93a039,0x655b59c3,0x8f0ccc92,0xffeff47d,0x85845dd1,0x6fa87e4f,0xfe2ce6e0,0xa3014314,0x4e0811a1,0xf7537e82,0xbd3af235,0x2ad7d2bb,0xeb86d391};
static const int Sh[64] = {7,12,17,22,7,12,17,22,7,12,17,22,7,12,17,22,5,9,14,20,5,9,14,20,5,9,14,20,5,9,14,20,4,11,16,23,4,11,16,23,4,11,16,23,4,11,16,23,6,10,15,21,6,10,15,21,6,10,15,21,6,10,15,21};

static inline void md5_block(uint32_t st[4], const unsigned char *p) {
    uint32_t M[16]; memcpy(M, p, 64);
    uint32_t a = st[0], b = st[1], c = st[2], d = st[3];
    for (int i = 0; i < 64; i++) {
        uint32_t f; int g;
        if (i < 16) { f = (b & c) | (~b & d); g = i; }
        else if (i < 32) { f = (d & b) | (~d & c); g = (5 * i + 1) & 15; }
        else if (i < 48) { f = b ^ c ^ d; g = (3 * i + 5) & 15; }
        else { f = c ^ (b | ~d); g = (7 * i) & 15; }
        uint32_t t = d; d = c; c = b; uint32_t x = a + f + Kc[i] + M[g]; b = b + ((x << Sh[i]) | (x >> (32 - Sh[i]))); a = t;
    }
    st[0] += a; st[1] += b; st[2] += c; st[3] += d;
}
static void md5_full(const unsigned char *msg, size_t len, unsigned char out[16]) {
    uint32_t st[4] = {0x67452301, 0xefcdab89, 0x98badcfe, 0x10325476}; unsigned char buf[1024]; size_t n = len;
    memcpy(buf, msg, len); buf[n++] = 0x80; while (n % 64 != 56) buf[n++] = 0; uint64_t bits = (uint64_t)len * 8; memcpy(buf + n, &bits, 8); n += 8;
    for (size_t i = 0; i < n; i += 64) md5_block(st, buf + i);
    memcpy(out, st, 16);
}
static int b26(unsigned v, char *o) { const char *d = "0123456789abcdefghijklmnop"; char t[8]; int n = 0; do { t[n++] = d[v % 26]; v /= 26; } while (v); for (int i = 0; i < n; i++) o[i] = t[n - 1 - i]; return n; }
static int u16(const char *s, int n, unsigned char *o) { for (int i = 0; i < n; i++) { o[2 * i] = (unsigned char)s[i]; o[2 * i + 1] = 0; } return 2 * n; }

int main(int argc, char **argv) {
    if (argc < 6) { fprintf(stderr, "usage: %s IDHEX CREATIONDATE UTCSEC KMAX MSMODE < dirs\n", argv[0]); return 2; }
    unsigned char want[16]; for (int i = 0; i < 16; i++) { unsigned v; sscanf(argv[1] + 2 * i, "%2x", &v); want[i] = (unsigned char)v; }
    const char *date = argv[2]; uint32_t sec0 = (uint32_t)strtoul(argv[3], 0, 10); int kmax = atoi(argv[4]); int msmode = atoi(argv[5]);
    char info[512]; int il = 0; const char *cr = "Writer", *pr = "OpenOffice.org 2.4";
    il += sprintf(info + il, "FEFF"); for (const char *p = cr; *p; p++) il += sprintf(info + il, "%04X", (unsigned)*p);
    il += sprintf(info + il, "FEFF"); for (const char *p = pr; *p; p++) il += sprintf(info + il, "%04X", (unsigned)*p);
    il += sprintf(info + il, "%s", date);
    if (getenv("SELFTEST")) {                       /* hash of a known input, to compare with the Python reference */
        unsigned char m[1024], o[16]; int n = 0; uint32_t s = sec0, ns = 250 * 1000000u; memcpy(m, &s, 4); memcpy(m + 4, &ns, 4); n = 8;
        const char *u = "file:///C:/DOCUME~1/Owner/LOCALS~1/Temp/sv1a.tmp/sv1c.tmp"; n += u16(u, (int)strlen(u), m + n); memcpy(m + n, info, il); n += il; md5_full(m, n, o);
        for (int i = 0; i < 16; i++) printf("%02X", o[i]); printf("  info=%s\n", info); return 0;
    }
    int nms = msmode == 64 ? 64 : 1000; uint32_t msv[1000]; for (int i = 0; i < nms; i++) msv[i] = msmode == 64 ? (uint32_t)(i * 15.625) : (uint32_t)i;
    char line[2048]; long ndir = 0; int found = 0;
    while (fgets(line, sizeof line, stdin)) {
        int dl = (int)strlen(line); while (dl && (line[dl - 1] == '\n' || line[dl - 1] == '\r')) line[--dl] = 0; if (!dl) continue; ndir++;
        char pre[2100]; int pl = sprintf(pre, "%s/sv", line);
        #pragma omp parallel for schedule(dynamic, 64)
        for (int a = 0; a < 17576; a++) {
            unsigned char m[1024]; char as[8], bs[8]; int al = b26((unsigned)a, as);
            for (int k = 1; k <= kmax; k++) {
                int bl = b26((unsigned)((a + k) % 17576), bs); char tail[64]; int tl = 0; memcpy(tail, as, al); tl = al; memcpy(tail + tl, ".tmp/sv", 7); tl += 7; memcpy(tail + tl, bs, bl); tl += bl; memcpy(tail + tl, ".tmp", 4); tl += 4;
                int n = 8; n += u16(pre, pl, m + n); n += u16(tail, tl, m + n); memcpy(m + n, info, il); n += il;
                /* padding once; only the first 8 bytes change below, so blocks 1.. are hashed from a per-time first block */
                size_t tot = n; m[tot++] = 0x80; while (tot % 64 != 56) m[tot++] = 0; uint64_t bits = (uint64_t)n * 8; memcpy(m + tot, &bits, 8); tot += 8;
                for (int ds = 0; ds < 2; ds++) for (int j = 0; j < nms; j++) {
                    uint32_t s = sec0 + ds, ns = msv[j] * 1000000u; memcpy(m, &s, 4); memcpy(m + 4, &ns, 4);
                    uint32_t st[4] = {0x67452301, 0xefcdab89, 0x98badcfe, 0x10325476};
                    for (size_t i = 0; i < tot; i += 64) md5_block(st, m + i);
                    if (memcmp(st, want, 16) == 0) {
                        #pragma omp critical
                        { printf("HIT dir=%s a=%.*s b=%.*s k=%d sec=%u ms=%u\n", line, al, as, bl, bs, k, s, msv[j]); fflush(stdout); found = 1; }
                    }
                }
            }
        }
        if (ndir % 20 == 0) { fprintf(stderr, "dirs done %ld\n", ndir); }
    }
    fprintf(stderr, "searched %ld directories, hit=%d\n", ndir, found); return 0;
}
