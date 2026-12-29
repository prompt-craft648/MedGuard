<template>
  <UiDialog
    :open="open"
    :title="editingItem ? '编辑库存药品' : '药品入库'"
    :description="
      editingItem
        ? `更新「${editingItem.medicine.name}」的效期、余量、存放位置或批号`
        : '支持手动选择标准药品、69 条码扫描识别或拍照 OCR 自动提取草稿'
    "
    max-width="640px"
    :closable="!intakeBusy"
    @update:open="handleOpenChange"
    @close="handleDialogClosed"
  >
    <div class="space-y-5">
      <!-- 3-Segment Add Mode Switcher (Add Mode Only) -->
      <div
        v-if="!editingItem"
        role="tablist"
        aria-label="选择入库方式"
        class="grid grid-cols-3 gap-1 rounded-xl border border-zinc-200/80 bg-zinc-100/85 p-1 dark:border-zinc-800 dark:bg-zinc-900"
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
              'inline-flex cursor-pointer items-center justify-center gap-1.5 rounded-lg px-2.5 py-2 text-xs font-medium transition-all duration-150 disabled:pointer-events-none disabled:opacity-50 sm:text-sm',
              addMode === mode.key
                ? 'bg-white text-zinc-950 shadow-[0_1px_2px_rgba(0,0,0,0.06)] dark:bg-zinc-800 dark:text-zinc-50'
                : 'text-zinc-600 hover:text-zinc-950 dark:text-zinc-400 dark:hover:text-zinc-100',
            )
          "
          @click="addMode = mode.key"
        >
          <component :is="mode.icon" class="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          <span class="truncate">{{ mode.label }}</span>
        </button>
      </div>

      <!-- Mode Panel 1: Barcode Scanning -->
      <section
        v-if="!editingItem && addMode === 'barcode'"
        class="space-y-3.5 rounded-xl border border-zinc-200/80 bg-zinc-50/60 p-4 dark:border-zinc-800 dark:bg-zinc-900/40"
        aria-label="条码扫码识别"
      >
        <!-- Manual / Scanner Input -->
        <div class="space-y-1.5">
          <label
            for="barcode-input"
            class="block text-xs font-medium text-zinc-700 dark:text-zinc-300"
          >
            药品条形码
          </label>
          <div class="flex items-center gap-2">
            <UiInput
              id="barcode-input"
              v-model="barcodeInput"
              placeholder="输入或扫描 69 开头条形码..."
              clearable
              :disabled="intakeBusy"
              class="flex-1"
              @enter="handleBarcodeScan"
            >
              <template #prefix>
                <ScanBarcode class="h-4 w-4" aria-hidden="true" />
              </template>
            </UiInput>
            <UiButton
              variant="default"
              size="md"
              :loading="recognizing"
              :disabled="submitting"
              @click="handleBarcodeScan"
            >
              查条码
            </UiButton>
          </div>
        </div>

        <!-- Demo Quick-Fill Barcode Chips + Honest Demo Notice -->
        <div class="space-y-1.5">
          <div class="flex flex-wrap items-center gap-1.5">
            <span class="mr-0.5 text-[11px] font-medium text-zinc-500 dark:text-zinc-400">
              演示快捷条码:
            </span>
            <button
              v-for="demo in DEMO_BARCODES"
              :key="demo.code"
              type="button"
              :disabled="intakeBusy"
              class="inline-flex cursor-pointer items-center rounded-md border border-zinc-200/90 bg-white px-2.5 py-1 text-xs font-medium text-zinc-700 transition-colors hover:border-zinc-300 hover:bg-zinc-100 hover:text-zinc-950 disabled:pointer-events-none disabled:opacity-50 dark:border-zinc-700/80 dark:bg-zinc-900 dark:text-zinc-300 dark:hover:border-zinc-600 dark:hover:bg-zinc-800 dark:hover:text-zinc-50"
              @click="quickScan(demo.code)"
            >
              {{ demo.label }}
            </button>
          </div>
          <p class="text-[11px] leading-relaxed text-zinc-500 dark:text-zinc-400">
            快捷条码为系统内置演示码，真实药盒请直接点击下方开启摄像头扫码
          </p>
        </div>

        <!-- Live Camera & Image Decode Controls -->
        <div class="space-y-2.5 border-t border-zinc-200/70 pt-3 dark:border-zinc-800">
          <div class="flex flex-wrap items-center gap-2">
            <UiButton
              v-if="!scannerActive"
              variant="outline"
              size="sm"
              :loading="scannerStarting"
              :disabled="intakeBusy || barcodeDecoding"
              @click="startScanner()"
            >
              <Camera class="h-3.5 w-3.5" aria-hidden="true" />
              <span>开启摄像头扫码</span>
            </UiButton>

            <template v-else>
              <UiButton
                variant="default"
                size="sm"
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
            </template>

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

            <input
              ref="barcodeFileInputRef"
              type="file"
              accept="image/*"
              class="hidden"
              @change="handleBarcodeFileChange"
            />

            <select
              v-if="availableCameras.length > 1"
              :value="selectedCameraId"
              aria-label="选择摄像头设备"
              class="h-8 max-w-[200px] rounded-lg border border-zinc-200 bg-white px-2.5 text-xs text-zinc-700 focus:border-zinc-400 focus:outline-none dark:border-zinc-700 dark:bg-zinc-900 dark:text-zinc-200"
              @change="switchCamera($event.target.value)"
            >
              <option
                v-for="cam in availableCameras"
                :key="cam.id"
                :value="cam.id"
              >
                {{ cam.label || `摄像头 ${cam.id.slice(0, 6)}` }}
              </option>
            </select>
          </div>

          <!-- Camera Error Alert -->
          <div
            v-if="cameraError"
            role="alert"
            class="flex items-start gap-2 rounded-lg border border-amber-200/80 bg-amber-50 px-3 py-2 text-xs text-amber-800 dark:border-amber-900/60 dark:bg-amber-950/40 dark:text-amber-200"
          >
            <AlertTriangle class="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            <span class="leading-relaxed">{{ cameraError }}</span>
          </div>

          <!-- Live Barcode Reader Viewport -->
          <div
            v-show="scannerActive"
            class="overflow-hidden rounded-xl border border-zinc-200 bg-zinc-950 p-2 dark:border-zinc-800"
          >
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
                <div class="relative h-[58%] w-[86%] rounded-lg border border-white/30 shadow-[0_0_0_9999px_rgba(0,0,0,0.34)]">
                  <span class="absolute -top-0.5 -left-0.5 h-4 w-4 rounded-tl border-t-2 border-l-2 border-emerald-400" />
                  <span class="absolute -top-0.5 -right-0.5 h-4 w-4 rounded-tr border-t-2 border-r-2 border-emerald-400" />
                  <span class="absolute -bottom-0.5 -left-0.5 h-4 w-4 rounded-bl border-b-2 border-l-2 border-emerald-400" />
                  <span class="absolute -bottom-0.5 -right-0.5 h-4 w-4 rounded-br border-b-2 border-r-2 border-emerald-400" />
                  <span class="barcode-scan-line absolute inset-x-2 top-1/2 h-[2px] -translate-y-1/2 rounded-full bg-emerald-400/90 shadow-[0_0_8px_rgba(52,211,153,0.9)]" />
                </div>
              </div>

              <!-- Live Status Pill + Zoom / Torch Controls -->
              <div class="absolute inset-x-2 bottom-2 flex items-center justify-between gap-2">
                <span class="inline-flex items-center gap-1.5 rounded-md bg-black/65 px-2 py-1 text-[11px] font-medium text-zinc-100 backdrop-blur-xs">
                  <span class="h-1.5 w-1.5 animate-pulse rounded-full bg-emerald-400" />
                  <span class="num-tabular">{{ scannerResolution || '高清对焦中' }}</span>
                </span>

                <div class="flex items-center gap-1" @click.stop>
                  <template v-if="zoomSupported && zoomOptions.length > 1">
                    <button
                      v-for="z in zoomOptions"
                      :key="z"
                      type="button"
                      data-compact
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
                    data-compact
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
              正在自动识别条码（{{ scannerEngine }}）… 将 69 条码对准框内（横竖均可），轻点画面可重新对焦；近距模糊时可点 1.5×/2× 放大
            </p>
          </div>
        </div>

        <!-- Barcode Match Preview / Inline Feedback -->
        <div
          v-if="barcodeMatchedMed"
          class="flex items-start gap-2.5 rounded-lg border border-emerald-200/80 bg-emerald-50/70 px-3 py-2.5 text-xs dark:border-emerald-900/60 dark:bg-emerald-950/40"
        >
          <CheckCircle2 class="mt-0.5 h-4 w-4 shrink-0 text-emerald-600 dark:text-emerald-400" aria-hidden="true" />
          <div class="min-w-0 flex-1">
            <div class="font-semibold text-emerald-900 dark:text-emerald-200">
              已匹配：{{ barcodeMatchedMed.name }}
              <span class="font-normal text-emerald-700 dark:text-emerald-300">
                （{{ barcodeMatchedMed.specification }}）
              </span>
            </div>
            <div
              v-if="barcodeMatchedMed.ingredients?.length"
              class="mt-0.5 truncate text-[11px] text-emerald-800/80 dark:text-emerald-300/80"
            >
              有效成分：{{ formatIngredientsLine(barcodeMatchedMed) }}
            </div>
          </div>
        </div>
        <div
          v-else-if="barcodeFeedback"
          class="flex items-start gap-2 rounded-lg border border-amber-200/80 bg-amber-50/80 px-3 py-2 text-xs text-amber-800 dark:border-amber-900/60 dark:bg-amber-950/40 dark:text-amber-200"
        >
          <AlertTriangle class="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          <span>{{ barcodeFeedback }}</span>
        </div>
      </section>

      <!-- Mode Panel 2: OCR Photo Recognition -->
      <section
        v-if="!editingItem && addMode === 'ocr'"
        class="space-y-3.5 rounded-xl border border-zinc-200/80 bg-zinc-50/60 p-4 dark:border-zinc-800 dark:bg-zinc-900/40"
        aria-label="OCR 拍照识别"
      >
        <p class="text-xs leading-relaxed text-zinc-500 dark:text-zinc-400">
          支持开启后置摄像头直接拍摄药盒，或从相册上传照片，并可补充关键词提示辅助提取药品与有效期草稿。
        </p>

        <!-- Camera & Upload Controls -->
        <div class="flex flex-wrap items-center gap-2">
          <UiButton
            v-if="!ocrCameraActive"
            variant="outline"
            size="sm"
            :disabled="intakeBusy"
            @click="startCamera"
          >
            <Camera class="h-3.5 w-3.5" aria-hidden="true" />
            <span>开启拍照识别</span>
          </UiButton>
          <template v-else>
            <UiButton variant="default" size="sm" @click="handleCaptureOcrPhoto">
              <Camera class="h-3.5 w-3.5" aria-hidden="true" />
              <span>拍照截取</span>
            </UiButton>
            <UiButton variant="outline" size="sm" @click="stopCamera">
              <VideoOff class="h-3.5 w-3.5" aria-hidden="true" />
              <span>关闭摄像头</span>
            </UiButton>
          </template>

          <UiButton
            variant="subtle"
            size="sm"
            :disabled="intakeBusy"
            @click="triggerOcrFileUpload"
          >
            <ImagePlus class="h-3.5 w-3.5" aria-hidden="true" />
            <span>上传药盒照片</span>
          </UiButton>

          <input
            ref="ocrFileInputRef"
            type="file"
            accept="image/*"
            capture="environment"
            class="hidden"
            @change="onOcrFileChange"
          />
        </div>

        <!-- OCR Camera Error -->
        <div
          v-if="ocrCameraError"
          role="alert"
          class="flex items-start gap-2 rounded-lg border border-amber-200/80 bg-amber-50 px-3 py-2 text-xs text-amber-800 dark:border-amber-900/60 dark:bg-amber-950/40 dark:text-amber-200"
        >
          <AlertTriangle class="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          <span class="leading-relaxed">{{ ocrCameraError }}</span>
        </div>

        <!-- Live Rear Camera Preview -->
        <div
          v-show="ocrCameraActive"
          class="overflow-hidden rounded-xl border border-zinc-200 bg-black dark:border-zinc-800"
        >
          <video
            ref="videoRef"
            class="max-h-60 w-full object-cover"
            autoplay
            playsinline
            muted
          />
        </div>
        <canvas ref="canvasRef" class="hidden" />

        <!-- Captured / Uploaded Photo Preview -->
        <div
          v-if="previewUrl"
          class="flex items-center gap-3 rounded-lg border border-zinc-200/80 bg-white p-2.5 dark:border-zinc-800 dark:bg-[#111113]"
        >
          <img
            :src="previewUrl"
            alt="药盒照片预览"
            class="h-14 w-20 shrink-0 rounded-md border border-zinc-200/80 object-cover dark:border-zinc-700"
          />
          <div class="min-w-0 flex-1">
            <div class="truncate text-xs font-medium text-zinc-900 dark:text-zinc-100">
              {{ capturedFile?.name || 'camera_medbox_capture.jpg' }}
            </div>
            <div class="mt-0.5 text-[11px] text-zinc-500 dark:text-zinc-400">
              已就绪，点击「开始 OCR 解析」自动填充下方表单
            </div>
          </div>
          <button
            type="button"
            aria-label="移除照片"
            class="inline-flex h-8 w-8 shrink-0 cursor-pointer items-center justify-center rounded-md text-zinc-400 hover:bg-zinc-100 hover:text-zinc-700 dark:text-zinc-400 dark:hover:bg-zinc-800 dark:hover:text-zinc-200"
            @click="clearCapture"
          >
            <X class="h-3.5 w-3.5" />
          </button>
        </div>

        <!-- Optional Hint Text + Extract CTA -->
        <div class="space-y-1.5">
          <label
            for="ocr-hint-input"
            class="block text-xs font-medium text-zinc-700 dark:text-zinc-300"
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
              :loading="recognizing"
              :disabled="submitting"
              class="shrink-0"
              @click="handleOcr"
            >
              <Sparkles class="h-3.5 w-3.5" aria-hidden="true" />
              <span>开始 OCR 解析</span>
            </UiButton>
          </div>
        </div>
      </section>

      <!-- Manual Confirmation Banner after Barcode / OCR Draft -->
      <div
        v-if="!editingItem && (needsManualConfirm || ocrNote)"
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
            <span
              v-if="ocrConfidence !== null"
              class="num-tabular text-[11px] font-medium text-amber-700 dark:text-amber-300"
            >
              置信度 {{ Math.round(ocrConfidence * 100) }}%
            </span>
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
            <span class="num-tabular text-[11px] text-amber-800 dark:text-amber-200">
              未自动填入候选日期：<strong>{{ ocrCandidateDate }}</strong>（请核对药盒是否为有效期）
            </span>
            <button
              type="button"
              class="cursor-pointer rounded-md border border-amber-400/80 bg-white/90 px-2.5 py-1 text-[11px] font-medium text-amber-900 transition-colors hover:bg-amber-100 dark:border-amber-700 dark:bg-amber-950/70 dark:text-amber-100 dark:hover:bg-amber-900/70"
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
            <span class="text-[11px] text-amber-800 dark:text-amber-200">点击确认对应药品：</span>
            <button
              v-for="candName in ocrAmbiguousCandidates"
              :key="candName"
              type="button"
              class="cursor-pointer rounded-md border border-amber-300 bg-white/90 px-2 py-1 text-[11px] font-medium text-amber-950 transition-colors hover:bg-amber-100 dark:border-amber-700 dark:bg-amber-950/70 dark:text-amber-100 dark:hover:bg-amber-900/70"
              @click="selectCandidateByName(candName)"
            >
              {{ candName }}
            </button>
          </div>
        </div>
      </div>

      <!-- Shared Add / Edit Form -->
      <form class="space-y-4" @submit.prevent="submitInventory">
        <!-- Field 1: Medicine Selector (Searchable in Add Mode, Read-Only Summary in Edit Mode) -->
        <div class="space-y-1.5">
          <label class="flex items-center justify-between text-xs font-medium text-zinc-700 dark:text-zinc-300">
            <span>
              标准药品
              <span v-if="!editingItem" class="text-rose-500">*</span>
            </span>
            <span v-if="!editingItem" class="num-tabular text-[11px] font-normal text-zinc-500 dark:text-zinc-400">
              共 {{ catalog.length }} 种标准药品
            </span>
          </label>

          <!-- Edit Mode Read-Only Medicine Summary -->
          <div
            v-if="editingItem"
            class="rounded-xl border border-zinc-200/80 bg-zinc-50/70 px-3.5 py-2.5 dark:border-zinc-800 dark:bg-zinc-900/50"
          >
            <div class="flex items-center gap-2">
              <Pill class="h-4 w-4 shrink-0 text-zinc-500 dark:text-zinc-400" aria-hidden="true" />
              <span class="text-sm font-semibold text-zinc-950 dark:text-zinc-50">
                {{ editingItem.medicine.name }}
              </span>
              <span class="text-xs text-zinc-500 dark:text-zinc-400">
                {{ editingItem.medicine.specification }}
              </span>
            </div>
            <div
              v-if="editingItem.medicine.ingredients?.length"
              class="mt-1 truncate text-xs text-zinc-500 dark:text-zinc-400"
            >
              有效成分：{{ formatIngredientsLine(editingItem.medicine) }}
            </div>
          </div>

          <!-- Add Mode: Searchable Combobox Selector -->
          <div v-else ref="medComboboxRef" class="space-y-1.5">
            <div class="relative">
              <UiInput
                v-model="medSearchQuery"
                :placeholder="selectedMedicine ? `${selectedMedicine.name}（${selectedMedicine.specification}）` : '搜索药名、通用名、成分或条码...'"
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
                    data-compact
                    aria-label="重新选择药品"
                    class="mr-0.5 inline-flex h-6 w-6 cursor-pointer items-center justify-center rounded text-zinc-400 hover:bg-zinc-100 hover:text-zinc-700 dark:text-zinc-400 dark:hover:bg-zinc-800 dark:hover:text-zinc-200"
                    @click="clearSelectedMedicine"
                  >
                    <X class="h-3.5 w-3.5" />
                  </button>
                  <button
                    type="button"
                    data-compact
                    aria-label="展开或收起药品列表"
                    class="inline-flex h-6 w-6 cursor-pointer items-center justify-center rounded text-zinc-400 hover:text-zinc-700 dark:text-zinc-400 dark:hover:text-zinc-200"
                    @click="toggleMedDropdown"
                  >
                    <ChevronDown
                      :class="cn('h-3.5 w-3.5 transition-transform duration-150', medDropdownOpen && 'rotate-180')"
                    />
                  </button>
                </template>
              </UiInput>
            </div>

            <!-- Selected Medicine Chip Preview when Dropdown Closed -->
            <div
              v-if="selectedMedicine && !medDropdownOpen"
              class="flex items-center justify-between gap-2 rounded-lg border border-zinc-200/80 bg-zinc-50/70 px-3 py-2 text-xs dark:border-zinc-800 dark:bg-zinc-900/50"
            >
              <div class="min-w-0 flex-1">
                <div class="flex items-center gap-1.5 font-medium text-zinc-900 dark:text-zinc-100">
                  <Check class="h-3.5 w-3.5 shrink-0 text-emerald-600 dark:text-emerald-400" aria-hidden="true" />
                  <span class="truncate">{{ selectedMedicine.name }}</span>
                  <span class="shrink-0 font-normal text-zinc-500 dark:text-zinc-400">
                    {{ selectedMedicine.specification }}
                  </span>
                </div>
                <div
                  v-if="selectedMedicine.ingredients?.length"
                  class="mt-0.5 truncate pl-5 text-[11px] text-zinc-500 dark:text-zinc-400"
                >
                  {{ formatIngredientsLine(selectedMedicine) }}
                </div>
              </div>
              <button
                type="button"
                class="shrink-0 cursor-pointer rounded px-2 py-1 text-xs font-medium text-zinc-600 hover:text-zinc-950 dark:text-zinc-400 dark:hover:text-zinc-100"
                @click="openMedDropdown"
              >
                更换
              </button>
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
                  <div class="flex items-center gap-2">
                    <span class="truncate text-sm font-medium text-zinc-900 dark:text-zinc-100">
                      {{ med.name }}
                    </span>
                    <span class="shrink-0 text-[11px] text-zinc-500 dark:text-zinc-400">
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
        </div>

        <!-- Field 2 & 3: Expiry Date + Quantity Stepper / Unit -->
        <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div class="space-y-1.5">
            <label
              for="inv-expiry-date"
              class="block text-xs font-medium text-zinc-700 dark:text-zinc-300"
            >
              有效期至 <span class="text-rose-500">*</span>
            </label>
            <UiInput
              id="inv-expiry-date"
              v-model="form.expiry_date"
              type="date"
              :disabled="submitting"
              class="num-tabular"
            />
          </div>

          <div class="space-y-1.5">
            <label
              for="inv-quantity"
              class="block text-xs font-medium text-zinc-700 dark:text-zinc-300"
            >
              库存数量与单位
            </label>
            <div class="flex flex-wrap items-center gap-2">
              <div class="inline-flex items-center gap-1">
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

              <div class="flex items-center gap-1">
                <button
                  v-for="u in UNIT_PRESETS"
                  :key="u"
                  type="button"
                  :disabled="submitting"
                  :class="
                    cn(
                      'h-8 cursor-pointer rounded-md border px-2.5 text-xs font-medium transition-colors',
                      form.unit === u
                        ? 'border-zinc-900 bg-zinc-900 text-white dark:border-zinc-100 dark:bg-zinc-100 dark:text-zinc-900'
                        : 'border-zinc-200 bg-white text-zinc-600 hover:bg-zinc-50 dark:border-zinc-800 dark:bg-[#111113] dark:text-zinc-400 dark:hover:bg-zinc-900',
                    )
                  "
                  @click="form.unit = u"
                >
                  {{ u }}
                </button>
              </div>
            </div>
          </div>
        </div>

        <!-- Field 4: Location (Quick Preset Pills + Custom Input) -->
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
                    : 'border-zinc-200/90 bg-zinc-50 text-zinc-600 hover:border-zinc-300 hover:bg-zinc-100 hover:text-zinc-900 dark:border-zinc-800 dark:bg-zinc-900/70 dark:text-zinc-400 dark:hover:border-zinc-700 dark:hover:text-zinc-100',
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

        <!-- Field 5: Batch Number -->
        <div class="space-y-1.5">
          <label
            for="inv-batch-no"
            class="block text-xs font-medium text-zinc-700 dark:text-zinc-300"
          >
            生产批号（选填）
          </label>
          <UiInput
            id="inv-batch-no"
            v-model="form.batch_no"
            placeholder="如 B202612"
            clearable
            :disabled="submitting"
            class="num-tabular"
          >
            <template #prefix>
              <Hash class="h-3.5 w-3.5" aria-hidden="true" />
            </template>
          </UiInput>
        </div>
      </form>
    </div>

    <template #footer>
      <UiButton
        variant="outline"
        size="md"
        :disabled="intakeBusy"
        @click="handleOpenChange(false)"
      >
        取消
      </UiButton>
      <UiButton
        variant="default"
        size="md"
        :disabled="recognizing"
        :loading="submitting"
        @click="submitInventory"
      >
        {{ editingItem ? '保存修改' : '确认入库' }}
      </UiButton>
    </template>
  </UiDialog>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { toast } from 'vue-sonner'
