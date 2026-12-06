import streamlit as st
import os
import time
import requests
import urllib.parse
import json
from dotenv import load_dotenv
from openai import OpenAI
import streamlit_lottie as st_lottie

# --- 页面配置与样式 ---
st.set_page_config(page_title="贸易动作翻译器", page_icon="🌐", layout="wide")

st.markdown("""
<style>
    .stApp { background: #0b0e14; color: #e0e0e0; font-family: 'Inter', sans-serif; }
    #MainMenu, footer, header {visibility: hidden;}
    
    /* 修复输入框字体颜色 */
    textarea { color: #000000 !important; background-color: #ffffff !important; font-size: 16px !important; }
    
    .expert-card { background: rgba(0, 210, 255, 0.05); border: 1px solid #00d2ff; border-radius: 10px; padding: 20px; margin-bottom: 20px; text-align: center; }
    
    /* 新的蓝色三列卡片样式 */
    .blue-card {
        background: rgba(0, 210, 255, 0.05);
        border: 1px solid rgba(0, 210, 255, 0.3);
        border-radius: 8px;
        padding: 20px;
        color: #e0e0e0;
        font-size: 14px;
        line-height: 1.6;
        height: 100%;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
    }
    .blue-card h4 { color: #00d2ff; margin-top: 0; margin-bottom: 15px; border-bottom: 1px solid rgba(0,210,255,0.2); padding-bottom: 10px; }
    
    /* 底部的真实人物联系框 */
    .real-person-box {
        background: rgba(255, 255, 255, 0.03);
        border: 1px dashed #555;
        border-radius: 10px;
        padding: 25px;
        text-align: center;
        margin-top: 30px;
        margin-bottom: 20px;
    }
    .real-person-box .title { font-size: 18px; color: #fff; margin-bottom: 10px; font-weight: bold; }
    .real-person-box .subtitle { font-size: 14px; color: #a0aabf; margin-bottom: 20px; }
    .real-person-link {
        display: inline-block;
        background: #151a25;
        color: #00d2ff !important;
        border: 1px solid #00d2ff;
        padding: 12px 24px;
        border-radius: 6px;
        text-decoration: none !important;
        font-weight: bold;
        transition: 0.3s;
        font-size: 15px;
    }
    .real-person-link:hover {
        background: #00d2ff;
        color: #000 !important;
        box-shadow: 0 0 15px rgba(0, 210, 255, 0.5);
    }

    h1, h2, h3 { font-family: 'JetBrains Mono', monospace; color: #fff; }
    
    /* 按钮样式 */
    .stButton>button { background: linear-gradient(90deg, #00d2ff 0%, #3a7bd5 100%); color: white; border: none; border-radius: 6px; font-weight: bold; padding: 10px 24px; transition: 0.3s; width: 100%; }
    .stButton>button:hover { transform: scale(1.02); box-shadow: 0 0 15px rgba(0, 210, 255, 0.5); }

    /* 弹窗样式 */
    div[data-testid="stDialog"] > div {
        background-color: #0e1117 !important;
        border: 1px solid #2a3441 !important;
        border-radius: 12px !important;
    }
    [data-testid="stChatMessage"] {
        background-color: #151a25 !important;
        border: 1px solid #2a3441 !important;
        border-radius: 12px !important;
    }
</style>
""", unsafe_allow_html=True)

# --- 加载 Lottie 动画 (全球商业概念) ---
def load_lottieurl(url: str):
    try:
        r = requests.get(url)
        if r.status_code != 200: return None
        return r.json()
    except:
        return None

animations = [
    load_lottieurl("https://assets10.lottiefiles.com/packages/lf20_kyu7xb1v.json"),
    load_lottieurl("https://assets4.lottiefiles.com/packages/lf20_SkhtL8.json"),
    load_lottieurl("https://assets9.lottiefiles.com/packages/lf20_5njp3vgg.json")
]
fallback_emojis = ["🌍", "🤝", "📈"]

