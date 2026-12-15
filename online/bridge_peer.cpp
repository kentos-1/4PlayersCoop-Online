// Test-only stand-in for a game's tick loop. Never opens the live game channel.
#include "coop_online.h"
#include <chrono>
#include <thread>

using namespace coop_online;

Pose position(unsigned i) {
    return {120.f + 2*i, -45.f - i, 8.f + i, .25f * i - .5f};
}

int wmain(int argc, wchar_t** argv) {
    if (argc != 3 || std::wstring(argv[2]).size() != 1) return 1;
    const unsigned self = argv[2][0] - L'0';
    if (self >= 4) return 1;
    Bridge bridge(std::wstring(L"Local\\4PlayersCoop.test.") + argv[1] + argv[2]);
    const auto local = position(self);
    const auto end = clock_ms() + 15000;
    unsigned seen = 0;
    bool full = false;
    while (clock_ms() < end) {
        const auto room = bridge.exchange(&local, seen);
        seen = 0;
        if (room.received) {
            if (room.self != self || room.remote(self)) return 2;
            for (unsigned i = 0; i < 4; ++i) {
                if (!room.remote(i)) continue;
                const auto expected = position(i);
                if (room.poses[i].distance2(expected) != 0 ||
                    room.poses[i].heading != expected.heading) return 3;
                seen |= 1u << i;
            }
            if (room.mask == 15 && seen == (15u ^ (1u << self))) full = true;
            if (full && self < 3 && room.mask == 7 && seen == (7u ^ (1u << self))) return 0;
            if (full && self == 3 && !room.mask) return 0;
        }
        std::this_thread::sleep_for(std::chrono::milliseconds(10));
    }
    return 4;
}
