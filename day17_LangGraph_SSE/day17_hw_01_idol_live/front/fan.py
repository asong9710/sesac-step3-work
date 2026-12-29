from __future__ import annotations

from datetime import date
from html import escape

import streamlit as st
from api_client import ApiConnectionError, ApiError, api_request, api_stream, image_url

token = st.session_state["access_token"]


def show_api_error(error: Exception) -> None:
    if isinstance(error, ApiError):
        if error.status_code == 401:
            st.error("로그인이 만료됐어요. 다시 로그인해 주세요.")
        elif error.status_code == 404:
            st.error("아이돌이나 메모를 찾을 수 없습니다.")
        elif error.status_code == 422:
            st.error(f"입력값을 확인해 주세요. {error}")
        elif error.status_code == 503:
            st.error("아이돌의 답변을 준비하지 못했어요. 잠시 뒤 다시 시도해 주세요.")
        else:
            st.error(f"요청을 처리하지 못했습니다. ({error.status_code}) {error}")
    else:
        st.error(str(error))


def speaking_animation(first_image: str, second_image: str, name: str) -> str:
    safe_first = escape(first_image, quote=True)
    safe_second = escape(second_image, quote=True)
    safe_name = escape(name, quote=True)
    return f"""
    <style>
    .idol-speaking {{
        position: relative;
        width: 190px;
        height: 250px;
        overflow: hidden;
        border-radius: 20px;
        background: #fff9e7;
    }}
    .idol-speaking img {{
        position: absolute;
        inset: 0;
        width: 100%;
        height: 100%;
        object-fit: contain;
        animation-duration: 1.2s;
        animation-iteration-count: infinite;
        animation-timing-function: steps(1, end);
    }}
    .idol-speaking .first {{ animation-name: idol-first-frame; }}
    .idol-speaking .second {{ animation-name: idol-second-frame; }}
    @keyframes idol-first-frame {{
        0%, 49.99% {{ opacity: 1; }}
        50%, 100% {{ opacity: 0; }}
    }}
    @keyframes idol-second-frame {{
        0%, 49.99% {{ opacity: 0; }}
        50%, 100% {{ opacity: 1; }}
    }}
    @media (prefers-reduced-motion: reduce) {{
        .idol-speaking .first {{ animation: none; opacity: 1; }}
        .idol-speaking .second {{ animation: none; opacity: 0; }}
    }}
    </style>
    <div class="idol-speaking" role="img" aria-label="{safe_name}가 말하는 중">
        <img class="first" src="{safe_first}" alt="" />
        <img class="second" src="{safe_second}" alt="" />
    </div>
    """


try:
    idols = api_request("GET", "/idols")
except (ApiError, ApiConnectionError) as error:
    show_api_error(error)
    st.stop()

if not idols:
    st.info("아직 아이돌 프로필이 없습니다.")
    st.stop()

preferred_id = 4 if any(idol["id"] == 4 for idol in idols) else idols[0]["id"]
idol_ids = [idol["id"] for idol in idols]
current_id = st.session_state.get("selected_idol_id", preferred_id)
selected_index = idol_ids.index(current_id) if current_id in idol_ids else idol_ids.index(preferred_id)
selected_idol = st.selectbox(
    "만날 아이돌",
    idol_ids,
    index=selected_index,
    format_func=lambda idol_id: next(idol["name"] for idol in idols if idol["id"] == idol_id),
    key="selected_idol_id",
)
selected_idol = next(idol for idol in idols if idol["id"] == selected_idol)

try:
    profile = api_request("GET", f"/idols/{selected_idol['id']}")
except (ApiError, ApiConnectionError) as error:
    show_api_error(error)
    st.stop()

hero_col, image_col = st.columns([1.35, 1], vertical_alignment="center")
with hero_col:
    hero_name = escape(profile["name"])
    catchphrase = escape(profile.get("catchphrase", "오늘은 어떤 이야기 나눌까?"))
    world = escape(profile.get("world", ""))
    st.markdown(
        f"<section class='lake-hero'><h1>{hero_name}와 옥탑방에서</h1>"
        f"<p>{catchphrase}</p><p>{world}</p></section>",
        unsafe_allow_html=True,
    )
with image_col:
    image_urls = [image_url(path) for path in profile.get("image_urls", [])]
    if image_urls:
        if st.session_state.get("speaking_idol_id") == profile["id"] and len(image_urls) >= 2:
            st.markdown(
                speaking_animation(image_urls[0], image_urls[1], profile["name"]),
                unsafe_allow_html=True,
            )
        else:
            st.image(image_urls[0], caption=profile["name"], width=190)

chat_tab, schedule_tab, memo_tab, profile_tab = st.tabs(["대화", "일정", "내 메모", "프로필"])

