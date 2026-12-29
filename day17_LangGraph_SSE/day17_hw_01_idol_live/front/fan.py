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


CHAT_CSS = """
<style>
.chat-log { display: flex; flex-direction: column; gap: 0.55rem; padding: 0.2rem 0 0.7rem; }
.chat-row { display: flex; align-items: flex-end; gap: 0.5rem; }
.chat-row.me { justify-content: flex-end; }
.chat-row.idol { justify-content: flex-start; }
/* 전신 사진이라 얼굴만 보이게 확대해서 자릅니다. object-fit 은 넘치는 부분에만 먹혀 부족합니다 */
.chat-avatar { width: 34px; height: 34px; border-radius: 50%; flex: 0 0 34px;
               background-color: #fffaf5; background-repeat: no-repeat;
               background-size: 200% auto; background-position: 50% 3%;
               border: 1px solid #e3cdbb; }
.chat-bubble { max-width: 74%; padding: 0.6rem 0.85rem; border-radius: 18px;
               line-height: 1.55; font-size: 0.95rem; word-break: break-word; }
.chat-row.idol .chat-bubble { background: #fffaf5; color: #2a2140;
                              border: 1px solid #ecdfd4; border-bottom-left-radius: 6px; }
.chat-row.me .chat-bubble { background: #ef8f5c; color: #2a2140;
                            border-bottom-right-radius: 6px; }
.chat-bubble img.chat-photo { display: block; margin-top: 0.5rem; border-radius: 12px;
                              max-width: 240px !important; width: 100% !important; height: auto; }
.chat-status { color: #7a6e92; font-style: italic; }
.chat-typing i { display: inline-block; width: 5px; height: 5px; margin-right: 3px;
                 border-radius: 50%; background: #b3a6c6; animation: chat-bounce 1.1s infinite; }
.chat-typing i:nth-child(2) { animation-delay: 0.15s; }
.chat-typing i:nth-child(3) { animation-delay: 0.3s; }
@keyframes chat-bounce {
    0%, 60%, 100% { transform: translateY(0); opacity: 0.45; }
    30% { transform: translateY(-4px); opacity: 1; }
}
</style>
"""
TYPING_DOTS = "<span class='chat-typing'><i></i><i></i><i></i></span>"


def chat_bubble(role: str, body_html: str, avatar: str | None = None) -> str:
    """메신저처럼 보이게 한 줄을 만듭니다. 팬은 오른쪽, 아이돌은 왼쪽입니다."""
    if role == "user":
        return f"<div class='chat-row me'><div class='chat-bubble'>{body_html}</div></div>"
    face = (
        f"<div class='chat-avatar' style=\"background-image: url('{escape(avatar, quote=True)}')\"></div>"
        if avatar else ""
    )
    return f"<div class='chat-row idol'>{face}<div class='chat-bubble'>{body_html}</div></div>"


def message_body(content: str, photo: str | None = None) -> str:
    body = escape(content).replace("\n", "<br>")
    if photo:
        body += f"<img class='chat-photo' src='{escape(photo, quote=True)}' alt=''>"
    return body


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

hero_name = escape(profile["name"])
catchphrase = escape(profile.get("catchphrase", "오늘은 어떤 이야기 나눌까?"))
world = escape(profile.get("world", ""))
st.markdown(
    f"<section class='lake-hero'><h1>{hero_name}와 옥탑방에서</h1>"
    f"<p>{catchphrase}</p><p>{world}</p></section>",
    unsafe_allow_html=True,
)
image_urls = [image_url(path) for path in profile.get("image_urls", [])]

chat_tab, schedule_tab, memo_tab, profile_tab = st.tabs(["대화", "일정", "내 메모", "프로필"])

with chat_tab:
    if chat_error := st.session_state.pop("chat_error", None):
        st.error(chat_error)

    try:
        messages = api_request("GET", f"/idols/{profile['id']}/messages", token=token)
    except (ApiError, ApiConnectionError) as error:
        show_api_error(error)
        messages = []

    st.markdown(CHAT_CSS, unsafe_allow_html=True)
    avatar = next(iter(image_urls), None)

    if not messages:
        st.info(f"{profile['name']}에게 먼저 인사해 봐.")
    else:
        st.markdown(
            "<div class='chat-log'>"
            + "".join(
                chat_bubble(
                    "user" if message["role"] == "user" else "assistant",
                    message_body(message["content"], image_url(message.get("image_url"))),
                    avatar,
                )
                for message in messages
            )
            + "</div>",
            unsafe_allow_html=True,
        )

    pending_chat = st.session_state.get("pending_chat")

    if pending_chat and pending_chat["idol_id"] == profile["id"]:
        st.markdown(
            "<div class='chat-log'>"
            + chat_bubble("user", message_body(pending_chat["content"]))
            + "</div>",
            unsafe_allow_html=True,
        )
        notice_box = st.empty()
        reply_box = st.empty()

        def draw_reply(body_html: str) -> None:
            reply_box.markdown(
                "<div class='chat-log'>" + chat_bubble("assistant", body_html, avatar) + "</div>",
                unsafe_allow_html=True,
            )

        draw_reply(TYPING_DOTS)
        pieces: list[str] = []
        status_count = 0
        done = False
        try:
            for name, payload in api_stream(
                "POST",
                f"/idols/{profile['id']}/messages/stream",
                token=token,
                json={"content": pending_chat["content"]},
            ):
                if name == "status":
                    status_count += 1
                    # 안내를 여러 번 보내는 건 사진뿐이라, 두 번째부터 긴 대기를 알립니다
                    if status_count == 2:
                        notice_box.caption(
                            "사진은 1분쯤 걸려요. "
                            "기다리는 동안 다른 탭을 누르면 대화가 저장되지 않아요."
                        )
                    draw_reply(
                        f"<span class='chat-status'>🎸 {escape(payload['text'])}</span> "
                        + TYPING_DOTS
                    )
                elif name == "token":
                    pieces.append(payload["text"])
                    draw_reply(message_body("".join(pieces)) + " " + TYPING_DOTS)
                elif name == "done":
                    notice_box.empty()
                    draw_reply(
                        message_body("".join(pieces), image_url(payload.get("image_url")))
                    )
                    done = True
        except (ApiError, ApiConnectionError) as error:
            st.session_state["chat_error"] = str(error)
        else:
            if not done:
                st.session_state["chat_error"] = "답변이 끝까지 오지 않았어요. 다시 시도해 주세요."
        st.session_state.pop("pending_chat", None)
        st.rerun()

    # 입력창은 메신저처럼 대화 맨 아래에 둡니다
    if prompt := st.chat_input(
        f"{profile['name']}에게 말 걸기",
        key="fan_chat_input",
        disabled=bool(pending_chat),
    ):
        st.session_state["pending_chat"] = {"idol_id": profile["id"], "content": prompt}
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
