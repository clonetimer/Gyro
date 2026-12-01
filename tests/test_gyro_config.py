import copy

import pytest

from gyro_config import (
    FAULT_TYPES,
    MAX_SIMULATION_SAMPLES,
    ROTATION_PROFILES,
    validate_simulation_config,
)


@pytest.fixture
def valid_config():
    return {
        "simulation": {
            "duration": 1.0,
            "sample_rate": 1_000_000,
            "temperature": 25.0,
            "rotation_profile": "sine",
            "rotation_amplitude": 5.0,
            "noise_enabled": True,
            "disturbances_enabled": True,
            "noise_level": 0.5,
            "fault_type": "none",
            "fault_severity": 0.5,
            "fault_injection_time": 0.0,
        },
        "laser_gyro": {"cavity_length": 0.1},
    }


def test_valid_config_is_normalized_without_mutating_input(valid_config):
    original = copy.deepcopy(valid_config)
    result = validate_simulation_config(valid_config)
    assert result["simulation"]["sample_rate"] == 1_000_000.0
    assert result["laser_gyro"] == {"cavity_length": 0.1}
    assert valid_config == original


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("duration", 0, "大于 0"),
        ("sample_rate", -1, "大于 0"),
        ("temperature", -300, "绝对零度"),
        ("rotation_amplitude", -1, "不能为负数"),
        ("noise_level", 1.1, "0.1–1.0"),
        ("fault_severity", 0, "0.1–1.0"),
        ("fault_injection_time", 2, "仿真时长"),
        ("rotation_profile", "cosine", "不支持的旋转工况"),
        ("fault_type", "invented_fault", "不支持的故障类型"),
    ],
)
def test_invalid_values_are_rejected(valid_config, field, value, message):
    valid_config["simulation"][field] = value
    with pytest.raises(ValueError, match=message):
        validate_simulation_config(valid_config)


def test_sample_count_limit_is_enforced(valid_config):
    valid_config["simulation"]["duration"] = MAX_SIMULATION_SAMPLES
    valid_config["simulation"]["sample_rate"] = 2
    with pytest.raises(ValueError, match="采样点"):
        validate_simulation_config(valid_config)


def test_rotation_and_fault_enums_match_documented_model_support():
    assert ROTATION_PROFILES == {"sine", "step", "ramp", "random"}
    assert len(FAULT_TYPES) == 10  # none + 9 implemented fault modes


@pytest.mark.parametrize("field", ["rotation_profile", "fault_type"])
def test_enum_fields_must_be_strings(valid_config, field):
    valid_config["simulation"][field] = ["not", "a", "valid", "enum"]
    with pytest.raises(ValueError, match="不支持的"):
        validate_simulation_config(valid_config)


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("laser_wavelength", 0, "激光波长"),
        ("cavity_length", -0.1, "谐振腔长度"),
        ("cavity_area", 0, "谐振腔面积"),
        ("cavity_perimeter", float("inf"), "谐振腔周长"),
        ("cavity_finesse", -1, "谐振腔精细度"),
    ],
)
def test_laser_gyro_physical_parameters_must_be_positive_finite(
    valid_config, field, value, message
):
    valid_config["laser_gyro"] = {field: value}
    with pytest.raises(ValueError, match=message):
        validate_simulation_config(valid_config)
