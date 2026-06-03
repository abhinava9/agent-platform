import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from langchain_core.messages import AIMessage

@pytest.mark.asyncio
async def test_run_agent_returns_expected_shape():
    mock_response = AIMessage(content="Hello from mock LLM")

    with patch("app.runtime.agent_runner.build_llm") as mock_llm_factory, \
         patch("app.runtime.agent_runner.log_event", new_callable=AsyncMock):
        mock_llm = AsyncMock()
        mock_llm.bind_tools.return_value = mock_llm
        mock_llm.ainvoke = AsyncMock(return_value=mock_response)
        mock_llm_factory.return_value = mock_llm

        from app.runtime.agent_runner import run_agent
        result = await run_agent(
            agent_id="test-id", run_id="run-id",
            system_prompt="You are helpful.", user_input="Hello",
            provider="openai", model="gpt-4o-mini",
            tools=[], max_tokens=1000, max_iterations=3,
        )

    assert "output" in result
    assert "tokens_used" in result
    assert "cost_usd" in result
    assert isinstance(result["tokens_used"], int)