<template>
  <UiDialog
    ref="dialogRef"
    :open="open"
    :title="dialogTitle"
    :description="dialogDescription"
    max-width="620px"
    :closable="!intakeBusy"
    :footer-class="isStepTwoOrForm ? 'justify-between sm:justify-end' : 'justify-between'"
    @update:open="handleOpenChange"
    @close="handleDialogClosed"
  >
    <div class="space-y-3.5 sm:space-y-4">
      <!-- ================================================================= -->
      <!-- STEP 1: IDENTIFY MEDICINE (Add Mode before Barcode/OCR Lock-in)   -->
      <!-- ================================================================= -->
      <template v-if="!editingItem && !isConfirmStep">
        <!-- Clean 3-Segment Mode Switcher -->
        <div
          role="tablist"
          aria-label="选择入库方式"
          class="grid grid-cols-[minmax(0,1fr)_minmax(0,1.28fr)_minmax(0,1fr)] gap-1 rounded-xl border border-zinc-200/80 bg-zinc-100/85 p-1 sm:grid-cols-3 dark:border-zinc-800 dark:bg-zinc-900"
        >
          <button
            v-for="mode in ADD_MODES"
            :key="mode.key"
            type="button"
            role="tab"
            :aria-selected="addMode === mode.key"
            :disabled="intakeBusy"
            :class="
              cn(
                'inline-flex cursor-pointer items-center justify-center gap-1.5 rounded-lg px-1.5 py-2 text-xs font-medium whitespace-nowrap transition-all duration-150 disabled:pointer-events-none disabled:opacity-50 sm:px-2.5 sm:text-sm',
                addMode === mode.key
                  ? 'bg-white text-zinc-950 shadow-[0_1px_2px_rgba(0,0,0,0.06)] dark:bg-zinc-800 dark:text-zinc-50'
                  : 'text-zinc-600 hover:text-zinc-950 dark:text-zinc-400 dark:hover:text-zinc-100',
              )
            "
            @click="addMode = mode.key"
          >
            <component
              :is="mode.icon"
              class="hidden h-3.5 w-3.5 shrink-0 min-[420px]:inline-block"
              aria-hidden="true"
            />
            <span>{{ mode.label }}</span>
          </button>
        </div>

        <!-- Mode Panel 1: Barcode Scanning (Camera Hero First) -->
        <section
          v-if="addMode === 'barcode'"
          class="space-y-4"
          aria-label="条码扫码识别"
        >
          <!-- Primary Camera Hero Card -->
          <div
            class="rounded-2xl border border-zinc-200/90 bg-zinc-50/75 p-4 dark:border-zinc-800 dark:bg-zinc-900/50"
          >
            <!-- Idle Camera CTA -->
            <div v-if="!scannerActive" class="space-y-3">
              <div class="flex items-start gap-3">
                <div
                  class="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-zinc-200/90 bg-white text-zinc-900 shadow-[0_1px_2px_rgba(0,0,0,0.04)] dark:border-zinc-700/80 dark:bg-zinc-800 dark:text-zinc-100"
                >
                  <ScanBarcode class="h-5 w-5" aria-hidden="true" />
                </div>
                <div class="min-w-0 flex-1">
                  <h3 class="text-sm font-semibold tracking-tight text-zinc-950 dark:text-zinc-50">
                    对准药盒 69 条形码，自动识别入库
                  </h3>
                  <p class="mt-0.5 text-xs leading-relaxed text-zinc-500 dark:text-zinc-400">
                    识别成功后自动展示药品成分、用法用量与慢病慎用提醒
                  </p>
                </div>
              </div>

              <div class="grid grid-cols-1 gap-2 sm:grid-cols-2">
                <UiButton
                  variant="default"
                  size="lg"
                  class="h-11 w-full font-semibold"
                  :loading="scannerStarting"
                  :disabled="intakeBusy || barcodeDecoding"
                  @click="startScanner()"
                >
                  <Camera class="h-4 w-4 shrink-0" aria-hidden="true" />
                  <span>开启摄像头扫码</span>
                </UiButton>

                <UiButton
                  variant="outline"
                  size="lg"
                  class="h-11 w-full"
                  :loading="barcodeDecoding"
                  :disabled="intakeBusy"
                  @click="triggerBarcodeFileUpload"
                >
                  <Upload class="h-4 w-4 shrink-0" aria-hidden="true" />
                  <span>上传条码照片识别</span>
                </UiButton>
              </div>
            </div>

            <!-- Live Barcode Reader Viewport -->
            <div v-show="scannerActive" class="space-y-3">
              <div class="overflow-hidden rounded-xl border border-zinc-200 bg-zinc-950 p-2 dark:border-zinc-800">
                <div
                  id="medbox-barcode-reader"
                  class="barcode-reader relative aspect-[4/3] w-full overflow-hidden rounded-lg bg-black sm:aspect-[16/10]"
                  @click="triggerRefocus"
                >
                  <video
                    ref="barcodeVideoRef"
                    class="h-full w-full object-cover"
                    autoplay
                    playsinline
                    muted
                  />

                  <!-- Clinical Scan Reticle Overlay -->
                  <div
                    class="pointer-events-none absolute inset-0 flex items-center justify-center"
                    aria-hidden="true"
                  >
                    <div
                      class="relative h-[58%] w-[86%] rounded-lg border border-white/30 shadow-[0_0_0_9999px_rgba(0,0,0,0.34)]"
                    >
                      <span class="absolute -top-0.5 -left-0.5 h-4 w-4 rounded-tl border-t-2 border-l-2 border-emerald-400" />
                      <span class="absolute -top-0.5 -right-0.5 h-4 w-4 rounded-tr border-t-2 border-r-2 border-emerald-400" />
                      <span class="absolute -bottom-0.5 -left-0.5 h-4 w-4 rounded-bl border-b-2 border-l-2 border-emerald-400" />
                      <span class="absolute -bottom-0.5 -right-0.5 h-4 w-4 rounded-br border-b-2 border-r-2 border-emerald-400" />
                      <span
                        class="barcode-scan-line absolute inset-x-2 top-1/2 h-[2px] -translate-y-1/2 rounded-full bg-emerald-400/90 shadow-[0_0_8px_rgba(52,211,153,0.9)]"
                      />
                    </div>
                  </div>

                  <!-- Live Status Pill + Zoom / Torch Controls -->
                  <div class="absolute inset-x-2 bottom-2 flex items-center justify-between gap-2">
                    <span
                      class="inline-flex items-center gap-1.5 rounded-md bg-black/65 px-2 py-1 text-[11px] font-medium text-zinc-100 backdrop-blur-xs"
                    >
                      <span class="h-1.5 w-1.5 animate-pulse rounded-full bg-emerald-400" />
                      <span class="num-tabular">{{ scannerResolution || '高清对焦中' }}</span>
                    </span>

                    <div class="flex items-center gap-1" @click.stop>
                      <template v-if="zoomSupported && zoomOptions.length > 1">
                        <button
                          v-for="z in zoomOptions"
                          :key="z"
                          type="button"
                          data-touch-exempt
                          :class="
                            cn(
                              'num-tabular cursor-pointer rounded-md px-2 py-1 text-[11px] font-semibold backdrop-blur-xs transition-colors',
                              Math.abs(zoomLevel - z) < 0.15
                                ? 'bg-emerald-500 text-zinc-950'
                                : 'bg-black/60 text-zinc-100 hover:bg-black/80',
                            )
                          "
                          @click="setZoom(z)"
                        >
                          {{ z }}×
                        </button>
                      </template>
                      <button
                        v-if="torchSupported"
                        type="button"
                        data-touch-exempt
                        :class="
                          cn(
                            'cursor-pointer rounded-md px-2 py-1 text-[11px] font-medium backdrop-blur-xs transition-colors',
                            torchEnabled
                              ? 'bg-amber-400 text-zinc-950'
                              : 'bg-black/60 text-zinc-100 hover:bg-black/80',
                          )
                        "
                        @click="toggleTorch"
                      >
                        {{ torchEnabled ? '关灯' : '补光' }}
                      </button>
                    </div>
                  </div>
                </div>
                <p class="mt-2 px-1 text-center text-[11px] leading-relaxed text-zinc-300">
                  正在自动识别条码（{{ scannerEngine }}）… 将 69 条码对准框内，轻点画面重新对焦
                </p>
              </div>

              <div class="flex flex-wrap items-center gap-2">
                <UiButton
                  variant="default"
                  size="sm"
                  class="flex-1 sm:flex-none"
                  :loading="barcodeDecoding"
                  @click="handleCaptureAndDecode"
                >
                  <ScanLine class="h-3.5 w-3.5" aria-hidden="true" />
                  <span>截图强力识别</span>
                </UiButton>
                <UiButton variant="outline" size="sm" @click="stopScanner">
                  <VideoOff class="h-3.5 w-3.5" aria-hidden="true" />
                  <span>关闭摄像头</span>
                </UiButton>
                <UiButton
                  variant="subtle"
                  size="sm"
                  :loading="barcodeDecoding"
                  :disabled="intakeBusy"
                  @click="triggerBarcodeFileUpload"
                >
                  <Upload class="h-3.5 w-3.5" aria-hidden="true" />
                  <span>上传条码照片识别</span>
                </UiButton>
              </div>
            </div>

            <!-- Hidden Barcode Photo Input (Always Present in Barcode Step 1) -->
            <input
              ref="barcodeFileInputRef"
              type="file"
              accept="image/*"
              class="hidden"
              @change="handleBarcodeFileChange"
            />

            <!-- Multi-Camera Selector (When Available) -->
            <div v-if="availableCameras.length > 1" class="mt-3 flex items-center gap-2">
              <label for="barcode-camera-select" class="shrink-0 text-xs text-zinc-500 dark:text-zinc-400">
                摄像头
              </label>
              <select
                id="barcode-camera-select"
                :value="selectedCameraId"
                aria-label="选择摄像头设备"
                class="h-8 min-w-0 flex-1 rounded-lg border border-zinc-200 bg-white px-2.5 text-xs text-zinc-700 focus:border-zinc-400 focus:outline-none dark:border-zinc-700 dark:bg-zinc-900 dark:text-zinc-200"
                @change="switchCamera($event.target.value)"
              >
                <option v-for="cam in availableCameras" :key="cam.id" :value="cam.id">
                  {{ cam.label || `摄像头 ${cam.id.slice(0, 6)}` }}
                </option>
              </select>
            </div>

            <!-- Camera Error Alert -->
            <div
              v-if="cameraError"
              role="alert"
              class="mt-3 flex items-start gap-2 rounded-lg border border-amber-200/80 bg-amber-50 px-3 py-2 text-xs text-amber-900 dark:border-amber-900/60 dark:bg-amber-950/45 dark:text-amber-200"
            >
              <AlertTriangle class="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-600 dark:text-amber-400" aria-hidden="true" />
              <span class="leading-relaxed">{{ cameraError }}</span>
            </div>
          </div>

          <!-- Compact Single-Row Manual Barcode Lookup -->
          <div class="space-y-1.5">
            <label
              for="barcode-input"
              class="block text-xs font-medium text-zinc-600 dark:text-zinc-300"
            >
              手动输入 69 条形码
            </label>
            <div class="flex items-center gap-2">
              <UiInput
                id="barcode-input"
                v-model="barcodeInput"
                placeholder="输入 69 开头条形码"
                clearable
                :disabled="intakeBusy"
                class="num-tabular flex-1"
                @enter="handleBarcodeScan"
              >
                <template #prefix>
                  <ScanBarcode class="h-4 w-4" aria-hidden="true" />
                </template>
              </UiInput>
              <UiButton
                variant="outline"
                size="md"
                class="shrink-0"
                :loading="recognizing"
                :disabled="submitting"
                @click="handleBarcodeScan"
              >
                查条码
              </UiButton>
            </div>
          </div>

          <!-- Not-Found Inline Amber Feedback + One-Click Switch to Manual -->
          <div
            v-if="barcodeFeedback"
            role="status"
            class="flex flex-col gap-2.5 rounded-xl border border-amber-200/90 bg-amber-50/85 px-3.5 py-3 text-xs text-amber-950 sm:flex-row sm:items-center sm:justify-between dark:border-amber-900/60 dark:bg-amber-950/45 dark:text-amber-100"
          >
            <div class="flex items-start gap-2">
              <AlertTriangle class="mt-0.5 h-4 w-4 shrink-0 text-amber-600 dark:text-amber-400" aria-hidden="true" />
              <span class="leading-relaxed">{{ barcodeFeedback }}</span>
            </div>
            <UiButton
              variant="outline"
              size="sm"
              class="shrink-0 border-amber-300 bg-white text-amber-950 hover:bg-amber-100/70 dark:border-amber-700 dark:bg-amber-950/60 dark:text-amber-100 dark:hover:bg-amber-900/60"
              @click="switchToManualFallback"
            >
              改用手动选药
            </UiButton>
          </div>

          <!-- Low-Key Compact Demo Quick-Fill Strip -->
          <div class="border-t border-zinc-200/75 pt-3 dark:border-zinc-800/80">
            <div class="flex flex-wrap items-center gap-1.5">
              <span class="text-[11px] font-medium text-zinc-500 dark:text-zinc-400">
                演示条码：
              </span>
              <button
                v-for="demo in DEMO_BARCODES"
                :key="demo.code"
                type="button"
                :disabled="intakeBusy"
                class="inline-flex cursor-pointer items-center rounded-md border border-zinc-200/80 bg-zinc-50/80 px-2 py-1 text-[11px] font-medium text-zinc-600 transition-colors hover:border-zinc-300 hover:bg-zinc-100 hover:text-zinc-950 disabled:pointer-events-none disabled:opacity-50 dark:border-zinc-800 dark:bg-zinc-900/70 dark:text-zinc-300 dark:hover:border-zinc-700 dark:hover:bg-zinc-800 dark:hover:text-zinc-50"
                @click="quickScan(demo.code)"
              >
                {{ demo.label }}
              </button>
            </div>
          </div>
        </section>

        <!-- Mode Panel 2: OCR Photo Recognition (Camera / Upload Hero First) -->
        <section
          v-else-if="addMode === 'ocr'"
          class="space-y-4"
          aria-label="OCR 拍照识别"
        >
          <!-- Primary OCR Capture Card -->
          <div
            class="space-y-3 rounded-2xl border border-zinc-200/90 bg-zinc-50/75 p-4 dark:border-zinc-800 dark:bg-zinc-900/50"
          >
            <div v-if="!ocrCameraActive" class="space-y-3">
              <div class="flex items-start gap-3">
                <div
                  class="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-zinc-200/90 bg-white text-zinc-900 shadow-[0_1px_2px_rgba(0,0,0,0.04)] dark:border-zinc-700/80 dark:bg-zinc-800 dark:text-zinc-100"
                >
                  <Camera class="h-5 w-5" aria-hidden="true" />
                </div>
                <div class="min-w-0 flex-1">
                  <h3 class="text-sm font-semibold tracking-tight text-zinc-950 dark:text-zinc-50">
                    拍摄或上传药盒照片，自动提取草稿
                  </h3>
                  <p class="mt-0.5 text-xs leading-relaxed text-zinc-500 dark:text-zinc-400">
                    识别药名、有效期与批号后进入核对页；系统会对疑义日期与多候选药品强制提醒
                  </p>
                </div>
              </div>

              <div class="grid grid-cols-1 gap-2 sm:grid-cols-2">
                <UiButton
                  variant="default"
                  size="lg"
                  class="h-11 w-full font-semibold"
                  :disabled="intakeBusy"
                  @click="startCamera"
                >
                  <Camera class="h-4 w-4 shrink-0" aria-hidden="true" />
                  <span>开启拍照识别</span>
                </UiButton>
                <UiButton
                  variant="outline"
                  size="lg"
                  class="h-11 w-full"
                  :disabled="intakeBusy"
                  @click="triggerOcrFileUpload"
                >
                  <ImagePlus class="h-4 w-4 shrink-0" aria-hidden="true" />
                  <span>上传药盒照片</span>
                </UiButton>
              </div>
            </div>

            <!-- Live Rear Camera Preview -->
            <div v-show="ocrCameraActive" class="space-y-3">
              <div class="overflow-hidden rounded-xl border border-zinc-200 bg-black dark:border-zinc-800">
                <video
                  ref="videoRef"
                  class="max-h-60 w-full object-cover"
                  autoplay
                  playsinline
                  muted
                />
              </div>
              <div class="flex flex-wrap items-center gap-2">
                <UiButton variant="default" size="md" class="flex-1 sm:flex-none" @click="handleCaptureOcrPhoto">
                  <Camera class="h-4 w-4" aria-hidden="true" />
                  <span>拍照截取</span>
                </UiButton>
                <UiButton variant="outline" size="md" @click="stopCamera">
                  <VideoOff class="h-4 w-4" aria-hidden="true" />
                  <span>关闭摄像头</span>
                </UiButton>
              </div>
            </div>

            <input
              ref="ocrFileInputRef"
              type="file"
              accept="image/*"
              capture="environment"
              class="hidden"
              @change="onOcrFileChange"
            />
            <canvas ref="canvasRef" class="hidden" />

            <!-- OCR Camera Error -->
            <div
              v-if="ocrCameraError"
              role="alert"
              class="flex items-start gap-2 rounded-lg border border-amber-200/80 bg-amber-50 px-3 py-2 text-xs text-amber-900 dark:border-amber-900/60 dark:bg-amber-950/45 dark:text-amber-200"
            >
              <AlertTriangle class="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-600 dark:text-amber-400" aria-hidden="true" />
              <span class="leading-relaxed">{{ ocrCameraError }}</span>
            </div>

            <!-- Captured / Uploaded Photo Preview -->
            <div
              v-if="previewUrl"
              class="flex items-center gap-3 rounded-xl border border-zinc-200/90 bg-white p-2.5 dark:border-zinc-800 dark:bg-[#111113]"
            >
              <img
                :src="previewUrl"
                alt="药盒照片预览"
                class="h-16 w-24 shrink-0 rounded-lg border border-zinc-200/80 object-cover dark:border-zinc-700"
              />
              <div class="min-w-0 flex-1">
                <div class="truncate text-xs font-semibold text-zinc-900 dark:text-zinc-100">
                  {{ capturedFile?.name || 'camera_medbox_capture.jpg' }}
                </div>
                <div class="mt-0.5 text-[11px] text-zinc-500 dark:text-zinc-400">
                  照片已就绪，点击下方「开始 OCR 解析」提取入库草稿
                </div>
              </div>
              <button
                type="button"
                aria-label="移除照片"
                class="inline-flex h-8 w-8 shrink-0 cursor-pointer items-center justify-center rounded-lg text-zinc-400 transition-colors hover:bg-zinc-100 hover:text-zinc-700 dark:text-zinc-400 dark:hover:bg-zinc-800 dark:hover:text-zinc-200"
                @click="clearCapture"
              >
                <X class="h-4 w-4" />
              </button>
            </div>
          </div>

          <!-- Optional Hint Text + Extract CTA -->
          <div class="space-y-1.5">
            <label
              for="ocr-hint-input"
              class="block text-xs font-medium text-zinc-600 dark:text-zinc-300"
            >
              补充关键词提示（选填）
            </label>
            <div class="flex flex-col gap-2 sm:flex-row sm:items-center">
              <UiInput
                id="ocr-hint-input"
                v-model="ocrHint"
                placeholder="例如：布洛芬缓释胶囊 有效期至 2027-08-15"
                clearable
                :disabled="intakeBusy"
                class="flex-1"
                @enter="handleOcr"
              />
              <UiButton
                variant="default"
                size="md"
                class="w-full shrink-0 sm:w-auto"
                :loading="recognizing"
                :disabled="submitting"
                @click="handleOcr"
              >
                <Sparkles class="h-3.5 w-3.5" aria-hidden="true" />
                <span>开始 OCR 解析</span>
              </UiButton>
            </div>
          </div>
        </section>
      </template>

      <!-- ================================================================= -->
      <!-- STEP 2: CONFIRMED STATUS STRIP + CLINICAL HERO + SAFETY RAILS     -->
      <!-- ================================================================= -->
      <template v-if="!editingItem && isConfirmStep">
        <!-- Compact Recognition Status Strip (100% replaces noisy scan panel) -->
        <div
          :class="
            cn(
              'flex flex-wrap items-center justify-between gap-x-3 gap-y-2 rounded-xl border px-3 py-2 text-xs',
              intakeSource === 'ocr' && (ocrHasWarning || !selectedMedicine)
                ? 'border-amber-200/90 bg-amber-50/85 dark:border-amber-900/60 dark:bg-amber-950/40'
                : 'border-emerald-200/85 bg-emerald-50/75 dark:border-emerald-900/60 dark:bg-emerald-950/35',
            )
          "
        >
          <div class="flex min-w-0 flex-wrap items-center gap-1.5">
            <CheckCircle2
              v-if="intakeSource === 'barcode' || (selectedMedicine && !ocrHasWarning)"
              class="h-4 w-4 shrink-0 text-emerald-600 dark:text-emerald-400"
              aria-hidden="true"
            />
            <AlertTriangle
              v-else
              class="h-4 w-4 shrink-0 text-amber-600 dark:text-amber-400"
              aria-hidden="true"
            />

            <template v-if="intakeSource === 'barcode'">
              <span class="font-medium text-emerald-950 dark:text-emerald-100">
                {{ manuallySwitched ? '已手动更换药品' : '已识别条码' }}
              </span>
              <span
                v-if="recognizedBarcode && !manuallySwitched"
                class="num-tabular rounded bg-white/80 px-1.5 py-0.5 font-mono text-[11px] font-medium text-emerald-900 ring-1 ring-emerald-200/80 dark:bg-emerald-950/70 dark:text-emerald-200 dark:ring-emerald-800/70"
              >
                {{ recognizedBarcode }}
              </span>
            </template>
            <template v-else>
              <span
                :class="
                  ocrHasWarning || !selectedMedicine
                    ? 'font-medium text-amber-950 dark:text-amber-100'
                    : 'font-medium text-emerald-950 dark:text-emerald-100'
                "
              >
                OCR 识别草稿
              </span>
              <span
                v-if="ocrConfidence !== null"
                :class="
                  cn(
                    'num-tabular rounded px-1.5 py-0.5 text-[11px] font-medium ring-1',
                    ocrHasWarning || !selectedMedicine
                      ? 'bg-white/85 text-amber-900 ring-amber-200/80 dark:bg-amber-950/70 dark:text-amber-200 dark:ring-amber-800/70'
                      : 'bg-white/80 text-emerald-900 ring-emerald-200/80 dark:bg-emerald-950/70 dark:text-emerald-200 dark:ring-emerald-800/70',
                  )
                "
              >
                置信度 {{ Math.round(ocrConfidence * 100) }}%
              </span>
            </template>
          </div>

          <div class="flex shrink-0 items-center gap-1.5">
            <button
              type="button"
              :disabled="intakeBusy"
              class="inline-flex cursor-pointer items-center gap-1 rounded-lg border border-zinc-200/90 bg-white px-2.5 py-1 text-xs font-medium text-zinc-700 transition-colors hover:border-zinc-300 hover:bg-zinc-50 hover:text-zinc-950 disabled:pointer-events-none disabled:opacity-50 dark:border-zinc-700 dark:bg-zinc-900 dark:text-zinc-200 dark:hover:bg-zinc-800"
              @click="handleRescan"
            >
              <RotateCcw class="h-3 w-3 shrink-0" aria-hidden="true" />
              <span>{{ intakeSource === 'ocr' ? '重新识别' : '重新扫码' }}</span>
            </button>
            <button
              type="button"
              :disabled="intakeBusy"
              class="inline-flex cursor-pointer items-center gap-1 rounded-lg border border-zinc-200/90 bg-white px-2.5 py-1 text-xs font-medium text-zinc-700 transition-colors hover:border-zinc-300 hover:bg-zinc-50 hover:text-zinc-950 disabled:pointer-events-none disabled:opacity-50 dark:border-zinc-700 dark:bg-zinc-900 dark:text-zinc-200 dark:hover:bg-zinc-800"
              @click="toggleChangeMedicine"
            >
              <ArrowLeftRight class="h-3 w-3 shrink-0" aria-hidden="true" />
              <span>{{ changingMedicine && selectedMedicine ? '收起选药' : '更换药品' }}</span>
            </button>
          </div>
        </div>

        <!-- OCR Clinical Safety Guardrails (All Unverified / Past / Ambiguous Checks Preserved) -->
        <div
          v-if="showOcrSafetyBanner"
          role="status"
          class="flex items-start gap-2.5 rounded-xl border border-amber-300/90 bg-amber-50/90 px-3.5 py-3 text-xs text-amber-950 dark:border-amber-800/80 dark:bg-amber-950/50 dark:text-amber-100"
        >
          <AlertTriangle class="mt-0.5 h-4 w-4 shrink-0 text-amber-600 dark:text-amber-400" aria-hidden="true" />
          <div class="min-w-0 flex-1 space-y-1.5">
            <div class="flex flex-wrap items-center gap-1.5">
              <span class="font-semibold">待人工核对</span>
              <UiBadge v-if="ocrExpiryIsPast" variant="danger" size="sm">
                识别日期早于今天
              </UiBadge>
              <UiBadge v-if="ocrExpiryUnverified" variant="warning" size="sm">
                未标注效期前缀
              </UiBadge>
              <UiBadge v-if="ocrAmbiguousCandidates.length > 0" variant="warning" size="sm">
                多候选药品歧义
              </UiBadge>
              <UiBadge
                v-else-if="ocrHasWarning && !ocrExpiryIsPast && !ocrExpiryUnverified"
                variant="warning"
                size="sm"
              >
                含识别提示 · 请重点核对
              </UiBadge>
            </div>
            <p
              class="leading-relaxed"
              :class="
                ocrHasWarning
                  ? 'font-medium text-amber-950 dark:text-amber-100'
                  : 'text-amber-900/90 dark:text-amber-200/90'
              "
            >
              {{ ocrNote || '已自动回填识别草稿，请对照实际药盒核对药品名称与有效期后再确认入库。' }}
            </p>

            <!-- Candidate Date Requiring Explicit Confirmation (Unverified or Past Date) -->
            <div
              v-if="ocrCandidateDate && !form.expiry_date"
              class="flex flex-wrap items-center gap-2 pt-0.5"
            >
              <span class="num-tabular text-[11px] text-amber-900 dark:text-amber-200">
                未自动填入候选日期：<strong>{{ ocrCandidateDate }}</strong>（请核对药盒是否为有效期）
              </span>
              <button
                type="button"
                class="cursor-pointer rounded-md border border-amber-400/80 bg-white/95 px-2.5 py-1 text-[11px] font-medium text-amber-950 transition-colors hover:bg-amber-100 dark:border-amber-700 dark:bg-amber-950/70 dark:text-amber-100 dark:hover:bg-amber-900/70"
                @click="applyCandidateExpiryDate"
              >
                确认填入为有效期
              </button>
            </div>

            <!-- Ambiguous Multi-Drug Candidates Quick Picker -->
            <div
              v-if="ocrAmbiguousCandidates.length > 0"
              class="flex flex-wrap items-center gap-1.5 pt-0.5"
            >
              <span class="text-[11px] text-amber-900 dark:text-amber-200">点击确认对应药品：</span>
              <button
                v-for="candName in ocrAmbiguousCandidates"
                :key="candName"
                type="button"
                class="cursor-pointer rounded-md border border-amber-300 bg-white/95 px-2.5 py-1 text-[11px] font-medium text-amber-950 transition-colors hover:bg-amber-100 dark:border-amber-700 dark:bg-amber-950/70 dark:text-amber-100 dark:hover:bg-amber-900/70"
                @click="selectCandidateByName(candName)"
              >
                {{ candName }}
              </button>
            </div>
          </div>
        </div>
      </template>

      <!-- ================================================================= -->
      <!-- MEDICINE PICKER (Manual Mode / Step 2 Changing or Unmatched OCR)  -->
      <!-- ================================================================= -->
      <div
        v-if="showMedicineCombobox"
        ref="medComboboxRef"
        class="space-y-1.5"
      >
        <label class="flex items-center justify-between text-xs font-medium text-zinc-700 dark:text-zinc-300">
          <span>
            标准药品
            <span class="text-rose-500">*</span>
          </span>
          <span class="num-tabular text-[11px] font-normal text-zinc-500 dark:text-zinc-400">
            共 {{ catalog.length }} 种标准药品
          </span>
        </label>

        <div class="relative">
          <UiInput
            ref="medSearchInputRef"
            v-model="medSearchQuery"
            :placeholder="
              selectedMedicine
                ? `${selectedMedicine.name}（${selectedMedicine.specification}）`
                : '搜索药名、通用名、成分或条码...'
            "
            :disabled="submitting"
            @focus="openMedDropdown"
            @keydown="handleMedKeydown"
          >
            <template #prefix>
              <Search class="h-3.5 w-3.5" aria-hidden="true" />
            </template>
            <template #suffix>
              <button
                v-if="form.medicine_id && !medSearchQuery"
                type="button"
                data-touch-exempt
                aria-label="重新选择药品"
                class="mr-0.5 inline-flex h-6 w-6 cursor-pointer items-center justify-center rounded text-zinc-400 hover:bg-zinc-100 hover:text-zinc-700 dark:text-zinc-400 dark:hover:bg-zinc-800 dark:hover:text-zinc-200"
                @click="clearSelectedMedicine"
              >
                <X class="h-3.5 w-3.5" />
              </button>
              <button
                type="button"
                data-touch-exempt
                aria-label="展开或收起药品列表"
                class="inline-flex h-6 w-6 cursor-pointer items-center justify-center rounded text-zinc-400 hover:bg-zinc-100 hover:text-zinc-700 dark:text-zinc-400 dark:hover:bg-zinc-800 dark:hover:text-zinc-200"
                @click="toggleMedDropdown"
              >
                <ChevronDown
                  :class="cn('h-3.5 w-3.5 transition-transform duration-150', medDropdownOpen && 'rotate-180')"
                />
              </button>
            </template>
          </UiInput>
        </div>

        <!-- Inline Collapsible Searchable Dropdown Listbox (Never Clipped by Modal Overflow) -->
        <div
          v-if="medDropdownOpen"
          role="listbox"
          aria-label="标准药品候选列表"
          class="max-h-56 overflow-y-auto overscroll-contain rounded-xl border border-zinc-200 bg-white p-1.5 shadow-lg dark:border-zinc-800 dark:bg-[#111113]"
        >
          <div
            v-if="filteredCatalog.length === 0"
            class="py-6 text-center text-xs text-zinc-500 dark:text-zinc-400"
          >
            未找到包含「{{ medSearchQuery }}」的标准药品
          </div>
          <button
            v-for="(med, idx) in filteredCatalog"
            :key="med.id"
            type="button"
            role="option"
            :aria-selected="form.medicine_id === med.id"
            :class="
              cn(
                'flex w-full cursor-pointer items-start justify-between gap-2.5 rounded-lg px-2.5 py-2 text-left transition-colors',
                idx === medHighlightIdx
                  ? 'bg-zinc-100 dark:bg-zinc-800'
                  : 'hover:bg-zinc-50 dark:hover:bg-zinc-900/70',
              )
            "
            @mouseenter="medHighlightIdx = idx"
            @click="selectMedicine(med)"
          >
            <div class="min-w-0 flex-1">
              <div class="flex flex-wrap items-center gap-x-2 gap-y-0.5">
                <span class="text-sm font-medium text-zinc-900 dark:text-zinc-100">
                  {{ med.name }}
                </span>
                <span class="text-[11px] text-zinc-500 dark:text-zinc-400">
                  {{ med.specification }}
                </span>
              </div>
              <div
                v-if="med.ingredients?.length"
                class="mt-0.5 truncate text-xs text-zinc-500 dark:text-zinc-400"
              >
                {{ formatIngredientsLine(med) }}
              </div>
            </div>
            <Check
              v-if="form.medicine_id === med.id"
              class="mt-1 h-4 w-4 shrink-0 text-zinc-900 dark:text-zinc-100"
              aria-hidden="true"
            />
          </button>
        </div>
      </div>

      <!-- ================================================================= -->
      <!-- CLINICAL MEDICINE HERO CARD (At-a-Glance Drug Summary)            -->
      <!-- ================================================================= -->
      <article
        v-if="activeMedicine"
        aria-label="药品临床信息"
        class="overflow-hidden rounded-2xl border border-zinc-200/90 bg-white shadow-[0_1px_3px_rgba(0,0,0,0.03)] dark:border-zinc-800 dark:bg-zinc-900/50"
      >
        <!-- Hero Header: Drug Name, Spec, Approval Number, Barcode -->
        <div class="border-b border-zinc-100 px-3.5 py-3 sm:px-4 dark:border-zinc-800/80">
          <div class="flex flex-wrap items-start justify-between gap-2">
            <div class="min-w-0 flex-1">
              <div class="flex flex-wrap items-center gap-2">
                <h3 class="text-base leading-snug font-semibold tracking-tight text-zinc-950 sm:text-[17px] dark:text-zinc-50">
                  {{ activeMedicine.name }}
                </h3>
                <UiBadge v-if="activeMedicine.specification" variant="neutral" size="sm">
                  {{ activeMedicine.specification }}
                </UiBadge>
              </div>
              <p
                v-if="activeMedicine.generic_name && activeMedicine.generic_name !== activeMedicine.name"
                class="mt-0.5 text-xs text-zinc-500 dark:text-zinc-400"
              >
                通用名：{{ activeMedicine.generic_name }}
              </p>
            </div>

            <!-- Switch Medicine Action (Manual Mode Only; Step 2 has it in Status Strip) -->
            <button
              v-if="!editingItem && !isConfirmStep && !changingMedicine"
              type="button"
              :disabled="submitting"
              class="inline-flex shrink-0 cursor-pointer items-center gap-1 rounded-lg border border-zinc-200 bg-zinc-50 px-2.5 py-1 text-xs font-medium text-zinc-700 transition-colors hover:bg-zinc-100 hover:text-zinc-950 dark:border-zinc-700 dark:bg-zinc-800/80 dark:text-zinc-200 dark:hover:bg-zinc-800"
              @click="startChangingMedicine"
            >
              <ArrowLeftRight class="h-3 w-3" aria-hidden="true" />
              <span>更换药品</span>
            </button>
          </div>

          <!-- Approval Number + Barcode Metadata Row -->
          <div
            v-if="activeMedicine.approval_number || activeMedicine.barcode"
            class="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-zinc-500 dark:text-zinc-400"
          >
            <span v-if="activeMedicine.approval_number" class="inline-flex items-center gap-1">
              <ShieldCheck class="h-3.5 w-3.5 shrink-0 text-zinc-400 dark:text-zinc-400" aria-hidden="true" />
              <span>{{ activeMedicine.approval_number }}</span>
            </span>
            <span
              v-if="activeMedicine.barcode"
              class="num-tabular inline-flex items-center gap-1 font-mono"
            >
              <ScanBarcode class="h-3.5 w-3.5 shrink-0 text-zinc-400 dark:text-zinc-400" aria-hidden="true" />
              <span>{{ activeMedicine.barcode }}</span>
            </span>
          </div>
        </div>

        <!-- Active Ingredients Pills -->
        <div
          v-if="activeMedicine.ingredients?.length"
          class="border-b border-zinc-100 px-3.5 py-2.5 sm:px-4 dark:border-zinc-800/80"
        >
          <div class="flex flex-wrap items-center gap-1.5">
            <span class="inline-flex items-center gap-1 text-[11px] font-medium text-zinc-500 dark:text-zinc-400">
              <Pill class="h-3 w-3 shrink-0" aria-hidden="true" />
              <span>有效成分</span>
            </span>
            <span
              v-for="ing in activeMedicine.ingredients"
              :key="ing.id || ing.name"
              class="num-tabular inline-flex items-center rounded-md bg-zinc-100 px-2 py-0.5 text-xs font-medium text-zinc-800 dark:bg-zinc-800 dark:text-zinc-200"
            >
              {{ formatIngredientDetail(ing) }}
            </span>
          </div>
        </div>

        <!-- Clinical Quick-Glance Grid: Indications + Dosage Guide -->
        <div
          v-if="activeMedicine.symptoms?.length || activeMedicine.dosage_guide"
          class="grid grid-cols-1 gap-2.5 px-3.5 py-2.5 sm:grid-cols-2 sm:gap-3 sm:px-4"
        >
          <div v-if="activeMedicine.symptoms?.length" class="space-y-1">
            <div class="flex items-center gap-1 text-[11px] font-medium text-zinc-500 dark:text-zinc-400">
              <Stethoscope class="h-3 w-3 shrink-0" aria-hidden="true" />
              <span>主治症状</span>
            </div>
            <div class="flex flex-wrap gap-1">
              <span
                v-for="sym in activeMedicine.symptoms"
                :key="sym"
                class="inline-flex items-center rounded-md border border-zinc-200/80 bg-zinc-50 px-1.5 py-0.5 text-[11px] font-medium text-zinc-700 dark:border-zinc-700/80 dark:bg-zinc-800/70 dark:text-zinc-200"
              >
                {{ sym }}
              </span>
            </div>
          </div>

          <div v-if="activeMedicine.dosage_guide" class="space-y-1">
            <div class="flex items-center gap-1 text-[11px] font-medium text-zinc-500 dark:text-zinc-400">
              <Clock class="h-3 w-3 shrink-0" aria-hidden="true" />
              <span>用法用量</span>
            </div>
            <p class="text-xs leading-relaxed font-medium text-zinc-800 dark:text-zinc-200">
              {{ activeMedicine.dosage_guide }}
            </p>
          </div>
        </div>

        <!-- Contraindications Caution Strip (Groups & Chronic Diseases) -->
        <div
          v-if="contraindicationTags.length > 0"
          role="note"
          class="flex items-start gap-2 border-t border-amber-200/80 bg-amber-50/85 px-3.5 py-2.5 text-xs text-amber-950 sm:px-4 dark:border-amber-900/60 dark:bg-amber-950/45 dark:text-amber-100"
        >
          <ShieldAlert class="mt-0.5 h-4 w-4 shrink-0 text-amber-600 dark:text-amber-400" aria-hidden="true" />
          <div class="min-w-0 flex-1">
            <span class="font-semibold text-amber-950 dark:text-amber-100">人群/慢病慎用：</span>
            <span class="inline-flex flex-wrap items-center gap-1 align-middle">
              <span
                v-for="tag in contraindicationTags"
                :key="tag"
                class="inline-flex items-center rounded bg-amber-100/90 px-1.5 py-0.5 text-[11px] font-semibold text-amber-900 ring-1 ring-amber-300/70 dark:bg-amber-900/60 dark:text-amber-100 dark:ring-amber-700/70"
              >
                {{ tag }}
              </span>
            </span>
          </div>
        </div>

        <!-- Existing Household Stock Notice -->
        <div
          v-if="existingStockSummary"
          class="flex items-start gap-2 border-t border-zinc-200/80 bg-zinc-50/85 px-3.5 py-2 text-xs text-zinc-600 sm:px-4 dark:border-zinc-800 dark:bg-zinc-900/80 dark:text-zinc-300"
        >
          <Info class="mt-0.5 h-3.5 w-3.5 shrink-0 text-zinc-500 dark:text-zinc-400" aria-hidden="true" />
          <span class="leading-relaxed">{{ existingStockSummary.text }}</span>
        </div>
      </article>

      <!-- ================================================================= -->
      <!-- FOCUSED INTAKE FORM (Shown in Step 2, Manual Mode, & Edit Mode)   -->
      <!-- ================================================================= -->
      <form v-if="isStepTwoOrForm" class="space-y-4" @submit.prevent="submitInventory">
        <!-- Priority Field 1: Expiry Date (Required) + One-Tap Quick Presets + Live Preview -->
        <div
          :class="
            cn(
              'space-y-2.5 rounded-xl border p-3.5 transition-colors',
              !form.expiry_date
                ? 'border-zinc-300 bg-zinc-50/85 dark:border-zinc-700 dark:bg-zinc-900/65'
                : expiryPreview?.status === 'EXPIRED'
                  ? 'border-rose-200/90 bg-rose-50/45 dark:border-rose-900/60 dark:bg-rose-950/25'
                  : expiryPreview?.status === 'EXPIRING'
                    ? 'border-amber-200/90 bg-amber-50/45 dark:border-amber-900/60 dark:bg-amber-950/25'
                    : 'border-zinc-200/90 bg-white dark:border-zinc-800 dark:bg-zinc-900/40',
            )
          "
        >
          <div class="flex flex-wrap items-center justify-between gap-2">
            <label
              for="inv-expiry-date"
              class="inline-flex items-center gap-1.5 text-xs font-semibold text-zinc-900 dark:text-zinc-100"
            >
              <Calendar class="h-3.5 w-3.5 text-zinc-500 dark:text-zinc-400" aria-hidden="true" />
              <span>有效期至</span>
              <span class="text-rose-500">*</span>
            </label>

            <UiBadge v-if="expiryPreview" :variant="expiryPreview.badgeVariant" dot size="sm">
              {{ expiryPreview.previewText }}
            </UiBadge>
            <span
              v-else
              class="text-[11px] font-medium text-rose-600 dark:text-rose-400"
            >
              必填 · 可直接点下方快捷效期
            </span>
          </div>

          <UiInput
            id="inv-expiry-date"
            v-model="form.expiry_date"
            type="date"
            :disabled="submitting"
            class="num-tabular h-10"
          />

          <!-- One-Tap Quick Expiry Preset Buttons -->
          <div
            :class="
              cn(
                'medbox-quick-expiry-grid grid grid-cols-2 gap-1.5',
                largeMode ? 'sm:grid-cols-4' : 'min-[380px]:grid-cols-4',
              )
            "
            role="group"
            aria-label="快捷选择有效期"
          >
            <button
              v-for="preset in quickExpiryOptions"
              :key="preset.label"
              type="button"
              :disabled="submitting"
              :class="
                cn(
                  'num-tabular cursor-pointer rounded-lg border px-1.5 py-1.5 text-center text-xs font-medium whitespace-nowrap transition-colors disabled:pointer-events-none disabled:opacity-50',
                  form.expiry_date === preset.date
                    ? 'border-zinc-900 bg-zinc-900 text-white dark:border-zinc-100 dark:bg-zinc-100 dark:text-zinc-900'
                    : 'border-zinc-200/90 bg-white text-zinc-700 hover:border-zinc-300 hover:bg-zinc-100 hover:text-zinc-950 dark:border-zinc-700/80 dark:bg-[#111113] dark:text-zinc-200 dark:hover:border-zinc-600 dark:hover:bg-zinc-800',
                )
              "
              @click="applyQuickExpiry(preset.date)"
            >
              {{ preset.label }}
            </button>
          </div>

          <!-- Past-Date Clinical Warning Hint -->
          <p
            v-if="expiryPreview?.status === 'EXPIRED'"
            class="flex items-center gap-1.5 text-[11px] font-medium text-rose-700 dark:text-rose-300"
          >
            <AlertTriangle class="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            <span>所选日期已过期，请确认未将「生产日期」误填为有效期</span>
          </p>
        </div>

        <!-- Field 2: Quantity & Unit (Compact Single-Row Layout) -->
        <div class="space-y-1.5">
          <label
            for="inv-quantity"
            class="block text-xs font-medium text-zinc-700 dark:text-zinc-300"
          >
            数量与单位
          </label>
          <div class="flex flex-wrap items-center justify-between gap-2">
            <div class="inline-flex items-center gap-1.5">
              <UiButton
                variant="outline"
                size="icon"
                class="h-9 w-9"
                aria-label="减少数量"
                :disabled="submitting || form.quantity <= minQuantity"
                @click="stepFormQuantity(-1)"
              >
                <Minus class="h-3.5 w-3.5" aria-hidden="true" />
              </UiButton>
              <input
                id="inv-quantity"
                v-model.number="form.quantity"
                type="number"
                :min="minQuantity"
                max="99"
                :disabled="submitting"
                class="num-tabular h-9 w-16 rounded-lg border border-zinc-200 bg-white text-center text-sm font-semibold text-zinc-950 focus:border-zinc-400 focus:ring-2 focus:ring-zinc-900/10 focus:outline-none disabled:opacity-55 dark:border-zinc-800 dark:bg-[#111113] dark:text-zinc-50 dark:focus:border-zinc-600"
                @blur="clampFormQuantity"
              />
              <UiButton
                variant="outline"
                size="icon"
                class="h-9 w-9"
                aria-label="增加数量"
                :disabled="submitting || form.quantity >= 99"
                @click="stepFormQuantity(1)"
              >
                <Plus class="h-3.5 w-3.5" aria-hidden="true" />
              </UiButton>
            </div>

            <div class="flex items-center gap-1" role="group" aria-label="选择包装单位">
              <button
                v-for="u in UNIT_PRESETS"
                :key="u"
                type="button"
                :disabled="submitting"
                :class="
                  cn(
                    'h-9 min-w-[2.25rem] cursor-pointer rounded-lg border px-2.5 text-xs font-medium transition-colors',
                    form.unit === u
                      ? 'border-zinc-900 bg-zinc-900 text-white dark:border-zinc-100 dark:bg-zinc-100 dark:text-zinc-900'
                      : 'border-zinc-200 bg-white text-zinc-600 hover:bg-zinc-50 hover:text-zinc-950 dark:border-zinc-800 dark:bg-[#111113] dark:text-zinc-300 dark:hover:bg-zinc-900',
                  )
                "
                @click="form.unit = u"
              >
                {{ u }}
              </button>
            </div>
          </div>
        </div>

        <!-- Field 3: Storage Location -->
        <div class="space-y-2">
          <label
            for="inv-location"
            class="block text-xs font-medium text-zinc-700 dark:text-zinc-300"
          >
            存放位置
          </label>
          <div class="flex flex-wrap gap-1.5">
            <button
              v-for="preset in LOCATION_PRESETS"
              :key="preset"
              type="button"
              :disabled="submitting"
              :class="
                cn(
                  'cursor-pointer rounded-md border px-2.5 py-1 text-xs font-medium transition-colors',
                  form.location === preset
                    ? 'border-zinc-900 bg-zinc-900 text-white dark:border-zinc-100 dark:bg-zinc-100 dark:text-zinc-900'
                    : 'border-zinc-200/90 bg-zinc-50 text-zinc-600 hover:border-zinc-300 hover:bg-zinc-100 hover:text-zinc-900 dark:border-zinc-800 dark:bg-zinc-900/70 dark:text-zinc-300 dark:hover:border-zinc-700 dark:hover:text-zinc-100',
                )
              "
              @click="form.location = preset"
            >
              {{ preset }}
            </button>
          </div>
          <UiInput
            id="inv-location"
            v-model="form.location"
            placeholder="输入或选择存放位置，如客厅药箱、冰箱冷藏层"
            clearable
            :disabled="submitting"
          >
            <template #prefix>
              <MapPin class="h-3.5 w-3.5" aria-hidden="true" />
            </template>
          </UiInput>
        </div>

        <!-- Field 4: Optional Batch Number (Quiet, Low-Interference) -->
        <div class="border-t border-zinc-100 pt-3 dark:border-zinc-800/80">
          <div class="flex flex-col gap-1.5 sm:flex-row sm:items-center sm:gap-3">
            <label
              for="inv-batch-no"
              class="shrink-0 text-xs font-medium text-zinc-500 dark:text-zinc-400"
            >
              生产批号（选填）
            </label>
            <UiInput
              id="inv-batch-no"
              v-model="form.batch_no"
              placeholder="如 B202612，可留空"
              clearable
              :disabled="submitting"
              class="num-tabular flex-1 bg-zinc-50/70 dark:bg-zinc-900/50"
            >
              <template #prefix>
                <Hash class="h-3.5 w-3.5" aria-hidden="true" />
              </template>
            </UiInput>
          </div>
        </div>
      </form>
    </div>

    <!-- Sticky Bottom Action Bar (Thumb-Friendly on Mobile, Crisp on Desktop) -->
    <template #footer>
      <template v-if="isStepTwoOrForm">
        <UiButton
          variant="outline"
          size="lg"
          class="h-11 px-4 sm:h-9 sm:px-3.5"
          :disabled="intakeBusy"
          @click="handleOpenChange(false)"
        >
          取消
        </UiButton>
        <UiButton
          variant="default"
          size="lg"
          class="h-11 flex-1 font-semibold sm:h-9 sm:min-w-[120px] sm:flex-none"
          :disabled="recognizing"
          :loading="submitting"
          @click="submitInventory"
        >
          {{ editingItem ? '保存修改' : '确认入库' }}
        </UiButton>
      </template>
      <template v-else>
        <span class="text-xs text-zinc-500 dark:text-zinc-400">
          第 1 / 2 步 · 识别后进入核对
        </span>
        <UiButton
          variant="outline"
          size="md"
          :disabled="intakeBusy"
          @click="handleOpenChange(false)"
        >
          取消
        </UiButton>
      </template>
    </template>
  </UiDialog>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { toast } from 'vue-sonner'
