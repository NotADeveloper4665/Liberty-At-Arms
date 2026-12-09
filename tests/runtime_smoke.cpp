#include "kernel/xboxkrnl.hpp"
#include "xam/xam.hpp"

#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <system_error>
#include <unistd.h>

namespace fs = std::filesystem;
using namespace liberty;

namespace {
void require(bool yes, const char* message) {
    if (!yes) throw std::runtime_error(message);
}

struct Fixture {
    fs::path root;
    Fixture() {
        std::string pattern = (fs::temp_directory_path() / "liberty-smoke-XXXXXX").string();
        if (!::mkdtemp(pattern.data())) throw std::runtime_error("mkdtemp");
        root = pattern;
    }
    ~Fixture() {
        std::error_code ec;
        fs::remove_all(root, ec);
    }
};

bool rejects(const xam::ContentRoot& root, const char* path) {
    try { (void)root.open_file(path); }
    catch (const std::invalid_argument&) { return true; }
    catch (const std::system_error&) { return true; }
    return false;
}
}

int main() try {
    bool completed = false;
    auto thread = kernel::NtCreateThread([&completed]() noexcept { completed = true; });
    thread.join();
    require(completed, "host entry didn't run");
    auto memory = kernel::MmAllocatePhysicalMemoryEx(7103);
    require(memory.size() == 7103 && memory.data()[0] == std::byte{0}, "invalid mapping");
    memory.data()[0] = std::byte{42};
    memory.data()[7102] = std::byte{21};
    auto moved = std::move(memory);
    require(memory.size() == 0 && moved.data()[0] == std::byte{42}
            && moved.data()[7102] == std::byte{21}, "mapping move failed");

    const auto user = xam::XamUserGetSigninInfo(0);
    require(user && user->index == 0 && !xam::XamUserGetSigninInfo(1), "invalid local user");

    Fixture fixture;
    fs::create_directory(fixture.root / "sub");
    std::ofstream(fixture.root / "sub" / "file") << "test";
    fs::create_symlink("sub/file", fixture.root / "link");
    fs::create_directory_symlink("sub", fixture.root / "sub-link");
    xam::ContentRoot root(fixture.root);
    auto file = root.open_file("sub/file");
    char buf[4]{};
    require(::read(file.get(), buf, sizeof buf) == sizeof buf
            && std::string_view(buf, sizeof buf) == "test", "content read failed");
    require(rejects(root, "../file") && rejects(root, "/sub/file")
            && rejects(root, "link") && rejects(root, "sub-link/file")
            && rejects(root, "sub") && rejects(root, "sub//file"),
            "invalid content path accepted");
    std::cout << "Runtime smoke test passed\n";
    return 0;
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}
