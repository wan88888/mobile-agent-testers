"""Run with python3 -m scripts.feishu from the project root."""
import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import sqlite3
import sys
import time

from .clients import Clients, HOME, events, identity
from .policy import HELP, allowed, mention, validate
from .report import build_report
from .service import ERRORS, Service, warn

CONFIG = HOME / "feishu.json"


def pair(repo, config):
    if config.exists():
        raise RuntimeError("配置已存在，为避免覆盖，请手动编辑")
    app, owner = identity()
    if not owner:
        raise RuntimeError("配对需要当前飞书用户身份")
    code = "绑定 " + secrets.token_hex(4)
    print(f"请在目标群仅 @机器人，发送「{code}」，两分钟内有效。", flush=True)
    with closing(events(120)) as stream:
        for event in stream:
            item = mention(event)
            if not item or event["sender_id"] != owner or item[1] != code:
                continue
            cfg = validate(dict(repo=repo, app_id=app, bot_id=item[0], daily_limit=3,
                                groups={event["chat_id"]: dict(users=[owner], urls=[])}))
            config.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with config.open("x", encoding="utf-8") as file:
                json.dump(cfg, file, indent=2)
            print(f"已写入 {config}。仅限本人在该群自测。核对配置后再启动。")
            return
    raise RuntimeError("未收到配对消息，请检查群成员和订阅权限")


def load_config(config):
    cfg = validate(json.loads(config.read_text(encoding="utf-8")))
    if cfg["app_id"] != identity()[0]:
        raise RuntimeError("飞书应用与配置不匹配")
    return cfg


def probe(config):
    cfg = load_config(config)
    print("监听就绪后，请在已配对群里 @机器人 发送「帮助」。只预演回复，不提交测试。", flush=True)
    with closing(events(180)) as stream:
        for event in stream:
            item = mention(event)
            if not item or item[0] != cfg["bot_id"] or not allowed(cfg, event["chat_id"], event["sender_id"]):
                continue
            if item[1] != "帮助":
                print("已收到授权用户的 @ 消息。调试模式只处理「帮助」。", flush=True)
                continue
            Clients(cfg["repo"], dry_run=True).reply(event["message_id"], "help", text=HELP)
            print(f"已收到 {event['message_type']} 消息并完成帮助回复预演。未发送消息，未触发 CI。")
            return
    raise RuntimeError("未收到匹配的帮助指令，请检查账号、配对群、@ 对象和事件订阅")


def serve(config):
    import fcntl  # Mac/Linux. One process owns admission and the dispatch journal.
    cfg = load_config(config)
    api = Clients(cfg["repo"])
    if not api.key.is_file():
        raise RuntimeError("找不到该仓库的结果解密私钥")
    for prog in ("gh", "bash", "openssl", "python3"):
        if not shutil.which(prog):
            raise RuntimeError("缺少 " + prog)
    scope = hashlib.sha256(f"{cfg['repo']}:{cfg['app_id']}:{cfg['bot_id']}".encode()).hexdigest()[:20]
    state = HOME / "feishu" / scope
    state.mkdir(parents=True, mode=0o700, exist_ok=True)
    with (state / "lock").open("a") as lock, closing(sqlite3.connect(state / "jobs.db")) as db:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        service = Service(cfg, api, db)
        due = 0
        with closing(events()) as stream:
            for event in stream:
                if event:
                    service.receive(event)
                if time.monotonic() >= due:
                    service.tick()
                    due = time.monotonic() + 12


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description="飞书 Web 冒烟测试助手")
    parser.add_argument("--config", type=Path, default=CONFIG)
    sub = parser.add_subparsers(dest="action", required=True)
    preview = sub.add_parser("preview", help="离线生成回传文件")
    preview.add_argument("run", type=Path, help="已解密的 runs/<id>")
    preview.add_argument("output", type=Path, help="尚不存在的目录")
    preview.add_argument("--site", action="store_true", help="验证实际网站测试结果")
    preview.add_argument("--check-cli", action="store_true", help="仅用 lark-cli --dry-run 校验回复")
    sub.add_parser("pair", help="只读监听群配对消息").add_argument("--repo", required=True)
    sub.add_parser("probe", help="只读验证真实群消息和帮助回复预演")
    sub.add_parser("run", help="启动监听及真实回复")
    args = parser.parse_args()
    if args.action == "preview":
        args.output.mkdir(parents=True, exist_ok=False)
        file = build_report(args.run, args.output, 1, not args.site)
        print(file)
        if args.check_cli:
            api = Clients("", dry_run=True)
            api.reply("om_preview", "report-html", file=file)
            print("飞书 CLI 已校验 1 条 HTML 文件回复（dry-run，未发送）")
    elif args.action == "pair":
        pair(args.repo, args.config)
    elif args.action == "probe":
        probe(args.config)
    else:
        serve(args.config)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except RuntimeError as exc:
        sys.exit(str(exc))
    except ERRORS + (sqlite3.Error,) as exc:
        warn("运行", exc)
        sys.exit(1)
