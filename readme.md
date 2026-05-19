# Polymarket Dispute 监控看板

一个实时监控 Polymarket 上正在 **Dispute（争议）** 的市场工具，带 **Telegram 实时提醒** 和美观 Web 看板。

![示例](https://via.placeholder.com/800x400?text=Polymarket+Dispute+Dashboard)

## ✨ 功能特点

- 实时监控所有活跃市场的 Dispute 状态
- **Telegram 实时提醒**（首次运行发送全部，后续只发新增）
- 自动分页 + 加速过滤（速度优化）
- 支持嵌套市场正确链接跳转
- 美观 Streamlit 看板（可搜索、排序）
- 使用 `.env` 安全存储 Token

## 📁 项目结构
polymarket-dispute-monitor/
├── dispute_dashboard.py     # 主程序
├── .env                     # bot Token 配置
├── seen_disputes.json       # 已提醒记录（自动生成）
└── README.md
🚀 安装与运行

### 1. 安装依赖

```bash
pip install streamlit requests pandas python-dotenv
2. 配置 .env 文件
在项目根目录创建 .env 文件，内容如下：
envTELEGRAM_TOKEN=你的机器人Token
TELEGRAM_CHAT_ID=你的聊天ID
如何获取 Token 和 Chat ID：

Token：在 @BotFather 创建机器人获得
Chat ID：私聊机器人或把机器人拉进群后，使用 https://api.telegram.org/bot<TOKEN>/getUpdates 查看

3. 运行程序
Bashstreamlit run dispute_dashboard.py
打开浏览器访问 http://localhost:8501 即可看到看板。

⚙️ 设置说明

自动刷新间隔：默认 5 分钟，可在侧边栏调整
最小成交量过滤：建议设为 2000+，可大幅提升速度
Telegram 提醒：可随时在侧边栏关闭/开启

📌 注意事项

当前使用 Gamma API keyset 分页，limit 最大为 100（官方限制）
Dispute 通常不多，主要出现在高关注、高成交量市场
seen_disputes.json 文件会记录已发送过的市场，避免重复提醒
第一次运行会把当前所有 Dispute 全部发送到 Telegram


📬 联系 / 关注
更多赚钱策略，欢迎关注：
@poly_make_money

Made with ❤️ for Polymarket 玩家
