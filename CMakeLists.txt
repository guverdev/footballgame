cmake_minimum_required(VERSION 3.1)

set(PACKAGE GameplayFootball)

set(VERSION_MAJOR 0)
set(VERSION_MINOR 3)
set(VERSION_PATCH 0)
if(${VERSION_PATCH})
   set(VERSION ${VERSION_MAJOR}.${VERSION_MINOR}.${VERSION_PATCH})
else(${VERSION_PATCH})
   set(VERSION ${VERSION_MAJOR}.${VERSION_MINOR})
endif(${VERSION_PATCH})

set(CMAKE_MODULE_PATH ${CMAKE_MODULE_PATH} "${CMAKE_SOURCE_DIR}/CMakeModules")

project(GameplayFootball)

set (CMAKE_CXX_STANDARD 14)

if(UNIX)
   set(CMAKE_CXX_FLAGS_DEBUG "${CMAKE_CXX_FLAGS_DEBUG} -g -Wall")
   # Temporarily suppress warnings during debug
   set(CMAKE_CXX_FLAGS_DEBUG "${CMAKE_CXX_FLAGS_DEBUG} -Wno-unused-variable -Wno-sign-compare -Wno-unused-function -Wno-strict-aliasing")
   set(CMAKE_CXX_FLAGS_RELEASE "${CMAKE_CXX_FLAGS_RELEASE} -Wall -O3")
endif(UNIX)
# SET(CMAKE_CXX_FLAGS  "${CMAKE_CXX_FLAGS} ${GCC_COVERAGE_COMPILE_FLAGS} -fPIC -g -O3")
# SET(CMAKE_C_FLAGS  "${CMAKE_C_FLAGS} -fPIC -O3 -g")

# Find required libraries
if(EMSCRIPTEN)
  # HTML5 build (wasm/build.sh). SDL2, its add-ons and SQLite come from the Emscripten ports;
  # Boost headers from wasm/include (a link to the installed 1.89 headers, nothing else from that
  # prefix) and Boost.Thread / Filesystem / Atomic are compiled from wasm/boost_src.
  set(EM_COMMON "-pthread -sUSE_SDL=2 -sUSE_SDL_IMAGE=2 -sUSE_SDL_TTF=2 -sUSE_SDL_GFX=2 -sUSE_SQLITE3=1 -sSDL2_IMAGE_FORMATS=['png','jpg']")
  set(CMAKE_CXX_FLAGS "${CMAKE_CXX_FLAGS} ${EM_COMMON} -O2 -fexceptions -Wno-deprecated-declarations -DBOOST_THREAD_POSIX -DBOOST_NO_CXX98_FUNCTION_BASE -DBOOST_FILESYSTEM_NO_CXX20_ATOMIC_REF")
  set(CMAKE_C_FLAGS "${CMAKE_C_FLAGS} ${EM_COMMON} -O2")
  include_directories(${PROJECT_SOURCE_DIR}/wasm/include)
  file(GLOB BOOST_WASM_SOURCES
       ${PROJECT_SOURCE_DIR}/wasm/boost_src/thread/src/pthread/thread.cpp
       ${PROJECT_SOURCE_DIR}/wasm/boost_src/thread/src/pthread/once.cpp
       ${PROJECT_SOURCE_DIR}/wasm/boost_src/thread/src/future.cpp
       ${PROJECT_SOURCE_DIR}/wasm/boost_src/filesystem/src/codecvt_error_category.cpp
       ${PROJECT_SOURCE_DIR}/wasm/boost_src/filesystem/src/directory.cpp
       ${PROJECT_SOURCE_DIR}/wasm/boost_src/filesystem/src/exception.cpp
       ${PROJECT_SOURCE_DIR}/wasm/boost_src/filesystem/src/operations.cpp
       ${PROJECT_SOURCE_DIR}/wasm/boost_src/filesystem/src/path.cpp
       ${PROJECT_SOURCE_DIR}/wasm/boost_src/filesystem/src/path_traits.cpp
       ${PROJECT_SOURCE_DIR}/wasm/boost_src/filesystem/src/portability.cpp
       ${PROJECT_SOURCE_DIR}/wasm/boost_src/filesystem/src/unique_path.cpp
       ${PROJECT_SOURCE_DIR}/wasm/boost_src/filesystem/src/utf8_codecvt_facet.cpp
       ${PROJECT_SOURCE_DIR}/wasm/boost_src/atomic/src/lock_pool.cpp)
  add_library(boostwasm ${BOOST_WASM_SOURCES})
  target_compile_definitions(boostwasm PRIVATE BOOST_THREAD_BUILD_LIB BOOST_FILESYSTEM_SOURCE BOOST_FILESYSTEM_STATIC_LINK BOOST_ATOMIC_SOURCE BOOST_ATOMIC_STATIC_LINK)
  target_include_directories(boostwasm PRIVATE ${PROJECT_SOURCE_DIR}/wasm/boost_src/filesystem/src ${PROJECT_SOURCE_DIR}/wasm/boost_src/atomic/src ${PROJECT_SOURCE_DIR}/wasm/boost_src/thread/src)
