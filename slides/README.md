# 论文评述与复现演示文稿

MAESTRO  /  KARIMI

- `Review_team12.pptx` 为 10 页可编辑演示文稿，每页附讲稿。
- `Review_team12.pdf` 为 PowerPoint 导出的阅读版。
- `assets/` 保存复现图表，`deck_part1.py` 至 `deck_part3.py` 提供各页内容。

如需重新生成，先安装根目录的依赖，再从项目根目录执行以下命令。重建会覆盖同名文件，请在副本中操作。

```bash
python -m pip install python-pptx PyMuPDF
python slides/build_ppt_swiss.py --strict
```

Windows 本机安装 PowerPoint 后可加 `--export`，同时导出 PDF 和预览图。本地实验无需重建演示文稿。
