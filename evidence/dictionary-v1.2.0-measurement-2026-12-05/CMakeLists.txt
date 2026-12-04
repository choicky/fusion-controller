cmake_minimum_required(VERSION 3.16)
project(m1_dict_bench LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

find_package(LibIMEPinyin REQUIRED)

add_executable(m1_bench m1_bench.cpp)
target_link_libraries(m1_bench PRIVATE LibIME::Pinyin)
