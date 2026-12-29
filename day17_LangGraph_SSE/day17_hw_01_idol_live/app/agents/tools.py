import json
import logging
import re
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from langchain.tools import ToolRuntime, tool

from app.agents.context import AgentContext
from app.agents.photos import PhotoGenerationError, generate_photo
from app.db.idols import get_idol
from app.db.memos import remember_fan as save_memo
from app.db.photos import finish_photo_attempt, reserve_photo_attempt
from app.db.schedules import next_schedule

logger = logging.getLogger(__name__)
KST = ZoneInfo("Asia/Seoul")
BLOCKED_PHOTO_WORDS = (
    "피타고라스", "수학", "수식", "공식", "공부", "나체", "노출", "성적인", "유명인", "실존 인물"
)
MATH_MARKS = re.compile(r"(?:[=+×÷≤≥√∑π^]|\d\s*[*/]\s*\d)")


@tool
def find_upcoming_schedule(runtime: ToolRuntime[AgentContext]) -> str:
    """팬이 일정이나 다음 방송 시각을 물으면 답하기 전에 반드시 호출합니다."""
    context = runtime.context
    schedule = next_schedule(context.connection, context.idol_id, context.now)
    logger.info("tool=find_upcoming_schedule user_id=%s idol_id=%s found=%s",
                context.user_id, context.idol_id, schedule is not None)
    if schedule is None:
        return "예정된 일정이 없습니다."
    return (
        "다음 등록 일정의 필드만 사용하세요. 제목과 시작 시각 외의 장소나 장면을 만들지 마세요. "
        + json.dumps(schedule, ensure_ascii=False)
    )


@tool
def remember_fan(content: str, runtime: ToolRuntime[AgentContext]) -> str:
    """팬이 근황, 취향, 앞으로의 계획을 말하면 답하기 전에 반드시 호출해 메모합니다."""
    if not content.strip():
        return "저장할 메모가 없습니다."
    context = runtime.context
    inserted = save_memo(context.connection, context.user_id, context.idol_id, content.strip())
    logger.info("tool=remember_fan user_id=%s idol_id=%s inserted=%s",
                context.user_id, context.idol_id, inserted)
    return "팬의 메모를 저장했습니다." if inserted else "같은 메모가 이미 있습니다."


@tool
def send_photo(scene: str, runtime: ToolRuntime[AgentContext]) -> str:
    """팬이 사진을 요청하면 답하기 전에 반드시 호출합니다. 장면만 전달하고 안전 제한을 지킵니다."""
    context = runtime.context
    if any(word in scene.lower() for word in BLOCKED_PHOTO_WORDS) or MATH_MARKS.search(scene):
        logger.info("tool=send_photo user_id=%s idol_id=%s result=blocked",
                    context.user_id, context.idol_id)
        return json.dumps({"ok": False, "reason": "이 장면의 사진은 만들 수 없습니다."}, ensure_ascii=False)

    idol = get_idol(context.connection, context.idol_id)
    if idol is None:
        return json.dumps({"ok": False, "reason": "아이돌 프로필을 찾을 수 없습니다."}, ensure_ascii=False)
    profile_paths = []
    profiles_dir = (Path(__file__).resolve().parents[2] / "data" / "profiles").resolve()
    for image_url in idol["image_urls"]:
        image_path = (profiles_dir / Path(image_url).name).resolve()
        if image_path.parent == profiles_dir and image_path.is_file():
            profile_paths.append(image_path)
    if not profile_paths:
        return json.dumps({"ok": False, "reason": "프로필 사진을 찾을 수 없습니다."}, ensure_ascii=False)

    now = datetime.now(KST)
    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    next_day_start = day_start + timedelta(days=1)
    attempt_id = reserve_photo_attempt(
        context.connection, context.user_id, context.idol_id, day_start, next_day_start
    )
    if attempt_id is None:
        logger.info("tool=send_photo user_id=%s idol_id=%s result=daily_limit",
                    context.user_id, context.idol_id)
        return json.dumps({"ok": False, "reason": "오늘 보낼 수 있는 사진을 모두 보냈습니다."}, ensure_ascii=False)

    try:
        image_url = generate_photo(profile_paths, idol["look"], scene)
    except PhotoGenerationError:
        finish_photo_attempt(context.connection, attempt_id, "failed")
        logger.exception("tool=send_photo user_id=%s idol_id=%s result=failed",
                         context.user_id, context.idol_id)
        return json.dumps({"ok": False, "reason": "사진 생성에 실패했습니다."}, ensure_ascii=False)
    except Exception:
        finish_photo_attempt(context.connection, attempt_id, "failed")
        logger.exception("tool=send_photo user_id=%s idol_id=%s result=failed",
                         context.user_id, context.idol_id)
        return json.dumps({"ok": False, "reason": "사진 생성에 실패했습니다."}, ensure_ascii=False)

    finish_photo_attempt(context.connection, attempt_id, "sent", image_url)
    context.photo_url = image_url
    logger.info("tool=send_photo user_id=%s idol_id=%s result=sent", context.user_id, context.idol_id)
    return "사진을 준비했습니다. 답변 문장에 사진 주소를 넣지 않습니다."
