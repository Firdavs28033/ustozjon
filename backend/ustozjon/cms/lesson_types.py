"""Extensible lesson type registry (FR-021, DATABASE §4 `lesson_type`). Data, not a frontend enum.

Each type declares whether it is implemented, whether Studio may create planned placeholders of it, and which
feature flag must be on before students can receive it. Only implemented functionality is enabled: a type that is
not implemented can never be submitted or published, and the student API never returns it (FR-047, FR-201).
"""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class LessonTypeDefinition:
    code: str
    implemented: bool
    placeholder_allowed: bool  # Studio may create a planned (never published) lesson of this type
    flag_key: str | None  # feature flag that must also be enabled for delivery
    phase: int  # roadmap phase that implements it


REGISTRY: dict[str, LessonTypeDefinition] = {
    d.code: d
    for d in [
        LessonTypeDefinition("TEXT", implemented=True, placeholder_allowed=False, flag_key=None, phase=2),
        # Recorded teacher videos are not available yet (Phase 7). A planned VIDEO lesson keeps the slot in the
        # topic but is never published or shown to students, so it cannot block learning.
        LessonTypeDefinition("VIDEO", implemented=False, placeholder_allowed=True, flag_key="video_lessons", phase=7),
        LessonTypeDefinition("AUDIO", implemented=False, placeholder_allowed=False, flag_key=None, phase=7),
        LessonTypeDefinition("DOCUMENT", implemented=False, placeholder_allowed=False, flag_key=None, phase=7),
        LessonTypeDefinition("INTERACTIVE", implemented=False, placeholder_allowed=False, flag_key=None, phase=5),
        LessonTypeDefinition("QUIZ", implemented=False, placeholder_allowed=False, flag_key=None, phase=4),
        LessonTypeDefinition("AI_SESSION", implemented=False, placeholder_allowed=False, flag_key="ai_tutor", phase=6),
        LessonTypeDefinition("LIVE", implemented=False, placeholder_allowed=False, flag_key="live_classes", phase=12),
    ]
}


def get(code: str) -> LessonTypeDefinition | None:
    return REGISTRY.get(code)


def is_deliverable(code: str, actor: Any = None) -> bool:
    """Implemented and its flag (if any) enabled. Used for publishing and for the student API."""
    from ustozjon.platform.services import is_enabled

    definition = REGISTRY.get(code)
    if definition is None or not definition.implemented:
        return False
    return definition.flag_key is None or is_enabled(definition.flag_key, actor)


def can_create(code: str) -> bool:
    definition = REGISTRY.get(code)
    return definition is not None and (definition.implemented or definition.placeholder_allowed)
