#pragma once

#include <algorithm>
#include <array>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <span>
#include <string_view>
#include <vector>

#include <dirent.h>
#include <fcntl.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <sys/statvfs.h>
#include <unistd.h>

namespace liberty::mobile {

// Cache of *exact* converter results, not a second decoder. A pack directory
// belongs to one verified installed-content identity and converter revision.
// The caller supplies the same canonical source blocks and shape to both the
// prepare path and the renderer. A hash is just a filename, not an identity test.
class TexturePack {
 public:
  using Bytes = std::span<const uint8_t>;
  using InstallId = std::array<uint8_t, 32>;
  using Shape = std::array<uint32_t, 12>;
  enum class Result { kStored, kAlreadyPresent, kFull, kCollision, kError };
  static constexpr uint32_t kMaxSource = 512 * 1024;
  static constexpr uint32_t kMaxDecoded = 2 * 1024 * 1024;
  static constexpr uint64_t kMaxPack = 256ull * 1024 * 1024;

  // Parent and creation of the per-install directory are owned by the app.
  // A missing directory is simply a disabled cache.
  TexturePack(const char* directory, InstallId install, uint32_t converter,
              uint64_t budget = kMaxPack) noexcept
      : dir_(open(directory, O_RDONLY | O_DIRECTORY | O_CLOEXEC | O_NOFOLLOW)),
        install_(install), converter_(converter), budget_(std::min(budget, kMaxPack)) {}
  TexturePack(const TexturePack&) = delete;
  TexturePack& operator=(const TexturePack&) = delete;

  // No writes on a miss, and no output is modified until the record is verified.
  bool Copy(uint64_t hash, const Shape& shape, Bytes source, std::span<uint8_t> out) const {
    if (!Valid(source.size(), out.size()) || dir_.fd < 0) return false;
    return Read(hash, shape, source, out.size(), out) == State::kHit;
  }

  // A resumed preparer can skip re-conversion only after validating the
  // previously published record, including its payload checksum.
  bool Contains(uint64_t hash, const Shape& shape, Bytes source, size_t decoded_size) const {
    if (!Valid(source.size(), decoded_size) || dir_.fd < 0) return false;
    return Read(hash, shape, source, decoded_size, {}) == State::kHit;
  }

  // Only the preparation worker calls Put, never the rendering thread.
  // An interrupted write leaves at most .pending; the next writer discards it.
  Result Put(uint64_t hash, const Shape& shape, Bytes source, Bytes pixels) const {
    if (dir_.fd < 0 || !Valid(source.size(), pixels.size())) return Result::kError;
    File lock(openat(dir_.fd, ".lock", O_RDWR | O_CREAT | O_CLOEXEC | O_NOFOLLOW, 0600));
    struct stat lock_stat {};
    if (lock.fd < 0 || fstat(lock.fd, &lock_stat) || !S_ISREG(lock_stat.st_mode))
      return Result::kError;
    while (flock(lock.fd, LOCK_EX)) {
      if (errno != EINTR) return Result::kError;
    }
    const auto state = Read(hash, shape, source, pixels.size(), {});
    if (state == State::kHit) return Result::kAlreadyPresent;
    if (state == State::kOther) return Result::kCollision;
    if (unlinkat(dir_.fd, ".pending", 0) && errno != ENOENT) return Result::kError;
    uint64_t used = 0;
    if (!Usage(used)) return Result::kError;
    const auto header = MakeHeader(shape, source.size(), pixels.size(), Checksum(pixels));
    const auto bytes = header.size() + source.size() + pixels.size();
    if (used > budget_ || bytes > budget_ - used) return Result::kFull;
    struct statvfs space {};
    if (fstatvfs(dir_.fd, &space) || !space.f_frsize) return Result::kError;
    // Leave at least 64 MiB for the app and other processes; write errors still
    // protect us if another process consumes the space after this check.
    constexpr uint64_t reserve = 64ull * 1024 * 1024;
    const auto block = uint64_t(space.f_frsize);
    if (uint64_t(space.f_bavail) < 1 + (reserve + bytes - 1) / block)
      return Result::kFull;
    File tmp(openat(dir_.fd, ".pending",
                    O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC | O_NOFOLLOW, 0600));
    if (tmp.fd < 0) return Result::kError;
    const auto filename = Name(hash);
    if (!Write(tmp.fd, header) || !Write(tmp.fd, source) || !Write(tmp.fd, pixels) ||
        !Sync(tmp.fd) || renameat(dir_.fd, ".pending", dir_.fd, filename.data())) {
      unlinkat(dir_.fd, ".pending", 0);
      return Result::kError;
    }
    return Sync(dir_.fd) ? Result::kStored : Result::kError;
  }

