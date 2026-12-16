# Independent Golden-Value Check of `research/karimi_digest.md` (Karimi et al., IJCTA 2023)

Verifier: independent agent (not the generator). Method: scratch scripts in system temp
(`%TEMP%\karimi_golden_check_scratch.py`, `karimi_final.py`, `karimi_fig.py`, `karimi_search*.py`,
`karimi_sa*.py`), pure Python, no repo files modified, no git commands. All results below are
exhaustive over the 65,536 input pairs unless stated; all compressor results are exhaustive over
their truth tables.

**Verdict in one paragraph.** The compressor cell and all eight derived compressors are verified
bit-for-bit against Table 1 and Table 6. The Fig. 8(d)/Fig. 10(f) netlist topology in digest
Sec. 4.4/4.5 is verified directly against the PDF vector primitives. However, the digest's
bit-level spec **does not reproduce the Table 4 golden metrics of Design #1 and Design #2** under
its own canonical partial-product (PP) assignment: D1 gives MED 353.70 / ER 66.954%, D2 gives
MED 428.53 / ER 94.446% (targets: 297.9 / 66.9% and 409.7 / 94.5%). The reason is that the paper's
figures determine only *how many* PPs of each column enter each box, never *which* physical
`A_i & B_j` term goes where; the digest's statement that this assignment is immaterial is **false**
(MED moves between 272 and 376, ER between 61% and 67.6% across assignments of the same netlist).
The digest's preferred interpretations (Stage-2 Cin cascade; kept PPs in truncated columns) are the
correct ones directionally, but D2's Table 4 triple is reproduced only by a non-canonical, arbitrary
PP assignment (found by search), and no assignment found reproduces D1's Table 4 pair.

---

## 1. Compressor cell (independent re-implementation, verified)

Cell (Fig. 2(b) / digest Sec. 3.1), `a` inputs from column k, `b` inputs from column k+1:

- `s_a, c_a = FA(a1..a3)`, `s_b, c_b = FA(b1..b3)`; `Sum = s_a ^ Cin`; `Carry = s_b | c_a | (s_a & Cin)`; `Cout = c_b`.
- Derived cells `n_b,n_a:2` = same cell with unused inputs tied 0 (`n_b` = count from column k+1,
  first index; verified: the reversed convention would give NEDC 0.07143 for "3,2:2 w/o Cin",
  not 0.03125).

**Table 1 (32 grouped rows of paper p. 5)**: all 32 rows reproduced exactly (Cout/Carry/Sum bits,
check/cross marks, printed ED = inexact - exact, P(row)). 48/128 patterns wrong; |ED| in {2,4}
(2 for 44/128, 4 for 4/128); all errors are underestimates (exact - inexact in {0,2,4}).

**Table 6 (derived compressors)**: all eight NEDC values reproduced (exhaustive truth tables):

| Compressor | wrong / N | MEDC (2^k) | max err | NEDC (computed) | Table 6 | ED set |
|---|---|---|---|---|---|---|
| 3,3:2 | 48/128 | 13/16 = 0.8125 | 10 | 13/160 = 0.081250 | 0.08125 | {0,2,4} |
| 3,3:2 w/o Cin | 16/64 | 1/2 | 9 | 1/18 = 0.055556 | 0.0555 | {0,2} |
| 3,2:2 w/o Cin (bootstrap) | 4/32 | 1/4 | 8 | 1/32 = 0.031250 | 0.03125 | {0,2} |
| 2,3:2 | 24/64 | 13/16 | 8 | 13/128 = 0.101562 | 0.10156 | {0,2,4} |
| 2,2:2 | 8/32 | 1/2 | 7 | 1/14 = 0.071429 | 0.07143 | {0,2} |
| 1,3:2 | 12/32 | 13/16 | 6 | 13/96 = 0.135417 | 0.13542 | {0,2,4} |
| 1,2:2 | 4/16 | 1/2 | 5 | 1/10 = 0.100000 | 0.1 | {0,2} |
| 1,2:2 w/o Cin | 1/8 | 1/4 | 4 | 1/16 = 0.062500 | 0.0625 | {0,2} |

