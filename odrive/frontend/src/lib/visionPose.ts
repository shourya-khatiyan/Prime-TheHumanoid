export type Landmark = {
  x: number
  y: number
  z?: number
  visibility?: number
}

export type ArmSide = 'right' | 'left'

export type ArmAngleResult = {
  ok: boolean
  reason?: string
  shoulderDeg: number
  elbowDeg: number
  confidence: number
  refMode: 'torso' | 'vertical'
  points?: {
    shoulder: Landmark
    elbow: Landmark
    wrist: Landmark
    hip?: Landmark
  }
}

export type TeleopMapConfig = {
  shMinDeg: number
  shMaxDeg: number
  elMinDeg: number
  elMaxDeg: number
  shScale: number
  elScale: number
  shZeroDeg: number
  elZeroDeg: number
  deadbandDeg: number
  maxSlewDegPerSec: number
}

export const DEFAULT_TELEOP_CONFIG: TeleopMapConfig = {
  shMinDeg: 0,
  shMaxDeg: 60,
  elMinDeg: 5,
  elMaxDeg: 70,
  shScale: 1.0,
  elScale: 0.65,
  shZeroDeg: 0,
  elZeroDeg: 0,
  deadbandDeg: 0.5,
  maxSlewDegPerSec: 110,
}

const INDICES: Record<ArmSide, { sh: number; el: number; wr: number; hip: number }> = {
  right: { sh: 12, el: 14, wr: 16, hip: 24 },
  left: { sh: 11, el: 13, wr: 15, hip: 23 },
}

export function clamp(v: number, lo: number, hi: number): number {
  if (!Number.isFinite(v)) return lo
  return Math.min(hi, Math.max(lo, v))
}

function validPt(p: Landmark | undefined): p is Landmark {
  return !!p && Number.isFinite(p.x) && Number.isFinite(p.y)
}

function visOf(p: Landmark): number {
  return typeof p.visibility === 'number' && Number.isFinite(p.visibility) ? p.visibility : 1.0
}

/**
 * Compute human shoulder elevation angle (0 deg = straight down alongside torso,
 * 90 deg = horizontal) and interior elbow flexion angle (0 deg = straight arm,
 * 90 deg = L-bend, ~135 deg = full bicep curl) from MediaPipe pose landmarks.
 *
 * `aspect` = videoWidth / videoHeight corrects non-square normalized coordinates.
 */
export function computeArmAngles(
  landmarks: readonly Landmark[] | undefined | null,
  side: ArmSide,
  options: { aspect?: number; minVisibility?: number; minBoneLen?: number } = {},
): ArmAngleResult {
  const aspect = options.aspect && options.aspect > 0 ? options.aspect : 1.0
  const minVisibility = options.minVisibility ?? 0.5
  const minBoneLen = options.minBoneLen ?? 0.04
  const idx = INDICES[side]

  if (!landmarks || landmarks.length <= idx.wr) {
    return { ok: false, reason: 'no pose detected', shoulderDeg: 0, elbowDeg: 0, confidence: 0, refMode: 'vertical' }
  }

  const sh = landmarks[idx.sh]
  const el = landmarks[idx.el]
  const wr = landmarks[idx.wr]
  const hip = landmarks[idx.hip]

  if (!validPt(sh) || !validPt(el) || !validPt(wr)) {
    return { ok: false, reason: 'missing arm landmarks', shoulderDeg: 0, elbowDeg: 0, confidence: 0, refMode: 'vertical' }
  }

  const confidence = Math.min(visOf(sh), visOf(el), visOf(wr))
  if (confidence < minVisibility) {
    return { ok: false, reason: 'low landmark confidence', shoulderDeg: 0, elbowDeg: 0, confidence, refMode: 'vertical' }
  }

  const ux = (el.x - sh.x) * aspect
  const uy = el.y - sh.y
  const uLen = Math.hypot(ux, uy)

  const fx = (wr.x - el.x) * aspect
  const fy = wr.y - el.y
  const fLen = Math.hypot(fx, fy)

  if (uLen < minBoneLen || fLen < minBoneLen) {
    return { ok: false, reason: 'arm foreshortened or too close', shoulderDeg: 0, elbowDeg: 0, confidence, refMode: 'vertical' }
  }

  let dx = 0
  let dy = 1
  let refMode: 'torso' | 'vertical' = 'vertical'
  if (validPt(hip) && visOf(hip) >= minVisibility) {
    const tx = (hip.x - sh.x) * aspect
    const ty = hip.y - sh.y
    const tLen = Math.hypot(tx, ty)
    if (tLen >= minBoneLen) {
      dx = tx / tLen
      dy = ty / tLen
      refMode = 'torso'
    }
  }

  const uNx = ux / uLen
  const uNy = uy / uLen
  const fNx = fx / fLen
  const fNy = fy / fLen

  const shDot = clamp(dx * uNx + dy * uNy, -1, 1)
  const elDot = clamp(uNx * fNx + uNy * fNy, -1, 1)

  const shoulderDeg = (Math.acos(shDot) * 180) / Math.PI
  const elbowDeg = (Math.acos(elDot) * 180) / Math.PI

  return {
    ok: true,
    shoulderDeg,
    elbowDeg,
    confidence,
    refMode,
    points: {
      shoulder: sh,
      elbow: el,
      wrist: wr,
      ...(refMode === 'torso' ? { hip } : {}),
    },
  }
}

