# Implementation-Oriented Digest: Karimi et al., "Ultra-Fast 8-bit Approximate Multipliers Using Novel Multicolumn Inexact Compressors"

**Purpose.** This digest is written for a Verilog + Python re-implementation (3,3:2 inexact compressor, its derivatives, exact baseline multipliers, Design #1 and Design #2 8x8 multipliers, exhaustive error-metric checks, Genus synthesis, image-sharpening application).

**Source and page convention.** All page numbers below are pages of the arXiv manuscript PDF `papers/karimi_approx_mult_arxiv2107.11881.pdf` (21 pages; two-column/tables rendered as images and read from the PDF pages, not only the text dump). "Not stated" means the paper does not give the information. Equations are numbered as in the paper.

**Verification status of this digest.** Table 1 was reproduced row-by-row from the rendered PDF (p. 5) and every row was re-derived from the Fig. 2(b) netlist (all 32 rows, all check/cross marks, ED, P(row) match). All eight NEDC values of Table 6 (p. 18) were re-derived exactly from a single generic compressor model (see Sec. 3.4). Fig. 7, Fig. 8(a)-(g) and Fig. 10(a)-(g) were decoded from the PDF vector primitives (dots, bars, polygons, carry arrows, red X marks) and cross-checked by dot accounting; the results for Design #1 (Fig. 8(d)) and Design #2 (Fig. 10(f)) are exact and self-consistent (every one of the 64 partial-product dots is accounted for).

---

## 1. Citation, authors, keywords, abstract, structure and contributions

### 1.1 Full citation
- **Journal version:** F. Karimi, R. F. Mirzaee, A. Fakeri-Tabrizi, and A. Roohi, "Design and evaluation of ultra-fast 8-bit approximate multipliers using novel multicolumn inexact compressors," *International Journal of Circuit Theory and Applications* (Wiley), vol. 51, no. 7, pp. 3454-3479, July 2023. DOI: 10.1002/cta.3613. (p. 1 and p. 21)
- **arXiv version:** arXiv:2107.11881 (file `karimi_approx_mult_arxiv2107.11881.pdf`, 21 pages). The PDF states "This paper has been published in Int. J. of Circuit Theory and Applications".
- **Affiliations (p. 1):**
  1. F. Karimi - Department of Computer Engineering, North Tehran Branch, Islamic Azad University, Tehran, Iran.
  2. R. Faghih Mirzaee (corresponding author, r.f.mirzaee@qodsiau.ac.ir) - Department of Computer Engineering, Shahr-e-Qods Branch, Islamic Azad University, Tehran, Iran.
  3. A. Fakeri-Tabrizi - Independent Contributor, San Francisco Bay, California, USA.
  4. A. Roohi - School of Computing, University of Nebraska-Lincoln, NE, USA.
- **Keywords (p. 1):** Approximate Computing, Approximate Multiplier, Computer Arithmetic, Image Sharpening, Inexact Compressor, Multicolumn Compressor.
- **Declarations (p. 1):** no funding; no conflicts of interest; ethics/permissions not applicable.

### 1.2 Abstract summary (p. 1, paraphrased with exact claims)
- Approximate computing trades hardware efficacy vs. computation quality.
- Proposes a novel **multicolumn 3,3:2 inexact compressor** taking three partial products (PPs) from each of **two adjacent columns** for rapid PP reduction.
- The compressor and its **derivatives** enable a high-speed approximate multiplier; a second, even faster/more efficient multiplier is obtained with a **systematic truncation strategy**.
- Both proposed multipliers **accumulate partial products in only two stages**, "one fewer stage than other approximate multipliers in the literature".
- Synopsys Design Compiler, 45 nm: **nearly 11.11% higher speed** for the second design over the fastest existing approximate multiplier.
- Application: image sharpening; "highly satisfactory". Key claim: **the error pattern of an approximate multiplier, in addition to mean error distance and error rate, directly affects the image-processing outcome**.

### 1.3 Paper structure (section -> pages)
| Section | Content | Pages |
|---|---|---|
| I. Introduction | motivation, column-compression (CC) multiplier phases, related work, contributions | 1-2 |
| II. Proposed Multicolumn Inexact Compressor | definitions, FOM1/FOM2, NEDC/MEDC, Table 1, Figs. 1-3, Table 2, Figs. 4-6 | 2-7 |
| III. Proposed Approximate Multipliers | initial design (Fig. 7), precision sweep (Fig. 8), PDAEP (Fig. 9), truncation sweep (Fig. 10), PDAP/MED curves (Fig. 11), eqs. (7)-(10) | 8-11 |
| IV. Implementation Results | A. Hardware-level (Table 3, Table 4, eq. 11); B. Application-level image sharpening (eqs. 12-18, Fig. 12, Table 5, Fig. 13) | 12-16 |
| V. Conclusion and Future Works | 3 conclusions, 2 future-work items, gate-level caveat | 16-17 |
| Appendix I | Table 6: derived compressors | 18 |
| Appendix II | Figs. 14-18: sharpened images of the other 5 pictures | 19 |
| References | [1]-[45] | 19-21 |

### 1.4 Contributions list (explicit in Sec. I, p. 2, and Sec. V, p. 16)
1. Novel **multicolumn 3,3:2 inexact compressor** that takes PPs from **two adjacent columns** (6 PPs + Cin), enabling final results in **two stages** (reduction + final addition merged). Claim: no previous approximate multiplier accumulates PPs in so few stages [13-21, 32-37].
2. **Derivative compressors** (3,3:2 w/o Cin, 3,2:2 w/o Cin, 2,3:2, 2,2:2, 1,3:2, 1,2:2, 1,2:2 w/o Cin; Appendix I/Table 6) that simplify the multiplier structures.
3. **Systematic design-space exploration**: (a) chain of 1..7 precise components in the MSB columns of Stage 1 -> Design #1 (Fig. 8(d), 4 precise components); (b) truncation sweep 1..7 columns of Design #1 -> Design #2 (Fig. 10(f), 6 truncated columns).
4. Hardware evaluation (45 nm, Synopsys DC, 1 V): Tables 3-4; image-sharpening evaluation: Table 5, Figs. 12-13.
5. Conceptual claim: **error pattern** (spatial distribution over operand magnitudes), beyond MED/ER/NED, determines application quality; compressor FOMs (FOM1/FOM2) can mispredict in-multiplier value.

---

## 2. Background and definitions

### 2.1 Multiplier phases and compressors (p. 2)
Column-compression (CC) multiplier phases: **(1) partial product generation, (2) partial product reduction, (3) final addition**. The proposed multipliers merge phases 2 and 3 into "only two stages" (Stage #1 = PP reduction, Stage #2 = final compression + ripple-carry addition).

- **M:N compressor (N < M):** takes M equally weighted PPs and returns their sum as an N-digit number; may have input/output carries. To avoid horizontal carry propagation, **output carries should not depend on input carries** ("although it is not a concrete obligation").
- **Multicolumn compressor (Fig. 1, p. 4):** takes PPs with **different weights from more than one column**. General block: M_i (k <= i <= k+L-1) inputs from column 2^i, P input/output carries, L columns starting at column 2^k; it models exact or inexact compressors; L=1 gives a single-column compressor. For the proposed 3,3:2, L = 2 with M_0 = 3 (column 2^k) and M_1 = 3 (column 2^{k+1}), P = 1.
- **3:2 / 4:2 / 5:2 / 6:2:** single-column compressors (examples in Table 2 and [13]-[21], [28]-[33]). The **6:2 exact compressor of [39]** (Fig. 3, p. 4) compresses 6 PPs of column 2^k plus 3 carry-ins (weight 2^k) into 1 Sum (weight 2^k) + 4 carries (weight 2^{k+1}; 3 = Cout bracket to the next column, 1 = Carry to the next stage); inner structure = 4 FAs (two FAs on the 6 PPs; FA3 combines the two FA sums + 1 Cin; FA4 combines FA3 sum + FA1 sum + 1 Cin).

### 2.2 Error metrics and formulas
**Compressor-level (Section II, p. 3, eqs. 1-6):**
- Eq. (1): `Σin = (Σ_i b_i)·2^1 + (Σ_i a_i + C_in)·2^0` (integer value in units of 2^k; a_i from column 2^k, b_i from column 2^{k+1}).
- Eq. (2): `FOM1 = Delay / (log(M) - log(N))`, with `M = Σ_{i=0}^{L-1} M_i` (total PP inputs) and N = number of outputs. Smaller FOM1 = faster/higher compression. (Log base not stated; natural log is consistent with plausible delays but cannot be verified.)
- Eq. (3): `ED = Output_exact - Output_inexact` (error distance). **Caution:** in Table 1 the printed ED signs are negative (see Sec. 3.3).
- Eq. (4): `FOM2 = (Delay × Power) / (1 - NED_C)` (from [14]).
- Eq. (5): `NED_C = MED_C / max(error) = MED_C / [ Σ_{i=0}^{L-1}(M_i × 2^i) + P ]`. `max(error)` is the hypothetical worst case where all inputs are 1 and all outputs are 0. For 3,3:2: `3·1 + 3·2 + 1 = 10` (units of 2^k).
- Eq. (6): `MED_C = [ Σ_{i=1}^{2^{ΣM+P}} |ED_i| ] / 2^{ΣM+P} = Σ_i ( |ED_i| × P(row = i) )`. I.e., mean absolute error distance over all `2^(number of inputs including Cin)` input patterns (probability-weighted row form for the compressed truth table).
- Both are adapted to **multicolumn** compressors by including each column's weight (2^i) and all carries (P) in the denominator and exponents.

**Multiplier-level (Section III, p. 10, eqs. 7-8):**
- Eq. (7): `MED_M = [ Σ_{i=1}^{2^{2n}} |ED_i| ] / 2^{2n}` for an n×n multiplier (average over all 2^{2n} input pairs; for n=8, 65536 pairs, ED in product LSB units).
- Eq. (8): `NED_M = MED_M / (2^n - 1)^2` (for n=8: denominator 255^2 = **65025**).
- **ER (error rate):** defined in Sec. IV-A (p. 12) as "the frequency of error", reported in % (fraction of the 65536 input pairs where approximate product != exact product). No formula printed.
- **Not defined/used in this paper:** MRED, MRE, ACC, NEDC per cell, WCE, bias, etc. The paper uses only ED, MED_C, NED_C, MED_M, NED_M, ER, plus FOM1, FOM2, PDP, PDAP, PDAEP.

**Composite hardware figures (eqs. 9-11):**
- Eq. (11) (p. 13): `PDP = (P_Dynamic + P_Leakage) × Delay` (fJ with μW × ns).
- Eq. (10) (p. 11): `PDAP = (P_Dynamic + P_Leakage) × Delay × Area` (tabulated as "×10^-30 J m²").
- Eq. (9) (p. 11): `PDAEP = (P_Dynamic + P_Leakage) × Delay × Area × MED_M` (tabulated as "×10^-33 J m²").
- **Normalization quirk (important for reproducing table numbers):** the tabulated values satisfy numerically `PDAP[×10^-30] = PDP[fJ] × Area[μm²] / 1000` and `PDAEP[×10^-33] = PDAP[×10^-30] × MED_M / 1000` (checked on every row of Tables 3-4; PDAP/PDAEP are computed from unrounded PDP and Area, e.g. D1: 317.84 fJ × 786 μm² / 1000 = 249.82; 249.82 × 297.9 / 1000 = 74.43). In strict SI units 1 fJ·μm² = 10^-27 J·m², so the paper's stated unit label is 10^6 smaller than physical; reproduce the paper's scaling if you want to match its numbers.

### 2.3 Compressor-level comparison baseline (Table 2, p. 7)
Delay and power in Table 2 are from "Synopsys Design Compiler and 45 nm technology node in the 1V power supply" (p. 4).

| Compressor | Inner structure | NED | FOM1 | FOM2 |
|---|---|---|---|---|
| (3,3:2) New | 2 FA + 1 HA + OR (Fig. 2(b)) | 0.08125 | 0.482 | 4.743 |
| 5:2 [13] | (gate-level diagram) | 0.13125 | 0.251 | 0.258 |
| 4:2 [14] | 1 PP truncated; carries removed | 0.125 | 0.199 | 0.100 |
| 4:2 [15] | exact-carry 4:2 variant | 0.075 | 0.365 | 0.444 |
| 4:2 [16] | carries removed | 0.078125 | 0.432 | 0.848 |
| 4:2 [17] | carries removed | 0.078125 | 0.698 | 1.018 |
| 4:2 [18] | carries removed | 0.078125 | 0.432 | 0.848 |
| 4:2 [19] | carries removed | 0.03125 | 0.698 | 2.059 |
| 4:2 [20] | carries removed | 0.03125 | 0.565 | 1.761 |
| 4:2 [21] | exact carries | 0.1 | 0.199 | 0.097 |

Text observations (pp. 4-5): 4:2 [14,16-20] remove carry signals; [14] also truncates one input PP (hence higher NED than other 4:2s). Highest NED = [13] (5:2); lowest NED = [19,20]. Proposed NED is in the middle; its FOM1 is better (smaller) than [17,19,20] but worse than the others; its **FOM2 is the worst (highest, 4.743)** because it contains three accurate elements (2 FAs + 1 HA) that consume more power. The paper argues FOM1/FOM2 do not capture the "multicolumn" advantage and that "the tables are turned" when used inside a multiplier (Sec. III).

### 2.4 Compressor usage examples (Figs. 4-6, p. 6)
- Fig. 4: six columns with 4 PPs each: **3 proposed 3,3:2 compressors** (each covering 2 adjacent columns x 2 PPs/col... i.e., 2x2 boxes = "3,3:2 loaded with zeros"/derivatives) replace **6 4:2 compressors**, same next-stage rows.
- Fig. 5: five PPs per column: 3,3:2 + **2,2:2** derivative eliminates an entire next-stage row compared with 6 4:2 compressors. Fig. 5(c) gives the 2,2:2 inner structure = Fig. 2(b) with both FAs replaced by HAs (two HAs on the inputs + one HA with Cin + 3-input OR). Text: "The sum of input variables never becomes 8, 9, and 10 in the 2,2:2 compressor. Σin=8, Σin=9, and Σin=10 are the situations in Table 1 where the results are always incorrect. As a result of their elimination, NED_C decreases from 0.08125 for 3,3:2 to 0.07143 for 2,2:2."
- Fig. 6: six PPs per column: 3,3:2 compressors generate **two fewer rows** at the next stage than 4:2 compressors.

---

## 3. The proposed multicolumn 3,3:2 inexact compressor

### 3.1 Definition (p. 2-3, Fig. 2 p. 4)
- Inputs: `a1, a2, a3` from **column 2^k** (weight 2^k), `b1, b2, b3` from **column 2^{k+1}** (weight 2^{k+1}), and `Cin` (weight 2^k). 7 inputs -> 2^7 = 128 truth-table rows.
- Outputs: `Sum` (weight 2^k), `Carry` (weight 2^{k+1}), `Cout` (weight 2^{k+2}).
- **Inner structure (Fig. 2(b), p. 4):**
  - `FA_b` on (b1,b2,b3): `s_b = b1^b2^b3` (weight 2^{k+1}), `c_b = maj(b1,b2,b3)` -> **Cout = c_b** (weight 2^{k+2}).
  - `FA_a` on (a1,a2,a3): `s_a` (weight 2^k), `c_a` (weight 2^{k+1}).
  - `HA` on (`s_a`, `Cin`): `Sum = s_a ^ Cin` (weight 2^k), `h = s_a & Cin` (weight 2^{k+1}).
  - `OR3` on (`s_b`, `c_a`, `h`): **Carry = s_b | c_a | h** (weight 2^{k+1}).
- Compact equations per row (A = Σa_i, B = Σb_i, C = Cin): `s_a = A[0]`, `c_a = A[1]`, `s_b = B[0]`, `Cout = B[1]`, `Sum = A[0] ^ C`, `Carry = B[0] | A[1] | (A[0] & C)`. Value: exact = `2B + A + C`; inexact = `Sum + 2·Carry + 4·Cout`.
- **Critical property (verified over all 128 patterns):** the inexact value is **never larger** than the exact value; `exact - inexact ∈ {0, 2, 4}` (units of 2^k). The compressor is systematically **negative-biased (underestimating)**.
- In Table 1 rows are grouped by `Σin` (eq. 1); `P(row) = C(3,Σb)·C(3,Σa)/128` (= number of permutations of the three a's, three b's and Cin / 128). Example in text: (Σb=3, Σa=3, Cin=0) and (Σb=3, Σa=2, Cin=1) both give Σin = 9.

### 3.2 Table 1 - complete reproduction (p. 5)
Columns `Cout`, `Carry`, `Sum` show the printed output bit with the paper's check/cross mark (check = equals the exact compressor output; cross = wrong). For Σin >= 8 the exact 3-bit output is **exact value mod 8** (the 2^{k+3} bit is unrepresentable); all six rows with Σin >= 8 carry Cout = "1 x" for exactly this reason (the inexact Cout bit is 1 while the exact value mod 8 has Cout = 0). `ED (Table 1)` is printed with negative signs; `exact val`, `inexact val` and `abs(ED)` are added here from the netlist (identical for all rows; ED = inexact - exact = -abs(ED), while eq. (3) says exact - inexact).

| Σin | Σb | Σa | Cin | Cout | Carry | Sum | ED (Table 1) | P(row) | exact val | inexact val | abs(ED) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 0 | 0 | 0 ✓ | 0 ✓ | 0 ✓ | 0 | 1/128 | 0 | 0 | 0 |
| 1 | 0 | 0 | 1 | 0 ✓ | 0 ✓ | 1 ✓ | 0 | 1/128 | 1 | 1 | 0 |
| 1 | 0 | 1 | 0 | 0 ✓ | 0 ✓ | 1 ✓ | 0 | 3/128 | 1 | 1 | 0 |
| 2 | 0 | 1 | 1 | 0 ✓ | 1 ✓ | 0 ✓ | 0 | 3/128 | 2 | 2 | 0 |
| 2 | 0 | 2 | 0 | 0 ✓ | 1 ✓ | 0 ✓ | 0 | 3/128 | 2 | 2 | 0 |
| 2 | 1 | 0 | 0 | 0 ✓ | 1 ✓ | 0 ✓ | 0 | 3/128 | 2 | 2 | 0 |
| 3 | 0 | 2 | 1 | 0 ✓ | 1 ✓ | 1 ✓ | 0 | 3/128 | 3 | 3 | 0 |
| 3 | 0 | 3 | 0 | 0 ✓ | 1 ✓ | 1 ✓ | 0 | 1/128 | 3 | 3 | 0 |
| 3 | 1 | 0 | 1 | 0 ✓ | 1 ✓ | 1 ✓ | 0 | 3/128 | 3 | 3 | 0 |
| 3 | 1 | 1 | 0 | 0 ✓ | 1 ✓ | 1 ✓ | 0 | 9/128 | 3 | 3 | 0 |
| 4 | 0 | 3 | 1 | 0 ✗ | 1 ✗ | 0 ✓ | -2 | 1/128 | 4 | 2 | 2 |
| 4 | 1 | 1 | 1 | 0 ✗ | 1 ✗ | 0 ✓ | -2 | 9/128 | 4 | 2 | 2 |
| 4 | 1 | 2 | 0 | 0 ✗ | 1 ✗ | 0 ✓ | -2 | 9/128 | 4 | 2 | 2 |
| 4 | 2 | 0 | 0 | 1 ✓ | 0 ✓ | 0 ✓ | 0 | 3/128 | 4 | 4 | 0 |
| 5 | 1 | 2 | 1 | 0 ✗ | 1 ✗ | 1 ✓ | -2 | 9/128 | 5 | 3 | 2 |
| 5 | 1 | 3 | 0 | 0 ✗ | 1 ✗ | 1 ✓ | -2 | 3/128 | 5 | 3 | 2 |
| 5 | 2 | 0 | 1 | 1 ✓ | 0 ✓ | 1 ✓ | 0 | 3/128 | 5 | 5 | 0 |
| 5 | 2 | 1 | 0 | 1 ✓ | 0 ✓ | 1 ✓ | 0 | 9/128 | 5 | 5 | 0 |
| 6 | 1 | 3 | 1 | 0 ✗ | 1 ✓ | 0 ✓ | -4 | 3/128 | 6 | 2 | 4 |
| 6 | 2 | 1 | 1 | 1 ✓ | 1 ✓ | 0 ✓ | 0 | 9/128 | 6 | 6 | 0 |
| 6 | 2 | 2 | 0 | 1 ✓ | 1 ✓ | 0 ✓ | 0 | 9/128 | 6 | 6 | 0 |
| 6 | 3 | 0 | 0 | 1 ✓ | 1 ✓ | 0 ✓ | 0 | 1/128 | 6 | 6 | 0 |
| 7 | 2 | 2 | 1 | 1 ✓ | 1 ✓ | 1 ✓ | 0 | 9/128 | 7 | 7 | 0 |
| 7 | 2 | 3 | 0 | 1 ✓ | 1 ✓ | 1 ✓ | 0 | 3/128 | 7 | 7 | 0 |
| 7 | 3 | 0 | 1 | 1 ✓ | 1 ✓ | 1 ✓ | 0 | 1/128 | 7 | 7 | 0 |
| 7 | 3 | 1 | 0 | 1 ✓ | 1 ✓ | 1 ✓ | 0 | 3/128 | 7 | 7 | 0 |
| 8 | 2 | 3 | 1 | 1 ✗ | 1 ✗ | 0 ✓ | -2 | 3/128 | 8 | 6 | 2 |
| 8 | 3 | 1 | 1 | 1 ✗ | 1 ✗ | 0 ✓ | -2 | 3/128 | 8 | 6 | 2 |
| 8 | 3 | 2 | 0 | 1 ✗ | 1 ✗ | 0 ✓ | -2 | 3/128 | 8 | 6 | 2 |
| 9 | 3 | 2 | 1 | 1 ✗ | 1 ✗ | 1 ✓ | -2 | 3/128 | 9 | 7 | 2 |
| 9 | 3 | 3 | 0 | 1 ✗ | 1 ✗ | 1 ✓ | -2 | 1/128 | 9 | 7 | 2 |
| 10 | 3 | 3 | 1 | 1 ✗ | 1 ✓ | 0 ✓ | -4 | 1/128 | 10 | 6 | 4 |

### 3.3 Verification of the paper's claims from Table 1
- **48 of 128 rows wrong:** sum of P(row) over the 12 erroneous grouped rows = (19 + 12 + 3 + 9 + 4 + 1)/128 = 48/128 = 3/8 = **0.375**. Erroneous grouped rows: Σin=4: (0,3,1),(1,1,1),(1,2,0); Σin=5: (1,2,1),(1,3,0); Σin=6: (1,3,1); Σin=8: (2,3,1),(3,1,1),(3,2,0); Σin=9: (3,2,1),(3,3,0); Σin=10: (3,3,1). Note Σin=7 has **no** errors.
- **ED only -2 or -4:** yes; |ED| = 2 for 44/128 patterns and 4 for 4/128 ((1,3,1) and (3,3,1)); all are underestimates.
- **MED_C:** (2×44 + 4×4)/128 = 104/128 = 13/16 = **0.8125** (units of 2^k). **max(error) = 3·1 + 3·2 + 1 = 10**. **NED_C = 0.8125/10 = 13/160 = 0.08125** ✓ (matches text and Table 2/Table 6).
- **Sign inconsistency (flag):** eq. (3) defines ED = Output_exact - Output_inexact, but Table 1 prints ED = Output_inexact - Output_exact (negative). Since all errors are underestimates and MED/NED use |ED|, nothing else changes. In RTL/Python keep `ed = exact - approx >= 0` and remember Table 1's printed sign is the negative of eq. (3).
- **Reference marks for Σin >= 8:** exact outputs are taken mod 8 (3-bit output can represent 0..7 only), so these rows are "always incorrect" (at least one output wrong) even when the error magnitude is 2.

### 3.4 Derived compressors (Appendix I, Table 6, p. 18) - exact semantics and verification
A derivative "n_b,n_a:2" (optionally "Without Cin") is obtained from Fig. 2(b) by: (i) keeping n_b inputs from column 2^{k+1} (b-side) and n_a inputs from column 2^k (a-side); each 3-input FA whose column has 2 inputs becomes an HA, with 1 input becomes a wire (`c_b = 0`, no Cout for n_b = 1); (ii) "Without Cin" removes the Cin input and the Cin-HA (Sum = s_a; the HA carry term h = 0, OR has 2 inputs); (iii) Cout (weight 2^{k+2}) exists only when n_b >= 2 (`Cout = AND/all-b-carry = floor(B/2)`). **Naming convention verified numerically:** the FIRST number is the b-count (higher column, 2^{k+1}), the SECOND is the a-count (lower column, 2^k). Block outputs: Sum at 2^k, Carry at 2^{k+1}, optional Cout at 2^{k+2}. Sum/Carry logic is unchanged from 3,3:2 (`Sum = s_a ^ Cin` or `s_a`; `Carry = s_b | c_a | (s_a & Cin)`, `c_a = A[1]`).

| Compressor (Table 6 name) | Inner structure (Table 6) | NEDC (paper) | exact rational | wrong/2^N | MEDC (2^k units) | max err | FOM1 | FOM2 |
|---|---|---|---|---|---|---|---|---|
| 3,3:2 | FA(b) + FA(a) + HA(Cin) + OR3 | 0.08125 | 13/160 | 48/128 | 13/16 = 0.8125 | 10 | 0.4820 | 4.7429 |
| 3,3:2 (Without Cin) | FA(b) + FA(a) + OR2 | 0.0555 | 1/18 = 0.05556 | 16/64 | 1/2 | 9 | 0.3123 | 2.1521 |
| 3,2:2 (Without Cin) | FA(b) + HA(a) + OR2 | 0.03125 | 1/32 | 4/32 | 1/4 | 8 | 0.3744 | 1.6491 |
| 2,3:2 | HA(b) + FA(a) + HA(Cin) + OR3 | 0.10156 | 13/128 | 24/64 | 13/16 | 8 | 0.5779 | 3.8633 |
| 2,2:2 | HA(b) + HA(a) + HA(Cin) + OR3 | 0.07143 | 1/14 | 8/32 | 1/2 | 7 | 0.4617 | 2.1125 |
| 1,3:2 | wire(b) + FA(a) + HA(Cin) + OR3, no Cout | 0.13542 | 13/96 | 12/32 | 13/16 | 6 | 0.7640 | 3.3391 |
| 1,2:2 | wire(b) + HA(a) + HA(Cin) + OR3, no Cout | 0.1 | 1/10 | 4/16 | 1/2 | 5 | 0.7893 | 1.3055 |
| 1,2:2 (Without Cin) | wire(b) + HA(a) + OR2, no Cout | 0.0625 | 1/16 | 1/8 | 1/4 | 4 | 0.4599 | 0.2857 |

Notes: (1) 0.0555 in Table 6 is the rounded value of 1/18 = 0.05556; all other NEDC values match exactly (0.10156 = 13/128, 0.13542 = 13/96, 0.07143 = 1/14). (2) All derivatives only underestimate (max signed error = MEDC, no overestimates; |ED| ∈ {2,4} for with-Cin variants and {2} for without-Cin/2-input variants... specifically 3,3:2 and 2,3:2 and 1,3:2 have {2,4}; 3,3:2-noCin, 3,2:2, 2,2:2, 1,2:2, 1,2:2-noCin have {2} only). (3) "Without Cin" is functionally identical to tying Cin = 0. (4) Text (p. 8): "Regarding FOM1, not all of the derivatives are better than the initial 3,3:2 compressor because FOM1 depends on only compression rate and delay. However, when it comes to FOM2, all of them show better performance than the primary version."

---

## 4. Multiplier architectures (8x8 unsigned, inputs A[7:0], B[7:0], product F[15:0])

All dot diagrams in Figs. 7, 8, 10 use a **stylized PP triangle**: rows r0..r7 (top to bottom) contain 1,3,5,7,9,11,13,15 dots centered on column 7; dot (col c, row r) exists iff |c-7| <= r. Column populations equal a standard 8x8 PP array: columns 0..14 have 1,2,3,4,5,6,7,8,7,6,5,4,3,2,1 PPs; column 15 has none. (Row index is 0 at top = the MSB-ish row; in Design #1 the bottom row r7 contains cols 0..14.) Notation below: "pair (c+1,c)" means adjacent columns c (lower, weight 2^k, a-inputs) and c+1 (higher, weight 2^{k+1}, b-inputs); for a pair with k = c: **Cin weight = 2^c, Sum = 2^c, Carry = 2^{c+1}, Cout = 2^{c+2}**. Box colors in figures: black dots = PPs / pass-throughs, orange dots = Carry outputs, green dots = Sum outputs, purple dots/arrows = carries originating from inexact compressors (Cin/Cout links); light-blue bars = precise (exact) components; dashed blue line = "EXACT" region.

### 4.1 Exact baseline: Dadda's accurate multiplier and 6:2-compressor accurate multiplier [40]
- The paper only names them; **the Dadda structure (number of stages, which columns use HA/FA, final adder type) is not stated**, nor is the 6:2 architecture of [40] (a Master's thesis). Treated as black boxes synthesized under the same conditions (p. 12-13).
- Table 3 values (p. 13): **Dadda**: delay 1.26 ns, P_dyn 576.08 μW, P_leak 6.25 μW, area 1040 μm², PDP 733 fJ, PDAP 763.07×10^-30 J m². **6:2 accurate [40]**: delay 1.37 ns, P_dyn 662.80 μW, P_leak 6.63 μW, area 1112 μm², PDP 917 fJ, PDAP 1019.8×10^-30 J m².
- For reproduction: implement a standard unsigned 8x8 Dadda tree (reduction heights 8->6->4->3->2, i.e. 4 stages, HA/FA per Dadda's rule) followed by a 16-bit ripple-carry adder; verify exact product for all 65536 pairs. For the 6:2-based accurate multiplier use the Fig. 3 6:2 cells (exact 9-input -> 1 sum + 4 carries) in a column tree + final adder. The paper's PPA numbers cannot be matched exactly with Genus/GPDK045; only trends and relative comparisons are meaningful.

### 4.2 Initial approximate design (Fig. 7, p. 8)
- Inputs A[7:0], B[7:0]; output F[15:0]; **no precise component**; uses only the 3,3:2 and 2,2:2 compressor boxes; completes reduction and final addition in **two stages** (Stage #1 and Stage #2).
- **Fig. 7 inventory (decoded from the PDF vector primitives, exact dot counts):** Stage #1 has **12 boxes**. Seven are full 3x3 boxes (6 dots each, pair (c+1,c), 3 PPs per column): pairs (9,8), (7,6), (12,11), (4,3), (10,9), (8,7), (6,5) at their respective row levels. Two are 3-row boxes with 5 dots (one input tied to '0'): pairs (5,4) and (2,1) (3 PPs in the upper column, 2 in the lower). Three are 2-row boxes with 3 dots (one slot tied to '0'): pairs (8,7), (11,10), (14,13) (lower column has 2 dots, higher column 1 dot). Three PPs are not boxed in Stage #1: columns 6, 3 and 0 (each 1 dot, passed down). Total: 7x6 + 2x5 + 3x3 + 3 = 64 PPs. Cin/Cout of several boxes are tied to '0' (purple '0' arrows) - this is what the text calls "not in its simplest form ... loaded with zeros". Stage #2 has 6 boxes at pairs (14,13), (12,11), (10,9), (8,7), (6,5), (4,3) holding 2, 3, 4, 6, 5, 4 input dots respectively, connected by purple carry arrows. F row: F15 = purple dot (F15 is always '0' per text), F14..F1 alternating O/G, F0 = K. Because the MSB columns are approximate, ED is huge: "F15 is currently always equal to '0'. It varies the output by about 2^15=32768 whenever F is supposed to be greater than this number" (p. 8).
- **Ambiguity:** exact slot-by-slot wiring of Fig. 7 is only partly legible (zero-loaded inputs); it is NOT the golden gate. The paper does not give Fig. 7's MED/ER values. Reproduction of Fig. 7 itself is optional.

### 4.3 Design-space sweep with precise components in MSB columns (Fig. 8(a)-(g), pp. 9-10)
Idea: start from Fig. 7 and insert a **chain of precise components at Stage #1** in the most significant columns (cols 13, 12, 11, ...), so that ED of high-weight bits is eliminated; remaining PPs go to derived inexact compressors so that **no more than 3 PPs remain per column at Stage #2** ("At the first stage, the fewest possible compressors are utilized to generate no more than three partial products at Stage #2"). In Stage #2, "proposed compressors in lower bit positions and a ripple-carry adder in higher bit positions compute the final result."

Common structure of Fig. 8(a)-(g):
- **Stage 1 precise chain (MSB side, cols 10..13):** the leftmost (rightmost-column) element is an exact **4:2 compressor** (4 PPs of its column + Cin from the inexact box to its right); then **4:2 compressors** in successive columns; at column 12 a **4:2 compressor with only 3 PP inputs** (4th PP input tied 0) + Cin; at column 13 a **full adder on 2 PPs + Cin** (the "FA" in cols 12/13 wording). Each element's horizontal carry-out (Cout for 4:2s; carry for FA) feeds the Cin of the next element to the left (orange arrows). Vertical Carry and Sum outputs go to Stage #2.
- In (c)-(g) the previous FA in col 12 and HA in col 13 of (b) "are replaced with a 4:2 compressor (with three input partial products) and a full adder, respectively" (p. 9).
- **Helper HA(s) in low columns:** "a few half adders are rarely utilized in the least significant columns to adhere to the policy of no more than three partial products at Stage #2" — present in (a) (col 5), (b) (col 3), (d) (col 3), (f) (col 3); absent in (c), (e), (g). It is not counted among the chain components.
- **Stage 2:** inexact boxes at pairs (2,1), (4,3), (6,5), (8,7) (and additionally (10,9) in (e)-(g)), each a 3,3:2 (3 rows x 2 cols, 6 inputs) except (2,1) which is 3,2:2 (5 inputs, col1 has 2). They are cascaded: box (2,1) Cout -> Cin of (4,3) -> (6,5) -> (8,7) [-> (10,9)] -> Cout of the last box feeds the carry-in of the ripple-carry adder. Each Stage-2 box outputs Sum -> F[c], Carry -> F[c+1]. Box (2,1) has Cin tied 0 (purple dot at its Cin slot in some figures).
- **Ripple-carry adder (exact):** columns 14..9 (6 cells) in (a)-(d); columns 14..11 (4 cells) in (e)-(g). Each cell adds 2 remaining bits + carry-in, outputs F[c], carry to c+1; carry-out of col 14 is F15. F0 is always a pass-through PP (black dot).

| Subfig | # precise chain components | Stage-1 precise chain (cols, right->left) | helper HA | Stage-2 inexact boxes | Stage-2 ripple adder cols |
|---|---|---|---|---|---|
| 8(a) | 1 | HA @13 (2 PPs) | HA @5 | (2,1) 3,2:2; (4,3) 3,3:2; (6,5) 3,3:2; (8,7) 3,3:2 | 14..9 (6) |
| 8(b) | 2 | FA @12 (3 PPs); HA @13 (2 PPs) | HA @3 | same | 14..9 |
| 8(c) | 3 | 4:2 @11 -> 4:2(3PP) @12 -> FA(2PP+Cin) @13 | none | same | 14..9 |
| **8(d) Design #1** | **4** | **4:2 @10 -> 4:2 @11 -> 4:2(3PP) @12 -> FA(2PP+Cin) @13** (Cin of 4:2@10 from inexact box (9,8)) | HA @3 | same | 14..9 |
| 8(e) | 5 | 4:2 @9 -> 4:2 @10 -> 4:2 @11 -> 4:2(3PP) @12 -> FA @13 | none | (2,1),(4,3),(6,5),(8,7),(10,9) [3,3:2] | 14..11 (4) |
| 8(f) | 6 | 4:2 @8 -> ... -> FA @13 | HA @3 | same 5 boxes | 14..11 |
| 8(g) | 7 | 4:2 @7 -> ... -> FA @13 | none | same 5 boxes | 14..11 |

Text notes (p. 10): the chain cannot exceed 7 components without violating the "max 3 PPs at Stage #2" rule, so 8(g) is the longest. The last three designs have shorter ripple-carry adders. Their MED increases (despite more precise components) because the exact ripple adder shrinks; "there is a sudden increase in MED for the fifth multiplier". **PDAEP (Fig. 9, p. 10) has its minimum at 4 components = Fig. 8(d) = Design #1.**

### 4.4 Design #1 = Fig. 8(d) - complete bit-level specification (verified by dot accounting)
All PPs are `PP[c]` = dot at column c (weight 2^c); refer to rows r0..r7 only to identify which dot of a column is used (the stylized rows do not correspond to A_i·B_j terms; for RTL implementation it does not matter which physical PP of a column is routed where because all PPs in a column are equivalent — only the count per column and the compressor function matter!).
This is an important simplification: the stylized dot diagrams only define, per column, how many PPs enter each compressor; any assignment of the column's PPs to the boxes is functionally identical. The counts below are exact.

**Stage #1 (11 components: 7 inexact boxes + 4 chain precise components + 1 helper HA):**

| # | Component | Inputs (column c: number of PPs) | Cin source (weight) | Outputs (weight / destination) |
|---|---|---|---|---|
| I1 | 1,2:2 w/o Cin (box (8,7), rows r0-r1) | col 7: 2; col 8: 1 | tied 0 | Sum->col 7 (stage 2); Carry->col 8 (stage 2). No Cout (b=1) |
| I2 | 1,3:2 with Cin (box (10,9), rows r2-r4) | col 9: 3; col 10: 1 | Cout of I3 (col 9) | Sum->col 9; Carry->col 10. No Cout (b=1) |
| I3 | 3,3:2 with Cin (box (8,7), rows r2-r4) | col 7: 3; col 8: 3 | Cout of I4 (col 7) | Sum->col 7; Carry->col 8; Cout->Cin of I2 (col 9) |
| I4 | 3,2:2 w/o Cin (box (6,5), rows r2-r4) | col 5: 2; col 6: 3 | tied 0 | Sum->col 5; Carry->col 6; Cout->Cin of I3 (col 7) |
| I5 | 3,3:2 with Cin (box (9,8), rows r5-r7) | col 8: 3; col 9: 3 | Cout of I6 (col 8) | Sum->col 8; Carry->col 9; Cout->Cin of E1 (col 10) |
| I6 | 3,3:2 with Cin (box (7,6), rows r5-r7) | col 6: 3; col 7: 3 | Cout of I7 (col 6) | Sum->col 6; Carry->col 7; Cout->Cin of I5 (col 8) |
| I7 | 3,3:2 with Cin (box (5,4), rows r5-r7) | col 4: 3; col 5: 3 | Carry of E5 HA@3 (col 4) | Sum->col 4; Carry->col 5; Cout->Cin of I6 (col 6) |
| E5 | HA @ col 3 (rows r6,r7) | col 3: 2 | - | Sum->col 3; Carry->col 4 (consumed as Cin of I7) |
| E1 | 4:2 @ col 10 (rows r4-r7) | col 10: 4 | Cout of I5 (col 10) | Sum->col 10; Carry->col 11; Cout->Cin of E2 (col 11) |
| E2 | 4:2 @ col 11 (rows r4-r7) | col 11: 4 | Cout of E1 (col 11) | Sum->col 11; Carry->col 12; Cout->Cin of E3 (col 12) |
| E3 | 4:2 with 3 PP inputs @ col 12 (rows r5-r7; 4th PP input tied 0) | col 12: 3 | Cout of E2 (col 12) | Sum->col 12; Carry->col 13; Cout->Cin of E4 (col 13) |
| E4 | FA @ col 13 (2 PPs + Cin) | col 13: 2 | Cout of E3 (col 13) | Sum->col 13; Carry->col 14 (stage 2) |

- Exact 4:2 semantics: `{Cout, Carry, Sum}` from `x1+x2+x3+x4+Cin = Sum + 2·Carry + 2·Cout` with Cout independent of Cin (e.g., `Cout = maj(x1,x2,x3)`, then remaining 0..3 -> Sum = rem[0], Carry = rem[1]). Check: with x4=0 in E3 it still holds exactly.
- Pass-through PPs (not consumed in Stage 1): col 0: 1; col 1: 2; col 2: 3; col 3: 2; col 4: 2; col 5: 1; col 6: 1; col 14: 1. (Total PPs: boxes 3+4+6+5+6+6+6 = 36; exact bars 2+4+4+3+2 = 15; pass 13; 36+15+13 = 64 ✓.)

**Stage #2 (4 inexact boxes + 6-cell exact ripple-carry adder at cols 9..14; F0 pass-through):**
Stage-2 input counts per column (verified): col0:1, col1:2, col2:3, col3:3, col4:3, col5:3, col6:3, col7:3, col8:3, col9..14: 2 each. Total 36 bits.

| # | Component | Inputs | Cin source | Outputs |
|---|---|---|---|---|
| S1 | 3,2:2 w/o Cin, pair (2,1) | col 1: 2 (PPs); col 2: 3 (PPs) | tied 0 | Sum->F1; Carry->F2; Cout->Cin of S2 (col 3) |
| S2 | 3,3:2 with Cin, pair (4,3) | col 3: 3 (HA@3 Sum + 2 PPs); col 4: 3 (I7 Sum + 2 PPs) | Cout of S1 | Sum->F3; Carry->F4; Cout->Cin of S3 (col 5) |
| S3 | 3,3:2 with Cin, pair (6,5) | col 5: 3 (I4 Sum, I7 Carry, 1 PP); col 6: 3 (I4 Carry, I6 Sum, 1 PP) | Cout of S2 | Sum->F5; Carry->F6; Cout->Cin of S4 (col 7) |
| S4 | 3,3:2 with Cin, pair (8,7) | col 7: 3 (I1 Sum, I3 Sum, I6 Carry); col 8: 3 (I1 Carry, I3 Carry, I5 Sum) | Cout of S3 | Sum->F7; Carry->F8; Cout = carry-in of ripple cell col 9 |
| R9..R14 | 6 exact full-adder cells (ripple-carry adder) | 2 bits per column: col9 (I2 Sum, I5 Carry), col10 (I2 Carry, E1 Sum), col11 (E1 Carry, E2 Sum), col12 (E2 Carry, E3 Sum), col13 (E3 Carry, E4 Sum), col14 (pass PP col14, E4 Carry) | R9 from S4 Cout; each from previous cell | Sum->F9..F14; carry out of R14 -> F15 |
| - | F0 = pass-through PP of col 0 | - | - | F0 |

- Output bit colors in Fig. 8(d): F15 orange (carry), F14..F9 green (sums), F8 orange, F7 green, F6 orange, F5 green, F4 orange, F3 green, F2 orange, F1 green, F0 black - consistent with the spec above.
- **Ambiguities in Design #1 (flag):** (1) The paper does not print Boolean equations for the 4:2 blocks; only exact behavior matters functionally since they are precise. (2) The pairing/name convention (b = higher col) was established from Table 6 NEDC matching, not stated in text. (3) In Stage 2, the cascade Cin = previous box Cout is drawn as purple arrows; functionally each 3,3:2 box's Cin is the previous lower-pair box's Cout. An alternative reading (all Cins tied 0) would change MED/ER; the golden Table 4 values (MED 297.9, ER 66.9%) decide. (4) Helper HA@3 exists only to keep <= 3 stage-2 bits in cols 3/4.

### 4.5 Truncation sweep (Fig. 10(a)-(g), p. 11) and Design #2 = Fig. 10(f)
Truncation is applied to **Design #1 (Fig. 8(d))** ("Figure 10 shows the first proposed approximate multiplier, Design #1, with different numbers of truncated columns"). For k truncated columns (k = 1..7 for (a)..(g)):
- A vertical red dashed line marks the truncation boundary; all PP dots in **columns 1..k are removed (red X) except ONE PP per column** (the single "kept" PP is the one that was a pass-through in D1, e.g. col c keeps its dot at row 7-c; in Fig. 10(f): col1 keeps r6, col2 r5, col3 r4, col4 r3, col5 r2, col6 r1). Column 0 keeps its only PP (never X-ed).
- Number of X-ed PPs = k(k+1)/2: 1, 3, 6, 10, 15, **21**, 28 for (a)..(g). X positions in (f): col 6 rows r2..r7 (6), col 5 rows r3..r7 (5), col 4 r4..r7 (4), col 3 r5..r7 (3), col 2 r6,r7 (2), col 1 r7 (1).
- The kept single PP of each truncated column c (c = 0..k) bypasses all compressors and appears directly on output **F_c** (black K dots in Stage-2 row 1 and in the F row). For k=6: F0..F6 are single-PP bits (7 AND gates remain). In (a)-(e) the low-order Stage-1/Stage-2 boxes are progressively modified/removed as their columns vanish (e.g. in (a) the Stage-2 box (2,1) is replaced by an exact 3-row bar at col 2; in (d) an exact 3-row bar appears at col 5); (f) and (g) details below.

**Design #2 = Fig. 10(f) (k = 6 truncated columns; exact spec, verified):**
- Truncated columns: 1..6 (dashed line between col 7 and col 6). X-ed (removed) PPs: 21. Kept PPs: col0 r7 -> F0; col1 r6 -> F1; col2 r5 -> F2; col3 r4 -> F3; col4 r3 -> F4; col5 r2 -> F5; col6 r1 -> F6. (All 7 go straight to the output; no adders.)
- **Stage #1 (cols >= 7):**
  - I1': 1,2:2 w/o Cin, pair (8,7), rows r0-r1 (col 7: 2 PPs, col 8: 1 PP); no Cin, no Cout.
  - I2': 1,3:2 with Cin, pair (10,9), rows r2-r4 (col 9: 3, col 10: 1); Cin = Cout of I3'.
  - I3': 3,3:2 with Cin, pair (8,7), rows r2-r4 (3+3); Cout -> Cin of I2'; Sum->col7, Carry->col8, Cout->col9.
  - I4': 3,3:2 with Cin, pair (9,8), rows r5-r7 (col 8: 3, col 9: 3); **Cin = Carry of new FA@7 (col 8)**; Sum->col8, Carry->col9, Cout->col10 (to Cin of E1').
  - **New exact component: FA @ col 7** on the 3 PPs of col 7, rows r5-r7 (replaces the removed inexact boxes (7,6) and (5,4) and the helper HA@3 of D1); no Cin; Sum->col7, Carry->col8 (consumed as Cin of I4').
  - Exact chain: E1' 4:2 @10 (4 PPs r4-r7; Cin = Cout of I4') -> E2' 4:2 @11 (4 PPs; Cin = E1' Cout) -> E3' 4:2 with 3 PPs @12 (4th tied 0; Cin = E2' Cout) -> E4' FA @13 (2 PPs r6,r7 + Cin = E3' Cout). Outputs: Sum@10, Carry@11; Sum@11, Carry@12; Sum@12, Carry@13; Sum@13, Carry@14 (all to Stage 2).
  - Pass-through to Stage 2: col 14 PP (1). (Total PPs: I1' 3 + I2' 4 + I3' 6 + I4' 6 = 19; FA@7 3; chain 4+4+3+2 = 13; kept output PPs 7; pass col14 1; removed 21; sum = 64 ✓.)
- **Stage #2:** one 3,3:2 box S4' at pair (8,7) (6 inputs: col 7 = I1' Sum, I3' Sum, FA@7 Sum; col 8 = I1' Carry, I3' Carry, I4' Sum; Cin tied 0), outputs Sum->F7, Carry->F8, Cout -> carry-in of the 6-cell exact ripple-carry adder at cols 9..14 (same per-column inputs as D1: col9 = I2' Sum, I4' Carry; col10 = I2' Carry, E1' Sum; col11 = E1' Carry, E2' Sum; col12 = E2' Carry, E3' Sum; col13 = E3' Carry, E4' Sum; col14 = pass PP, E4' Carry; carry out of col14 = F15). Outputs F1..F8 from Stage 2/cascade (F1..F6 = kept PPs); F0 = kept PP.
- **Removed relative to Design #1:** Stage-1 boxes I4 (3,2:2 @(6,5) r2-r4), I6 (3,3:2 @(7,6) r5-r7), I7 (3,3:2 @(5,4) r5-r7), helper HA@3; Stage-2 boxes S1 (2,1), S2 (4,3), S3 (6,5); plus the 21 PPs.
- **Ambiguities in Design #2 (flag):** (1) The exact X-ed set is "all PPs of columns 1..6 except one per column"; the paper's text only says "truncation of the least significant columns ... eliminates several compressors ... and leads to fewer AND gates during partial product generation". Read literally from Fig. 10(f), the kept PPs are NOT zeroed; they form F0..F6 directly. If instead one zeroed whole columns (F0..F6 = 0), MED/ER would change; golden values (MED 409.7, ER 94.5%) decide. (2) Whether the new col-7 FA has a Cin tied 0 (drawn with no incoming arrow) - yes. (3) The paper does not state the corner case values of truncated bits as constants.

---

## 5. Evaluation results

### 5.1 Table 3 (p. 13) - accurate baselines vs proposed designs
Conditions (p. 12-13): synthesizable structural VHDL; Synopsys Design Compiler; 45 nm technology node; **1 V power supply**. Frequency constraint, toggle rate/activity, wireload/library name: **not stated**.

| Multiplier | Delay (ns) | Power Dynamic (μW) | Power Leakage (μW) | Area (μm²) | PDP (fJ) | PDAP ×10^-30 J m² |
|---|---|---|---|---|---|---|
| Dadda's Accurate Multiplier | 1.26 | 576.08 | 6.25 | 1040 | 733 | 763.07 |
| Accurate Multiplier by 6:2 Compressors [40] | 1.37 | 662.80 | 6.63 | 1112 | 917 | 1019.8 |
| Proposed Design #1 (Approximate) | 0.85 | 369.13 | 4.77 | 786 | 318 | 249.82 |
| Proposed Design #2 (Approximate) | 0.80 | 226.35 | 2.96 | 492 | 183 | 90.22 |

Derived comparisons (computed from the table): D1 vs Dadda: delay -32.5%, total power -35.8% (373.90 vs 582.33 μW), area -24.4%, PDP -56.6%, PDAP -67.3%. D2 vs Dadda: delay -36.5% (paper), total power -60.6% (paper; 229.31 vs 582.33 μW), area -52.7% (paper), PDP -75.0%, PDAP -88.2%. D2 vs 6:2 accurate: delay -41.6%, total power -65.7%, area -55.8%.

### 5.2 Table 4 (p. 13) - proposed vs previous approximate multipliers
Boldface in the original marks the best value per column. MED/NED of prior designs [13]-[21] were extracted from the original papers (footnote); their hardware numbers were re-synthesized under the same conditions.

| Multiplier | MED* | NED* ×10^-3 | ER (%) | Delay (ns) | Dyn power (μW) | Leakage (μW) | Area (μm²) | PDP (fJ) | PDAP ×10^-30 J m² | PDAEP ×10^-33 J m² |
|---|---|---|---|---|---|---|---|---|---|---|
| Proposed Design #1 | 297.9 | 4.58 | 66.9 | 0.85 | 369.13 | 4.77 | 786 | 318 | 249.82 | 74.43 |
| Proposed Design #2 | 409.7 | 6.30 | 94.5 | **0.80** | 226.35 | 2.96 | **492** | 183 | **90.22** | 36.96 |
| [13] | 1190 | 18.3 | 91.4 | 1.01 | 194.62 | 3.18 | 570 | 200 | 113.82 | 135.45 |
| [14] | 455.2 | 7.00 | 99.8 | 0.90 | 206.38 | **2.95** | 545 | 188 | 102.65 | 46.72 |
| [15] | 3480 | 53.5 | 99.8 | 1.15 | 267.90 | 4.06 | 758 | 313 | 237.19 | 825.46 |
| [16] | 1157 | 17.8 | 85.4 | 1.11 | 235.01 | 4.00 | 636 | 265 | 168.71 | 195.27 |
| [17] | 944.7 | 14.5 | 97.5 | 0.94 | 253.05 | 3.32 | 696 | 241 | 167.60 | 158.33 |
| [18] | 87.1 | 1.3 | 66.5 | 1.14 | 449.69 | 5.64 | 961 | 519 | 498.65 | 43.45 |
| [19] | **0.17** | **2.61×10^-3** | **47.0** | 1.26 | 530.41 | 5.73 | 978 | 676 | 660.36 | **0.112** |
| [20] | 502.9 | 7.73 | 79.9 | 1.20 | 430.19 | 5.19 | 913 | 522 | 477.14 | 239.95 |
| [21] | 3291 | 50.6 | 99.1 | 1.11 | **149.61** | 3.04 | 598 | **169** | 101.31 | 333.39 |

Golden checks for the re-implementation: NED = MED/65025 (D1: 297.9/65025 = 4.581e-3; D2: 409.7/65025 = 6.301e-3; [13]: 1190/65025 = 18.3e-3; [19]: 0.17/65025 = 2.61e-6 ✓). ER(Design #1) = 66.9%, ER(Design #2) = 94.5%.

### 5.3 Claims in Sec. IV-A and Sec. V and their arithmetic (pp. 12-13, 16-17)
- Table 3: "They completely outperform the accurate multiplier made by 6:2 exact compressors [40]. Additionally, the second proposed multiplier operates **36.5% faster**, consumes **60.6% less power**, and occupies **52.7% less area** than Dadda's multiplier". Check: (1.26-0.80)/1.26 = 36.5%; (582.33-229.31)/582.33 = 60.6%; (1040-492)/1040 = 52.7% ✓.
- Abstract/Sec. V: "nearly **11.11% higher speed** for the second proposed design over the fastest existing approximate multiplier" ([14], 0.90 ns -> 0.80 ns: 11.11% ✓).
- Delay: "Both of the proposed approximate multipliers outperform all of the previous designs in terms of speed, and they are the fastest approximate multipliers." (D1 0.85 ns < [14] 0.90 ns.)
- Accuracy: "In terms of MED and NED, the presented designs have higher accuracy than the previous multipliers, except [18, 19]." ... "Design #1 has the lowest ER, again except [18, 19]." ([18] ER 66.5% < D1 66.9% < [19] 47.0%.)
- Power: "Although the suggested multipliers do not consume the least amount of power, their dynamic and leakage power dissipation are quite reasonable" ([21] lowest dynamic 149.61 μW; [14] lowest leakage 2.95 μW).
- Area: "Design #2 occupies the least area, nearly **9.7% smaller than [14]**, which is the second smallest multiplier" ((545-492)/545 = 9.72% ✓).
- PDP: "[21] has the lowest PDP factor. Design #2 is the runner-up." (169 vs 183 fJ.)
- PDAP: "Design #2 is the outright winner and surpasses [21] by **10.9%**" ((101.31-90.22)/101.31 = 10.95% ✓). Also Sec. V: "Design #2 has the lowest PDAP, **86.34% lower than [19]**" ((660.36-90.22)/660.36 = 86.34% ✓).
- PDAEP: "After [19], Design #2 has the highest performance in terms of PDAEP. ... [19] is almost an accurate multiplier. It is as slow as the Dadda's multiplier, and dissipates nearly the same amount of power and area as the Dadda's multiplier does." (D2 36.96 vs [19] 0.112; [14] 46.72 vs D2 36.96: D2 second best.)
- Sec. V conclusion 1: "It is quite unfair to assess a compressor only by its individual performance. Despite initial unsatisfactory results (e.g. by FOM1 and FOM2), the final outcome might ironically be gratifying as the compressor gets involved in the structure of a multiplier."
- Sec. V conclusion 2: approximate blocks must give significant gains over precise counterparts; [19] fails the balance (negligible NED, poor hardware); proposed designs "reach an excellent compromise".
- Sec. V conclusion 3: error pattern matters: "[15] images are utterly dark, whereas [21] keeps the general structure, although both have almost the same MED and ER" (Table 4: [15] MED 3480, ER 99.8%; [21] MED 3291, ER 99.1%).

### 5.4 Curve data (Figs. 9 and 11; qualitative, read from plots)
- Fig. 9 (p. 10): PDAEP (×10^-33 J m²) vs number of precise-component columns (1..7): bars approx. 235, 143, 97, **74 (Fig. 8(d), Design #1 = 74.43 in Table 4)**, 94, 90, 88. Minimum at 4.
- Fig. 11 (p. 12): vs number of truncated columns (1..7): MED (red, left axis 300..500): approx. 298 (k=1), 305, 315, 330, 355, **410 at k=6 (D2 = 409.7)**, ~520 (k=7); PDAP (blue, right axis 54..204): monotonically decreasing, ~intersecting MED between k=5 and k=6 (text: "Their intersection, which stands in between five and six, is the point with the maximum efficiency"). Untruncated Design #1 (k=0): MED 297.9, PDAP 249.82 (Table 4); Design #2 (k=6): MED 409.7, PDAP 90.22. Exact per-k values: **not stated** (figure only).

---

## 6. Image-sharpening application (Sec. IV-B, pp. 13-16)

### 6.1 Setup as stated
- **Image set:** Local Image Sharpness Database [41, 42] (URL in [42]: http://vision.eng.shizuoka.ac.jp/pluginfile.php/71/mod_page/content/9/sharpnessmapdb.zip); "six colored images with **384×284** pixels in size". Names (Figs. 12, 14-18): squirrel, dragon, flower, monkey, orchid, peacock (6 images).
- **Platform:** approximate multipliers "coded in C++"; I/O image manipulation with Numpy, Scikit-image and Pillow in Python 3.6; MacBook Pro, 2.6 GHz 6-Core Intel Core i7, 16 GB RAM.
- **Pixels:** 8-bit unsigned integers.
- **Algorithm:** `S = I + 1.5 × (I - B)` (eq. 12), where B is a Gaussian blur of I: `B(x,y) = (1/273) Σ_{i=-2}^{2} Σ_{j=-2}^{2} G(i+3, j+3) · I(x-i, y-j)` (eq. 14), with the 5×5 kernel (eq. 13):
```
G = [ 1  4  7  4  1
      4 16 26 16  4
      7 26 41 26  7
      4 16 26 16  4
      1  4  7  4  1 ]      (sum = 273)
```
- **Multiplier invocation:** "The sharpening kernel is a sliding window that is multiplied by the whole image pixels. For the multiplication part, the system multiplication function, as an accurate multiplier, is called. Then, the same procedure is repeated by replacing the system multiplier with one of the approximate multipliers coded in C++." So each kernel tap × pixel product uses an 8x8 approximate multiplier; the accurately sharpened image is the reference. **Not stated:** how intermediate values are quantized/rounded (e.g., B rounding, the ÷273 division, the 1.5×, final rounding and clamping to 0..255), whether each RGB channel is processed separately, how negative intermediate values are handled, the operand width used for the 6-bit kernel coefficients, and whether multiplication happens before or after the /273 normalization. These must be chosen by the re-implementer and validated against the reported PSNR/SSIM range.
- **Metrics:** PSNR eq. (15): `PSNR = 20 log10(MAX_f / sqrt(MSE))`; MSE eq. (16) over n×m pixels; SSIM eq. (17)-(18): `SSIM(x,y) = [(2μxμy + C1)(2σxy + C2)] / [(μx² + μy² + C1)(σx² + σy² + C2)]` (α=β=γ=1 in eq. 17). Values: C1, C2, MAX_f, data range, channel handling and window size: **not stated**.

### 6.2 Reported results - Table 5 (p. 15; mean over all six samples; vs accurately sharpened image)
| Approximate Multiplier | SSIM | PSNR (dB) |
|---|---|---|
| Proposed Design #1 | 0.946871 | 28.29 |
| Proposed Design #2 | 0.892929 | 22.47 |
| [13] | 0.943720 | 31.86 |
| [14] | 0.039266 | 7.38 |
| [15] | 1×10^-6 | 6.69 |
| [16] | 0.910600 | 24.96 |
| [17] | 0.918917 | 30.51 |
| [18] | 0.984473 | 35.95 |
| [19] | 0.999428 | 60.9 |
| [20] | 0.159800 | 7.84 |
| [21] | 0.487409 | 10.28 |

(Accurate/system multiplier would be SSIM = 1, PSNR = infinite by definition; not in table.) Observations in text (p. 14): [19] best (nearly accurate) but poor hardware; [14, 15, 20] "fail to produce satisfactory results" and give dark images; visual results in Fig. 12: (a) original, (b) system multiplier, (c) Design #1, (d) Design #2, (e) [15], (f) [20], (g) [14], (h) [18], (i) [17], (j) [19], (k) [16], (l) [13], (m) [21]; Appendix II Figs. 14-18 repeat for the other five images.

### 6.3 Error-pattern / heat-map analysis (p. 14, Fig. 13 p. 16)
- Hypothesis: the failing multipliers' dark images occur because "they produce higher error values when small numbers are multiplied. The idea comes from the fact that the kernel ... consists of small numbers."
- Verification: for each approximate multiplier a **256×256 matrix** is built where cell (i,j) = |ED of product i×j|; rendered as heatmaps (Fig. 13; color scale 0 -> 5000 -> >10000; darker = larger absolute error). Panels: (a) Design #1, (b) Design #2, (c) [13], (d) [14], (e) [15], (f) [16], (g) [17], (h) [18], (i) [19], (j) [20], (k) [21].
- Findings: for [14], [15], [20] "larger absolute errors occur on either the top or the left borders, where smaller numbers are multiplied." For multipliers with desirable application performance (including the proposed ones), "the same borders/areas ... are almost light." [18], [19] maps are almost uniformly light; [16], [17] show structured error regions at larger operands; [21] has large errors across the map.
- Conclusion (p. 17): "alongside MED, NED, and ER, the error pattern of an approximate multiplier can directly affect the results of an image processing application ... Although both multipliers [15] and [21] have almost the same MED and ER, their error patterns determine the eventual outcome. Besides, an approximate multiplier might not be appropriate for a specific application despite having a satisfactory outcome for another one."

---

## 7. Other experiments / analysis present in the paper
- **Compressor FOM analysis** (Sec. II, pp. 3-7): Table 2 and discussion (see Sec. 2.3/2.4); FOM1 ranking vs FOM2 ranking; argument that compressor-level metrics mispredict multiplier-level value.
- **Figs. 4-6**: compressor-count/row-count comparisons vs 4:2 inexact compressors (3 proposed compressors = 6 4:2s for 4 PPs/col; 3,3:2 + 2,2:2 removes a row for 5 PPs/col; two fewer rows for 6 PPs/col).
- **Design-space sweeps**: Fig. 8/Fig. 9 (precision chain, 1..7) and Fig. 10/Fig. 11 (truncation, 1..7) with the selection rules (min PDAEP; MED/PDAP intersection between 5 and 6, choose 6 for hardware efficiency).
- **Hardware comparison** with two accurate multipliers and nine prior approximate multipliers (Tables 3-4); error metrics of prior works taken from original papers.
- **Application-level analysis**: Table 5, Figs. 12-13, Appendix II Figs. 14-18 (visual results for dragon, flower, monkey, orchid, peacock).
- **No appendix besides** Appendix I (Table 6) and Appendix II (Figs. 14-18). No power model equation beyond PDP/PDAP/PDAEP; no delay breakdown; no error-probability derivations beyond Table 1; no int8/neural-network experiment.
- **Future work (p. 17):** suitability in other applications (expected to succeed "because of their moderately low MED and almost uniform error pattern"); more multicolumn inexact compressors; transistor-level optimizations (paper targets gate-level designs).

---

## 8. Concrete reproduction checklist

### 8.1 Files / functions to write (suggested layout; only `research/karimi_digest.md` is created by this task)
Python (bit-accurate golden models first):
- `python/compressors.py`
  - `approx_comp(a_bits, b_bits, cin, has_cin=True)` implementing the generic multicolumn compressor (n_a/n_b in 1..3): `s_a=A&1; c_a=A>>1; s_b=B&1; c_b=B>>1; S = s_a^cin if has_cin else s_a; Carry = s_b | c_a | (s_a&cin if has_cin else 0); Cout = c_b if n_b>=2 else 0` (note: for n_b=1, c_b is always 0 anyway). Returns `(Sum, Carry, Cout, exact, inexact, ed=exact-inexact)`.
  - `compressor_metrics(n_a, n_b, has_cin)`: enumerate 2^(n_a+n_b+has_cin) patterns; check 48/128 wrong rows, MEDC, NEDC; assert Table 6 NEDC values (tolerance 1e-5; note 0.0555 vs 1/18).
  - `table1_dump()`: reproduce the 32 grouped rows (Σin, Σb, Σa, Cin, check/cross marks vs exact mod 8, ED = inexact-exact, P(row)); assert 12 grouped wrong rows, 48/128, MEDC 13/16, NEDC 13/160.
  - `exact_42(x1,x2,x3,x4,cin)` -> (Sum, Carry, Cout) with `total=x1+x2+x3+x4+cin; Cout=maj(x1,x2,x3); rem=total-2*Cout; Sum=rem&1; Carry=(rem>>1)&1` (any exact split with Cout independent of cin).
- `python/multipliers.py`
  - `mult_exact(a,b)` (reference product); `mult_6to2(a,b)` (exact 6:2-based model or just exact product for error checks); `mult_d1(a,b)` and `mult_d2(a,b)` implementing the Stage-1/Stage-2 netlists of Sec. 4.4 and 4.5 bit-accurately (use per-column PP counts; within a column PPs are interchangeable — simplest is to assign arbitrary distinct A_i·B_j with i+j=c to each consumer slot).
  - `error_metrics(fn)`: loop over all 65536 (a,b) in 0..255: MED = mean(|exact-approx|), NED = MED/65025, ER = % of pairs with nonzero ED, plus mean signed error (bias), error histogram, max |ED|, and 256×256 |ED| map.
  - `heatmap.py`: 256x256 ED matrix + restricted metrics (e.g., MED over a,b in 0..41 — "small operand" subset) for correlation with Table 5; compare D1/D2 vs prior designs if prior designs are coded.
- `python/image_sharpen.py`: 6 images from the Local Image Sharpness Database (or any 384×284 color substitutes if the DB is unavailable — note results will differ); implement S = I + 1.5(I-B) with B = conv(I, G)/273; plug in `mult_exact` vs `mult_d1`/`mult_d2` via the same quantized 8-bit × 8-bit tap products; compute PSNR/SSIM vs exact-sharpened image; average over 6 images; report the rounding/clamping pipeline explicitly (paper is silent: document your choice, e.g. round-half-up B to 8-bit, S computed in float then round/clamp to 0..255, per RGB channel, full-image vs channel-wise SSIM). Sanity target: D1 PSNR ~28 dB / SSIM ~0.95, D2 ~22 dB / SSIM ~0.89; exact ranking of very bad multipliers should show near-zero SSIM only if their small-operand error is large — tolerant to pipeline details.
- `scripts/synth.tcl` (Genus) + `scripts/report_parse.py`.

Verilog:
- `rtl/approx_comp.v`: parameterized `comp_nb_na` (NB=1..3, NA=1..3, HAS_CIN=0/1) implementing the same equations (HA = XOR/AND, FA = sum/carry); plus explicit wrapper modules named per Table 6 (`comp_3_3_2`, `comp_3_3_2_nocin`, `comp_3_2_2_nocin`, `comp_2_3_2`, `comp_2_2_2`, `comp_1_3_2`, `comp_1_2_2`, `comp_1_2_2_nocin`) for synthesis as standalone blocks if Table 2/6 PPA comparison is desired.
- `rtl/exact_blocks.v`: `ha`, `fa`, `exact_42` (4 PPs + cin -> Sum, Carry, Cout), `ripple_adder_cell`.
- `rtl/mult_dadda_8x8.v`: standard unsigned 8x8 Dadda (heights 8->6->4->3->2, HAs/FAs, 14-bit CPA + final bits, F[15:0] exact); `rtl/mult_6to2_8x8.v`: 6:2 exact compressor tree + CPA (structure of [40] not given — document your choice).
- `rtl/mult_d1.v`: explicit structural netlist of Sec. 4.4 (Stage 1 boxes I1..I7, E5, E1..E4; Stage 2 S1..S4 + 6 ripple cells; F0 pass). `rtl/mult_d2.v`: Sec. 4.5 (Stage 1 I1'..I4', FA@7, E1'..E4'; Stage 2 S4' + 6 ripple cells; F0..F6 = kept PPs).
- `tb/tb_mult.v`: exhaustive check vs `a*b` (assert D1/D2 error statistics constants MED/ER as sanity, or output product table to file and compare with Python).
- Optional: structural versions of the 7 Fig. 8 variants (a)-(c),(e)-(g) and 5 Fig. 10 variants for sweep curves.

### 8.2 Golden values (the key gate)
1. **Compressor Table 1/6 (exact, must match bit-for-bit):** 3,3:2: 48/128 wrong patterns; MEDC = 13/16 = 0.8125 (units 2^k); max(error) = 10; NEDC = 13/160 = 0.08125; erroneous grouped rows = 12 listed in Sec. 3.3; |ED| ∈ {2,4}; all errors are underestimates. Table 6 NEDCs: 0.08125; 0.0555 (~1/18); 0.03125; 0.10156; 0.07143; 0.13542; 0.1; 0.0625.
2. **Multiplier error metrics (Table 4) - primary gate:** Design #1: **MED = 297.9, NED = 4.58×10^-3, ER = 66.9%**; Design #2: **MED = 409.7, NED = 6.30×10^-3, ER = 94.5%**. (NED = MED/65025.) Note: MED values in Table 4 are printed to 1 decimal; expect small rounding differences (±0.05). If your D1 yields a very different MED/ER, debug in this order: (a) compressor naming (first number = b/higher column) — verified from Table 6; (b) Stage-2 cascaded Cin vs tied 0; (c) helper HA@3 feeding I7 Cin; (d) E3 4:2 with 3 PPs + Cin; (e) Cin of E1 = Cout of I5 (col 10); (f) Design #2 kept PPs routed to F0..F6 (not zeroed); (g) FA@7 feeding I4' Cin.
3. **PPA targets (paper, Synopsys DC 45 nm 1 V - for trend comparison only):** Tables 3 and 4 copied above; relative trends to expect from your own synthesis: D2 < D1 < Dadda in delay and area; D1/D2 delays well below Dadda; D2 area ≈ 0.47× Dadda; D2 dynamic power lowest among the three accurate-vs-proposed.
4. **Application (soft gate):** D1 PSNR 28.29 / SSIM 0.946871; D2 22.47 / 0.892929; [19] 60.9 / 0.999428; failing designs [14, 15, 20] PSNR < 8.5 / SSIM < 0.2 (if you also code prior designs).

### 8.3 Synthesis setup with Cadence Genus + GPDK045 (our environment; paper used Synopsys DC, 45 nm, 1 V)
- **Library/corner/voltage:** GPDK045 45 nm, typical corner, VDD = 1.2 V (paper 1.0 V; absolute numbers will differ — compare *ratios* and rankings, and note the difference explicitly). No wireload or use the library default; document it.
- **Same flow for all designs** (Dadda, 6:2 accurate, D1, D2; optionally the 7 Fig. 8 and 7 Fig. 10 variants + standalone compressors): read structural Verilog (`read_hdl -v2001`), `elaborate`, constrain all inputs with identical input/output delays and a fixed clock (e.g., 10 ns or `set_max_delay` generous enough that timing is unconstrained for area-only synthesis; for a meaningful "delay" metric use either (i) `report_timing` critical path with no over-constraint, or (ii) sweep clock period until timing fails and record max frequency; report the exact method). Set `set_max_area 0`? — rather keep Genus defaults and `syn_generic; syn_map; syn_opt` identically for all.
- **Area:** `report_area` (cell area in μm², exclude physical-only cells) -> sum combinational + sequential (none, purely combinational).
- **Delay:** worst-case arrival at F[15:0] in `report_timing` (ns). Since all designs are combinational, report longest path from any input port to any output port.
- **Power:** paper reports Dynamic + Leakage; their switching activity/frequency is **not stated** ("not stated"), so dynamic power is not reproducible. Genus power requires activity: without a VCD/SAIF, either (a) report leakage only (`report_power` leakage) and justify, or (b) apply a declared uniform activity model (e.g., `set_switching_activity -toggle_rate 0.1 -static_probability 0.5` on all inputs; document) and label dynamic power "under assumed default activity, not comparable to paper's absolute values". For PDP/PDAP, use whichever power you justify and clearly mark the assumption; the paper's numbers used DC default power estimation with unspecified activity.
- **Table-4-style composite metrics:** reproduce the paper's arithmetic to compare shapes: PDP = (Pdyn+Pleak)*Delay; PDAP = PDP(fJ)*Area(μm²)/1000 [paper unit ×10^-30 J m²]; PDAEP = PDAP*MED/1000 [×10^-33 J m²]; note the unit-scale quirk (Sec. 2.2).
- **Note on Dadda/6:2 baselines:** exact structure of the paper's Dadda and of [40] are not stated; your synthesized baselines will not match 1.26 ns / 1040 μm² etc. Use them only for relative speed/area/power ratios and state this.

### 8.4 Candidate "new finding" angles for the report (2-3; each is a testable extension beyond the paper)
1. **Sign bias and error structure vs ER (bias analysis).** All eight compressor variants are strictly one-sided (inexact <= exact; mean signed error = MEDC for every derivative; Table 1's ED sign contradicts eq. (3)). Measure signed error distribution of D1 and D2 over all 65536 inputs: mean signed error, variance, fraction of exact results (1-ER), error histogram by magnitude. Expected insight: D2's 94.5% ER still yields SSIM 0.893 / PSNR 22.5 dB because errors are small and one-sided; ER alone is not predictive (compare [13] ER 91.4% -> PSNR 31.9 dB vs D2 ER 94.5% -> 22.5 dB; MED 409.7 vs 1190). Test whether a pure-bias model (approx ≈ exact - constant) predicts the sharpening behavior or whether variance/pattern is essential.
2. **Small-operand ("kernel-weighted") error metric predicts application quality better than global MED/NED/ER.** Build the 256×256 |ED| maps for D1/D2; define a restricted metric over small operands (e.g., MED for a in 0..41 or 25-kernel-weighted distribution; the Gaussian kernel taps are 1..41) and compare its ranking of D1, D2 and prior designs against Table 5 PSNR/SSIM. Hypothesis: small-operand error, not global MED, separates [14,15,20] from D1/D2; quantify the rank correlation. The paper asserts this qualitatively via heatmaps; a quantitative restricted metric + heatmap reproduction is a concrete new result (and explains why D1/D2 maps are "light" on the borders: their low-column boxes affect only low-weight columns but also depend on high-weight PPs (b-inputs) -> need direct computation).
3. **PDAP/PDAEP re-evaluation under GPDK045 1.2 V + Genus and audit of the paper's unit scaling.** Re-synthesize D1/D2 and (optionally) the Fig. 8/Fig. 10 sweeps in our flow; verify the paper's `PDAP = PDP_fJ · Area_μm² / 1000` normalization (physical unit is 10^6 off); show whether the D1-vs-D2 crossover (PDAEP 74.43 vs 36.96) and the Fig. 11 intersection between k=5 and k=6 survive at 1.2 V and with Genus area/delay; optionally extend to an int8 dot-product/convolution error model: bias accumulates linearly with the number of taps while random error grows as sqrt(N), so one-sided truncation bias (D2) may or may not be acceptable depending on activation statistics — a direct test of the paper's future-work claim that the multipliers will be "successful in most applications".

---

### Appendix A. Quick ambiguity list (for resolution by matching Table 4)
1. Table 1 ED sign (inexact - exact) vs eq. (3) (exact - inexact): Eq. (3) + nonnegative convention is the right model; Table 1 prints negative values. All errors are underestimates.
2. Exact reference outputs in Table 1 for Σin = 8,9,10 are taken mod 8 (3-bit outputs), not clipped.
3. Compressor name ordering: first index = number of b-inputs (higher column 2^{k+1}), second = a-inputs (lower column 2^k); verified by exact NEDC match for all 8 entries.
4. For n_b = 1 variants (1,3:2 and 1,2:2), Cout does not exist (always 0); "Without Cin" == Cin tied to 0.
5. Log base in FOM1 not stated; delays/powers in Tables 2/6 (compressor-level) are not printed, so FOM values cannot be audited.
6. Fig. 7 (initial design) slot-by-slot zero ties are only partially legible; it is not a golden reference. Fig. 8(a)-(c),(e)-(g) and Fig. 10(a)-(e),(g) were summarized from vector decode; only Fig. 8(d) (Design #1) and Fig. 10(f) (Design #2) are required for the Table 4 gate and are fully specified above.
7. Design #1 Stage-2 cascade Cins (previous Cout) and Design #2 kept-PP outputs F0..F6 are read from the figures; both are consistent with every dot, color and arrow. If Table 4 MED/ER mismatch occurs, these are the first knobs to vary.
8. Dadda and 6:2-accurate baseline structures not stated; paper gives only their PPA numbers.
9. Image-sharpening implementation details (rounding, clamping, channel handling, MAX_f, C1/C2, SSIM window, how the kernel coefficients are fed to the 8x8 multiplier, exact image filenames) are not stated; only the kernel, formula, image count/size and Table 5 numbers are.
10. Synthesis: library name, wireload, clock/frequency, toggle rate/activity are not stated; voltage is 1 V in the paper vs 1.2 V for GPDK045. PDAP/PDAEP tabulated units involve a 10^-6 scaling vs physical fJ·μm².
11. ER has no printed formula; interpreted as fraction of the 65536 input pairs with nonzero ED (consistent with "frequency of error" and with values like 47.0% for near-accurate [19]).
