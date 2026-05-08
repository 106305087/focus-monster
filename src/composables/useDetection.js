import { ref, onUnmounted } from 'vue'
import { FaceLandmarker, FilesetResolver, ObjectDetector } from '@mediapipe/tasks-vision'

const WASM_CDN = 'https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.35/wasm'
const MODEL_URL =
  'https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task'
const OBJECT_MODEL_URL =
  'https://storage.googleapis.com/mediapipe-models/object_detector/efficientdet_lite0/float16/1/efficientdet_lite0.tflite'

const PHONE_DETECT_INTERVAL_MS = 500
const PHONE_CONFIRM_MS         = 3000
const PHONE_MISS_TOLERANCE     = 3

const CALIBRATION_MS = 7000
const SMOOTH_WINDOW  = 8

const FOREHEAD_IDX = [10, 9, 8]
const CHIN_IDX     = [152, 175]

function avgLandmark(landmarks, indices) {
  const n = indices.length
  return {
    x: indices.reduce((s, i) => s + landmarks[i].x, 0) / n,
    y: indices.reduce((s, i) => s + landmarks[i].y, 0) / n,
    z: indices.reduce((s, i) => s + landmarks[i].z, 0) / n,
  }
}

function pitchFromLandmarks(landmarks) {
  const forehead = avgLandmark(landmarks, FOREHEAD_IDX)
  const chin     = avgLandmark(landmarks, CHIN_IDX)
  return Math.atan2(-(forehead.z - chin.z), -(forehead.y - chin.y)) * (180 / Math.PI)
}

function blendshape(categories, name) {
  return categories.find(c => c.categoryName === name)?.score ?? 0
}

function rollingMedian(buf, val) {
  buf.push(val)
  if (buf.length > SMOOTH_WINDOW) buf.shift()
  const s = [...buf].sort((a, b) => a - b)
  return s[Math.floor(s.length / 2)]
}

function clamp01(v) { return Math.min(1, Math.max(0, v)) }

let _lastLog = 0
function debugLog(data) {
  const now = performance.now()
  if (now - _lastLog < 500) return
  _lastLog = now
  console.log(
    `[FocusMonster] pitch=${data.pitch?.toFixed(2)}° norm=${data.pitchNorm?.toFixed(3)}` +
    ` | idle=${(data.idleMs / 1000)?.toFixed(1)}s idleScore=${data.idleScore?.toFixed(3)}` +
    ` | cam=${data.phoneVisible ? (data.phoneConfirmed ? 'CONFIRMED' : 'seen') : 'none'}` +
    ` | score=${data.phoneScore?.toFixed(3)} | ${data.state}`
  )
}

