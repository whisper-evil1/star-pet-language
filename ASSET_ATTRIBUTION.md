# 素材与数据来源、许可边界

本项目为本地桌面宠物，所有外部素材与数据均按各自许可使用。以下代码之外的权利声明单独列出，避免把代码许可误当成素材许可。

## 1. 奶蛙动画图集

- 来源：<https://github.com/Maple498/nai-wa-codex-pet>（`spritesheet.webp`）
- 许可：**CC BY 4.0**，协议原文：<https://creativecommons.org/licenses/by/4.0/>
- 素材文件：`assets/pets/naiwa/source/spritesheet.webp`（原始图集，未改像素）
- 本项目改动：按 8×11 网格切帧；等比缩放到 360×360 画布；透明区转为键色 `#00ff01`；把原有九组动作映射到桌宠的 11 个状态；降落伞使用项目共享伞面另做合成。脚本见 `tools/import_naiwa.py`。
- 原型声明：「奶龙 / 奶蛙」的网络流行形象原型不在上游项目能授予的权利范围内。CC BY 4.0 只覆盖上游实际创作的像素绘制与图集制作，不覆盖形象权、商标权。在公开或商业发布前请自行确认。

## 2. EmpatheticDialogues 共情对话数据

- 来源：<https://github.com/facebookresearch/EmpatheticDialogues>
- 数据下载：<https://dl.fbaipublicfiles.com/parlai/empatheticdialogues/empatheticdialogues.tar.gz>
- 许可：**CC BY-NC 4.0**（署名—非商业），协议原文：<https://creativecommons.org/licenses/by-nc/4.0/>
- 引用：Rashkin et al., *Towards Empathetic Open-domain Conversation Models: a New Benchmark and Dataset*, ACL 2019.
- 规模：训练集 76,673 条，32 类情绪标签；本项目重点参考 anxious(2,456)、sad(2,634)、lonely(2,503)、afraid(2,511)、angry(2,740)，以及积极标签 excited(2,935)、proud(2,719)、grateful(2,487)、hopeful(2,404)、confident(2,440)、impressed(2,381)、anticipating(2,439) 的回应模式。
- 本项目改动：**没有复制原句**。按标签归纳出「接住感受 / 正常化 / 邀请细说 / 陪伴 / 一个小动作」五类中文回应策略，写入 `data/empathy_phrases.json`；积极标签部分提炼为「镜像喜悦 / 肯定 / 祝福 / 放大 / 具体追问」，并按六种真实处境改写成 `data/cheer_phrases.json`。两份数据都由 `pet_chat.py` 与 `pet_dialogue.py` 读取。这些是衍生的策略表达，不是数据集原文的翻译版本。
- 使用限制：CC BY-NC 4.0 要求非商业使用。若项目后续转为商业用途，需替换这部分策略数据或取得单独授权。

## 3. 其余素材

原有九只宠物（星狐、奶糖、团团、布丁、可可、美美、泡泡、牙牙、云汐）的图集与帧为本仓库自带，来源与构建方式见 README。

网页场景插画、共享伞面等素材沿用原仓库说明。
