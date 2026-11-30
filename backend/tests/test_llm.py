"""Tests for llm.py: provider selection and failure behaviour."""
import os

import llm


def test_provider_name_defaults_to_ollama(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OLLAMA_MODEL", raising=False)
    assert llm.provider_name() == "ollama:llama3.2:3b"


def test_provider_name_anthropic_when_key_set(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test")
    monkeypatch.setenv("ANTHROPIC_MODEL", "claude-test-model")
    assert llm.provider_name() == "anthropic:claude-test-model"


def test_ollama_unreachable_raises_provider_unavailable(monkeypatch):
    monkeypatch.setenv("OLLAMA_HOST", "http://localhost:59999")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    try:
        llm.generate("hi", "test")
    except llm.ProviderUnavailable as e:
        assert "ollama unreachable" in str(e)
    else:
        raise AssertionError("expected ProviderUnavailable")


def test_anthropic_without_model_raises(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test")
    monkeypatch.delenv("ANTHROPIC_MODEL", raising=False)
    try:
        llm.generate("hi", "test")
    except llm.ProviderUnavailable as e:
        assert "ANTHROPIC_MODEL" in str(e)
    else:
        raise AssertionError("expected ProviderUnavailable")
