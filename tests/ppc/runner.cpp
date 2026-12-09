#include "ppc_recomp_shared.h"

#include "kernel/rtl_memory.hpp"
#include <algorithm>
#include <array>
#include <cstdio>
#include <exception>
#include <stdexcept>

namespace {
constexpr std::uint32_t guest_memory_size = 0x1000;
constexpr std::uint32_t initial_stack = 0x0ff0;
constexpr std::uint32_t initial_lr = 0x3000;
constexpr std::uint32_t compare_import = 0x2000;
constexpr std::array<std::uint8_t, 4> input{1, 2, 3, 4};
constexpr std::array<std::uint8_t, 4> expected_result{1, 2, 3, 11};

void check_range(std::uint32_t addr, std::uint32_t length) {
    if (addr > guest_memory_size || length > guest_memory_size - addr) {
        throw std::out_of_range("access outside fixture guest memory");
    }
}

void run(const std::array<std::uint8_t, 4>& compare, std::uint8_t expected_count) {
    alignas(32) std::array<std::uint8_t, guest_memory_size> memory{};
    std::copy(input.begin(), input.end(), memory.begin() + 0x100);
    std::copy(compare.begin(), compare.end(), memory.begin() + 0x108);
    PPCContext ctx{};
    ctx.r1.u64 = initial_stack;
    ctx.lr = initial_lr;
    _xstart(ctx, memory.data());
    const std::array<std::uint8_t, 4> expected_count_bytes{0, 0, 0, expected_count};
    if (!std::equal(expected_result.begin(), expected_result.end(), memory.begin() + 0x104)) {
        throw std::runtime_error("guest big-endian load, indirect arithmetic, or store failed");
    }
    if (!std::equal(expected_count_bytes.begin(), expected_count_bytes.end(),
                    memory.begin() + 0x10c)) {
        throw std::runtime_error("guest import call returned an incorrect byte count");
    }
    if (ctx.r1.u64 != initial_stack || ctx.lr != initial_lr) {
        throw std::runtime_error("guest stack or link register was not restored");
    }
}
}

std::uint32_t fixture_load_u32(const std::uint8_t* base, std::uint32_t addr) {
    check_range(addr, 4);
    std::uint32_t value = 0;
    for (unsigned i = 0; i < 4; ++i) {
        value = (value << 8) | base[addr + i];
    }
    return value;
}

void fixture_store_u32(std::uint8_t* base, std::uint32_t addr, std::uint32_t value) {
    check_range(addr, 4);
    for (unsigned i = 0; i < 4; ++i) {
        base[addr + i] = static_cast<std::uint8_t>(value >> (24 - i * 8));
    }
}

void fixture_indirect_call(PPCContext& ctx, std::uint8_t* base, std::uint32_t addr) {
    if (addr == compare_import) {
        const auto length = ctx.r5.u32;
        const auto left = ctx.r3.u32;
        const auto right = ctx.r4.u32;
        check_range(left, length);
        check_range(right, length);
        ctx.r3.u64 = liberty::kernel::rtl_compare_memory(
            std::as_bytes(std::span(base + left, length)),
            std::as_bytes(std::span(base + right, length)));
        return;
    }
    for (const auto* mapping = PPCFuncMappings; mapping->host; ++mapping) {
        if (mapping->guest == addr) {
            mapping->host(ctx, base);
            return;
        }
    }
    std::fprintf(stderr, "unbound fixture guest function: 0x%08x\n", addr);
    throw std::runtime_error("unbound fixture guest function");
}

int main() {
    try {
        run(expected_result, 4);
        run({1, 0xff, 3, 11}, 3);
        run({0, 0, 0, 0}, 0);
        std::puts("PASS: translated PowerPC big-endian memory, indirect call, and RtlCompareMemory");
        return 0;
    } catch (const std::exception& error) {
        std::fprintf(stderr, "FAIL: %s\n", error.what());
        return 1;
    }
}