import {
  AlertTriangle,
  ArrowLeftRight,
  Calendar,
  Camera,
  Check,
  CheckCircle2,
  ChevronDown,
  Clock,
  FileEdit,
  Hash,
  ImagePlus,
  Info,
  MapPin,
  Minus,
  Pill,
  Plus,
  RotateCcw,
  ScanBarcode,
  ScanLine,
  Search,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Stethoscope,
  Upload,
  VideoOff,
  X,
} from 'lucide-vue-next'
import { extractApiError, inventoryApi, medicinesApi } from '@/api'
import { cn } from '@/lib/utils'
import { getExpiryMeta } from '@/lib/expiry'
import { useBarcodeScanner } from '@/composables/useBarcodeScanner'
import { useOcrCamera } from '@/composables/useOcrCamera'
import { usePreferences } from '@/composables/usePreferences'
import { UiBadge, UiButton, UiDialog, UiInput } from '@/components/ui'

const { preferences, largeMode } = usePreferences()

const props = defineProps({
  open: {
    type: Boolean,
    default: false,
  },
  editingItem: {
    type: Object,
    default: null,
  },
  initialMedicineId: {
    type: Number,
    default: null,
  },
  catalog: {
    type: Array,
    default: () => [],
  },
  inventoryItems: {
    type: Array,
    default: () => [],
  },
})

