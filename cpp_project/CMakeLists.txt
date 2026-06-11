# =====================================================
# VisionClick - C++/Qt 桌面自动化编排工具  CMakeLists.txt
# =====================================================
# 最小要求: CMake 3.16 + Qt 5.15 (推荐 Qt 5.15 或 Qt 6.5+)
#
# Windows 使用示例:
#   cmake -B build -G "Visual Studio 17 2022" -A x64 \
#         -DCMAKE_PREFIX_PATH=C:/Qt/5.15.2/msvc2019_64
#   cmake --build build --config Release
# =====================================================

cmake_minimum_required(VERSION 3.16)
project(VisionClick LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_AUTOMOC ON)
set(CMAKE_AUTOUIC ON)
set(CMAKE_AUTORCC ON)
set(CMAKE_INCLUDE_CURRENT_DIR ON)

# ----------- 编译选项 -----------
if(MSVC)
    add_compile_options(/W3 /permissive-)
    # Release 下优化; 不产生 SSE2 相关额外警告
    add_compile_options("$<$<CONFIG:RELEASE>:/O2>")
else()
    add_compile_options(-Wall -Wextra -Wno-unused-parameter)
endif()

# ----------- 依赖: Qt -----------
# 优先找 Qt6, 回退到 Qt5; 只需要 Core/Gui/Widgets
find_package(QT NAMES Qt6 Qt5 REQUIRED COMPONENTS Core Gui Widgets)
find_package(Qt${QT_VERSION_MAJOR} REQUIRED COMPONENTS Core Gui Widgets)

message(STATUS "Qt 版本: Qt${QT_VERSION_MAJOR} (${Qt${QT_VERSION_MAJOR}_DIR})")

# ----------- 可选: ncnn (开启 OCR 推理) -----------
# 如果你已经编译/安装好 ncnn, 把 VISIONCLICK_WITH_NCNN 打开:
#   cmake ... -DVISIONCLICK_WITH_NCNN=ON -Dncnn_DIR=/path/to/ncnn/lib/cmake/ncnn
#
# 默认 OFF（使用 stub OCR 引擎，便于先跑通整个 UI/流程）
option(VISIONCLICK_WITH_NCNN "使用 ncnn 作为 PaddleOCR 推理引擎 (需要 ncnn + 模型文件)" OFF)

if(VISIONCLICK_WITH_NCNN)
    find_package(ncnn REQUIRED)
    add_definitions(-DVISIONCLICK_WITH_NCNN)
    message(STATUS "已启用 ncnn OCR 引擎")
else()
    message(STATUS "未启用 ncnn OCR 引擎 (使用 stub。编译通过后再开启)")
endif()

# ----------- 源文件 -----------
set(SOURCES
    src/main.cpp
    src/stepdata.cpp
    src/automation_win32.cpp
    src/ocrengine_common.cpp
    src/ocrengine_ncnn.cpp
    src/executor.cpp
    src/mainwindow.cpp
)

set(HEADERS
    include/stepdata.h
    include/automation.h
    include/ocrengine.h
    include/executor.h
    include/mainwindow.h
)

add_executable(VisionClick WIN32 ${SOURCES} ${HEADERS})

target_include_directories(VisionClick PRIVATE include)

target_link_libraries(VisionClick PRIVATE
    Qt${QT_VERSION_MAJOR}::Core
    Qt${QT_VERSION_MAJOR}::Gui
    Qt${QT_VERSION_MAJOR}::Widgets
)

# Windows 额外的系统库 (user32 / gdi32 / shell32)
if(WIN32)
    target_link_libraries(VisionClick PRIVATE user32 gdi32 shell32)
endif()

if(VISIONCLICK_WITH_NCNN)
    target_link_libraries(VisionClick PRIVATE ncnn)
endif()

# 输出目录整齐一点
set_target_properties(VisionClick PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY ${CMAKE_BINARY_DIR}/bin
    LIBRARY_OUTPUT_DIRECTORY ${CMAKE_BINARY_DIR}/lib
    ARCHIVE_OUTPUT_DIRECTORY ${CMAKE_BINARY_DIR}/lib
)

# =====================================================
# 打包辅助（Windows）: 把 Qt DLL 复制到输出目录
# 使用 cmake --build . --config Release 完成后,
# 再执行:  windeployqt bin/Release/VisionClick.exe
# 详见 README / 打包说明
# =====================================================
