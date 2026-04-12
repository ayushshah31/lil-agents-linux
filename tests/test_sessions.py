"""Tests for session management and message models."""
from lil_agents.sessions.base import AgentMessage, MessageRole
from lil_agents.sessions.goose_session import GooseSession
from lil_agents.sessions.gemini_session import GeminiSession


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


def test_goose_session_init():
    session = GooseSession()
    assert session.is_running is False
    assert session.is_busy is False
    assert session.history == []


def test_goose_session_build_jsonrpc_request():
    session = GooseSession()
    req = session._build_request("session/prompt", {"message": "hello"})
    assert req["jsonrpc"] == "2.0"
    assert req["method"] == "session/prompt"
    assert req["params"] == {"message": "hello"}
    assert "id" in req


def test_goose_session_parse_text_event():
    session = GooseSession()
    collected = []
    session.on_text = lambda t: collected.append(t)
    # Goose run stream-json format
    session._handle_response({
        "type": "message",
        "message": {
            "role": "assistant",
            "content": [{"type": "text", "text": "Hello world"}],
        },
    })
    assert len(collected) == 1
    assert "Hello world" in collected[0]


def test_goose_session_parse_tool_event():
    session = GooseSession()
    tools = []
    session.on_tool_use = lambda name, params: tools.append((name, params))
    session._handle_response({
        "type": "message",
        "message": {
            "role": "assistant",
            "content": [{"type": "tool_use", "name": "shell", "input": {"command": "ls -la"}}],
        },
    })
    assert len(tools) == 1
    assert tools[0][0] == "shell"


def test_goose_session_skips_non_assistant():
    session = GooseSession()
    collected = []
    session.on_text = lambda t: collected.append(t)
    # Should skip user role messages
    session._handle_response({
        "type": "message",
        "message": {"role": "user", "content": [{"type": "text", "text": "ignored"}]},
    })
    assert len(collected) == 0


def test_gemini_session_init():
    session = GeminiSession()
    assert session.is_running is False
    assert session.is_busy is False


def test_gemini_parse_stream_message():
    session = GeminiSession()
    collected = []
    session.on_text = lambda t: collected.append(t)
    session._handle_stream_event({"type": "message", "content": "Hello from Gemini"})
    assert len(collected) == 1
    assert collected[0] == "Hello from Gemini"


def test_gemini_parse_stream_error():
    session = GeminiSession()
    errors = []
    session.on_error = lambda t: errors.append(t)
    session._handle_stream_event({"type": "error", "message": "Rate limited"})
    assert len(errors) == 1
    assert "Rate limited" in errors[0]


def test_gemini_parse_stream_result():
    session = GeminiSession()
    collected = []
    completed = []
    session.on_text = lambda t: collected.append(t)
    session.on_complete = lambda: completed.append(True)
    session._handle_stream_event({"type": "result", "response": "Final answer here"})
    assert len(collected) == 1
    assert len(completed) == 1