const emit = defineEmits(['update:open', 'saved'])

const LOCATION_PRESETS = [
  '客厅药箱',
  '卧室抽屉',
  '老人床头柜',
  '儿童专用层',
  '玄关抽屉',
]

const UNIT_PRESETS = ['盒', '瓶', '袋', '支']

const QUICK_EXPIRY_PRESETS = [
  { label: '+6个月', months: 6 },
  { label: '+1年', months: 12 },
  { label: '+18个月', months: 18 },
  { label: '+2年', months: 24 },
]

const GROUP_LABELS = {
  adult: '成人',
  child: '儿童',
  elder: '老年人',
  pregnant: '孕妇/哺乳期',
}

const DEMO_BARCODES = [
  { label: '999感冒灵', code: '6901234000011' },
  { label: '泰诺', code: '6901234000028' },
  { label: '布洛芬', code: '6901234000059' },
  { label: '头孢克肟', code: '6901234000073' },
  { label: '藿香正气水', code: '6901234000097' },
]

const ADD_MODES = [
  { key: 'barcode', label: '条码扫码', icon: ScanBarcode },
  { key: 'ocr', label: 'OCR 拍照识别', icon: Camera },
  { key: 'manual', label: '手动录入', icon: FileEdit },
]

const dialogRef = ref(null)
const addMode = ref('barcode')
const intakeStep = ref('identify') // 'identify' | 'confirm'
const intakeSource = ref(null) // null | 'barcode' | 'ocr'
const changingMedicine = ref(false)
const manuallySwitched = ref(false)
const recognizedBarcode = ref('')

