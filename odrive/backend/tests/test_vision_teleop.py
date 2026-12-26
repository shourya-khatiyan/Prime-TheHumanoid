"""Unit and integration tests for batched dual-axis camera teleop safety."""

from __future__ import annotations

import math
import time
from pathlib import Path

import pytest

from app.device import DeviceWorker
from app.profile import Profile
from app.safety import IDLE, Safety
from app.storage import AuditLog


@pytest.fixture()
def isolated_safety(tmp_path: Path):
    audit = AuditLog(tmp_path / "audit.db")
    profile = Profile({
        "name": "Test Dual Arm",
        "axis": 0,
        "motor": {"kv": 90, "pole_pairs": 20, "phase_resistance_ohm": 0.093, "resistance_tolerance": 0.6,
                  "current_continuous_a": 12, "current_peak_a": 30, "calibration_current_a": 5, "resistance_calib_max_voltage_v": 4},
        "encoder": {"mode": "SPI_ABS_AMS", "cpr": 16384, "cs_gpio": 3, "use_index": False},
        "gear": {"ratio": 30, "stages": [6, 5], "efficiency": 0.87},
        "limits": {"vel_max_turns_s": 50, "pos_min_turns": -10, "pos_max_turns": 10, "bring_up_current_a": 12},
        "power": {"bus_min_v": 18, "bus_max_v": 52, "overvoltage_trip_v": 56, "undervoltage_trip_v": 16,
                  "brake_resistance_ohm": 2, "max_regen_current_a": 0, "dc_max_negative_current_a": -0.01},
        "thermal": {"fet_warn_c": 70, "fet_abort_c": 85, "motor_warn_c": 80, "motor_abort_c": 100},
        "watchdog": {"timeout_s": 0.5},
    })
    worker = DeviceWorker(mode="mock")
    safety = Safety(worker, profile, audit)
    worker.start()
    try:
        t0 = time.monotonic()
        while time.monotonic() - t0 < 8.0:
            if worker.connected:
                break
            time.sleep(0.05)
        assert worker.connected
        # Put mock device inside profile voltage/limit/calibration window
        t = worker.transport
        assert t is not None
        t.write("config.dc_bus_overvoltage_trip_level", 56.0)
        for ax in (0, 1):
            t.write(f"axis{ax}.motor.config.current_lim", 12.0)
            t.write(f"axis{ax}.controller.config.vel_limit", 25.0)
            t.write(f"axis{ax}.encoder.config.mode", 0)
            t.call(f"axis{ax}.clear_errors", [])
            t.v[f"axis{ax}.motor.is_calibrated"] = True
            t.v[f"axis{ax}.encoder.is_ready"] = True
        time.sleep(0.15)
        yield worker, safety, audit
    finally:
        worker.stop_evt.set()
        worker.join(timeout=3.0)


def test_teleop_rejects_unarmed_and_invalid_inputs(isolated_safety):
    worker, safety, _ = isolated_safety
    with pytest.raises(ValueError, match="targets must not be empty"):
        safety.teleop_write({})
    with pytest.raises(ValueError, match="invalid axis"):
        safety.teleop_write({2: 0.1})
    with pytest.raises(ValueError, match="not active"):
        safety.teleop_write({0: 0.5, 1: 0.1})


def test_teleop_clamps_window_and_writes_both_axes_without_audit_churn(isolated_safety):
    worker, safety, audit = isolated_safety
    # Wait for fresh sample so latest pos is populated
    time.sleep(0.15)
    safety.set_origin(0)
    safety.set_origin(1)

    for ax in (0, 1):
        tok = safety.arm(f"state:{ax}:8")["token"]
        safety.write(f"axis{ax}.requested_state", 8, token=tok)
    assert safety.active_axes == {0, 1}

    audit_before = len(audit.list(limit=500))

    # Inside profile window: both axes updated cleanly in one batch
    res = safety.teleop_write({0: 2.5, 1: 0.15})
    assert res["written"] == {0: 2.5, 1: 0.15}
    assert res["warnings"] == {}
    assert abs(worker.transport.read("axis0.controller.input_pos") - 2.5) < 1e-6
    assert abs(worker.transport.read("axis1.controller.input_pos") - 0.15) < 1e-6

    # Exceeding limits gets clamped to pos_max_turns (+10)
    res_clamp = safety.teleop_write({0: 500.0, 1: -500.0})
    assert res_clamp["written"][0] <= safety.origin[0] + 10.0 + 1e-6
    assert res_clamp["written"][1] >= safety.origin[1] - 10.0 - 1e-6
    assert 0 in res_clamp["warnings"] and 1 in res_clamp["warnings"]

    # Non-finite input is rejected
    with pytest.raises(ValueError, match="non-finite"):
        safety.teleop_write({0: math.nan, 1: 0.1})

    # Stream 20 updates rapidly: zero per-frame audit commits added on success
    for i in range(20):
        safety.teleop_write({0: 0.1 * i, 1: 0.01 * i})
    audit_after = len(audit.list(limit=500))
    assert audit_after == audit_before

    # Moving origin far away must refuse teleop_write instead of slamming across travel
    safety.set_origin(0, 1000.0)
    with pytest.raises(ValueError, match="outside the position window"):
        safety.teleop_write({0: 1000.0, 1: 0.1})

    safety.disarm_all("test done")
    time.sleep(0.15)
    assert worker.transport.read("axis0.current_state") == IDLE
    assert worker.transport.read("axis1.current_state") == IDLE


def test_op_teleop_set_parses_string_keys_and_enforces_safety(monkeypatch, isolated_safety):
    import asyncio
    from app import main as main_mod

    worker, safety, _ = isolated_safety
    monkeypatch.setattr(main_mod, "safety", safety)
    monkeypatch.setattr(main_mod, "worker", worker)

    time.sleep(0.15)
    safety.set_origin(0)
    safety.set_origin(1)
    for ax in (0, 1):
        tok = safety.arm(f"state:{ax}:8")["token"]
        safety.write(f"axis{ax}.requested_state", 8, token=tok)

    res = asyncio.run(main_mod.op_teleop_set({"targets": {"0": 1.25, "1": 0.2}}))
    assert res["written"] == {0: 1.25, 1: 0.2}
    assert abs(worker.transport.read("axis0.controller.input_pos") - 1.25) < 1e-6
    assert abs(worker.transport.read("axis1.controller.input_pos") - 0.2) < 1e-6

    safety.disarm_all("test done")
    time.sleep(0.15)
