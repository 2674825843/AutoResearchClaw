"""Sign in and select a ChatGPT plan model for AutoResearchClaw."""
import argparse
from pathlib import Path
import sys
import webbrowser

import yaml

from .llm import chatgpt_auth as auth


def show(message):
    if message.startswith(auth.AUTHORIZE_URL + "?"):
        if webbrowser.open(message):
            print("Complete authorization in your browser.")
            return
    print(message)


def configure(model):
    # Start from the public template, never copy private provider credentials.
    data = yaml.safe_load(Path("config.researchclaw.example.yaml").read_text(encoding="utf8"))
    data["llm"] = dict(provider="chatgpt", primary_model=model, fallback_models=[],
                       base_url=auth.API_BASE, api_key_env="", api_key="", wire_api="responses")
    data["project"]["mode"] = "semi-auto"
    data["experiment"]["sandbox"]["python_path"] = sys.executable
    Path(data["knowledge_base"]["root"]).mkdir(parents=True, exist_ok=True)
    Path("config.chatgpt.yaml").write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf8")


def no_paste():
    raise EOFError


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["login", "status", "models", "logout", "setup", "test", "menu"])
    action = parser.parse_args().action
    if action == "menu":
        print("AutoResearchClaw · ChatGPT 套餐")
        print("1 登录和选择模型   2 测试一次   3 开始研究   4 继续研究   5 退出登录")
        choice = input("输入编号，回车关闭 > ").strip()
        if choice in ("3", "4"):
            from .cli import main as run
            if not auth.signed_in_as() or not Path("config.chatgpt.yaml").exists():
                raise ValueError("请先选择 1 登录并配置模型。")
            print("将消耗套餐额度，实验阶段会在本机执行生成的代码。")
            topic = input("研究题目（继续时输入原题）> ").strip()
            if topic:
                args = ["run", "--config", "config.chatgpt.yaml", "--mode", "gate-only",
                        "--topic", topic]
                sys.exit(run(args + (["--resume"] if choice == "4" else [])))
            return
        action = {"1": "setup", "2": "test", "5": "logout"}.get(choice)
        if not action:
            return
    if action == "logout":
        print(auth.sign_out() or "Already signed out")
    elif action == "status":
        print(auth.signed_in_as() or auth.LOGIN_HINT)
    elif action == "login":
        print("Signed in:", auth.sign_in(say=show))
    elif action == "test":
        from .config import RCConfig
        from .llm import create_llm_client
        config = RCConfig.load("config.chatgpt.yaml")
        if config.llm.provider != "chatgpt":
            raise ValueError("Expected ChatGPT provider")
        result = create_llm_client(config).chat([{"role": "user", "content": "Reply only OK"}])
        print(result.model, result.content, result.total_tokens, "tokens")
    else:
        if action == "setup" and not auth.signed_in_as():
            print("This uses your ChatGPT plan. Approve only in the OpenAI browser window.")
            auth.sign_in(say=show, read_line=no_paste, timeout=600)
        models = auth.list_models()
        if not models:
            raise ValueError("No eligible ChatGPT models found.")
        for i, (name, slug) in enumerate(models, 1):
            print(i, name, slug)
        if action == "setup":
            choice = int(input("Model number (writes config.chatgpt.yaml): "))
            if not 1 <= choice <= len(models):
                raise ValueError("Invalid selection")
            configure(models[choice - 1][1])
            print("Configured", models[choice - 1][1])


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, ValueError, OSError) as exc:
        sys.exit(str(exc))