Compressor level is fully verified, including the bootstrap (3,2:2 w/o Cin NEDC = 0.03125).

## 2. Figure topology decoded from the PDF (independent cross-check of digest Sec. 4.4/4.5)

Vector extraction of PDF pages 9 and 11 (PyMuPDF, scratch only) confirms the digest's structural
tables:

- **Fig. 8(d)** 64 PP dots on an 8-row triangular lattice, column populations 1,2,...,8,7,...,1
  (cols 0..14). Seven inexact box outlines contain exactly the dot sets implied by digest Sec. 4.4:
  I3 col7×3+col8×3 rows2-4; I5 col8×3+col9×3 rows5-7; I6 col6×3+col7×3 rows5-7; I7 col4×3+col5×3
  rows5-7; I1 (7,0),(7,1),(8,1); I4 col5×2+col6×3 rows2-4; I2 col9×3+col10×1 rows2-4.
  Stage-1 exact bars: col13 (2 dots, FA), col12 (3 dots, 4:2 w/ 3 PPs), col11 (4 dots), col10
  (4 dots), plus helper HA bar col3 (2 dots, rows 6-7). Stage-2: 4 boxes at pairs (2,1)=5 dots,
  (4,3)=6, (6,5)=6, (8,7)=6; 6 exact bars at cols 14..9 (2 dots each); F0 black pass-through;
  F15 orange. All 14 carry/cascade arrows were decoded: HA@3.C -> I7.Cin; I7.Co -> I6.Cin;
  I6.Co -> I5.Cin; I5.Co -> E1.Cin; E1.Co -> E2.Cin -> E3.Cin -> E4.Cin; I4.Co -> I3.Cin;
  I3.Co -> I2.Cin; S1.Co -> S2.Cin -> S3.Cin -> S4.Cin; S4.Co -> R9 carry-in; R9..R13 carry chain.
  Coloured Stage-2 dot inventory (sum/carry origins) also matches digest Sec. 4.4.
- **Fig. 10(f)** 21 red X marks = all dots of cols 1..6 except the top dot of each column
  (col c keeps row 7-c; col 0 keeps its single dot) = 1+2+3+4+5+6 X-ed. Stage-1 boxes:
  I1' (7,0),(7,1),(8,1); I2' (9,2),(9,3),(9,4),(10,3); I3' cols 7,8 rows 2-4; I4' cols 8,9
  rows 5-7; exact FA bar at col 7 on rows 5-7 (new FA@7); exact bars E1'..E4' at cols 10..13
  as in D1. Stage-2: one box S4' at (8,7), 6 exact bars cols 9..14, F0..F6 black kept PPs,
  F7/F8 = S4' Sum/Carry, F9..F14 sums, F15 carry. Arrows: FA@7.C -> I4'.Cin; I4'.Co -> E1'.Cin;
  E1'..E4' chain; I3'.Co -> I2'.Cin; S4'.Co -> R9 carry-in. **No arrow enters the I3' box**, so its
  Cin is tied 0 (the digest calls I3' "3,3:2 with Cin" without naming its Cin source; with Cin=0
  it is functionally the no-Cin 3,3:2 cell). The EXACT chain E1..E4 is exact: x1+x2+x3+x4+Cin =
  Sum + 2*Carry + 2*Cout with Cout = 3-of-4 majority of the four PP inputs (Cin-independent).

## 3. Multiplier-level results (faithful Fig. 8(d) / Fig. 10(f) dots, canonical PP mapping)

