#include "kernel/rtl_memory.hpp"

#include <stdexcept>

std::size_t liberty::kernel::rtl_compare_memory(std::span<const std::byte> left,
                                                 std::span<const std::byte> right) {
    if (left.size() != right.size()) {
        throw std::invalid_argument("RtlCompareMemory ranges must have equal lengths");
    }
    std::size_t equal = 0;
    for (std::size_t i = 0; i < left.size(); ++i) {
        equal += left[i] == right[i];
    }
    return equal;
}
