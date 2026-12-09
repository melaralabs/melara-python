from melara import Melara


def test_responses_namespace_is_ga_and_beta_alias_remains_available():
    client = Melara(api_key="test-key")

    assert client.responses is not None
    assert client.beta.responses is not None
    assert type(client.responses) is type(client.beta.responses)
    assert not hasattr(client.beta, "analytics")
