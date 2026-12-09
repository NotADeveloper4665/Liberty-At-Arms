#pragma once
#include <cstdint>

struct PPCContext;
std::uint32_t fixture_load_u32(const std::uint8_t* base, std::uint32_t addr);
void fixture_store_u32(std::uint8_t* base, std::uint32_t addr, std::uint32_t value);
void fixture_indirect_call(PPCContext& ctx, std::uint8_t* base, std::uint32_t addr);

#define PPC_LOAD_U32(addr) fixture_load_u32(base, addr)
#define PPC_STORE_U32(addr, value) fixture_store_u32(base, addr, value)
#define PPC_CALL_INDIRECT_FUNC(addr) fixture_indirect_call(ctx, base, addr)
