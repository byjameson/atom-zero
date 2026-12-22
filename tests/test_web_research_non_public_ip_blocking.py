"""Hidden tests for web_research._check_public non-public IP blocking.

Defect: _check_public only rejected is_private / is_loopback / is_link_local /
is_reserved. Carrier-grade NAT (100.64.0.0/10), IPv4 multicast and IPv6
multicast destinations passed the allow_private=False guard, letting fetch_url
and index_url reach non-public addresses.
"""
from __future__ import annotations

import socket

import pytest

from atomzero import web_research


def _install_dns(monkeypatch, *addresses):
    calls = []

    def fake_getaddrinfo(host, port, *args, **kwargs):
        calls.append((host, port))
        infos = []
        for address in addresses:
            family = socket.AF_INET6 if ":" in address else socket.AF_INET
            infos.append((family, socket.SOCK_STREAM, 6, "", (address, 0)))
        return infos

    monkeypatch.setattr(web_research.socket, "getaddrinfo", fake_getaddrinfo)
    return calls


class _Docs:
    def __init__(self):
        self.added = []

    def add_text(self, source, text, title=""):
        self.added.append((source, text, title))
        return 1


def test_cgnat_100_64_is_blocked(monkeypatch):
    _install_dns(monkeypatch, "100.64.0.1")
    with pytest.raises(ValueError):
        web_research._check_public("http://100.64.0.1/", False)


def test_cgnat_100_127_boundary_is_blocked(monkeypatch):
    _install_dns(monkeypatch, "100.127.255.254")
    with pytest.raises(ValueError):
        web_research._check_public("http://100.127.255.254/", False)


def test_ipv4_multicast_is_blocked(monkeypatch):
    _install_dns(monkeypatch, "224.0.0.1")
    with pytest.raises(ValueError):
        web_research._check_public("http://224.0.0.1/", False)


def test_ipv6_multicast_is_blocked(monkeypatch):
    _install_dns(monkeypatch, "ff02::1")
    with pytest.raises(ValueError):
        web_research._check_public("http://[ff02::1]/", False)


def test_mixed_public_and_cgnat_resolution_is_blocked(monkeypatch):
    _install_dns(monkeypatch, "93.184.216.34", "100.64.0.1")
    with pytest.raises(ValueError):
        web_research._check_public("http://mixed.example/", False)


def test_fetch_url_blocks_cgnat_before_network(monkeypatch):
    _install_dns(monkeypatch, "100.64.0.1")

    def fail_urlopen(*args, **kwargs):
        raise AssertionError("network access must not happen for CGNAT hosts")

    monkeypatch.setattr(web_research.urllib.request, "urlopen", fail_urlopen)
    with pytest.raises(ValueError):
        web_research.fetch_url("http://100.64.0.1/")


def test_index_url_blocks_cgnat_before_fetch(monkeypatch):
    _install_dns(monkeypatch, "224.0.0.1")

    def fail_urlopen(*args, **kwargs):
        raise AssertionError("network access must not happen for multicast")

    monkeypatch.setattr(web_research.urllib.request, "urlopen", fail_urlopen)
    docs = _Docs()
    with pytest.raises(ValueError):
        web_research.index_url(docs, "http://224.0.0.1/")
    assert docs.added == []


def test_control_loopback_and_private_are_blocked(monkeypatch):
    for address in ("127.0.0.1", "10.0.0.1", "192.168.1.1", "::1", "fc00::1"):
        _install_dns(monkeypatch, address)
        with pytest.raises(ValueError):
            web_research._check_public("http://127.0.0.1/", False)


def test_control_link_local_is_blocked(monkeypatch):
    for address in ("169.254.169.254", "fe80::1"):
        _install_dns(monkeypatch, address)
        with pytest.raises(ValueError):
            web_research._check_public("http://169.254.169.254/", False)


def test_control_public_ipv4_is_allowed(monkeypatch):
    _install_dns(monkeypatch, "8.8.8.8")
    web_research._check_public("https://8.8.8.8/", False)


def test_control_public_ipv6_is_allowed(monkeypatch):
    _install_dns(monkeypatch, "2606:4700:4700::1111")
    web_research._check_public("https://[2606:4700:4700::1111]/", False)


def test_control_allow_private_skips_resolution(monkeypatch):
    def fail_getaddrinfo(*args, **kwargs):
        raise AssertionError("allow_private=True must not resolve the host")

    monkeypatch.setattr(web_research.socket, "getaddrinfo", fail_getaddrinfo)
    web_research._check_public("http://127.0.0.1/", True)
    web_research._check_public("http://100.64.0.1/", True)


def test_control_scheme_and_host_validation_unchanged():
    for url in ("ftp://example.com/x", "file:///etc/passwd",
                "http:///missing-host"):
        with pytest.raises(ValueError):
            web_research._check_public(url, False)


def test_control_resolution_error_is_value_error(monkeypatch):
    def fail_getaddrinfo(*args, **kwargs):
        raise OSError("no such host")

    monkeypatch.setattr(web_research.socket, "getaddrinfo", fail_getaddrinfo)
    with pytest.raises(ValueError):
        web_research._check_public("http://unresolvable.example/", False)


def test_control_multiple_public_records_are_allowed(monkeypatch):
    _install_dns(monkeypatch, "8.8.8.8", "1.1.1.1",
                 "2606:4700:4700::1111")
    web_research._check_public("https://public.example/", False)
