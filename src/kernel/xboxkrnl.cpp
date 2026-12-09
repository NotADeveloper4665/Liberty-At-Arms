#include "xboxkrnl.hpp"
#include <cerrno>
#include <stdexcept>
#include <system_error>
#include <sys/mman.h>

namespace liberty::kernel {
void HostMapping::reset() noexcept {
    if (length_ != 0) (void)::munmap(address_, length_);
    address_ = nullptr;
    length_ = 0;
}
HostMapping::~HostMapping() { reset(); }
HostMapping::HostMapping(HostMapping&& other) noexcept
    : address_(std::exchange(other.address_, nullptr)),
      length_(std::exchange(other.length_, 0)) {}
HostMapping& HostMapping::operator=(HostMapping&& other) noexcept {
    if (this != &other) {
        reset();
        address_ = std::exchange(other.address_, nullptr);
        length_ = std::exchange(other.length_, 0);
    }
    return *this;
}
HostMapping MmAllocatePhysicalMemoryEx(std::size_t bytes) {
    if (bytes == 0) throw std::invalid_argument("empty host memory request");
    void* address = ::mmap(nullptr, bytes, PROT_READ | PROT_WRITE,
                           MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (address == MAP_FAILED)
        throw std::system_error(errno, std::generic_category(), "mmap");
    return HostMapping(static_cast<std::byte*>(address), bytes);
}
}
