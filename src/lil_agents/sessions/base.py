"""Abstract base class for AI CLI sessions."""
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable


class MessageRole(Enum):
    USER = "user"
    ASSISTANT = "assistant"
    ERROR = "error"
    TOOL_USE = "tool_use"
    TOOL_RESULT = "tool_result"


@dataclass
class AgentMessage:
    role: MessageRole
    content: str
    tool_name: str | None = None
    tool_params: dict[str, Any] | None = None


class AgentSession(ABC):
    def __init__(self) -> None:
        self.history: list[AgentMessage] = []
        self.is_running: bool = False
        self.is_busy: bool = False
        self.on_text: Callable[[str], None] | None = None
        self.on_error: Callable[[str], None] | None = None
        self.on_tool_use: Callable[[str, dict[str, Any]], None] | None = None
        self.on_tool_result: Callable[[str, bool], None] | None = None
        self.on_complete: Callable[[], None] | None = None

    @abstractmethod
    def start(self) -> None: ...

    @abstractmethod
    def send(self, message: str) -> None: ...

    @abstractmethod
    def terminate(self) -> None: ...

    def _emit_text(self, text: str) -> None:
        self.history.append(AgentMessage(role=MessageRole.ASSISTANT, content=text))
        if self.on_text:
            self.on_text(text)

    def _emit_error(self, text: str) -> None:
        self.history.append(AgentMessage(role=MessageRole.ERROR, content=text))
        if self.on_error:
            self.on_error(text)

    def _emit_tool_use(self, name: str, params: dict[str, Any]) -> None:
        self.history.append(
            AgentMessage(
                role=MessageRole.TOOL_USE, content=name, tool_name=name, tool_params=params
            )
        )
        if self.on_tool_use:
            self.on_tool_use(name, params)

    def _emit_tool_result(self, result: str, success: bool) -> None:
        self.history.append(AgentMessage(role=MessageRole.TOOL_RESULT, content=result))
        if self.on_tool_result:
            self.on_tool_result(result, success)

    def _emit_complete(self) -> None:
        self.is_busy = False
        if self.on_complete:
            self.on_complete()