const barcodeInput = ref('')
const barcodeFeedback = ref('')
const barcodeMatchedMed = ref(null)
const ocrMatchedMed = ref(null)
const ocrHint = ref('')
const ocrNote = ref('')
const ocrConfidence = ref(null)
const ocrExpiryUnverified = ref(false)
const ocrExpiryIsPast = ref(false)
const ocrCandidateDate = ref('')
const ocrAmbiguousCandidates = ref([])
const needsManualConfirm = ref(false)
const recognizing = ref(false)
const submitting = ref(false)
const intakeBusy = computed(() => recognizing.value || submitting.value)

const barcodeFileInputRef = ref(null)
const ocrFileInputRef = ref(null)
const medSearchInputRef = ref(null)

const form = reactive({
  medicine_id: null,
  expiry_date: '',
  quantity: 1,
  unit: '盒',
  location: '客厅药箱',
  batch_no: '',
})

const minQuantity = computed(() => (props.editingItem ? 0 : 1))

const isConfirmStep = computed(() => !props.editingItem && intakeStep.value === 'confirm')

const isStepTwoOrForm = computed(
  () => Boolean(props.editingItem) || isConfirmStep.value || addMode.value === 'manual',
)

const dialogTitle = computed(() => {
  if (props.editingItem) return '编辑库存药品'
  if (isConfirmStep.value) return '核对药品并入库'
  return '药品入库'
})

