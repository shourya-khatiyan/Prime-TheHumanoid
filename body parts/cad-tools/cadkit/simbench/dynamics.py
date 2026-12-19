"""Headless MuJoCo duty-cycle dynamics for a shoulder actuator on the planar arm.

The model is built as a string from body parts/sim/arm.xml. Chain: world -> `motor` hinge
(armature = J_rotor * ratio^2, frictionloss = coulomb, damping = viscous) -> `lash` hinge
(range +-play/2, small damping) -> `upper` -> `fore`. Only mj_step / mj_forward are used.
"""

import math
import os
from dataclasses import dataclass

import mujoco
import numpy as np

from .. import motor as motor_db
from .gearstack import simulate_gears

ARM_XML = os.path.join(os.path.dirname(__file__), "..", "..", "..", "sim", "arm.xml")
DT = 0.001
KP, KD = 2000.0, 60.0  # motor-joint PD, output side
LASH_MIN = 1e-6  # rad; the lash joint always exists, a zero-play design gets this tiny range


@dataclass
class DutyResult:
    """Time series for the requested minutes plus peak and one-period RMS output torque (N*m)."""
    t: np.ndarray
    torque_out: np.ndarray
    speed_out: np.ndarray  # motor-joint speed, rad/s (output side)
    current: np.ndarray
    peak_torque: float
    rms_torque: float


def _limits(design):
    """Return (Motor, ratio, efficiency, torque limit N*m at the output)."""
    m = motor_db.get(design.motor.get("name", "LA8308-KV90"))
    ratio, eff = design.motor.get("ratio", 30), design.motor.get("efficiency", 0.9)
    return m, ratio, eff, m.i_peak * m.kt * ratio * eff


def _friction(design, store):
    """Return (coulomb N*m, viscous N*m*s/rad) at the output; zero when the store has none."""
    p = store.params("friction", design.name) if store is not None else None
    if not p:
        return 0.0, 0.0
    return p.get("coulomb_nm", 0.0), p.get("viscous_nm_per_turn_s", 0.0) / (2 * math.pi)


def _play(design, store, play_deg):
    """Output play in degrees: the given value, else the gear Monte Carlo median, else 0."""
    if play_deg is not None:
        return play_deg
    return simulate_gears(design, store).output_play_deg_median if design.stages else 0.0


def build_mjcf(design, store, play_deg, payload_kg, gravity=True):
    """Return the MJCF string: arm.xml with a motor body and a lash hinge at the shoulder."""
    m, ratio, _, limit = _limits(design)
    coulomb, viscous = _friction(design, store)
    half = max(math.radians(play_deg) / 2, LASH_MIN)
    x = open(ARM_XML, encoding="utf-8").read().replace("\r\n", "\n")
    x = x.replace('mass="0.001" diaginertia="1e-6', f'mass="{max(payload_kg, 1e-6)}" diaginertia="1e-6', 1)
    if not gravity:
        x = x.replace('gravity="0 0 -9.81"', 'gravity="0 0 0"')
    old = '''    <body name="upper" pos="0 0 0">
      <joint name="shoulder" type="hinge" axis="0 1 0" range="-2.2 3.2"/>'''
    new = f'''    <body name="motor" pos="0 0 0">
    <inertial pos="0 0 0" mass="0.001" diaginertia="1e-6 1e-6 1e-6"/>
    <joint name="motor" type="hinge" axis="0 1 0" range="-2.2 3.2" armature="{m.j_rotor * ratio ** 2}" frictionloss="{coulomb}" damping="{viscous}"/>
    <body name="upper" pos="0 0 0">
      <joint name="lash" type="hinge" axis="0 1 0" range="{-half} {half}" damping="0.01" solreflimit="0.004 1"/>'''
    assert old in x, "arm.xml shoulder block changed"
    x = x.replace(old, new).replace("    </body>\n  </worldbody>", "    </body>\n    </body>\n  </worldbody>")
    a0, a1 = x.index("<actuator>"), x.index("</actuator>") + len("</actuator>")
    act = f'''<actuator>
    <motor name="motor" joint="motor" gear="1" ctrlrange="-{limit} {limit}"/>
    <motor name="elbow" joint="elbow" gear="1" ctrlrange="-10 10"/>
  </actuator>'''
    return x[:a0] + act + x[a1:]


def _trap(t):
    """Trapezoid move of pi rad: accel 12.57 rad/s^2 for 0.25 s, cruise at pi rad/s 0.75 s, decel 0.25 s.

    Returns (fraction of the move 0..1, speed rad/s) for t in 0..1.25 s.
    """
    a, v, ta, tc = 12.57, math.pi, 0.25, 0.75
    if t < ta:
        return 0.5 * a * t * t / math.pi, a * t
    if t < ta + tc:
        return (0.5 * a * ta**2 + v * (t - ta)) / math.pi, v
    u = 2 * ta + tc - t
    return 1 - 0.5 * a * u * u / math.pi, a * u


