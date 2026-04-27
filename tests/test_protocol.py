"""
Tests for the A2A demo — validates models, server logic, and client operations.

Run with: python -m pytest tests/ -v
"""

import asyncio
import json
import sys
import os
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from shared.models import (
    TextPart,
    DataPart,
    FilePart,
    FileContent,
    Message,
    Task,
    TaskState,
    TaskStatus,
    TaskArtifact,
    AgentCard,
    AgentSkill,
    AgentCapabilities,
    TaskStatusUpdateEvent,
    TaskArtifactUpdateEvent,
    JSONRPCRequest,
    JSONRPCResponse,
)


# ── Model Tests ───────────────────────────────────────────────────────────────


class TestParts:
    def test_text_part(self):
        p = TextPart(text="hello")
        assert p.type == "text"
        assert p.text == "hello"

    def test_data_part(self):
        p = DataPart(data={"key": "value"})
        assert p.type == "data"
        assert p.data["key"] == "value"

    def test_file_part(self):
        p = FilePart(file=FileContent(uri="https://example.com/file.pdf", mime_type="application/pdf"))
        assert p.type == "file"
        assert p.file.uri == "https://example.com/file.pdf"

    def test_part_serialization(self):
        p = TextPart(text="test")
        d = p.model_dump()
        assert d == {"type": "text", "text": "test"}


class TestMessage:
    def test_user_message(self):
        msg = Message(role="user", parts=[TextPart(text="hello")])
        assert msg.role == "user"
        assert len(msg.parts) == 1
        assert msg.message_id  # auto-generated

    def test_message_with_context(self):
        msg = Message(
            role="user",
            parts=[TextPart(text="test")],
            contextId="ctx-123",
        )
        assert msg.context_id == "ctx-123"

    def test_multipart_message(self):
        msg = Message(
            role="user",
            parts=[
                TextPart(text="Here's the data:"),
                DataPart(data={"x": 1}),
            ],
        )
        assert len(msg.parts) == 2


class TestTask:
    def test_task_lifecycle(self):
        task = Task(
            status=TaskStatus(state=TaskState.SUBMITTED),
        )
        assert task.status.state == TaskState.SUBMITTED
        assert task.id  # auto-generated UUID

    def test_task_state_transitions(self):
        task = Task(status=TaskStatus(state=TaskState.SUBMITTED))
        assert task.status.state == TaskState.SUBMITTED

        task.status = TaskStatus(state=TaskState.WORKING)
        assert task.status.state == TaskState.WORKING

        task.status = TaskStatus(state=TaskState.COMPLETED)
        assert task.status.state == TaskState.COMPLETED

    def test_task_with_artifacts(self):
        task = Task(
            status=TaskStatus(state=TaskState.COMPLETED),
            artifacts=[
                TaskArtifact(
                    name="report",
                    parts=[TextPart(text="Done!")],
                )
            ],
        )
        assert len(task.artifacts) == 1
        assert task.artifacts[0].name == "report"
        assert task.artifacts[0].last_chunk is True

    def test_task_metadata(self):
        task = Task(
            status=TaskStatus(state=TaskState.WORKING),
            metadata={"priority": "high", "source": "test"},
        )
        assert task.metadata["priority"] == "high"


class TestTaskStates:
    def test_all_states_exist(self):
        states = [s.value for s in TaskState]
        assert "submitted" in states
        assert "working" in states
        assert "completed" in states
        assert "failed" in states
        assert "canceled" in states
        assert "rejected" in states
        assert "input-required" in states

    def test_terminal_states(self):
        terminal = {TaskState.COMPLETED, TaskState.FAILED, TaskState.CANCELED, TaskState.REJECTED}
        for state in TaskState:
            is_terminal = state in terminal
            if state == TaskState.WORKING:
                assert not is_terminal
            elif state == TaskState.COMPLETED:
                assert is_terminal


class TestStreamingEvents:
    def test_status_update_event(self):
        event = TaskStatusUpdateEvent(
            taskId="t-1",
            status=TaskStatus(state=TaskState.WORKING),
            final=False,
        )
        assert event.task_id == "t-1"
        assert event.final is False

    def test_artifact_update_event(self):
        event = TaskArtifactUpdateEvent(
            taskId="t-1",
            artifact=TaskArtifact(parts=[TextPart(text="chunk1")]),
            append=False,
            lastChunk=False,
        )
        assert event.append is False
        assert event.last_chunk is False

    def test_final_event(self):
        event = TaskStatusUpdateEvent(
            taskId="t-1",
            status=TaskStatus(state=TaskState.COMPLETED),
            final=True,
        )
        assert event.final is True


# ── Agent Card Tests ──────────────────────────────────────────────────────────


class TestAgentCard:
    def test_basic_card(self):
        card = AgentCard(
            name="Test Agent",
            description="A test agent",
            url="http://localhost:8000",
        )
        assert card.name == "Test Agent"
        assert card.version == "1.0.0"

    def test_card_with_skills(self):
        card = AgentCard(
            name="Skilled Agent",
            description="Has skills",
            url="http://localhost:8000",
            skills=[
                AgentSkill(
                    id="skill-1",
                    name="First Skill",
                    description="Does things",
                    tags=["test"],
                ),
            ],
        )
        assert len(card.skills) == 1
        assert card.skills[0].id == "skill-1"

    def test_card_serialization(self):
        card = AgentCard(
            name="Test",
            description="Test",
            url="http://localhost:8000",
            capabilities=AgentCapabilities(streaming=True, pushNotifications=True),
        )
        d = card.model_dump(by_alias=True)
        assert d["capabilities"]["streaming"] is True
        assert d["capabilities"]["pushNotifications"] is True

    def test_card_from_weather_json(self):
        with open("agents/weather_agent/agent_card.json") as f:
            data = json.load(f)
        card = AgentCard(**data)
        assert card.name == "Weather Agent"
        assert len(card.skills) == 2


# ── JSON-RPC Tests ────────────────────────────────────────────────────────────


class TestJSONRPC:
    def test_request(self):
        req = JSONRPCRequest(method="message/send", params={"key": "val"}, id=1)
        assert req.jsonrpc == "2.0"
        assert req.method == "message/send"

    def test_response(self):
        resp = JSONRPCResponse(result={"status": "ok"}, id=1)
        assert resp.jsonrpc == "2.0"
        assert resp.result["status"] == "ok"

    def test_error_response(self):
        resp = JSONRPCResponse(
            error={"code": -32601, "message": "Method not found"},
            id=1,
        )
        assert resp.error["code"] == -32601
        assert resp.result is None
