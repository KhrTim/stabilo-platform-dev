cmake_minimum_required(VERSION 3.16)

# ESP-IDF build system integration.
# Build with: idf.py build  (from this directory, with IDF_PATH set)
# Or: idf.py -p /dev/ttyACM0 flash monitor

include($ENV{IDF_PATH}/tools/cmake/project.cmake)
project(platform-mcu VERSION 0.1.0 LANGUAGES C)
