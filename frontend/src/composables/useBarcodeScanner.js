import { nextTick, onBeforeUnmount, ref } from 'vue'

const NATIVE_DETECTOR_FORMATS = [
  'ean_13',
  'ean_8',
  'code_128',
  'upc_a',
  'upc_e',
  'itf',
  'qr_code',
]

const ZXING_FORMATS = [
  'EAN13',
  'EAN8',
  'Code128',
  'UPCA',
  'UPCE',
  'ITF',
  'QRCode',
]

const ZXING_LIVE_OPTIONS = {
  formats: ZXING_FORMATS,
  tryHarder: true,
  tryRotate: true,
  tryInvert: true,
  tryDownscale: true,
  maxNumberOfSymbols: 4,
  minLineCount: 2,
}

const ZXING_STILL_OPTIONS = {
  formats: ZXING_FORMATS,
  tryHarder: true,
  tryRotate: true,
  tryInvert: true,
  tryDownscale: true,
  maxNumberOfSymbols: 6,
  minLineCount: 1,
}

let zxingModulePromise = null

async function loadZxingReader() {
  if (!zxingModulePromise) {
    zxingModulePromise = Promise.all([
      import('zxing-wasm/reader'),
      import('zxing-wasm/reader/zxing_reader.wasm?url'),
    ])
      .then(async ([readerMod, wasmAsset]) => {
        const wasmUrl = wasmAsset?.default || wasmAsset
        await readerMod.prepareZXingModule({
          overrides: {
            locateFile: (path, prefix) => (path.endsWith('.wasm') ? wasmUrl : `${prefix}${path}`),
          },
          fireImmediately: true,
        })
        return readerMod
      })
      .catch((err) => {
        zxingModulePromise = null
        throw err
      })
  }
  return zxingModulePromise
}