const dialogDescription = computed(() => {
  if (props.editingItem) {
    return `更新「${props.editingItem.medicine.name}」的效期、余量、存放位置或批号`
  }
  if (isConfirmStep.value) return ''
  return '扫码、拍照 OCR 或手动选择药品，快速登记到家庭药箱'
})

const ocrHasWarning = computed(() => {
  if (ocrExpiryUnverified.value || ocrExpiryIsPast.value || ocrAmbiguousCandidates.value.length > 0) {
    return true
  }
  if (ocrConfidence.value !== null && ocrConfidence.value < 0.7) return true
  return /未标注|生产日期|早于今天|已过期|多个|歧义|不同药品|未匹配|候选/.test(ocrNote.value)
})

const showOcrSafetyBanner = computed(
  () =>
    !props.editingItem &&
    intakeSource.value === 'ocr' &&
    (needsManualConfirm.value ||
      Boolean(ocrNote.value) ||
      ocrHasWarning.value ||
      Boolean(ocrCandidateDate.value) ||
      ocrAmbiguousCandidates.value.length > 0),
)

// Searchable Medicine Combobox State
const medComboboxRef = ref(null)
const medSearchQuery = ref('')
const medDropdownOpen = ref(false)
const medHighlightIdx = ref(0)

const selectedMedicine = computed(() => {
  if (!form.medicine_id) return null
  return (
    props.catalog.find((m) => Number(m.id) === Number(form.medicine_id)) ||
    (barcodeMatchedMed.value && Number(barcodeMatchedMed.value.id) === Number(form.medicine_id)
      ? barcodeMatchedMed.value
      : null) ||
    (ocrMatchedMed.value && Number(ocrMatchedMed.value.id) === Number(form.medicine_id)
      ? ocrMatchedMed.value
      : null) ||
    null
  )
})

