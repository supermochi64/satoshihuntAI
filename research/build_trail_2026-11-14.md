# Build-trail follow-up, 14 November 2026

Script `analysis/scripts/83_build_trail_evidence.py` scans dated 2007–2008
messages from the collected OpenSSL, Boost, Berkeley-named and MinGW Gmane
JSONL shards. Processing runs on the box. Results are copied locally to
`analysis/results/build_trail/` with article numbers and source paths.

The initial run examined 10,245 dated messages and retained 35 matches:
zero `ERR_load_RSA_strings`, three `e_gmp.c`, three no-RSA references,
28 VC6 references, and one apparent MinGW configuration hit.

Inspection of the OpenSSL matches found BSD build transcripts, certificate
file-pointer API changes, and a June 2008 report about guards across RSA,
DSA and DH files. These do not reproduce Satoshi's specific two-file patch.
They establish generic contemporary problems, not an authorship link.

The apparent Berkeley DB hit was actually a MinGW manpage naming option,
`--enable-mingw-manpage-transform`. The pattern was tightened to require
the exact option. The corrected run should report zero hits for that option.

This is a bounded negative result: only messages present in these collected
shards and successfully parsed as 2007–2008 are covered. Quoted material is
retained and must be distinguished from an author's own report. No new
person-level best fit has been established. Boost matches still need
thread-level inspection against the existing section-E leads.

## Expanded coverage

The separate `corpus/population/toolchain/` directory was absent on the box.
It was synchronized from the workstation (19,562,961 source bytes) and added
to script 83. The expanded run examines 13,706 dated messages and retains
42 matches: zero RSA-stub references, three GMP-source references, three
no-RSA references, 36 VC6 references, and zero exact MinGW-option hits.
Counts are message records, not deduplicated threads or independent authors.
This corrects the narrower initial coverage; the eight additional VC6
matches still require inspection before making any lead-level conclusion.

## Original thread recovered

Preserved the November 2008 Boost.Users index and eight original messages
42353, 42354, 42356, 42368, 42609, 42627, 42628 and 42639. The initiating
author is Henry Gbedemah, asking about Boost 1.37 DateTime and VC6 without
giving a specific compiler error. Steven Watanabe explains VC6 is no longer
supported. Patrick Loney recommends an older release; Adam Merz supplies
its download link. Andrew Wan's later reports concern Boost.Test 1.32 and
workspace selection. These are distinct technical roles, not four reports
of Satoshi's exact problem. The master register now reflects this.

The eight newly extracted local messages were three release announcements,
a serialization question, a brief compiler recommendation, an unordered-map
test, and two Patrick Loney messages. None supplied Satoshi's custom toolkit.
Original HTML and SHA-256 provenance are retained in
`corpus/population/build_trail_sources/manifest.jsonl`.

## Chronology correction from newly acquired sources

Beman Dawes announced Boost 1.37.0 beta 1 on 23 October 2008 at
08:55:15 (archive timestamp; timezone not established here), stating that
it was available on SourceForge. Original:
https://listarchives.boost.org/boost-users/2008/10/41591.php
Local copy: `corpus/population/boost_build_window_2008/2008_10_41591.html`.

Consequently the final-release date of 3 November cannot, by itself,
place Satoshi's failed 1.37/VC6 experiment after that date. His readme
does not identify final versus beta/development code. This does not prove
he used the beta; it removes an unjustified strict lower bound. The
handover compiler paragraph has been corrected. Earlier log statements
using the final release as a hard dating constraint are superseded here.

The selected October–December original-archive expansion is being
collected by script 85, with searchable body extraction in script 86.
CodeGuru ordinary thread requests returned HTTP 403 on three attempts;
script 87 preserves these failures without treating cached search text
as acquired source pages.

The expanded archive resolves 133 selected message URLs. Script 85 is
resumable from existing downloaded pages; script 86 is scheduled to run
after the active download exits. Its summary reports missing body markers
and exact identifier counts, including quotations. The December Regex
report (43114, reply 43116) was inspected: ambiguous `memset` overloads
are identified in the reply as a VC6 compiler bug. It supplies no match
to Satoshi's specific build problem. This confirms the technical basis
for treating that thread as generic context, independent of dialect guesses.
