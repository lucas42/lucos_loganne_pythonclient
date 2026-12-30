import importlib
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


@pytest.mark.parametrize("key", [None, ""])
def test_no_key_warns_once_and_still_sends(monkeypatch, capsys, key):
	module = load(monkeypatch, key)
	assert "Authorization" not in send(module).headers
	assert "Authorization" not in send(module).headers
	assert capsys.readouterr().out.count("KEY_LUCOS_LOGANNE") == 1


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
