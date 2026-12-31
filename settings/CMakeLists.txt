set(NGOSEN_SETTINGS_DIR "${NGOSEN_IBUS_DATADIR}/settings")
set(NGOSEN_LOCALEDIR "${CMAKE_INSTALL_FULL_LOCALEDIR}")
foreach(path NGOSEN_IBUS_EXEC NGOSEN_SETUP_EXEC NGOSEN_IBUS_DATADIR)
    if (NOT ${path})
        message(FATAL_ERROR "${path} must be set before settings/")
    endif()
endforeach()
configure_file(ibus-setup-ngosen.in ${CMAKE_CURRENT_BINARY_DIR}/ibus-setup-ngosen @ONLY)
configure_file(ibus-setup-ngosen.desktop.in ${CMAKE_CURRENT_BINARY_DIR}/ibus-setup-ngosen.desktop @ONLY)

install(PROGRAMS ${CMAKE_CURRENT_BINARY_DIR}/ibus-setup-ngosen DESTINATION ${CMAKE_INSTALL_LIBEXECDIR})
# Named apart from the fcitx5 edition's ngosen-toggle, ngosen-check and ngosen-save-log, so distributions
# can ship both editions side by side.
option(NGOSEN_IBUS_LEGACY_COMMANDS
    "Also install the commands under the fcitx5 edition's names, so a shortcut set for one edition runs either" ON)
foreach(command toggle check save-log)
    configure_file(ibus-ngosen-${command}.in ${CMAKE_CURRENT_BINARY_DIR}/ibus-ngosen-${command} @ONLY)
    install(PROGRAMS ${CMAKE_CURRENT_BINARY_DIR}/ibus-ngosen-${command} DESTINATION ${CMAKE_INSTALL_BINDIR})
    if (NGOSEN_IBUS_LEGACY_COMMANDS)
        # A relative link made here and installed as a link follows --prefix and DESTDIR.
        file(CREATE_LINK ibus-ngosen-${command} ${CMAKE_CURRENT_BINARY_DIR}/ngosen-${command} SYMBOLIC)
        install(PROGRAMS ${CMAKE_CURRENT_BINARY_DIR}/ngosen-${command} DESTINATION ${CMAKE_INSTALL_BINDIR})
    endif()
endforeach()
install(DIRECTORY ngosen_settings DESTINATION ${NGOSEN_SETTINGS_DIR} FILES_MATCHING PATTERN "*.py")
option(NGOSEN_DISTRO_PACKAGE "Built for a distribution's archive, which delivers new versions itself" OFF)
if (NGOSEN_DISTRO_PACKAGE)
    file(WRITE ${CMAKE_CURRENT_BINARY_DIR}/distro_package.py "DISTRO_PACKAGE = True\n")
    install(FILES ${CMAKE_CURRENT_BINARY_DIR}/distro_package.py DESTINATION ${NGOSEN_SETTINGS_DIR}/ngosen_settings)
endif()
# GNOME Settings opens an IBus engine's settings through ibus-setup-<engine>.desktop.
install(FILES ${CMAKE_CURRENT_BINARY_DIR}/ibus-setup-ngosen.desktop DESTINATION ${CMAKE_INSTALL_DATADIR}/applications)
install(FILES io.github.ngosen.IBusNgoSen.metainfo.xml DESTINATION ${CMAKE_INSTALL_DATADIR}/metainfo)

# The window tests need a display; without xvfb-run they are skipped.
find_program(XVFB_RUN xvfb-run)
set(display_runner)
if (XVFB_RUN)
    set(display_runner ${XVFB_RUN} -a)
endif()
add_test(NAME settings_window COMMAND ${display_runner} ${Python3_EXECUTABLE} -m unittest discover -s tests -t . -v
         WORKING_DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR})
# GDK_BACKEND keeps GTK on the Xvfb display when the desktop session is Wayland.
set_tests_properties(settings_window PROPERTIES ENVIRONMENT
    "NGOSEN_IBUS_ENGINE=$<TARGET_FILE:ibus-engine-ngosen>;NGOSEN_IBUS_DICTIONARY=${PROJECT_SOURCE_DIR}/ngosen/data/dictionaries/vietnamese.cm.dict;GDK_BACKEND=x11")

find_program(DESKTOP_FILE_VALIDATE desktop-file-validate)
if (DESKTOP_FILE_VALIDATE)
    add_test(NAME desktop_file COMMAND ${DESKTOP_FILE_VALIDATE} ${CMAKE_CURRENT_BINARY_DIR}/ibus-setup-ngosen.desktop)
endif()
find_program(APPSTREAMCLI appstreamcli)
if (APPSTREAMCLI)
    add_test(NAME metainfo COMMAND ${APPSTREAMCLI} validate --no-net ${CMAKE_CURRENT_SOURCE_DIR}/io.github.ngosen.IBusNgoSen.metainfo.xml)
endif()