# --- 弹窗功能 (The Popup Chat) ---
@st.dialog("💬 AI 前辈私信窗口")
def contact_popup(author, market, content, client, anim_index):
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        anim = animations[anim_index % len(animations)]
        if anim:
            st_lottie.st_lottie(anim, height=100, key=f"popup_anim_{author}")
        else:
            st.markdown(f"<h1 style='text-align: center; font-size: 60px;'>{fallback_emojis[anim_index % 3]}</h1>", unsafe_allow_html=True)

    chat_key = f"popup_chat_{author}"
    if chat_key not in st.session_state:
        st.session_state[chat_key] = [
            {"role": "assistant", "content": f"Hi, 我是 @{author}。需要我帮你解答关于【{market}】市场的业务问题吗？"}
        ]

    for msg in st.session_state[chat_key]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    with st.form(key=f"chat_form_{author}", clear_on_submit=True):
        user_input = st.text_input("输入你的问题...", placeholder="例如：那第一次报价应该注意什么？", label_visibility="collapsed")
        submit = st.form_submit_button("发送")
        
        if submit and user_input:
            st.session_state[chat_key].append({"role": "user", "content": user_input})
            
            with st.spinner("前辈正在思考..."):
                avatar_prompt = f"你现在扮演外贸前辈 @{author}。你的真实经验是：'{content[:800]}'。请用第一人称热情回答：{user_input}"
                try:
                    chat_response = client.chat.completions.create(
                        model="zhida-fast-1p5",
                        messages=[{"role": "user", "content": avatar_prompt}]
                    )
                    response_text = chat_response.choices[0].message.content
                except Exception as e:
                    response_text = f"网络开小差了: {e}"
            
            st.session_state[chat_key].append({"role": "assistant", "content": response_text})
            st.rerun()

    st.divider()
    if st.button("🔄 开始新对话 (清空记录)"):
        st.session_state[chat_key] = [{"role": "assistant", "content": f"Hi, 我是 @{author}。有什么我可以帮你的吗？"}]
        st.rerun()


# --- 主界面 ---
st.markdown("<h1 style='text-align: center; color: #00d2ff;'>🌐 贸易动作翻译器</h1>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center; color: #666; font-family: monospace;'>系统已就绪。等待输入指令...</p>", unsafe_allow_html=True)
st.divider()

col1, col2, col3 = st.columns([1, 2, 1])
with col2:
    market = st.selectbox("目标市场", ["德国", "美国", "中东", "意大利", "印度", "东南亚"])
    action = st.text_area("你计划采取的贸易动作是什么？", "我想立刻给客户寄送免费样品。")
    
    if st.button("启动智能扫描", use_container_width=True):
        st.session_state["searched"] = True
        st.session_state.pop("selected_expert", None)
        st.session_state.pop("items", None) 
        for i in range(5):
            st.session_state.pop(f"ai_text_{i}", None)