PP mapping used for "canonical" (the natural one; it is the rotation/collapse of the 8x8 PP array
into the triangular lattice, equivalently row r = max(i, 7-j) with r increasing downward):
for column c with lattice rows r = |c-7|..7, `c <= 7: (i,j) = (r-(7-c), 7-r)`;
`c >= 7: (i,j) = (r, c-r)`. This is also what the generator's model uses (rows in i-ascending order
within each column, PP indices assigned in pop order). All numbers below cross-checked between an
independent scalar per-pair simulator and a bit-parallel (65536-bit integer) simulator.

| Variant | MED | NED (=MED/65025) | ER (%) | MaxED |
|---|---|---|---|---|
| **Paper Table 4, Design #1 (golden)** | **297.9** | **4.58e-3** | **66.9** | - |
| D1 Fig. 8(d) canonical, Stage-2 Cin cascade (digest spec) | 353.7031 | 5.4395e-3 | 66.9540 | 4240 |
| D1, S2..S4 Cins tied 0 (R9 still fed by S4.Cout) | 372.8164 | 5.7334e-3 | 74.4125 | 4396 |
| D1, S2..S4 Cins tied 0 and R9 carry-in tied 0 | 559.7539 | 8.6083e-3 | 79.6921 | 4908 |
| D1, all columns reversed (= A<->B transpose) | 353.7031 | 5.4395e-3 | 66.9540 | 4240 |
| **Paper Table 4, Design #2 (golden)** | **409.7** | **6.30e-3** | **94.5** | - |
| D2 Fig. 10(f) canonical, kept PPs F0..F6 (digest spec) | 428.5312 | 6.5903e-3 | 94.4458 | 4226 |
| D2, F0..F6 zeroed (truncated columns set to 0) | 460.2812 | 7.0785e-3 | 96.6553 | 4353 |
| D2, I3' Cin tied to FA7.Carry (alternative tie, double-fanout) | 419.3040 | 6.4483e-3 | 94.4458 | 4354 |

Notes:
- All errors are systematic underestimates (`approx <= a*b` for every pair) in every realistic
  variant; mean signed error equals MED; `over = 0`.
- **Interpretation knobs from the digest's ambiguity list**: cascade is right (ER 66.954% vs 74.4%
  or 79.7% if Stage-2 Cins are tied 0); kept PPs are right (428.5 / 94.446% vs 460.3 / 96.655%
  when F0..F6 are zeroed). Both choices stay far from the Table 4 MED values under canonical PP
  assignment. No Cin tie-off combination (all 2^13 = 8192 subsets of the 13 carry links, canonical
  PP mapping) reaches the golden values; the all-links-on (figure) configuration is the best.
- D1's canonical ER 66.954% rounds to 67.0% (or truncates to 66.9%); D2's canonical ER 94.446%
  rounds to 94.4% (just 0.004% below the 94.5% rounding threshold). D1 MED is +18.7% high, D2 MED
  +4.6% high.

Exact integer targets used in searches (MED = N/65536; ER = k/65536*100, paper values rounded to
1 decimal):
- D1: MED 297.9 -> N in [19519898, 19526451]; ER 66.9% -> k in [43811, 43876].
  Canonical: N = 23180288 (353.703125), k = 43879 (66.954041%).
- D2: MED 409.7 -> N in [26846823, 26853734]; ER 94.5% -> k in [61899, 61964].
  Canonical: N = 28084224 (428.53125), k = 61896 (94.445801%).

## 4. The missing degree of freedom: physical PP-to-box assignment

The lattice dot diagram fixes only per-column counts. Mapping lattice rows to physical `A_i&B_j`
terms is a per-column bijection that the paper never states, and it changes the metrics
materially (PPs of one column are iid Bernoulli(1/4) but correlated across columns):