export function useDetection() {
  // ── Public refs ───────────────────────────────────────────────────────────
  const pitch           = ref(null)
  const gazeDown        = ref(null)
  const pitchDelta      = ref(null)
  const gazeDelta       = ref(null)
  const pitchNorm       = ref(null)
  const gazeNorm        = ref(null)
  const phoneScore      = ref(null)
  const idleMs          = ref(0)
  const idleScore       = ref(0)
  const phoneVisible    = ref(false)
  const phoneConfirmed  = ref(false)
  const isCalibrating       = ref(false)
  const calibrationProgress = ref(0)
  const cameraError         = ref(null)
  const isReady             = ref(false)

  // ── Internal — persists across sessions (models never re-loaded) ──────────
  let landmarker     = null
  let objectDetector = null

  // ── Internal — reset each session ────────────────────────────────────────
  let rafId  = null
  let videoEl = null
  let lastObjDetectTime = 0
  let phoneFirstSeen    = null
  let consecutiveMisses = 0
  const pitchBuf = []
  const gazeBuf  = []
  const calPitchSamples = []
  const calGazeSamples  = []
  let calStartTime     = null
  let baselinePitch    = null
  let baselineGazeDown = null

  let lastActivityTime = Date.now()
  function onActivity() { lastActivityTime = Date.now() }
  const IDLE_EVENTS = ['mousemove', 'mousedown', 'keydown', 'scroll', 'touchstart']

  // ── Resets all per-session state (call before each new session) ───────────
  function reset() {
    isCalibrating.value       = true
    calibrationProgress.value = 0
    cameraError.value         = null
    pitch.value = gazeDown.value = pitchDelta.value = gazeDelta.value = null
    pitchNorm.value = gazeNorm.value = phoneScore.value = null
    idleMs.value = 0
    idleScore.value = 0
    phoneVisible.value   = false
    phoneConfirmed.value = false

    pitchBuf.length = 0
    gazeBuf.length  = 0
    calPitchSamples.length = 0
    calGazeSamples.length  = 0
    calStartTime     = null
    baselinePitch    = null
    baselineGazeDown = null
    lastObjDetectTime = 0
    phoneFirstSeen    = null
    consecutiveMisses = 0
    lastActivityTime  = Date.now()
  }

  // ── Start a session (loads models on first call only) ─────────────────────
  async function start(video) {
    videoEl = video
    reset()
    IDLE_EVENTS.forEach(e => window.addEventListener(e, onActivity, { passive: true }))
    try {
      if (!landmarker) {
        const vision = await FilesetResolver.forVisionTasks(WASM_CDN)
        landmarker = await FaceLandmarker.createFromOptions(vision, {
          baseOptions: { modelAssetPath: MODEL_URL, delegate: 'CPU' },
          outputFacialTransformationMatrixes: false,
          outputFaceBlendshapes: true,
          runningMode: 'VIDEO',
          numFaces: 1,
        })
        objectDetector = await ObjectDetector.createFromOptions(vision, {
          baseOptions: { modelAssetPath: OBJECT_MODEL_URL, delegate: 'CPU' },
          runningMode: 'VIDEO',
          scoreThreshold: 0.3,
          categoryAllowlist: ['cell phone'],
        })
      }
      isReady.value = true
      loop()
    } catch (e) {
      cameraError.value = 'Failed to load face detection model: ' + e.message
    }
  }

  // ── Pause rAF without clearing model state ────────────────────────────────
  function pause() {
    if (rafId) cancelAnimationFrame(rafId)
    rafId = null
  }

  // ── Resume rAF after pause ────────────────────────────────────────────────
  function resume() {
    if (!landmarker || rafId) return
    loop()
  }

  // ── Stop session: cancel rAF, remove listeners. Models stay loaded. ───────
  function stop() {
    if (rafId) cancelAnimationFrame(rafId)
    rafId = null
    IDLE_EVENTS.forEach(e => window.removeEventListener(e, onActivity))
    isReady.value = false
  }

  // ── Detection loop ────────────────────────────────────────────────────────
  function loop() {
    if (!landmarker || !videoEl || videoEl.readyState < 2) {
      rafId = requestAnimationFrame(loop)
      return
    }

    const ts = performance.now()
    const results = landmarker.detectForVideo(videoEl, ts)
    const hasLandmarks   = results.faceLandmarks?.length > 0
    const hasBlendshapes = results.faceBlendshapes?.length > 0

    if (!hasLandmarks || !hasBlendshapes) {
      pitch.value = gazeDown.value = pitchDelta.value = gazeDelta.value =
        pitchNorm.value = gazeNorm.value = phoneScore.value = null
      rafId = requestAnimationFrame(loop)
      return
    }

    const rawPitch = pitchFromLandmarks(results.faceLandmarks[0])
    const cats     = results.faceBlendshapes[0].categories
    const rawGaze  = (blendshape(cats, 'eyeLookDownLeft') + blendshape(cats, 'eyeLookDownRight')) / 2

    const smoothPitch = rollingMedian(pitchBuf, rawPitch)
    const smoothGaze  = rollingMedian(gazeBuf,  rawGaze)
    pitch.value    = smoothPitch
    gazeDown.value = smoothGaze

    // ── Calibration phase ─────────────────────────────────────────────────
    if (isCalibrating.value) {
      if (!calStartTime) calStartTime = ts
      const elapsed = ts - calStartTime
      calibrationProgress.value = Math.min(elapsed / CALIBRATION_MS, 1)
      calPitchSamples.push(smoothPitch)
      calGazeSamples.push(smoothGaze)

      if (elapsed >= CALIBRATION_MS) {
        const sortP = [...calPitchSamples].sort((a, b) => a - b)
        const sortG = [...calGazeSamples].sort((a, b) => a - b)
        baselinePitch    = sortP[Math.floor(sortP.length / 2)]
        baselineGazeDown = sortG[Math.floor(sortG.length / 2)]
        isCalibrating.value = false
        console.log(`[FocusMonster] Calibration done — baseline pitch=${baselinePitch.toFixed(2)}° gaze=${baselineGazeDown.toFixed(3)}`)
      }

      phoneScore.value = null
      rafId = requestAnimationFrame(loop)
      return
    }

    // ── Delta + normalise ─────────────────────────────────────────────────
    const dPitch = smoothPitch - baselinePitch
    const dGaze  = smoothGaze  - baselineGazeDown
    const pNorm  = clamp01(dPitch / 30)
    const gNorm  = clamp01(dGaze  / 0.30)

    pitchDelta.value = dPitch
    gazeDelta.value  = dGaze
    pitchNorm.value  = pNorm
    gazeNorm.value   = gNorm

    // ── Idle score ────────────────────────────────────────────────────────
    const rawIdleMs    = Date.now() - lastActivityTime
    const iScore       = clamp01((rawIdleMs - 3000) / 7000)
    const activityGate = clamp01(rawIdleMs / 3000)
    idleMs.value    = rawIdleMs
    idleScore.value = iScore

    // ── Combined score ────────────────────────────────────────────────────
    phoneScore.value = clamp01(0.75 * pNorm * activityGate + 0.25 * iScore)

    // ── Phone object detection (throttled) ───────────────────────────────
    if (objectDetector && ts - lastObjDetectTime >= PHONE_DETECT_INTERVAL_MS) {
      lastObjDetectTime = ts
      const objRes  = objectDetector.detectForVideo(videoEl, ts)
      const hasPhone = objRes.detections?.some(d =>
        d.categories?.some(c => c.categoryName === 'cell phone')
      )
      if (hasPhone) {
        consecutiveMisses = 0
        phoneVisible.value = true
        if (phoneFirstSeen === null) phoneFirstSeen = ts
        phoneConfirmed.value = (ts - phoneFirstSeen) >= PHONE_CONFIRM_MS
      } else {
        consecutiveMisses++
        if (consecutiveMisses >= PHONE_MISS_TOLERANCE) {
          phoneVisible.value   = false
          phoneConfirmed.value = false
          phoneFirstSeen       = null
          consecutiveMisses    = 0
        }
      }
    }

    debugLog({
      pitch: smoothPitch, pitchNorm: pNorm,
      idleMs: rawIdleMs, idleScore: iScore,
      phoneVisible: phoneVisible.value, phoneConfirmed: phoneConfirmed.value,
      phoneScore: phoneScore.value,
      state: 'active',
    })

    rafId = requestAnimationFrame(loop)
  }

  onUnmounted(stop)

  return {
    pitch, gazeDown, phoneScore,
    pitchDelta, gazeDelta, pitchNorm, gazeNorm,
    idleMs, idleScore,
    phoneVisible, phoneConfirmed,
    isCalibrating, calibrationProgress,
    cameraError, isReady,
    start, stop, pause, resume,
  }
}