with chat_tab:
    if chat_error := st.session_state.pop("chat_error", None):
        st.error(chat_error)

    try:
        messages = api_request("GET", f"/idols/{profile['id']}/messages", token=token)
    except (ApiError, ApiConnectionError) as error:
        show_api_error(error)
        messages = []

    if not messages:
        st.info(f"{profile['name']}에게 먼저 인사해 봐.")
    for message in messages:
        role = "assistant" if message["role"] == "assistant" else "user"
        with st.chat_message(role):
            st.markdown(message["content"])
            if message.get("image_url"):
                st.image(image_url(message["image_url"]), width=300)

    pending_chat = st.session_state.get("pending_chat")

    if prompt := st.chat_input(
        f"{profile['name']}에게 말 걸기",
        key="fan_chat_input",
        disabled=bool(pending_chat),
    ):
        st.session_state["pending_chat"] = {"idol_id": profile["id"], "content": prompt}
        st.session_state["speaking_idol_id"] = profile["id"]
        st.rerun()

    if pending_chat and pending_chat["idol_id"] == profile["id"]:
        with st.chat_message("user"):
            st.markdown(pending_chat["content"])
        with st.chat_message("assistant"):
            with st.spinner(f"{profile['name']}가 답하는 중…"):
                notice_box = st.empty()
                status_box = st.empty()
                progress = {"done": False, "status_count": 0}

                def idol_tokens():
                    """안내는 status_box 에 띄우고, 답의 글 조각만 넘깁니다."""
                    for name, payload in api_stream(
                        "POST",
                        f"/idols/{profile['id']}/messages/stream",
                        token=token,
                        json={"content": pending_chat["content"]},
                    ):
                        if name == "status":
                            progress["status_count"] += 1
                            # 안내를 여러 번 보내는 건 사진뿐이라, 두 번째부터 긴 대기를 알립니다
                            if progress["status_count"] == 2:
                                notice_box.caption(
                                    "사진은 1분쯤 걸려요. "
                                    "기다리는 동안 다른 탭을 누르면 대화가 저장되지 않아요."
                                )
                            status_box.markdown(f"🎸 _{payload['text']}_")
                        elif name == "token":
                            status_box.empty()
                            yield payload["text"]
                        elif name == "done":
                            notice_box.empty()
                            status_box.empty()
                            progress["done"] = True

                try:
                    st.write_stream(idol_tokens())
                except (ApiError, ApiConnectionError) as error:
                    st.session_state["chat_error"] = str(error)
                else:
                    if not progress["done"]:
                        st.session_state["chat_error"] = "답변이 끝까지 오지 않았어요. 다시 시도해 주세요."
            st.session_state.pop("pending_chat", None)
            st.session_state.pop("speaking_idol_id", None)
            st.rerun()

with schedule_tab:
    st.subheader("이번 달 옥탑방 일정")
    selected_month = st.date_input(
        "일정을 볼 달",
        value=date.today().replace(day=1),
        format="YYYY-MM-DD",
        key="schedule_month",
    )
    try:
        schedules = api_request(
            "GET",
            "/schedules",
            params={"idol_id": profile["id"], "month": selected_month.strftime("%Y-%m")},
        )
        if schedules:
            for schedule in schedules:
                st.markdown(f"**{schedule['title']}** · {schedule['kind']}")
                st.caption(schedule["starts_at"].replace("T", " "))
                st.divider()
        else:
            st.info("이 달에는 등록된 일정이 없어. 새로운 소식이 생기면 알려 줄게.")
    except (ApiError, ApiConnectionError) as error:
        show_api_error(error)

with memo_tab:
    st.subheader(f"{profile['name']}가 기억한 이야기")
    try:
        memos = api_request("GET", "/memos", token=token)
        if not memos:
            st.info("아직 적어 둔 메모가 없어. 대화하다 보면 중요한 이야기를 기억할게.")
        for memo in memos:
            with st.container(border=True):
                memo_idol = next(
                    (idol["name"] for idol in idols if idol["id"] == memo["idol_id"]),
                    "아이돌",
                )
                st.caption(f"{memo_idol}의 메모")
                st.write(memo["content"])
                if st.button("메모 지우기", key=f"delete_memo_{memo['id']}"):
                    try:
                        api_request("DELETE", f"/memos/{memo['id']}", token=token)
                        st.success("메모를 지웠어.")
                        st.rerun()
                    except (ApiError, ApiConnectionError) as error:
                        show_api_error(error)
    except (ApiError, ApiConnectionError) as error:
        show_api_error(error)

with profile_tab:
    st.subheader(profile["name"])
    st.write(profile.get("personality", ""))
    st.write(f"**말투** · {profile.get('speaking_style', '')}")
    st.write(f"**좋아하는 것** · {', '.join(profile.get('likes', []))}")
