#include "gta4_aspect_policy.h"

#include <cassert>
#include <cmath>
#include <iostream>
#include <limits>

int main() {
  using namespace gta4::aspect;
  constexpr double half_radians = 3.14159265358979323846 / 360.0;
  auto horizontal = [&](double vertical, double aspect) {
    return std::atan(std::tan(vertical * half_radians) * aspect) / half_radians;
  };
  for (auto aspect : {4.0 / 3.0, 16.0 / 9.0, 20.0 / 9.0, 21.0 / 9.0}) {
    for (double authored : {32.0, 45.0, 55.0, 70.0, 90.0}) {
      const auto base = ExpandVerticalFov(authored, aspect);
      const auto widen = GameplayVerticalFov(base, aspect, 5., true);
      assert(std::abs(horizontal(widen, aspect) - horizontal(base, aspect) - 5.) < 1e-9);
      assert(GameplayVerticalFov(base, aspect, 0., true) == base);
      assert(GameplayVerticalFov(base, aspect, 5., false) == base);
      assert(GameplayVerticalFov(base, aspect, -5., true) == base);
      assert(GameplayVerticalFov(base, aspect, 999., true) ==
             GameplayVerticalFov(base, aspect, 10., true));
      assert(widen == GameplayVerticalFov(base, aspect, 5., true));
    }
  }
  assert(GameplayVerticalFov(179., 2., 5., true) == 179.);
  assert(GameplayVerticalFov(55., 0., 5., true) == 55.);
  assert(GameplayVerticalFov(55., 2., std::numeric_limits<double>::quiet_NaN(), true) == 55.);
  assert(std::abs(horizontal(GameplayVerticalFov(145., 2., 10., true), 2.) - 165.) < 1e-9);
  assert(GameplayVerticalFov(175., 2., 5., true) == 175.);
  std::cout << "Gameplay field-of-view policy checks passed\n";
}
