#include "kernel/guest_tls.hpp"

#include <algorithm>
#include <stdexcept>

namespace liberty::kernel {
namespace {
std::size_t checked_capacity(std::size_t capacity) {
    if (capacity >= GuestTls::no_slot) throw std::length_error("invalid guest TLS capacity");
    return capacity;
}
}

GuestTls::GuestTls(std::size_t capacity) : allocated_(checked_capacity(capacity), false) {}

bool GuestTls::register_thread(ThreadId thread) {
    const std::lock_guard guard(mutex_);
    return thread_values_.try_emplace(thread, allocated_.size(), 0).second;
}

bool GuestTls::unregister_thread(ThreadId thread) {
    const std::lock_guard guard(mutex_);
    return thread_values_.erase(thread) != 0;
}

GuestTls::Slot GuestTls::allocate() {
    const std::lock_guard guard(mutex_);
    const auto next = std::find(allocated_.begin(), allocated_.end(), false);
    if (next == allocated_.end()) return no_slot;
    *next = true;
    return static_cast<Slot>(next - allocated_.begin());
}

bool GuestTls::free(Slot slot) {
    const std::lock_guard guard(mutex_);
    if (slot >= allocated_.size() || !allocated_[slot]) return false;
    for (auto& entry : thread_values_) entry.second[slot] = 0;
    allocated_[slot] = false;
    return true;
}

std::uint32_t GuestTls::get(ThreadId thread, Slot slot) const {
    const std::lock_guard guard(mutex_);
    const auto it = thread_values_.find(thread);
    if (slot >= allocated_.size() || !allocated_[slot] || it == thread_values_.end()) return 0;
    return it->second[slot];
}

bool GuestTls::set(ThreadId thread, Slot slot, std::uint32_t value) {
    const std::lock_guard guard(mutex_);
    const auto it = thread_values_.find(thread);
    if (slot >= allocated_.size() || !allocated_[slot] || it == thread_values_.end()) return false;
    it->second[slot] = value;
    return true;
}
}
