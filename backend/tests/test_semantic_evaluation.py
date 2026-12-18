import httpx
import pytest

from app.config import Settings
from app.services import semantic_evaluation as semantic


def provider_settings():
    return Settings(
        _env_file=None, MONGODB_URL="mongodb://127.0.0.1", SECRET_KEY="unused", DEBUG=False,
        CLOUDFLARE_ACCOUNT_ID="a" * 32, CLOUDFLARE_API_TOKEN="synthetic-token",
    )


def mock_provider(monkeypatch, handler):
    client_class = httpx.AsyncClient

    def client(**options):
        return client_class(transport=httpx.MockTransport(handler), **options)

    monkeypatch.setattr(semantic.httpx, "AsyncClient", client)
    monkeypatch.setattr(semantic, "get_settings", provider_settings)


@pytest.mark.asyncio
async def test_embedding_pair_and_local_cosine(monkeypatch):
    import json

    first = [1.0, 0.0] + [0.0] * 382
    second = [3.0, 4.0] + [0.0] * 382

    def respond(request):
        assert request.url.path.endswith(semantic.MODEL)
        assert request.headers["authorization"] == "Bearer synthetic-token"
        assert json.loads(request.content) == {"text": ["Reference", "Answer"], "pooling": "mean"}
        return httpx.Response(200, json={"success": True, "result": {"data": [first, second]}})

    mock_provider(monkeypatch, respond)
    metadata = await semantic.evaluate_similarity("Reference", "Answer")
    assert metadata == {
        "provider": "Cloudflare Workers AI", "model": semantic.MODEL, "pooling": "mean",
        "similarity": pytest.approx(0.6),
    }


@pytest.mark.parametrize("response,expected", [
    (lambda: httpx.Response(429), 429),
    (lambda: httpx.Response(403, text="a provider message that must not be forwarded"), 503),
    (lambda: httpx.Response(200, text="not json"), 502),
    (lambda: httpx.Response(200, json={"success": True, "result": {"data": [[1], [1]]}}), 502),
    (lambda: httpx.Response(200, json={"success": True, "result": {"data": [[0] * 384] * 2}}), 502),
])
@pytest.mark.asyncio
async def test_provider_failures(monkeypatch, response, expected):
    mock_provider(monkeypatch, lambda _: response())
    with pytest.raises(semantic.SemanticEvaluationError) as error:
        await semantic.evaluate_similarity("Reference", "Answer")
    assert error.value.status == expected
    assert "provider message" not in str(error.value)


@pytest.mark.parametrize("exc,expected", [(httpx.ReadTimeout, 504), (httpx.ConnectError, 502)])
@pytest.mark.asyncio
async def test_transport_errors(monkeypatch, exc, expected):
    def fail(request):
        raise exc("private transport details", request=request)
    mock_provider(monkeypatch, fail)
    with pytest.raises(semantic.SemanticEvaluationError) as error:
        await semantic.evaluate_similarity("Reference", "Answer")
    assert error.value.status == expected
    assert "private" not in str(error.value)


@pytest.mark.asyncio
async def test_overlength_is_refused_before_request(monkeypatch):
    def unexpected(_):
        pytest.fail("Overlength text should not be sent")
    mock_provider(monkeypatch, unexpected)
    with pytest.raises(semantic.SemanticEvaluationError) as error:
        await semantic.evaluate_similarity("Reference", "é" * 193)
    assert error.value.status == 422


@pytest.mark.asyncio
async def test_missing_configuration_keeps_provider_optional(monkeypatch):
    monkeypatch.setattr(semantic, "get_settings", lambda: Settings(
        _env_file=None, MONGODB_URL="mongodb://127.0.0.1", SECRET_KEY="unused", DEBUG=False,
        CLOUDFLARE_ACCOUNT_ID=None, CLOUDFLARE_API_TOKEN=None,
    ))
    with pytest.raises(semantic.SemanticEvaluationError) as error:
        await semantic.evaluate_similarity("Reference", "Answer")
    assert error.value.status == 503


def test_nonfinite_and_boolean_vectors_rejected():
    for value in [float("nan"), float("inf"), True]:
        with pytest.raises(ValueError):
            semantic.unit_vector([value] * 384)
