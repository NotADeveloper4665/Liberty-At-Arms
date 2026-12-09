#include "kernel/guest_tls.hpp"

#include <cstdio>

namespace {
using liberty::kernel::GuestTls;

bool isolates_and_recycles() {
    constexpr GuestTls::ThreadId first = 7, second = 11;
    GuestTls tls(2);
    const auto a = tls.allocate();
    const auto b = tls.allocate();
    if (a == GuestTls::no_slot || b == GuestTls::no_slot || a == b ||
        tls.allocate() != GuestTls::no_slot) return false;

    if (!tls.register_thread(first) || !tls.register_thread(second) ||
        tls.register_thread(first)) return false;
    if (tls.get(first, a) != 0 || tls.get(second, a) != 0) return false;
    if (!tls.set(first, a, 0xdead0011) || !tls.set(second, a, 0xfeed0022) ||
        !tls.set(second, b, 0x12345678)) return false;
    if (tls.get(first, a) != 0xdead0011 || tls.get(second, a) != 0xfeed0022 ||
        tls.get(first, b) != 0) return false;

    if (!tls.free(a) || tls.free(a) || tls.set(first, a, 1) ||
        tls.set(first, GuestTls::no_slot, 1) || tls.set(99, b, 1)) return false;
    if (tls.get(first, a) != 0 || tls.get(second, a) != 0 || tls.get(second, b) != 0x12345678) {
        return false;
    }

    if (tls.allocate() != a || tls.get(first, a) != 0 || tls.get(second, a) != 0) return false;
    if (!tls.unregister_thread(second) || tls.unregister_thread(second) || tls.get(second, b) != 0 ||
        !tls.register_thread(second) || tls.get(second, b) != 0) return false;

    GuestTls separate_process(1);
    const auto c = separate_process.allocate();
    return c != GuestTls::no_slot && separate_process.register_thread(first) &&
           tls.set(first, a, 0xffffffff) && tls.get(first, a) == 0xffffffff &&
           separate_process.get(first, c) == 0;
}
} // namespace

int main() {
    if (!isolates_and_recycles()) {
        std::fputs("FAIL: guest TLS slot and thread isolation\n", stderr);
        return 1;
    }
    std::puts("PASS: guest TLS isolation, exhaustion, slot reuse, and thread teardown");
    return 0;
}