import {
  AlertTriangle,
  Camera,
  Check,
  CheckCircle2,
  ChevronDown,
  FileEdit,
  Hash,
  ImagePlus,
  MapPin,
  Minus,
  Pill,
  Plus,
  ScanBarcode,
  ScanLine,
  Search,
  Sparkles,
  Upload,
  VideoOff,
  X,
} from 'lucide-vue-next'
import { extractApiError, inventoryApi, medicinesApi } from '@/api'
import { cn } from '@/lib/utils'
import { useBarcodeScanner } from '@/composables/useBarcodeScanner'
import { useOcrCamera } from '@/composables/useOcrCamera'
import { usePreferences } from '@/composables/usePreferences'
import { UiBadge, UiButton, UiDialog, UiInput } from '@/components/ui'

const { preferences } = usePreferences()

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

const DEMO_BARCODES = [
  { label: '999感冒灵', code: '6901234000011' },
  { label: '泰诺', code: '6901234000028' },
  { label: '布洛芬', code: '6901234000059' },
  { label: '头孢克肟', code: '6901234000073' },
  { label: '藿香正气水', code: '6901234000097' },
]

const ADD_MODES = [
  { key: 'manual', label: '手动录入', icon: FileEdit },
  { key: 'barcode', label: '条码扫码', icon: ScanBarcode },
  { key: 'ocr', label: 'OCR 拍照识别', icon: Camera },
]

