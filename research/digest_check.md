# Fact-check report: `research/maestro_digest.md` and `research/karimi_digest.md` vs. source papers

**Date:** 2026-12-16
**Scope:** independent verification of facts that will be quoted in the review PPT/README. Only this file was written; no other repo file was modified and no git commands were run.

**Sources checked**
- MAESTRO: `papers/maestro_micro2019_arxiv1805.02566.pdf` (15 pages, arXiv:1805.02566v6, 11 May 2020) + `papers/maestro_text.txt`. Published version metadata checked via Crossref (`api.crossref.org/works/10.1145/3352460.3358252`).
- Karimi: `papers/karimi_approx_mult_arxiv2107.11881.pdf` (21 pages) + `papers/karimi_text.txt`. arXiv metadata checked via the arXiv API.

**Method**
- Full text of both papers read; the eight MAESTRO pages containing the quoted figures/tables (pp. 4, 5, 7, 8, 10, 11, 13) and the relevant Karimi pages (pp. 4, 5, 7, 9–13, 15, 16, 18) were rendered with PyMuPDF and inspected as images where the text dump was ambiguous or garbled.
- MAESTRO Fig. 6(b)/(d), Table 1/2/3/5, Fig. 5, Fig. 9, Fig. 13(a)/(b)/(c) were read from rendered pages (clips at up to 500 dpi for Fig. 6).
- Karimi Fig. 2(b), Fig. 8(d), Fig. 10(f) were decoded from the PDF vector primitives (dots, boxes, precise bars, carry arrows, colours) with point-in-polygon tests; Table 1 and Table 6 NED/MED values were re-derived with an independent Python model of the Fig. 2(b) netlist; all Table 3/4 arithmetic (PDP, PDAP, PDAEP, NED, percentages) was recomputed; Design #1 and Design #2 netlists were simulated exhaustively over all 65,536 input pairs.

**Bottom line**
- Every headline number quoted in the task from the two digests matches the source paper (status OK), with the following exceptions and caveats:
  1. **DIGEST WRONG (MAESTRO, one cell):** `maestro_digest.md` §2.5 Fig. 6(d) Output Activation table gives `X'=1` for PE3–PE5 (Cluster 1) at Time step 1; the figure prints **`X'=2`**.
  2. **DIGEST WRONG (Karimi, overstatement):** `karimi_digest.md` §4.4 claims the choice of which partial product of a column is routed to which slot does not matter. Exhaustive simulation of the digest's (figure-accurate) Design #1/#2 netlists shows MED/ER **do** depend on that routing; the Table 4 values (297.9 / 66.9 % and 409.7 / 94.5 %) are not reproduced from the netlists alone with an arbitrary within-column PP assignment.
  3. All three MAESTRO inconsistencies flagged by the digest (1029–4116× vs. 10 ms/7.2–28.8 h; 2.5M valid vs. Fig. 13(c) sum; YR-P DSE rate arithmetic) are **confirmed** as paper-internal inconsistencies with the exact arithmetic given below.
  4. The Karimi ED-sign conflict (Table 1 negative vs. Eq. (3)) and the MAESTRO Table 3 caption citation typos flagged by the digests are confirmed.

---

## A. MAESTRO — fact table

Status values: OK / DIGEST WRONG / PAPER INCONSISTENT / UNCLEAR. "Paper value" includes the page/figure where it was verified.

