"""Tests for the canonical Gyro workbench launcher."""

import json
from pathlib import Path

import pytest

from run_workbench import CONFIG_PATH, build_parser, load_config


def test_default_config_is_found_from_repository_root():
    config = load_config()
    assert isinstance(config["simulation"], dict)
    assert config["simulation"]["duration"] > 0
    assert config["simulation"]["sample_rate"] > 0


def test_config_loader_rejects_missing_file(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        load_config(tmp_path / "missing.json")


def test_config_loader_rejects_missing_simulation_section(tmp_path: Path):
    invalid = tmp_path / "invalid.json"
    invalid.write_text(json.dumps({"gyro": {}}), encoding="utf-8")
    with pytest.raises(ValueError, match="Invalid Gyro configuration"):
        load_config(invalid)


def test_cli_defaults_to_localhost_and_workbench_port():
    args = build_parser().parse_args([])
    assert args.host == "127.0.0.1"
    assert args.port == 8000
    assert args.config == CONFIG_PATH


def test_repository_operator_package_keeps_stdlib_api():
    import operator

    assert operator.eq(1, 1)
    assert operator.itemgetter(0)(("gyro",)) == "gyro"
    assert hasattr(operator, "__path__")


def test_config_loader_rejects_invalid_simulation_parameters(tmp_path: Path):
    invalid = tmp_path / "invalid-parameters.json"
    invalid.write_text(
        json.dumps(
            {
                "simulation": {
                    "duration": 0,
                    "sample_rate": 1000,
                    "temperature": 25,
                    "rotation_profile": "sine",
                    "rotation_amplitude": 1,
                }
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="仿真时长"):
        load_config(invalid)


def test_default_config_exposes_working_noise_level():
    config = load_config()
    assert config["simulation"]["noise_level"] == 0.5


def test_current_flet_runner_uses_browser_view_without_legacy_renderer():
    from types import SimpleNamespace
    from run_workbench import run_flet_web_app

    calls = []
    fake_flet = SimpleNamespace(
        AppView=SimpleNamespace(WEB_BROWSER="browser"),
        run=lambda target, **kwargs: calls.append((target, kwargs)),
    )
    target = lambda _page: None
    run_flet_web_app(fake_flet, target, "127.0.0.1", 8000)

    assert calls == [(target, {
        "host": "127.0.0.1",
        "port": 8000,
        "view": "browser",
    })]


def test_legacy_flet_runner_uses_legacy_browser_view():
    from types import SimpleNamespace
    from run_workbench import run_flet_web_app

    calls = []
    fake_flet = SimpleNamespace(
        WEB_BROWSER="legacy-browser",
        app=lambda **kwargs: calls.append(kwargs),
    )
    target = lambda _page: None
    run_flet_web_app(fake_flet, target, "localhost", 8123)

    assert calls == [{
        "target": target,
        "host": "localhost",
        "port": 8123,
        "view": "legacy-browser",
    }]


def test_flet_028_runner_uses_app_view_with_legacy_app_entrypoint():
    from types import SimpleNamespace
    from run_workbench import run_flet_web_app

    calls = []
    fake_flet = SimpleNamespace(
        AppView=SimpleNamespace(WEB_BROWSER="flet-028-browser"),
        app=lambda **kwargs: calls.append(kwargs),
    )
    target = lambda _page: None
    run_flet_web_app(fake_flet, target, "127.0.0.1", 8000)

    assert calls == [{
        "target": target,
        "host": "127.0.0.1",
        "port": 8000,
        "view": "flet-028-browser",
    }]
