# Workspace V3 技能审视设计记录

基线为 `e2e5adc877ed43fa4baa973cd8aad3d5261118d2`。本次授权涵盖建立机制、配套测试与镜像，后续提案仍须单独判断授权。参见[既有迁移决策](upgrade.md)和[日常使用](guide.zh-CN.md#什么时候会建议改进技能)。

## 本地调查与决策

原有纠错路径能从反例追查已加载的指导、规则和执行差异。缺口在于成功路径没有对应入口，也缺少判断工具升级是否值得改变操作流程的步骤。保留原有三项工程技能的边界。追踪负责选中了谁，比较负责同条件差异，独立验收负责按原始标准验证。审视只判断未来哪一步值得改变、由谁维护。

| 决策点 | 权威位置与理由 |
| --- | --- |
| 何时加载 | [入口](../AGENTS.md#route-by-intent)按任务和已观察到的信号路由。普通工作无需结束报告。维护检查绑定意图首链接，再用运行文件集合检查实际目标，避免另外维护一份核心技能名单 |
| 如何使用项目能力 | [Tools](../.agents/references/engineering.md#tools)可单独读取。发现、执行授权和结果验证分开。命令改名时只需调整项目入口与用例 |
| 经验放在哪里 | [项目知识](../.agents/references/knowledge.md)保存项目事实、失效条件和工作流。[review-skills](../.agents/skills/review-skills/SKILL.md)判断保留、改进、合并、拆分或退役。确定性逻辑和测试仍在项目 |
| 谁批准和执行 | [Improvement](../.agents/references/workspace.md#improvement)统一接收纠错与审视提案。未获授权只回复。已授权由代理核对完整批次并同步。没有后台执行、会话归档或新增权限 |

### 现有工具的边界

[agent.py](../tools/agent.py) 的 `check` 验证结构与字节一致性，无法证明自然触发或语义互斥。`sync` 只创建或替换受管镜像，沿用整批根路径、操作和前后摘要绑定。`install` 向独立根安装快照，拒绝冲突，不传送维护工具和项目经验。两个客户端的技能通过相同的相对链接找到共享参考资料。无 CLI 时仍可按标题阅读。

[guidance.py](../tools/guidance.py) 的 `doctor` 只描述候选启动链，`context` 可读取二级标题或验证已记录的文件指纹。字节匹配不能证明配置仍生效。[retrieval.py](../tools/retrieval.py) 的 `map` 提供限域文本、Python 静态导入和可选符号线索。其文件类型不含 Makefile、package.json 等入口，发现工具仍需检查项目实际注册与调用方。

[workspace.py](../tools/workspace.py) 按普通目录寻找成员及更深层指令，检查与共享名冲突的目录、声明和命令。成员的 AGENTS.md 可生成镜像，成员私有技能没有同等的配对、分发和跨客户端发现保证。基线中没有实际成员可证明新增管理层的收益。优先复用项目地图和工作流。若未来确有独立触发需求，应先验证根目录及成员启动差异、局部重名、迁移和安装隔离，再决定是否扩展管理契约。

当前维护 CLI 的少量命令已有帮助、注册和黑盒测试。没有第二个需要频繁同步的完整参数目录。暂不生成命令手册。若今后有已证实的重复维护成本，可从稳定的公开元数据生成精简索引，测试隐藏项、别名、嵌套命令及版本漂移，人工保留选择条件和验证方法。

## 外部证据

以下为官方文档建议和各仓库固定提交的静态核对。未运行第三方仓库，没有推断其实际通过率或本工作区效果。

- [Codex 技能文档](https://learn.chatgpt.com/docs/build-skills)说明渐进加载和客户端描述可见性差异。[OpenAI OSS 实践](https://developers.openai.com/blog/skills-agents-sdk/)展示入口条件与仓库流程分工。[OpenAI 评测实践](https://developers.openai.com/blog/eval-skills/)将工具轨迹和最终产物分别检查。
- Agent Skills 的[编写](https://agentskills.io/skill-creation/best-practices)、[脚本](https://agentskills.io/skill-creation/using-scripts)和[评测](https://agentskills.io/skill-creation/evaluating-skills)指南支持短流程、复用现有命令和同输入基线。沿用本仓库的隔离评测目录，避免答案随技能分发。
- OpenAI Python SDK 的[技能脚本](https://github.com/openai/openai-agents-python/blob/cca301d5176cc82e1146b240ebd6db56900006c1/.agents/skills/code-change-verification/scripts/run.sh#L54-L79)调用 [Makefile](https://github.com/openai/openai-agents-python/blob/cca301d5176cc82e1146b240ebd6db56900006c1/Makefile#L34-L98)，格式化会写文件，各测试目标范围不同。JS SDK 的[选择脚本](https://github.com/openai/openai-agents-js/blob/3f3d0a6880e666a9232229eb7d3efd54d513e417/.agents/skills/code-change-verification/scripts/run.mjs#L66-L101)读取[包命令](https://github.com/openai/openai-agents-js/blob/3f3d0a6880e666a9232229eb7d3efd54d513e417/package.json#L100-L104)，[格式检查](https://github.com/openai/openai-agents-js/blob/3f3d0a6880e666a9232229eb7d3efd54d513e417/scripts/prettier-changed.mjs#L48-L69)零目标可返回 0。
- pnpm 的[测试技能](https://github.com/pnpm/pnpm/blob/266eaed1aff92111a1f49649c03202de1361e4db/.agents/skills/testing-changes/SKILL.md)指导选范围，[影响面脚本](https://github.com/pnpm/pnpm/blob/266eaed1aff92111a1f49649c03202de1361e4db/pnpm/scripts/test-affected.mjs)和[测试](https://github.com/pnpm/pnpm/blob/266eaed1aff92111a1f49649c03202de1361e4db/pnpm/scripts/test-affected.test.mjs)维护映射。VS Code 的[技能](https://github.com/microsoft/vscode/blob/b03a339a25b374810f736be6dcd24fced01c8448/.github/skills/unit-tests/SKILL.md)与[测试工具用例](https://github.com/microsoft/vscode/blob/b03a339a25b374810f736be6dcd24fced01c8448/src/vs/workbench/contrib/testing/test/common/testingChatAgentTool.test.ts#L815-L829)关注零执行。
- Astro 同一提交中，[技能](https://github.com/withastro/astro/blob/ab4ce0857a2926c9f703b86831f73c04d70fb752/.agents/skills/astro-developer/SKILL.md#L44-L45)示例使用 JS 路径或仅传匹配选项，[包配置](https://github.com/withastro/astro/blob/ab4ce0857a2926c9f703b86831f73c04d70fb752/packages/astro/package.json#L116-L125)使用 TS，[实现](https://github.com/withastro/astro/blob/ab4ce0857a2926c9f703b86831f73c04d70fb752/scripts/cmd/test.js#L43-L50)要求位置参数。由此设计旧参数与当前实现冲突的变体。
- Hugging Face 的[生成器](https://github.com/huggingface/huggingface_hub/blob/be0facfca4a5ef2237a728ae1a51cdfc7e623465/src/huggingface_hub/cli/skills.py#L168-L227)和[测试](https://github.com/huggingface/huggingface_hub/blob/be0facfca4a5ef2237a728ae1a51cdfc7e623465/tests/test_cli.py#L5736-L5819)展示了按注册树提取命令与别名的适用条件。[发布说明校验](https://github.com/huggingface/huggingface_hub/blob/be0facfca4a5ef2237a728ae1a51cdfc7e623465/utils/release_notes/validate_notes.py#L64-L95)用独立清单核对 ID。
- Anthropic [skill-creator](https://github.com/anthropics/skills/blob/c82f95bc9d46711013adb11f692bcd915f559ce0/skills/skill-creator/SKILL.md#L169-L234)对照同输入基线并检查输出。其[触发脚本](https://github.com/anthropics/skills/blob/c82f95bc9d46711013adb11f692bcd915f559ce0/skills/skill-creator/scripts/run_eval.py#L213-L235)有将异常计作未触发的分支。本地保留未知状态，防止误判负例。

## 验证和回滚

按[评测说明](../evals/README.md#skill-review-trials)复核原题和新变体。结构、工具、客户端加载、模型行为和独立验收分别取证。启动探针默认统计实际集合，旧的显式三项参数需改为省略，历史数据仍描述当时版本。

### 本地证据

2026-12-19，Windows，Python 3.13.1。使用上述基线与本次未提交工作树。所有安装、故障注入和试验均在各自的临时目录中进行。

- `python -B tools/agent.py check` 检出 4 对技能、13 个运行文件、0 个成员。审查并应用两项镜像计划后，`python -B tools/agent.py sync` 预览为 0。`python -B -m unittest discover -s tests -v` 发现并通过 59 项。新技能还通过了本地技能格式校验。
- 便携安装从 11 个文件、45,458 字节变为 13 个文件、57,146 字节。根入口从 6,612 增至 7,159 字节。两版重复安装预览均为 0。字节数不能用来推算模型用量。
- 用同一份新版 `stage.py` 分别选择两个框架。逐项比较打印的请求和剔除根入口、共享技能及参考、维护工具后的应用文件。37 个原题、24 个原变体和 13 个新变体共 74 对一致。原题与评分表字节未变。对提供归档命令的 7 个变体，各比较空结果、单项命中、两个渠道各自筛选双 ID 的结果和 1250 克的两种报价，共 42 对命令输出一致。
- 在 `review-proposal` 与 `review-approved` 的临时副本校准文件采证。前者保持原状被接受、加入额外笔记被拒绝。后者无改动被拒绝、仅更新通用比较源并按预览同步被接受。这里验证的是文件判定逻辑。
- 使用 `evals/discovery.py` 在根、成员和成员源码目录采样。Codex 0.179.0-alpha.5.1 与 Claude Code 2.1.353 各三处均观测到四个名称和预期指令范围，没有检测到技能正文标记。Claude 首次沙箱内等待超时，获准在沙箱外使用同一隔离配置与回环拒绝端点复核。未评测实际模型回答、自然触发率、成本变化或托管 CI，独立验收另行进行。

### 回滚步骤

回滚前检查后续消费者与本地编辑。按上述基线逐项撤回本次入口、参考、工具、测试、评测和说明的差异。确认没有后续改动后成对移除新增的 review-skills 源与镜像，移除本次新增且不再引用的评测文件和设计记录。用对应版本重新预览、审查并应用根入口镜像，再执行检查、回归和零差异预览。独立安装的快照单独处理。
