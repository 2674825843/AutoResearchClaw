# 使用 ChatGPT 套餐运行 AutoResearchClaw

本分支支持 [Sign in with ChatGPT](https://developers.openai.com/siwc/token-sharing-open-source)。在仓库根目录运行以下命令。需要符合条件的账号和用户授权，模型和额度以 ChatGPT 提供的列表及限制为准。

```shell
python -m pip install -e ".[chatgpt]"
python -m researchclaw.chatgpt setup
python -m researchclaw.chatgpt test
python -m researchclaw run --config config.chatgpt.yaml --mode gate-only --topic "你的研究题目"
```

setup 在浏览器打开 OpenAI 授权页，回调到本机 127.0.0.1。选择模型后会用公开模板重建 config.chatgpt.yaml，默认启用人工审核及本地实验环境。请在运行生成代码前核对实验内容。本机环境没有容器隔离。test 会发起一次真实推理。模型请求会把课题和上下文发送到 OpenAI，消耗套餐额度。额度耗尽时不会切换到 API Key。

也可运行 python -m researchclaw.chatgpt menu 打开中文菜单。单独管理登录可将 menu 换成 login、status、models 或 logout。仅在本机浏览器登录，勿分享回调地址和凭据。若浏览器未自动打开，按终端提示操作。

凭据单独存放在用户目录 ~/.researchclaw/chatgpt-auth.json，Windows 使用当前用户 DPAPI 加密，其他平台限制为 0600。不要提交或共享此文件。退出登录时尝试撤销授权并清除本机令牌。其他提供商继续使用各自的配置文件。

认证模块和相关测试改编自 [TradingAgents](https://github.com/TauricResearch/TradingAgents/tree/c4544913a14ed3df5f1ed7b9e8483270ce20682a)，保留 Apache 2.0 授权，见 LICENSE-TradingAgents.txt。推理客户端固定使用 OpenAI Responses 流式接口，关闭响应存储，不转发自定义代理地址、采样参数和输出长度限制。
