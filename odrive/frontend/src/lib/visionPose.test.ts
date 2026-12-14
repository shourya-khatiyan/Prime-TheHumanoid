import { describe, expect, it } from 'vitest'
import {
  computeArmAngles,
  DEFAULT_TELEOP_CONFIG,
  jointDegToMotorTurns,
  mapHumanToRobot,
  motorTurnsToJointDeg,
  OneEuroFilter,
  syntheticArmPose,
  type Landmark,
} from './visionPose'
import { VIEWS } from '../views/registry'

function blankLandmarks(): Landmark[] {
  return Array.from({ length: 33 }, () => ({ x: 0.5, y: 0.5, visibility: 0 }))
}

describe('computeArmAngles', () => {
  it('reads ~0 deg shoulder and ~0 deg elbow for a straight hanging right arm', () => {
    const lm = blankLandmarks()
    lm[12] = { x: 0.4, y: 0.3, visibility: 0.99 } // R shoulder
    lm[14] = { x: 0.4, y: 0.5, visibility: 0.99 } // R elbow
    lm[16] = { x: 0.4, y: 0.7, visibility: 0.99 } // R wrist
    lm[24] = { x: 0.4, y: 0.65, visibility: 0.99 } // R hip
    const res = computeArmAngles(lm, 'right')
    expect(res.ok).toBe(true)
    expect(res.refMode).toBe('torso')
    expect(res.shoulderDeg).toBeCloseTo(0, 3)
    expect(res.elbowDeg).toBeCloseTo(0, 3)
  })

  it('reads ~90 deg shoulder raise and ~90 deg bicep curl on left arm', () => {
    const lm = blankLandmarks()
    lm[11] = { x: 0.5, y: 0.3, visibility: 0.95 } // L shoulder
    lm[13] = { x: 0.7, y: 0.3, visibility: 0.95 } // L elbow out horizontal
    lm[15] = { x: 0.7, y: 0.1, visibility: 0.95 } // L wrist curled vertical up (90 deg)
    lm[23] = { x: 0.5, y: 0.65, visibility: 0.95 } // L hip straight down
    const res = computeArmAngles(lm, 'left')
    expect(res.ok).toBe(true)
    expect(res.shoulderDeg).toBeCloseTo(90, 2)
    expect(res.elbowDeg).toBeCloseTo(90, 2)
  })

  it('falls back cleanly to vertical reference when hip is off-screen / low confidence', () => {
    const lm = blankLandmarks()
    lm[12] = { x: 0.4, y: 0.4, visibility: 0.9 }
    lm[14] = { x: 0.55, y: 0.55, visibility: 0.9 } // 45 deg out/down
    lm[16] = { x: 0.55, y: 0.4, visibility: 0.9 }
    lm[24] = { x: 0.4, y: 1.2, visibility: 0.1 } // low confidence hip
    const res = computeArmAngles(lm, 'right')
    expect(res.ok).toBe(true)
    expect(res.refMode).toBe('vertical')
    expect(res.shoulderDeg).toBeCloseTo(45, 2)
  })

  it('corrects aspect ratio so non-square webcam frames measure true angles', () => {
    const lm = blankLandmarks()
    lm[12] = { x: 0.5, y: 0.3, visibility: 0.95 }
    // Geometrically 45 deg diagonal on 16:9 frame: dx = 0.2 / (16/9), dy = 0.2
    const aspect = 16 / 9
    lm[14] = { x: 0.5 + 0.2 / aspect, y: 0.5, visibility: 0.95 }
    lm[16] = { x: lm[14].x + 0.2 / aspect, y: 0.7, visibility: 0.95 }
    const res = computeArmAngles(lm, 'right', { aspect })
    expect(res.ok).toBe(true)
    expect(res.shoulderDeg).toBeCloseTo(45, 2)
    expect(res.elbowDeg).toBeCloseTo(0, 2)
  })

  it('holds cleanly when confidence is low or arm is foreshortened', () => {
    const lm = blankLandmarks()
    lm[12] = { x: 0.5, y: 0.3, visibility: 0.9 }
    lm[14] = { x: 0.5, y: 0.5, visibility: 0.2 }
    lm[16] = { x: 0.5, y: 0.7, visibility: 0.9 }
    expect(computeArmAngles(lm, 'right').ok).toBe(false)

    lm[14] = { x: 0.51, y: 0.31, visibility: 0.95 } // shorter than minBoneLen 0.04
    expect(computeArmAngles(lm, 'right').ok).toBe(false)
  })
})

describe('OneEuroFilter and mapHumanToRobot', () => {
  it('attenuates jitter at rest and tracks steady ramps without NaN', () => {
    const f = new OneEuroFilter(1.2, 0.02)
    const vals: number[] = []
    for (let i = 0; i < 30; i++) {
      const jitter = i % 2 === 0 ? 3 : -3
      vals.push(f.filter(30 + jitter, 0.04))
    }
    const tail = vals.slice(-10)
    const maxDev = Math.max(...tail.map((v) => Math.abs(v - 30)))
    expect(maxDev).toBeLessThan(1.5)
    expect(Number.isFinite(f.filter(NaN, 0.04))).toBe(true)
  })

  it('clamps to safe robot workspace, applies deadband and limits slew spikes', () => {
    const prev = { shoulderDeg: 10, elbowDeg: 20 }
    // Small move inside deadband (0.5 deg) stays locked
    const small = mapHumanToRobot({ shoulderDeg: 10.2, elbowDeg: 20 / 0.65 + 0.1 }, prev, DEFAULT_TELEOP_CONFIG, 0.04)
    expect(small.shoulderDeg).toBe(10)
    expect(small.elbowDeg).toBe(20)

    // Huge single-frame camera glitch -> limited by 110 deg/s * 0.04 s = 4.4 deg
    const spike = mapHumanToRobot({ shoulderDeg: 85, elbowDeg: 140 }, prev, DEFAULT_TELEOP_CONFIG, 0.04)
    expect(spike.clampedSh).toBe(true)
    expect(spike.clampedEl).toBe(true)
    expect(spike.shoulderDeg).toBeCloseTo(14.4, 2)
    expect(spike.elbowDeg).toBeCloseTo(24.4, 2)
  })

  it('converts between joint degrees and motor turns accurately for 30:1 and 1:1', () => {
    const m0 = jointDegToMotorTurns(45, 5.2, 30)
    expect(m0).toBeCloseTo(5.2 + 3.75, 5)
    expect(motorTurnsToJointDeg(m0, 5.2, 30)).toBeCloseTo(45, 5)

    const m1 = jointDegToMotorTurns(60, -0.25, 1)
    expect(motorTurnsToJointDeg(m1, -0.25, 1)).toBeCloseTo(60, 5)
  })

  it('synthetic demo pose yields valid tracked angles over time', () => {
    for (let t = 0; t < 4; t += 0.3) {
      const res = computeArmAngles(syntheticArmPose(t, 'right'), 'right')
      expect(res.ok).toBe(true)
      expect(res.shoulderDeg).toBeGreaterThan(5)
      expect(res.elbowDeg).toBeGreaterThan(5)
    }
  })
})

describe('GUI registry', () => {
  it('registers the Camera Track tab with a unique id and hotkey', () => {
    const cam = VIEWS.find((v) => v.id === 'camera')
    expect(cam).toBeDefined()
    expect(cam?.label).toBe('camera track')
    expect(new Set(VIEWS.map((v) => v.id)).size).toBe(VIEWS.length)
    expect(new Set(VIEWS.map((v) => v.key)).size).toBe(VIEWS.length)
  })
})