| # | Fact | Digest value | Paper value | Status |
|---|---|---|---|---|
| A1 | Title | "Understanding Reuse, Performance, and Hardware Cost of DNN Dataflows: A Data-Centric Approach Using MAESTRO" | Same (p. 1; PDF metadata; Crossref) | OK |
| A2 | Authors | Hyoukjun Kwon, Prasanth Chatarasi, Michael Pellauer, Angshuman Parashar, Vivek Sarkar, Tushar Krishna | Same (p. 1) | OK |
| A3 | Venue | MICRO-52, 52nd IEEE/ACM Int. Symp. on Microarchitecture, Oct 12–16 2019, Columbus, OH, USA | Same (p. 1 header/footer) | OK |
| A4 | DOI | 10.1145/3352460.3358252 | Same (p. 1) | OK |
| A5 | Pages | Digest says "15 pages"; page range 754–768 is not stated in the digest | Crossref: pp. 754–768, Proc. MICRO '52, 2019-10-12 | OK (range verified externally; add 754–768 to citation, digest omission is not an error) |
| A6 | arXiv | arXiv:1805.02566v6 [cs.DC], 11 May 2020; PDF created 2020-05-12 | p. 1 left margin "arXiv:1805.02566v6 [cs.DC] 11 May 2020"; PDF metadata creation 2020-05-12 | OK |
| A7 | "90–95% accuracy" | Attributed to Intro (p. 2), quoted | Intro §1, p. 2: "within 90-95% accuracy of actual open-source RTL [24]" | OK (quote is in the Introduction, **not** the abstract; digest attribution is correct) |
| A8 | "1029–4116× faster (10 ms vs. 7.2–28.8 h)" | Intro (p. 2) quote; arithmetic flagged | p. 2: "1029-4116× faster (10ms to run MAESTRO versus 7.2-28.8 hours … Xeon E5-2699 … 64GB)" | OK (quote); PAPER INCONSISTENT (see D1) |
| A9 | Abstract: 480M designs, 2.5M valid, 0.17M/s | p. 1 quote | Abstract p. 1: "searches across 480M designs to identify 2.5M valid designs at an average rate of 0.17M designs per second" | OK (quote); PAPER INCONSISTENT on 2.5M (see D2) |
| A10 | NVDLA-like: KC-P / VGG16 CONV11; 2.16× power; 10.6× more SRAM; 80% the PEs; 65% EDP improvement; 62% throughput | Intro (p. 2) quote | p. 2 verbatim; no formulas/definitions given | OK (paper-reported; "62% throughput" ambiguous; Fig. 13 cross/star read-off: throughput ≈52 vs ≈133 MAC/cycle, normalized energy ≈1.2 vs ≈9.3) |
| A11 | Validation 3.9% absolute error (MAERI/Eyeriss) | §4.5 quote | p. 10 §4.5 verbatim; MAERI 64 PEs, Eyeriss 168 PEs (Fig. 9 caption); footnote 1 verbatim | OK |
| A12 | 5.8× / 15.17× early-layer reuse; <11% late-layer difference; adaptive 37% runtime / 10% energy reduction | p. 12 quotes | p. 12 verbatim | OK |
| A13 | Table 3 five dataflows: C-P, X-P, YX-P, YR-P, KC-P, directive lists | Transcribed in §5.2 | p. 10 Table 3 (rendered page): all 5 directive lists match line-by-line, incl. `TemporalMap (8+Sz(S)-1,8) X`, `Cluster(8)`, `Cluster(Sz(R))`, `Cluster(64)`, `TemporalMap (64,64) C` | OK |
| A14 | Table 3 caption/row typos | Flags caption "CK-P" and refs [15]/[11] vs row [14]/[10] | p. 10: caption says "YX-P, YR-P, and CK-P … Shidiannao [15], Eyeriss [11], and NVDLA [1]"; rows say "Motivated by Shi-diannao [14]" and "Motivated by Eyeriss [10]" | OK (paper typos confirmed) |
| A15 | Table 1 reuse classification (spatial 4 rows + temporal 12 rows, check marks, Multicast/Reduction) | Transcribed in §2.6 | p. 7 Table 1 rendered: identical for all 4 spatial and 12 temporal rows | OK |
| A16 | Table 2 HW implementation choices (4 rows) | Transcribed in §2.6 | p. 7 Table 2 rendered: Fanout/Store-and-Fwd, Fanin/Reduce-and-Fwd, Multiple reads from a buffer, Multiple read-modify-write to a buffer | OK |
| A17 | Fig. 4 example: 1D conv, X'=12, S=6, 3 PEs, 2-level hierarchy (L0+L1), 72 MACs / 4 steps | §2.2 text + "derived sanity arithmetic" | p. 4 Fig. 4(a)/(b)/(c): X'<12, s<6, 3 PEs (Cluster(NumPEs=3)), 2-level hierarchy stated; 72 MACs and 4 time steps are digest derivations: 4 steps × 3 PEs × 6 MACs/PE = 72 = 12×6 (arith. correct) | OK |
| A18 | Fig. 4(e) per-PE mapping table | Time step 0: x'={0,1},{2,3},{4,5}, s={0,1,2}; Time step 1: same x' sets, s={3,4,5} | p. 4 Fig. 4(e) rendered: identical | OK (as printed; Time step 1 repeats the X' sets) |
| A19 | Fig. 5 six dataflows A–F: directives, temporal/spatial reuse text, informal names | §2.3 table | p. 5 Fig. 5 rendered: all six mappings, both reuse rows and names (Output-Stationary; Weight Stationary; Collaborative Output-Stationary; Collaborative Weight-Stationary; Tiled Collaborative Weight-Stationary; Clustered Tiled Collaborative Weight-Stationary) match | OK |
| A20 | Fig. 6(b) directives and gray/asterisk annotations | 14 directives, `Cluster(3, L)` non-gray, gray = upper R,S; inner N, X, S; asterisks on 4 directives | p. 8 Fig. 6(b) (300–500 dpi crop): identical | OK |
| A21 | Fig. 6(d) mapping tables (input, weight, output; PE0–PE5; t=0/1) | Input: PE0 Y=0, PE1 Y=1, PE2 Y=2, PE3 Y=1, PE4 Y=2, PE5 Y=3; X=0–2 (t0), 1–3 (t1). Weight: K=0–1, C=0–2, R=0/1/2 per PE, S=0–2. Output: C0 Y'=0, X'=0 (t0) / 1 (t1); C1 Y'=1, X'=0 (t0) / **1** (t1) | p. 8 Fig. 6(d) (high-res crop): Input and Weight rows identical; Output C0: X'=0 (t0), X'=1 (t1); Output C1: X'=0 (t0), **X'=2 (t1)** | **DIGEST WRONG** (one cell; see C1) |
| A22 | Fig. 8 pseudocode (Fig. 8, p. 9) | Transcribed; flags `cluster_ingress_traffic = GetNumPSums(...)` and `egress_delay = GetDelay(cluster_output_traffic, …)` | p. 9: identical logic; paper has "upsteream/downsteream" spelling (digest normalizes) and the two flagged name mismatches; `stats.num_macs += num_psums * num_active_clusters * num_case_occurrences`; 2×Max buffer formulas | OK |
| A23 | Fig. 9 runtime validation: MAERI/VGG16 C1–C13, 64 PEs; Eyeriss/AlexNet C1–C5, 168 PEs; 3.9% | §5.1 + approximate bar read-offs | p. 10 Fig. 9 rendered: same series/colours/axes (0–150M+; 0–8M); bar values are labelled read-offs | OK (read-offs approximate by nature) |
| A24 | Fig. 13(c) DSE statistics table | Valid 175,861 / 260,028 / 319,268 / 115,209; Explored 3,936,256 / 251,920,384 / 3,555,328 / 227,540,992; Time 12.20 / 18.29 / 23.68 / 8.22 min; Rate 5377.40 / 229561.13 / 3239.77 / 461356.43 | p. 13 Fig. 13(c) rendered: identical (order KC-P CONV2, KC-P CONV11, YR-P CONV2, YR-P CONV11) | OK |
| A25 | Fig. 13(c) sums / mean rate / YR-P rate flags | Explored sum ≈487M (≈480M); valid sum ≈0.87M (≠2.5M); mean printed rate 174,883.7/s ≈0.175M/s; YR-P CONV2 rate 3,555,328/(23.68×60)=2,502/s ≠ 3,239.77; 3,239.77 = 3,555,328/(18.29×60) | Recomputed: explored sum 486,952,960; valid sum 870,366; mean 174,883.68/s; YR-P CONV2 2,502.34/s; printed 3,239.77/s matches 18.29 min | OK (flags confirmed; paper inconsistent, see D2–D3) |
| A26 | Text "3.3K to 0.46M designs per second" | Digest calls printed min/max rates (3,239.77, 461,356.43) "consistent with 3.3K to 0.46M" | p. 12 text says "3.3K to 0.46M"; printed minimum rate is 3,239.77/s = 3.24K (and the time-consistent YR-P CONV2 rate is 2,502/s = 2.5K) | Minor paper rounding mismatch; digest's "consistent" is slightly generous (3.24K vs 3.3K) |
| A27 | Table 5 four design points (56 PEs; BW 40/24/40/40; Multicast Yes/Yes/No/Yes; Reduction Yes/Yes/Yes/No; buffer 6.13/6.13/2.26/4.68 KB; throughput 48.6/34.54/33.39/32.05; energy 5.26/5.26/7.56/7.77 ×10⁹) | §5.3 table + header note ("Temporal Reuse Support" over Buffer Size; "No multcast" typo) | p. 13 Table 5 rendered: identical, incl. header placement and spelling | OK |
| A28 | "approximately 47% energy increase" | Digest notes computed +43.7% (no multicast) and +47.7% (no spatial reduction) | p. 12 quote; recomputed 7.56/5.26 = 1.4373, 7.77/5.26 = 1.4772 | OK |
| A29 | DSE quotes: 4 parameters, 28 nm, 3.3K–0.46M, i7-8700k/32 GB/Linux Mint 19, 4 runs simultaneously, <24 min, 0.17M/s, 16 mm²/450 mW | §5.3 quotes | p. 12 verbatim | OK |
| A30 | "No `LoopSize` directive in this paper" | 0 occurrences | 0 occurrences in PDF text (regex, case-insensitive "loop size" also 0) | OK |
| A31 | Fig. 13(a)/(b) axes and star/cross read-offs | Approximate coordinates given | p. 13 (300 dpi crop): KC-P CONV11 star ≈(16, 133), cross ≈(2, 52); YR-P CONV11 star ≈(14, 16), cross ≈(11, 14); YR-P CONV2 star ≈(15.5, 49), cross ≈(11, 13) — all consistent | OK as labelled read-offs; tiny nit: KC-P CONV2 normalized-energy axis runs 0–9 (ticks 1–9), digest says "0–~7" |
| A32 | Section/page structure | §1.2 page map | pp. 1–15 checked; only slip: digest puts "start of 2.2" on p. 2, while the §2.2 heading is on p. 3 (p. 2 ends inside §2.1) | Minor note (not a quoted fact) |

---

## B. Karimi — fact table

| # | Fact | Digest value | Paper value | Status |
|---|---|---|---|---|
| B1 | Journal citation | F. Karimi, R. F. Mirzaee, A. Fakeri-Tabrizi, A. Roohi, Wiley IJCTA 51(7):3454–3479, July 2023, DOI 10.1002/cta.3613 | p. 1 and p. 21: identical (author names: Fereshteh Karimi, Reza Faghih Mirzaee, Ali Fakeri-Tabrizi, Arman Roohi) | OK |
| B2 | arXiv version | arXiv:2107.11881, 21 pages | PDF has 21 pages; the ID is **not printed** in the PDF (not on p. 1 or in metadata); arXiv API: 2107.11881 is this work (v3 title "Ultra-Fast, High-Performance 8x8 Approximate Multipliers by a New Multicolumn 3,3:2 Inexact Compressor and its Derivatives", abstract matches) | OK (ID from filename + arXiv API; arXiv title differs from PDF/published title) |
| B3 | Affiliations, keywords, declarations | §1.1 | p. 1: identical | OK |
| B4 | Abstract claims | multicolumn 3,3:2; three PPs from each of two adjacent columns; two stages, "one fewer stage"; Synopsys DC 45 nm; nearly 11.11% higher speed; image sharpening; error-pattern claim | p. 1 abstract: identical | OK |
| B5 | Section/equation structure | §§I–V, App. I (Table 6, p. 18), App. II (Figs. 14–18, p. 19), refs [1]–[45] pp. 19–21; Eqs. (1)–(6) p. 3, (7)–(8) p. 10, (9)–(10) p. 11, (11) p. 13, (12)–(13) p. 13, (14)–(18) pp. 14 | Verified against page headers/equation numbers on pp. 3, 10, 11, 13, 14 | OK |
| B6 | Table 1 headline: 128 patterns; 48 wrong; ED = −2 or −4; NEDC 0.08125; MEDC 0.8125; max error 10 | §3.3 | p. 3 text (48 of 128; ED −2 or −4) + p. 5 Table 1. Re-derived from Fig. 2(b): 48/128 = 3/8 wrong; \|ED\|=2 for 44/128, \|ED\|=4 for 4/128; MEDC = (2·44+4·4)/128 = 104/128 = 13/16 = 0.8125; max(error) = 3·1+3·2+1 = 10; NEDC = 0.8125/10 = 13/160 = 0.08125 | OK |
| B7 | ED sign | Digest flags that Table 1 prints negative ED while Eq. (3) defines ED = exact − inexact | Eq. (3) p. 3: ED = Output_exact − Output_inexact; Table 1 prints −2/−4 (= inexact − exact); all errors are underestimates | OK (digest flag correct); PAPER INCONSISTENT (sign only) |
| B8 | Table 1 row-by-row transcription (32 grouped rows, ✓/✗ marks, ED, P(row), exact/inexact values) | §3.2 table | p. 5 Table 1 rendered: all 32 rows match (bits, marks, ED, P(row)); netlist re-derivation matches every row | OK |
| B9 | Table 2: (3,3:2) New NED 0.08125, FOM1 0.482, FOM2 4.743; other 9 rows | §2.3 table | p. 7 Table 2 rendered: all ten rows identical; FOM2 4.743 is indeed the highest in the table; FOM1 ranking statement matches text p. 5 | OK |
| B10 | Table 3: Dadda 1.26 ns / 576.08+6.25 µW / 1040 µm² / 733 fJ / 763.07; 6:2 1.37 / 662.80+6.63 / 1112 / 917 / 1019.8; D1 0.85 / 369.13+4.77 / 786 / 318 / 249.82; D2 0.80 / 226.35+2.96 / 492 / 183 / 90.22 | §5.1 table | p. 13 Table 3 rendered: identical | OK |
| B11 | Derived comparisons: D1 vs Dadda delay −32.5%, power −35.8%, area −24.4%, PDP −56.6%, PDAP −67.3%; D2 vs Dadda −36.5% / −60.6% / −52.7%, PDP −75.0%, PDAP −88.2%; D2 vs 6:2 −41.6% / −65.7% / −55.8% | §5.1 | Recomputed: −32.54/−35.79/−24.42/−56.62/−67.26; −36.51/−60.62/−52.69/−75.03/−88.18; −41.61/−65.75/−55.76 | OK |
| B12 | Paper text percentages: 36.5% faster, 60.6% less power, 52.7% less area; 11.11% speed; 9.7% smaller area; 10.9% PDAP; 86.34% lower PDAP than [19] | §5.3 | p. 12 (first five) and p. 17 (86.34%); recomputed 11.111%, 9.725%, 10.947%, 86.338% | OK |
| B13 | Table 4 D1: MED 297.9, NED 4.58e-3, ER 66.9%, 0.85 ns, 369.13+4.77 µW, 786 µm², 318 fJ, 249.82, 74.43; D2: 409.7, 6.30e-3, 94.5%, 0.80 ns, 226.35+2.96 µW, 492 µm², 183 fJ, 90.22, 36.96 | §5.2 table | p. 13 Table 4 rendered: identical; MED/65025 = 4.581e-3 and 6.301e-3 | OK |
| B14 | Table 4 prior-design rows [13]–[21], boldface best-per-column | §5.2 table | p. 13 rendered: all values and boldface identical (bold: D2 delay 0.80, D2 area 492, D2 PDAP 90.22, [14] leakage 2.95, [19] MED/NED/ER/PDAEP, [21] dynamic 149.61, [21] PDP 169) | OK; note [19] NED cell is literally printed "2.61×10^-3" inside a column headed "NED* ×10^-3" (actual NED = 2.61×10⁻⁶ = 0.17/65025); digest reproduces the print and computes the right value |
| B15 | Table 5: D1 0.946871 / 28.29; D2 0.892929 / 22.47; [13] 0.943720 / 31.86; [14] 0.039266 / 7.38; [15] 1×10⁻⁶ / 6.69; [16] 0.910600 / 24.96; [17] 0.918917 / 30.51; [18] 0.984473 / 35.95; [19] 0.999428 / 60.9; [20] 0.159800 / 7.84; [21] 0.487409 / 10.28 (SSIM / PSNR) | §6.2 table | p. 15 Table 5 rendered: identical | OK |
| B16 | Table 6 derived compressor NEDC: 0.08125, 0.0555, 0.03125, 0.10156, 0.07143, 0.13542, 0.1, 0.0625 | §3.4 table (plus re-derived wrong counts, MEDC, max err, FOM1, FOM2) | p. 18 Table 6 text: NEDC and FOM1/FOM2 identical. Re-derived with generic model: 13/160, 1/18 (=0.05556, printed 0.0555), 1/32, 13/128, 1/14, 13/96, 1/10, 1/16; wrong counts 48/128, 16/64, 4/32, 24/64, 8/32, 12/32, 4/16, 1/8; MEDC 13/16, 1/2, 1/4, 13/16, 1/2, 13/16, 1/2, 1/4; max err 10, 9, 8, 8, 7, 6, 5, 4; \|ED\| sets as digest states (all one-sided underestimates) | OK |
| B17 | PDAP/PDAEP normalization: PDAP[×10⁻³⁰] = PDP[fJ]×Area[µm²]/1000; PDAEP[×10⁻³³] = PDAP[×10⁻³⁰]×MED/1000; unit label 10⁶ smaller than physical | §2.2 | Recomputed on all Table 3/4 rows: PDAP formula holds within 0.08%, PDAEP within 0.23% (differences consistent with unrounded PDP/area); e.g. D1 249.82×297.9/1000 = 74.42 vs 74.43; D2 90.22×409.7/1000 = 36.96 | OK numerically; refinement: the 10⁶ factor applies to PDAP (physical = PDP·Area×10⁻²⁷ J·m²). For PDAEP the tabulated number is 10¹² of physical expressed in the stated ×10⁻³³ J·m² unit (i.e. label off by 10¹² there) — digest's "10⁶" statement covers PDAP only |
| B18 | G matrix, S = I + 1.5(I − B), B(x,y) = (1/273)ΣΣG(i+3,j+3)·I(x−i,y−j) | §6.1 | p. 13–14 Eqs. (12)–(14): identical; kernel row sums 17, 66, 107, 66, 17 → total 273 | OK |
| B19 | Image set: six colour images 384×284, Local Image Sharpness Database [41, 42] | §6.1 | p. 13: "six colored images with 384×284 pixels in size"; refs [41] (Vu et al.) and [42] (LIS database URL) | OK |
| B20 | Fig. 2(b) netlist: FA on 3 b-inputs (2^{k+1}) → sum + Cout (2^{k+2}); FA on 3 a-inputs (2^k) → sum + carry; HA(sum, Cin) → Sum + h; OR3(s_b, c_a, h) → Carry | §3.1 | p. 4 Fig. 2(b) high-res crop: identical; reproduces all 32 Table 1 rows | OK |
| B21 | Design #1 = Fig. 8(d) and Design #2 = Fig. 10(f) bit-level netlists (§4.4/§4.5): box contents (1,2:2 / 3,3:2 / 3,2:2 / 1,3:2), helper HA@3, exact 4:2 chain at cols 10–13 (E3 3 PPs, E4 FA@13), Stage-2 boxes at (2,1),(4,3),(6,5),(8,7) with cascaded Cins, ripple cols 9–14; D2: kept PPs F0–F6, FA@7, boxes (8,7) r0–r1, (10,9) r2–r4, (8,7) r2–r4, (9,8) r5–r7, single Stage-2 3,3:2 box at (8,7) with Cin=0 | §4.4, §4.5 | p. 9 Fig. 8(d) and p. 11 Fig. 10(f) decoded from vector primitives (polygon containment of dots in boxes, precise bars, carry arrows): every box/dot/arrow matches the digest's netlist | OK (topology) |
| B22 | "For RTL implementation it does not matter which physical PP of a column is routed where … only the count per column and the compressor function matter" (and §8.1 "simply assign arbitrary distinct A_i·B_j with i+j=c") | §4.4 | Figures do not specify the PP-to-slot mapping. Exhaustive simulation of the verified D1/D2 netlists (Fig. 2(b) compressor): D1 MED 411.99, NED 6.336e-3, ER 67.04 %; D2 MED 386.58, NED 5.945e-3, ER 96.62 % with a column-order assignment. Across within-column permutations: D1 MED 294–412, ER 63.2–67.0 %; D2 MED 373–451, ER 94.3–96.6 %. Table 4 values (D1 297.9 / 66.9 %; D2 409.7 / 94.5 %) are therefore not reproduced by the netlist alone | **DIGEST WRONG** (overstatement; see C2) |
| B23 | Fig. 9 PDAEP bars ≈235, 143, 97, 74, 94, 90, 88 (min at 4) | §5.4 | p. 10 Fig. 9 rendered: consistent (read-off) | OK (read-off) |
| B24 | Fig. 11 read-offs: MED ≈298, 305, 315, 330, 355, 410, ~520; PDAP monotone decreasing; intersection between k=5 and 6 | §5.4 | p. 12 Fig. 11 rendered and p. 10 text ("Their intersection, which stands in between five and six"): consistent | OK (read-off) |
| B25 | Heatmaps: 256×256 \|ED(i,j)\| matrix, colour scale 0 → 5000 → >10000, darker = larger error; panels (a) D1, (b) D2, (c)–(k) [13]–[21] | §6.3 | p. 16 Fig. 13 rendered: identical caption order and scale | OK |
| B26 | Implementation conditions: structural VHDL, Synopsys DC, 45 nm, 1 V; frequency/activity/wireload/library not stated | §5.1 | p. 12 text confirms VHDL/DC/45 nm/1 V; those constraints are not stated | OK |

---

## C. Digest errors — exact corrections

### C1. `research/maestro_digest.md`, §2.5 Fig. 6(d) Output table (lines 241–242)
- Digest (line 242): `| | PE3, PE4, PE5 (C1) | N=0, K=0–1, Y'=1, X'=0 | N=0, K=0–1, Y'=1, X'=1 |`
- Paper (p. 8, Fig. 6(d), Output Activation table, high-res crop): Time step 0: PE0–PE2 `N=0, K=0–1, Y'=0, X'=0`; PE3–PE5 `N=0, K=0–1, Y'=1, X'=0`. Time step 1: PE0–PE2 `N=0, K=0–1, Y'=0, X'=1`; PE3–PE5 `N=0, K=0–1, Y'=1, X'=2`.
- **Correction:** change the last cell of line 242 to `N=0, K=0–1, Y'=1, X'=2`. (All other cells of the Fig. 6(d) table, the input and weight tables, and the directive list are correct. Note this is a typo in the digest, not in the paper; the `X'=2` offset is also what the skew of `TemporalMap(3,1) X` implies per cluster.)

### C2. `research/karimi_digest.md`, §4.4 (lines 223–225; echoed in §4.4 line 259, §8.1 line 399, §8.2)
- Digest: "for RTL implementation it does not matter which physical PP of a column is routed where because all PPs in a column are equivalent — only the count per column and the compressor function matter!" and "simplest is to assign arbitrary distinct A_i·B_j with i+j=c to each consumer slot."
- This is true for the *local* function of one compressor box (it depends only on the number of ones entering it), but it is **not** true for the multiplier's error metrics: PPs in different columns share operand bits, so routing a column's PPs to different boxes changes the joint statistics and hence the product error. Exhaustive simulation over all 65,536 pairs of the digest's netlists (which match Fig. 8(d) and Fig. 10(f) dot-for-dot and arrow-for-arrow) gives:
  - column-order assignment: D1 MED 411.99, NED 6.336×10⁻³, ER 67.04 %; D2 MED 386.58, NED 5.945×10⁻³, ER 96.62 %;
  - five random within-column permutations: D1 MED 294.10–336.30, ER 63.15–64.37 %; D2 MED 372.98–412.38, ER 95.60–95.72 %;
  - natural orderings (PPs sorted by operand index): D1 MED 351.20, ER 66.58 %, D2 MED 424.66, ER 94.45 % (i-ordered); D1 MED 341.31, ER 65.58 %, D2 MED 408.23, ER 94.29 % (sorted by |i−j| descending).
  - Paper Table 4: D1 MED 297.9, NED 4.58×10⁻³, ER 66.9 %; D2 MED 409.7, NED 6.30×10⁻³, ER 94.5 %.
- **Correction / recommended wording:** replace the claim with: "The compressor box output depends only on the count of ones in its inputs, but the assignment of the column's PPs (a_i·b_j, i+j=c) to the figure's dots is not error-neutral; the paper does not specify this mapping. Fix one explicit mapping (e.g. dot (c,r) ↔ a_i·b_j in a declared row order) and check the resulting MED/ER against Table 4 (D1 297.9 / 66.9 %; D2 409.7 / 94.5 %); the digest's Table 4 'golden' values are paper-printed and were not reproducible from the netlists with an arbitrary assignment (measured D1 412.0/67.0 %, D2 386.6/96.6 % for one column-order assignment)." The topology transcription itself (§4.4/§4.5) is verified correct.

---

## D. Paper-internal inconsistencies and quirks (confirmed)

| # | Item | Computed evidence | Status |
|---|---|---|---|
| D1 | MAESTRO speedup vs. MAESTRO runtime | 7.2–28.8 h = 25,920–103,680 s; 25,920/1029 = 25.19 s and 103,680/4116 = 25.19 s, i.e. both speedups imply ≈25.2 s MAESTRO time, not 10 ms. With 10 ms the speedups would be 2.592×10⁶ and 1.0368×10⁷. | PAPER INCONSISTENT; digest flag correct (§5.1/§5.4 item 1) |
| D2 | MAESTRO "2.5M valid designs" vs. Fig. 13(c) | Fig. 13(c) valid counts: 175,861 + 260,028 + 319,268 + 115,209 = 870,366 (≈0.87M). Explored: 3,936,256 + 251,920,384 + 3,555,328 + 227,540,992 = 486,952,960 (≈487M, consistent with "480M"). Mean printed rate = (5377.40 + 229561.13 + 3239.77 + 461356.43)/4 = 174,883.68/s ≈ 0.175M/s (consistent with "0.17M/s on average"). | PAPER INCONSISTENT (2.5M vs 0.87M); digest flag correct (§5.4 item 2) |
| D3 | MAESTRO YR-P CONV2 DSE rate | 3,555,328 / (23.68×60) = 2,502.34/s, printed 3,239.77/s; 3,555,328 / (18.29×60) = 3,239.77/s (uses CONV11's time 18.29 min). Other three rows match their printed times (5377.40 at 12.20 min; 229561.13 at 18.29 min; 461356.43 at 8.22 min). | PAPER INCONSISTENT; digest flag correct (§5.4 item 3) |
| D4 | MAESTRO "3.3K to 0.46M designs per second" | Printed rates: min 3,239.77/s = 3.24K (max 461,356.43/s = 0.46M). "3.3K" does not match 3.24K exactly (and the time-consistent YR-P CONV2 rate would be 2.50K). | Minor PAPER rounding mismatch; digest's "consistent" is approximate |
| D5 | MAESTRO Table 3 caption | Caption says "CK-P" (for KC-P) and cites YX-P/YR-P as [15]/[11]; rows cite "Shi-diannao [14]" and "Eyeriss [10]". | PAPER TYPO; digest flag correct |
| D6 | MAESTRO Table 5 header/spelling | "Temporal Reuse Support" super-header sits over "Buffer Size (KB)"; "No multcast" is printed as such. | PAPER TYPO/layout; digest flag correct |
| D7 | MAESTRO Fig. 4(e) | Time step 1 prints the same X' sets ({0,1},{2,3},{4,5}) as Time step 0, with s = {3,4,5}. | PAPER FIGURE quirk; digest flag correct |
| D8 | MAESTRO Fig. 6(b) | `Cluster(3, L)` second argument never explained. | PAPER quirk; digest flag correct |
| D9 | MAESTRO Fig. 8 pseudocode | `cluster_ingress_traffic = GetNumPSums(...)`; `egress_delay = GetDelay(cluster_output_traffic, …)` vs `cluster_egress_traffic`; "upsteream/downsteream" spelling. | PAPER typos; digest flag correct |
| D10 | Karimi Table 1 ED sign | Eq. (3) defines ED = exact − inexact; Table 1 prints ED = −2/−4 (inexact − exact); all errors are underestimates (|ED|∈{2,4}; no overestimates). | PAPER INCONSISTENT (sign only); digest flag correct |
| D11 | Karimi Table 4 [19] NED cell | Column header "NED* ×10⁻³", cell printed "2.61×10⁻³"; actual NED = 0.17/65025 = 2.614×10⁻⁶ (the printed cell is in units of 10⁻³). | PAPER formatting quirk; digest value/check correct (4.58, 6.30 etc. are in ×10⁻³ units as headed) |
| D12 | Karimi PDAP/PDAEP units | Physical PDAP = PDP[fJ]·Area[µm²] × 10⁻²⁷ J·m². Paper prints PDAP = PDP·Area/1000 as "×10⁻³⁰ J m²", i.e. the printed number is 10⁻⁶ of the physical value in those units. PDAEP = PDAP·MED/1000 printed as "×10⁻³³ J m²" is 10⁻¹² of the physical value in those units. | Numerical rule OK (digest §2.2 verified to ≤0.23 % on all rows); unit-label statement should be "10⁶ smaller" for PDAP and "10¹² smaller" for PDAEP |
| D13 | Karimi Fig. 6:2 accurate compressor of [39] | Digest §2.1 describes 4-FA inner structure and "1 Sum + 4 carries"; Fig. 3 shows 6 PPs + Cin → Sum, Carry, Cout (bracketed), 4 FAs. | Not fully independently verified (minor, not a quoted number); consistent with the figure at normal resolution |

---

## E. Minor notes and unverified items

1. **MAESTRO abstract vs. introduction:** the "90–95% accuracy" and "1029–4116× faster" numbers are in §1 Introduction (p. 2), not the abstract; the abstract only contains 480M / 2.5M / 0.17M/s. The digest attributes them correctly; anyone quoting them as "abstract" should be corrected.
2. **MAESTRO pages 754–768:** confirmed via Crossref for DOI 10.1145/3352460.3358252 (Proceedings of MICRO '52, pp. 754–768, 2019). The digest itself does not state the page range; include "pp. 754–768" in the citation.
3. **MAESTRO section map (§1.2):** "start of 2.2" is listed on p. 2, but the §2.2 heading is on p. 3 (p. 2 ends inside §2.1). All other page assignments checked out.
4. **MAESTRO Fig. 13 axis read-off:** digest says KC-P VGG16-CONV2 normalized-energy axis is "0–~7"; the rendered axis ticks run 1–9 (max 9). YR-P CONV2 runs 0–120. Labeled as approximate by the digest.
5. **MAESTRO plot read-offs:** all values marked "(plot read-off)" in the digest (Figs. 9, 10, 11, 12, 13) are explicitly estimates. Spot checks of Fig. 9 (layers, PEs, 3.9% claim), Fig. 10 legend/axes, Fig. 11 (x-axis C, X, YX, YR, KC, A for (a)/(b) and without A for (c)), Fig. 12 legend/slices, Fig. 13 star/cross positions, and Table 5/Fig. 13(c) printed values were consistent. Individual bar heights were not re-measured numerically.
6. **Karimi Table 1 P(row) wording (§3.2):** the formula `C(3,Σb)·C(3,Σa)/128` is correct; "permutations of the three a's, three b's and Cin / 128" is loose wording (Cin is a single fixed bit, not permuted). No numerical impact.
7. **Karimi §3.4 note (2):** "mean signed error = MEDC" should read "mean signed error (approx − exact) = −MEDC (magnitude = MEDC)" because all errors are underestimates. No numerical impact.
8. **Karimi arXiv:** the PDF itself carries no arXiv identifier (page 1 text and metadata lack it); the ID 2107.11881 was confirmed from the filename and the arXiv API (v3 title differs from the PDF title: "Ultra-Fast, High-Performance 8x8 Approximate Multipliers by a New Multicolumn 3,3:2 Inexact Compressor and its Derivatives").
9. **Karimi Fig. 7 (initial design), Fig. 8(a)–(c),(e)–(g), Fig. 10(a)–(e),(g):** the digest's slot-level decodes of these were not independently re-derived (only Fig. 8(d), Fig. 10(f), Fig. 2(b), Fig. 3 and the tables were checked). Fig. 9/Fig. 11 curve read-offs are explicitly labelled approximate and match the rendered plots.
10. **Temp artifacts:** page renders used for this check were written only to the OS temp directory (`%TEMP%\digest_check_imgs`); no repository files other than `research/digest_check.md` were created or modified.
