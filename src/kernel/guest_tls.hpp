#pragma once

#include <cstddef>
#include <cstdint>
#include <mutex>
#include <unordered_map>
#include <vector>

namespace liberty::kernel {

// One instance per guest process. Thread IDs come from the guest scheduler,
// not from the current host OS thread. Values are 32-bit guest values, never
// dereferenced as host pointers. A future PPC ABI binding supplies thread ID
// and slot capacity from the loaded title rather than from the host.
class GuestTls final {
public:
    using ThreadId = std::uint32_t;
    using Slot = std::uint32_t;
    static constexpr Slot no_slot = UINT32_MAX;

    explicit GuestTls(std::size_t capacity);
    [[nodiscard]] bool register_thread(ThreadId thread);
    [[nodiscard]] bool unregister_thread(ThreadId thread);
    [[nodiscard]] Slot allocate();
    [[nodiscard]] bool free(Slot slot);
    [[nodiscard]] std::uint32_t get(ThreadId thread, Slot slot) const;
    [[nodiscard]] bool set(ThreadId thread, Slot slot, std::uint32_t value);

private:
    mutable std::mutex mutex_;
    std::vector<bool> allocated_;
    std::unordered_map<ThreadId, std::vector<std::uint32_t>> thread_values_;
};
}
