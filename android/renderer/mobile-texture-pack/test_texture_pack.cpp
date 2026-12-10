#include "texture_pack.h"

#include <cassert>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <string>
#include <sys/wait.h>

using Pack = liberty::mobile::TexturePack;
int main() {
  char name[] = "/tmp/liberty-texture-pack-XXXXXX";
  const auto* directory = mkdtemp(name);
  assert(directory);
  const std::filesystem::path root(directory);
  Pack::InstallId id{};
  id[0] = 42;
  Pack::Shape shape{1, 18, 3, 4, 0, 4, 4, 1, 1, 4, 4, 0};
  const std::array<uint8_t, 8> source{1, 2, 3, 4, 5, 6, 7, 8};
  const auto exact = [] {
    std::array<uint8_t, 64> v{};
    for (size_t i = 0; i < v.size(); ++i) v[i] = uint8_t(i * 3);
    return v;
  }();
  std::array<uint8_t, 64> output;
  output.fill(0xff);
  const auto unchanged = output;
  {
    Pack pack(directory, id, 7);
    assert(!pack.Copy(1, shape, source, output) && output == unchanged);
    // A killed producer never published this payload; it may be discarded.
    std::ofstream(root / ".pending") << "incomplete";
    assert(pack.Put(1, shape, source, exact) == Pack::Result::kStored);
    assert(!std::filesystem::exists(root / ".pending"));
    assert(pack.Put(1, shape, source, exact) == Pack::Result::kAlreadyPresent);
  }
  Pack reader(directory, id, 7);
  assert(reader.Contains(1, shape, source, exact.size()));
  assert(reader.Copy(1, shape, source, output) && output == exact);
  auto different_source = source;
  different_source[0] = 0;
  auto other_shape = shape;
  other_shape[4] = 1;
  auto other_id = id;
  other_id[0] = 43;
  output = unchanged;
  assert(!reader.Copy(1, shape, different_source, output) && output == unchanged);
  assert(!reader.Copy(1, other_shape, source, output) && output == unchanged);
  assert(reader.Put(1, shape, different_source, exact) == Pack::Result::kCollision);
  assert(reader.Put(1, other_shape, source, exact) == Pack::Result::kCollision);
  assert(!Pack(directory, other_id, 7).Copy(1, shape, source, output) && output == unchanged);
  assert(!Pack(directory, id, 8).Copy(1, shape, source, output) && output == unchanged);
  assert(Pack(directory, other_id, 7).Put(1, shape, source, exact) == Pack::Result::kCollision);
  assert(Pack(directory, id, 8).Put(1, shape, source, exact) == Pack::Result::kCollision);
  const auto record = root / "0000000000000001.tex";
  const auto bytes = std::filesystem::file_size(record);
  assert(Pack(directory, id, 7, bytes).Put(2, shape, source, exact) == Pack::Result::kFull);
  assert(!std::filesystem::exists(root / "0000000000000002.tex"));
  {
    std::fstream damaged(record, std::ios::binary | std::ios::in | std::ios::out);
    damaged.seekp(-1, std::ios::end);
    damaged.put(0);
  }
  assert(!reader.Copy(1, shape, source, output) && output == unchanged);
  assert(!reader.Contains(1, shape, source, exact.size()));
  assert(reader.Put(1, shape, source, exact) == Pack::Result::kStored);
  std::filesystem::resize_file(record, bytes - 1);
  assert(!reader.Copy(1, shape, source, output) && output == unchanged);
  assert(reader.Put(1, shape, source, exact) == Pack::Result::kStored);
  assert(reader.Copy(1, shape, source, output) && output == exact);

  // Two producers race for the last entry. The directory lock limits total size.
  const auto pid = fork();
  assert(pid >= 0);
  if (pid == 0) {
    const auto result = Pack(directory, id, 7, 2 * bytes).Put(2, shape, source, exact);
    _exit(result == Pack::Result::kStored ? 0 : result == Pack::Result::kFull ? 1 : 2);
  }
  const auto result = Pack(directory, id, 7, 2 * bytes).Put(3, shape, source, exact);
  int status = 0;
  assert(waitpid(pid, &status, 0) == pid && WIFEXITED(status));
  assert((result == Pack::Result::kStored && WEXITSTATUS(status) == 1) ||
         (result == Pack::Result::kFull && WEXITSTATUS(status) == 0));
  const auto link = root / "0000000000000004.tex";
  std::filesystem::create_symlink(record, link);
  output = unchanged;
  assert(!reader.Copy(4, shape, source, output) && output == unchanged);
  assert(reader.Put(4, shape, source, exact) == Pack::Result::kError);
  assert(std::filesystem::is_symlink(link));
  std::filesystem::remove_all(root);
}
