# SPDX-FileCopyrightText: Copyright (C) 2026 unlucio and the Bespok3d contributors
# SPDX-License-Identifier: GPL-3.0-only
"""The Apprise URL decides who reads the notifications, so the user must type their own."""

import json
import pathlib
from typing import Any

MANIFEST_PATH = pathlib.Path(__file__).resolve().parent.parent / "manifest.json"
APPRISE_URL_KEY = "APPRISE_URL"
OLD_PUBLIC_TOPIC = "ntfy.sh/your-topic"
PREFILL_KEYS = ("default", "defaultFrom")


def read_manifest() -> dict[str, Any]:
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def apprise_url_field() -> dict[str, Any]:
    fields_by_key = {field["key"]: field for field in read_manifest()["config"]}
    assert APPRISE_URL_KEY in fields_by_key, "the Apprise URL setting is missing from config"
    return fields_by_key[APPRISE_URL_KEY]


def apprise_url_variable() -> dict[str, Any]:
    variables = read_manifest()["requires"]["variables"]
    variables_by_name = {variable["name"]: variable for variable in variables}
    assert APPRISE_URL_KEY in variables_by_name, "the Apprise URL setting is missing from requires"
    return variables_by_name[APPRISE_URL_KEY]


def test_nothing_fills_in_the_apprise_url_for_the_user() -> None:
    declarations = (apprise_url_field(), apprise_url_variable())
    assert [key for declaration in declarations for key in PREFILL_KEYS if key in declaration] == []


def test_the_old_public_topic_is_not_offered_anywhere() -> None:
    assert OLD_PUBLIC_TOPIC not in MANIFEST_PATH.read_text(encoding="utf-8")


def test_the_apprise_url_is_asked_for_at_install() -> None:
    assert apprise_url_field().get("required") is True, "the form must ask for it"
    assert apprise_url_variable().get("required") is True, "an install must refuse it missing"