| Assignment family (Fig. 8(d) netlist) | Assignments evaluated | MED range | ER range | Hits on D1 golden |
|---|---|---|---|---|
| Random per-column permutations | 20,000 | 272.16 - 376.23 | 61.65 - 66.77% | 0 |
| Contiguous blocks in i, all block orders | 20,736 (exhaustive) | 275.91 - 370.29 | 60.71 - 67.59% | 0 |
| All 1,980 box-consumption orders x 256 per-column orientation masks | 506,880 (exhaustive) | 275.91 - 370.29 | 60.7 - 67.6% | 0 |
| All 8192 Cin link on/off combinations (canonical PP order) | 8,192 (exhaustive) | min 353.70 | min 66.954% | 0 |
| Simulated annealing: maximise ER with MED confined to 297.85-297.95 | 12 x 50k steps | 297.85 - 297.95 | max found 64.89% | 0 |
| SA targeting both D1 and D2 goldens simultaneously | 10 x 30k steps | ~298 - 300 | max ~65.6% | 0 |

Key observations:
1. **The digest's claim "any assignment of the column's PPs to the boxes is functionally identical;
   only counts matter" (Sec. 4.4) is incorrect** at the multiplier-metric level. Example: with the
   same Fig. 8(d) boxes, one assignment gives D1 MED 353.70 / ER 66.95%, another legal assignment
   gives MED 297.92 / ER 64.4%.
2. **D1's golden pair (MED 297.9, ER 66.9%) looks unattainable with the Fig. 8(d) topology.**
   Across every exhaustive family and both SA searches, MED ~297.9 always comes with ER <= ~65%;
   ER ~66.9% only appears with MED >= ~337 (contiguous blocks: all 232 assignments with MED in
   [297.5, 298.3] have ER <= 64.55%; the maximum ER 67.59% occurs at MED 370.2). Under the same
   netlist, MED and ER trade off positively, and the paper's pair sits off that frontier.
