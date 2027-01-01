cmake_minimum_required(VERSION 3.21)
project(CoconutRGB VERSION 0.1.0 LANGUAGES C CXX)

# CoconutRGB: a C-callable DLL that embeds OpenRGB's device core.
# Windows x64 + MSVC only for milestone one.

if(NOT WIN32)
    message(FATAL_ERROR "CoconutRGB currently builds for Windows only.")
endif()

if(NOT MSVC)
    message(FATAL_ERROR "Use the MSVC toolchain (Visual Studio 2022 Build Tools or VS 2022).")
endif()

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_C_STANDARD 11)
set(CMAKE_MSVC_RUNTIME_LIBRARY "MultiThreadedDLL")

# ---------------------------------------------------------------------------
# OpenRGB sources: vendor/openrgb if present, otherwise fetch a pinned commit.
# ---------------------------------------------------------------------------
set(OPENRGB_DIR "${CMAKE_CURRENT_SOURCE_DIR}/vendor/openrgb")
set(OPENRGB_GIT_TAG "a162efbd79b7cf56871ff06a8508844921ed0bf5" CACHE STRING "OpenRGB commit to build against")

if(NOT EXISTS "${OPENRGB_DIR}/OpenRGB.pro")
    include(FetchContent)
    FetchContent_Declare(openrgb
        GIT_REPOSITORY https://gitlab.com/CalcProgrammer1/OpenRGB.git
        GIT_TAG        ${OPENRGB_GIT_TAG}
        SOURCE_SUBDIR  cmake/not-a-cmake-project   # populate only, do not add_subdirectory
    )
    FetchContent_MakeAvailable(openrgb)
    set(OPENRGB_DIR "${openrgb_SOURCE_DIR}")
endif()

message(STATUS "OpenRGB sources: ${OPENRGB_DIR}")

# ---------------------------------------------------------------------------
# Sources
# ---------------------------------------------------------------------------
set(OR "${OPENRGB_DIR}")

set(CORE_SOURCES
    ${OR}/DetectionManager.cpp
    ${OR}/JsonUtils.cpp
    ${OR}/LogManager.cpp
    ${OR}/MathUtils.cpp
    ${OR}/NetworkClient.cpp
    ${OR}/NetworkProtocol.cpp
    ${OR}/NetworkServer.cpp
    ${OR}/ProfileManager.cpp
    ${OR}/ResourceManager.cpp
    ${OR}/SettingsManager.cpp
    ${OR}/StringUtils.cpp
    ${OR}/cli.cpp
    ${OR}/RGBController/RGBController.cpp
    ${OR}/RGBController/RGBController_Dummy.cpp
    ${OR}/RGBController/RGBController_Network.cpp
    ${OR}/RGBController/RGBController_Virtual.cpp
    ${OR}/RGBController/RGBControllerKeyNames.cpp
    ${OR}/SPDAccessor/SPDAccessor.cpp
    ${OR}/SPDAccessor/SPDDetector.cpp
    ${OR}/SPDAccessor/SPDWrapper.cpp
    ${OR}/SPDAccessor/DDR4DirectAccessor.cpp
    ${OR}/SPDAccessor/DDR5DirectAccessor.cpp
    ${OR}/KeyboardLayoutManager/KeyboardLayoutManager.cpp
    ${OR}/dmiinfo/dmiinfo.cpp
    ${OR}/interop/DeviceGuard.cpp
    ${OR}/interop/DeviceGuardLock.cpp
    ${OR}/interop/DeviceGuardManager.cpp
    ${OR}/net_port/net_port.cpp
    ${OR}/serial_port/serial_port.cpp
    ${OR}/serial_port/find_usb_serial_port_win.cpp
    ${OR}/i2c_smbus/i2c_smbus.cpp
    ${OR}/i2c_smbus/Windows/i2c_smbus_amdadl.cpp
    ${OR}/i2c_smbus/Windows/i2c_smbus_nvapi.cpp
    ${OR}/i2c_smbus/Windows/i2c_smbus_pawnio.cpp
    ${OR}/super_io/super_io_pawnio.cpp
    ${OR}/scsiapi/scsiapi_windows.c
    ${OR}/SuspendResume/SuspendResume_Windows.cpp
    ${OR}/wmi/wmi.cpp
    ${OR}/dependencies/NVFC/nvapi.cpp
    ${OR}/dependencies/hueplusplus-1.2.0/src/WinHttpHandler.cpp
)

