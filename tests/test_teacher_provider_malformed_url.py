"""Hidden tests for TeacherProvider malformed URL validation.

Defect: TeacherProvider.__init__ accepted malformed URLs (bad/out-of-range
ports, port 0, host with spaces) and leaked raw ValueError for an unclosed
IPv6 bracket instead of raising TeacherProviderError for an invalid URL.
"""
from __future__ import annotations

import pytest

from atomzero.teacher_provider import TeacherProvider, TeacherProviderError


def test_unclosed_ipv6_url_raises_provider_error():
    with pytest.raises(TeacherProviderError):
        TeacherProvider("http://[::1", "m")


def test_ipv6_url_with_bad_port_raises_provider_error():
    with pytest.raises(TeacherProviderError):
        TeacherProvider("http://[::1]:bad", "m")


def test_non_numeric_port_raises_provider_error():
    with pytest.raises(TeacherProviderError):
        TeacherProvider("http://example.com:abc/v1", "m")


def test_out_of_range_port_raises_provider_error():
    with pytest.raises(TeacherProviderError):
        TeacherProvider("http://example.com:70000/v1", "m")


def test_port_zero_raises_provider_error():
    with pytest.raises(TeacherProviderError):
        TeacherProvider("http://example.com:0/v1", "m")


def test_host_with_space_raises_provider_error():
    with pytest.raises(TeacherProviderError):
        TeacherProvider("http://exa mple.com/v1", "m")


def test_credentials_with_bad_port_raises_provider_error():
    with pytest.raises(TeacherProviderError):
        TeacherProvider("http://user:secret@example.com:99999/v1", "m")


def test_max_port_overflow_raises_provider_error():
    with pytest.raises(TeacherProviderError):
        TeacherProvider("http://example.com:65536/v1", "m")


def test_control_localhost_url_is_accepted():
    provider = TeacherProvider("http://127.0.0.1:8000/v1", "m")
    assert provider.host == "127.0.0.1:8000"
    assert provider.endpoint == (
        "http://127.0.0.1:8000/v1/chat/completions")


def test_control_https_url_is_accepted():
    provider = TeacherProvider("https://example.com/v1", "m")
    assert provider.host == "example.com"
    assert provider.endpoint == (
        "https://example.com/v1/chat/completions")


def test_control_credentials_are_not_exposed_in_host():
    provider = TeacherProvider(
        "http://user:secret@example.com:8080/v1", "m")
    assert provider.host == "example.com:8080"


def test_control_full_endpoint_is_not_duplicated():
    provider = TeacherProvider(
        "https://example.com/v1/chat/completions", "m")
    assert provider.endpoint == (
        "https://example.com/v1/chat/completions")


def test_control_missing_base_url_or_model_is_rejected():
    with pytest.raises(TeacherProviderError):
        TeacherProvider("", "m")
    with pytest.raises(TeacherProviderError):
        TeacherProvider("http://example.com", "")


def test_control_unsupported_scheme_is_rejected():
    with pytest.raises(TeacherProviderError):
        TeacherProvider("ftp://example.com/v1", "m")


def test_control_timeout_validation_is_unchanged():
    with pytest.raises(TeacherProviderError):
        TeacherProvider("http://example.com/v1", "m", timeout="bad")
    provider = TeacherProvider("http://example.com/v1", "m", timeout=0)
    assert provider.timeout == 1
