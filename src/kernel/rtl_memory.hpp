#pragma once

#include <cstddef>
#include <span>

namespace liberty::kernel {
// Xbox behavior as modeled by Xenia: count equal byte positions, not just the
// initial matching prefix. The guest ABI adapter validates addresses first.
[[nodiscard]] std::size_t rtl_compare_memory(std::span<const std::byte> left,
                                             std::span<const std::byte> right);
}
