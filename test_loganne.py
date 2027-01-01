import importlib
import socket
from unittest import mock

import pytest
import requests


def load(monkeypatch, key):
	monkeypatch.setenv("SYSTEM", "lucos_test")
	monkeypatch.setenv("LOGANNE_ENDPOINT", "http://127.0.0.1:1/events")
	if key is None:
		monkeypatch.delenv("KEY_LUCOS_LOGANNE", raising=False)
	else:
		monkeypatch.setenv("KEY_LUCOS_LOGANNE", key)
	import loganne
	return importlib.reload(loganne)


def send(module, status=202):
	"""Sends an event with the network stubbed out, returning the request which was prepared"""
	response = requests.Response()
	response.status_code = status
	with mock.patch.object(module.session, "send", return_value=response) as sent:
		module.updateLoganne("testEvent", "A test", "routine")
	return sent.call_args[0][0]


@pytest.mark.parametrize("key", ["secret-key", "secret-key\n"])
def test_key_is_sent(monkeypatch, capsys, key):
	module = load(monkeypatch, key)
	assert send(module).headers["Authorization"] == "Bearer secret-key"
	assert send(module).headers["Authorization"] == "Bearer secret-key"
	assert capsys.readouterr().out == ""


@pytest.mark.parametrize("key", [None, "", " \n"])
def test_no_key_exits(monkeypatch, key):
	with pytest.raises(SystemExit, match="KEY_LUCOS_LOGANNE environment variable not set"):
		load(monkeypatch, key)


@pytest.mark.parametrize("status", [401, 403])
def test_rejection_is_logged_without_the_key(monkeypatch, capsys, status):
	send(load(monkeypatch, "secret-key"), status)
	output = capsys.readouterr().out
	assert "rejected testEvent event with status {}".format(status) in output
	assert "secret-key" not in output


@pytest.mark.parametrize("key", ["secret-key", "secret\nkey"])
def test_failure_to_send_does_not_raise_or_log_the_key(monkeypatch, capsys, key):
	# Nothing listens on port 1
	load(monkeypatch, key).updateLoganne("testEvent", "A test", "routine")
	output = capsys.readouterr().out
	assert "testEvent" in output
	assert "secret" not in output


def test_unresponsive_loganne_times_out(monkeypatch, capsys):
	# Connections are accepted by the backlog, but nothing ever answers
	with socket.create_server(("127.0.0.1", 0)) as server:
		module = load(monkeypatch, "secret-key")
		assert module.TIMEOUT_SECONDS == 5
		module.TIMEOUT_SECONDS = 0.1
		module.LOGANNE_ENDPOINT = "http://127.0.0.1:{}/events".format(server.getsockname()[1])
		module.updateLoganne("testEvent", "A test", "routine")
	output = capsys.readouterr().out
	assert "testEvent event" in output
	assert "timed out" in output
	assert "secret-key" not in output
