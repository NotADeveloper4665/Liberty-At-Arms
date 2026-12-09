#include "spatial_hud_policy.h"
#include <cassert>
#include <iostream>

int main() {
  using namespace rex::graphics::gta4_native::spatial_hud;
  {
    Plan p;
    p.Add(4, Event::Paint);  // world draws before the final scene composite
    p.Add(9, Event::Scene);
    p.Add(10, Event::Hud);
    p.Add(11, Event::Paint); // a safe late draw on the same target
    p.Add(12, Event::Hud);
    assert(p.Ready() && p.first == 10 && p.draws == 3);
    p.Add(13, Event::Unsupported);
    assert(!p.Ready());    // never present a partially replayed HUD tail
    p.Add(14, Event::Scene);
    p.Add(15, Event::Hud);
    assert(p.Ready() && p.first == 15 && p.draws == 1);
  }
  {
    Plan p;
    p.Add(1, Event::Hud);
    assert(!p.Ready());    // menus/hud without verified scene
    p.Add(3, Event::Scene);
    p.Add(4, Event::Paint);
    p.Add(5, Event::Hud);
    assert(!p.Ready());    // do not upscale unknown pre-HUD 2D work
  }
  constexpr auto normal = OutputExtent(1280,720,1920,1080);
  static_assert(normal.width == 1920 && normal.height == 1080);
  constexpr auto pixel = OutputExtent(1616,720,2424,1080);
  static_assert(pixel.width == 2424 && pixel.height == 1080);
  constexpr auto tablet = OutputExtent(960,720,1440,1080);
  static_assert(tablet.width == 1440 && tablet.height == 1080);
  static_assert(!OutputExtent(1616,720,2300,1030).width);
  constexpr auto wide = OutputExtent(1600,720,2400,1080);
  static_assert(wide.width == 2400 && wide.height == 1080);
  static_assert(!OutputExtent(1280,720,1920,1000).width);
  static_assert(!OutputExtent(1600,720,1920,1080).width);
  static_assert(!OutputExtent(1920,1080,2400,1080).width);
  static_assert(!OutputExtent(UINT32_MAX,720,UINT32_MAX,1080).width);
  constexpr auto request675 = OutputExtent(1200,675,1920,1080);
  static_assert(request675.width == 1920 && request675.height == 1080);
  constexpr auto pixel675 = OutputExtent(1515,675,2424,1080);
  static_assert(pixel675.width == 2424 && pixel675.height == 1080);
  constexpr auto pixelEvenWidth = OutputExtent(1514,675,2424,1080);
  static_assert(pixelEvenWidth.width == 2422 && pixelEvenWidth.height == 1080);
  constexpr auto tablet675 = OutputExtent(900,675,1440,1080);
  static_assert(tablet675.width == 1440 && tablet675.height == 1080);
  constexpr auto tall675 = OutputExtent(1462,675,2340,1080);
  static_assert(tall675.width == 2339 && tall675.height == 1080);
  static_assert(!OutputExtent(1515,675,2340,1020).width);
  static_assert(SelectWorldCap(0,true)==675 && SelectWorldCap(720,true)==675);
  static_assert(SelectWorldCap(720,false)==720 && SelectWorldCap(0,false)==0);
  static_assert(SelectWorldCap(540,true)==540 && SelectWorldCap(900,true)==900);
  std::cout << "675p/720p world caps, HUD order, fallback, and phone aspect tests passed\n";
}