const addMode = ref('barcode')
const barcodeInput = ref('')
const barcodeFeedback = ref('')
const barcodeMatchedMed = ref(null)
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

const form = reactive({
  medicine_id: null,
  expiry_date: '',
  quantity: 1,
  unit: '盒',
  location: '客厅药箱',
  batch_no: '',
})

const minQuantity = computed(() => (props.editingItem ? 0 : 1))

const ocrHasWarning = computed(() => {
  if (ocrExpiryUnverified.value || ocrExpiryIsPast.value || ocrAmbiguousCandidates.value.length > 0) {
    return true
  }
  if (ocrConfidence.value !== null && ocrConfidence.value < 0.7) return true
  return /未标注|生产日期|早于今天|已过期|多个|歧义|不同药品|未匹配|候选/.test(ocrNote.value)
})

// Searchable Medicine Combobox State
const medComboboxRef = ref(null)
const medSearchQuery = ref('')
const medDropdownOpen = ref(false)
const medHighlightIdx = ref(0)

const selectedMedicine = computed(() => {
  if (!form.medicine_id) return null
  return props.catalog.find((m) => m.id === form.medicine_id) || barcodeMatchedMed.value || null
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

function formatIngredientPill(ing) {
  return ing.dose_per_unit_mg ? `${ing.name} ${ing.dose_per_unit_mg}mg` : ing.name
}

function formatIngredientsLine(med) {
  return (med?.ingredients || []).map(formatIngredientPill).join(' · ')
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
  form.medicine_id = med.id
  medSearchQuery.value = ''
  medDropdownOpen.value = false
}

function clearSelectedMedicine() {
  form.medicine_id = null
  barcodeMatchedMed.value = null
  medSearchQuery.value = ''
  medDropdownOpen.value = true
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
      if (matched.id !== form.medicine_id) {
        form.expiry_date = ''
      }
      form.medicine_id = matched.id
      barcodeMatchedMed.value = matched
      medSearchQuery.value = ''
      medDropdownOpen.value = false
      needsManualConfirm.value = true
      ocrNote.value = ''
      ocrConfidence.value = null
      ocrExpiryUnverified.value = false
      ocrExpiryIsPast.value = false
      ocrCandidateDate.value = ''
      ocrAmbiguousCandidates.value = []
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

    if (draft?.matched_medicine_id) {
      form.medicine_id = draft.matched_medicine_id
      medSearchQuery.value = ''
      medDropdownOpen.value = false
    } else {
      form.medicine_id = null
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
    medSearchQuery.value = name
    medDropdownOpen.value = true
  }
}

function resetIntakeTransientState() {
  clearBarcodeError()
  clearOcrError()
  clearCapture()
  barcodeInput.value = ''
  barcodeFeedback.value = ''
  barcodeMatchedMed.value = null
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
