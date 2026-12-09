"""Compile the exact SDLCallback body with a blocked SDL write and injected failures."""
import argparse
from pathlib import Path
import subprocess
import tempfile

CPP = r'''
#include <algorithm>
#include <cassert>
#include <chrono>
#include <cstdio>
#include <cstdint>
#include <cstring>
#include <mutex>
#include <queue>
#include <stack>
#include <semaphore>
#include <thread>
#define SCOPE_profile_cpu_f(...) ((void)0)
#define REXAPU_ERROR(...) ((void)0)
#define REXAPU_WARN(...) ((void)0)
#define REXAPU_DEBUG(...) ((void)0)
#define SDL_stack_alloc(type, count) new type[count]
#define SDL_stack_free(ptr) delete[] ptr
#define REXCVAR_GET(name) false
#define assert_true(...) assert(__VA_ARGS__)
#define assert_unhandled_case(...) assert(false)
struct SDL_AudioStream {
  int calls = 0, bytes = 0;
  bool fail = false;
  std::binary_semaphore* entered = nullptr;
  std::binary_semaphore* resume = nullptr;
};
bool SDL_PutAudioStreamData(SDL_AudioStream* s, const float*, int len) {
  ++s->calls;
  if (s->entered) {
    s->entered->release();
    s->resume->acquire();
  }
  if (s->fail) return false;
  s->bytes += len;
  return true;
}
struct Semaphore {
  unsigned credits = 0;
  bool Release(int n, void*) { credits += n; return true; }
};
namespace conversion {
  void sequential_6_BE_to_interleaved_2_LE(float*, const float*, unsigned) {}
  void sequential_6_BE_to_interleaved_6_LE(float*, const float*, unsigned) {}
}
struct SDLAudioDriver {
  static constexpr unsigned channel_samples_ = 256;
  unsigned sdl_device_channels_ = 2;
  std::mutex frames_mutex_;
  uint32_t silent_blocks_ = 0, guest_blocks_ = 0;
  std::chrono::steady_clock::time_point next_report_{};
  std::queue<float*> frames_queued_;
  std::stack<float*> frames_unused_;
  Semaphore* semaphore_;
  static void SDLCallback(void*, SDL_AudioStream*, int, int);
};
'''
MAIN = r'''
int main() {
  Semaphore credit{};
  SDLAudioDriver driver{};
  driver.semaphore_ = &credit;
  SDL_AudioStream stream{};
  constexpr int bytes = 256 * 2 * sizeof(float);
  float a[256*6]{}, b[256*6]{};
  auto run = [&](int requested) {
    SDLAudioDriver::SDLCallback(&driver, &stream, requested, 0);
  };
  auto check = [](bool condition, const char* message) {
    if (!condition) { std::fprintf(stderr, "%s\n", message); std::exit(1); }
  };
  run(bytes);
  check(stream.calls == 1 && credit.credits == 0, "silence must not return a guest credit");
  stream.fail = true;
  run(bytes);
  check(stream.calls == 2 && credit.credits == 0, "failed silence enqueue must not return a credit");
  driver.frames_queued_.push(a);
  driver.frames_queued_.push(b);
  run(2 * bytes);
  check(stream.calls == 3 && driver.frames_queued_.size() == 1, "failed enqueue must stop that callback");
  check(credit.credits == 1 && driver.frames_unused_.top() == a,
        "one failed guest enqueue must recycle its block and return exactly one credit");
  stream.fail = false;
  run(bytes);
  check(stream.calls == 4 && stream.bytes == 2 * bytes && credit.credits == 2 &&
        driver.frames_unused_.top() == b && driver.frames_queued_.empty(),
        "a later successful callback must consume the next guest block and release its credit");
  std::binary_semaphore entered(0), resume(0);
  stream.entered = &entered;
  stream.resume = &resume;
  driver.frames_queued_.push(a);
  std::thread feeder([&] { run(bytes); });
  entered.acquire();
  // The guest producer needs this lock to enqueue. SDL's write is deliberately
  // held open so we can check the lock without a timing threshold.
  const bool producer_can_enqueue = driver.frames_mutex_.try_lock();
  if (producer_can_enqueue) {
    driver.frames_queued_.push(b);
    driver.frames_mutex_.unlock();
  }
  resume.release();
  feeder.join();
  check(producer_can_enqueue, "guest producer blocked behind an in-flight SDL write");
  check(driver.frames_queued_.size() == 1 && driver.frames_queued_.front() == b &&
        credit.credits == 3, "concurrent enqueue must survive and credit must return once");
  stream.entered = stream.resume = nullptr;
  run(bytes);
  check(credit.credits == 4 && driver.frames_queued_.empty(),
        "concurrently queued audio must play in the next callback");
  std::puts("Producer progress during SDL write, resumed FIFO, silence and error credits passed.");
}
'''
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="pinned src/audio/sdl/sdl_audio_driver.cpp")
    opts=parser.parse_args()
    data=opts.source.read_text()
    start=data.index("void SDLAudioDriver::SDLCallback(")
    end=data.index("\n}  // namespace rex::audio::sdl", start)
    with tempfile.TemporaryDirectory(prefix="audio-credit-") as tmp:
        source=Path(tmp)/"case.cpp"
        binary=Path(tmp)/"case"
        source.write_text(CPP+data[start:end]+MAIN)
        subprocess.run(["c++","-std=c++20","-pthread",str(source),"-o",str(binary)],check=True)
        return subprocess.run([str(binary)]).returncode

if __name__ == "__main__":
    raise SystemExit(main())
