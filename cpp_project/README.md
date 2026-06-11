# VisionClick - C++/Qt 桌面自动化编排工具

> 从 Python + PyQt5 + EasyOCR 重构而来。保留原有产品功能与 JSON 流程格式。
> 目标：Windows 打包体积 < 100 MB（取代 EasyOCR / PyAutoGUI 为 C++ 实现）

## 功能特性

- 编排式自动化流程（步骤 -> 操作），可保存为 JSON
- 操作类型：`ocr / click / input / copy / paste / copy_ocr_result / wait`
- 屏幕截图 + ROI 区域选择；点选坐标；全屏拖拽选区域
- Win32 `SendInput` 模拟鼠标键盘；支持单击 / 双击 / 长按 / 滑动
- 剪贴板中文输入
- 全局热键 `F1` 开始/暂停切换，`F2` 停止（Win32 `RegisterHotKey`）
- 日志面板实时显示执行过程
- OcrEngine 抽象接口，底层可插拔：当前提供 **ncnn + PaddleOCR mobile** 实现骨架
  （默认 stub 模式，不依赖 ncnn 也能完整跑通 UI / 流程 / 自动化）

## 技术栈

| 模块      | 技术                                     | 替代原 Python 部分           |
| --------- | ---------------------------------------- | ---------------------------- |
| UI        | Qt 5 / Qt 6 Widgets                      | PyQt5                        |
| 自动化    | Win32 `SendInput` + GDI `BitBlt` 截图    | PyAutoGUI                    |
| 剪贴板    | `OpenClipboard / SetClipboardData`       | pyperclip                    |
| 全局热键  | `RegisterHotKey` + `QAbstractNativeEventFilter` | pynput               |
| OCR       | `OcrEngine` 抽象接口 + ncnn + PaddleOCR mobile | EasyOCR（Tesseract 兼容接口） |
| 构建      | CMake 3.16+                              | pip / PyInstaller            |

## 目录结构

```
cpp_project/
├── CMakeLists.txt
├── README.md
├── include/
│   ├── stepdata.h             # Action/Step/JSON 序列化
│   ├── automation.h           # 自动化/热键 接口
│   ├── ocrengine.h            # OcrEngine 抽象接口 + OcrResult
│   ├── executor.h             # ExecutorThread 执行引擎
│   └── mainwindow.h           # 主窗口 UI
├── src/
│   ├── main.cpp
│   ├── stepdata.cpp
│   ├── automation_win32.cpp
│   ├── ocrengine_common.cpp   # OcrResult 辅助实现
│   ├── ocrengine_ncnn.cpp     # ncnn 实现 (stub + 真实代码占位)
│   ├── executor.cpp
│   └── mainwindow.cpp
└── models/                     # 存放 PaddleOCR mobile 模型
    ├── ch_ppocr_mobile_v2.0_det.param
    ├── ch_ppocr_mobile_v2.0_det.bin
    ├── ch_ppocr_mobile_v2.0_rec.param
    ├── ch_ppocr_mobile_v2.0_rec.bin
    └── ppocr_keys_v1.txt
```

## 构建 (Windows)

### 前置

- Visual Studio 2019 / 2022 (推荐 VS 2022 + MSVC)
- Qt 5.15 或 Qt 6.5+（Qt 官方在线安装器选择 `msvc2019_64` 或对应版本）
- CMake ≥ 3.16
- (可选) ncnn（开启 OCR 推理时需要）

### 构建步骤

```bat
:: 假设 Qt 安装在 C:\Qt\5.15.2\msvc2019_64
set CMAKE_PREFIX_PATH=C:\Qt\5.15.2\msvc2019_64

cmake -B build -G "Visual Studio 17 2022" -A x64 ^
      -DCMAKE_PREFIX_PATH=%CMAKE_PREFIX_PATH%

cmake --build build --config Release -j
```

编译产物位于 `build/bin/Release/VisionClick.exe`。

### 启用 ncnn PaddleOCR 推理

1. 编译 ncnn（建议打开 OpenMP），得到 `ncnn.lib` 和 `ncnnConfig.cmake`
2. 把 PaddleOCR mobile 模型文件下载并转换为 ncnn 格式（官方脚本 / Paddle2ONNX + onnx2ncnn）
3. 把 `ch_ppocr_mobile_v2.0_det.param/.bin`、`ch_ppocr_mobile_v2.0_rec.param/.bin`、
   `ppocr_keys_v1.txt` 放到 `models/`
4. CMake 配置时加上：

```bat
cmake -B build -G "Visual Studio 17 2022" -A x64 ^
      -DCMAKE_PREFIX_PATH=%CMAKE_PREFIX_PATH% ^
      -DVISIONCLICK_WITH_NCNN=ON ^
      -Dncnn_DIR=D:/ncnn/install/lib/cmake/ncnn
cmake --build build --config Release -j
```

