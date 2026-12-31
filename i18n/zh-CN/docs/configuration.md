# 测试你自己的应用

[English](../../../docs/configuration.md) · 简体中文 · [日本語](../../ja/docs/configuration.md) · [Español](../../es/docs/configuration.md) · [Português](../../pt-BR/docs/configuration.md) · [Tiếng Việt](../../vi/docs/configuration.md) · [Türkçe](../../tr/docs/configuration.md) · [Deutsch](../../de/docs/configuration.md) · [हिन्दी](../../hi/docs/configuration.md) · [한국어](../../ko/docs/configuration.md) · [العربية](../../ar/docs/configuration.md) · [Русский](../../ru/docs/configuration.md) · [Bahasa Indonesia](../../id/docs/configuration.md) · [Italiano](../../it/docs/configuration.md) · [Svenska](../../sv/docs/configuration.md) · [Polski](../../pl/docs/configuration.md) · [Shqip](../../sq/docs/configuration.md) · [繁體中文](../../zh-TW/docs/configuration.md) · [मराठी](../../mr/docs/configuration.md) · [ไทย](../../th/docs/configuration.md)

```bash
gh workflow run agent-testers.yml -f source_repo=you/app -f app_id=com.you.app \
  -f android_personas=anna,malik -f ios_personas=clara,jonas
```