# Controllers: everything, minus the files marked for other operating systems,
# then the Windows-only ones added back. Mirrors the OpenRGB.pro rules.
file(GLOB_RECURSE CONTROLLER_SOURCES "${OR}/Controllers/*.cpp")
list(FILTER CONTROLLER_SOURCES EXCLUDE REGEX "_(Windows|Linux|FreeBSD|MacOS)[^/]*\\.cpp$")
file(GLOB_RECURSE CONTROLLER_WINDOWS_SOURCES "${OR}/Controllers/*_Windows*.cpp")
list(APPEND CONTROLLER_SOURCES ${CONTROLLER_WINDOWS_SOURCES})

file(GLOB HUEPLUSPLUS_SOURCES "${OR}/dependencies/hueplusplus-1.2.0/src/*.cpp")
list(REMOVE_ITEM HUEPLUSPLUS_SOURCES "${OR}/dependencies/hueplusplus-1.2.0/src/WinHttpHandler.cpp")
file(GLOB LIDE131_SOURCES "${OR}/dependencies/libe131/src/*.c")

set(CRGB_SOURCES
    ${CMAKE_CURRENT_SOURCE_DIR}/src/coconutrgb.cpp
    ${CORE_SOURCES}
    ${CONTROLLER_SOURCES}
    ${HUEPLUSPLUS_SOURCES}
    ${LIDE131_SOURCES}
)

add_library(coconutrgb SHARED ${CRGB_SOURCES})
target_include_directories(coconutrgb PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/include)
target_include_directories(coconutrgb SYSTEM PRIVATE ${OR})

# Every bundled dependency directory (and its usual include sub-folders) on the
# include path: OpenRGB's own headers expect it.
file(GLOB DEP_DIRS LIST_DIRECTORIES true "${OR}/dependencies/*")
foreach(dep ${DEP_DIRS})
    if(IS_DIRECTORY "${dep}")
        target_include_directories(coconutrgb SYSTEM PRIVATE "${dep}")
        foreach(sub inc include src)
            if(IS_DIRECTORY "${dep}/${sub}")
                target_include_directories(coconutrgb SYSTEM PRIVATE "${dep}/${sub}")
            endif()
        endforeach()
    endif()
endforeach()

target_compile_definitions(coconutrgb PRIVATE
    COCONUTRGB_BUILD
    _MBCS
    _CRT_SECURE_NO_WARNINGS
    _WINSOCK_DEPRECATED_NO_WARNINGS
    WIN32_LEAN_AND_MEAN
    NOMINMAX
    HID_HOTPLUG_ENABLED=1
    _WIN32_WINNT=0x0A00
    VERSION_STRING="0.1.0-coconut"
    BUILDDATE_STRING="2027-01-01"
    GIT_COMMIT_ID="local"
    GIT_COMMIT_DATE="local"
    GIT_BRANCH="main"
)

target_compile_options(coconutrgb PRIVATE /utf-8 /bigobj /EHsc /wd4996 /wd4267 /wd4244)

set(DEP_BIN "${OR}/dependencies")
target_link_libraries(coconutrgb PRIVATE
    "${DEP_BIN}/hidapi-hotplug-win/x64/hidapi-hotplug.lib"
    "${DEP_BIN}/libusb-1.0.27/VS2019/MS64/dll/libusb-1.0.lib"
    "${DEP_BIN}/mbedtls-3.2.1/lib/x64/mbedcrypto.lib"
    "${DEP_BIN}/mbedtls-3.2.1/lib/x64/mbedtls.lib"
    "${DEP_BIN}/mbedtls-3.2.1/lib/x64/mbedx509.lib"
    "${DEP_BIN}/PawnIO/PawnIOLib.lib"
    ws2_32 iphlpapi setupapi advapi32 user32 ole32 oleaut32 wbemuuid
)

# Runtime DLLs that must sit next to coconutrgb.dll.
set(DEP_RUNTIME_DLLS
    "${DEP_BIN}/hidapi-hotplug-win/x64/hidapi-hotplug.dll"
    "${DEP_BIN}/libusb-1.0.27/VS2019/MS64/dll/libusb-1.0.dll"
    "${DEP_BIN}/PawnIO/PawnIOLib.dll"
)

foreach(dll ${DEP_RUNTIME_DLLS})
    add_custom_command(TARGET coconutrgb POST_BUILD
        COMMAND ${CMAKE_COMMAND} -E copy_if_different "${dll}" "$<TARGET_FILE_DIR:coconutrgb>")
endforeach()

install(TARGETS coconutrgb RUNTIME DESTINATION .)
install(FILES ${DEP_RUNTIME_DLLS} DESTINATION .)
