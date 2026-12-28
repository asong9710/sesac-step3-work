from __future__ import annotations

from datetime import date, datetime, time
from zoneinfo import ZoneInfo

import streamlit as st
from api_client import ApiConnectionError, ApiError, api_request

token = st.session_state["access_token"]

st.title("호숫가 일정 관리")
st.write("팬들이 고라파덕과 만날 시간을 등록해 주세요.")

try:
    idols = api_request("GET", "/idols")
except (ApiError, ApiConnectionError) as error:
    st.error(str(error))
    st.stop()

if not idols:
    st.info("일정을 등록할 아이돌이 없습니다.")
    st.stop()

with st.form("manager_schedule_form"):
    selected_idol = st.selectbox(
        "아이돌",
        idols,
        format_func=lambda idol: idol["name"],
    )
    title = st.text_input("일정 이름", placeholder="새벽 라디오")
    kind = st.text_input("일정 종류", placeholder="라이브 방송")
    event_date = st.date_input("날짜", value=date.today())
    event_time = st.time_input("시작 시간", value=time(20, 0))
    submitted = st.form_submit_button("일정 등록", type="primary", use_container_width=True)

if submitted:
    if not title.strip() or not kind.strip():
        st.error("일정 이름과 종류를 입력해 주세요.")
    else:
        starts_at = datetime.combine(
            event_date,
            event_time,
            tzinfo=ZoneInfo("Asia/Seoul"),
        ).isoformat()
        try:
            created = api_request(
                "POST",
                "/manager/schedules",
                token=token,
                json={
                    "idol_id": selected_idol["id"],
                    "title": title.strip(),
                    "kind": kind.strip(),
                    "starts_at": starts_at,
                },
            )
            st.success(f"{created['title']} 일정을 등록했어요.")
            st.caption(created["starts_at"].replace("T", " "))
        except ApiError as error:
            if error.status_code == 401:
                st.error("로그인이 만료됐어요. 다시 로그인해 주세요.")
            elif error.status_code == 403:
                st.error("매니저 계정으로 로그인해야 일정을 등록할 수 있습니다.")
            elif error.status_code == 404:
                st.error("선택한 아이돌을 찾을 수 없습니다.")
            elif error.status_code == 409:
                st.error("같은 시간에 일정이 이미 등록되어 있습니다.")
            elif error.status_code == 422:
                st.error(f"날짜와 입력값을 확인해 주세요. {error}")
            else:
                st.error(f"일정을 등록하지 못했습니다. ({error.status_code}) {error}")
        except ApiConnectionError as error:
            st.error(str(error))
