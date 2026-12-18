import streamlit as st

st.set_page_config(page_title="麻將計數 & 抽成機", page_icon="🀄", layout="centered")

# 初始化 Session State
def init_state():
    if "players" not in st.session_state:
        st.session_state.players = ["玩家 A", "玩家 B", "玩家 C", "玩家 D"]
    if "balances" not in st.session_state:
        st.session_state.balances = [0.0, 0.0, 0.0, 0.0]
    if "total_rake" not in st.session_state:
        st.session_state.total_rake = 0.0
    if "history" not in st.session_state:
        st.session_state.history = []

init_state()

st.title("🀄 麻將計數 & 抽成機")

# 1. 玩家名字設定
with st.expander("👤 玩家設定", expanded=True):
    cols = st.columns(4)
    for i in range(4):
        st.session_state.players[i] = cols[i].text_input(
            f"玩家 {i + 1}",
            value=st.session_state.players[i],
            key=f"player_name_{i}",
        )

players = st.session_state.players

# 2. 抽成規則設定
with st.expander("⚙️ 抽成方式設定", expanded=True):
    rake_type = st.radio(
        "勝局抽成方式",
        options=["fixed", "percent"],
        format_func=lambda x: "固定金額 ($)" if x == "fixed" else "百分比 (%)",
        horizontal=True,
    )

    c1, c2 = st.columns(2)
    if rake_type == "fixed":
        fixed_rake = c1.number_input("勝局固定抽成 ($)", min_value=0.0, value=10.0, step=1.0)
        percent_rake = 0.0
    else:
        percent_rake = c1.number_input("勝局抽成百分比 (%)", min_value=0.0, max_value=100.0, value=5.0, step=0.5)
        fixed_rake = 0.0

    draw_rake = c2.number_input("流局固定抽成 ($)", min_value=0.0, value=20.0, step=1.0)

# 3. 單局計分輸入
st.subheader("📝 本局結果輸入")
win_type = st.radio(
    "本局類型",
    options=["win", "zimo", "draw"],
    format_func=lambda x: {"win": "出沖", "zimo": "自摸", "draw": "流局"}[x],
    horizontal=True,
)

deltas = [0.0, 0.0, 0.0, 0.0]
round_rake = 0.0
record_text = ""
valid_input = True

if win_type == "win":
    c_win, c_lose = st.columns(2)
    winner_idx = c_win.selectbox("勝者（贏家抽成）", range(4), format_func=lambda i: players[i])
    loser_idx = c_lose.selectbox("敗者（出沖/支付全額）", range(4), index=1, format_func=lambda i: players[i])
    amount = st.number_input("輸贏金額 ($)", min_value=0.0, value=100.0, step=10.0)

    if st.button("記錄 / 計算本局", type="primary", use_container_width=True):
        if winner_idx == loser_idx:
            st.error("勝者與敗者不能是同一人！")
            valid_input = False
        elif amount <= 0:
            st.error("請輸入有效的金額！")
            valid_input = False
        else:
            round_rake = fixed_rake if rake_type == "fixed" else amount * (percent_rake / 100.0)
            round_rake = min(round_rake, amount)
            net_win = amount - round_rake

            deltas[loser_idx] -= amount
            deltas[winner_idx] += net_win
            record_text = (
                f"{players[winner_idx]} 糊 {players[loser_idx]} "
                f"（贏 ${amount:.1f}，抽成 ${round_rake:.1f}，實收 ${net_win:.1f}）"
            )

elif win_type == "zimo":
    winner_idx = st.selectbox("自摸勝者", range(4), format_func=lambda i: players[i])
    amount = st.number_input("每人支付金額 ($)", min_value=0.0, value=100.0, step=10.0)

    if st.button("記錄 / 計算本局", type="primary", use_container_width=True):
        if amount <= 0:
            st.error("請輸入有效的金額！")
            valid_input = False
        else:
            total_gross_win = amount * 3.0
            round_rake = (
                fixed_rake if rake_type == "fixed" else total_gross_win * (percent_rake / 100.0)
            )
            round_rake = min(round_rake, total_gross_win)
            net_win = total_gross_win - round_rake

            for i in range(4):
                if i == winner_idx:
                    deltas[i] += net_win
                else:
                    deltas[i] -= amount

            record_text = (
                f"{players[winner_idx]} 自摸 "
                f"（每人付 ${amount:.1f}，總贏 ${total_gross_win:.1f}，抽成 ${round_rake:.1f}，實收 ${net_win:.1f}）"
            )

else:  # draw
    if st.button("記錄 / 計算流局", type="primary", use_container_width=True):
        round_rake = draw_rake
        per_player_fee = round_rake / 4.0
        for i in range(4):
            deltas[i] -= per_player_fee
        record_text = f"流局（每人扣 ${per_player_fee:.1f}，共抽成 ${round_rake:.1f}）"

if valid_input and record_text:
    for i in range(4):
        st.session_state.balances[i] += deltas[i]
    st.session_state.total_rake += round_rake
    st.session_state.history.insert(0, {"text": record_text, "rake": round_rake, "deltas": deltas})
    st.rerun()

st.divider()

# 4. 總結算板
st.subheader("📊 目前總結算")
m_cols = st.columns(4)
for i in range(4):
    bal = st.session_state.balances[i]
    sign = "+" if bal >= 0 else "-"
    m_cols[i].metric(label=players[i], value=f"{sign}${abs(bal):.1f}")

st.info(f"🏛️ 場主總抽成公池：+${st.session_state.total_rake:.1f}")

# 5. 歷史紀錄與操作
st.subheader("📜 對局歷史紀錄")
btn_col1, btn_col2 = st.columns(2)

with btn_col1:
    if st.button("↩ 撤銷上一局", disabled=len(st.session_state.history) == 0, use_container_width=True):
        last = st.session_state.history.pop(0)
        for i in range(4):
            st.session_state.balances[i] -= last["deltas"][i]
        st.session_state.total_rake = max(0.0, st.session_state.total_rake - last["rake"])
        st.rerun()

with btn_col2:
    if st.button("🗑️ 重新開始 / 清空數據", use_container_width=True):
        st.session_state.balances = [0.0, 0.0, 0.0, 0.0]
        st.session_state.total_rake = 0.0
        st.session_state.history = []
        st.rerun()

if not st.session_state.history:
    st.caption("暫無紀錄")
else:
    for idx, item in enumerate(st.session_state.history, start=1):
        st.write(f"{idx}. {item['text']}")