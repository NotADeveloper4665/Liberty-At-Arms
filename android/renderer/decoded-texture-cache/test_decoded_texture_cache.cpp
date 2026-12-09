#include "decoded_texture_cache.h"
#include <cassert>
#include <iostream>

int main() {
  using Cache = rex::graphics::gta4_native::core::DecodedTextureCache;

  Cache cache(15, 2);
  Cache::Key a{717, {1, 9}}, b{717, {1, 9}}, different_format{717, {1, 10}};
  const std::array<uint8_t, 2> sa{1, 2}, sb{1, 3}, sc{4, 5};
  const std::array<uint8_t, 4> da{9, 8, 7, 6}, db{6, 7, 8, 9}, dc{10, 11, 12, 13};
  std::array<uint8_t, 4> out{1, 1, 1, 1}, untouched=out;
  assert(!cache.Copy(a, sa, out) && out == untouched);
  cache.Store(a, sa, da);
  assert(!cache.Copy(b, sb, out) && out == untouched); // intentional collision
  assert(!cache.Copy(different_format, sa, out) && out == untouched);
  cache.Store(b, sb, db);
  assert(cache.Copy(a, sa, out) && out == da); // a is now MRU
  cache.Store(different_format, sc, dc);
  assert(!cache.Copy(b, sb, out)); // b was LRU
  assert(cache.Copy(a, sa, out) && out == da);
  assert(cache.Copy(different_format, sc, out) && out == dc);
  cache.Store(a, sa, db);
  assert(cache.Copy(a, sa, out) && out == da); // repeated insertion does not reallocate
  std::array<uint8_t, 16> huge{};
  cache.Store(b, sb, huge);
  auto stats=cache.Observe(4000, 7000);
  assert(stats.entries == 2 && stats.bytes == 12 && stats.evictions == 1);
  assert(stats.hits == 4 && stats.misses == 4 && stats.lookup_ns == 4000 && stats.decode_ns == 7000);
  Cache byte_budget(6, 10);
  byte_budget.Store(a, sa, da);
  byte_budget.Store(b, sb, db);
  assert(!byte_budget.Copy(a, sa, out) && byte_budget.Copy(b, sb, out) && out == db);
  Cache disabled(0, 0);
  disabled.Store(a, sa, da);
  assert(!disabled.Copy(a, sa, out) && disabled.Observe(0, 0).bytes == 0);
  std::cout << "Texture cache content equality, lookup, LRU, limits, and counters passed.\n";
}
