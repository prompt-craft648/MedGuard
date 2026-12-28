import { nextTick, onBeforeUnmount, ref } from 'vue'

/**
 * Composable encapsulating live rear-camera getUserMedia preview
 * and canvas JPEG snapshot capture for medicine box OCR upload.
 */
export function useOcrCamera(options = {}) {
  const { onBeforeStart, onCaptured } = options

  const ocrCameraActive = ref(false)
  const ocrCameraError = ref('')
  const videoRef = ref(null)
  const canvasRef = ref(null)
  const capturedFile = ref(null)
  const previewUrl = ref('')

  let mediaStream = null

  function clearError() {
    ocrCameraError.value = ''
  }

  function revokePreview() {
    if (previewUrl.value) {
      URL.revokeObjectURL(previewUrl.value)
      previewUrl.value = ''
    }
  }

  function clearCapture() {
    revokePreview()
    capturedFile.value = null
    ocrCameraError.value = ''
  }

  function setUploadedFile(file) {
    revokePreview()
    capturedFile.value = file || null
    if (file) {
      previewUrl.value = URL.createObjectURL(file)
    }
  }

  async function stopCamera() {
    if (mediaStream) {
      mediaStream.getTracks().forEach((track) => track.stop())
      mediaStream = null
    }
    if (videoRef.value) {
      videoRef.value.srcObject = null
    }
    ocrCameraActive.value = false
  }

  async function startCamera() {
    ocrCameraError.value = ''
    if (typeof onBeforeStart === 'function') {
      await onBeforeStart()
    }

    if (typeof navigator === 'undefined' || !navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      ocrCameraError.value = '当前浏览器不支持摄像头拍照，请使用下方“药盒照片”上传文件。'
      return false
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: 'environment' } },
        audio: false,
      })
      mediaStream = stream
      ocrCameraActive.value = true
      await nextTick()
      if (videoRef.value) {
        videoRef.value.srcObject = stream
      }
      return true
    } catch (err) {
      await stopCamera()
      ocrCameraError.value = `无法开启摄像头拍照（${err?.message || '权限被拒绝或无可用设备'}），可改用下方上传照片。`
      return false
    }
  }

  function capturePhoto() {
    return new Promise((resolve) => {
      const video = videoRef.value
      const canvas = canvasRef.value || document.createElement('canvas')
      if (!video || !video.videoWidth) {
        resolve({
          file: null,
          previewUrl: '',
          reason: 'not_ready',
          message: '摄像头画面尚未就绪，请稍候再拍',
        })
        return
      }

      canvas.width = video.videoWidth
      canvas.height = video.videoHeight
      const ctx = canvas.getContext('2d')
      ctx.drawImage(video, 0, 0, canvas.width, canvas.height)

      canvas.toBlob(
        async (blob) => {
          if (!blob) {
            resolve({
              file: null,
              previewUrl: '',
              reason: 'failed',
              message: '拍照失败，请重试',
            })
            return
          }
          revokePreview()
          const file = new File([blob], 'camera_medbox_capture.jpg', { type: 'image/jpeg' })
          capturedFile.value = file
          previewUrl.value = URL.createObjectURL(blob)
          await stopCamera()
          if (typeof onCaptured === 'function') {
            await onCaptured(file, previewUrl.value)
          }
          resolve({
            file,
            previewUrl: previewUrl.value,
            reason: 'ok',
            message: '已拍摄药盒照片，可补充辅助文字后点击“提取药盒字段”',
          })
        },
        'image/jpeg',
        0.9,
      )
    })
  }

  onBeforeUnmount(() => {
    stopCamera()
    revokePreview()
  })

  return {
    ocrCameraActive,
    ocrCameraError,
    videoRef,
    canvasRef,
    capturedFile,
    previewUrl,
    startCamera,
    stopCamera,
    capturePhoto,
    setUploadedFile,
    clearCapture,
    clearError,
  }
}
