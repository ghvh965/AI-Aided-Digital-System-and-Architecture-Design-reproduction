# 参考文献与官方资源（References and Official Resources）

本文件列出阅读报告（docs/review_notes.md）中两篇论文的引用信息与官方资源。书目字段于 2026-12-16 通过 Crossref REST API（api.crossref.org）、arXiv abs 页面、OpenAlex 与 GitHub API 核对；被引次数为当日上述服务返回的数值，仅供大致参考，会随时间变化。链接的可达性也于同日用 curl 检查，结果随附。本仓库不重新分发论文 PDF 或文本抽取件，详见文末第 4 节。

## 1. 论文一：MAESTRO（MICRO 2019）

**正式引用**

H. Kwon, P. Chatarasi, M. Pellauer, A. Parashar, V. Sarkar, and T. Krishna, "Understanding Reuse, Performance, and Hardware Cost of DNN Dataflows: A Data-Centric Approach Using MAESTRO," in *Proceedings of the 52nd Annual IEEE/ACM International Symposium on Microarchitecture (MICRO '52)*, Columbus, OH, USA, Oct. 12-16, 2019, ACM, pp. 754-768.

- DOI: 10.1145/3352460.3358252（https://doi.org/10.1145/3352460.3358252 ）
- Crossref 核对（2026-12-16）：type = proceedings-article；container-title = "Proceedings of the 52nd Annual IEEE/ACM International Symposium on Microarchitecture"；page = "754-768"；published = 2019-10-12；publisher = ACM；event = MICRO '52, Columbus OH, USA。Crossref 登记的标题为截断形式 "Understanding Reuse, Performance, and Hardware Cost of DNN Dataflow"，带副标题的完整标题以论文首页与 arXiv 记录为准。
- arXiv: arXiv:1805.02566 [cs.DC]（首次提交 2018-05-04，v6 为 2020-05-11，共 15 页，正文与 MICRO 版一致）。https://arxiv.org/abs/1805.02566
- 本仓库工作副本：papers/maestro_micro2019_arxiv1805.02566.pdf（即 arXiv:1805.02566v6），papers/maestro_text.txt 为阅读用文本抽取。阅读报告中的页码均指该 PDF 的页码（1-15）。
- 被引次数（2026-12-16 查询）：Crossref 296，OpenAlex 400，Semantic Scholar 381。

**期刊扩展版（不同论文，非本次评述对象）**

H. Kwon, P. Chatarasi, V. Sarkar, T. Krishna, M. Pellauer, and A. Parashar, "MAESTRO: A Data-Centric Approach to Understand Reuse, Performance, and Hardware Cost of DNN Mappings," *IEEE Micro*, vol. 40, no. 3, pp. 20-29, May/June 2020.

- DOI: 10.1109/MM.2020.2985963，经 Crossref 核对（IEEE Micro 40(3): 20-29，2020-05；publisher = IEEE；作者顺序与 MICRO 版不同，已按 Crossref 记录列出）。
- IEEE Xplore 文档号 9076333（链接见 MAESTRO 官方项目主页）；被引次数 Crossref 206（2026-12-16）。

## 2. 论文二：Karimi 等（IJCTA 2023）

**正式引用**

F. Karimi, R. Faghih Mirzaee, A. Fakeri-Tabrizi, and A. Roohi, "Design and evaluation of ultra-fast 8-bit approximate multipliers using novel multicolumn inexact compressors," *International Journal of Circuit Theory and Applications*, vol. 51, no. 7, pp. 3454-3479, July 2023 (first published online 3 April 2023). Wiley. ISSN 0098-9886 / 1097-007X.

- DOI: 10.1002/cta.3613（https://doi.org/10.1002/cta.3613 ）
- Crossref 核对（2026-12-16）：type = journal-article；container-title = "International Journal of Circuit Theory and Applications"；volume = 51；issue = 7；page = "3454-3479"；published-print = 2023-07；published-online = 2023-04-03；publisher = Wiley。
- arXiv: arXiv:2107.11881（首次提交 2021-07-25，最新版 2023-08-15，注明已在 IJCTA 发表，共 21 页）。https://arxiv.org/abs/2107.11881
  - 注意：arXiv 记录标题与期刊版不同，为 "Ultra-Fast, High-Performance 8x8 Approximate Multipliers by a New Multicolumn 3,3:2 Inexact Compressor and its Derivatives"；本仓库 PDF 的正文标题为期刊版标题。引用时建议使用期刊版标题与 DOI，并同时给出 arXiv 编号。
- 本仓库工作副本：papers/karimi_approx_mult_arxiv2107.11881.pdf（arXiv:2107.11881 最新版），papers/karimi_text.txt 为阅读用文本抽取。阅读报告中的页码均指该 PDF 的页码（1-21）。
- 被引次数（2026-12-16 查询）：Crossref 10，OpenAlex 12，Semantic Scholar 7。

## 3. 官方资源与链接

### 3.1 MAESTRO

- 项目主页：https://maestro.ece.gatech.edu/ （HTTP 200，2026-12-16）。页面给出 MICRO 2019 与 IEEE Micro 2020 两版论文、教程与文档入口。
- 论文引用的项目页（参考文献 [2]）：https://synergy.ece.gatech.edu/tools/maestro/ ，目前重定向到 https://gt-synergy-lab.github.io/ （HTTP 200）。
- 官方开源仓库：https://github.com/maestro-project/maestro （MIT License；论文中不写仓库地址，由项目主页链接，旧地址 https://github.com/georgia-tech-synergy-lab/maestro 重定向至此）。
- arXiv 摘要页与 PDF：https://arxiv.org/abs/1805.02566 （HTTP 200）与 https://arxiv.org/pdf/1805.02566.pdf （项目主页给出的官方 PDF 链接）。
- ACM Digital Library（Crossref 为 DOI 登记的出版社落地页）：https://dl.acm.org/doi/10.1145/3352460.3358252 （curl 返回 HTTP 403，为站点反爬限制；DOI 解析目标与 Crossref 记录一致）。
- IEEE Xplore：MICRO '52 为 ACM/IEEE 联合会议，但 Crossref 为 DOI 10.1145/3352460.3358252 登记的唯一出版社链接是 ACM DL。项目主页链接的 IEEE Xplore 条目 https://ieeexplore.ieee.org/document/9076333 对应 2020 年 IEEE Micro 扩展版，其 DOI 10.1109/MM.2020.2985963 已通过 Crossref 核对（IEEE Micro 40(3): 20-29）。IEEE Xplore 页面本身对自动请求返回 HTTP 202 验证页，无法直接抓取标题，因此该链接只做了 Crossref 层面的间接确认。

### 3.2 Karimi 等

- Wiley DOI 落地页：https://doi.org/10.1002/cta.3613 （DOI 经 Crossref 核对，解析到 https://onlinelibrary.wiley.com/doi/10.1002/cta.3613 ；curl 返回 HTTP 403，为 Wiley 反爬限制）。
- 该文为 Wiley 期刊论文，不在 IEEE Xplore 收录，IEEE Xplore 层面无可核对条目。
- arXiv 摘要页与 PDF：https://arxiv.org/abs/2107.11881 （HTTP 200）与 https://arxiv.org/pdf/2107.11881 。
- 代码与数据：论文未给出 RTL 或软件仓库；实验所用的图像集为论文参考文献 [42] 指向的 Local Image Sharpness Database，正文只说明为 6 张 384×284 彩色图像，未附下载内容，本仓库未使用该数据库。

## 4. 关于论文 PDF 的分发

- 本仓库不重新分发两篇论文的出版社 PDF，也不重新分发 arXiv PDF。papers/ 下的两份 PDF 是 arXiv 预印本的本机工作副本（arXiv:1805.02566v6 与 arXiv:2107.11881，后者正文为已被 IJCTA 发表的版本），papers/*_text.txt 是阅读用文本抽取；仓库 .gitignore 已排除 papers/*.pdf 与 papers/*.txt（注释为 "local paper PDFs / text dumps are working copies, not redistributed"）。
- 需要原文时请使用上面的 DOI 或 arXiv 链接。引用页码时请注明所据版本：本仓库报告中的页码对应上述两份 arXiv PDF（MAESTRO 15 页，Karimi 21 页），与出版社排版页码（MAESTRO 为 754-768，Karimi 为 3454-3479）不是同一套分页。