同时在 `src/ocrengine_ncnn.cpp` 里把骨架代码替换为真实的推理实现（文件中有详细注释提示）。

## 运行时目录结构

最终部署目录形如：

```
VisionClick/
├── VisionClick.exe
├── Qt5Core.dll / Qt5Gui.dll / Qt5Widgets.dll ... (由 windeployqt 生成)
├── platforms/qwindows.dll
├── styles/
├── config.json                 # 用户配置 (首次启动会自动创建)
└── models/                     # 可选：OCR 模型文件 (未启用 ncnn 时可省略)
```

## Windows Release 打包说明

> 目标体积：纯 UI + 自动化 ≈ 25 MB；加上 OCR 模型 ≈ 60-80 MB。

1. **编译 Release**

   ```bat
   cmake --build build --config Release -j
   ```

2. **用 `windeployqt` 部署 Qt 依赖**

   ```bat
   set PATH=C:\Qt\5.15.2\msvc2019_64\bin;%PATH%
   mkdir dist
   copy build\bin\Release\VisionClick.exe dist\
   windeployqt --release --no-translations --no-system-d3d-compiler ^
               --no-compiler-runtime --no-angle --no-opengl-sw dist\VisionClick.exe
   ```

   不带 Qt 翻译文件 / OpenGL / 编译器 CRT，体积通常 18-25 MB。

3. **（可选）压缩打包**

   - 使用 7-Zip / Enigma Virtual Box / UPX 进一步压缩。
   - 使用 UPX：`upx --lzma dist\VisionClick.exe` （Qt DLL 也可压缩，注意部分杀毒可能误报）
   - Enigma Virtual Box 可把 DLL 封进单一 EXE，便于分发。

4. **模型文件 (可选)**

   - 不运行 OCR 的用户流程：可以不包含 `models/` 目录。
   - 需要 OCR：把 `models/` 放到 `dist\models\`，体积约 40-60 MB（PaddleOCR-mobile 的 det + rec 组合）。
     整体 `dist/` 目录大小通常 **< 100 MB**，满足需求。

5. **安装/分发**

   - 直接压缩 `dist/` 为 zip 即可；用户解包后双击 `VisionClick.exe` 运行。
   - 首次运行若缺失 VC 运行库，提示用户安装 "Microsoft Visual C++ Redistributable for Visual Studio 2022"。

## JSON 流程格式 (与原版 Python 项目保持一致)

```json
[
  {
    "name": "步骤1",
    "delay_after_step_ms": 100,
    "roi": { "x": 100, "y": 100, "width": 800, "height": 400 },
    "actions": [
      { "type": "ocr",   "delay_after_ms": 0, "params": { "scope": "region" } },
      { "type": "click", "delay_after_ms": 100,
        "params": { "target_source": "ocr_result", "click_type": "single",
                     "text_match": "确定" } },
      { "type": "input", "delay_after_ms": 100,
        "params": { "input_position": "region_center",
                    "text_source": "custom",
                    "text": "visionclick" } },
      { "type": "wait",  "delay_after_ms": 0, "params": { "ms": 500 } }
    ]
  }
]
```

## 使用要点

1. **首次启动**：先去"步骤参数"里点 **选区域**，把目标区域圈定下来
2. **添加操作**：在右侧操作列表里新增 `ocr / click / input ...`，然后在下方参数区编辑细节
3. **热键**：启动后不要关闭主窗口；按 `F1` 开始执行，再次 `F1` 暂停/继续，`F2` 停止
4. **OCR**：当前默认是 stub 实现（识别结果为空）。启用 ncnn 后可做中文 OCR，
   点击时 `target_source=ocr_result` 的操作会点击首个识别结果中心；
   可填写 `text_match` 匹配特定文本后点击。
5. **安全**：程序使用真实鼠标/键盘事件，请先在非关键窗口测试流程，避免点错位置。

## 路线图

- [x] 核心 Qt 主窗口、步骤/操作编辑、JSON 读写
- [x] Win32 `SendInput` 鼠标键盘模拟、截图、剪贴板
- [x] 全局热键（F1/F2）
- [x] 区域选择 / 点选坐标 全屏遮罩
- [x] `ExecutorThread` 执行引擎（暂停/继续/停止）
- [x] `OcrEngine` 抽象接口 + OcrResult 结构
- [x] ncnn PaddleOCR mobile 集成骨架
- [x] CMake 构建系统 + Windows Release 打包说明
- [ ] ncnn PaddleOCR 完整推理代码（需在独立子模块中提供）
