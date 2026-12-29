from __future__ import annotations

import streamlit as st
from api_client import ApiConnectionError, ApiError, api_request

st.set_page_config(page_title="청돌이의 옥탑방", page_icon="🎸", layout="wide")

st.markdown(
    """
    <style>
    .stApp { background: #f4eef3; color: #2a2140; }
    [data-testid="stSidebar"] { background: #e6dfe9; }
    h1, h2, h3 { color: #30254a; letter-spacing: -0.035em; }
    .lake-hero {
        background: linear-gradient(115deg, #ffe7cd 0%, #f7b58a 48%, #7b8cc0 100%);
        border: 1px solid #e3cdbb;
        border-radius: 16px;
        padding: 0.7rem 1.1rem;
        margin: 0.2rem 0 0.9rem;
    }
    .lake-hero h1 { font-size: 1.35rem; margin: 0 0 0.25rem; padding: 0; }
    .lake-hero p { color: #4a3f63; margin-bottom: 0; font-size: 0.86rem; line-height: 1.5; }
    div[data-testid="stMetric"] { background: #fffaf5; border-radius: 16px; padding: 0.8rem; }
    div.stButton > button[kind="primary"] { background: #ef8f5c; color: #2a2140; border: 0; }
    div.stButton > button[kind="primary"]:hover { background: #dd7c47; color: #1f1832; }
    </style>
    """,
    unsafe_allow_html=True,
)


def show_auth_error(error: Exception) -> None:
    if isinstance(error, ApiError):
        if error.status_code == 401:
            st.error("아이디나 비밀번호를 확인해 주세요.")
        elif error.status_code == 409:
            st.error("이미 사용 중인 아이디입니다.")
        elif error.status_code == 422:
            st.error(f"입력값을 확인해 주세요. {error}")
        else:
            st.error(f"요청을 처리하지 못했습니다. ({error.status_code}) {error}")
    else:
        st.error(str(error))


def login_page() -> None:
    st.markdown(
        "<section class='lake-hero'><h1>옥탑방에 다시 왔네</h1>"
        "<p>청돌이가 기타를 들고 네 이야기를 기다리고 있어.</p></section>",
        unsafe_allow_html=True,
    )

    if notice := st.session_state.pop("auth_notice", None):
        st.info(notice)

    with st.form("login_form"):
        username = st.text_input("아이디", autocomplete="username")
        password = st.text_input("비밀번호", type="password", autocomplete="current-password")
        submitted = st.form_submit_button("로그인", type="primary", use_container_width=True)

    if submitted:
        try:
            result = api_request("POST", "/auth/login", json={"username": username, "password": password})
            me = api_request("GET", "/auth/me", token=result["access_token"])
            st.session_state["access_token"] = result["access_token"]
            st.session_state["nickname"] = me["nickname"]
            st.session_state["role"] = me["role"]
            st.rerun()
        except (ApiError, ApiConnectionError) as error:
            show_auth_error(error)

    with st.expander("팬 계정 만들기"):
        with st.form("signup_form"):
            new_username = st.text_input("아이디 (4자 이상)", key="signup_username")
            new_password = st.text_input("비밀번호 (4자 이상)", type="password", key="signup_password")
            nickname = st.text_input("닉네임 (4자 이상)", key="signup_nickname")
            signup_submitted = st.form_submit_button("가입하기", use_container_width=True)

        if signup_submitted:
            try:
                api_request(
                    "POST",
                    "/auth/signup",
                    json={"username": new_username, "password": new_password, "nickname": nickname},
                )
                st.success("가입했어요. 이제 로그인해 주세요.")
            except (ApiError, ApiConnectionError) as error:
                show_auth_error(error)


def logout_page() -> None:
    st.session_state.clear()
    st.rerun()


def main() -> None:
    token = st.session_state.get("access_token")
    me = None
    if token:
        try:
            me = api_request("GET", "/auth/me", token=token)
            st.session_state["nickname"] = me["nickname"]
            st.session_state["role"] = me["role"]
        except ApiError as error:
            if error.status_code == 401:
                st.session_state.clear()
                st.session_state["auth_notice"] = "로그인 정보가 만료됐어요. 다시 로그인해 주세요."
                st.rerun()
            st.error(f"회원 정보를 확인할 수 없습니다. {error}")
            st.stop()
        except ApiConnectionError as error:
            st.error(str(error))
            st.stop()

    if me is None:
        pages = [
            st.Page(login_page, title="로그인", icon=":material/login:", default=True),
        ]
        page = st.navigation(pages, position="hidden")
        page.run()
        return

    st.sidebar.markdown(f"**{me['nickname']}**님, 반가워요")
    fan_page = st.Page("fan.py", title="팬 페이지", icon="🎸", default=True)
    pages = {"옥탑방": [fan_page]}
    if me["role"] == "manager":
        pages["관리"] = [st.Page("manager.py", title="매니저 페이지", icon=":material/event:")]
    pages["계정"] = [st.Page(logout_page, title="로그아웃", icon=":material/logout:")]
    page = st.navigation(pages)
    page.run()


main()