# --- 核心逻辑 ---
if st.session_state.get("searched", False):
    load_dotenv()
    key = os.getenv("ZHIHU_ACCESS_SECRET") or "32c33511e3033380932e839d459e0533e032d184" 
    
    if "items" not in st.session_state:
        with st.spinner(f"正在知乎寻找经历过【{market}】市场的不同前辈..."):
            url = "https://developer.zhihu.com/api/v1/content/zhihu_search"
            headers = {"Authorization": f"Bearer {key}", "X-Request-Timestamp": str(int(time.time())), "Content-Type": "application/json"}
            params = {"Query": f"{market} 外贸 经验", "Count": 10} 
            response = requests.get(url, headers=headers, params=params)
            
            if response.status_code == 200:
                items = response.json().get('Data', {}).get('Items', [])
                unique_items = []
                seen_authors = set()
                for item in items:
                    author = item.get('AuthorSignature', '匿名用户')
                    if author not in seen_authors:
                        unique_items.append(item)
                        seen_authors.add(author)
                    if len(unique_items) >= 3:
                        break
                st.session_state["items"] = unique_items

    if "items" in st.session_state and st.session_state["items"]:
        items = st.session_state["items"]
        
        st.markdown("### 👥 选择你想咨询的前辈：")
        cols = st.columns(3)
        for i, item in enumerate(items):
            with cols[i]:
                anim = animations[i % len(animations)]
                if anim:
                    st_lottie.st_lottie(anim, height=100, key=f"anim_top_{i}")
                else:
                    st.markdown(f"<h1 style='text-align: center; font-size: 50px;'>{fallback_emojis[i % 3]}</h1>", unsafe_allow_html=True)
                
                st.markdown(f"<div style='text-align:center; font-weight:bold; margin-bottom:5px;'>@{item.get('AuthorSignature', '匿名用户')}</div>", unsafe_allow_html=True)
                
                if st.button(f"查看 {i+1} 号前辈", key=f"btn_select_{i}", use_container_width=True):
                    st.session_state["selected_expert"] = i
                    st.rerun()
        
        st.divider()

        if "selected_expert" in st.session_state:
            selected_index = st.session_state["selected_expert"]
            selected_post = items[selected_index]
            content = selected_post.get('ContentText', '无内容')
            author = selected_post.get('AuthorSignature', '匿名用户')
            title = selected_post.get('Title', '外贸经验分享')
            
            client = OpenAI(api_key=key, base_url="https://developer.zhihu.com/v1", default_headers={"X-Request-Timestamp": str(int(time.time()))})
            encoded_title = urllib.parse.quote(title)
            zhihu_link = f"https://www.zhihu.com/search?type=content&q={encoded_title}"

            st.markdown(f"""
            <div class="expert-card">
                <h2 style="color: #00d2ff; margin-bottom: 10px;">🤝 您好，我是 @{author}</h2>
                <p style="font-size: 16px; color: #e0e0e0;">
                    "我来帮您理解这门生意。如果您想了解更多信息，或者需要我的帮助，我很乐意与您交流。"
                </p>
            </div>
            """, unsafe_allow_html=True)
            
            if st.button(f"💬 联系前辈 @{author} (发送私信)"):
                contact_popup(author, market, content, client, selected_index)
                
            st.divider()

            ai_key = f"ai_text_{selected_index}"
            if ai_key not in st.session_state:
                with st.spinner(f"正在生成 @{author} 的专属战略建议..."):
                    prompt = f"""
                    用户想在【{market}】市场采取动作：'{action}'。
                    知乎前辈 @{author} 的经验是：{content[:800]}。
                    
                    请严格输出一个 JSON 格式（不要输出任何 markdown 代码块标记如 ```json，只要纯文本 JSON）：
                    {{
                        "analysis": "深度剖析：在这个市场，用户的这个动作会被如何误解？为什么会这样？",
                        "alternative": "平替动作：用户应该采用什么符合当地商业文化的替代方案？",
                        "script": "沟通话术：给出一段可以直接使用的话术建议。"
                    }}
                    """
                    try:
                        ai_response = client.chat.completions.create(model="zhida-fast-1p5", messages=[{"role": "user", "content": prompt}])
                        raw_text = ai_response.choices[0].message.content.strip()
                        if raw_text.startswith("```json"): raw_text = raw_text[7:-3]
                        elif raw_text.startswith("```"): raw_text = raw_text[3:-3]
                        data = json.loads(raw_text)
                        st.session_state[ai_key] = data
                    except Exception as e:
                        st.session_state[ai_key] = {
                            "analysis": f"解析失败，请重试。",
                            "alternative": f"错误信息: {e}",
                            "script": "暂无建议"
                        }

            ai_data = st.session_state[ai_key]
            
            st.markdown(f"### 🧠 @{author} 的建议")
            
            card1, card2, card3 = st.columns(3)
            with card1:
                st.markdown(f'<div class="blue-card"><h4>1. 深度剖析误解</h4>{ai_data.get("analysis", "")}</div>', unsafe_allow_html=True)
            with card2:
                st.markdown(f'<div class="blue-card"><h4>2. 平替动作</h4>{ai_data.get("alternative", "")}</div>', unsafe_allow_html=True)
            with card3:
                st.markdown(f'<div class="blue-card"><h4>3. 沟通话术</h4>{ai_data.get("script", "")}</div>', unsafe_allow_html=True)
            
            # 🚨 这里是你要求的矩形框，我已经加上了你想要的文字 🚨
            st.markdown(f"""
            <div class="real-person-box">
                <div class="title">🤝 想要认识这位真实的贸易前辈吗？</div>
                <div class="subtitle">另外，这里是他在知乎上的真实原帖：</div>
                <a href="{zhihu_link}" target="_blank" class="real-person-link">👉 点击这里查看原帖并直接联系他</a>
            </div>
            """, unsafe_allow_html=True)
            
        else:
            st.info("👆 请点击上方任意一位前辈的头像，查看他们的建议。")