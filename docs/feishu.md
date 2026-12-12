# 在飞书群里发起 Web 冒烟测试

机器人在 Mac 或 Linux 上运行。飞书长连接接收群里的 @ 消息，本机调用 GitHub Actions 的 `agent-testers.yml`，在本机下载并解密结果，用机器人身份逐条回复原消息。运行期间需要保持电脑联网且不休眠。

| 在群里发送 | 效果 |
| --- | --- |
| @测试助手 自测 | 用内置的练习订单验证三次点击和回执 |
| @测试助手 帮我测试一下 https://demo.example.org/start | 检查本群已登记的公开页面 |
| @测试助手 查询 1 | 查看本人在本群的任务 #1 |
| @测试助手 取消 1 | 请求取消仍在执行的任务，等待 GitHub 确认 |
| @测试助手 重测 1 | 用同一入口发起新任务，再次校验权限并占用额度 |
| @测试助手 帮助 | 查看指令 |

用飞书的 @ 选择器选中一个机器人，发送普通文本消息。编号以机器人回复里的 `#1` 为准，GitHub 运行编号另列。仅支持 Web 冒烟检查，暂不接受安装包、登录凭据、自定义测试指令或任意工作流参数。

## 先离线预览

从项目根目录执行，需要 Python 3.9+ 和一份已解密的 Web smoke 结果。将下方运行编号换成自己的，输出目录必须尚不存在。

```bash
python3 -m scripts.feishu preview runs/123456 runs/preview-123456
python3 -m unittest discover -s tests -p 'test_feishu.py'
```

预览默认验证内置自测。真实网站的结果要加 `--site`。可加 `--check-cli` 用本机已配置的 `lark-cli` 对每条结果调用 `--dry-run`，不会上传附件或发消息。预览会保留本地明文文件，请妥善保管。

## 接入真实群

1. 准备启用了机器人的飞书自建应用，给应用开通接收群内 @ 消息、机器人发消息和上传图片与文件的权限，订阅长连接事件 `im.message.receive_v1`。发布后把机器人加入目标群。用同一应用配置 `lark-cli`，确认 `lark-cli auth status` 的 bot 和本人 user 身份可用。配对使用本人的 open_id，回复固定为 bot。避免多个服务争用同一个应用的事件。参考[飞书消息 API](https://open.feishu.cn/document/uAjLw4CM/ukTMukTMukTM/reference/im-v1)。
2. 在本机准备 `gh`、Bash、OpenSSL 和项目解密私钥。确认 `gh auth status` 的账号能触发、下载和取消目标仓库工作流。使用能从 `gh workflow run` 直接返回运行链接的版本。仓库的 `main` 必须支持 `web_personas=smoke`，本机私钥路径为 `~/.mobile-agent-testers/OWNER_REPO.pem`，对应仓库的 `results_public.pem`。
3. **仅当目标仓库的 GitHub Actions Secret `LLM_API_KEY` 属于 DeepSeek 官方时才启用此版本。** 服务固定请求 `openai+https://api.deepseek.com` 和 `deepseek-flash`。模型密钥留在 GitHub，飞书凭据和解密私钥留在本机。
4. 运行配对命令，将 `OWNER/REPO` 换成自己的仓库。看到监听就绪后，由本机登录的用户在目标群 @ 机器人，发送终端显示的一次性绑定指令。两分钟内有效。配对过程只监听，成功后退出，不会发消息或触发 CI。

```bash
python3 -m scripts.feishu pair --repo OWNER/REPO
```

核对自动生成的 `~/.mobile-agent-testers/feishu.json`。默认只允许绑定者在该群自测。需要测试网站时，把授权的完整 HTTPS 入口加入对应群的 `urls`，例如下面的配置。保留本机实际生成的 ID。不要提交配置文件。

```json
{
  "repo": "OWNER/REPO",
  "app_id": "cli_example",
  "bot_id": "ou_bot",
  "daily_limit": 3,
  "groups": {
    "oc_group": {
      "users": ["ou_owner"],
      "urls": ["https://demo.example.org/start"]
    }
  }
}
```

确认群成员可以查看测试结果后，启动前台服务。改配置后需重启。按 Ctrl+C 停止监听，已提交的 CI 会继续运行。

```bash
python3 -m scripts.feishu run
```

先在群里发送「@测试助手 自测」。收到任务号和 GitHub 运行编号后，等待两份文件、按编号发送的截图、以及中文结果摘要。报告正文保留模型生成的语言。缺陷 CSV 使用带 BOM 的 UTF-8 编码，零缺陷时仅含表头。若未收到任务号，检查是否为本人发送的普通群文本、是否正确 @ 了机器人、应用是否已经发布且订阅生效。

## 范围、费用与隐私

- 每次仅运行一名 Chromium Web 测试员，最多 3 次点击或滚动、5 次模型 HTTP 请求。默认同一仓库与机器人一次处理一个任务，最近 24 小时最多接收 3 个任务，失败和重测也计入。忙时直接提示稍后再试。模型按使用量计费。
- 只允许配置中完全匹配的入口，拒绝查询参数、片段、凭据、端口和 IP 地址。提交前检查本地 DNS。此检查仅约束入口，无法约束远端解析、后续跳转和子资源。只登记可信、允许自动交互的公开测试环境，避开真实订单、登录和个人数据。
- 公开仓库的工作流输入可能公开网址。网页内容和截图会交给 DeepSeek。文本仅有基础脱敏，**截图原样发到群里**。结果仅发送报告 TXT、缺陷 CSV、编号 PNG 和摘要，排除模型原始输出、调试日志和视频。
- 本机 `~/.mobile-agent-testers/feishu/` 下的 SQLite 保存消息编号、任务归属、网址、运行编号和发送进度。重启后继续跟踪已知的运行，回传失败会按进度重试。服务用临时目录解密，正常处理后清理。每个附件使用独立的幂等键。
- 未能确定提交结果时，先在仓库 Actions 页面检查，服务不会自动改取最近一次运行。取消需要 GitHub 确认。服务在任务超过 30 分钟后尝试取消。连续 3 次查询或回传出错后停止跟踪，需人工核对远端状态。工作流失败或证据不完整时，机器人不会报告测试通过。
