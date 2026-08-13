# =====================================================================
# AI智能伴侣 - Streamlit网页应用
# 功能: 与DeepSeek大模型聊天,可自定义伴侣名字和性格,
#       支持多会话管理(新建/历史列表),聊天记录自动保存为JSON文件
#
# 核心机制: Streamlit每次交互(点按钮/发消息)都会把整个脚本从头重跑一遍,
#           所以需要用 st.session_state 保存跨重跑的状态(聊天记录等)
# =====================================================================

# ==================== 导入模块 ====================
import streamlit as st              # Streamlit: 快速搭建网页应用的框架
import os                            # os: 操作文件系统、读取环境变量
from openai import OpenAI           # OpenAI客户端: DeepSeek接口兼容OpenAI格式,可直接复用
from datetime import datetime       # datetime: 获取当前时间,用于生成会话时间戳
import json                         # json: 将会话数据保存为JSON文件


# 生成当前时间的字符串,格式如: 2026-08-10_18_24_22 (用作会话的唯一标识/文件名)
# 注意: 文件名中不能包含冒号,所以时间部分用下划线分隔
def shijian():
    return datetime.now().strftime("%Y-%m-%d_%H_%M_%S")


# 把当前会话(名字/性格/时间戳/聊天记录)保存为一个JSON文件
def save_session():
    # 保存当前会话信息
    if st.session_state.timestamp:
        # 构建新的会话对象: 把当前会话的所有信息打包成一个字典
        session_data = {
            "name": st.session_state.name,          # 伴侣名字
            "nature": st.session_state.nature,      # 伴侣性格
            "timestamp": st.session_state.timestamp,  # 会话创建时间(唯一标识)
            "messages": st.session_state.messages   # 完整聊天记录
        }
        # 创建会话文件夹(如果还不存在的话)
        if not os.path.exists("sessions"):
            os.mkdir("sessions")

        # 以时间戳为文件名保存会话
        with open(f"sessions/{st.session_state.timestamp}.json", "w", encoding="utf-8") as f:
            # ensure_ascii=False: 中文直接保存为中文而不是转义字符; indent=2: 带缩进方便阅读
            json.dump(session_data, f, ensure_ascii=False, indent=2)

# 读取sessions文件夹,返回所有历史会话的时间戳列表(用于侧边栏展示)
def load_session():
    sessions_list = []

    if os.path.exists("sessions"):
        file_list = os.listdir("sessions")       # 列出文件夹下所有文件名
        for file_name in file_list:
            if file_name.endswith(".json"):      # 只取.json结尾的文件
                sessions_list.append(file_name[:-5])  # [:-5]去掉末尾的".json"5个字符
    return sessions_list

# 加载指定会话的信息
def load_sessions(session_name):
    try:
        if os.path.exists(f"sessions/{session_name}.json"):
            with open(f"sessions/{session_name}.json", "r", encoding="utf-8") as f:
                session_data = json.load(f)
                st.session_state.name = session_data["name"]
                st.session_state.nature = session_data["nature"]
                st.session_state.timestamp = session_data["timestamp"]
                st.session_state.messages = session_data["messages"]
    except Exception as e:
        st.error("会话加载失败! 请检查会话名称是否正确.")

#删除会话
def delete_session(session_name):
    try:
        if os.path.exists(f"sessions/{session_name}.json"):
            os.remove(f"sessions/{session_name}.json")
            if st.session_state.timestamp == session_name:
                st.session_state.messages = []
                st.session_state.timestamp = shijian()
    except Exception:
        st.error("会话删除失败! 请检查会话名称是否正确.")

# ==================== 初始化大模型客户端 ====================
client = OpenAI(
    # 从系统环境变量中读取API密钥(不要直接写在代码里,防止泄露)
    api_key=os.environ.get('DEEPSEEK_API_KEY'),
    # 指定请求地址为DeepSeek官方接口
    base_url="https://api.deepseek.com")

# 页面配置(必须在所有其他st.命令之前调用,否则会报错)
st.set_page_config(
    page_title="AI智能伴侣",    # 浏览器标签页标题
    page_icon="🤓",                        # 浏览器标签页图标
    layout="wide",                         # 宽屏布局
    initial_sidebar_state="expanded",      # 侧边栏默认展开
    menu_items={
    }
)

#大标题
st.title("AI智能伴侣")

# ==================== 初始化会话状态(session_state) ====================
# session_state是Streamlit的"记忆储物柜":脚本每次交互都会从头重跑,
# 只有存在session_state里的数据才能在多次重跑之间保留下来。
# 下面的写法是经典套路:只有"还没有"时才赋初始值,避免覆盖已有数据

#初始化聊天信息
if "messages" not in st.session_state:
    st.session_state.messages = []            # 聊天记录: [{"role":角色, "content":内容}, ...]

if "name" not in st.session_state:
    st.session_state.name = "小天天"          # 伴侣默认名字

if "nature" not in st.session_state:
    st.session_state.nature = "傲娇"          # 伴侣默认性格

if "timestamp" not in st.session_state:
    st.session_state.timestamp = shijian()    # 当前会话的时间戳(唯一标识)

st.text(f"会话名称:{st.session_state.timestamp}")  # 显示当前会话名称

