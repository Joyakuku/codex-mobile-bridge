cmake_minimum_required(VERSION 3.5)
project(bridge_cloud)
set(CMAKE_CXX_STANDARD 17)
add_library(bridge_cloud SHARED bridge_cloud.cpp)
target_link_libraries(bridge_cloud PUBLIC libace_napi.z.so libasset_ndk.z.so)

set_target_properties(bridge_cloud PROPERTIES
    LINK_DEPENDS "${CMAKE_CURRENT_SOURCE_DIR}/exports.map"
    LINK_FLAGS "-Wl,--version-script=${CMAKE_CURRENT_SOURCE_DIR}/exports.map -Wl,--gc-sections"
    LINK_FLAGS_RELEASE "-Wl,-s")