else()
FIND_PACKAGE(OpenGL REQUIRED)
include_directories(${OPENGL_INCLUDE_DIR})

FIND_PACKAGE(SDL2 REQUIRED)
include_directories(${SDL2_INCLUDE_DIR})

FIND_PACKAGE(SDL2_image REQUIRED)
include_directories(${SDL2_IMAGE_DIRS})

FIND_PACKAGE(SDL2_ttf REQUIRED)
include_directories(${SDL2_TTF_DIRS})

FIND_PACKAGE(SDL2_gfx REQUIRED)
include_directories(${SDL2_GFX_DIRS})

FIND_PACKAGE(Boost REQUIRED COMPONENTS thread filesystem)
include_directories(${Boost_INCLUDE_DIR})

FIND_PACKAGE(OpenAL REQUIRED)
include_directories(${OPENAL_INCLUDE_DIR})

FIND_PACKAGE(SQLite3 REQUIRED)
include_directories(${SQLite3_INCLUDE_DIRS})

endif()

include_directories(${PROJECT_SOURCE_DIR}/src)

# Include the sources
include(sources.cmake)

# Compile it as multiple static libraries (note: not compiling physics,
# as not used by gameplayfootball)

add_library(baselib OBJECT ${BASE_SOURCES} ${BASE_HEADERS}
        ${BASE_GEOMETRY_HEADERS} ${BASE_MATH_HEADERS})
add_library(systemscommonlib OBJECT ${SYSTEMS_COMMON_SOURCES}
        ${SYSTEMS_COMMON_HEADERS})
add_library(systemsgraphicslib OBJECT ${SYSTEMS_GRAPHICS_SOURCES}
        ${SYSTEMS_GRAPHICS_HEADERS} ${SYSTEMS_GRAPHICS_OBJECTS_HEADERS}
        ${SYSTEMS_GRAPHICS_RESOURCES_HEADERS} ${SYSTEMS_GRAPHICS_RENDERING_HEADERS})
add_library(systemsaudiolib OBJECT ${SYSTEMS_AUDIO_SOURCES}
        ${SYSTEMS_AUDIO_HEADERS} ${SYSTEMS_AUDIO_OBJECTS_HEADERS}
        ${SYSTEMS_AUDIO_RESOURCES_HEADERS} ${SYSTEMS_AUDIO_RENDERING_HEADERS})
add_library(loaderslib OBJECT ${LOADERS_SOURCES} ${LOADERS_HEADERS})
add_library(typeslib OBJECT ${TYPES_SOURCES} ${TYPES_HEADERS})
add_library(frameworklib OBJECT ${FRAMEWORK_SOURCES} ${FRAMEWORK_HEADERS})
add_library(scenelib OBJECT ${SCENE_SOURCES} ${SCENE_HEADERS}
        ${SCENE2D_HEADERS} ${SCENE3D_HEADERS} ${SCENE_OBJECTS_HEADERS}
        ${SCENE_RESOURCES_HEADERS})