3. **D2's golden triple is attainable, but only by an arbitrary PP wiring.** SA found an assignment
   (kept PPs, cascade, FA@7/I4' as in Fig. 10(f)) that reproduces all three Table 4 numbers for
   Design #2 exactly under rounding: MED 409.6719 -> 409.7, NED 6.3002e-3 -> 6.30e-3,
   ER 94.4885% -> 94.5% (MaxED 4226, all errors underestimates; verified with the independent
   scalar simulator). The same assignment gives D1 MED 332.07 / ER 64.35% (not D1's golden), and
   its wiring has no simple pattern (per-column term lists indexed by lattice row r = |c-7|..7):
   - col1: (0,1),(1,0); col2: (2,0),(0,2),(1,1); col3: (3,0),(1,2),(0,3),(2,1);
   - col4: (4,0),(2,2),(3,1),(0,4),(1,3); col5: (5,0),(1,4),(4,1),(2,3),(3,2),(0,5);
   - col6: (6,0),(4,2),(3,3),(0,6),(5,1),(1,5),(2,4);
   - col7: (6,1),(1,6),(0,7),(5,2),(4,3),(3,4),(2,5),(7,0);
   - col8: (3,5),(2,6),(7,1),(5,3),(4,4),(1,7),(6,2);
   - col9: (3,6),(6,3),(2,7),(5,4),(4,5),(7,2);
   - col10: (7,3),(6,4),(5,5),(3,7),(4,6); cols 11..14 unchanged (all terms of the column).
4. The D2-D1 MED gap is also inconsistent: paper gap = 111.8, whereas for canonical and random
   assignments the gap is ~75-80 (canonical 74.83; the D2-golden assignment gives 77.60). The
   paper's Fig. 11 truncation curve (MED 297.9 at k=0 rising to 409.7 at k=6, ~520 at k=7) is
   likewise steeper than our netlists produce (canonical: 353.7 at k=0, 428.5 at k=6).

## 5. Discrepancies / issues found in `research/karimi_digest.md`

1. **[Major] Sec. 4.4 "only counts per column matter" claim is false.** The spec is
   under-determined: the physical PP-to-box assignment is not in the paper and changes D1 MED by
   -23% / +6% and ER by up to +-6 percentage points. The digest's canonical assignment (i-ascending
   within each column / lattice row = physical row ordering) does not yield Table 4.
2. **[Major] Golden gate claim (Sec. 5.2, 8.2) is not met by the digest's own spec.** Independent
   evaluation of the digest's Design #1 and #2 gives D1 353.7031 / 5.4395e-3 / 66.9540% and
   D2 428.5312 / 6.5903e-3 / 94.4458%, versus Table 4's 297.9 / 4.58e-3 / 66.9% and
   409.7 / 6.30e-3 / 94.5%. (D1 ER and D2 ER/NED round close to the paper; both MEDs do not.)
   The digest's statement that the golden checks "decide" the interpretation questions is only
   partly true: they confirm cascade and kept PPs, but cannot discriminate the PP assignment.
3. **[Minor, would break exactness] Sec. 8.1 `exact_42` snippet is wrong.** With
   `Cout = maj(x1,x2,x3); rem = total - 2*Cout; Sum = rem&1; Carry = (rem>>1)&1`, the pattern
   x1=x2=1, x3=0, x4=1, Cin=1 gives total=4, Cout=0, rem=4 -> Sum=0, Carry=0, Co=0 (value 0
   instead of 4). A correct Cin-independent-Cout 4:2 uses `Cout = maj4(x1,x2,x3,x4)` (3-of-4
   majority) and then splits rem in 0..3, or the two-FA formulation used by the generator. Any
   literal implementation of the digest snippet in E1/E2 (where x4=1 is possible) can produce
   wrong (over-)results. My verification used the correct exact 4:2.
4. **[Minor] Sec. 4.5 does not state the Cin source of box I3' in Fig. 10(f).** The figure has no
   arrow into that box; Cin = 0 (functionally a 3,3:2 w/o Cin) is the consistent reading, and is
   what the numbers above use. If instead Cin = FA7.Carry, D2 canonical becomes MED 419.30 /
   ER 94.446% (still not golden).
5. **[Minor] Sec. 5.2 golden check for [19].** Table 4's NED cell for [19] is printed as
   "2.61x10^-3" under a "NED* x10^-3" header, while MED/65025 = 0.17/65025 = 2.61e-6; the digest's
   check mark equates 0.17/65025 = 2.61e-6 with the table entry, which is only valid if the cell's
   stated mantissa is a typo in the paper.
6. **[Info] Confirmed correct in the digest:** Table 1 (all 32 rows), Table 6 (all 8 NEDCs and
   naming convention first = b/higher column), Table 4 transcription (checked against rendered
   PDF page 13: D1 297.9 / 4.58 / 66.9, D2 409.7 / 6.30 / 94.5), the Fig. 8(d)/Fig. 10(f) box
   inventories, carry chains and the "wrong = 48/128, MEDC = 13/16, NEDC = 13/160, ED printed with
   negative sign in Table 1" statements, and the strict-underestimation property.

## 6. Conclusion

- Compressor-level golden values: **PASS** (all verified independently, exact).
- Multiplier-level Table 4 golden values with the digest's bit-level spec + canonical PP
  assignment: **FAIL** (D1 MED 353.70 vs 297.9, ER 66.954 vs 66.9; D2 MED 428.53 vs 409.7,
  ER 94.446 vs 94.5). The digest's interpretation choices (Stage-2 Cin cascade, kept PPs in
  truncated columns) are the correct ones; the residual mismatch is caused by the unstated
  physical PP-to-box wiring, which the digest wrongly declares irrelevant.
- The paper's Table 4 Design #2 row is consistent with the Fig. 10(f) topology for some wiring
  (an explicit witness assignment is given in Sec. 4), but Design #1's (MED, ER) pair was not
  reproducible by any assignment we could construct or search under the Fig. 8(d) topology; either
  the authors' Design #1 VHDL differs from Fig. 8(d) in an undocumented detail, or the published
  Table 4 / Fig. 11 values are not consistent with the published Fig. 8(d). The reproduction should
  therefore document the PP assignment as an explicit, unresolved assumption and report the
  honest deviations instead of claiming a golden match.