function scoreCandidate(text, format) {
  const cleaned = String(text || '').trim()
  if (!cleaned) return -1
  const fmt = String(format || '').toLowerCase()
  const isRetail =
    fmt.includes('ean13') ||
    fmt.includes('ean_13') ||
    fmt.includes('ean8') ||
    fmt.includes('ean_8') ||
    fmt.includes('upc')

  // Highest priority: China 69-prefixed 13-digit EAN-13 medicine box barcode
  if (/^69\d{11}$/.test(cleaned)) return 100
  if (isRetail && /^\d{8,14}$/.test(cleaned)) return 90
  if (/^\d{13}$/.test(cleaned)) return 85
  if (/^\d{8,24}$/.test(cleaned)) return 70
  if (/^https?:\/\//i.test(cleaned)) return 20
  return 50
}

function pickBestBarcode(candidates) {
  if (!Array.isArray(candidates) || candidates.length === 0) return null
  let best = null
  let bestScore = -1
  for (const item of candidates) {
    const text = String(item?.text ?? item?.rawValue ?? '').trim()
    if (!text) continue
    if (item?.isValid === false) continue
    const score = scoreCandidate(text, item?.format)
    if (score > bestScore) {
      bestScore = score
      best = text
    }
  }
  return best
}

function buildZoomOptions(minZoom, maxZoom) {
  const presets = [1, 1.5, 2, 3].filter((v) => v >= minZoom - 0.01 && v <= maxZoom + 0.01)
  if (presets.length <= 1) return []
  return presets
}

/**
 * Full-HD dual-engine mobile/desktop barcode scanner composable:
 * - Uses native getUserMedia directly (no 260px CSS downsampling) with continuous autofocus,
 *   optional 1x/1.5x/2x/3x zoom, torch toggle, and tap-to-refocus.
 * - Auto-scans live frames using hardware BarcodeDetector (when available) + offline bundled
 *   ZXing-C++ WebAssembly (zxing-wasm) with full-resolution center ROI, 90°/270° rotation,
 *   and contrast-enhanced fallback.
 */
export function useBarcodeScanner(options = {}) {
  const {
    readerId = 'medbox-barcode-reader',
    onDecoded,
    onBeforeStart,
  } = options

  const videoRef = ref(null)
  const scannerActive = ref(false)
  const scannerStarting = ref(false)
  const barcodeDecoding = ref(false)
  const scannerResolution = ref('')
  const scannerEngine = ref('ZXing-WASM')
  const cameraError = ref('')
  const availableCameras = ref([])
  const selectedCameraId = ref('')

  const zoomSupported = ref(false)
  const zoomLevel = ref(1)
  const zoomOptions = ref([])
  const torchSupported = ref(false)
  const torchEnabled = ref(false)

  let activeStream = null
  let activeTrack = null
  let scanLoopTimer = null
  let resolutionTimer = null
  let handlingDecode = false
  let scanRunToken = 0
  let frameCounter = 0
  let nativeDetector = null
  let nativeDetectorBroken = false
  let workCanvas = null
  let workCtx = null

  function clearError() {
    cameraError.value = ''
  }

  function ensureWorkCanvas(width, height) {
    if (!workCanvas) {
      workCanvas = document.createElement('canvas')
      workCtx = workCanvas.getContext('2d', { willReadFrequently: true })
    }
    if (workCanvas.width !== width || workCanvas.height !== height) {
      workCanvas.width = width
      workCanvas.height = height
    }
    return { canvas: workCanvas, ctx: workCtx }
  }

  function getActiveVideoEl() {
    if (videoRef.value) return videoRef.value
    if (typeof document !== 'undefined') {
      return document.querySelector(`#${readerId} video`)
    }
    return null
  }

  function initNativeDetector() {
    if (nativeDetectorBroken || nativeDetector) return nativeDetector
    if (typeof window === 'undefined' || !('BarcodeDetector' in window)) return null
    try {
      nativeDetector = new window.BarcodeDetector({ formats: NATIVE_DETECTOR_FORMATS })
      return nativeDetector
    } catch {
      nativeDetectorBroken = true
      return null
    }
  }

  async function refreshCameraDevices(currentDeviceId = '') {
    if (typeof navigator === 'undefined' || !navigator.mediaDevices?.enumerateDevices) return
    try {
      const devices = await navigator.mediaDevices.enumerateDevices()
      const videoInputs = devices
        .filter((d) => d.kind === 'videoinput')
        .map((d, idx) => ({
          id: d.deviceId,
          label: d.label || `摄像头 ${idx + 1}`,
        }))
      availableCameras.value = videoInputs
      if (currentDeviceId && videoInputs.some((d) => d.id === currentDeviceId)) {
        selectedCameraId.value = currentDeviceId
      } else if (!selectedCameraId.value && videoInputs.length > 0) {
        const rear = videoInputs.find((d) => /back|rear|environment|后/i.test(d.label || ''))
        selectedCameraId.value = rear ? rear.id : videoInputs[0].id
      }
    } catch {
      // Non-fatal: device listing is optional
    }
  }

  async function configureTrackCapabilities(track) {
    zoomSupported.value = false
    zoomLevel.value = 1
    zoomOptions.value = []
    torchSupported.value = false
    torchEnabled.value = false

    if (!track || typeof track.getCapabilities !== 'function') return
    try {
      const caps = track.getCapabilities() || {}
      const advanced = []

      if (Array.isArray(caps.focusMode) && caps.focusMode.includes('continuous')) {
        advanced.push({ focusMode: 'continuous' })
      }
      if (caps.zoom && typeof caps.zoom.min === 'number' && typeof caps.zoom.max === 'number') {
        const presets = buildZoomOptions(caps.zoom.min, caps.zoom.max)
        if (presets.length > 1) {
          zoomSupported.value = true
          zoomOptions.value = presets
          const settings = typeof track.getSettings === 'function' ? track.getSettings() : {}
          zoomLevel.value =
            typeof settings.zoom === 'number' && Number.isFinite(settings.zoom)
              ? Number(settings.zoom.toFixed(1))
              : presets[0]
        }
      }
      if (caps.torch === true) {
        torchSupported.value = true
      }

      if (advanced.length > 0 && typeof track.applyConstraints === 'function') {
        await track.applyConstraints({ advanced }).catch(() => {})
      }
    } catch {
      // Ignore unsupported capability queries on older browsers
    }
  }

  async function setZoom(level) {
    const next = Number(level)
    if (!activeTrack || !zoomSupported.value || !Number.isFinite(next)) return
    try {
      await activeTrack.applyConstraints({ advanced: [{ zoom: next }] })
      zoomLevel.value = next
    } catch {
      // Ignore if device rejects zoom value
    }
  }

  async function toggleTorch() {
    if (!activeTrack || !torchSupported.value) return
    const next = !torchEnabled.value
    try {
      await activeTrack.applyConstraints({ advanced: [{ torch: next }] })
      torchEnabled.value = next
    } catch {
      torchEnabled.value = false
    }
  }

  async function triggerRefocus() {
    if (!activeTrack || typeof activeTrack.getCapabilities !== 'function') return
    try {
      const caps = activeTrack.getCapabilities() || {}
      if (Array.isArray(caps.focusMode)) {
        if (caps.focusMode.includes('single-shot')) {
          await activeTrack.applyConstraints({ advanced: [{ focusMode: 'single-shot' }] }).catch(() => {})
        }
        if (caps.focusMode.includes('continuous')) {
          setTimeout(() => {
            activeTrack?.applyConstraints({ advanced: [{ focusMode: 'continuous' }] }).catch(() => {})
          }, 250)
        }
      }
    } catch {
      // Ignore unsupported focus trigger
    }
  }

  async function stopScanner() {
    scanRunToken++
    if (scanLoopTimer) {
      clearTimeout(scanLoopTimer)
      scanLoopTimer = null
    }
    if (resolutionTimer) {
      clearTimeout(resolutionTimer)
      resolutionTimer = null
    }

    if (activeTrack && torchEnabled.value) {
      try {
        await activeTrack.applyConstraints({ advanced: [{ torch: false }] })
      } catch {
        // Ignore torch shutdown errors
      }
    }

    const stream = activeStream
    activeStream = null
    activeTrack = null
    scannerActive.value = false
    scannerResolution.value = ''
    zoomSupported.value = false
    zoomOptions.value = []
    torchSupported.value = false
    torchEnabled.value = false

    if (stream && typeof stream.getTracks === 'function') {
      stream.getTracks().forEach((track) => {
        try {
          track.stop()
        } catch {
          // Ignore track stop errors
        }
      })
    }

    const videoEl = getActiveVideoEl()
    if (videoEl) {
      const existing = videoEl.srcObject
      if (existing && existing !== stream && typeof existing.getTracks === 'function') {
        existing.getTracks().forEach((track) => track.stop())
      }
      videoEl.srcObject = null
    }
  }

  async function handleDecodedText(decodedText) {
    const code = String(decodedText || '').trim()
    if (!code || handlingDecode) return null
    handlingDecode = true
    try {
      if (typeof navigator !== 'undefined' && typeof navigator.vibrate === 'function') {
        try {
          navigator.vibrate(60)
        } catch {
          // Ignore vibration permission denial
        }
      }
      await stopScanner()
      if (typeof onDecoded === 'function') {
        await onDecoded(code)
      }
      return code
    } finally {
      handlingDecode = false
    }
  }

  function applyContrastStretch(imageData) {
    const d = imageData.data
    for (let i = 0; i < d.length; i += 4) {
      const g = 0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2]
      const enhanced = g > 140 ? Math.min(255, g * 1.18) : Math.max(0, g * 0.72)
      d[i] = d[i + 1] = d[i + 2] = enhanced
    }
    return imageData
  }

  function extractVideoImageData(video, mode = 'center') {
    const vw = video.videoWidth
    const vh = video.videoHeight
    if (!vw || !vh) return null

    let sx = 0
    let sy = 0
    let sw = vw
    let sh = vh
    let flipX = false
    let enhance = false

    if (mode === 'center' || mode === 'center-enhanced' || mode === 'center-flipped') {
      // High-res center scan band: preserves 1:1 native pixels for crisp 1D EAN-13 bars
      sw = Math.max(200, Math.round(vw * 0.92))
      sh = Math.max(160, Math.round(vh * 0.64))
      sx = Math.round((vw - sw) / 2)
      sy = Math.round((vh - sh) / 2)
      enhance = mode === 'center-enhanced'
      flipX = mode === 'center-flipped'
    }

    const maxDim = 1280
    const scale = Math.min(1, maxDim / Math.max(sw, sh))
    const dw = Math.max(1, Math.round(sw * scale))
    const dh = Math.max(1, Math.round(sh * scale))

    const { ctx } = ensureWorkCanvas(dw, dh)
    ctx.save()
    if (flipX) {
      ctx.translate(dw, 0)
      ctx.scale(-1, 1)
    }
    ctx.drawImage(video, sx, sy, sw, sh, 0, 0, dw, dh)
    ctx.restore()

    const imgData = ctx.getImageData(0, 0, dw, dh)
    return enhance ? applyContrastStretch(imgData) : imgData
  }

  async function detectWithNative(source) {
    const detector = initNativeDetector()
    if (!detector) return null
    try {
      const hits = await detector.detect(source)
      return pickBestBarcode(hits)
    } catch {
      nativeDetectorBroken = true
      return null
    }
  }

  async function detectImageDataWithZxing(imageData, opts = ZXING_LIVE_OPTIONS) {
    if (!imageData) return null
    const { readBarcodes } = await loadZxingReader()
    const results = await readBarcodes(imageData, opts)
    return pickBestBarcode(results)
  }

  function scheduleNextScan(token, delayMs = 90) {
    if (token !== scanRunToken || !scannerActive.value) return
    scanLoopTimer = setTimeout(() => {
      runLiveScanTick(token)
    }, delayMs)
  }

  async function runLiveScanTick(token) {
    if (token !== scanRunToken || !scannerActive.value || handlingDecode) return

    const video = getActiveVideoEl()
    if (!video || video.readyState < 2 || !video.videoWidth || !video.videoHeight) {
      scheduleNextScan(token, 120)
      return
    }

    if (!scannerResolution.value) {
      scannerResolution.value = `${video.videoWidth}×${video.videoHeight}`
    }

    const tickStart = performance.now()
    let code = null

    try {
      // 1. Hardware native BarcodeDetector directly on full-res video (zero copy)
      code = await detectWithNative(video)

      // 2. Full-resolution ZXing-C++ WASM (handles 1D EAN-13, 90° vertical rotation, glare & no-GMS phones)
      if (!code && token === scanRunToken) {
        const mod = frameCounter % 6
        const mode =
          mod === 2 || mod === 5
            ? 'full'
            : mod === 3
              ? 'center-enhanced'
              : mod === 4
                ? 'center-flipped'
                : 'center'
        frameCounter++

        const imageData = extractVideoImageData(video, mode)
        code = await detectImageDataWithZxing(imageData, ZXING_LIVE_OPTIONS)
      }
    } catch {
      // Ignore transient per-frame decode errors
    }

    if (token !== scanRunToken || !scannerActive.value) return

    if (code) {
      await handleDecodedText(code)
      return
    }

    // Adaptive cadence: keep CPU cool while scanning 7-10 FPS on mobile
    const elapsed = performance.now() - tickStart
    const nextDelay = Math.max(60, Math.min(180, 120 - elapsed))
    scheduleNextScan(token, nextDelay)
  }

  async function openCameraStream(explicitDeviceId = '') {
    const constraintList = []
    if (explicitDeviceId) {
      constraintList.push({
        video: {
          deviceId: { exact: explicitDeviceId },
          width: { ideal: 1920, min: 640 },
          height: { ideal: 1080, min: 480 },
        },
        audio: false,
      })
      constraintList.push({
        video: { deviceId: { exact: explicitDeviceId } },
        audio: false,
      })
    } else {
      // Prefer facingMode environment so multi-lens phones pick primary autofocus rear camera
      constraintList.push({
        video: {
          facingMode: { ideal: 'environment' },
          width: { ideal: 1920, min: 640 },
          height: { ideal: 1080, min: 480 },
        },
        audio: false,
      })
      constraintList.push({
        video: { facingMode: 'environment' },
        audio: false,
      })
      constraintList.push({ video: true, audio: false })
    }

    let lastErr = null
    for (const constraints of constraintList) {
      try {
        return await navigator.mediaDevices.getUserMedia(constraints)
      } catch (err) {
        lastErr = err
        if (err?.name === 'NotAllowedError' || err?.name === 'PermissionDeniedError') {
          throw err
        }
      }
    }
    throw lastErr || new Error('无法访问摄像头')
  }

  async function startScanner(explicitDeviceId = '') {
    const targetDeviceId = typeof explicitDeviceId === 'string' ? explicitDeviceId.trim() : ''
    if (scannerActive.value || scannerStarting.value) return false
    cameraError.value = ''
    scannerStarting.value = true

    if (typeof onBeforeStart === 'function') {
      await onBeforeStart()
    }

    if (typeof navigator === 'undefined' || !navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      cameraError.value =
        '当前浏览器不支持摄像头访问（请使用 Chrome/Edge/系统浏览器并通过 localhost 或 HTTPS 打开），也可直接使用下方条码输入或快捷演示条码。'
      scannerStarting.value = false
      return false
    }

    try {
      // Preload offline ZXing-WASM in parallel with camera startup
      const zxingReadyPromise = loadZxingReader()
      const stream = await openCameraStream(targetDeviceId)
      await zxingReadyPromise

      activeStream = stream
      const tracks = stream.getVideoTracks()
      activeTrack = tracks[0] || null

      const currentDeviceId = activeTrack?.getSettings?.()?.deviceId || targetDeviceId || ''
      await refreshCameraDevices(currentDeviceId)

      scannerActive.value = true
      frameCounter = 0
      scannerEngine.value = initNativeDetector() ? '原生 + ZXing-WASM' : 'ZXing-WASM 高清'
      await nextTick()

      const videoEl = getActiveVideoEl()
      if (!videoEl) {
        await stopScanner()
        return false
      }

      videoEl.srcObject = stream
      videoEl.setAttribute('playsinline', 'true')
      videoEl.muted = true
      await videoEl.play().catch(() => {})

      await configureTrackCapabilities(activeTrack)

      const token = ++scanRunToken
      resolutionTimer = setTimeout(() => {
        if (videoEl.videoWidth && videoEl.videoHeight) {
          scannerResolution.value = `${videoEl.videoWidth}×${videoEl.videoHeight}`
        }
      }, 350)

      scheduleNextScan(token, 120)
      return true
    } catch (err) {
      await stopScanner()
      const reason =
        err?.name === 'NotAllowedError'
          ? '摄像头权限被拒绝，请在浏览器地址栏允许摄像头权限'
          : err?.name === 'NotFoundError'
            ? '未检测到可用摄像头'
            : err?.message || '设备被占用或浏览器不支持'
      cameraError.value = `无法开启摄像头（${reason}），也可改用下方手动输入或上传条码照片识别。`
      return false
    } finally {
      scannerStarting.value = false
    }
  }

  async function switchCamera(deviceId) {
    selectedCameraId.value = deviceId || ''
    if (!scannerActive.value) return
    await stopScanner()
    await startScanner(selectedCameraId.value)
  }

  async function captureAndDecode() {
    if (barcodeDecoding.value) return { code: null, reason: 'busy' }
    const video = getActiveVideoEl()
    if (!video || !video.videoWidth) {
      return {
        code: null,
        reason: 'not_ready',
        message: '摄像头画面尚未就绪，请稍候再试',
      }
    }

    barcodeDecoding.value = true
    try {
      let code = await detectWithNative(video)
      const modes = ['center', 'full', 'center-enhanced', 'center-flipped']
      for (const mode of modes) {
        if (code) break
        const imgData = extractVideoImageData(video, mode)
        code = await detectImageDataWithZxing(imgData, ZXING_STILL_OPTIONS)
      }

      if (code) {
        const cleaned = await handleDecodedText(code)
        return { code: cleaned, reason: 'ok' }
      }
      return {
        code: null,
        reason: 'not_found',
        message:
          '当前画面仍未识别到清晰条码，可点上方「1.5× / 2×」放大对准条码并保持 20～30cm，或点「上传条码照片识别」',
      }
    } finally {
      barcodeDecoding.value = false
    }
  }

  async function decodeImageFile(file) {
    if (!file || barcodeDecoding.value) return { code: null, reason: 'invalid' }
    barcodeDecoding.value = true
    try {
      let code = null

      // 1. Primary: offline ZXing-C++ WASM directly on image file Blob (supports EXIF rotation + high-res)
      try {
        const { readBarcodes } = await loadZxingReader()
        const results = await readBarcodes(file, ZXING_STILL_OPTIONS)
        code = pickBestBarcode(results)
      } catch {
        // Fall through to canvas / native detector
      }

      // 2. Fallback: native BarcodeDetector or contrast-enhanced canvas decode
      if (!code && typeof createImageBitmap === 'function') {
        try {
          const bitmap = await createImageBitmap(file)
          try {
            code = await detectWithNative(bitmap)
            if (!code) {
              const maxDim = 1600
              const scale = Math.min(1, maxDim / Math.max(bitmap.width, bitmap.height))
              const dw = Math.max(1, Math.round(bitmap.width * scale))
              const dh = Math.max(1, Math.round(bitmap.height * scale))
              const { ctx } = ensureWorkCanvas(dw, dh)
              ctx.drawImage(bitmap, 0, 0, dw, dh)
              const enhanced = applyContrastStretch(ctx.getImageData(0, 0, dw, dh))
              code = await detectImageDataWithZxing(enhanced, ZXING_STILL_OPTIONS)
            }
          } finally {
            if (typeof bitmap.close === 'function') bitmap.close()
          }
        } catch {
          // Ignore decode failure
        }
      }

      if (code) {
        const cleaned = await handleDecodedText(code)
        return { code: cleaned, reason: 'ok' }
      }
      return {
        code: null,
        reason: 'not_found',
        message: '照片中未识别到条形码，请确保条码清晰无反光后再上传',
      }
    } finally {
      barcodeDecoding.value = false
    }
  }

  onBeforeUnmount(() => {
    stopScanner()
  })

  return {
    readerId,
    videoRef,
    scannerActive,
    scannerStarting,
    barcodeDecoding,
    scannerResolution,
    scannerEngine,
    cameraError,
    availableCameras,
    selectedCameraId,
    zoomSupported,
    zoomLevel,
    zoomOptions,
    torchSupported,
    torchEnabled,
    setZoom,
    toggleTorch,
    triggerRefocus,
    startScanner,
    stopScanner,
    switchCamera,
    captureAndDecode,
    decodeImageFile,
    clearError,
  }
}
