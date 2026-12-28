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

let html5QrcodeModulePromise = null

async function loadHtml5QrcodeModule() {
  if (!html5QrcodeModulePromise) {
    html5QrcodeModulePromise = import('html5-qrcode').catch((err) => {
      html5QrcodeModulePromise = null
      throw err
    })
  }
  const mod = await html5QrcodeModulePromise
  const Html5Qrcode = mod.Html5Qrcode
  const F = mod.Html5QrcodeSupportedFormats
  const formatsToSupport = F
    ? [
        F.EAN_13,
        F.EAN_8,
        F.CODE_128,
        F.UPC_A,
        F.UPC_E,
        F.ITF,
        F.QR_CODE,
      ].filter((value) => value !== undefined)
    : undefined
  return { Html5Qrcode, formatsToSupport }
}

/**
 * Composable encapsulating html5-qrcode live camera scanning,
 * high-contrast + un-mirrored canvas snapshot fallback ("截图强力识别"),
 * and uploaded photo decoding ("上传条码照片识别").
 */
export function useBarcodeScanner(options = {}) {
  const {
    readerId = 'medbox-barcode-reader',
    onDecoded,
    onBeforeStart,
  } = options

  const scannerActive = ref(false)
  const scannerStarting = ref(false)
  const barcodeDecoding = ref(false)
  const scannerResolution = ref('')
  const cameraError = ref('')
  const availableCameras = ref([])
  const selectedCameraId = ref('')

  let html5QrCodeInstance = null
  let resolutionTimer = null
  let handlingDecode = false

  function clearError() {
    cameraError.value = ''
  }

  async function stopScanner() {
    if (resolutionTimer) {
      clearTimeout(resolutionTimer)
      resolutionTimer = null
    }
    const inst = html5QrCodeInstance
    html5QrCodeInstance = null
    scannerActive.value = false
    scannerResolution.value = ''
    if (inst) {
      try {
        await inst.stop()
      } catch {
        // Ignore if already stopped
      }
      try {
        inst.clear()
      } catch {
        // Ignore if DOM already unmounted
      }
    }
    if (typeof document !== 'undefined') {
      const videoEl = document.querySelector(`#${readerId} video`)
      const stream = videoEl?.srcObject
      if (stream && typeof stream.getTracks === 'function') {
        stream.getTracks().forEach((track) => track.stop())
      }
      if (videoEl) {
        videoEl.srcObject = null
      }
    }
  }

  async function handleDecodedText(decodedText) {
    const code = String(decodedText || '').trim()
    if (!code || handlingDecode) return null
    handlingDecode = true
    try {
      await stopScanner()
      if (typeof onDecoded === 'function') {
        await onDecoded(code)
      }
      return code
    } finally {
      handlingDecode = false
    }
  }

  async function decodeFileWithHtml5Qrcode(file) {
    const { Html5Qrcode, formatsToSupport } = await loadHtml5QrcodeModule()
    const tempId = `${readerId}-temp-decoder`
    let tempEl = document.getElementById(tempId)
    let created = false
    if (!tempEl) {
      tempEl = document.createElement('div')
      tempEl.id = tempId
      tempEl.style.display = 'none'
      document.body.appendChild(tempEl)
      created = true
    }

    const scanner = new Html5Qrcode(tempId, {
      ...(formatsToSupport ? { formatsToSupport } : {}),
      experimentalFeatures: { useBarCodeDetectorIfSupported: true },
      verbose: false,
    })

    try {
      return await scanner.scanFile(file, false)
    } catch {
      return null
    } finally {
      try {
        scanner.clear()
      } catch {
        // Ignore cleanup errors
      }
      if (created && tempEl.parentNode) {
        tempEl.parentNode.removeChild(tempEl)
      }
    }
  }

  async function decodeCanvasWithFallbacks(canvas) {
    // 1. Prefer hardware-accelerated native BarcodeDetector for 1D EAN-13 barcodes
    if (typeof window !== 'undefined' && 'BarcodeDetector' in window) {
      try {
        const detector = new window.BarcodeDetector({
          formats: NATIVE_DETECTOR_FORMATS,
        })
        const hits = await detector.detect(canvas)
        if (hits && hits.length && hits[0].rawValue) {
          return hits[0].rawValue
        }
      } catch {
        // Fall through to html5-qrcode
      }
    }

    // 2. Fallback to Html5Qrcode.scanFile on canvas JPEG blob
    const blob = await new Promise((resolve) => canvas.toBlob(resolve, 'image/jpeg', 0.95))
    if (!blob) return null
    const file = new File([blob], 'barcode_frame.jpg', { type: 'image/jpeg' })
    return decodeFileWithHtml5Qrcode(file)
  }

  function buildEnhancedCanvas(video, flipX = false) {
    const canvas = document.createElement('canvas')
    canvas.width = video.videoWidth
    canvas.height = video.videoHeight
    const ctx = canvas.getContext('2d')
    if (flipX) {
      ctx.translate(canvas.width, 0)
      ctx.scale(-1, 1)
    }
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height)

    // High-contrast grayscale stretch helps 1D medicine box barcodes under indoor lighting
    const img = ctx.getImageData(0, 0, canvas.width, canvas.height)
    const d = img.data
    for (let i = 0; i < d.length; i += 4) {
      const g = 0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2]
      const enhanced = g > 140 ? Math.min(255, g * 1.15) : Math.max(0, g * 0.78)
      d[i] = d[i + 1] = d[i + 2] = enhanced
    }
    ctx.putImageData(img, 0, 0)
    return canvas
  }

  async function startScanner() {
    if (scannerActive.value || scannerStarting.value) return false
    cameraError.value = ''
    scannerStarting.value = true

    if (typeof onBeforeStart === 'function') {
      await onBeforeStart()
    }

    if (typeof navigator === 'undefined' || !navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      cameraError.value =
        '当前浏览器不支持摄像头访问（请使用 Chrome/Edge 并通过 localhost 或 HTTPS 打开），也可直接使用下方条码输入或快捷演示条码。'
      scannerStarting.value = false
      return false
    }

    try {
      const { Html5Qrcode, formatsToSupport } = await loadHtml5QrcodeModule()
      const devices = await Html5Qrcode.getCameras()
      availableCameras.value = devices || []
      if (!availableCameras.value.length) {
        cameraError.value =
          '未检测到可用摄像头，请确认设备已连接摄像头，或使用下方手动/快捷条码识别。'
        return false
      }

      if (!selectedCameraId.value) {
        const rear = availableCameras.value.find((d) =>
          /back|rear|environment|后/i.test(d.label || ''),
        )
        selectedCameraId.value = rear ? rear.id : availableCameras.value[0].id
      }

      scannerActive.value = true
      await nextTick()

      const readerEl = document.getElementById(readerId)
      if (!readerEl) {
        scannerActive.value = false
        return false
      }

      const inst = new Html5Qrcode(readerId, {
        ...(formatsToSupport ? { formatsToSupport } : {}),
        experimentalFeatures: { useBarCodeDetectorIfSupported: true },
        verbose: false,
      })
      html5QrCodeInstance = inst

      await inst.start(
        selectedCameraId.value || { facingMode: 'environment' },
        {
          fps: 15,
          qrbox: (vw, vh) => ({
            width: Math.max(220, Math.floor(vw * 0.88)),
            height: Math.max(120, Math.floor(vh * 0.55)),
          }),
          videoConstraints: {
            ...(selectedCameraId.value
              ? { deviceId: { exact: selectedCameraId.value } }
              : { facingMode: 'environment' }),
            width: { ideal: 1280 },
            height: { ideal: 720 },
          },
        },
        async (decodedText) => {
          await handleDecodedText(decodedText)
        },
        () => {
          // Ignore per-frame decode misses
        },
      )

      const videoEl = document.querySelector(`#${readerId} video`)
      if (videoEl) {
        resolutionTimer = setTimeout(() => {
          if (videoEl.videoWidth && videoEl.videoHeight) {
            scannerResolution.value = `${videoEl.videoWidth}×${videoEl.videoHeight}`
          }
        }, 400)
      }
      return true
    } catch (err) {
      await stopScanner()
      cameraError.value = `无法开启摄像头（${err?.message || '权限被拒绝或设备被占用'}），请允许浏览器使用摄像头或改用下方手动/快捷条码识别。`
      return false
    } finally {
      scannerStarting.value = false
    }
  }

  async function captureAndDecode() {
    if (barcodeDecoding.value) return { code: null, reason: 'busy' }
    const video = document.querySelector(`#${readerId} video`)
    if (!video || !video.videoWidth) {
      return {
        code: null,
        reason: 'not_ready',
        message: '摄像头画面尚未就绪，请稍候再试',
      }
    }

    barcodeDecoding.value = true
    try {
      // Try normal high-contrast frame first, then horizontally un-mirrored frame for laptop webcams
      const normalCanvas = buildEnhancedCanvas(video, false)
      let code = await decodeCanvasWithFallbacks(normalCanvas)
      if (!code) {
        const flippedCanvas = buildEnhancedCanvas(video, true)
        code = await decodeCanvasWithFallbacks(flippedCanvas)
      }
      if (code) {
        const cleaned = await handleDecodedText(code)
        return { code: cleaned, reason: 'ok' }
      }
      return {
        code: null,
        reason: 'not_found',
        message:
          '当前画面仍未识别到清晰条码，请拉开至 20～30cm 对准光线处重试，或点「上传条码照片识别」',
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
      if (typeof window !== 'undefined' && 'BarcodeDetector' in window && typeof createImageBitmap === 'function') {
        try {
          const bitmap = await createImageBitmap(file)
          const detector = new window.BarcodeDetector({
            formats: NATIVE_DETECTOR_FORMATS,
          })
          const hits = await detector.detect(bitmap)
          if (typeof bitmap.close === 'function') bitmap.close()
          if (hits && hits.length && hits[0].rawValue) {
            code = hits[0].rawValue
          }
        } catch {
          // Fallback below
        }
      }
      if (!code) {
        code = await decodeFileWithHtml5Qrcode(file)
      }
      if (code) {
        const cleaned = await handleDecodedText(code)
        return { code: cleaned, reason: 'ok' }
      }
      return {
        code: null,
        reason: 'not_found',
        message: '照片中未识别到条形码，请确保条码横平竖直、清晰无反光后再上传',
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
    scannerActive,
    scannerStarting,
    barcodeDecoding,
    scannerResolution,
    cameraError,
    availableCameras,
    selectedCameraId,
    startScanner,
    stopScanner,
    captureAndDecode,
    decodeImageFile,
    clearError,
  }
}
