cmake_minimum_required(VERSION 3.15)
project(pose3d VERSION 1.0.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

# -------------------------------------------------------
# Dependencies
# -------------------------------------------------------

find_package(OpenCV REQUIRED)

# nlohmann_json - vcpkg or system package
find_package(nlohmann_json 3.2.0 REQUIRED)

# ZeroMQ - platform-specific discovery
if(WIN32)
    # On Windows use vcpkg-provided ZMQ (find_package works with vcpkg toolchain)
    find_package(ZeroMQ QUIET)
    if(ZeroMQ_FOUND)
        set(ZMQ_LIBRARIES libzmq)
        set(ZMQ_INCLUDE_DIRS "")
    else()
        find_package(PkgConfig QUIET)
        if(PKG_CONFIG_FOUND)
            pkg_check_modules(ZMQ REQUIRED libzmq)
        else()
            message(FATAL_ERROR
                "ZeroMQ not found.\n"
                "Install via vcpkg: vcpkg install zeromq cppzmq\n"
                "Then pass: -DCMAKE_TOOLCHAIN_FILE=<vcpkg>/scripts/buildsystems/vcpkg.cmake"
            )
        endif()
    endif()

    # cppzmq is header-only; find zmq.hpp
    find_path(CPPZMQ_INCLUDE_DIR zmq.hpp
        HINTS
            "$ENV{VCPKG_ROOT}/installed/x64-windows/include"
            "C:/tools/vcpkg/installed/x64-windows/include"
    )
    if(NOT CPPZMQ_INCLUDE_DIR)
        message(WARNING "cppzmq headers (zmq.hpp) not found. Install: vcpkg install cppzmq")
    endif()
else()
    find_package(PkgConfig REQUIRED)
    pkg_check_modules(ZMQ REQUIRED libzmq)
    pkg_check_modules(CPPZMQ REQUIRED cppzmq)
endif()

find_package(GTest QUIET)

# -------------------------------------------------------
# ONNX Runtime
#
# Windows: Microsoft.AI.MachineLearning NuGet package
#   Installed by install.ps1 via:
#     nuget install Microsoft.AI.MachineLearning -OutputDirectory app/packages
#
#   Package layout inside packages/Microsoft.AI.MachineLearning.<ver>/:
#     build/native/include/               <- C++ headers
#     build/native/x64/release/           <- Microsoft.AI.MachineLearning.lib
#     runtimes/win-x64/native/            <- Microsoft.AI.MachineLearning.dll
#
# Linux: vendored .so in vendor/onnxruntime/
# -------------------------------------------------------

if(WIN32)
    # Locate the NuGet package directory (install.ps1 puts it at app/packages/)
    set(NUGET_PACKAGES_DIR "${CMAKE_CURRENT_SOURCE_DIR}/packages"
        CACHE PATH "Directory where NuGet packages are installed (app/packages/)")

    file(GLOB _WINML_DIRS LIST_DIRECTORIES true
        "${NUGET_PACKAGES_DIR}/Microsoft.AI.MachineLearning.*")

    if(NOT _WINML_DIRS)
        message(FATAL_ERROR
            "Microsoft.AI.MachineLearning NuGet package not found in ${NUGET_PACKAGES_DIR}\n"
            "Run install.ps1 first, or manually:\n"
            "  cd app\n"
            "  nuget install Microsoft.AI.MachineLearning -OutputDirectory packages\n"
            "Then re-run cmake."
        )
    endif()

    # Use the latest version found
    list(SORT _WINML_DIRS)
    list(GET _WINML_DIRS -1 WINML_ROOT)
    message(STATUS "Using Microsoft.AI.MachineLearning from: ${WINML_ROOT}")

    set(ONNXRUNTIME_INCLUDE "${WINML_ROOT}/build/native/include")

    # Import library – OrtGetApiBase lives in onnxruntime.lib, not MachineLearning.lib.
    # NuGet layout (newer): runtimes/win-x64/_native/{onnxruntime,Microsoft.AI.MachineLearning}.lib
    # NuGet layout (older): build/native/x64/release/Microsoft.AI.MachineLearning.lib
    find_library(ONNXRUNTIME_LIB
        NAMES onnxruntime Microsoft.AI.MachineLearning
        HINTS
            "${WINML_ROOT}/runtimes/win-x64/_native"
            "${WINML_ROOT}/build/native/x64/release"
            "${WINML_ROOT}/build/native/x64"
            "${WINML_ROOT}/lib/native/x64"
        NO_DEFAULT_PATH
    )
    if(NOT ONNXRUNTIME_LIB)
        message(FATAL_ERROR
            "Could not find onnxruntime.lib under ${WINML_ROOT}\n"
            "Searched: runtimes/win-x64/_native, build/native/x64/release"
        )
    endif()

    # Runtime DLL (needed for POST_BUILD copy and install)
    find_file(ONNXRUNTIME_DLL
        NAMES Microsoft.AI.MachineLearning.dll onnxruntime.dll
        HINTS
            "${WINML_ROOT}/runtimes/win-x64/_native"
            "${WINML_ROOT}/runtimes/win-x64/native"
            "${WINML_ROOT}/runtimes/win10-x64/native"
        NO_DEFAULT_PATH
    )
else()
    # Linux: use vendored .so
    set(ONNXRUNTIME_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/../vendor/onnxruntime")
    set(ONNXRUNTIME_INCLUDE "${ONNXRUNTIME_ROOT}/include")
    set(ONNXRUNTIME_LIB    "${ONNXRUNTIME_ROOT}/lib/libonnxruntime.so")

    if(NOT EXISTS "${ONNXRUNTIME_LIB}")
        message(FATAL_ERROR "ONNX Runtime not found at ${ONNXRUNTIME_LIB}")
    endif()
    message(STATUS "Using ONNX Runtime from: ${ONNXRUNTIME_ROOT}")
endif()

# -------------------------------------------------------
# Library sources
# -------------------------------------------------------
set(LIB_SOURCES
    src/calibration/calibration_data.cpp
    src/capture/multi_camera.cpp
    src/capture/video_stub.cpp
    src/core/pipeline.cpp
    src/core/reconstruction.cpp
    src/detectors/yolo_detector.cpp
    src/publishers/visualizer.cpp
    src/publishers/zmq_publisher.cpp
)

add_library(pose3d_lib STATIC ${LIB_SOURCES})
target_include_directories(pose3d_lib PUBLIC
    include
    ${OpenCV_INCLUDE_DIRS}
    ${ONNXRUNTIME_INCLUDE}
    ${ZMQ_INCLUDE_DIRS}
    ${CPPZMQ_INCLUDE_DIRS}
    $<$<BOOL:${CPPZMQ_INCLUDE_DIR}>:${CPPZMQ_INCLUDE_DIR}>
)
target_link_libraries(pose3d_lib PUBLIC
    ${OpenCV_LIBS}
    ${ONNXRUNTIME_LIB}
    ${ZMQ_LIBRARIES}
    nlohmann_json::nlohmann_json
)

if(WIN32)
    # ZeroMQ requires winsock
    target_link_libraries(pose3d_lib PUBLIC ws2_32)
endif()

# -------------------------------------------------------
# Main executable
# -------------------------------------------------------
add_executable(pose3d src/main.cpp)
target_link_libraries(pose3d PRIVATE pose3d_lib)

# Windows: copy all runtime DLLs next to the executable after build
if(WIN32)
    # Collect DLLs to copy: main WinML DLL + any sibling DLLs in the same dir
    if(ONNXRUNTIME_DLL)
        get_filename_component(_DLL_DIR "${ONNXRUNTIME_DLL}" DIRECTORY)
        file(GLOB _RUNTIME_DLLS "${_DLL_DIR}/*.dll")
        foreach(_DLL ${_RUNTIME_DLLS})
            add_custom_command(TARGET pose3d POST_BUILD
                COMMAND ${CMAKE_COMMAND} -E copy_if_different
                    "${_DLL}"
                    "$<TARGET_FILE_DIR:pose3d>"
                COMMENT "Copying ${_DLL}"
            )
        endforeach()
    endif()
endif()

# -------------------------------------------------------
# ArUco Pose executable (OpenCV + nlohmann_json only, no ONNX/ZMQ)
# -------------------------------------------------------
add_executable(aruco_pose
    src/aruco_main.cpp
    src/calibration/calibration_data.cpp
    src/capture/multi_camera.cpp
)
target_include_directories(aruco_pose PRIVATE
    include
    ${OpenCV_INCLUDE_DIRS}
)
target_link_libraries(aruco_pose PRIVATE
    ${OpenCV_LIBS}
    nlohmann_json::nlohmann_json
)
if(WIN32)
    target_link_libraries(aruco_pose PRIVATE ws2_32)
endif()
install(TARGETS aruco_pose DESTINATION bin)

# -------------------------------------------------------
# Unit tests (optional)
# -------------------------------------------------------
if(GTest_FOUND AND EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/tests/test_types.cpp")
    enable_testing()
    add_executable(pose3d_tests tests/test_types.cpp)
    target_link_libraries(pose3d_tests PRIVATE pose3d_lib GTest::gtest_main)
    add_test(NAME unit_tests COMMAND pose3d_tests)
endif()

# -------------------------------------------------------
# Install
# -------------------------------------------------------
install(TARGETS pose3d DESTINATION bin)
if(WIN32 AND _RUNTIME_DLLS)
    install(FILES ${_RUNTIME_DLLS} DESTINATION bin)
endif()
