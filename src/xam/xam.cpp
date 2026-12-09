#include "xam.hpp"
#include <cerrno>
#include <fcntl.h>
#include <stdexcept>
#include <string>
#include <system_error>
#include <sys/stat.h>
#include <unistd.h>
#include <utility>

namespace liberty::xam {
namespace {
constexpr int directory_flags = O_RDONLY | O_DIRECTORY | O_CLOEXEC | O_NOFOLLOW;
int checked_fd(int fd, const char* operation) {
    if (fd < 0) throw std::system_error(errno, std::generic_category(), operation);
    return fd;
}
int open_root(const std::filesystem::path& root) {
    if (root.empty() || root.native().find('\0') != std::string::npos)
        throw std::invalid_argument("invalid content root");
    return checked_fd(::open(root.c_str(), directory_flags), "open content root");
}
}
std::optional<LocalUser> XamUserGetSigninInfo(std::uint32_t index) noexcept {
    if (index != 0) return std::nullopt;
    return LocalUser{0, "Local Player"};
}
File::~File() { if (fd_ >= 0) (void)::close(fd_); }
File::File(File&& other) noexcept : fd_(std::exchange(other.fd_, -1)) {}
File& File::operator=(File&& other) noexcept {
    if (this != &other) {
        if (fd_ >= 0) (void)::close(fd_);
        fd_ = std::exchange(other.fd_, -1);
    }
    return *this;
}
ContentRoot::ContentRoot(const std::filesystem::path& root) : root_(open_root(root)) {}
File ContentRoot::open_file(std::string_view relative) const {
    File directory(checked_fd(::fcntl(root_.get(), F_DUPFD_CLOEXEC, 0), "duplicate content root"));
    for (;;) {
        const auto slash = relative.find('/');
        const auto part = relative.substr(0, slash);
        if (part.empty() || part == "." || part == ".." ||
            part.find_first_of("\\:") != part.npos || part.find('\0') != part.npos)
            throw std::invalid_argument("invalid content path component");
        const std::string name(part);
        if (slash == relative.npos) {
            File file(checked_fd(::openat(directory.get(), name.c_str(),
                         O_RDONLY | O_CLOEXEC | O_NOFOLLOW | O_NONBLOCK), "open content file"));
            struct stat st{};
            if (::fstat(file.get(), &st) < 0)
                throw std::system_error(errno, std::generic_category(), "stat content file");
            if (!S_ISREG(st.st_mode)) throw std::invalid_argument("content is not a regular file");
            return file;
        }
        directory = File(checked_fd(::openat(directory.get(), name.c_str(), directory_flags),
                                    "open content directory"));
        relative.remove_prefix(slash + 1);
    }
}
}