const activeMedicine = computed(() => {
  if (props.editingItem) return props.editingItem.medicine || null
  if (!isStepTwoOrForm.value) return null
  return selectedMedicine.value
})

const showMedicineCombobox = computed(() => {
  if (props.editingItem) return false
  if (isConfirmStep.value) {
    return changingMedicine.value || !selectedMedicine.value
  }
  if (addMode.value === 'manual') {
    return changingMedicine.value || !selectedMedicine.value
  }
  return false
})

const contraindicationTags = computed(() => {
  const med = activeMedicine.value
  if (!med) return []
  const groups = (med.contraindicated_groups || []).map((g) => GROUP_LABELS[g] || g)
  const diseases = (med.contraindicated_diseases || []).filter(Boolean)
  return [...new Set([...groups, ...diseases])]
})

const existingStockSummary = computed(() => {
  if (props.editingItem || !activeMedicine.value || !props.inventoryItems.length) return null
  const medId = Number(activeMedicine.value.id)
  const matched = props.inventoryItems.filter((item) => Number(item.medicine_id) === medId)
  if (!matched.length) return null

  const active = matched.filter(
    (item) => Number(item.quantity) > 0 && item.status !== 'USED_UP' && item.status !== 'EXPIRED',
  )
  const expired = matched.filter((item) => item.status === 'EXPIRED' && Number(item.quantity) > 0)

  if (active.length > 0) {
    const totalQty = active.reduce((sum, item) => sum + (Number(item.quantity) || 0), 0)
    const units = [...new Set(active.map((item) => item.unit || '盒'))]
    const unitLabel = units.length === 1 ? units[0] : '份'
    const locations = [...new Set(active.map((item) => item.location).filter(Boolean))]
    const locHint = locations.length === 1 ? `（${locations[0]}）` : ''
    return {
      text: `药箱当前已有 ${totalQty} ${unitLabel}同款${locHint}，本次将作为新批次入库`,
    }
  }

  if (expired.length > 0) {
    return {
      text: `药箱中有 ${expired.length} 笔同款已过期记录，本次将作为新批次入库`,
    }
  }

  return null
})

