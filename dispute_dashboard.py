import streamlit as st
import requests
import pandas as pd
import json
import time
import os
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="Polymarket Dispute 看板", layout="wide")

# ================== 标题 + 推广 ==================
col_title, col_promo = st.columns([4, 1.2])
with col_title:
    st.title("🚨 Polymarket 正在 Dispute 的市场")

with col_promo:
    st.markdown(
        """
        <div style="text-align: right; margin-top: 20px;">
            <a href="https://x.com/poly_make_money" target="_blank" 
               style="text-decoration: none;">
                <span style="font-size: 28px; font-weight: bold; color: #1DA1F2;">
                    💰 更多赚钱策略
                </span><br>
                <span style="font-size: 24px; font-weight: bold; color: #1DA1F2;">
                    关注 @poly_make_money
                </span>
            </a>
        </div>
        """,
        unsafe_allow_html=True
    )

st.caption("使用 .env 存储 Token • 5分钟自动刷新 • Telegram 提醒")

# ================== 配置 ==================
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
    st.error("❌ 未在 .env 文件中找到 TELEGRAM_TOKEN 或 TELEGRAM_CHAT_ID")
    st.stop()

SEEN_FILE = "seen_disputes.json"

with st.sidebar:
    st.header("⚙️ 设置")
    refresh_interval = st.slider("自动刷新间隔 (秒)", 60, 600, 300)
    min_volume = st.number_input("最小 24h 成交量过滤 ($)", value=2000, step=5000)
    auto_refresh = st.checkbox("开启自动刷新", value=True)
    send_telegram = st.checkbox("开启 Telegram 提醒", value=True)

# ================== 其他辅助函数（load_seen, save_seen, send_telegram_message）保持不变 ==================
def load_seen():
    if os.path.exists(SEEN_FILE):
        try:
            with open(SEEN_FILE, "r", encoding="utf-8") as f:
                return set(json.load(f))
        except:
            return set()
    return set()

def save_seen(seen):
    with open(SEEN_FILE, "w", encoding="utf-8") as f:
        json.dump(list(seen), f, ensure_ascii=False)

seen_disputes = load_seen()

def send_telegram_message(market):
    try:
        msg = f"""🚨 **新 Dispute 检测！**

**标题**：{market['标题']}
**24h成交**：{market['24h成交量']}
**状态**：{market['状态']}
**结束日期**：{market['结束日期']}
**链接**：{market['链接']}

⏰ {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
"""
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        requests.post(url, json={"chat_id": TELEGRAM_CHAT_ID, "text": msg, "parse_mode": "Markdown"})
    except:
        pass

# ================== 增强版抓取函数（解决 500 错误）==================
@st.cache_data(ttl=refresh_interval)
def fetch_disputed_markets():
    url = "https://gamma-api.polymarket.com/markets/keyset"
    all_markets = []
    cursor = None
    total = 0
    new_disputes = 0
    retry_count = 0
    
    progress = st.progress(0, "正在拉取...")
    status = st.empty()
    
    for page in range(500):
        params = {
            "active": "true",
            "closed": "false",
            "limit": 100,
            "order": "volume_24hr",
            "ascending": "false",
            "end_date_gte": "2026-05-01"
        }
        if cursor:
            params["after_cursor"] = cursor

        try:
            r = requests.get(url, params=params, timeout=20)
            
            if r.status_code == 500:
                st.warning(f"⚠️ API 500 错误（第 {page+1} 页），跳过当前 cursor 并继续...")
                cursor = None  # 重置 cursor
                time.sleep(2)
                retry_count += 1
                if retry_count > 5:
                    break
                continue
            
            r.raise_for_status()
            data = r.json()
            
            markets = data.get("markets", []) if isinstance(data, dict) else data
            page_size = len(markets)
            total += page_size
            
            progress.progress(min(0.98, total / 45000), f"已拉取 {total:,} 条...")
            status.text(f"第 {page+1} 页 | 本页 {page_size} | 总 {total:,}")
            
            for m in markets:
                vol = float(m.get("volume24hr") or 0)
                if vol < min_volume:
                    continue
                
                statuses = m.get("umaResolutionStatuses") or []
                status_str = json.dumps(statuses).lower()
                
                if any(k in status_str for k in ["dispute", "disputed", "challenged"]):
                    market_slug = m.get("slug", "")
                    if not market_slug:
                        continue
                    
                    event_slug = None
                    events = m.get("events", [])
                    if events and len(events) > 0:
                        event_slug = events[0].get("slug")
                    if not event_slug:
                        event_slug = m.get("eventSlug") or m.get("parentEventSlug")
                    
                    link = f"https://polymarket.com/event/{event_slug}/{market_slug}" if event_slug and event_slug != market_slug else f"https://polymarket.com/event/{market_slug}"
                    
                    market_info = {
                        "标题": m.get("question") or "N/A",
                        "24h成交量": f"${int(vol):,}",
                        "状态": str(statuses),
                        "结束日期": m.get("endDate", ""),
                        "链接": link,
                        "slug": market_slug
                    }
                    
                    all_markets.append(market_info)
                    
                    if send_telegram and market_slug not in seen_disputes:
                        send_telegram_message(market_info)
                        seen_disputes.add(market_slug)
                        new_disputes += 1
                        save_seen(seen_disputes)
            
            cursor = data.get("next_cursor") if isinstance(data, dict) else None
            retry_count = 0  # 成功后重置重试计数
            
            if not cursor or page_size < 90:
                progress.progress(1.0, "✅ 完成")
                break
                
            time.sleep(0.1)
            
        except Exception as e:
            st.error(f"分页错误 (Page {page+1}): {e}")
            time.sleep(3)
            cursor = None  # 出错时重置 cursor
            continue
    
    st.sidebar.success(f"本次新发现 {new_disputes} 个 | 已记录 {len(seen_disputes)} 个")
    return pd.DataFrame(all_markets)

# ===================== 主界面 =====================
placeholder = st.empty()

def main_loop():
    with placeholder.container():
        df = fetch_disputed_markets()
        
        col1, col2 = st.columns([3, 1])
        with col1:
            if df.empty:
                st.info("🎉 当前没有 Dispute 市场")
            else:
                st.success(f"🔥 当前共有 **{len(df)}** 个 Dispute 市场")
        
        with col2:
            if st.button("🔄 手动刷新", type="primary"):
                st.cache_data.clear()
                st.rerun()
        
        search = st.text_input("🔍 搜索标题", "", key="search_input")
        filtered_df = df[df["标题"].str.contains(search, case=False, na=False)] if search and not df.empty else df
        
        if not filtered_df.empty:
            st.dataframe(
                filtered_df[["标题", "24h成交量", "状态", "结束日期", "链接"]],
                use_container_width=True,
                hide_index=True,
                height=700,
                column_config={"链接": st.column_config.LinkColumn("打开", display_text="🔗 查看")}
            )

main_loop()

if auto_refresh:
    time.sleep(refresh_interval)
    st.rerun()