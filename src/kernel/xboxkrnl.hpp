#pragma once
#include <cstddef>
#include <functional>
#include <stdexcept>
#include <thread>
#include <type_traits>
#include <utility>

namespace liberty::kernel {
// Host API only: no guest thread object, PPC context, stack ABI, or NTSTATUS.
// The owner must retain and join the returned thread from another thread.
template<class F>
    requires std::is_nothrow_invocable_v<std::decay_t<F>&>
[[nodiscard]] std::jthread NtCreateThread(F&& callback) {
    if constexpr (std::is_pointer_v<std::decay_t<F>> ||
                  std::is_member_pointer_v<std::decay_t<F>>) {
        if (callback == nullptr) throw std::invalid_argument("null host entry point");
    }
    return std::jthread([fn = std::forward<F>(callback)]() mutable noexcept {
        std::invoke(fn);
    });
}

class HostMapping final {
public:
    ~HostMapping();
    HostMapping(HostMapping&& other) noexcept;
    HostMapping& operator=(HostMapping&& other) noexcept;
    HostMapping(const HostMapping&) = delete;
    HostMapping& operator=(const HostMapping&) = delete;
    [[nodiscard]] std::byte* data() const noexcept { return address_; }
    [[nodiscard]] std::size_t size() const noexcept { return length_; }
private:
    friend HostMapping MmAllocatePhysicalMemoryEx(std::size_t);
    HostMapping(std::byte* address, std::size_t length) noexcept
        : address_(address), length_(length) {}
    void reset() noexcept;
    std::byte* address_{};
    std::size_t length_{};
};

// Anonymous host virtual storage only. Not guest physical RAM, DMA, or pinned memory.
[[nodiscard]] HostMapping MmAllocatePhysicalMemoryEx(std::size_t bytes);
}