/** Adaptive 1-Euro low-pass filter: smooth at rest, responsive during fast motion. */
export class OneEuroFilter {
  private xPrev: number | null = null
  private dxPrev = 0
  private readonly minCutoff: number
  private readonly beta: number
  private readonly dCutoff: number

  constructor(minCutoff = 1.4, beta = 0.03, dCutoff = 1.0) {
    this.minCutoff = minCutoff
    this.beta = beta
    this.dCutoff = dCutoff
  }

  private alpha(cutoff: number, dt: number): number {
    const te = 1 / (2 * Math.PI * Math.max(0.001, cutoff))
    return 1 / (1 + te / dt)
  }

  reset(value?: number): void {
    this.xPrev = typeof value === 'number' && Number.isFinite(value) ? value : null
    this.dxPrev = 0
  }

  filter(x: number, dt: number): number {
    if (!Number.isFinite(x)) return this.xPrev ?? 0
    if (this.xPrev === null || !Number.isFinite(dt) || dt <= 0) {
      this.xPrev = x
      this.dxPrev = 0
      return x
    }
    const dx = (x - this.xPrev) / dt
    const ad = this.alpha(this.dCutoff, dt)
    const dxHat = ad * dx + (1 - ad) * this.dxPrev
    const cutoff = this.minCutoff + this.beta * Math.abs(dxHat)
    const a = this.alpha(cutoff, dt)
    const xHat = a * x + (1 - a) * this.xPrev
    this.xPrev = xHat
    this.dxPrev = dxHat
    return xHat
  }
}

/** Map calibrated human angles -> clamped, deadbanded, slew-limited robot joint degrees. */
export function mapHumanToRobot(
  human: { shoulderDeg: number; elbowDeg: number },
  prev: { shoulderDeg: number; elbowDeg: number } | null,
  cfg: TeleopMapConfig,
  dtSec: number,
): { shoulderDeg: number; elbowDeg: number; clampedSh: boolean; clampedEl: boolean } {
  const rawSh = (human.shoulderDeg - cfg.shZeroDeg) * cfg.shScale
  const rawEl = (human.elbowDeg - cfg.elZeroDeg) * cfg.elScale

  const shTarget = clamp(rawSh, cfg.shMinDeg, cfg.shMaxDeg)
  const elTarget = clamp(rawEl, cfg.elMinDeg, cfg.elMaxDeg)

  const applyRate = (target: number, p: number | undefined): number => {
    if (p === undefined || !Number.isFinite(p)) return target
    if (Math.abs(target - p) < cfg.deadbandDeg) return p
    const maxStep = Math.max(0.1, cfg.maxSlewDegPerSec * Math.max(0.005, dtSec))
    const delta = target - p
    if (Math.abs(delta) > maxStep) return p + Math.sign(delta) * maxStep
    return target
  }

  return {
    shoulderDeg: applyRate(shTarget, prev?.shoulderDeg),
    elbowDeg: applyRate(elTarget, prev?.elbowDeg),
    clampedSh: shTarget !== rawSh,
    clampedEl: elTarget !== rawEl,
  }
}

export function jointDegToMotorTurns(deg: number, originTurns: number, gearRatio: number): number {
  return originTurns + (deg * gearRatio) / 360
}

export function motorTurnsToJointDeg(turns: number, originTurns: number, gearRatio: number): number {
  return ((turns - originTurns) * 360) / gearRatio
}

/** Build a synthetic 33-landmark pose frame for camera-free preview / tests. */
export function syntheticArmPose(tSec: number, side: ArmSide = 'right'): Landmark[] {
  const pts: Landmark[] = Array.from({ length: 33 }, () => ({ x: 0.5, y: 0.5, visibility: 0 }))
  const idx = INDICES[side]
  const sh = { x: 0.45, y: 0.34, visibility: 0.99 }
  const hip = { x: 0.45, y: 0.72, visibility: 0.98 }
  const shRad = ((28 + 20 * Math.sin(tSec * 1.4)) * Math.PI) / 180
  const elRad = ((48 + 34 * Math.sin(tSec * 1.4 - 0.6)) * Math.PI) / 180
  const upperLen = 0.22
  const foreLen = 0.2
  const dir = side === 'right' ? 1 : -1
  const el = {
    x: sh.x + dir * upperLen * Math.sin(shRad),
    y: sh.y + upperLen * Math.cos(shRad),
    visibility: 0.99,
  }
  const absFore = shRad + elRad
  const wr = {
    x: el.x + dir * foreLen * Math.sin(absFore),
    y: el.y + foreLen * Math.cos(absFore),
    visibility: 0.98,
  }
  pts[idx.sh] = sh
  pts[idx.el] = el
  pts[idx.wr] = wr
  pts[idx.hip] = hip
  return pts
}