function formatLocalIsoDate(dateObj) {
  const y = dateObj.getFullYear()
  const m = String(dateObj.getMonth() + 1).padStart(2, '0')
  const d = String(dateObj.getDate()).padStart(2, '0')
  return `${y}-${m}-${d}`
}

function computeDateMonthsFromToday(months) {
  const now = new Date()
  const targetYear = now.getFullYear()
  const targetMonthZeroBased = now.getMonth() + months
  const day = now.getDate()
  const lastDayOfTargetMonth = new Date(targetYear, targetMonthZeroBased + 1, 0).getDate()
  const clampedDay = Math.min(day, lastDayOfTargetMonth)
  return formatLocalIsoDate(new Date(targetYear, targetMonthZeroBased, clampedDay))
}

const quickExpiryOptions = computed(() => {
  // Recompute whenever dialog opens so dates stay fresh across midnight
  void props.open
  return QUICK_EXPIRY_PRESETS.map((preset) => ({
    label: preset.label,
    date: computeDateMonthsFromToday(preset.months),
  }))
})

const expiryPreview = computed(() => {
  const raw = String(form.expiry_date || '').trim()
  if (!raw) return null
  const meta = getExpiryMeta({ expiry_date: raw, quantity: Math.max(1, Number(form.quantity) || 1) })
  if (typeof meta.daysLeft !== 'number' || !Number.isFinite(meta.daysLeft)) return null

  let previewText = meta.label
  if (meta.status === 'EXPIRED') {
    previewText = meta.daysLeft === 0 ? '今日到期 · 已临过期' : `已过期 ${Math.abs(meta.daysLeft)} 天`
  } else if (meta.status === 'EXPIRING') {
    previewText = `剩余 ${meta.daysLeft} 天 · 临期提醒`
  } else {
    previewText = `剩余约 ${meta.daysLeft} 天 · 状态正常`
  }

  return {
    ...meta,
    previewText,
  }
})

const filteredCatalog = computed(() => {
  const kw = medSearchQuery.value.trim().toLowerCase()
  if (!kw) return props.catalog
  return props.catalog.filter((med) => {
    const ingText = (med.ingredients || []).map((i) => `${i.name} ${i.category || ''}`).join(' ')
    const haystack = `${med.name} ${med.generic_name || ''} ${med.specification || ''} ${med.barcode || ''} ${ingText}`.toLowerCase()
    return haystack.includes(kw)
  })
})

watch(medSearchQuery, () => {
  medHighlightIdx.value = 0
  if (medSearchQuery.value && !medDropdownOpen.value) {
    medDropdownOpen.value = true
  }
})

function formatIngredientDetail(ing) {
  if (!ing) return ''
  const dose = Number(ing.dose_per_unit_mg)
  if (!Number.isFinite(dose) || dose <= 0) return ing.name
  const rawUnit = String(ing.unit_desc || '').trim()
  const cleanUnit = rawUnit.startsWith('每') ? rawUnit.slice(1) : rawUnit
  return cleanUnit ? `${ing.name} ${dose}mg/${cleanUnit}` : `${ing.name} ${dose}mg`
}

function formatIngredientsLine(med) {
  return (med?.ingredients || []).map(formatIngredientDetail).join(' · ')
}

function scrollDialogToTop() {
  nextTick(() => {
    dialogRef.value?.scrollBodyToTop?.()
  })
}

function openMedDropdown() {
  medDropdownOpen.value = true
  medHighlightIdx.value = 0
}

function toggleMedDropdown() {
  medDropdownOpen.value = !medDropdownOpen.value
  if (medDropdownOpen.value) medHighlightIdx.value = 0
}

function selectMedicine(med) {
  const prevBarcodeMedId = barcodeMatchedMed.value ? Number(barcodeMatchedMed.value.id) : null
  if (isConfirmStep.value && intakeSource.value === 'barcode' && prevBarcodeMedId !== Number(med.id)) {
    manuallySwitched.value = true
  }
  form.medicine_id = med.id
  medSearchQuery.value = ''
  medDropdownOpen.value = false
  changingMedicine.value = false
}

function clearSelectedMedicine() {
  form.medicine_id = null
  barcodeMatchedMed.value = null
  ocrMatchedMed.value = null
  medSearchQuery.value = ''
  medDropdownOpen.value = true
}

function startChangingMedicine() {
  changingMedicine.value = true
  medSearchQuery.value = ''
  medDropdownOpen.value = true
  nextTick(() => {
    medSearchInputRef.value?.focus?.()
  })
}

function toggleChangeMedicine() {
  if (changingMedicine.value && selectedMedicine.value) {
    changingMedicine.value = false
    medDropdownOpen.value = false
    medSearchQuery.value = ''
  } else {
    startChangingMedicine()
  }
}

function switchToManualFallback() {
  barcodeFeedback.value = ''
  addMode.value = 'manual'
  changingMedicine.value = true
  nextTick(() => {
    medDropdownOpen.value = true
    medSearchInputRef.value?.focus?.()
  })
}

function applyQuickExpiry(isoDate) {
  if (!isoDate || submitting.value) return
  form.expiry_date = isoDate
}

function handleMedKeydown(event) {
  const list = filteredCatalog.value
  if (event.key === 'ArrowDown') {
    event.preventDefault()
    if (!medDropdownOpen.value) {
      medDropdownOpen.value = true
      medHighlightIdx.value = 0
      return
    }
    if (list.length) {
      medHighlightIdx.value = (medHighlightIdx.value + 1) % list.length
    }
  } else if (event.key === 'ArrowUp') {
    event.preventDefault()
    if (list.length) {
      medHighlightIdx.value = (medHighlightIdx.value - 1 + list.length) % list.length
    }
  } else if (event.key === 'Enter' && medDropdownOpen.value && list[medHighlightIdx.value]) {
    event.preventDefault()
    selectMedicine(list[medHighlightIdx.value])
  } else if (event.key === 'Escape' && medDropdownOpen.value) {
    event.preventDefault()
    event.stopPropagation()
    medDropdownOpen.value = false
  }
}

function handleDocumentPointerDown(event) {
  if (!medDropdownOpen.value || !medComboboxRef.value) return
  if (!medComboboxRef.value.contains(event.target)) {
    medDropdownOpen.value = false
  }
}

// Camera Composables (Cross-Exclusive Camera Lifecycle)
let stopBarcodeRef = async () => {}
let stopOcrRef = async () => {}

const {
  videoRef: barcodeVideoRef,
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
  clearError: clearBarcodeError,
} = useBarcodeScanner({
  readerId: 'medbox-barcode-reader',
  onBeforeStart: () => stopOcrRef(),
  onDecoded: async (code) => {
    barcodeInput.value = code
    toast.success(`已自动扫入条码：${code}`)
    await handleBarcodeScan()
  },
})

const {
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
  clearError: clearOcrError,
} = useOcrCamera({
  onBeforeStart: () => stopBarcodeRef(),
})

stopBarcodeRef = stopScanner
stopOcrRef = stopCamera

async function stopAllCameras() {
  await Promise.all([stopScanner(), stopCamera()])
}

async function handleCaptureAndDecode() {
  const res = await captureAndDecode()
  if (!res.code && res.message) {
    toast.warning(res.message)
  }
}

function triggerBarcodeFileUpload() {
  barcodeFileInputRef.value?.click()
}

async function handleBarcodeFileChange(event) {
  const file = event.target.files?.[0]
  event.target.value = ''
  if (!file) return
  const res = await decodeImageFile(file)
  if (!res.code && res.message) {
    toast.warning(res.message)
  }
}

function triggerOcrFileUpload() {
  ocrFileInputRef.value?.click()
}

function onOcrFileChange(event) {
  const file = event.target.files?.[0] || null
  event.target.value = ''
  setUploadedFile(file)
}

async function handleCaptureOcrPhoto() {
  const res = await capturePhoto()
  if (res.reason === 'ok') {
    toast.success(res.message || '已拍摄药盒照片，可点击「开始 OCR 解析」提取信息')
  } else if (res.message) {
    toast.warning(res.message)
  }
}

// Barcode Lookup & OCR Extraction
async function quickScan(code) {
  if (intakeBusy.value) return
  barcodeInput.value = code
  await handleBarcodeScan()
}

async function handleBarcodeScan() {
  if (intakeBusy.value) return
  const code = barcodeInput.value.trim()
  if (!code) {
    toast.warning('请输入或扫描条形码')
    return
  }
  recognizing.value = true
  barcodeFeedback.value = ''
  try {
    const res = await medicinesApi.scanBarcode(code)
    const matched = res?.found && res.medicine ? res.medicine : null
    if (matched) {
      if (Number(matched.id) !== Number(form.medicine_id)) {
        form.expiry_date = ''
      }
      form.medicine_id = matched.id
      barcodeMatchedMed.value = matched
      ocrMatchedMed.value = null
      recognizedBarcode.value = matched.barcode || code
      medSearchQuery.value = ''
      medDropdownOpen.value = false
      changingMedicine.value = false
      manuallySwitched.value = false
      needsManualConfirm.value = false
      ocrNote.value = ''
      ocrConfidence.value = null
      ocrExpiryUnverified.value = false
      ocrExpiryIsPast.value = false
      ocrCandidateDate.value = ''
      ocrAmbiguousCandidates.value = []
      intakeSource.value = 'barcode'
      intakeStep.value = 'confirm'
      await stopAllCameras()
      scrollDialogToTop()
      toast.success(res.message || `已识别药品：${matched.name}`)
    } else {
      barcodeMatchedMed.value = null
      barcodeFeedback.value =
        res?.message || '未在本地标准药品库中匹配到该条形码，请核对条码或切换手动录入。'
      toast.warning(barcodeFeedback.value)
    }
  } catch (err) {
    barcodeFeedback.value = extractApiError(err, '条码查询失败，请重试或手动选择药品。')
    toast.error(barcodeFeedback.value)
  } finally {
    recognizing.value = false
  }
}