| 输入 | |
|---|---|
| `source_repo`, `ref` | 应用仓库和分支（留空 = 本仓库）。私有仓库：添加一个只读的 `SOURCE_REPO_TOKEN` secret |
| `app_dir`, `app_id` | 应用目录，Android 包名 / iOS bundle id（如果另一个平台用的是别的 id，会从它的构建产物中读取） |
| `android_personas`, `ios_personas` | [personas.json](../../../personas.json) 中的 id，每个角色一台手机；`all` 表示全部，`none` 表示跳过该平台。内置 20 个角色：14 种语言、从右到左、平板、从小号到最大辅助功能字号、增强对比度、减弱动态效果、色盲滤镜和不稳定的网络 |
| `brief` | 给智能体的说明：[AGENT_BRIEF.md](../../../AGENT_BRIEF.md) 用于探索，[briefs/improve.md](../../../briefs/improve.md) 用于改进报告，也可以用你自己写的来测某个功能 |
| `bug_report` | 要复现的缺陷，而不是自由探索：一个 issue（`owner/repo#123` 或它的链接），或者直接写步骤。每个智能体在自己的设备上照着做（[briefs/reproduce.md](../../../briefs/reproduce.md)） |
| `web_personas`, `web_url` | 网页角色的 id（`tom`、`amelie`、`lena`、`arjun`）、`all` 或 `none`（默认），以及要测试的网站地址。其他平台保持默认值，所以只测网页时请设置 `android_personas=none` 和 `ios_personas=none`。 |
| `model`、`llm_base_url` | 默认使用 Claude Sonnet，也可指定服务商简称和模型 ID，见[模型密钥](#模型密钥)。 |
| `framework` | `auto`（默认），或强制使用下表中的某个框架 |
| `android_build` + `apk_path`, `ios_build` + `ios_app_path` | 你自己的构建命令，或下载一个预构建的应用（路径相对于 `app_dir`） |
| `build_args` | 自动构建时追加的参数，两个平台都生效：Flutter 用 `--dart-define=API_URL=https://staging.example.com`，其他框架是 Gradle 和 xcodebuild 的参数。公开仓库里每次运行的输入都是公开的，密钥请放进 `BUILD_ARGS` secret。应用自己的构建代码也能读到这个 secret，所以请用短期或预发布环境的密钥，不要用长期密钥 |
| `block_hosts` | 测试期间屏蔽的统计分析域名 |
| `record_video` | 每台手机的录屏，与报告一起加密 |
| `replay_path` | 实验性，仅 Android：每个代理结束后，在同一台手机上不用模型重放它的操作路径（[docs/replay.md](../../../docs/replay.md)） |
| `replay_traces`, `replay_times` | 实验性，仅 Android：不运行代理。仓库某个文件夹中保存的轨迹会在每个角色的手机上各重放 `replay_times` 次（默认 20 次），不用模型（[docs/replay.md](../../../docs/replay.md#replay-kept-traces-many-times)） |
| `map` | 实验性，仅 Android：先走遍所有屏幕。`robot`：不用模型的机器人，免费。`robot+agent`：先由机器人走，再只让代理处理机器人过不去的表单。用一个角色即可（[docs/dashboard.md](../../../docs/dashboard.md)） |

**开箱即用**（自动检测）：

| 框架 | Android | iOS 模拟器 |
|---|---|---|
| Flutter | `flutter build apk --debug` | `flutter build ios --simulator` |
| React Native / Expo | Gradle release | Xcode, arm64 |
| 原生 Kotlin / Java、Swift / Objective-C | Gradle debug | Xcode, arm64 |
| Kotlin Multiplatform | Gradle debug | iOS 应用的 Xcode 工程 |
| Capacitor / Ionic | `cap sync` 后 Gradle debug | `cap sync` 后 Xcode |
| NativeScript（测试版） | `ns build android`（debug） | `ns build ios`（模拟器） |
| .NET MAUI（测试版） | `dotnet publish` | 针对 `iossimulator-arm64` 的 `dotnet build` |
| 其他任何框架 | `android_build` + `apk_path` | `ios_build` + `ios_app_path` |

智能体通过截图和无障碍树读取屏幕，所以任何 UI 工具包都适用。带标签的控件（Flutter `Semantics`、`contentDescription`、`accessibilityLabel`）能让它们点得更准。

## 模型密钥

首次使用时运行 `./setup.sh`（Windows 用 `.\setup.ps1`），按提示选择服务商。已有仓库可用 `gh secret set` 逐个添加密钥。只在隐藏输入提示里粘贴 Key，工作流参数和网址可能公开。

| 服务商 | `llm_base_url` | GitHub Actions Secret |
|---|---|---|
| OpenAI（ChatGPT） | `openai` 或 `chatgpt` | `OPENAI_API_KEY` |
| DeepSeek | `deepseek` | `DEEPSEEK_API_KEY` |
| Google Gemini | `gemini` | `GEMINI_API_KEY` |
| Kimi 国际站 | `kimi` | `KIMI_API_KEY` |
| Kimi 中国站 | `kimi-cn` | `KIMI_CN_API_KEY` |
| Agnes AI | `agnes` | `AGNES_API_KEY` |

例如，先用一个 Android 角色测试 Kimi 中国站。

```bash
gh secret set KIMI_CN_API_KEY
gh workflow run agent-testers.yml -f llm_base_url=kimi-cn -f android_personas=anna -f ios_personas=none
```

每次运行都要指定服务商，留空会使用 Claude。指定简称后，保留默认的 `model=sonnet` 会自动选择[该服务商的默认视觉模型](../../../docs/cheaper-models.md#chat-completions-providers)，也可以用 `-f model=模型ID` 覆盖。ChatGPT 选项使用 [OpenAI 平台 API Key](https://developers.openai.com/api/docs/quickstart)，需要单独开通 API 访问。GitLab 或本地运行时可设置同名密钥环境变量、`LLM_BASE_URL` 和 `MODEL`。

其他兼容接口使用 `LLM_API_KEY` 并指定模型名称。Chat Completions 的地址写作 `openai+https://gateway.example/v1`，程序会追加 `/chat/completions`。普通 HTTPS 地址沿用 Anthropic Messages 协议。

所选服务商会收到任务、角色、操作记录、界面文字和截图，请使用测试数据。Chat Completions 接口需要支持 `image_url` 内嵌 Base64 PNG 和 JSON 文本回复。执行器只开放预设手势和输入操作，普通任务最多 30 次操作，地图任务最多 60 次。费用以服务商账单为准。

## Web 快速验证

在 GitHub Actions 中选择 **Agent testers**，把 `web_personas` 填成 `smoke`，再选择已配置的 Chat Completions 服务商。其余参数保持默认即可。工作流自动跳过 Android 和 iOS 构建，只启动一个 Chromium。测试会调用真实模型并产生少量费用。

```bash
gh workflow run agent-testers.yml -f web_personas=smoke -f llm_base_url=deepseek
```

上面的命令读取 `DEEPSEEK_API_KEY`。如果已确认通用 Secret `LLM_API_KEY` 存放的是 DeepSeek 官方密钥，可显式指定官方地址和模型。

```bash
gh workflow run agent-testers.yml -f web_personas=smoke \
  -f llm_base_url=openai+https://api.deepseek.com -f model=deepseek-flash
```

- 留空 `web_url` 会打开内置练习页面。模型需要点击三次，再从截图中读取随机的五位回执码。程序会核对回执码、保存报告并加密上传。
- 填写 `web_url` 可检查自己的测试网站。模型最多点击或滚动三次，至少操作一次并提交报告。自定义网站不核对回执码，请选择允许自动操作的测试环境。
- 快速验证最多发出 5 次 API 请求，包括重试。任务超时为 15 分钟。正常测试仍使用原来的操作上限。
- 工作流在构建前离线检查所选凭据是否存在及格式是否可用。密钥有效性、模型权限和读图能力由实际请求验证。纯回放和纯机器人任务无需模型密钥。

在 Fork 中可显式指定报告所属仓库，将下方的仓库和运行编号替换成自己的值。

```bash
GH_REPO=OWNER/REPO bash scripts/collect.sh RUN_ID
```

解密结果保存在 `runs/RUN_ID/`，包括 `SUMMARY.md`、截图、`report.md` 和 `findings.json`。