 private:
  struct File {
    explicit File(int descriptor) : fd(descriptor) {}
    ~File() { if (fd >= 0) close(fd); }
    File(const File&) = delete;
    File& operator=(const File&) = delete;
    const int fd;
  };
  enum class State { kMiss, kHit, kOther };
  // magic, install digest, converter revision, lengths, shape and payload CRC
  using Header = std::array<uint8_t, 104>;
  static constexpr std::array<uint8_t, 8> kMagic{'L','A','A','T','E','X',1,0};
  static bool Valid(size_t source, size_t pixels) noexcept {
    return source && source <= kMaxSource && pixels && pixels <= kMaxDecoded;
  }
  static std::array<char, 21> Name(uint64_t hash) noexcept {
    std::array<char, 21> name{};
    std::snprintf(name.data(), name.size(), "%016llx.tex", static_cast<unsigned long long>(hash));
    return name;
  }
  static bool IsRecord(std::string_view name) {
    return name.size() == 20 && name.substr(16) == ".tex" &&
           name.substr(0, 16).find_first_not_of("0123456789abcdef") == std::string_view::npos;
  }
  static void Put32(Header& h, size_t off, uint32_t v) noexcept {
    for (size_t i = 0; i < 4; ++i) h[off + i] = uint8_t(v >> (i * 8));
  }
  static uint32_t Get32(const Header& h, size_t off) noexcept {
    uint32_t out = 0;
    for (size_t i = 0; i < 4; ++i) out |= uint32_t(h[off + i]) << (i * 8);
    return out;
  }
  Header MakeHeader(const Shape& shape, size_t source, size_t pixels, uint32_t crc) const {
    Header h{};
    std::copy(kMagic.begin(), kMagic.end(), h.begin());
    std::copy(install_.begin(), install_.end(), h.begin() + 8);
    Put32(h, 40, converter_);
    Put32(h, 44, uint32_t(source));
    Put32(h, 48, uint32_t(pixels));
    for (size_t i = 0; i < shape.size(); ++i) Put32(h, 52 + i * 4, shape[i]);
    Put32(h, 100, crc);
    return h;
  }
  static uint32_t Checksum(Bytes payload) noexcept {
    static constexpr auto table = [] {
      std::array<uint32_t, 256> t{};
      for (uint32_t i = 0; i < t.size(); ++i) {
        uint32_t v = i;
        for (int b = 0; b < 8; ++b) v = (v >> 1) ^ ((v & 1) ? 0xedb88320u : 0u);
        t[i] = v;
      }
      return t;
    }();
    uint32_t v = 0xffffffffu;
    for (auto byte : payload) v = (v >> 8) ^ table[(v ^ byte) & 0xffu];
    return ~v;
  }
  static bool ReadAll(int fd, std::span<uint8_t> dst) {
    while (!dst.empty()) {
      const auto n = read(fd, dst.data(), dst.size());
      if (n < 0 && errno == EINTR) continue;
      if (n <= 0) return false;
      dst = dst.subspan(size_t(n));
    }
    return true;
  }
  static bool Write(int fd, Bytes src) {
    while (!src.empty()) {
      const auto n = write(fd, src.data(), src.size());
      if (n < 0 && errno == EINTR) continue;
      if (n <= 0) return false;
      src = src.subspan(size_t(n));
    }
    return true;
  }
  static bool Sync(int fd) {
    int result;
    do { result = fsync(fd); } while (result < 0 && errno == EINTR);
    return result == 0;
  }
  State Read(uint64_t hash, const Shape& shape, Bytes source, size_t expected,
             std::span<uint8_t> out) const {
    const auto name = Name(hash);
    File file(openat(dir_.fd, name.data(), O_RDONLY | O_NONBLOCK | O_CLOEXEC | O_NOFOLLOW));
    struct stat st {};
    Header h{};
    if (file.fd < 0 || fstat(file.fd, &st) || !S_ISREG(st.st_mode) || st.st_size < 0 ||
        !ReadAll(file.fd, h)) return State::kMiss;
    const auto src_len = Get32(h, 44);
    const auto dst_len = Get32(h, 48);
    const auto crc = Get32(h, 100);
    if (!std::equal(kMagic.begin(), kMagic.end(), h.begin()) ||
        !Valid(src_len, dst_len) ||
        uint64_t(st.st_size) != h.size() + uint64_t(src_len) + dst_len) return State::kMiss;
    if (!std::equal(install_.begin(), install_.end(), h.begin() + 8) ||
        Get32(h, 40) != converter_) return State::kOther;
    if (h != MakeHeader(shape, source.size(), expected, crc)) return State::kOther;
    std::array<uint8_t, 4096> block{};
    while (!source.empty()) {
      const auto n = std::min(source.size(), block.size());
      auto chunk = std::span(block).first(n);
      if (!ReadAll(file.fd, chunk)) return State::kMiss;
      if (!std::ranges::equal(chunk, source.first(n))) return State::kOther;
      source = source.subspan(n);
    }
    std::vector<uint8_t> pixels(dst_len);
    if (!ReadAll(file.fd, pixels) || Checksum(pixels) != crc) return State::kMiss;
    if (!out.empty()) std::memcpy(out.data(), pixels.data(), pixels.size());
    return State::kHit;
  }
  bool Usage(uint64_t& used) const {
    const int scan = openat(dir_.fd, ".", O_RDONLY | O_DIRECTORY | O_CLOEXEC);
    if (scan < 0) return false;
    DIR* entries = fdopendir(scan);
    if (!entries) { close(scan); return false; }
    bool ok = true;
    for (;;) {
      errno = 0;
      const auto* entry = readdir(entries);
      if (!entry) { ok = errno == 0; break; }
      if (!IsRecord(entry->d_name)) continue;
      struct stat st {};
      if (fstatat(dir_.fd, entry->d_name, &st, AT_SYMLINK_NOFOLLOW) ||
          !S_ISREG(st.st_mode) || st.st_size < 0 ||
          uint64_t(st.st_size) > UINT64_MAX - used) { ok = false; break; }
      used += uint64_t(st.st_size);
    }
    return closedir(entries) == 0 && ok;
  }

  const File dir_;
  const InstallId install_;
  const uint32_t converter_;
  const uint64_t budget_;
};

}  // namespace liberty::mobile