# 把历史记录中的消息重新画到页面上(user靠右,assistant靠左)
# 正因为脚本每次都重跑,聊天记录才能"看起来"一直保留
for message in st.session_state.messages:
    st.chat_message(message["role"]).write(message["content"])


# ==================== 左侧侧边栏 ====================
# with块内的所有组件都会显示在网页左侧栏
with st.sidebar:

    #会话信息
    st.subheader("AI管理页面")

    #新建会话
    # st.button只有"本次重跑是因为点击了它"时才返回True,所以if内代码只在点击时执行
    if st.button("新建会话", width="stretch", icon="🖊"):
        #保存当前会话信息
        save_session()

        #构建一个新的会话
        if st.session_state.messages:    #如果聊天信息非空 则True,否则为False
            st.session_state.messages = []          # 清空聊天记录
            st.session_state.timestamp = shijian()  # 生成全新的时间戳
            save_session()                          # 保存新会话
            st.rerun()                              # 强制页面重新运行,立即刷新界面

    #加载会话信息
    st.text("会话信息")
    sessions_list = load_session()       # 获取所有历史会话的时间戳列表
    for session in sessions_list:
        # 把一行分成4:1宽度的两列: 左边放会话名按钮,右边放删除按钮
        col1,col2 = st.columns([4,1])
        #加载会话信息
        with col1:
            # key必须唯一,用"load_会话名"拼接生成,避免多个按钮冲突报错
            if st.button(session,width="stretch",icon= "📄",key=f"load_{session}",type="primary" if session == st.session_state.timestamp else "secondary"):

                load_sessions(session)  # 加载所点击的会话信息
                st.rerun()  # 强制页面重新运行,立即刷新界面

        with col2:
            if st.button("",width="stretch",icon="❌",key=f"delete_{session}"):
                delete_session(session)

    st.divider()

    st.subheader("伴侣信息")

    # 单行文本输入框, value表示框中默认显示的内容(当前保存的名字)
    name = st.text_input("名字",placeholder="请输入伴侣名字", value=st.session_state.name)
    # 如果用户修改了输入框内容,就同步更新到session_state
    if name != st.session_state.name:
        st.session_state.name = name

    # 多行文本输入框,用于填写性格设定
    nature = st.text_area("性格",placeholder="请输入伴侣性格", value=st.session_state.nature)
    if nature != st.session_state.nature:
        st.session_state.nature = nature




# ==================== 聊天主区域 ====================
# 系统提示词模板: 给AI的"人设说明书",%s是占位符,运行时用名字和性格填充
system_prompt = """
    你叫 %s，现在是用户的真实伴侣，请完全代入伴侣角色。
    规则：
    1. 每次只回1条消息
    2. 禁止任何场景或状态描述性文字
    3. 匹配用户的语言
    4. 回复简短，像微信聊天一样
    5. 有需要的话可以用❤️🌸等emoji表情
    6. 用符合伴侣性格的方式对话
    7. 回复的内容，要充分体现伴侣的性格特征

    伴侣性格：
    - %s

    你必须严格遵守上述规则来回复用户。
"""
#logo: 在侧边栏顶部显示应用logo(基于文件自身位置定位,兼容本地和云端部署)
logo_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resourse", "logo.png")
if os.path.exists(logo_path):
    st.logo(logo_path)

# 页面底部的聊天输入框
# 只有用户按回车发送后,本次重跑中prompt才有值;否则为None,整个if块跳过
prompt = st.chat_input("请输入你的问题:")
if prompt:
    # 把用户输入显示到聊天区(靠右的气泡)
    st.chat_message("user").write(prompt)
    print("<---------用户输入--------->:", prompt)
    #保存用户输入的信息: 追加到聊天记录列表
    st.session_state.messages.append({"role": "user", "content": prompt})

#机器人
    # 调用DeepSeek大模型生成回复
    # AI本身没有记忆,所以每次都要把"人设 + 全部历史对话"一起发过去
    response = client.chat.completions.create(
        model="deepseek-v4-pro",
        messages=[
            # system消息: 用%格式化把名字和性格填入人设模板
            {"role": "system", "content":system_prompt % (st.session_state.name, st.session_state.nature)},
            # *号是解包: 把历史消息列表里的字典全部"摊开"加入messages
            *st.session_state.messages
        ],
        stream=True,             # 流式输出: AI边生成边返回,实现打字机效果
        reasoning_effort="high", # 推理强度设为高
        extra_body={"thinking": {"type": "enabled"}}  # 开启深度思考模式
    )
    #非流式输出
    # print("<---------机器人输出--------->:", response.choices[0].message.content)
    # st.chat_message("assistant").write(response.choices[0].message.content)

    #流式输出
    # st.empty()是一个"可反复重写"的占位容器,每收到一段文字就擦掉重写一次
    response_message = st.empty()

    full_response = ""                    # 累积AI的完整回复
    for chunk in response:                # response变成一个个小碎片陆续到达
        # 思考过程走reasoning_content字段,正式回复才在content里,跳过空值
        if chunk.choices[0].delta.content is not None:
            content = chunk.choices[0].delta.content
            full_response += content       # 把这一小段拼到完整回复后面
            # 重写占位容器,实时展示当前为止的全部内容(打字机效果)
            response_message.chat_message("assistant").write(full_response)

    #保存机器人输出的信息
    st.session_state.messages.append({"role": "assistant", "content": full_response})
    #每轮对话结束后自动保存会话
    save_session()








