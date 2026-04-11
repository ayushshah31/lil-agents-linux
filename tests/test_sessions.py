"""Tests for session management and message models."""
from lil_agents.sessions.base import AgentMessage, MessageRole


def test_agent_message_user():
    msg = AgentMessage(role=MessageRole.USER, content="hello")
    assert msg.role == MessageRole.USER
    assert msg.content == "hello"
    assert msg.tool_name is None


def test_agent_message_tool_use():
    msg = AgentMessage(
        role=MessageRole.TOOL_USE, content="editing file",
        tool_name="file_edit", tool_params={"path": "/tmp/test.py"},
    )
    assert msg.role == MessageRole.TOOL_USE
    assert msg.tool_name == "file_edit"
    assert msg.tool_params["path"] == "/tmp/test.py"


def test_message_role_values():
    assert MessageRole.USER.value == "user"
    assert MessageRole.ASSISTANT.value == "assistant"
    assert MessageRole.ERROR.value == "error"
    assert MessageRole.TOOL_USE.value == "tool_use"
    assert MessageRole.TOOL_RESULT.value == "tool_result"