async function handleOcr() {
  if (intakeBusy.value) return
  if (!capturedFile.value && !ocrHint.value.trim()) {
    toast.warning('请先拍摄/上传药盒照片，或填写补充关键词提示')
    return
  }
  const fd = new FormData()
  if (capturedFile.value) fd.append('file', capturedFile.value)
  fd.append('hint_text', ocrHint.value.trim())

  recognizing.value = true
  try {
    const draft = await medicinesApi.ocrExtract(fd)
    ocrNote.value = String(draft?.ocr_note || draft?.note || '').trim()
    ocrConfidence.value = typeof draft?.confidence === 'number' ? draft.confidence : null
    ocrExpiryUnverified.value = Boolean(draft?.expiry_date_unverified)
    ocrExpiryIsPast.value = Boolean(draft?.expiry_date_is_past)
    ocrAmbiguousCandidates.value = Array.isArray(draft?.ambiguous_candidates)
      ? draft.ambiguous_candidates
      : []
    needsManualConfirm.value = Boolean(draft?.needs_manual_confirm ?? true)
    barcodeMatchedMed.value = null
    ocrMatchedMed.value = null
    recognizedBarcode.value = ''

    if (draft?.matched_medicine_id) {
      form.medicine_id = draft.matched_medicine_id
      medSearchQuery.value = ''
      medDropdownOpen.value = false
      changingMedicine.value = false

      const inCatalog = props.catalog.some(
        (m) => Number(m.id) === Number(draft.matched_medicine_id),
      )
      if (!inCatalog) {
        try {
          ocrMatchedMed.value = await medicinesApi.get(draft.matched_medicine_id)
        } catch {
          // Non-fatal: catalog or manual picker still works
        }
      }
    } else {
      form.medicine_id = null
      changingMedicine.value = true
    }

    const rawDate = draft?.expiry_date ? String(draft.expiry_date) : ''
    if (rawDate && (ocrExpiryUnverified.value || ocrExpiryIsPast.value)) {
      // Never auto-default unverified or past dates into expiry_date without explicit user confirmation
      form.expiry_date = ''
      ocrCandidateDate.value = rawDate
    } else {
      form.expiry_date = rawDate
      ocrCandidateDate.value = ''
    }

    if (draft?.batch_no) form.batch_no = draft.batch_no
    if (draft?.location) form.location = draft.location
    if (typeof draft?.quantity === 'number' && draft.quantity >= 1) {
      form.quantity = draft.quantity
    }

    intakeSource.value = 'ocr'
    intakeStep.value = 'confirm'
    await stopAllCameras()
    scrollDialogToTop()

    if (ocrAmbiguousCandidates.value.length > 0) {
      toast.warning('识别到多个候选药品，请在提示栏中手动选择对应药品')
    } else if (draft?.matched_medicine_id) {
      toast.success(`已提取草稿：${draft.name || '已匹配标准药品'}，请核对后入库`)
    } else {
      toast.info('已提取草稿，请手动选择标准药品并核对有效期')
    }
  } catch (err) {
    toast.error(extractApiError(err, 'OCR 解析失败，请重试或手动填写'))
  } finally {
    recognizing.value = false
  }
}

function handleRescan() {
  if (intakeBusy.value) return
  const targetMode = intakeSource.value === 'ocr' ? 'ocr' : 'barcode'
  resetIntakeTransientState()
  form.medicine_id = null
  form.expiry_date = ''
  addMode.value = targetMode
  intakeStep.value = 'identify'
  intakeSource.value = null
  scrollDialogToTop()
}

// Form Stepper & Dialog Lifecycle
function stepFormQuantity(delta) {
  const current = Number.isFinite(Number(form.quantity)) ? Number(form.quantity) : minQuantity.value
  form.quantity = Math.max(minQuantity.value, Math.min(99, current + delta))
}

function clampFormQuantity() {
  const parsed = Number.parseInt(String(form.quantity), 10)
  if (!Number.isFinite(parsed)) {
    form.quantity = minQuantity.value
  } else {
    form.quantity = Math.max(minQuantity.value, Math.min(99, parsed))
  }
}

function applyCandidateExpiryDate() {
  if (!ocrCandidateDate.value) return
  form.expiry_date = ocrCandidateDate.value
  ocrCandidateDate.value = ''
}

function selectCandidateByName(name) {
  const matched = props.catalog.find((m) => m.name === name)
  if (matched) {
    selectMedicine(matched)
    ocrAmbiguousCandidates.value = []
    toast.success(`已选定标准药品：${matched.name}`)
  } else {
    changingMedicine.value = true
    medSearchQuery.value = name
    medDropdownOpen.value = true
  }
}

function resetIntakeTransientState() {
  clearBarcodeError()
  clearOcrError()
  clearCapture()
  intakeStep.value = 'identify'
  intakeSource.value = null
  changingMedicine.value = false
  manuallySwitched.value = false
  recognizedBarcode.value = ''
  barcodeInput.value = ''
  barcodeFeedback.value = ''
  barcodeMatchedMed.value = null
  ocrMatchedMed.value = null
  ocrHint.value = ''
  ocrNote.value = ''
  ocrConfidence.value = null
  ocrExpiryUnverified.value = false
  ocrExpiryIsPast.value = false
  ocrCandidateDate.value = ''
  ocrAmbiguousCandidates.value = []
  needsManualConfirm.value = false
  medSearchQuery.value = ''
  medDropdownOpen.value = false
  medHighlightIdx.value = 0
}

function initializeForm() {
  resetIntakeTransientState()
  if (props.editingItem) {
    form.medicine_id = props.editingItem.medicine_id
    form.expiry_date = props.editingItem.expiry_date || ''
    form.quantity = props.editingItem.quantity ?? 1
    form.unit = props.editingItem.unit || '盒'
    form.location = props.editingItem.location || '客厅药箱'
    form.batch_no = props.editingItem.batch_no || ''
  } else {
    const prefillId = Number(props.initialMedicineId)
    const hasPrefill = Number.isInteger(prefillId) && prefillId > 0
    addMode.value = hasPrefill ? 'manual' : (preferences.defaultAddMode || 'barcode')
    form.medicine_id = hasPrefill ? prefillId : null
    form.expiry_date = ''
    form.quantity = 1
    form.unit = '盒'
    form.location = preferences.defaultLocation || '客厅药箱'
    form.batch_no = ''
  }
  scrollDialogToTop()
}

function handleOpenChange(nextOpen) {
  if (!nextOpen && intakeBusy.value) return
  emit('update:open', nextOpen)
}

function handleDialogClosed() {
  stopAllCameras()
  medDropdownOpen.value = false
}

async function submitInventory() {
  if (intakeBusy.value) return
  clampFormQuantity()

  if (!props.editingItem && !form.medicine_id) {
    toast.warning('请选择标准药品')
    changingMedicine.value = true
    medDropdownOpen.value = true
    return
  }
  if (!form.expiry_date) {
    toast.warning('请填写有效期至日期')
    return
  }

  submitting.value = true
  try {
    if (props.editingItem) {
      await inventoryApi.update(props.editingItem.id, {
        expiry_date: form.expiry_date,
        quantity: form.quantity,
        unit: form.unit || '盒',
        location: form.location.trim() || '客厅药箱',
        batch_no: form.batch_no.trim(),
      })
      toast.success(`已更新「${props.editingItem.medicine.name}」`)
    } else {
      await inventoryApi.create({
        medicine_id: form.medicine_id,
        expiry_date: form.expiry_date,
        quantity: form.quantity,
        unit: form.unit || '盒',
        location: form.location.trim() || '客厅药箱',
        batch_no: form.batch_no.trim(),
      })
      toast.success('药品已成功入库')
    }

    emit('update:open', false)
    emit('saved')
  } catch (error) {
    if (error?.response?.status >= 400 && error.response.status < 500) {
      toast.error(extractApiError(error, '资料未通过校验，请检查所填内容'))
    } else {
      toast.error(extractApiError(error, '保存未能确认，请先查看库存列表后再决定是否重试'))
    }
  } finally {
    submitting.value = false
  }
}

watch(addMode, () => {
  stopAllCameras()
  barcodeFeedback.value = ''
})

watch(
  () => props.open,
  (isOpen) => {
    if (isOpen) {
      initializeForm()
    } else {
      stopAllCameras()
      medDropdownOpen.value = false
    }
  },
)

onMounted(() => {
  if (typeof document !== 'undefined') {
    document.addEventListener('pointerdown', handleDocumentPointerDown)
  }
})

onBeforeUnmount(() => {
  if (typeof document !== 'undefined') {
    document.removeEventListener('pointerdown', handleDocumentPointerDown)
  }
  stopAllCameras()
})
</script>

<style scoped>
.barcode-reader :deep(video) {
  width: 100%;
  height: 100%;
  border-radius: 0.5rem;
  object-fit: cover;
}

.barcode-scan-line {
  animation: barcode-sweep 2.1s ease-in-out infinite;
}

@keyframes barcode-sweep {
  0%,
  100% {
    transform: translateY(-34px);
    opacity: 0.72;
  }
  50% {
    transform: translateY(34px);
    opacity: 1;
  }
}
</style>

<style>
html.large-mode .medbox-quick-expiry-grid,
html.elderly-mode .medbox-quick-expiry-grid {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

@media (min-width: 640px) {
  html.large-mode .medbox-quick-expiry-grid,
  html.elderly-mode .medbox-quick-expiry-grid {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }
}
</style>