def _profile(duty):
    """Return (period s, payload kg, f(t) -> (q_ref, qd_ref)) for a duty dict."""
    if duty.get("kind") == "hold":
        q = duty.get("q", -math.pi / 2)
        return duty.get("seconds", 1.0), duty.get("payload_kg", 0.0), lambda t: (q, 0.0)
    lo, hi, hold, mv = -math.pi / 2, math.pi / 2, 1.0, 1.25

    def f(t):
        t = t % (2 * (hold + mv))
        if t < hold:
            return lo, 0.0
        if t < hold + mv:
            b, d = _trap(t - hold)
            return lo + (hi - lo) * b, d
        if t < 2 * hold + mv:
            return hi, 0.0
        b, d = _trap(t - 2 * hold - mv)
        return hi - (hi - lo) * b, -d

    return 2 * (hold + mv), duty.get("payload_kg", 0.5), f


def run_duty(design, store, play_deg=None, minutes=None):
    """Simulate ONE duty period (4.5 s for default-arm) with mj_step and tile it over `minutes` (default duty minutes, else 30).

    Duty kinds: "default-arm" (payload 0.5 kg, elbow straight, shoulder -90 -> +90 deg and back,
    1 s holds, trapezoid moves 1.25 s each: 12.57 rad/s^2, v_max pi rad/s; period 4.5 s) and "hold" (stay at duty["q"]). The shoulder actuator
    drives the motor joint through a PD, clipped at i_peak*Kt*ratio*efficiency. Returns DutyResult.
    """
    m, ratio, eff, limit = _limits(design)
    period, payload, ref = _profile(design.duty)
    minutes = minutes if minutes is not None else design.duty.get("minutes", 30)
    model = mujoco.MjModel.from_xml_string(build_mjcf(design, store, _play(design, store, play_deg), payload))
    data = mujoco.MjData(model)
    q0 = ref(0.0)[0]
    data.qpos[model.joint("motor").qposadr[0]] = q0
    data.qpos[model.joint("lash").qposadr[0]] = 0.0
    mujoco.mj_forward(model, data)
    mi, ei = model.joint("motor").dofadr[0], model.joint("elbow").dofadr[0]
    ep = model.joint("elbow").qposadr[0]
    n = int(round(period / DT))
    tq, sp = np.zeros(n), np.zeros(n)
    for k in range(n):
        q, qd = ref(k * DT)
        data.ctrl[0] = np.clip(KP * (q - data.qpos[model.joint("motor").qposadr[0]]) + KD * (qd - data.qvel[mi]), -limit, limit)
        data.ctrl[1] = np.clip(-100.0 * data.qpos[ep] - 1.0 * data.qvel[ei], -10, 10)  # elbow stays straight
        mujoco.mj_step(model, data)
        tq[k], sp[k] = data.qfrc_actuator[mi], data.qvel[mi]
    reps = max(1, int(math.ceil(minutes * 60 / period)))
    keep = int(round(minutes * 60 / DT))  # trim the last partial period to the exact span
    torque = np.tile(tq, reps)[:keep]
    return DutyResult(
        t=np.arange(len(torque)) * DT + DT,
        torque_out=torque,
        speed_out=np.tile(sp, reps)[:keep],
        current=np.abs(torque) / (m.kt * ratio * eff),
        peak_torque=float(np.abs(tq).max()),
        rms_torque=float(np.sqrt((tq**2).mean())),
    )


def lash_reversal(design, store, play_deg):
    """Reversal scenario: gravity off, upper sitting on one lash stop, motor pushed the other way.

    Returns (motor travel deg, output travel deg) while the motor crosses the dead band; the
    output (`upper`) should hardly move until the far stop is reached.
    """
    model = mujoco.MjModel.from_xml_string(build_mjcf(design, store, play_deg, 0.0, gravity=False))
    data = mujoco.MjData(model)
    half = math.radians(play_deg) / 2
    mp, lp = model.joint("motor").qposadr[0], model.joint("lash").qposadr[0]
    data.qpos[lp] = half  # upper sits on the + stop, motor then moves + so lash closes to -half
    mujoco.mj_forward(model, data)
    out0 = data.qpos[mp] + data.qpos[lp]
    data.ctrl[0] = 0.02  # small pulse so the motor crosses the gap without hitting hard
    for _ in range(3000):
        mujoco.mj_step(model, data)
        if data.qpos[lp] <= -half + math.radians(0.02):
            break
    motor_deg = math.degrees(data.qpos[mp])
    out_deg = math.degrees(abs(data.qpos[mp] + data.qpos[lp] - out0))
    return motor_deg, out_deg
