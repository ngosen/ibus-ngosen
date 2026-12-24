cmake_minimum_required(VERSION 3.16)

project(ibus-ngosen VERSION 1.12.0 LANGUAGES C CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)
include(GNUInstallDirs)

if (NOT EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/ngosen/src/core/CMakeLists.txt")
    message(FATAL_ERROR "The typing logic is missing; run: git submodule update --init")
endif()

# The submodule's own option() predates CMP0077, so only a cache entry reaches it.
set(NGOSEN_CORE_ONLY ON CACHE BOOL "Build the typing logic without fcitx5" FORCE)
option(NGOSEN_IBUS_TESTS "Build the tests" ON)
if (NGOSEN_IBUS_TESTS)
    enable_testing()
    add_subdirectory(ngosen)
else()
    # The core always adds its tests; this way only what the engine links is built.
    add_subdirectory(ngosen EXCLUDE_FROM_ALL)
endif()

find_package(Python3 REQUIRED COMPONENTS Interpreter)
# Read by the install test in test/, so declared before it.
option(NGOSEN_IBUS_SHELL_EXTENSION "Install the GNOME Shell extension that delivers forwarded keys on GNOME 50.0-50.3" ON)

set(NGOSEN_IBUS_DATADIR "${CMAKE_INSTALL_FULL_DATADIR}/ibus-ngosen")
set(NGOSEN_IBUS_EXEC "${CMAKE_INSTALL_FULL_LIBEXECDIR}/ibus-engine-ngosen")
set(NGOSEN_SETUP_EXEC "${CMAKE_INSTALL_FULL_LIBEXECDIR}/ibus-setup-ngosen")
add_subdirectory(src)
add_subdirectory(data)
add_subdirectory(settings)
add_subdirectory(po)
if (NGOSEN_IBUS_TESTS)
    add_subdirectory(test)
endif()

# GNOME 50.0-50.3 drop keys an engine forwards; the engine enables this extension there. The fcitx5
# edition installs the same extension, so distributions that ship both editions leave it out here.
if (NGOSEN_IBUS_SHELL_EXTENSION)
    install(DIRECTORY ngosen/gnome-shell/forward-keys@ngosen.github.io DESTINATION ${CMAKE_INSTALL_DATADIR}/gnome-shell/extensions)
endif()
