from melara import components


def test_chat_request_supports_function_tools():
    request = components.ChatRequest(messages=[{"role": "user", "content": "fixture"}], tools=[{"type": "function", "function": {"name": "fixture", "parameters": {"type": "object"}}}])
    assert request.model_dump(mode="json", exclude_unset=True)["tools"][0]["type"] == "function"


def test_responses_request_supports_function_tools():
    request = components.ResponsesRequest(input="fixture", tools=[{"type": "function", "name": "fixture", "parameters": {"type": "object"}}])
    assert request.model_dump(mode="json", exclude_unset=True)["tools"][0]["type"] == "function"
