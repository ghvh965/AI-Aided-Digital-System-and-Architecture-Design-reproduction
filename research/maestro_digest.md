# MAESTRO (MICRO 2019) — Implementation-Oriented Digest for `maestro_lite`

**Source read:** `papers/maestro_micro2019_arxiv1805.02566.pdf` (15 pages, arXiv:1805.02566v6, 11 May 2020, same body as the MICRO-52 paper) and `papers/maestro_text.txt`.
**Page numbers below are PDF pages (1–15).** Tables/figures were re-read from rendered PDF pages, because the text dump garbles them.
**Conventions:** "not stated" means the paper does not say it. "(plot read-off)" marks values I estimated visually from a figure; they are not printed numbers. "Derived" marks an implementation interpretation that goes beyond what the paper explicitly writes.

---

## 0. TL;DR for the implementer

- MAESTRO ("Modeling Accelerator Efficiency via Spatio-Temporal Reuse and Occupancy") is an analytical cost model that takes **3 inputs**: (1) DNN layer description (tensor dims, layer op, strides), (2) a dataflow described as an ordered list of **data-centric directives** (`SpatialMap(size, offset) <dim>`, `TemporalMap(size, offset) <dim>`, `Cluster(k)`), and (3) a hardware config (#PEs, NoC BW/latency, buffer sizes, ALU width/precision).
- It outputs **runtime** (cycles), **number of MACs**, **per-level buffer read/write access counts** (upstream/L2 and downstream/L1, per tensor), **buffer size requirements** (with a 2× double-buffering factor), and **NoC BW requirements**. Energy = activity counts × energy-per-activity (the paper uses Cacti base energies but prints **no numeric energy constants**).
- The core engine (Figure 8, p.9) is a loop over **data iteration cases** (cross product of Init / Steady / Edge per data dimension), computing for each case: `num_psums` (partial sums per PE), `cluster_ingress_traffic`, `cluster_egress_traffic`, `num_case_occurrences`, then accumulating access counts, buffer-size requirements, and `runtime += outstanding_delay * num_case_occurrences`, where `outstanding_delay = max(ingress_delay, egress_delay, compute_delay)` for steady-state (double buffering) and the sum for the full-init case.
- The paper gives **no closed-form equations** for `GetNumPSums`, `GetNumOutputs`, `GetNumCaseOccurrences`, `GetDelay`, `GetComputeDelay`, `GetPSumFwdDelay`, unit/array reuse, area, or omitted-directive inference. Those must be designed for `maestro_lite` and documented as assumptions.
- Best exact reproduction targets: (i) Figure 4/Figure 5/Figure 6 mapping and reuse behavior (1D and 2D conv toy examples), (ii) Table 1/Table 2 reuse classification, (iii) reuse-factor & NoC-bandwidth trends of Figure 11 (YR-P vs KC-P etc.), (iv) access-count-driven energy breakdown shape of Figure 12, (v) qualitative trends of Figure 10. Full DSE / Figure 13 numbers need area/power models and constants that are not in the paper.

---

## 1. Bibliographic record and paper structure

### 1.1 Bibliographic record (p.1, PDF metadata)

| Field | Value |
|---|---|
| Title | *Understanding Reuse, Performance, and Hardware Cost of DNN Dataflows: A Data-Centric Approach Using MAESTRO* |
| Authors | Hyoukjun Kwon (Georgia Institute of Technology), Prasanth Chatarasi (Georgia Tech), Michael Pellauer (NVIDIA), Angshuman Parashar (NVIDIA), Vivek Sarkar (Georgia Tech), Tushar Krishna (Georgia Tech) |
| Venue | MICRO-52: The 52nd Annual IEEE/ACM International Symposium on Microarchitecture, October 12–16, 2019, Columbus, OH, USA |
| Publisher / copyright | ACM, New York, NY, USA; © 2019 Association for Computing Machinery; 15 pages |
| DOI | 10.1145/3352460.3358252 (`https://doi.org/10.1145/3352460.3358252`) |
| ISBN / price line | ACM ISBN 978-1-4503-6938-1/19/10...$15.00 |
| arXiv | `arXiv:1805.02566v6 [cs.DC]`, 11 May 2020 (left margin of p.1; PDF creation 2020-05-12) |
| CCS Concepts | Computer systems organization → Neural networks; Hardware → Modeling and parameter extraction |
| Keywords | Neural networks, Dataflow, Cost modeling |
| Acronym | MAESTRO = Modeling Accelerator Efficiency via Spatio-Temporal Reuse and Occupancy |
| Project page given | Ref. [2]: "MAESTRO project page. https://synergy.ece.gatech.edu/tools/maestro/" (the only MAESTRO pointer; see §8) |

### 1.2 Section structure (with PDF pages)

| Page | Content |
|---|---|
| 1 | Title, authors, Abstract, CCS Concepts, Keywords, ACM Reference Format, **1 Introduction**, permission/ISBN/DOI block |
| 2 | End of Introduction; **2 Background**; **2.1 Tensors in DNNs**; Figure 1 (conv layer example); start of 2.2 |
| 3 | **2.2 DNN Accelerators** + Figure 2; **2.3 Data Reuse Taxonomy** + Figure 3; **2.4 Dataflow Definition and Example**; **2.5 Existing Expressions of Dataflow** |
| 4 | End of 2.5; Figure 4 (1D conv output-stationary example); **3 Describing Dataflows**; **3.1 Data-Centric Representation** |
| 5 | Figure 5 (six dataflows A–F); **3.2 Dataflow Playground** (directive order, mapped dims, mapping size, PE clustering) |
| 6 | End of 3.2; **3.3 Hardware Implications of Reuse** |
| 7 | **Table 1** (reuse opportunities), **Table 2** (HW implementation choices); **3.4 Extended Example: Row-stationary Dataflow**; **4 Quantitative Dataflow Analysis**; **4.1 Preliminary Engines** (Tensor Analysis) |
| 8 | Figure 6 (row-stationary example); Figure 7 (MAESTRO analysis framework); end of 4.1 |
| 9 | **Figure 8** (PerformanceAndCostAnalysisEngine pseudocode); **4.2 Performance Analysis**; **4.3 Cost Analysis** |
| 10 | **Figure 9** (runtime validation); **4.4 Complex Dataflow Analysis** (Multi-cluster, Other DNNs); **4.5 Model Validation**; **5 Case Studies**; **Table 3** (five evaluation dataflows); **5.1 Case study I: Dataflow Trade-offs** |
| 11 | **Figure 10** (runtime/energy of 5 dataflows on 5 DNNs + average/adaptive); **Table 4** (DNN operators); **Figure 11** (reuse factors, NoC BW); **Figure 12** (energy breakdown) |
| 12 | End of 5.1 (5.8×/15.17×, adaptive 37%/10%); **5.2 Case study II: Hardware Design-Parameters and Implementation Analysis** (DSE); **6 Related Works** |
| 13 | **Figure 13** (DSE design spaces + DSE statistics); **Table 5** (multicast/bandwidth/buffer impact); end of Related Works; **7 Discussion and Future Work** |
| 14 | Acknowledgement (NSF Awards 1755876 and 1909900; thanks to Joel Emer, Vivienne Sze, Yu-Hsin Chen); References [1]–[41] |
| 15 | References [42]–[48] |

---

## 2. Data-centric directive notation (Section 3, pp.4–8)

### 2.1 The directive set: syntax and semantics

The paper defines **four key components**: (1) Spatial Map, (2) Temporal Map, (3) Data Movement Order, (4) Clusters (Sec. 3, p.4; Sec. 3.1, pp.4–5; Sec. 3.2, pp.5–6). **There is no `LoopSize` directive in this paper** (the string "LoopSize" appears zero times in the PDF text); only `SpatialMap`, `TemporalMap`, and `Cluster` are directive names, plus directive ordering. `LoopSize` is not part of this paper (it may belong to other/later MAESTRO tool versions; it is not described here).

**Syntax actually used in the paper** (examples verbatim):
- `SpatialMap (size, offset) α` / `SpatialMap(1,1) X’`
- `TemporalMap (size, offset) α` / `TemporalMap(3,3) S`
- `Cluster (k)` variants seen: `Cluster (3)` (Fig. 5F), `Cluster (NumPEs=3)` and `Cluster (1)` (Fig. 4c), `Cluster(8)`, `Cluster(Sz(R))`, `Cluster(64)` (Table 3, p.10), `Cluster(3, L)` (Fig. 6b, p.8).
- Comments in Fig. 4(c) use `// ...` after directives; level boundaries are annotated `—— Map Target: <buffer> ——` and `—— PE clusters ——` (loop nest).

**Semantics (Sec. 3.1, pp.4–5, verbatim definitions):**

1. **`Spatial Map(size, offset) α`** "specifies a distribution of dimension α (e.g., R, X) of a data structure across PEs, where `size` refers to the number of indices mapped in the dimension α to each PE, and `offset` describes the shift in the starting indices of α across consecutive PEs."
2. **`Temporal Map(size, offset) α`** "specifies a distribution of dimension α of a data structure across time steps in a PE, and also the mapped chunk of dimension indices is the same across PEs in a time step. The `size` refers to the number of indices mapped in the dimension α to each PE, and `offset` describes the shift in the starting indices of α across consecutive time steps in a PE."
3. **Data Movement Order:** "The sequence of spatial and temporal maps in the dataflow specification dictate the order of data movement, i.e., the change of the data mappings to PEs across time." Outer-position directives update only after a full exploration of inner-position directives (Sec. 3.2, p.6). Concretely, from Fig. 5(A) discussion (p.6): "the sequence of directives … indicates that all data indices of S should be explored before working on the next chunk of X’ indices."
4. **`Cluster`:** "logically groups multiple PEs or nested sub-clusters (when a dataflow has multiple cluster directives) of size parameter. For example, CLUSTER (3) in Figure 5(F) arranges available PEs into groups of three, resulting in two clusters of three PEs. All the mapping directives specified above a CLUSTER directive perform the mapping across logical clusters created by the CLUSTER directive. All the mapping directives specified below a CLUSTER directive perform the mapping across PEs or lower level logical clusters inside a logical cluster created by the CLUSTER directive. That is, all the mapping directives above a CLUSTER directive see logical clusters while those below the CLUSTER directive see inside of each logical cluster." (Sec. 3.2, p.6)

**Additional rules stated in the paper (Sec. 3.2, pp.5–6):**
- **Folding:** "If the number of PEs is not sufficient to cover all indices of the dimension mapped, then the mapping is folded over time across the same set of PEs."
- **Overlap / halo:** "if offset value is smaller than size value, then there will be an overlap of indices across consecutive PEs, and this is useful in describing mappings on input activation dimensions X and Y because their iteration space is skewed."
- **Spatial reuse via temporal map:** "Since all PEs get the same data indices corresponding to a temporally mapped dimension, this creates an opportunity for spatial reuse, i.e., multicasting the same data values across PEs in a time step."
- **Mapping size and reuse:** with mapping size 1, the mapped tensor is fully reused across the mapped (temporal) iterations; increasing size exposes *partial* temporal reuse, e.g., input convolution reuse (Fig. 5E: `SpatialMap(2,2) S` yields "partial temporal multicast of inputs", e.g., input `X=3` is used by PE1 over t=0 and 1). With temporal size 1, "full temporal reuse of weights but no temporal reuse of outputs (e.g., mapping B and D) or vice versa (e.g., mapping A and C)."
- **Omitted directives (what is stated):** Fig. 4(c) caption: "gray boxes represent omittable descriptions, which can be inferred (upper gray box) or do not affect the data reuse over PEs (lower gray box)." Table 3 caption: "we omit redundant directives that are automatically inferred by MAESTRO." Fig. 6(b) marks gray directives as "Omittable Descriptions (Automatically inferred if not specified)". Sec. 4.1 (Cluster Analysis) lists "Infer missing directives, apply stride, and so on". **The formal inference algorithm is not stated in the paper** (it refers to the open-source repository for details).
- **`Cluster(3, L)`** (Fig. 6b): the second argument `L` is not explained anywhere in the paper.

### 2.2 Worked example: 1D convolution, output-stationary dataflow (Figure 4, p.4)

**(a) Original program (verbatim):**
```
for (x'=0; x' < 12; x'++)
  for (s=0; s < 6; s++)
    O[x'] += W[s] * I[x'+s]
```
Assumptions stated in §3.1: accelerator has a 2-level hierarchy (L0 register at PE + L1 local scratchpad buffer), 3 PEs, `X' = 12`, `S = 6` (Fig. 4(c) annotations: global level X':12, S:6; PE L1 level X':6, S:6; PE L0 X':2, S:3).

**(b) Loop-nest representation (verbatim, p.4):**
```
—— PE clusters ——
  for (x'2=0; x'2 < 2; x'2++)
    par_for (s2=0; s2 < 1; s2++)
    —— Map Target: PE L1 buffer ——
      par_for (x'1=0; x'1 < 3; x'1++)
        for (s1=0; s1 < 2; s1++)
        —— Map Target: PE L0 buffer (Reg) ——
          for (x'0=0; x'0 <2; x'0++)
            for (s0=0; s0 < 3; s0++)
             s = 2 * 3 * s2 + 3 * s1 + s0
             x' = 3 * 2 * x'2 + 2 * x'1 + x'0
             O[x'] += W[s] * I[x'+s]
```
The red box in Fig. 4(b) encloses `par_for (x'1=0; x'1 < 3; x'1++)` and `for (s1=0; s1 < 2; s1++)`; the paper says "The two loops enclosed in the red box are indicative of the mapping over the PEs."

**(c) Same dataflow as data-centric directives (verbatim, with level labels):**
```
—— Map Target: On-Chip Global Buffer ——
TemporalMap (6, 6) X'
TemporalMap (6, 6) S
Cluster (NumPEs=3) // We have one global buffer
—— Map Target: PE L1 buffer ——
SpatialMap (2, 2) X'
TemporalMap (3, 3) S
Cluster (1) // Each PE includes one L1 buffer
—— Map Target: PE L0 buffer (Reg) ——
TemporalMap (1, 1) X'
TemporalMap (1, 1) S
```
Gray (omittable) in the figure: the whole "On-Chip Global Buffer" block (upper gray box, inferable), `Cluster (1)`, and the "PE L0 buffer (Reg)" block (lower gray box, does not affect reuse over PEs).

**(d) Abbreviated data-centric description (verbatim):**
```
SpatialMap (2, 2) X'
TemporalMap (3, 3) S
```

**(e) Resulting data-dimension mapping on PEs (Fig. 4e, exactly as printed):**

| | PE0 | PE1 | PE2 |
|---|---|---|---|
| Time Step = 0 | x' = {0,1}, s = {0,1,2} | x' = {2,3}, s = {0,1,2} | x' = {4,5}, s = {0,1,2} |
| Time Step = 1 | x' = {0,1}, s = {3,4,5} | x' = {2,3}, s = {3,4,5} | x' = {4,5}, s = {3,4,5} |

(As printed, Time Step 1 repeats the same x' sets because the figure shows the two intra-PE time steps for a fixed outer X' block; the outer `TemporalMap(6,6) X'` at the global-buffer level supplies the other outer iteration x'2=1 → x' = 6..11 from the loop nest.)

**(f) Iteration-space mapping:** dots are partial sums; the orange arrow shows the temporal progression (s increases within a time step, x' blocks are spread across PEs).

**Derived sanity arithmetic (useful as a `maestro_lite` unit test):** spatial coverage per step = 3 PEs × 2 = 6 X'; outer fold factor = 12/6 = 2; inner S steps = 6/3 = 2; total steps = 4; partial sums per PE per step = 2 (X') × 3 (S) = 6; total MACs = 4 × 3 × 6 = 72 = 12 × 6 = X' × S. This matches the 1D conv MAC count.

### 2.3 Figure 5: six dataflows A–F on the 1D convolution (p.5)

All six use the same 1D conv (X'=12, S=6) and 3 PEs (F uses 6 PEs in two clusters of 3). "Mapping" lists directives in written order (outer → inner). Caption: "The impact of directive order, spatial/temporal maps, tile sizes, and clustering over 1D convolution presented in Figure 4."

| ID | Directive list (verbatim, top→bottom) | Informal dataflow name | Temporal reuse (figure text) | Spatial reuse (figure text) | What changes vs A |
|---|---|---|---|---|---|
| A | `SpatialMap (1, 1) X'`<br>`TemporalMap (1, 1) S` | Output-Stationary | Temporal reduction of outputs (Output stationary) | Spatial multicast of filter weights | Base case |
| B | `TemporalMap (1, 1) S`<br>`SpatialMap (1, 1) X'` | Weight Stationary | Temporal multicast of weights (Weight stationary) | Spatial multicast of filter weights | Swaps directive order (S outer, X' inner): outputs no longer stationary; weights reused over all X' |
| C | `TemporalMap (1, 1) X'`<br>`SpatialMap (1, 1) S` | Collaborative Output-Stationary | Temporal reduction of outputs (Output stationary) | Spatial reduction of outputs | Spatializes S instead of X' |
| D | `SpatialMap (1, 1) S`<br>`TemporalMap (1, 1) X'` | Collaborative Weight-Stationary | Temporal multicast of weights (Weight stationary) | Spatial reduction of outputs | S spatial outer, X' temporal inner |
| E | `SpatialMap (2, 2) S`<br>`TemporalMap (1, 1) X'` | Tiled Collaborative Weight-Stationary | Temporal multicast of weights (Weight stationary); **partial temporal multicast of inputs** (e.g., X=3 is used by PE1 over t=0 and 1) | Spatial reduction of outputs | Same order as D, but spatial map size 2 (offset 2); each PE holds 2 S indices, exposing partial input reuse |
| F | `TemporalMap (3, 3) S`<br>`SpatialMap (1, 1) X'`<br>`Cluster (3)`<br>`SpatialMap (1, 1) S`<br>`TemporalMap (1, 1) X'` | Clustered Tiled Collaborative Weight-Stationary | Temporal multicast of weights (Weight stationary) | Spatial reduction of outputs | Adds `Cluster(3)`: 6 PEs = 2 clusters × 3; above Cluster: X' spatial across clusters, S temporal (chunk 3); below Cluster: S spatial within cluster, X' temporal |

**The five transformations discussed in §3.2 (pp.5–6):**
1. **Directive order** changes temporal reuse / stationary behavior (A↔B; C↔D).
2. **Spatially vs temporally mapped dimensions** change which tensors are replicated across PEs or over time (A vs C; B vs D).
3. **Mapping size** changes full vs partial reuse (D→E: size 2 on S yields partial temporal reuse of inputs).
4. **PE clustering** enables simultaneous spatial distribution of more than one data dimension (F; also needed for Eyeriss R & Y and NVDLA K & C) and can represent coarse-grained PEs (SIMD units, GPU Tensor Cores).
5. **Tiling** is encoded by the `size` parameters (and folding).

The paper's own summary: "we discussed five transformations that capture all possible aspects of dataflows: scheduling, tiling, and mapping" (p.6). Also: "the data-centric directives can concisely represent all of those aspects" and "the data-centric representation could be either auto-generated from a loop nest version of the dataflow (with affine constraints), or manually written."

### 2.4 Loop nest ↔ directives, "mapping unit", and omitted directives

- **Compute-centric vs data-centric (Sec. 2.5, pp.3–4; Sec. 3.1, p.4):** a loop nest is compute-centric: "the data movement is implicit from the loop order and the explicit parallelism specified by the programmer. The loop order dictates the schedule (or, ordering) of computations, the explicit annotation of loops with `parallel-for` captures parallelism, and the combination of loop ordering, tiling, and parallelism enables data reuse." Eyeriss v2 is cited as describing its dataflow in a 22-dimensional loop nest. Data-centric directives make data mappings/reuse first-class; the paper says its notation "can be viewed as an intermediate representation (IR) which can be extracted from a high-level loop-nest notation or specified directly" (p.2).
- **Correspondence (worked out from Fig. 4(b)↔(c) and Fig. 6(a)↔(b)):**
  - `par_for` loop across PEs with tile chunk `size` and start shift `offset` ↔ `SpatialMap(size, offset) dim`.
  - Sequential loop inside a PE with tile chunk `size` and step `offset` ↔ `TemporalMap(size, offset) dim`.
  - Outer loops that tile the dimension across upper buffer levels ↔ additional directives at the outer cluster level (Fig. 4(c): `for x'2<2` + `TemporalMap(6,6) X'`, `TemporalMap(6,6) S` at the On-Chip Global Buffer level).
  - Fully unrolled inner loops that only enumerate the chunk already assigned ↔ the L0 directives `TemporalMap(1,1) X'`, `TemporalMap(1,1) S` (omitted as they "do not affect the data reuse over PEs").
  - In Fig. 6(a) the index arithmetic is explicit: `k=2*k1+k0; c=3*c1+c0; r=y0; s=x0; y=stride*y1+y0; x=stride*x1+x0;` (mapping the three directives' chunks `k1<2,k0<2` → K=2×2=4; `c1<2,c0<3` → C=3×2=6; `y1<2` parallel + `y0<3` parallel → spatial Y; `x1<5`, `x0<3` → X; `r=y0`, `s=x0`).
- **"Mapping unit" / dataflow representation:** the paper does not use the term "mapping unit". A dataflow description in the paper is simply an **ordered list of directives** as in the Mapping column of Fig. 5, the directive blocks of Table 3, and Fig. 6(b). `Cluster(k)` directives split the list into cluster levels: directives before a `Cluster` operate across logical clusters; directives after it operate inside a cluster; the innermost level's sub-clusters are physical PEs (Sec. 4.4, p.10). For `maestro_lite`, a natural representation is `mapping = [Directive(op, dim, size, offset), ...]` in order, with `Cluster(k)` entries separating levels.
- **Omitted directive examples:**
  - Fig. 4(c): upper gray block `TemporalMap(6,6) X'`, `TemporalMap(6,6) S`, `Cluster(NumPEs=3)` is inferable; lower gray block `TemporalMap(1,1) X'`, `TemporalMap(1,1) S` is irrelevant to PE-level reuse; abbreviated form is just `SpatialMap(2,2) X'` + `TemporalMap(3,3) S`.
  - Fig. 6(b): gray directives marked omittable/auto-inferred: upper level `TemporalMap(3,3) R`, `TemporalMap(3,3) S`; inner level `TemporalMap(1,1) N`, `*TemporalMap(3,1) X`, `*TemporalMap(3,3) S`. Asterisked directives (as printed): `*SpatialMap(1,1) Y`, `*SpatialMap(1,1) R` (inner), `*TemporalMap(3,1) X`, `*TemporalMap(3,3) S` (inner); caption: "Directives with asterisks indicate fully unrolled directives that cover entire data dimension with one mapping."
  - Table 3 omits "redundant directives that are automatically inferred by MAESTRO."
  - **No formal inference rule is given in the paper.** For `maestro_lite`, either require explicit directives or implement an explicit, documented inference/default policy (e.g., unmentioned dims default to `TemporalMap(1,1)`, derived from Fig. 6(b) inner level N/C/K).

### 2.5 Extended example: row-stationary dataflow (Figure 6, p.8)

Setup: 6-PE accelerator = 2 clusters × 3 PEs; same layer as Figure 1 (N=2, K=4, C=6, Y=8, X=8, R=3, S=3, stride=1 → Y'=6, X'=6). Caption: "We select our own tile sizes for any not specified in the original work [11]. We do not apply additional mapping optimizations to minimize PE under-utilization."

**(a) Loop nest (verbatim):**
```
for(n=0; n<2; n++)
 for(c1=0; c1<2; c1++)
  for(c0=0; c0<3; c0++)
   for(k1=0; k1<2; k1++)
    for(k0=0; k0<2; k0++)
     parallel_for(y1=0; y1<2; y1++)
      for(x1=0; x1<5; x1++)
       parallel_for(y0=0; y0<3; y0++)
        for(x0=0; x0<3; x0++)
         k=2*k1+k0; c=3*c1+c0; r=y0; s=x0;
         y=stride*y1 + y0; x=stride*x1 + x0;
         P[n][k][c][y-r][x-s][r][s] = W[k][c][r][s] * I[n][c][y][x];
         O[n][k][c][y-r][x-s] += P[n][k][c][y-r][x-s][r][s];
```
The figure's red bracket "Time step in this example" points at `for(x1=0; x1<5; x1++)` in the loop nest.

**(b) Data-centric representation (verbatim; `[...]` = gray/omittable in figure, `*` = asterisk as printed):**
```
TemporalMap(1,1) N
TemporalMap(3,3) C
TemporalMap(2,2) K
SpatialMap(3,1) Y
TemporalMap(3,1) X
[TemporalMap(3,3) R]
[TemporalMap(3,3) S]
Cluster(3, L)
[TemporalMap(1,1) N]
TemporalMap(1,1) C
TemporalMap(1,1) K
* SpatialMap(1,1) Y
* SpatialMap(1,1) R
* [TemporalMap(3,1) X]
* [TemporalMap(3,3) S]
```
(Gray directives: upper `TemporalMap(3,3) R` and `TemporalMap(3,3) S`; inner `TemporalMap(1,1) N`, `*TemporalMap(3,1) X`, `*TemporalMap(3,3) S`. The figure's red "Time step in this example" arrow also points at the upper `TemporalMap(3,3) R`/`TemporalMap(3,3) S` pair.)

**(d) Mapping tables printed in Fig. 6(d) (input N=2, C=6, Y=8, X=8; weight K=4, C=6, R=3, S=3; output K=4, Y'=6, X'=6):**

| Tensor | PE (cluster) | Time step 0 | Time step 1 |
|---|---|---|---|
| Input `I[n][c][y][x]` | PE0 (C0) | N=0, C=0–2, Y=0, X=0–2 | N=0, C=0–2, Y=0, X=1–3 |
| | PE1 (C0) | N=0, C=0–2, Y=1, X=0–2 | N=0, C=0–2, Y=1, X=1–3 |
| | PE2 (C0) | N=0, C=0–2, Y=2, X=0–2 | N=0, C=0–2, Y=2, X=1–3 |
| | PE3 (C1) | N=0, C=0–2, Y=1, X=0–2 | N=0, C=0–2, Y=1, X=1–3 |
| | PE4 (C1) | N=0, C=0–2, Y=2, X=0–2 | N=0, C=0–2, Y=2, X=1–3 |
| | PE5 (C1) | N=0, C=0–2, Y=3, X=0–2 | N=0, C=0–2, Y=3, X=1–3 |
| Weight `W[k][c][r][s]` | PE0 / PE3 | K=0–1, C=0–2, R=0, S=0–2 | K=0–1, C=0–2, R=0, S=0–2 |
| | PE1 / PE4 | K=0–1, C=0–2, R=1, S=0–2 | K=0–1, C=0–2, R=1, S=0–2 |
| | PE2 / PE5 | K=0–1, C=0–2, R=2, S=0–2 | K=0–1, C=0–2, R=2, S=0–2 |
| Output `O[n][k][y'][x']` | PE0, PE1, PE2 (C0) | N=0, K=0–1, Y'=0, X'=0 | N=0, K=0–1, Y'=0, X'=1 |
| | PE3, PE4, PE5 (C1) | N=0, K=0–1, Y'=1, X'=0 | N=0, K=0–1, Y'=1, X'=1 |

**How to read it (text, §3.4, p.7–8):** input activations are replicated across the two clusters in a *skewed (diagonal)* manner in the same time step → spatial reuse in the diagonal direction; the same weight values appear at the same PE across the two time steps → temporal reuse (weight-stationary at the unit-time-step granularity, while row-stationary at the coarse time step); all PEs in a cluster share the same output activation coordinates but hold different partial sums (R differs per PE) → spatial reduction within each cluster. Text: "reuse in the horizontal direction for filter weights and vertical for outputs (partial sum accumulation), and reuse in the diagonal direction for input activations."

### 2.6 Reuse taxonomy, Table 1 and Table 2 (Sec. 2.3 p.3, Sec. 3.3 pp.6–7)

**Taxonomy (Sec. 2.3):** all reuse comes from two behaviors over time and space: **multicasting** (input tensors; one-to-many) and **reduction** (output tensors; many-to-one), each of which can be **spatial** or **temporal**.
- Spatial multicasting: read once from buffer, spatially replicate via wires to multiple PEs.
- Temporal multicasting: read once from a large remote buffer, temporally replicate via a smaller local buffer, deliver to multiple time instances at the same PE.
- Spatial reduction: accumulate partial outputs from multiple spatial sources (e.g., adder tree, reduce-and-forward).
- Temporal reduction: accumulate partial outputs from multiple temporal sources via an accumulation register/buffer (e.g., TPU accumulation buffer).

**Terminology note:** the paper does **not** use "Owned/Shared" (the words "Owned"/"Shared" as a reuse classification do not appear; only "Private Buffer (L1 Scratch Pad)" and "Shared Buffer (L2 Scratch Pad)"). What the prompt calls Owned/Shared maps to the paper's **coupled vs decoupled tensor** analysis: each tensor (Filter F, Input I, Output O) is either coupled to the mapped dimension (changes when the index changes) or decoupled (stays constant → reuse opportunity).

**Table 1 (p.7), transcribed:** "Reuse opportunities based on spatially-mapped dimensions in combination with innermost temporally-mapped dimensions. Filters (F), Inputs (I), and Outputs (O) are considered separately. For brevity, X/Y should be interpreted as X'/Y' as appropriate."

*Spatial part:* rows = spatially mapped dimension; "coupled" columns = which tensors contain that dimension; "reuse opportunity" = which tensor is reused and how.

| Spatially mapped dim | Coupled F | Coupled I | Coupled O | Reuse opportunity |
|---|---|---|---|---|
| K | ✓ | | ✓ | I: **Multicast** |
| C | ✓ | ✓ | | O: **Reduction** |
| R/S | ✓ | | ✓ | I: **Multicast** |
| X/Y | | ✓ | ✓ | F: **Multicast** |

*Temporal part:* for each spatially mapped dimension, the 3 possible innermost temporally mapped dimensions:

| Spatial dim | Innermost temporal dim | Coupled F | Coupled I | Coupled O | Reuse opportunity |
|---|---|---|---|---|---|
| K | C | ✓ | ✓ | | O: **Reduction** |
| K | R/S | ✓ | | ✓ | I: **Multicast** |
| K | X/Y | | ✓ | ✓ | F: **Multicast** |
| C | K | ✓ | | ✓ | I: **Multicast** |
| C | R/S | ✓ | | ✓ | I: **Multicast** |
| C | X/Y | | ✓ | ✓ | F: **Multicast** |
| R/S | K | ✓ | | ✓ | I: **Multicast** |
| R/S | C | ✓ | ✓ | | O: **Reduction** |
| R/S | X/Y | | ✓ | ✓ | F: **Multicast** |
| X/Y | K | ✓ | | ✓ | I: **Multicast** |
| X/Y | C | ✓ | ✓ | | O: **Reduction** |
| X/Y | R/S | ✓ | | ✓ | I: **Multicast** |

Paper's examples (p.6): if K is spatially mapped, input feature map does not change over space → full spatial reuse (broadcast); if the innermost temporally mapped dim is C, input channels change every iteration → temporal reduction of outputs.

**Table 2 (p.7), transcribed:** "Hardware Implementation Choices for supporting spatial and temporal reuse. Note - by temporal multicast, we refer to stationary buffers from which the same data is read over time."

| Reuse type | Communication type | HW implementation choices |
|---|---|---|
| Spatial | Multicast | Fanout (e.g., Bus, Tree); Store-and-Fwd (e.g., Systolic Array) |
| Spatial | Reduction | Fanin (e.g., Reduction Tree); Reduce-and-Fwd (e.g., Systolic Array) |
| Temporal | Multicast | Multiple reads from a buffer (Buf → MAC) |
| Temporal | Reduction | Multiple read-modify-write to a buffer (Buf ↔ MAC) |

---

## 3. Abstract hardware model (Sec. 2.2, Fig. 2 p.3, Sec. 4.2 p.9, Fig. 4 p.4)

### 3.1 Hierarchy levels

Figure 2 shows the pervasive base architecture (dual-arrow links):
1. **DRAM (off-chip)** ↔ **Shared Buffer (L2 Scratch Pad)** ("on-chip global buffer" in Fig. 4(c)).
2. **Network-on-Chip (NoC)** connecting the shared L2 buffer to PEs.
3. **PEs** (0 … N−1), each with a **Private Buffer (L1 Scratch Pad)** and **ALU (MAC Unit)**.
4. **L0 registers** ("PE L0 buffer (Reg)" in Fig. 4(c); intro: "multipliers (L0), staged in local buffers (L1), and in the global buffer hierarchy (L2 and beyond)"). Fig. 6 also labels the inner cluster's dataflow as L0/PE-level.

Caption Fig. 2: "Abstract DNN accelerator architecture model which is pervasive in many state-of-the-art accelerators [3, 11, 19, 31, 38]. The illustrated base architecture can be hierarchically organized." The NoC module is general: "a systolic array could be represented as a 2D array that provides unidirectional links toward East and South."

### 3.2 Parameters listed in Figure 2

- **Shared buffer (L2):** buffer size; read/write bandwidth.
- **DRAM:** bandwidth / latency.
- **NoC:** bandwidth; average latency; **spatial/temporal multicast and reduction implementation**.
- **PE:** number of PEs; L1 scratchpad size; vector width of ALU; precision of ALU.

### 3.3 How multicast / broadcast / reduction is modeled

- Multicast/broadcast and reduction are modeled as **reuse opportunities** inferred from replicated data across PEs (spatial) or time (temporal), classified via Table 1 into Multicast (inputs) or Reduction (outputs).
- The hardware side is abstracted by the NoC's "Spatial/temporal multicast and reduction implementation" parameter (Fig. 2) and the implementation choices of Table 2. In the DSE / Table 5, spatial multicast and spatial reduction support are explicit design-point switches (Yes/No); turning them off increases access counts/energy (No multicast: 7.56×10⁹ vs 5.26×10⁹ MAC-energy units; No spatial reduction: 7.77×10⁹; throughput drops from 48.6 to 33.39 / 32.05 MAC/cycle).
- The paper does not give a separate algebraic "multicast factor" equation in text; the reuse factor is defined as "the number of local accesses per fetch" (Sec. 5.1, p.12), and the Reuse Analysis engine computes unit temporal/spatial reuse and consolidates it over the sub-cluster array (Fig. 7b). Quantitative effect: ingress/egress traffic counts (`cluster_ingress_traffic`, `cluster_egress_traffic`) are compared against `num_psums`; energy is proportional to these access counts (Fig. 12).
- NoC bandwidth requirement is reported by the Performance Analysis engine ("NoC BW Requirements" in Fig. 7a); computed from ingress/egress traffic and runtime.

### 3.4 Hardware configurations and constants used in the paper's case studies

| Study / figure | PEs | NoC BW | Buffers | Other |
|---|---|---|---|---|
| Fig. 9 validation, MAERI [24] | 64 PEs (caption) | not stated | not stated | cycle-accurate RTL simulation; VGG16 CONV C1–C13; MAERI RTL is open-source |
| Fig. 9 validation, Eyeriss [13] | 168 PEs (caption) | not stated | not stated | reported runtime from the Eyeriss paper; AlexNet C1–C5 |
| Fig. 10, 11, 12 (dataflow comparison) | 256 PEs | 32 GBps | not stated in captions (energy base values from Cacti for 2 KB L1 / 1 MB L2) | models: ResNet50, VGG16, ResNeXt50, MobileNetV2, UNet |
| Energy estimation (Sec. 5 intro) | — | — | 2 KB L1 scratchpad, 1 MB shared L2 (Cacti base values) | 28 nm; activity counts × Cacti base energies |
| Fig. 13 DSE | color scale 8–152 PEs (ticks 8, 32, 64, 96, 128, 152); swept | swept (NoC BW) | L1 and L2 buffer sizes swept; axes 0–140 KB / 0–16 mm²; normalized-energy axes differ per panel | area/power constraints **16 mm², 450 mW** (reported Eyeriss chip area/power [13]); building blocks synthesized in 28 nm |
| Table 5 (design points, Fig. 13a VGG16-CONV2) | 56 PEs in all 4 points | 40 or 24 data pt/cycle | 6.13, 6.13, 2.26, 4.68 KB | throughput 48.6, 34.54, 33.39, 32.05 MAC/cycle; energy 5.26×10⁹, 5.26×10⁹, 7.56×10⁹, 7.77×10⁹ × MAC energy |

**Energy constants:** the paper prints **no numeric energy-per-MAC / energy-per-access values**. It only says: "For energy estimation, we multiply activity counts with base energy values from Cacti [29] simulation (28nm, 2KB L1 scratchpad, and 1MB shared L2 buffer)" (p.10), and "The access counts generated by MAESTRO are multiplied by appropriate energy values from Cacti [29]. The values are normalized to the MAC energy of C-P." (Fig. 12 caption, p.11). The model is "replaceable by any other energy model based on such activity counts (e.g., Accelergy [47])" (Sec. 4.3, p.9).

**Area/power constants:** only the constraints 16 mm² / 450 mW and the 28 nm synthesis flow are given; regression coefficients for bus/arbiter and block area/power values are **not stated**.

---

## 4. Analytical cost model (Section 4, pp.7–10)

### 4.1 Five engines and dataflow (Fig. 7, p.8)

Inputs (left of Fig. 7a): **DNN Model Description** (data dimensions, layer operations, strides); **Data-centric Dataflow Description**; **HW Resource Description** (number of PEs, NoC BW/latency, buffer size).

Five engines (Fig. 7a/b):
1. **Tensor Analysis** — "Extract tensor names, tensor types (input/output), coupled dimensions, and size of each coupled dimensions." (Coupled Dim. Analysis)
2. **Cluster Analysis** — "Extract dataflow directives for each cluster level; Extract data dimension sizes for each cluster level; Infer missing directives, apply stride, and so on; Analyze the number of sub-clusters at each cluster level." (Cluster Structure Analysis, Cluster Data Mapping Size Analysis, Cluster Dataflow Augmentation)
3. **Reuse Analysis** — "Analyze unit mapping size and the amount of reuse across unit steps for every possible combination of data iteration position cases. (computes temporal reuse); Consolidate unit step reuse analysis results to compute reuse over entire sub-cluster array for each cluster level. (computes spatial reuse)." (Unit Temporal/Spatial Data Reuse Analysis; Sub-cluster Array Temporal/Spatial Data Reuse Analysis)
4. **Performance Analysis** (inside "Multi-Level Cluster Analysis (Recursive)") — "Identifies all the possible data iteration cases and the number of occurrences of the cases; Computes ingress/egress traffic considering data reuse; Computes communication (ingress/egress) and computation delay; Considering latency hiding, determine outstanding delay." (Data Iteration Case Analysis, Spatial Ingress/Egress Traffic Analysis, Communication Delay Analysis, Computation Delay Analysis, Latency Hiding Analysis)
5. **Cost Analysis** — "For each data iteration case, computes the number of buffer accesses and MAC operations; Identify buffer size requirements based on worst-case analysis." (Buffer Access / MAC Count Analysis, Buffer Size Analysis)

Outputs: **`<Performance Report>`**: Runtime, Bottleneck Info., NoC BW Requirements, …; **`<Cost Report>`**: Activity Counts (Energy), Buffer Size Requirements, Overall Data Reuse, …

Engine flow in Fig. 7(a): Tensor Analysis → Cluster Analysis (also takes Dataflow Description + HW Resource Description) → Reuse Analysis (takes Tensor list / Coupled Dim. + Cluster Dataflow/Data Dim./Cluster Structure) → Multi-Level Cluster Analysis [Performance Analysis Engine, Cost Analysis Engine] (also takes Number of PEs, NoC BW/Latency, Buffer Sz) → reports.

### 4.2 Preliminary engines (Sec. 4.1, pp.7–9)

- **Tensor Analysis:** identifies dimension coupling for each tensor from layer ops. Depth-wise conv convention: output activation is not coupled with output-channel dimension but coupled with input channel dimension (alternatively eliminate C). "MAESTRO allows users to specify tensors with arbitrary dimension coupling, and such coupling relationship is input to the rest of engines."
- **Cluster Analysis (CLA):** a PE cluster is "a group of PEs that processes one or more data dimensions in parallel, specified by the CLUSTER directive." CLA identifies number of sub-clusters, extracts cluster directives and data dimensions per level, augments missing directives, applies stride, etc. The number of sub-clusters at each cluster level feeds performance/cost analysis.
- **Reuse Analysis (RA):** "identifies the amount of temporal and spatial reuse across adjacent time steps, which is the data iteration corresponding to the inner-most non-temporally/spatially unrolled mapping directive." Unit step reuse is consolidated over the sub-cluster array per cluster level.

### 4.3 Core algorithm (Figure 8, p.9) — verbatim pseudocode

```
Inputs: A tensor information table (tensor_tbl), a cluster information table (cluster_info_tbl),
        a mapping information table with mapping and reuse size for all the possible data iteration
        position cases for each cluster level (mapping_info_tbl), an abstract hardware model of the
        target DNN accelerator (hw_model).
Output: Statistics of the target DNN, accelerator, and dataflow (stats)
Object: To compute the mapping size and the amount of data reuse for all the possible data iteration
        position cases.

Procedure PerformanceAndCostAnalysisEngine:
  Initialize(stats);
  /* Extracts the cross product of all the possible data iteration cases (Init, Steady, and Edge)
     of each data dimension */
  iteration_cases = ExtractDataIterationCases(tensor_tbl, cluster_info_tbl);
  for each iter_case in iteration_cases
    num_case_occurrences = GetNumCaseOccurrences(iter_case, tensor_tbl, cluster_info_tbl);
    /* Considering iteration case, compute the number of partial sums for each PE */
    num_psums = GetNumPSums(iter_case, cluster_info_tbl, mapping_info_tbl);
    /* Considering reuse and iteration case, compute the amount of new input tensor data to be
       fetched from a buffer in upper cluster levels */
    cluster_ingress_traffic = GetNumPSums(iter_case, tensor_tbl, cluster_info_tbl, mapping_info_tbl);
    /* Considering reuse and iteration case, compute the amount of output tensor data to be
       committed to a buffer in upper cluster levels */
    cluster_egress_traffic = GetNumOutputs(iter_case, tensor_tbl, cluster_info_tbl, mapping_info_tbl);

    //// Core cost analysis ////
    for each tensor in tensor_tbl
      stats.upstream_buffer_read[tensor]   += cluster_ingress_traffic[tensor];
      stats.downstream_buffer_write[tensor] += cluster_ingress_traffic[tensor];
      stats.upstream_buffer_write[tensor]  += cluster_egress_traffic[tensor];
      stats.downstream_buffer_read[tensor] += num_psums;
      stats.upstream_buffer_size_req[tensor] =
            2*Max(stats.upstream_buffer_size_req[tensor],
                  cluster_ingress_traffic[tensor],
                  cluster_egress_traffic[tensor]);
      stats.downstream_buffer_size_req[tensor] =
            2*Max(stats.downstream_buffer_size_req[tensor],
                  num_psums, cluster_egress_traffic[tensor]);
    end

    //// Core performance analysis ////
    ingress_delay = GetDelay(cluster_ingress_traffic, hw_model);
    egress_delay  = GetDelay(cluster_output_traffic, hw_model);
    compute_delay = GetComputeDelay(num_psums, hw_model);
    compute_delay += GetPSumFwdDelay(iter_case, tensor_tbl, cluster_info_tbl, mapping_info_tbl);
    /* Considers double-buffering; treats the initialization case as an exception */
    if IsFullInit(iter_case) then
      outstanding_delay = ingress_delay + compute_delay + egress_delay;
    else
      outstanding_delay = Max(ingress_delay, egress_delay, compute_delay);
    end
    stats.run_time += outstanding_delay * num_case_occurrences;
    stats.num_macs += num_psums * num_active_clusters * num_case_occurrences;
  end
  Return(stats);
endprocedure
```

Notes on the printed pseudocode:
- The ingress-traffic line calls `GetNumPSums(...)` in the paper's figure (almost certainly a typo for an input-traffic function; the comment defines it as "amount of new input tensor data to be fetched").
- `GetDelay`'s second call uses `cluster_output_traffic`, while the egress variable is named `cluster_egress_traffic` elsewhere.
- "Upstream" = buffer at the upper cluster level (e.g., L2/global); "downstream" = local buffer of the cluster (e.g., L1). Ingress = input data fetched from the upper buffer; egress = output data committed to the upper buffer.

### 4.4 (a) Spatial/temporal mapping and tiling: per-PE MACs, used PEs, occupancy

**What is explicitly stated:**
- Directives encode tiling (`size`), spatial distribution (`SpatialMap`), temporal ordering (`TemporalMap`), and hierarchy (`Cluster`); mapping is folded over time if PEs < mapped dimension (Sec. 3.2).
- Data iteration cases are the cross product of **Init, Steady, Edge** positions for each data dimension (Fig. 8 comment / Fig. 7b). For each case, `num_psums` is "the number of partial sums for each PE" (Fig. 8 comment), computed by `GetNumPSums(iter_case, cluster_info_tbl, mapping_info_tbl)` from the mapping/reuse sizes in `mapping_info_tbl`.
- **MAC count:** `stats.num_macs += num_psums * num_active_clusters * num_case_occurrences` (Fig. 8). Summed over cases this is the total MAC count. Sanity: equals N·K·C·Y'·X'·R·S for a full dense conv regardless of dataflow (all partial sums computed once).
- **Case occurrences:** `GetNumCaseOccurrences(iter_case, tensor_tbl, cluster_info_tbl)` counts how many times that iteration case occurs in the full iteration space.
- **Runtime:** accumulated per case as `outstanding_delay * num_case_occurrences`.
- **Edge cases / active PEs:** "each of the edge cases at each cluster level also needs to be recursively processed. However, in most cases, we observe the number of edge cases across cluster levels is less than 20" (Sec. 4.4, p.10). Fig. 6 caption: no additional mapping optimizations are applied "to minimize PE under-utilization" — i.e., partially active arrays in boundary tiles are expected and handled by the edge-case enumeration.

**What is not stated:**
- No explicit closed-form for `GetNumPSums`, `GetNumCaseOccurrences`, `num_active_clusters`, "used PEs", or "array occupancy". There is no separate "array occupancy" equation or metric in the paper.
- No explicit formula for how mapping sizes are folded into outer loop counts (though Fig. 4's loop nest shows the mechanics).

**Derived interpretation for `maestro_lite` (not paper text):**
- For each cluster level, `active PE clusters` = number of sub-clusters addressed by the spatial mappings at that level given the PE budget; `num_active_clusters` in the MAC equation is the number of active sub-clusters of the current cluster for the given iteration case (e.g., at the innermost PE level it is the number of active PEs).
- Overall PE utilization/occupancy can be derived as `stats.num_macs / (num_pes * stats.run_time * macs_per_pe_per_cycle)`; in the paper this is only implicit in the throughput plots (MAC/cycle, Fig. 13).
- Figure 6(d) is a concrete example of how to compute per-PE coordinates from directives (see §2.5).

### 4.5 (b) Reuse analysis and per-level read/write access counts

**What is explicitly stated:**
- Reuse is classified as spatial/temporal × multicast/reduction (Tables 1–2); reuse exists when data values are replicated across PEs or time steps (Sec. 3.4, p.8: "reuse opportunities are based on the replicated data across time or space (PEs)").
- Reuse factor definition (Sec. 5.1, p.12): "reuse factor (the number of local accesses per fetch)".
- RA computes unit mapping size and reuse across unit steps for every data iteration position case (temporal reuse), then consolidates over the sub-cluster array for each cluster level (spatial reuse) (Fig. 7b).
- Per-level access counts (Fig. 8), for every `tensor` in `tensor_tbl`, accumulated over all iteration cases (each × `num_case_occurrences`):
  - `upstream_buffer_read[tensor] += cluster_ingress_traffic[tensor]`
  - `downstream_buffer_write[tensor] += cluster_ingress_traffic[tensor]`
  - `upstream_buffer_write[tensor] += cluster_egress_traffic[tensor]`
  - `downstream_buffer_read[tensor] += num_psums`
  - `cluster_ingress_traffic[tensor]` = new input data fetched from the upper-level buffer; `cluster_egress_traffic[tensor]` = output data committed to the upper-level buffer; `num_psums` = partial sums computed per PE.
- Traffic categories shown in the energy breakdown (Fig. 12): **MAC, L1 Read, L1 Write, L2 Read, L2 Write**; detailed break-down labels: **L2Rd Sum, L2Wr Sum, L2Rd Input, L2Rd Weight, L1Rd Input, L1Rd Weight, MAC**.
- Multicast/reduction reduces ingress/egress traffic relative to the number of partial sums: e.g., with spatial multicast, one fetch feeds multiple PEs; with spatial reduction, partial sums from multiple PEs combine before being written out. Table 5 quantifies the cost of disabling them (energy +43.7% for No multicast, +47.7% for No spatial reduction; ~47% quoted).

**What is not stated:**
- No explicit algebraic formula for unit reuse, array reuse, multicast factor, or the reduction factor. The RA engine's detailed algorithm and the exact mapping from `num_psums`/ingress/egress to per-tensor access counts (input vs weight vs output partial sums) are not spelled out ("we only discuss high-level algorithms without edge case handling, multiple layers, and multiple cluster levels").
- The pseudocode adds `num_psums` to `downstream_buffer_read[tensor]` for every tensor uniformly; the paper's high-level formulation does not distinguish input/weight/output tensor roles there.

**Derived interpretation for `maestro_lite`:**
- Local accesses per fetch (reuse factor) for a tensor ≈ (total local/downstream accesses or psums that consume that tensor) / (upstream fetches, i.e., `cluster_ingress_traffic`). This matches "number of local accesses per fetch" and explains why multicast/reduction support lowers energy (fewer upstream reads/writes) and why Figure 12's L2 read energy dominates for dataflows with low reuse.
- At each cluster level, output partial sums may incur both egress (write to upper level) and ingress (re-read for accumulation) — shown as L2Wr Sum / L2Rd Sum in Fig. 12.

### 4.6 (c) Runtime estimation, NoC pipe model, double buffering

**Equations / algorithm (Fig. 8):**
- `ingress_delay = GetDelay(cluster_ingress_traffic, hw_model)`
- `egress_delay = GetDelay(cluster_output_traffic, hw_model)`
- `compute_delay = GetComputeDelay(num_psums, hw_model) + GetPSumFwdDelay(iter_case, tensor_tbl, cluster_info_tbl, mapping_info_tbl)`
- **Double buffering / latency hiding:**
  - `if IsFullInit(iter_case): outstanding_delay = ingress_delay + compute_delay + egress_delay`
  - `else: outstanding_delay = Max(ingress_delay, egress_delay, compute_delay)`
- `stats.run_time += outstanding_delay * num_case_occurrences`
- Total runtime = communication delay (L2→L1, L1→L2, local forwarding) + computation delay in each PE (Sec. 4.2, p.9). NoC is modeled analytically with a **pipe model** using pipe width (bandwidth) and length (average delay), incorporating a pipelining effect; it is "precise when the NoC is a bus or a crossbar."
- Modeling examples given: Eyeriss's two-level hierarchical bus with dedicated channels for input/weight/output → bandwidth of **3X** models the top-level NoC; ingress/egress buffers add one cycle delay each; for an N×N 2D mesh with injection at a corner, use **bisection bandwidth N** and **average latency N**.
- Which term dominates: not fixed. Under double buffering the outstanding delay is the max of the three delays (except full-init, where they serialize). The DSE discussion notes that if NoC bandwidth is insufficient, the accelerator "suffers a communication bottleneck in the NoC" (Sec. 5.2, p.12), i.e., ingress/egress delay dominates; otherwise compute dominates. The "Latency Hiding Analysis" box in Fig. 7 implements the max/sum logic.

**What is not stated:** closed-form `GetDelay` (e.g., `latency + traffic/bandwidth` or `ceil(traffic/bw) + latency`), `GetComputeDelay` (e.g., `num_psums / ALU vector width` or `/ MACs per PE per cycle`), `GetPSumFwdDelay`, NoC latency values used in the case studies, clock frequency, DRAM latency/bandwidth effects (DRAM is drawn in Fig. 2 but no DRAM delay equations or DRAM energy are shown).

**Derived implementation suggestion (not paper text):** `GetDelay(traffic, hw) ≈ hw.latency_cycles + ceil(traffic / hw.bw_per_cycle)` (or `max(latency, traffic/bw)`); `GetComputeDelay(psums, hw) ≈ psums / hw.macs_per_pe_per_cycle` (with ALU vector width from hw config). Document whichever form you choose and calibrate qualitatively against Fig. 9/Fig. 10 ordering.

### 4.7 (d) Energy model

**Stated:**
- "Utilizing the access counts and the number of MAC operation information, MAESTRO computes the energy cost. MAESTRO includes an energy model based on those activity counts and Cacti [29] simulation, which can be replaced by any other energy model based on such activity counts (e.g., Accelergy [47])." (Sec. 4.3, p.9)
- "For energy estimation, we multiply activity counts with base energy values from Cacti [29] simulation (28nm, 2KB L1 scratchpad, and 1MB shared L2 buffer)." (Sec. 5 intro, p.10)
- Fig. 12 caption: "The access counts generated by MAESTRO are multiplied by appropriate energy values from Cacti [29]. The values are normalized to the MAC energy of C-P."
- Energy activity categories: MACs, L1 reads/writes, L2 reads/writes (per tensor). Fig. 12's break-down shows: L2Rd Sum, L2Wr Sum, L2Rd Input, L2Rd Weight, L1Rd Input, L1Rd Weight, MAC.

**Plain-text form (derived from the above, not printed as an equation):**
```
E_total = num_macs * E_MAC
        + sum_over_tensors_and_levels ( upstream_buffer_read[t]  * E_read[level]
                                      + upstream_buffer_write[t] * E_write[level]
                                      + downstream_buffer_read[t] * E_read[local_level]
                                      + downstream_buffer_write[t]* E_write[local_level] )
```
where upstream = L2/global buffer, downstream = L1/private buffer (and recursively per cluster level). No numerical values for `E_MAC`, `E_L1_read`, `E_L1_write`, `E_L2_read`, `E_L2_write` are given in the paper. Energy numbers are reported as ratios to MAC energy (Fig. 12: "Normalized Energy", CONV1 scale 0–80+; CONV11 scale 0–800+; KC-P CONV11 break-down) or as "Energy (X MACs)" (Table 5) / "Normalized Energy (10⁹ × MAC Energy)" (Fig. 13).

**Approximate Fig. 12 read-offs (plot read-off, relative to C-P's MAC energy):** VGG-16 CONV1: C-P ≈ 91, X-P ≈ 72, YX-P ≈ 79, YR-P ≈ 70, KC-P ≈ 47. VGG-16 CONV11: C-P ≈ 910, X-P ≈ 580, YX-P ≈ 560, YR-P ≈ 340, KC-P ≈ 320. In CONV11 all dataflows are dominated by L2 Read (red) and L2 Write (purple); the KC-P CONV11 break-down shows large L2Rd Weight (blue) and L2Rd Input (red) slices, tiny L2Rd Sum/L2Wr Sum, and tiny L1 reads/MAC.

### 4.8 (e) Area model

**Not in MAESTRO's analytical model.** Area appears only in the DSE tool (Sec. 5.2, p.12):
- The DSE tool "receives the same set of inputs as MAESTRO with hardware area/power constraints and the area/power of building blocks synthesized with the target technology."
- "For the cost of building blocks, we implement float/fixed point multiplier and adder, bus, bus arbiter, and global/local scratchpad in RTL and synthesis them using 28nm technology. For bus and arbiter cost, we fit the costs into a linear and quadratic model using regression because bus cost increases linearly and arbiter cost increases quadratically (e.g., matrix arbiter)."
- Constraints used: **16 mm² and 450 mW** (reported Eyeriss chip area/power [13]).
- No equations, coefficients, or block area/power values are stated. DSE search ranges/granularities for the four swept parameters (#PEs, L1 buffer size, L2 buffer size, NoC BW) are not spelled out beyond the plot axes (PE color bar 8–152; buffer 0–140 KB; area 0–16 mm²).

### 4.9 (f) Buffer size requirement formulas

From Figure 8 (p.9), per tensor, per cluster level, updated for every iteration case (factor 2 = double buffering):
```
upstream_buffer_size_req[tensor] =
    2 * Max(upstream_buffer_size_req[tensor], cluster_ingress_traffic[tensor], cluster_egress_traffic[tensor])
downstream_buffer_size_req[tensor] =
    2 * Max(downstream_buffer_size_req[tensor], num_psums, cluster_egress_traffic[tensor])
```
where the `Max` includes the previous requirement (worst-case analysis over iteration cases). Fig. 7(b): "Identify buffer size requirements based on worst-case analysis." Sec. 5.2: "During DSE runs, MAESTRO reports buffer requirements for each dataflow and the DSE tool places the exact amount buffers MAESTRO reported." No further buffer-allocation formula (e.g., additive vs per-tensor max) is stated.

### 4.10 Multi-cluster recursion and other layers (Sec. 4.4, p.10)

- "Multi-cluster cases can be split into single-cluster cases with the data dimension size set as the mapping size of the corresponding mapping directive in the upper cluster. The outstanding delay of a cluster level becomes the computation delay of the next cluster level above."
- Recursion base case: the innermost cluster whose sub-clusters are actual PEs. "Although MAESTRO performs recursion, the complexity is not high because the number of PE cluster levels are typically two or three." Edge cases at each level are also recursively processed; typically "less than 20" edge cases across cluster levels.
- Supported layers: LSTM hidden layer, pooling, fully-connected, transposed convolution, etc., if representable as a loop nest with two input tensors and one output tensor where all tensor indices are coupled in only one or two data dimensions in affine functions. Uniformly distributed sparsity is supported for any supported dataflow; more complex statistical sparsity is future work.

### 4.11 Equation summary (what to implement vs what to assume)

| Quantity | Paper status | Where |
|---|---|---|
| Access counts per tensor/level | Explicit update rules | Fig. 8, p.9 |
| Buffer size req | Explicit (2×Max worst case) | Fig. 8, p.9 |
| MAC count | Explicit accumulation `num_psums * num_active_clusters * num_case_occurrences` | Fig. 8, p.9 |
| Runtime | Explicit accumulation `outstanding_delay * num_case_occurrences`; `outstanding_delay` = sum (full init) or max (double-buffered) | Fig. 8, p.9; §4.2 |
| Per-case values (`num_psums`, ingress/egress traffic, occurrences, active clusters) | Named functions; algorithms not given | Fig. 7b, Fig. 8 |
| Delay functions (`GetDelay`, `GetComputeDelay`, `GetPSumFwdDelay`) | Not given; only NoC pipe-model description and Eyeriss/mesh examples | §4.2, p.9 |
| Reuse factors / multicast factors | Definition "local accesses per fetch"; unit+array reuse concept; no formula | §5.1 p.12; Fig. 7b, Fig. 11 |
| Energy | `counts × Cacti base energy`; no numeric constants | §4.3, §5 intro, Fig. 12 |
| Area | Not in MAESTRO; DSE uses RTL-synthesis building-block costs (linear bus, quadratic arbiter regression); no numbers | §5.2, p.12 |
| Omitted-directive inference | "automatically inferred"; no rule given | Fig. 4c, Fig. 6b, Table 3 caption, §4.1 |
| Multi-cluster composition | Explicit rule (upper mapping size sets sub-case dimension; outstanding delay → compute delay above) | §4.4, p.10 |

---

## 5. Evaluation and validation (Sec. 4.5 p.10; Sec. 5 pp.10–13)

### 5.1 Model validation (Sec. 4.5, Fig. 9, p.10)

**Exact claims:**
- Intro (p.2): "We demonstrate MAESTRO's abstract hardware model and analytic model to be within **90-95% accuracy** of actual open-source RTL [24] while being **1029-4116× faster** (10ms to run MAESTRO versus 7.2-28.8 hours for an equivalent RTL simulation on a workstation with Xeon E5-2699 processor and 64GB memory)."
- Sec. 4.5: "We validated MAESTRO's performance model against RTL simulations of two accelerators - MAERI [24] and Eyeriss [13] when running VGG16 and AlexNet respectively. Figure 9 shows that the runtime estimated by MAESTRO are within **3.9% absolute error** of the cycle-accurate RTL simulation and reported processing delay [13] in average."
- Footnote 1: "MAERI RTL is open-source. For Eyeriss, we use the reported runtime for AlexNet because detailed mapping parameters are described for only AlexNet in the paper."
- Fig. 9 caption: "Runtime model validation against MAERI [24] RTL simulation with **64 PEs** and Eyeriss [13] runtime reported in the paper with **168 PEs**."

**Metric / setup:** runtime in **million cycles** (y-axis). MAERI bars (blue) vs MAESTRO (red) for VGG16 convolutional layers C1–C13 (MAERI RTL, 64 PEs); Eyeriss bars (green) vs MAESTRO (red) for AlexNet conv layers C1–C5 (Eyeriss reported runtime, 168 PEs). No accuracy metric other than "3.9% absolute error in average" is defined (per-layer error definition not stated).

**Approximate Fig. 9 read-offs (plot read-off, million cycles):**
- VGG16 (MAERI / MAESTRO): C1 ≈ 5/5; C2 ≈ 175/171; C3 ≈ 88/86; C4 ≈ 174/168; C5 ≈ 86/83; C6 ≈ 172/163; C7 ≈ 172/163; C8 ≈ 86/78; C9 ≈ 170/154; C10 ≈ 170/155; C11 ≈ 42/33; C12 ≈ 42/33; C13 ≈ 42/33. Axis 0–150M ticks, bars exceed 150M for C2/C4/C6/C7/C9/C10.
- AlexNet (Eyeriss / MAESTRO): C1 ≈ 3.2/3.2; C2 ≈ 7.7/7.8; C3 ≈ 4.2/4.1; C4 ≈ 3.1/3.3; C5 ≈ 1.8/1.9. Axis 0–8M.

**Arithmetic inconsistency to note:** 7.2–28.8 hours is 25,920–103,680 s; 1029× and 4116× correspond to ≈25.2 s of MAESTRO runtime, not 10 ms. With 10 ms, the speedup versus those RTL times would be ≈2.6×10⁶–1.04×10⁷×. The paper states both numbers without reconciling them. (Also, the "90–95% accuracy" intro phrasing vs "3.9% absolute error" in §4.5 are two different summaries of the same validation.)

### 5.2 Case study I: dataflow trade-offs (Sec. 5.1, pp.10–12; Tables 3–4; Figures 10–12)

**Setup:** five dataflows (Table 3: C-P, X-P, YX-P, YR-P, KC-P), five DNN models (ResNet50, VGG16, ResNeXt50, MobileNetV2, UNet), **256 PEs**, **32 GBps NoC bandwidth** (Fig. 10 caption). Operators broken down per Table 4 (Early Layer, Late Layer, Point-wise, Residual, FC, Depth-wise, Aggregated Residual, Transposed). "Note that this should be considered a comparison of dataflows—not of actual designs, which can contain several low-level implementation differences" (p.10).

**Table 3 (p.10), transcribed:** "Five example dataflows used for the evaluation. For conciseness, we omit redundant directives that are automatically inferred by MAESTRO. YX-P, YR-P, and CK-P dataflows are motivated by Shidiannao [15], Eyeriss [11], and NVDLA [1], respectively. The name of each dataflow is based on spatial dimensions from the upper-most cluster level." (`Sz(X)` is used as the size of dimension X, e.g., Sz(R)=R, Sz(S)=S; the paper does not define `Sz` explicitly. Caption prints "CK-P" once, a typo for KC-P. Row citations "[14]" and "[10]" differ from the caption's [15], [11] as printed.)

| Dataflow | Directives (verbatim, top→bottom) | Characteristics (verbatim) |
|---|---|---|
| **C-Partitioned (C-P)** | `TemporalMap (1,1) K`<br>`TemporalMap (Sz(R),1) Y`<br>`TemporalMap (Sz(S),1) X`<br>`TemporalMap (Sz(R),Sz(R)) R`<br>`TemporalMap (Sz(S),Sz(S)) S`<br>`SpatialMap (1,1) C` | Large spatial reduction opportunities (large output activation reuse); Small input activation/filter reuse; Input channel (C) parallelism; No local reuse |
| **X-Partitioned (X-P)** | `TemporalMap (1,1) K`<br>`TemporalMap (1,1) C`<br>`TemporalMap (Sz(R),Sz(R)) R`<br>`TemporalMap (Sz(S),Sz(S)) S`<br>`TemporalMap (Sz(R),1) Y`<br>`SpatialMap (Sz(S),1) X` | Large temporal reuse of filter; Spatial reuse opportunities (via halo in input activation); Input column (X) parallelism; Weight-stationary |
| **YX-Partitioned (YX-P)** | `TemporalMap (1,1) K`<br>`SpatialMap (Sz(R),1) Y`<br>`TemporalMap (8+Sz(S)-1,8) X`<br>`TemporalMap (1,1) C`<br>`TemporalMap (Sz(R),Sz(R)) R`<br>`TemporalMap (Sz(S),Sz(S)) S`<br>`Cluster(8)`<br>`SpatialMap (Sz(S),1) X` | Large temporal reuse of filter; Better spatial reuse opportunities over X-P (via 2D halo in input activation); 2D activation (X and Y) parallelism; Output-stationary; Motivated by Shi-diannao [14] |
| **YR-Partitioned (YR-P)** | `TemporalMap (2,2) C`<br>`TemporalMap (2,2) K`<br>`SpatialMap (Sz(R),1) Y`<br>`TemporalMap (Sz(S),1) X`<br>`TemporalMap (Sz(R),Sz(R)) R`<br>`TemporalMap (Sz(S),Sz(S)) S`<br>`Cluster(Sz(R))`<br>`SpatialMap (1,1) Y`<br>`SpatialMap (1,1) R` | Large temporal reuse of input activation and filter; Spatial reduction opportunities (spatial reuse of output activations); Activation row (Y) and filter column (S) parallelism; Row-stationary; Motivated by Eyeriss [10] |
| **KC-Partitioned (KC-P)** | `SpatialMap (1,1) K`<br>`TemporalMap (64,64) C`<br>`TemporalMap (Sz(R),Sz(R)) R`<br>`TemporalMap (Sz(S),Sz(S)) S`<br>`TemporalMap (Sz(R),1) Y`<br>`TemporalMap (Sz(S),1) X`<br>`Cluster(64)`<br>`SpatialMap (1,1) C` | Spatial reuse of input activation; Large spatial reduction factor (64-way) over input channel (C); Input/output channel (C and K) parallelism; Weight-stationary; Motivated by NVDLA [1] |

**Table 4 (p.11) operators:** (1) CONV 2D Early Layers — VGG16 CONV1-3, MobileNetV2 CONV1, UNet Conv1-2 — large activation H/W, shallow channels. (2) CONV 2D Late Layers — VGG16 CONV4-13, MobileNetV2 CONV2-3, UNet Conv3-5 — small activation H/W, deep channels. (3) Fully-Connected — VGG16 FC1-3, ResNet50 FC1000d, ResNeXt50 FC1000d — GEMM. (4) Point-wise Conv (1×1 CONV2D) — ResNet50 CONV2-5 (Bottleneck), MobileNetV2 Bottleneck 1-7 — no parallelism in filter rows/cols, no convolutional reuse. (5) Depth-wise Conv — MobileNetV2 Bottleneck 1-7 — reduced computation vs CONV2D, reduced reuse, higher NoC BW requirements. (6) Residual Links (Skip Connections) — ResNet50 CONV2-5, MobileNetV2 Bottleneck1-7 — extra global buffer/DRAM accesses to fetch previous activation or buffer space for entire activation. (7) Aggregated Residual Blocks — ResNeXt50 CONV2-5 — more data parallelism via branching, concatenation and reduction required. (8) Transposed Convolution — UNet UpConv 1-4, DCGAN CONV1-4 — upscaled output activations, structured sparsity in output activations. Footnote 2 (p.10): "If C > Y, late layer. Else, early layer."

**Reported findings (exact claims):**
- "KC-P dataflow style dataflow provides overall low runtime and energy. However, the energy efficiency in VGG16 (Figure 10 (b)) is worse than YR-P (Eyeriss [11] style) dataflow, and the runtime is worse than YX-P (Shidiannao [15] style) dataflow in UNet (Figure 10 (e))."
- "YX-P provides short runtime to segmentation networks like UNet, which has wide activation (e.g., 572x572 in the input layer) and recovers the original activation dimension at the end via up-scale convolution (e.g., transposed convolutions)." YX-P parallelizes over both row and column dimensions.
- "The energy efficiency of YR-P dataflow in VGG16 is based on its high reuse factor (the number of local accesses per fetch) in early layers, as shown in red bars in Figure 11 (a) and (b) (note the log scale). The YR-P dataflow has **5.8× and 15.17× higher activation and filter reuse factors**, respectively, in early layers. However, in late layers, the reuse factors of YR-P and KC-P dataflow are almost similar (**difference < 11%**), so the KC-P dataflow provides similar energy efficiency as YR-P in these cases." (The sentence does not name the baseline; context and Fig. 11 indicate KC-P: early-layer activation reuse YR-P ≈ 15–20 vs KC-P ≈ 2–3; filter reuse YR-P ≈ 7k–8k vs KC-P ≈ 500 — plot read-off.)
- "Although the KC-P and YX-P dataflows provide low runtime (Figure 10), it comes with high NoC cost, as the high bandwidth requirements shown in Figure 11 (c) highlight… YX-P requires high bandwidth for point-wise convolution as it has no convolutional reuse … because of its 1x1 kernel while YX-P is optimized to exploit convolutional reuse via spatial reuse."
- **Adaptive dataflow:** "By employing the adaptive approach, we could observe a potential **37% runtime and 10% energy reduction**." (Fig. 10(f), "average case analysis across entire models in DNN operator granularity"; the baseline is not named in the sentence; from Fig. 10(f) read-off, adaptive ≈0.3B cycles vs best static YX-P ≈0.4B (≈25–37% lower) and adaptive energy ≈50k mJ vs best static KC-P ≈55k mJ (≈9–10% lower) — consistent with comparison against the best static dataflow per metric; plot read-off.) "Such an optimization opportunity can be exploited by flexible accelerators like Flexflow [25] and MAERI [24] or via heterogeneous accelerators that employ multiple sub-accelerators with various dataflow styles in a single DNN accelerator chip."

**Figure 11 (p.11) details:** "Reuse and NoC bandwidth requirements of dataflows in Table 3 with 256 PEs for four common DNN operators from Table 4." Representative operators: Early layer = CONV1 in ResNet50; late layer = CONV13 in VGG16; depth-wise = DWCONV of CONV2 in ResNeXt50; point-wise = first conv of bottleneck1 in MobileNetV2. x-axis: `C, X, YX, YR, KC, A` for (a)/(b), where A = algorithmic maximum reuse; `C, X, YX, YR, KC` for (c). Rows: Early Layer (red), Late Layer (blue), Depth-wise (green), Point-wise (orange).
- (a) Activation Reuse Factor (log scale): Early Layer y-ticks 1, 10, 100, 1000, 10k. Approx read-off: C ≈ 2, X ≈ 10, YX ≈ 10, YR ≈ 15–20, KC ≈ 2–3, A ≈ 10k. Late Layer (1..1M): C ≈ 1.5, X ≈ 5, YX ≈ 4, YR ≈ 10–12, KC ≈ 10–12, A ≈ 2M. Depth-wise (1..1000+): C ≈ 1.5, X ≈ 8, YX ≈ 7, YR ≈ 15, KC ≈ 10, A ≈ 3000–4000. Point-wise (1..1000+): C ≈ 2, X ≈ 2, YX ≈ 2, YR ≈ 6, KC ≈ 3, A ≈ 1500.
- (b) Filter Reuse Factor (log scale): Early Layer ticks 0/10/100/1000/10k/100k: C ≈ 10k, X ≈ 12, YX ≈ 300, YR ≈ 7k–8k, KC ≈ 500, A ≈ 100k+. Late Layer (0..100k): C ≈ 2, X ≈ 150, YX ≈ 150, YR ≈ 150, KC ≈ 150, A ≈ 100k+ (bars X..KC nearly equal). Depth-wise: all ≈ 1–3 except A ≈ 100k+. Point-wise: C ≈ 15k, X ≈ 15k, YX ≈ 300, YR ≈ 15k, KC ≈ 7k, A ≈ 100k+.
- (c) NoC BW Requirements (GBps): Early Layer (0..200+): C ≈ 10, X ≈ 40, YX ≈ 25, YR ≈ 5, KC ≈ 250 (over top tick). Late Layer (0..200): C ≈ 195, X ≈ 140, YX ≈ 20, YR ≈ 3, KC ≈ 55. Depth-wise (0..300): C ≈ 190, X ≈ 20, YX ≈ 45, YR ≈ 8, KC ≈ 165. Point-wise (0..300): C ≈ 70, X ≈ 55, YX ≈ 250, YR ≈ 10, KC ≈ 270.
- Note: the PDF text layer contains leftover hidden labels `NLR, WS, Shi, RS, DLA` (from an earlier figure version) at the same positions as the visible `C-P, X-P, YX-P, YR-P, KC-P`; the rendered figure uses C-P/X-P/YX-P/YR-P/KC-P. There are no "WS / OS / RS" dataflow names in Table 3 of this paper.

**Approximate Fig. 10 bar totals (plot read-off, for triage only):**

Runtime (top row), cycles:
| Model (axis range) | C-P | X-P | YX-P | YR-P | KC-P | Adaptive |
|---|---|---|---|---|---|---|
| (a) ResNet50 (0–300M) | ~75M | ~300M | ~150M | ~300M | ~40M | — |
| (b) VGG16 (0–600M) | ~200M | ~460M | ~200M | ~600M | ~110M | — |
| (c) ResNeXt (0–600M) | ~110M | ~620M | ~230M | ~620M | ~65M | — |
| (d) MobileNetV2 (0–80M) | ~10M | ~28M | ~70M | ~78M | ~2M | — |
| (e) UNet (0–3B) | ~3.3B | ~1.8B | ~0.7B | ~0.85B | ~2.5B | — |
| (f) Average (0–1B) | ~1.05B | ~1.15B | ~0.4B | ~0.95B | ~0.6B | ~0.3B |

Energy (bottom row), mJ:
| Model (axis range) | C-P | X-P | YX-P | YR-P | KC-P | Adaptive |
|---|---|---|---|---|---|---|
| (a) ResNet50 (0–60) | ~60 | ~45 | ~37 | ~20 | ~17 | — |
| (b) VGG16 (0–200) | ~200 | ~80 | ~40 | ~22 | ~30 | — |
| (c) ResNeXt (0–200) | ~200 | ~115 | ~90 | ~50 | ~35 | — |
| (d) MobileNetV2 (0–10) | ~12.7 | ~9 | ~8 | ~3.8 | ~2.8 | — |
| (e) UNet (axis labels printed 0, 1M, 10M) | >10M | ~0.85M | ~0.25M | ~0.27M | ~0.2M | — |
| (f) Average (0–600k) | ~620k | ~215k | ~90k | ~65k | ~55k | ~50k |

Stack/legend order: Early Layer (red), Late Layer (blue), Point-wise (green), Residual (orange), FC (black), Depth-wise (yellow), Aggregated Residual (purple), Transposed (light green). (Fig. 10(e) axis labels are literally printed as 0, 1M, 10M; treat as printed, not a validated unit scale.)

### 5.3 Case study II: DSE (Sec. 5.2, pp.12–13; Figure 13, Table 5)

**Setup (exact):**
- DSE searches **four hardware parameters**: "the number of PEs, L1 buffer size, L2 buffer size, and NoC bandwidth" optimized for **energy efficiency, throughput, or energy-delay-product (EDP)** within given hardware area and power constraints.
- Inputs: same as MAESTRO + area/power constraints + area/power of building blocks synthesized with target technology. Building blocks: "float/fixed point multiplier and adder, bus, bus arbiter, and global/local scratchpad" in RTL, synthesized with **28nm**; bus cost fit as a **linear** model, arbiter cost as a **quadratic** regression model.
- Pruning: "it skips design spaces at each iteration of hardware parameters by checking the minimum area and power of all the possible design points from inner loops of hardware parameters. This optimization allows it to skip invalid design points in a various granularity that reduces a large number of futile searches, which led to a large effective DSE rate ranging from **3.3K to 0.46M designs per second**, as presented in Figure 13 (c)."
- Machine: "i7-8700k CPU and 32GB memory operating Linux Mint 19 OS. We run four sets of the DSE on the machine at the same time, and all of them terminated within **24 minutes**, with effective DSE rate of **0.17M designs per second**, on average."
- "Using the DSE tool, we explore the design space of KC-P and YR-P dataflow accelerators. We set the area and power constraint as **16mm² and 450mW**, which is the reported chip area and power of Eyeriss [13]."
- Abstract (p.1): "searches across **480M designs** to identify **2.5M valid designs** at an average rate of **0.17M designs per second**, including Pareto-optimal throughput- and energy-optimized design points."

**Figure 13(c) DSE Statistics (verbatim numbers):**

| Stat | KC-P VGG16 CONV2 | KC-P VGG16 CONV11 | YR-P VGG16 CONV2 | YR-P VGG16 CONV11 |
|---|---|---|---|---|
| Number of Valid Design Points | 175,861 | 260,028 | 319,268 | 115,209 |
| Number of Explored Design Points | 3,936,256 | 251,920,384 | 3,555,328 | 227,540,992 |
| DSE Execution Time (min) | 12.20 | 18.29 | 23.68 | 8.22 |
| DSE Rate (designs/sec) | 5377.40 | 229561.13 | 3239.77 | 461356.43 |

**Figure 13(a)/(b) panels:** 2 rows (VGG16-CONV2 = early layer; VGG16-CONV11 = late layer) × 3 columns: Throughput (MAC/Cycle) vs Area (mm²) [0–16, "Area Constraint" line at 16], vs Buffer (KB) [0–140], vs Normalized Energy (10⁹ × MAC Energy) [KC-P: 0–~7 for CONV2, 0–~25/30 for CONV11; YR-P: CONV2 0–~80/120, CONV11 0–~20/30 — axes as printed per panel]. Color = number of PEs 8–152; ★ = throughput-optimized, ✚ = energy-optimized. Approx read-off of KC-P CONV11 star/cross: star near Area 16 mm², Throughput ≈133 MAC/cycle, Buffer ≈35 KB, Normalized Energy ≈9; cross near Area ≈2 mm², Throughput ≈52 MAC/cycle, Buffer ≈90 KB, Normalized Energy ≈1. (YR-P CONV11 star ≈ (14 mm², 16 MAC/cycle), cross ≈ (11 mm², 14 MAC/cycle); YR-P CONV2 star ≈ (15.5 mm², 49), cross ≈ (11.2 mm², 13).)

**NVDLA-like case study (Intro, p.2):** "For a NVDLA [1]-like dataflow (KC-Partitioned in Table 3) in VGG16 [42] CONV layer 11, we see up to a **2.16× difference in power consumption** between energy- versus throughput-optimized design points. The energy-optimized design employs **10.6× more SRAM** and **80% the PEs** of the throughput-optimized design. This leads to an **energy-delay product improvement of 65%**, with **62% throughput**."
- Definitions: the paper does not give the formulas for "power consumption", "SRAM", "EDP improvement", or "62% throughput". Presumably they compare the ★ and ✚ points of Fig. 13(a) VGG16-CONV11; "62% throughput" is ambiguous (plot read-off gives ≈52/133 ≈ 39% of throughput-opt throughput, i.e., a ~61–62% throughput *reduction*, not 62% retention). Treat these as paper-reported claims; see §5.4.

**Table 5 (p.13), transcribed:** "The impact of multicasting capability, bandwidth, and buffer size. Design points are from the design space of Figure 13 (a) VGG16-CONV2." (Header note: the "Temporal Reuse Support" super-header sits over the "Buffer Size (KB)" column in the PDF; there are no separate temporal-support Yes/No cells.)

| Design Point | Num PEs | NoC BW (Data pt/Cycle) | Spatial Reuse: Multicast | Spatial Reuse: Reduction | Buffer Size (KB) | Throughput (MAC/cycle) | Energy (× MACs) |
|---|---|---|---|---|---|---|---|
| Reference | 56 | 40 | Yes | Yes | 6.13 | 48.6 | 5.26 × 10⁹ |
| Small bandwidth | 56 | 24 | Yes | Yes | 6.13 | 34.54 | 5.26 × 10⁹ |
| No multcast (sic) | 56 | 40 | No | Yes | 2.26 | 33.39 | 7.56 × 10⁹ |
| No Sp. reduction | 56 | 40 | Yes | No | 4.68 | 32.05 | 7.77 × 10⁹ |

Text claims about Table 5 / DSE:
- "The first design point is the throughput-optimized design represented as a star in the first row of Figure 13. When bandwidth gets smaller, the throughput significantly drops, but energy remains similar. However, the lack of spatial multicast or reduction support resulted in approximately **47% energy increase**, as the third and fourth design points shows." (Computed: 7.56/5.26 = 1.437 → +43.7%; 7.77/5.26 = 1.477 → +47.7%.)
- "Whether an accelerator can achieve peak throughput depends on not only the number of PEs but also NoC bandwidth… if the NoC does not provide sufficient bandwidth, the accelerator suffers a communication bottleneck in the NoC. Such design points can be observed in the area-throughput plot in Figure 13 (a). YR-P dataflow requires low NoC bandwidth as shown in Figure 11 (c) so it does not show the same behavior as KC-P dataflow."
- "Contrary to intuition, larger buffer sizes do not always provide high throughput, as shown in buffer-throughput plots in Figure 13 (plots in the second column). The optimal points regarding the throughput per buffer size are in the top-left region of the buffer-throughput plots. The existence of such points indicates that the tiling strategy of the dataflow (mapping sizes in our directive representation) significantly affects the efficiency of buffer use."
- "the throughput-optimized designs have a moderate number of PEs and buffer sizes, implying that hardware resources need to be distributed not only to PEs but also to NoC and buffers for high PE utilization. Likewise, we observe that the buffer amount does not directly increase throughput and energy efficiency."

**Prompt-term clarifications:** `C1..C13` in the paper are the VGG16 convolutional layer labels on the x-axis of Figure 9 (validation), not DSE candidate configurations. The DSE compares 4 settings: {KC-P, YR-P} × {VGG16 CONV2, VGG16 CONV11}. The 100M/200M/300M/400M/600M/1B axis labels belong to the runtime subplots of **Figure 10** (ResNet50 up to 300M; VGG16/ResNeXt up to 600M; MobileNetV2 up to 80M; UNet up to 3B; Average up to 1B); Figure 11 has log-scale reuse axes and GBps axes, not 100M–600M axes.

### 5.4 Internal consistency checks and caveats found while reading

1. **Speedup arithmetic:** 1029–4116× with 7.2–28.8 h RTL times implies ≈25.2 s MAESTRO time, not 10 ms (with 10 ms the ratio is ≈2.6M–10.4M×). Both are stated in the intro (p.2).
2. **DSE totals:** Figure 13(c)'s four "Number of Explored Design Points" sum to 486,952,960 (~487M, consistent with "480M"); the four "valid" counts sum to 870,366 (~0.87M), **not** the abstract's "2.5M valid designs". The arithmetic mean of the four printed DSE rates is 174,883.7/s = 0.175M/s, consistent with "0.17M designs per second on average"; min/max printed rates are 3,239.77/s and 461,356.43/s (3.2K–0.46M/s, consistent with "3.3K to 0.46M/s").
3. **DSE rate/time mismatch:** For YR-P CONV2, 3,555,328 explored / (23.68 min × 60) = 2,502/s, not the printed 3,239.77/s. 3,239.77/s corresponds to 3,555,328 / 1097.4 s (18.29 min). The other three rows' rates match their printed times (5377.40, 229561.13, 461356.43).
4. **Figure 8 pseudocode:** `cluster_ingress_traffic = GetNumPSums(...)` (should semantically be an input-traffic function); `egress_delay = GetDelay(cluster_output_traffic, ...)` vs `cluster_egress_traffic`.
5. **Table 5 header:** "Temporal Reuse Support" is placed over the "Buffer Size (KB)" column; no temporal reuse support flags are tabulated.
6. **NVDLA-like metrics:** 2.16× power, 10.6× SRAM, 80% PEs, 65% EDP improvement, 62% throughput are stated without definitions/formulas; Fig. 13 read-off suggests the energy-optimized cross has ≈39% of the throughput-opt star's throughput (≈61% lower) and ≈1/9 the normalized energy. Use the text numbers as "paper-reported" and don't force algebraic consistency.
7. **Table 3 citation typos:** caption says "CK-P" and cites [15]/[11] for YX-P/YR-P, whereas the row text says "[14]" (Shi-diannao) and "[10]" (Eyeriss).
8. **Figure 10(e) energy axis:** labels are printed as 0, 1M, 10M (unusual scale).
9. **Figure 4(e):** Time Step 1 repeats the same X' sets as Time Step 0 (it depicts the intra-PE steps for a fixed outer X' block; the outer `TemporalMap(6,6) X'` supplies the other X' half).
10. **Figure 6(b):** `Cluster(3, L)` second argument unexplained; asterisked/gray directives as listed in §2.5.

---

## 6. Figure and table inventory (captions + what data they show)

**Figure 1 (p.2)** — "Convolutional layer example."
(a) Conventions table: tensor/index notation — Input Activation `I[n][c][y][x]`, Filter Weight `W[k][c][r][s]`, Output Activation `O[n][k][y'][x']`, Partial Sum `P[n][k][c][y'][x'][r][s]`; dimensions N, K, C, R, S, X, Y, X', Y'; example values N=2, K=4, C=6, R=3, S=3, X=8, Y=8, X'=6, Y'=6 (stride 1, valid conv).
(b) A convolutional layer example: multi-channel 2D conv picture (weight K=4 filters, input C=6 × 8×8, output K=4 × 6×6; N=2).
(c) Input-centric loop nest: `for n,k,c,y'<6,x'<6,r<3,s<3: O[k][y'][x'] += W[k][c][r][s]*I[c][y'+r][x'+s]`.
(d) Output-centric loop nest: `for n,k,c,y<8,x<8,r,s: O[k][y-r][x-s] += W[k][c][r][s]*I[c][y][x]`.

**Figure 2 (p.3)** — "Abstract DNN accelerator architecture model which is pervasive in many state-of-the-art accelerators [3, 11, 19, 31, 38]. The illustrated base architecture can be hierarchically organized."
Block diagram: DRAM ↔ Shared Buffer (L2 Scratch Pad) ↔ NoC ↔ PEs 0…N−1, each PE = Private Buffer (L1 Scratch Pad) + ALU (MAC Unit). Parameter callouts: shared buffer size, read/write bandwidth; DRAM bandwidth/latency; NoC bandwidth, average latency, spatial/temporal multicast and reduction implementation; number of PEs, L1 scratchpad size, vector width of ALU, precision of ALU.

**Figure 3 (p.3)** — "An operational example of a weight-stationary style accelerator with four PEs. For simplicity, input/output channels and batch are omitted. A 2x2 kernel (R=2, S=2) is used in this example."
(A) Partial sums for an output: `O0 = P0_0+P0_1+P0_2+P0_3 = W0×I0 + W1×I1 + W2×I5 + W3×I6`; sliding windows over input and output (O0..O8).
(b) Data usage timeline: PE0–PE3 over cycles 0–3, showing temporal reuse (weights held across cycles at a PE), spatial reuse/multicasting (inputs shared across PEs), spatial reuse/reduction (partial sums accumulated across PEs/cycles).

**Figure 4 (p.4)** — "An example 1D convolution and an example output-stationary dataflow on the convolution. We represent the dataflow (b) in loop nest and (c) data-centric directives. In (c), gray boxes represent omittable descriptions, which can be inferred (upper gray box) or do not affect the data reuse over PEs (lower gray box). (d) shows an abbreviated form of the dataflow description in data-centric directives. (e) and (f) show resulting mapping on PEs and iteration space, whose dots correspond to computation (or, partial sums)."
Panels: (a) original 1D-conv program (X'=12, S=6); (b) output-stationary loop-nest orchestration across 3 PEs with map targets (PE L1 buffer / PE L0 reg) and red box around PE-mapping loops; (c) directive listing per map target; (d) abbreviated directives `SpatialMap(2,2) X'` + `TemporalMap(3,3) S`; (e) per-PE x'/s index sets for Time Step 0/1; (f) iteration-space scatter with PE-colored tiles and time arrow.

**Figure 5 (p.5)** — "The impact of directive order, spatial/temporal maps, tile sizes, and clustering over 1D convolution presented in Figure 4. The first row shows mapping described using our data-centric directives. The second row shows iteration spaces whose points correspond to each partial sum. In row three to five, we show data mapping of each data structure. Finally, we describe temporal and spatial reuse opportunities from each mapping."
Table-like figure with columns A–F; rows: Mapping, Iteration Space (partial sums), Output Featuremap Data Space, Filter Weight Data Space, Input Featuremap Data Space, Temporal Reuse, Spatial Reuse, Informal Dataflow Name (see §2.3 for full transcription).

**Figure 6 (p.8)** — "An extended example of a row-stationary style dataflow mapped on a six-PE accelerator. We select our own tile sizes for any not specified in the original work [11]. We do not apply additional mapping optimizations to minimize PE under-utilization. Colors represent data replication either across time or space (PEs). Directives with asterisks indicate fully unrolled directives that cover entire data dimension with one mapping."
(a) loop nest (2 clusters of 3 PEs, parallel_for y1/y0, stride handling); (b) data-centric directive list incl. `Cluster(3, L)` and gray/asterisked directives; (c) visualized data mapping over time (Cluster 0/1 × Filter/Input/Output boxes for Time step 0 and 1); (d) coordinate-range tables per tensor × PE × time step and "Data Reuse" diagram (diagonal input reuse, vertical output reduction, horizontal weight reuse).

**Figure 7 (p.8)** — "An overview of MAESTRO's analysis framework. For simplicity, we omit components other than analysis engines."
(a) Block diagram: input descriptions (HW Resource, Data-centric Dataflow, DNN Model) → Tensor Analysis Engine → Cluster Analysis Engine → Reuse Analysis Engine → Multi-Level Cluster Analysis (Recursive) containing Performance Analysis Engine and Cost Analysis Engine → `<Performance Report>` (Runtime, Bottleneck Info., NoC BW Requirements) and `<Cost Report>` (Activity Counts (Energy), Buffer Size Requirements, Overall Data Reuse). (b) Table of analysis descriptions per engine (see §4.1).

**Figure 8 (p.9)** — "A high-level overview of algorithms in performance and cost analysis engines."
The `PerformanceAndCostAnalysisEngine` pseudocode: inputs (tensor_tbl, cluster_info_tbl, mapping_info_tbl, hw_model), output stats; iteration over data iteration cases; per-case num_case_occurrences, num_psums, ingress/egress traffic; access-count and buffer-size updates; delay computations and double-buffering branch; runtime and MAC accumulation (full listing in §4.3).

**Figure 9 (p.10)** — "Runtime model validation against MAERI [24] RTL simulation with 64 PEs and Eyeriss [13] runtime reported in the paper with 168 PEs."
Grouped bar chart: VGG16 conv layers C1–C13 (MAERI blue vs MAESTRO red; y-axis Runtime in Million Cycles, ticks 0/50/100/150; bars up to ~175M) and AlexNet conv layers C1–C5 (Eyeriss green vs MAESTRO red; y-axis 0–8M). Approx values in §5.1.

**Figure 10 (p.11)** — "Plots in top and bottom rows present runtime and energy estimation of five dataflows listed in the table, respectively. We apply 256 PEs and 32GBps NoC bandwidth. We evaluate all the dataflows using five different DNN model; Resnet50 [18], VGG16 [42], ResNeXt50 [35], MobileNetV2 [28], and UNet [34]. The final column (f) presents the average results across models for each DNN operator type listed in Table 4 and the adaptive dataflow case."
Stacked bar charts: top = Runtime (Cycles), bottom = Energy (mJ); columns (a) ResNet50 (runtime axis 0–300M; energy 0–60), (b) VGG16 (0–600M; 0–200), (c) ResNeXt (0–600M; 0–200), (d) MobileNetV2 (0–80M; 0–10), (e) UNet (0–3B; 0/1M/10M labels), (f) Average (0–1B; 0–600k, with Adaptive bar); x-axis dataflows C-P, X-P, YX-P, YR-P, KC-P (+ Adaptive in f); stacked by operator legend (Early Layer, Late Layer, Point-wise, Residual, FC, Depth-wise, Aggregated Residual, Transposed).

**Figure 11 (p.11)** — "Reuse and NoC bandwidth requirements of dataflows in Table 3 with 256 PEs for four common DNN operators from Table 4. We select representative operators from state-of-the-art DNN models (Early layer: CONV1 in Resnet50 [18], late layer: CONV13 in VGG16 [42], depth-wise convolution (DWCONV): DWCONV of CONV2 in ResNeXt50 [35], point-wise convolution: first conv of bottleneck1 in MobilenetV2 [28] C, X, YX, YR, and KC refers to C-P, X-P, YX-P, YR-P, and KC-P dataflows. A refers to algorithmic maximum reuse.)."
Grid of 4 rows (Early Layer, Late Layer, Depth-wise, Point-wise) × 3 columns: (a) Activation Reuse Factor (log scale), (b) Filter Reuse Factor (log scale), (c) NoC BW Requirements (GBps, linear per-row scales 0–200/0–150/0–150+/0–300); x-axis C, X, YX, YR, KC, A for (a)/(b) and C, X, YX, YR, KC for (c). Approx values in §5.2.

**Figure 12 (p.11)** — "The breakdown of energy consumption (MAC and L1/L2 scratchpad access energy) of the dataflows from Table 3. The access counts generated by MAESTRO are multiplied by appropriate energy values from Cacti [29]. The values are normalized to the MAC energy of C-P."
Stacked bars for VGG-16 CONV1 (y 0–80+, ticks 0/20/40/60/80) and VGG-16 CONV11 (y 0–800+, ticks 0/200/400/600/800), x = C-P, X-P, YX-P, YR-P, KC-P; stack = L1 Read (orange), L1 Write (green), L2 Read (red), L2 Write (purple), MAC (blue). Right: CONV11 KC-P break-down stack with slice labels L2Rd Sum, L2Wr Sum, L2Rd Input, L2Rd Weight, L1Rd Input, L1Rd Weight, MAC.

**Figure 13 (p.13)** — "The design space of an accelerator with (a) KC-P and (b) YR-P dataflow. We highlight the design space of an early and a late layer to show their significantly different hardware preference. We apply the area and power of Eyeriss [13] as area/power constraints to the DSE.(16mm², 450mW [13]). The color of each data point indicates the number of PEs. Design points with fewer PEs can be paired with larger buffer sizes, up to the area budget. We mark the throughput- and energy-optimized designs using a star and cross."
(a)/(b): 2 rows (VGG16-CONV2, VGG16-CONV11) × 3 scatter columns (Throughput vs Area, Throughput vs Buffer (KB), Throughput vs Normalized Energy (10⁹ × MAC Energy)); color = Number of PEs 8–152; ★ = Throughput-Optimized Design, ✚ = Energy-Optimized Design; "Area Constraint" at 16 mm². (c) DSE Statistics table (see §5.3 for numbers). Approx star/cross locations in §5.3.

**Table 1 (p.7)** — reuse opportunities vs spatially mapped dim and innermost temporally mapped dim (full transcription in §2.6).

**Table 2 (p.7)** — hardware implementation choices for spatial/temporal multicast/reduction (full transcription in §2.6).

**Table 3 (p.10)** — five example dataflows C-P, X-P, YX-P, YR-P, KC-P with directives and characteristics (full transcription in §5.2).

**Table 4 (p.11)** — DNN operators, examples, characteristics (summary in §5.2).

**Table 5 (p.13)** — impact of multicasting capability, bandwidth, and buffer size; 4 design points (full transcription in §5.3).

---

## 7. Scope recommendation for `maestro_lite`

### 7.1 Minimal inputs per run

1. **One layer shape**: e.g., Figure 1/6 layer `N=2, K=4, C=6, Y=8, X=8, R=3, S=3, stride=1` (Y'=X'=6), or a single VGG16/ResNet layer. The paper does not tabulate layer shapes of the five models, so for other layers use standard external model specs and record them as assumptions.
2. **Mapping**: ordered list of directives, e.g., Table 3 dataflows instantiated with `Sz(R)=R`, `Sz(S)=S`, cluster sizes (e.g., `Cluster(8)`, `Cluster(Sz(R))`, `Cluster(64)`), or the Fig. 4(d) / Fig. 5 A–F / Fig. 6(b) directives.
3. **HW config**: `num_pes` (256 for Fig. 10/11, 56 for Table 5, 64/168 for Fig. 9), `noc_bw` (32 GBps for Fig. 10; or data-pt/cycle for Table 5), `noc_latency_cycles`, L1/L2 buffer sizes or buffer-req mode, ALU MACs/cycle/PE, and energy constants `{E_mac, E_l1_rd, E_l1_wr, E_l2_rd, E_l2_wr}`.
4. **Outputs**: total MACs, runtime (cycles), per-tensor per-level read/write counts, buffer size requirements, ingress/egress traffic, reuse factors, NoC BW requirement, energy (normalized).

### 7.2 Ranked, realistic reproduction targets

1. **Tier 0 — exact structural reproductions (no unknown constants needed):**
   - Figure 4: parse `SpatialMap(2,2) X'`, `TemporalMap(3,3) S` on the 1D conv; reproduce Fig. 4(e) per-PE/per-time-step index sets and total MACs = 72 with 4 time steps (see §2.2). Unit-test the semantics of size/offset, folding, overlap.
   - Figure 5 A–F: compute per-PE/per-time-step data indices and classify reuse (temporal/spatial, multicast/reduction) using Table 1 logic; reproduce the names/classification in §2.3. Check E shows partial temporal input reuse and F shows 2 clusters × 3 PEs with X' across clusters, S within clusters.
   - Figure 6: with the 14-directive list on the N=2,K=4,C=6,Y=8,X=8,R=3,S=3 layer and 6 PEs, reproduce the Fig. 6(d) coordinate tables (input Y 0–2 / 1–3 across clusters, weight fixed per PE across time, output Y'=0 for Cluster 0 / 1 for Cluster 1) and the reuse directions (diagonal input, temporal weight, vertical output reduction). This validates cluster-level mapping and overlap/offset handling.
   - Table 1/Table 2: implement as lookup rules for reuse classification and HW-implementation advice.
2. **Tier 1 — access counts, reuse factors, NoC BW trends (only shape + mapping + hw PEs/BW needed; absolute energy constants not needed if normalized):**
   - Figure 11-style plots: for one early layer (ResNet50 CONV1-like: large H/W, shallow C), one late layer (VGG16 CONV13-like: small H/W, deep C), one depth-wise, one point-wise layer, compute activation reuse factor, filter reuse factor and NoC BW requirement for C-P, X-P, YX-P, YR-P, KC-P (and algorithmic max A = product of reuse opportunities). Target trends: YR-P > KC-P activation/filter reuse in early layer (paper: 5.8× activation, 15.17× filter); YR-P ≈ KC-P reuse in late layers (<11% difference); KC-P/YX-P high BW demand; YX-P very high BW for point-wise; YR-P low BW. Layer shapes are not in the paper (use standard shapes and document).
   - Figure 12-style energy breakdown: for VGG16 CONV1 (early) and CONV11 (late) — using standard external VGG16 layer shapes, since the paper does not tabulate them (e.g., CONV1: 224×224, C=3→64, K=64, 3×3; CONV11: 14×14, C=512→512, K=512, 3×3; NOT paper values) — compute per-tensor L1/L2 read/write counts and multiply by assumed Cacti-like energy constants normalized to MAC energy; target qualitative ordering: CONV1 energy small (C-P highest, KC-P/YR-P lowest), CONV11 energy ~10× larger, dominated by L2 read/write; KC-P and YR-P much lower than C-P. Exact bar heights require the paper's unknown energy constants and exact tile sizes.
3. **Tier 2 — runtime / energy comparisons (need assumptions for delays, ALU width, buffer capacities, energy constants):**
   - Figure 10/Table 5/Figure 9 qualitative trends: for 256 PEs and 32 GBps, compare C-P/X-P/YX-P/YR-P/KC-P runtime & energy on a few operator types (A = algorithmic max reuse; adaptive = per-operator best dataflow). Check adaptive beats any single static dataflow (paper: 37% runtime, 10% energy reduction). For Table 5, use 56 PEs and the 40 vs 24 data-pt/cycle settings with multicast/reduction switches to inspect throughput/energy direction (reference 48.6 MAC/cycle, 5.26×10⁹ MAC-energy; small BW 34.54; no multicast 33.39 / 7.56×10⁹; no reduction 32.05 / 7.77×10⁹) — exact match needs unknown tile sizes and energy constants.
   - Figure 9: reproduce the VGG16 C1–C13 runtime *shape* (heavy C2/C4/C6/C7/C9/C10 ≈ 150–175M cycles, light C3/C5/C8 ≈ 80–90M, C11–C13 ≈ 33–42M) with a fixed 64-PE config and a fixed mapping; exact MAERI/Eyeriss values need their RTL configs/mappings (not in paper).
4. **Tier 3 — DSE / Figure 13 / NVDLA case study (not realistically reproducible without external constants):**
   - Requires area/power models (28nm synthesis numbers, bus linear & arbiter quadratic regression coefficients) that are not in the paper, plus unknown DSE search granularity. Could only attempt a toy DSE with assumed per-PE/per-KB area & power to show qualitative trends (NoC BW bottleneck at high PE counts; larger buffers not always better; energy-opt vs throughput-opt trade-off). Do not claim the 2.16×/10.6×/80%/65%/62% numbers unless calibrated to external data.

### 7.3 Constants available vs must be assumed

| Item | Paper value / status |
|---|---|
| PE counts | 256 (Fig. 10/11); 64 (MAERI, Fig. 9); 168 (Eyeriss, Fig. 9); 56 (Table 5); 8–152 color scale (Fig. 13); sweep range/granularity not stated |
| NoC bandwidth | 32 GBps (Fig. 10–12 runs); 40 / 24 data pt/cycle (Table 5); NoC BW swept in DSE (ranges not stated) |
| NoC latency | **not stated** in any case study (only modeling guidance: ingress/egress buffers +1 cycle; N×N mesh corner injection: bisection BW N, avg latency N) |
| Buffer sizes | DSE sweep axes 0–140 KB; Table 5: 6.13 / 6.13 / 2.26 / 4.68 KB; Cacti base config: 2 KB L1, 1 MB L2; buffer sizes used in Fig. 10/11 runs **not stated** (presumably MAESTRO-reported requirements) |
| Area/power constraints | 16 mm², 450 mW (Eyeriss [13]) |
| Synthesis technology | 28 nm (building blocks + Cacti) |
| Energy per MAC / per L1/L2 access | **not stated numerically**; from Cacti 28nm, 2KB L1, 1MB L2; reported only as normalized values (Figs. 12, 13, Table 5) |
| Area/power of blocks; bus/arbiter regression coefficients | **not stated** |
| ALU vector width / precision in case studies | parameter exists in Fig. 2; values used in case studies **not stated** |
| Clock frequency | **not stated** (runtime reported in cycles) |
| DRAM bandwidth/latency/energy | parameter exists in Fig. 2; values and DRAM energy terms **not stated**; Fig. 12 breakdown is MAC + L1/L2 only |
| Layer shapes of evaluated DNNs | **not tabulated** (only toy example N=2,K=4,C=6,Y=8,X=8,R=3,S=3; Fig. 11 operator layer names; UNet 572×572 mentioned; VGG16 CONV1–13 numbering) |
| Tile sizes (`Sz(R)`, `Sz(S)`, cluster sizes in Table 3 dataflows) | `Sz(X)` not formally defined; instantiate per layer/hardware (e.g., Sz(R)=R, Sz(S)=S); chosen values for Fig. 10–12 **not stated** |
| `GetDelay`, `GetComputeDelay`, `GetPSumFwdDelay` formulas | **not stated** |
| Omitted-directive inference rules | **not stated** |

### 7.4 Suggested validation checks for `maestro_lite`

- Total MACs for any dataflow/mapping = `N·K·C·Y'·X'·R·S` for a dense layer (matches Fig. 8 MAC accumulation); check per-PE-per-step partial-sum counts against Fig. 4(e) and Fig. 6(d).
- Runtime ≥ total MACs / (PEs × MACs/PE/cycle) (compute bound) and ≥ total ingress+egress bytes / BW (if serialized); with double buffering, steady-state runtime ≥ max(compute, ingress, egress) per case.
- Buffer-size requirement = 2 × max per-case traffic/partial sums (Fig. 8 formula).
- Reuse-factor ordering for an early layer: YR-P ≈ 5.8× KC-P activation reuse, ≈15× filter reuse (within modeling assumptions); late layer: YR-P vs KC-P within ~11%.
- Adaptive per-operator dataflow ≤ best static dataflow in runtime and energy.
- Table 5 direction: smaller NoC BW drops throughput while energy stays similar; disabling spatial multicast or spatial reduction raises energy by ~40–48% and lowers throughput.

---

## 8. Official code repository, availability, license

- **What the paper gives:** reference [2] "2019. MAESTRO project page. **https://synergy.ece.gatech.edu/tools/maestro/**" (p.14; also the embedded hyperlink target behind [2] in the PDF). Sec. 4 (p.7): "In the interest of space, we only discuss high-level algorithms without edge case handling, multiple layers, and multiple cluster levels. For details, we present them in our open-source repository [2]."
- **No GitHub URL, repository name, or source-code identifier is given in the paper.** Only the project-page URL above. (I did not verify the live page.)
- **No license is stated anywhere in the paper** (no license name, no license file reference, no artifact badge). The only "open-source" statements concern (a) the MAESTRO repository [2] and (b) MAERI RTL [24] ("MAERI RTL is open-source", footnote 1, p.10). Therefore: availability = "open-source repository via project page [2]" per paper; license = **not stated**.

---

## 9. Exact-quote reference for headline numbers

- p.1 abstract: "searches across 480M designs to identify 2.5M valid designs at an average rate of 0.17M designs per second, including Pareto-optimal throughput- and energy-optimized design points."
- p.2 intro: "within 90-95% accuracy of actual open-source RTL [24] while being 1029-4116× faster (10ms to run MAESTRO versus 7.2-28.8 hours for an equivalent RTL simulation on a workstation with Xeon E5-2699 processor and 64GB memory)."
- p.2 intro: "up to a 2.16× difference in power consumption … 10.6× more SRAM and 80% the PEs … energy-delay product improvement of 65%, with 62% throughput."
- p.10 §4.5: "within 3.9% absolute error of the cycle-accurate RTL simulation and reported processing delay [13] in average."
- p.10 §5: "base energy values from Cacti [29] simulation (28nm, 2KB L1 scratchpad, and 1MB shared L2 buffer)."
- p.12 §5.1: "5.8× and 15.17× higher activation and filter reuse factors, respectively, in early layers"; "difference < 11%"; "potential 37% runtime and 10% energy reduction."
- p.13 §5.2: "effective DSE rate ranging from 3.3K to 0.46M designs per second"; "all of them terminated within 24 minutes, with effective DSE rate of 0.17M designs per second, on average"; "area and power constraint as 16mm² and 450mW"; "approximately 47% energy increase."
