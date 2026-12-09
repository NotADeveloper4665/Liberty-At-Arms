#pragma once
#include <cstdint>
#include <filesystem>
#include <optional>
#include <string_view>

namespace liberty::xam {
struct LocalUser { std::uint32_t index; std::string_view name; };
// Local-only test identity; no Xbox Live, real IDs, or guest output structs.
[[nodiscard]] std::optional<LocalUser> XamUserGetSigninInfo(std::uint32_t index) noexcept;

class File final {
public:
    ~File();
    File(File&& other) noexcept;
    File& operator=(File&& other) noexcept;
    File(const File&) = delete;
    File& operator=(const File&) = delete;
    [[nodiscard]] int get() const noexcept { return fd_; }
private:
    friend class ContentRoot;
    explicit File(int fd) noexcept : fd_(fd) {}
    int fd_;
};

class ContentRoot final {
public:
    // Caller selects a trusted host directory; Android uses an app-accessible path.
    explicit ContentRoot(const std::filesystem::path& root);
    // Relative POSIX names only, no symlinks, no write/create; errors are host exceptions.
    [[nodiscard]] File open_file(std::string_view relative) const;
private:
    File root_;
};
}
