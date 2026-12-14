# 译读 v4 · 本地与在线互译

Windows 独立浮窗，支持 28 种语言互译，无全局快捷键。

## 安装或升级

1. 安装 Windows 64 位 Python 3.12，勾选 Tk 和 Add Python to PATH。
2. 解压到可写目录，双击 start.cmd。首次安装需要联网下载依赖、28 个 OCR 语言包以及约 630 MB 的翻译模型。安装脚本按 SHA-256 校验模型。网络中断可重新启动。
3. 从 v3 升级时建议解压到新目录，可复制旧版的 data 目录复用语言包。安装成功后，无需联网即可启动和本地翻译。如需重新检查模型，请删除 .venv 目录内的 ready-v4 文件并重新启动。

## 使用

在左上角选择翻译模式。启动时默认「本地离线」，文字和截图均在本机处理。翻译失败不会自动切换到网络。「Google 在线」会将待翻译文字发送给 Google，请避开敏感内容。服务可能限流或不可用。

选择源语言和目标语言，点「框选」后拖选屏幕文字，松开翻译，右键取消。也可以输入或粘贴后点「翻译」。点「交换」可对调语言和上次译文。切换模式后需重新点击「翻译」。

框选自动识别主要覆盖英语、简体中文、日语、俄语、德语、法语、西班牙语和韩语。其他语言请手选源语言。短句、混排、繁简字和专业术语可能误判。

## 模型与用途

本地翻译使用 Meta [NLLB-200 distilled 600M](https://huggingface.co/facebook/nllb-200-distilled-600M) 的 [CTranslate2 INT8 转换版](https://huggingface.co/JustFrederik/nllb-200-distilled-600M-ct2-int8/tree/302d78f00e6fdb50a1064059df7c392b735e9d05)，模型按 [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) 许可，仅限非商业用途。识别包来自 [Tesseract tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast)。本仓库不含模型权重。