add_library(managerslib OBJECT ${MANAGERS_SOURCES} ${MANAGERS_HEADERS})
add_library(utilslib OBJECT ${UTILS_SOURCES} ${UTILS_HEADERS}
        ${UTILS_EXT_HEADERS})
add_library(gui2lib OBJECT ${UTILS_GUI2_SOURCES} ${UTILS_GUI2_HEADERS}
        ${UTILS_GUI2_WIDGETS_HEADERS})

set(OWN_LIBRARIES $<TARGET_OBJECTS:baselib> $<TARGET_OBJECTS:systemscommonlib>
        $<TARGET_OBJECTS:systemsgraphicslib>
        $<TARGET_OBJECTS:systemsaudiolib> $<TARGET_OBJECTS:loaderslib>
        $<TARGET_OBJECTS:typeslib> $<TARGET_OBJECTS:frameworklib>
        $<TARGET_OBJECTS:scenelib> $<TARGET_OBJECTS:managerslib>
        $<TARGET_OBJECTS:utilslib> $<TARGET_OBJECTS:gui2lib>)

# Join all created static libraries into the single static one.
add_library(blunted2 ${BLUNTED_CORE_SOURCES} ${BLUNTED_CORE_HEADERS} ${OWN_LIBRARIES})

add_library(leaguelib ${LEAGUE_SOURCES} ${LEAGUE_HEADERS})
add_library(gamelib ${GAME_SOURCES} ${GAME_HEADERS})
add_library(hidlib ${HID_SOURCES} ${HID_HEADERS})
add_library(menulib ${MENU_SOURCES} ${MENU_HEADERS})
add_library(datalib ${DATA_SOURCES} ${DATA_HEADERS})

if(EMSCRIPTEN)
  set(LIBRARIES gamelib hidlib menulib datalib leaguelib blunted2 boostwasm openal)
else()
set(LIBRARIES gamelib hidlib menulib datalib leaguelib blunted2
   Boost::filesystem Boost::thread SQLite::SQLite3
   ${SDL2_IMAGE_LIBRARIES} ${SDL2_TTF_LIBRARIES} ${SDL2_GFX_LIBRARIES}
   ${SDL2_LIBRARIES} ${OPENAL_LIBRARY} dl m ${OPENGL_LIBRARIES})
endif()

add_executable(gameplayfootball WIN32 ${CORE_SOURCES} ${CORE_HEADERS})
if(APPLE)
  # main.cpp turns off the press-and-hold accent picker for this process
  list(APPEND LIBRARIES "-framework CoreFoundation")
endif()
target_link_libraries(gameplayfootball ${LIBRARIES})
if(EMSCRIPTEN)
  # The game thread, its workers and audio run as pthreads; the browser's main thread renders.
  set_target_properties(gameplayfootball PROPERTIES SUFFIX ".js" LINK_FLAGS
      "${EM_COMMON} -O2 -fexceptions -sMAX_WEBGL_VERSION=2 -sMIN_WEBGL_VERSION=2 -sFULL_ES3=1 -sGL_ENABLE_GET_PROC_ADDRESS=1 \
       -sPTHREAD_POOL_SIZE=28 -sINITIAL_MEMORY=768MB -sALLOW_MEMORY_GROWTH=1 -sMAXIMUM_MEMORY=2GB \
       -sSTACK_SIZE=4MB -sDEFAULT_PTHREAD_STACK_SIZE=4MB -sEXIT_RUNTIME=0 -sENVIRONMENT=web,worker \
       -sEXPORTED_RUNTIME_METHODS=['ENV','AL'] --profiling-funcs --preload-file ${PROJECT_SOURCE_DIR}/wasm/fs@/")
endif()

