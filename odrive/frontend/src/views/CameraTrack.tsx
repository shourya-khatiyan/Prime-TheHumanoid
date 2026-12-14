import { useEffect, useRef, useState } from 'react'
import { FilesetResolver, PoseLandmarker } from '@mediapipe/tasks-vision'
import { Button, NumInput, Panel, Segmented, Tag, Value } from '../primitives'
import { rpc } from '../lib/rpc'
import { act, askConfirm, P, say, setStreamRate, useAliasLatest, useApp } from '../lib/store'
import { fmt, num } from '../lib/format'
import {
  computeArmAngles,
  DEFAULT_TELEOP_CONFIG,
  jointDegToMotorTurns,
  mapHumanToRobot,
  motorTurnsToJointDeg,
  OneEuroFilter,
  syntheticArmPose,
  type ArmSide,
  type Landmark,
  type TeleopMapConfig,
} from '../lib/visionPose'

type SourceMode = 'camera' | 'demo'

const WASM_ROOT = '/mediapipe/wasm'
const MODEL_PATH = '/mediapipe/pose_landmarker_lite.task'
const TELEOP_INTERVAL_MS = 40 // 25 Hz batched setpoint updates into 8 kHz POS_FILTER

export function CameraTrack() {
  const connected = useApp((s) => !!s.status?.device.connected)
  const origin0 = useApp((s) => s.status?.safety.origin?.[0] ?? 0)
  const origin1 = useApp((s) => s.status?.safety.origin?.[1] ?? 0)
  const active0 = useApp((s) => !!s.status?.safety.active_axes.includes(0))
  const active1 = useApp((s) => !!s.status?.safety.active_axes.includes(1))

  const [st0, st1, pos0, pos1, iq0, iq1, cal0, cal1, rdy0, rdy1, err0, err1, spi0, spi1] = useAliasLatest(
    [
      'state.0',
      'state.1',
      'pos.0',
      'pos.1',
      'iq.0',
      'iq.1',
      'motor_cal.0',
      'motor_cal.1',
      'enc_ready.0',
      'enc_ready.1',
      'error.0',
      'error.1',
      'spi_err.0',
      'spi_err.1',
    ],
    15,
  )

  const [source, setSource] = useState<SourceMode>('camera')
  const [side, setSide] = useState<ArmSide>('right')
  const [mirror, setMirror] = useState(true)
  const [camActive, setCamActive] = useState(false)
  const [camError, setCamError] = useState('')
  const [modelReady, setModelReady] = useState(false)
  const [modelError, setModelError] = useState('')
  const [followArmed, setFollowArmed] = useState(false)
  const [armingBusy, setArmingBusy] = useState(false)
  const [zeroOnArm, setZeroOnArm] = useState(true)

  const [shRatio, setShRatio] = useState(30)
  const [elRatio, setElRatio] = useState(1)
  const [filterBw, setFilterBw] = useState(8.0)
  const [curLimA, setCurLimA] = useState(12.0)
  const [cfg, setCfg] = useState<TeleopMapConfig>(DEFAULT_TELEOP_CONFIG)

  const [hud, setHud] = useState({
    ok: false,
    reason: 'camera stopped',
    refMode: 'vertical' as 'torso' | 'vertical',
    confidence: 0,
    fps: 0,
    humanShDeg: 0,
    humanElDeg: 0,
    cmdShDeg: 0,
    cmdElDeg: 5,
    clampedSh: false,
    clampedEl: false,
  })

  const videoRef = useRef<HTMLVideoElement>(null)
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const streamRef = useRef<MediaStream | null>(null)
  const landmarkerRef = useRef<PoseLandmarker | null>(null)

  const shFilterRef = useRef(new OneEuroFilter(1.4, 0.03))
  const elFilterRef = useRef(new OneEuroFilter(1.4, 0.03))
  const prevCmdRef = useRef<{ shoulderDeg: number; elbowDeg: number } | null>(null)
  const lastSendMsRef = useRef(0)
  const sendingRef = useRef(false)
  const lastFrameMsRef = useRef(0)
  const lastVideoTimeRef = useRef(-1)
  const lastDetectTsRef = useRef(0)
  const lastLandmarksRef = useRef<Landmark[] | undefined>(undefined)
  const mountedRef = useRef(true)
  const armedAtMsRef = useRef(0)
  const lastHumanRef = useRef<{ shoulderDeg: number; elbowDeg: number }>({ shoulderDeg: 0, elbowDeg: 0 })

  const stateRef = useRef({
    source,
    side,
    mirror,
    camActive,
    followArmed,
    active0,
    active1,
    origin0,
    origin1,
    shRatio,
    elRatio,
    cfg,
  })
  stateRef.current = {
    source,
    side,
    mirror,
    camActive,
    followArmed,
    active0,
    active1,
    origin0,
    origin1,
    shRatio,
    elRatio,
    cfg,
  }

  const robotShDeg = Number.isFinite(num(pos0)) ? motorTurnsToJointDeg(num(pos0), origin0, shRatio) : NaN
  const robotElDeg = Number.isFinite(num(pos1)) ? motorTurnsToJointDeg(num(pos1), origin1, elRatio) : NaN
  const bothReady = Boolean(cal0 && rdy0 && cal1 && rdy1)

  // If either axis disarms from safety watchdog or user presses Esc, drop follow mode cleanly
  useEffect(() => {
    if (!followArmed) return
    if (!connected) {
      setFollowArmed(false)
      setStreamRate(100)
      return
    }
    if ((!active0 || !active1) && performance.now() - armedAtMsRef.current > 1200) {
      setFollowArmed(false)
      setStreamRate(100)
    }
  }, [followArmed, active0, active1, connected])

  // Load MediaPipe PoseLandmarker from local public assets
  useEffect(() => {
    mountedRef.current = true
    let cancelled = false
    let instance: PoseLandmarker | null = null
    async function init() {
      try {
        const vision = await FilesetResolver.forVisionTasks(WASM_ROOT)
        try {
          instance = await PoseLandmarker.createFromOptions(vision, {
            baseOptions: { modelAssetPath: MODEL_PATH, delegate: 'GPU' },
            runningMode: 'VIDEO',
            numPoses: 1,
            minPoseDetectionConfidence: 0.4,
            minPosePresenceConfidence: 0.4,
            minTrackingConfidence: 0.4,
          })
        } catch {
          instance = await PoseLandmarker.createFromOptions(vision, {
            baseOptions: { modelAssetPath: MODEL_PATH, delegate: 'CPU' },
            runningMode: 'VIDEO',
            numPoses: 1,
            minPoseDetectionConfidence: 0.4,
            minPosePresenceConfidence: 0.4,
            minTrackingConfidence: 0.4,
          })
        }
        if (cancelled) {
          instance.close()
          return
        }
        landmarkerRef.current = instance
        setModelReady(true)
        setModelError('')
      } catch (e) {
        if (!cancelled) {
          setModelError((e as Error).message || 'failed to load MediaPipe model')
        }
      }
    }
    init()
    return () => {
      cancelled = true
      mountedRef.current = false
      if (landmarkerRef.current) {
        landmarkerRef.current.close()
        landmarkerRef.current = null
      }
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((t) => t.stop())
        streamRef.current = null
      }
      setStreamRate(100)
      if (stateRef.current.followArmed) {
        rpc.call('disarm', { reason: 'left camera track tab' }).catch(() => undefined)
      }
    }
  }, [])

  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop())
      streamRef.current = null
    }
    if (videoRef.current) videoRef.current.srcObject = null
    setCamActive(false)
    lastVideoTimeRef.current = -1
  }

  const startCamera = async () => {
    setCamError('')
    try {
      if (!navigator.mediaDevices?.getUserMedia) {
        throw new Error('browser camera API unavailable (use localhost or enable webcam permission)')
      }
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 640 }, height: { ideal: 480 }, facingMode: 'user' },
        audio: false,
      })
      if (!mountedRef.current) {
        stream.getTracks().forEach((t) => t.stop())
        return
      }
      streamRef.current = stream
      if (videoRef.current) {
        videoRef.current.srcObject = stream
        await videoRef.current.play()
      }
      lastLandmarksRef.current = undefined
      lastVideoTimeRef.current = -1
      shFilterRef.current.reset()
      elFilterRef.current.reset()
      setSource('camera')
      setCamActive(true)
    } catch (e) {
      setCamError((e as Error).message || 'camera start failed')
      setCamActive(false)
    }
  }

  // Main animation + pose-tracking + batched teleop streaming loop
  useEffect(() => {
    let rafId = 0
    let hudTick = 0
    const startWall = performance.now()

    const drawOverlay = (
      ctx: CanvasRenderingContext2D,
      w: number,
      h: number,
      res: ReturnType<typeof computeArmAngles>,
      mapped: { shoulderDeg: number; elbowDeg: number } | null,
      isMirror: boolean,
    ) => {
      const ptXY = (p: Landmark): [number, number] => [(isMirror ? 1 - p.x : p.x) * w, p.y * h]

      if (!res.ok || !res.points) {
        ctx.fillStyle = 'rgba(255, 176, 0, 0.85)'
        ctx.font = '12px JetBrains Mono, monospace'
        ctx.fillText(`HOLDING: ${res.reason ?? 'no arm detected'}`, 14, 24)
        return
      }

      const { shoulder, elbow, wrist, hip } = res.points
      const [sx, sy] = ptXY(shoulder)
      const [ex, ey] = ptXY(elbow)
      const [wx, wy] = ptXY(wrist)

      // Reference torso/vertical dashed plumb line
      ctx.save()
      ctx.setLineDash([4, 4])
      ctx.strokeStyle = 'rgba(142, 198, 157, 0.55)'
      ctx.lineWidth = 2
      ctx.beginPath()
      ctx.moveTo(sx, sy)
      if (hip) {
        const [hx, hy] = ptXY(hip)
        ctx.lineTo(hx, hy)
      } else {
        ctx.lineTo(sx, Math.min(h - 12, sy + 140))
      }
      ctx.stroke()
      ctx.restore()

      // Upper arm (shoulder -> elbow)
      ctx.strokeStyle = '#3df57a'
      ctx.lineWidth = 5
      ctx.lineCap = 'round'
      ctx.beginPath()
      ctx.moveTo(sx, sy)
      ctx.lineTo(ex, ey)
      ctx.stroke()

      // Forearm (elbow -> wrist)
      ctx.strokeStyle = '#59c8ff'
      ctx.lineWidth = 5
      ctx.beginPath()
      ctx.moveTo(ex, ey)
      ctx.lineTo(wx, wy)
      ctx.stroke()

      // Joints
      for (const [px, py, col] of [
        [sx, sy, '#3df57a'],
        [ex, ey, '#59c8ff'],
        [wx, wy, '#d4f7dc'],
      ] as [number, number, string][]) {
        ctx.fillStyle = '#070b09'
        ctx.beginPath()
        ctx.arc(px, py, 7, 0, Math.PI * 2)
        ctx.fill()
        ctx.strokeStyle = col
        ctx.lineWidth = 2.5
        ctx.stroke()
      }

      // Angle labels near joints
      ctx.font = 'bold 12px JetBrains Mono, monospace'
      ctx.fillStyle = '#3df57a'
      ctx.fillText(`SH ${res.shoulderDeg.toFixed(0)}°${mapped ? ` → ${mapped.shoulderDeg.toFixed(0)}°` : ''}`, sx + 12, sy - 10)
      ctx.fillStyle = '#59c8ff'
      ctx.fillText(`EL ${res.elbowDeg.toFixed(0)}°${mapped ? ` → ${mapped.elbowDeg.toFixed(0)}°` : ''}`, ex + 12, ey - 10)
    }

    const tick = (now: number) => {
      rafId = requestAnimationFrame(tick)
      const st = stateRef.current
      const canvas = canvasRef.current
      const ctx = canvas?.getContext('2d')
      if (!canvas || !ctx) return

      const dtSec = lastFrameMsRef.current > 0 ? Math.min(0.1, Math.max(0.005, (now - lastFrameMsRef.current) / 1000)) : 0.033
      lastFrameMsRef.current = now
      const fps = 1 / dtSec

      let landmarks: Landmark[] | undefined
      let aspect = canvas.width / canvas.height

      if (st.source === 'demo') {
        ctx.fillStyle = '#070b09'
        ctx.fillRect(0, 0, canvas.width, canvas.height)
        ctx.strokeStyle = '#14221a'
        ctx.lineWidth = 1
        for (let gx = 40; gx < canvas.width; gx += 40) {
          ctx.beginPath()
          ctx.moveTo(gx, 0)
          ctx.lineTo(gx, canvas.height)
          ctx.stroke()
        }
        for (let gy = 40; gy < canvas.height; gy += 40) {
          ctx.beginPath()
          ctx.moveTo(0, gy)
          ctx.lineTo(canvas.width, gy)
          ctx.stroke()
        }
        landmarks = syntheticArmPose((now - startWall) / 1000, st.side)
      } else {
        const video = videoRef.current
        if (!st.camActive || !video || video.readyState < 2 || video.videoWidth <= 0) {
          ctx.fillStyle = '#070b09'
          ctx.fillRect(0, 0, canvas.width, canvas.height)
          ctx.fillStyle = '#588265'
          ctx.font = '13px JetBrains Mono, monospace'
          ctx.fillText('CAMERA STANDBY — CLICK "START CAMERA" OR SWITCH TO SYNTHETIC DEMO', 22, canvas.height / 2)
          return
        }

        aspect = video.videoWidth / video.videoHeight
        ctx.save()
        if (st.mirror) {
          ctx.translate(canvas.width, 0)
          ctx.scale(-1, 1)
        }
        ctx.drawImage(video, 0, 0, canvas.width, canvas.height)
        ctx.restore()

        const lm = landmarkerRef.current
        if (lm && video.currentTime !== lastVideoTimeRef.current) {
          lastVideoTimeRef.current = video.currentTime
          const ts = Math.max(now, lastDetectTsRef.current + 1)
          lastDetectTsRef.current = ts
          try {
            const out = lm.detectForVideo(video, ts)
            lastLandmarksRef.current = out.landmarks?.[0]
          } catch {
            // keep last valid landmarks if a transient video timestamp glitch occurs
          }
        }
        landmarks = lastLandmarksRef.current
      }

      const res = computeArmAngles(landmarks, st.side, { aspect, minVisibility: 0.38, minBoneLen: 0.035 })
      let mapped: { shoulderDeg: number; elbowDeg: number; clampedSh: boolean; clampedEl: boolean } | null = null

      if (res.ok) {
        lastHumanRef.current = { shoulderDeg: res.shoulderDeg, elbowDeg: res.elbowDeg }
        const smoothSh = shFilterRef.current.filter(res.shoulderDeg, dtSec)
        const smoothEl = elFilterRef.current.filter(res.elbowDeg, dtSec)
        mapped = mapHumanToRobot({ shoulderDeg: smoothSh, elbowDeg: smoothEl }, prevCmdRef.current, st.cfg, dtSec)
        prevCmdRef.current = { shoulderDeg: mapped.shoulderDeg, elbowDeg: mapped.elbowDeg }
      }

      drawOverlay(ctx, canvas.width, canvas.height, res, mapped, st.source === 'camera' && st.mirror)

      // Stream smoothed dual-axis setpoints cleanly at 25 Hz via single batched teleop_set RPC
      if (st.followArmed && st.active0 && st.active1 && mapped && !sendingRef.current && now - lastSendMsRef.current >= TELEOP_INTERVAL_MS) {
        lastSendMsRef.current = now
        sendingRef.current = true
        const m0 = jointDegToMotorTurns(mapped.shoulderDeg, st.origin0, st.shRatio)
        const m1 = jointDegToMotorTurns(mapped.elbowDeg, st.origin1, st.elRatio)
        rpc
          .call('teleop_set', { targets: { 0: m0, 1: m1 } })
          .catch((e: Error) => {
            setFollowArmed(false)
            say(`teleop stopped: ${e.message}`, 'error')
            rpc.call('disarm', { reason: 'teleop error' }).catch(() => undefined)
          })
          .finally(() => {
            sendingRef.current = false
          })
      }

      if (++hudTick % 3 === 0) {
        setHud({
          ok: res.ok,
          reason: res.reason ?? 'tracking',
          refMode: res.refMode,
          confidence: res.confidence,
          fps,
          humanShDeg: res.ok ? res.shoulderDeg : lastHumanRef.current.shoulderDeg,
          humanElDeg: res.ok ? res.elbowDeg : lastHumanRef.current.elbowDeg,
          cmdShDeg: mapped?.shoulderDeg ?? prevCmdRef.current?.shoulderDeg ?? 0,
          cmdElDeg: mapped?.elbowDeg ?? prevCmdRef.current?.elbowDeg ?? st.cfg.elMinDeg,
          clampedSh: mapped?.clampedSh ?? false,
          clampedEl: mapped?.clampedEl ?? false,
        })
      }
    }

    rafId = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(rafId)
  }, [])

  const calibrateHumanNeutral = () => {
    if (!hud.ok) {
      say('track a visible arm pose first before calibrating neutral', 'warn')
      return
    }
    setCfg((c) => ({ ...c, shZeroDeg: hud.humanShDeg, elZeroDeg: hud.humanElDeg }))
    say(`human neutral calibrated (sh=${hud.humanShDeg.toFixed(1)}°, el=${hud.humanElDeg.toFixed(1)}°)`)
  }

  const zeroBothRobotAxes = async () => {
    try {
      await act('set_origin', { axis: 0 })
      await act('set_origin', { axis: 1 })
      shFilterRef.current.reset()
      elFilterRef.current.reset()
      prevCmdRef.current = { shoulderDeg: 0, elbowDeg: cfg.elMinDeg }
      say('both axis0 & axis1 set to 0° here')
    } catch {
      // message bar handles error
    }
  }

  const armAndFollow = async () => {
    if (!connected) {
      say('no ODrive connected', 'error')
      return
    }
    if (!bothReady) {
      say('calibrate both axis0 and axis1 first (motors + encoders must be ready)', 'error')
      return
    }
    if (source === 'camera' && !camActive) {
      say('start camera or switch to synthetic demo first so tracking is visible before arming', 'warn')
      return
    }
    if (num(err0) !== 0 || num(err1) !== 0) {
      say('clear errors on both axes before arming', 'error')
      return
    }
    if (num(spi0) > 0.01 || num(spi1) > 0.01) {
      say('high SPI error rate detected — fix encoder wiring before arming', 'error')
      return
    }

    const ok = await askConfirm(
      'Arm BOTH axis0 (Shoulder) and axis1 (Elbow) in CLOSED LOOP for Camera Tracking? Keep arm workspace and cables clear.',
      'state:0:8',
    )
    if (!ok) {
      say('cancelled', 'warn')
      return
    }

    setArmingBusy(true)
    try {
      setStreamRate(40)
      await act('clear_errors', {}).catch(() => undefined)

      // Configure axis0 (30:1 shoulder) + axis1 (1:1 or geared elbow) cleanly for 8 kHz POS_FILTER
      const cwrite = async (path: string, value: number) => {
        if (!path) return
        try {
          await rpc.call('write', { path, value })
        } catch (e: any) {
          if (e?.code === 'confirm' && e?.action) {
            const { token } = await rpc.call<{ token: string }>('arm', { action: e.action })
            await rpc.call('write', { path, value, token })
          } else {
            throw e
          }
        }
      }

      await cwrite(P('current_lim.0'), curLimA)
      await cwrite(P('vel_limit.0'), 25.0)
      await cwrite(P('pos_gain.0'), 20.0)
      await cwrite(P('vel_gain.0'), 0.16666667)
      await cwrite(P('vel_int_gain.0'), 0.33333334)
      await cwrite('axis0.controller.config.input_filter_bandwidth', filterBw)
      await cwrite(P('ctrl_mode.0'), 3)
      await cwrite(P('input_mode.0'), 3)

      await cwrite(P('current_lim.1'), curLimA)
      await cwrite(P('vel_limit.1'), 10.0)
      if (elRatio === 1) {
        // Critically damped 1:1 direct-drive gains
        await cwrite(P('pos_gain.1'), 14.0)
        await cwrite(P('vel_gain.1'), 0.6)
        await cwrite(P('vel_int_gain.1'), 0.0)
      } else {
        await cwrite(P('pos_gain.1'), 20.0)
        await cwrite(P('vel_gain.1'), 0.16666667)
        await cwrite(P('vel_int_gain.1'), 0.33333334)
      }
      await cwrite('axis1.controller.config.input_filter_bandwidth', filterBw)
      await cwrite(P('ctrl_mode.1'), 3)
      await cwrite(P('input_mode.1'), 3)

      let nextOrigin0 = stateRef.current.origin0
      let nextOrigin1 = stateRef.current.origin1
      if (zeroOnArm) {
        const r0 = await rpc.call<{ origin: number }>('set_origin', { axis: 0 })
        const r1 = await rpc.call<{ origin: number }>('set_origin', { axis: 1 })
        nextOrigin0 = r0.origin
        nextOrigin1 = r1.origin
      }

      const t0 = await rpc.call<{ token: string }>('arm', { action: 'state:0:8' })
      await rpc.call('write', { path: P('req_state.0'), value: 8, token: t0.token })
      const t1 = await rpc.call<{ token: string }>('arm', { action: 'state:1:8' })
      await rpc.call('write', { path: P('req_state.1'), value: 8, token: t1.token })

      shFilterRef.current.reset()
      elFilterRef.current.reset()
      prevCmdRef.current = {
        shoulderDeg: zeroOnArm ? 0 : Number.isFinite(robotShDeg) ? robotShDeg : 0,
        elbowDeg: zeroOnArm ? 0 : Number.isFinite(robotElDeg) ? robotElDeg : cfg.elMinDeg,
      }
      armedAtMsRef.current = performance.now()
      stateRef.current.origin0 = nextOrigin0
      stateRef.current.origin1 = nextOrigin1
      stateRef.current.active0 = true
      stateRef.current.active1 = true
      stateRef.current.followArmed = true
      useApp.setState((s) =>
        s.status
          ? {
              status: {
                ...s.status,
                safety: {
                  ...s.status.safety,
                  active_axes: [0, 1],
                  origin: { ...(s.status.safety.origin ?? {}), 0: nextOrigin0, 1: nextOrigin1 },
                },
              },
            }
          : s,
      )
      setFollowArmed(true)
      say('camera follow ARMED — robotic arm is mimicking tracked shoulder & elbow')
    } catch (e) {
      setFollowArmed(false)
      setStreamRate(100)
      await rpc.call('disarm', { reason: 'camera arming failed' }).catch(() => undefined)
      say((e as Error).message || 'failed to arm closed loop', 'error')
    } finally {
      setArmingBusy(false)
    }
  }

  const stopFollow = async () => {
    setFollowArmed(false)
    setStreamRate(100)
    await act('disarm', { reason: 'camera follow stopped' }).catch(() => undefined)
  }

  return (
    <div className="col" style={{ gap: 10 }}>
      <div className="view-head">
        <h1>CAMERA ARM TRACKING</h1>
        <span className="sub">MEDIAPIPE POSE · AXIS 0 (SHOULDER) + AXIS 1 (ELBOW) LIVE MIMIC</span>
        <div className="row" style={{ marginLeft: 'auto', gap: 8 }}>
          <Tag level={modelReady ? 'info' : modelError ? 'alarm' : 'warn'}>{modelReady ? 'MEDIAPIPE READY' : modelError ? 'MODEL ERR' : 'LOADING MODEL'}</Tag>
          <Tag level={followArmed ? 'info' : 'quiet'}>{followArmed ? 'LIVE FOLLOW ARMED' : 'DRY-RUN PREVIEW'}</Tag>
          <Button kind="danger" small onClick={stopFollow}>
            stop &amp; disarm
          </Button>
        </div>
      </div>

      <div className="grid2">
        <Panel
          index="01"
          title="VISION TRACKER · 2-JOINT POSE OVERLAY"
          status={followArmed ? 'live' : hud.ok ? 'ok' : camActive || source === 'demo' ? 'warn' : undefined}
          tools={
            <span className="muted num" style={{ fontSize: 'var(--fs-micro)' }}>
              {fmt(hud.fps, 0)} FPS · VIS {fmt(hud.confidence * 100, 0)}% · REF {hud.refMode.toUpperCase()}
            </span>
          }
        >
          <div className="col" style={{ gap: 8 }}>
            <div className="row" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: 8 }}>
              <Segmented
                options={[
                  ['camera', 'live camera'],
                  ['demo', 'synthetic demo'],
                ]}
                value={source}
                onChange={(v) => {
                  if (v === 'demo' && camActive) stopCamera()
                  shFilterRef.current.reset()
                  elFilterRef.current.reset()
                  setSource(v)
                }}
              />
              <Segmented
                options={[
                  ['right', 'right arm'],
                  ['left', 'left arm'],
                ]}
                value={side}
                onChange={(v) => setSide(v)}
              />
              <Button small kind={mirror ? 'on' : 'chip'} onClick={() => setMirror((m) => !m)}>
                mirror {mirror ? 'on' : 'off'}
              </Button>
            </div>

            <div style={{ position: 'relative', border: '1px solid var(--border)', background: '#070b09', borderRadius: 2, overflow: 'hidden' }}>
              <video ref={videoRef} playsInline muted style={{ position: 'absolute', width: 1, height: 1, opacity: 0, pointerEvents: 'none' }} />
              <canvas ref={canvasRef} width={640} height={360} style={{ width: '100%', height: 'auto', display: 'block' }} />
            </div>

            {(camError || modelError) && (
              <div className="error-text" style={{ fontSize: 'var(--fs-tick)' }}>
                ■ {camError || modelError}
              </div>
            )}

            <div className="row" style={{ justifyContent: 'space-between', flexWrap: 'wrap', gap: 8 }}>
              <div className="row" style={{ gap: 6 }}>
                {source === 'camera' && !camActive && (
                  <Button kind="primary" onClick={startCamera} disabled={!modelReady}>
                    start camera
                  </Button>
                )}
                {source === 'camera' && camActive && <Button onClick={stopCamera}>stop camera</Button>}
                <Button onClick={calibrateHumanNeutral} disabled={!hud.ok} title="Make your current arm pose 0° reference">
                  calibrate neutral
                </Button>
                {(cfg.shZeroDeg !== 0 || cfg.elZeroDeg !== 0) && (
                  <Button small onClick={() => setCfg((c) => ({ ...c, shZeroDeg: 0, elZeroDeg: 0 }))}>
                    reset neutral
                  </Button>
                )}
              </div>
              <span className="muted num" style={{ fontSize: 'var(--fs-micro)' }}>
                human neutral offset: sh {fmt(cfg.shZeroDeg, 1)}° · el {fmt(cfg.elZeroDeg, 1)}°
              </span>
            </div>
          </div>
        </Panel>

        <div className="col" style={{ gap: 10 }}>
          <Panel index="02" title="DUAL-AXIS ROBOT FOLLOWER (AXIS 0 + AXIS 1)" status={followArmed ? 'live' : bothReady ? 'ok' : 'warn'}>
            <div className="col" style={{ gap: 10 }}>
              <div className="row" style={{ gap: 8, flexWrap: 'wrap' }}>
                {!followArmed ? (
                  <Button kind="primary" onClick={armAndFollow} disabled={armingBusy || !connected || !bothReady}>
                    {armingBusy ? 'arming...' : 'arm & follow (both axes)'}
                  </Button>
                ) : (
                  <Button kind="danger" onClick={stopFollow}>
                    stop &amp; disarm both
                  </Button>
                )}
                <Button onClick={zeroBothRobotAxes} disabled={!connected || followArmed}>
                  set robot 0° here
                </Button>
                <label className="row muted" style={{ fontSize: 'var(--fs-tick)', gap: 5, cursor: 'pointer' }}>
                  <input type="checkbox" checked={zeroOnArm} onChange={(e) => setZeroOnArm(e.target.checked)} disabled={followArmed} />
                  zero robot on arm
                </label>
              </div>

              {!bothReady && (
                <div className="warn-text" style={{ fontSize: 'var(--fs-tick)', padding: '6px 8px', border: '1px solid var(--warn)', background: 'rgba(255,176,0,0.08)' }}>
                  ▲ Both axis0 (cal:{cal0 ? 'Y' : 'N'}, enc:{rdy0 ? 'Y' : 'N'}) and axis1 (cal:{cal1 ? 'Y' : 'N'}, enc:{rdy1 ? 'Y' : 'N'}) must be calibrated &amp; ready before arming.
                </div>
              )}

              <div className="stat-strip num">
                <div className="cell">
                  <span className="k">human sh / el</span>
                  <span className="v">
                    {fmt(hud.humanShDeg, 1)}° / {fmt(hud.humanElDeg, 1)}°
                  </span>
                </div>
                <div className="cell">
                  <span className="k">cmd target</span>
                  <span className="v" style={{ color: 'var(--accent)' }}>
                    {fmt(hud.cmdShDeg, 1)}° / {fmt(hud.cmdElDeg, 1)}°
                  </span>
                </div>
                <div className="cell">
                  <span className="k">robot actual</span>
                  <span className="v">
                    {fmt(robotShDeg, 1)}° / {fmt(robotElDeg, 1)}°
                  </span>
                </div>
                <div className="cell">
                  <span className="k">live Iq (0 / 1)</span>
                  <span className="v">
                    {fmt(num(iq0), 2)}A / {fmt(num(iq1), 2)}A
                  </span>
                </div>
              </div>

              <div className="row" style={{ gap: 8 }}>
                <Value k="axis0 state" v={num(st0) === 8 ? 'CLOSED LOOP' : num(st0) === 1 ? 'IDLE' : fmt(num(st0), 0)} />
                <Value k="axis1 state" v={num(st1) === 8 ? 'CLOSED LOOP' : num(st1) === 1 ? 'IDLE' : fmt(num(st1), 0)} />
                {(hud.clampedSh || hud.clampedEl) && <Tag level="warn">CLAMPED TO SAFE WINDOW</Tag>}
              </div>
            </div>
          </Panel>

          <Panel index="03" title="WORKSPACE LIMITS, RATIOS & SMOOTHING">
            <div className="col" style={{ gap: 6 }}>
              <div className="field">
                <label>shoulder (axis0) limits</label>
                <div className="row" style={{ gap: 6 }}>
                  <NumInput value={cfg.shMinDeg} onCommit={(v) => setCfg((c) => ({ ...c, shMinDeg: Math.min(v, c.shMaxDeg - 5) }))} width={64} />
                  <span className="muted">to</span>
                  <NumInput value={cfg.shMaxDeg} onCommit={(v) => setCfg((c) => ({ ...c, shMaxDeg: Math.max(v, c.shMinDeg + 5) }))} width={64} />
                </div>
                <span className="unit">deg (safe 0..60)</span>
              </div>

              <div className="field">
                <label>elbow (axis1) limits</label>
                <div className="row" style={{ gap: 6 }}>
                  <NumInput value={cfg.elMinDeg} onCommit={(v) => setCfg((c) => ({ ...c, elMinDeg: Math.min(v, c.elMaxDeg - 5) }))} width={64} />
                  <span className="muted">to</span>
                  <NumInput value={cfg.elMaxDeg} onCommit={(v) => setCfg((c) => ({ ...c, elMaxDeg: Math.max(v, c.elMinDeg + 5) }))} width={64} />
                </div>
                <span className="unit">deg (safe 5..70)</span>
              </div>

              <div className="field">
                <label>elbow human-to-robot scale</label>
                <NumInput value={cfg.elScale} onCommit={(v) => setCfg((c) => ({ ...c, elScale: Math.max(0.2, Math.min(1.5, v)) }))} width={72} />
                <span className="unit">x (0.65 maps 105° → 70°)</span>
              </div>

              <div className="field">
                <label>max slew / deadband</label>
                <div className="row" style={{ gap: 6 }}>
                  <NumInput value={cfg.maxSlewDegPerSec} onCommit={(v) => setCfg((c) => ({ ...c, maxSlewDegPerSec: Math.max(15, Math.min(250, v)) }))} width={64} />
                  <NumInput value={cfg.deadbandDeg} onCommit={(v) => setCfg((c) => ({ ...c, deadbandDeg: Math.max(0, Math.min(3, v)) }))} width={54} />
                </div>
                <span className="unit">°/s · °</span>
              </div>

              <div className="field">
                <label>gear ratios (ax0 / ax1)</label>
                <div className="row" style={{ gap: 6 }}>
                  <NumInput value={shRatio} onCommit={(v) => setShRatio(Math.max(1, v))} disabled={followArmed} width={60} />
                  <Segmented
                    options={[
                      [1, '1:1'],
                      [20, '20:1'],
                      [30, '30:1'],
                    ]}
                    value={elRatio}
                    onChange={(v) => setElRatio(v)}
                    disabled={followArmed}
                  />
                </div>
                <span className="unit">ax0 {shRatio}:1 · ax1 {elRatio}:1</span>
              </div>

              <div className="field">
                <label>POS_FILTER bw / current lim</label>
                <div className="row" style={{ gap: 6 }}>
                  <NumInput value={filterBw} onCommit={(v) => setFilterBw(Math.max(2, Math.min(15, v)))} disabled={followArmed} width={60} />
                  <NumInput value={curLimA} onCommit={(v) => setCurLimA(Math.max(3, Math.min(15, v)))} disabled={followArmed} width={60} />
                </div>
                <span className="unit">rad/s · A</span>
              </div>
            </div>
          </Panel>
        </div>
      </div>
    </div>
  )
}
