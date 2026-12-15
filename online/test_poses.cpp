#include "coop_online.h"
#include <limits>
#define NOMINMAX
#include <windows.h>

int main() {
    using namespace coop_online;
    Room room{100, 1, 15};
    room.poses[0] = {1, 2, 3, 3.13f};
    room.poses[2].x = std::numeric_limits<float>::quiet_NaN();
    if (!room.remote(0) || room.remote(1) || room.remote(2) || !room.remote(3) || room.remote(4)) return 1;
    Track t;
    if (t.update(room, 0, 100).x != 1) return 2;
    room.received += 50;
    room.poses[0] = {3, 4, 5, -3.13f};
    const auto mid = t.update(room, 0, 175);
    if (mid.x != 2 || mid.y != 3 || mid.z != 4 || std::abs(mid.heading - 3.14159f) > .001f) return 3;
    if (t.update(room, 0, 200).x != 3) return 4;
    room.received += 50;
    room.poses[0].x = 40;
    if (t.update(room, 0, 200).x != 40) return 5;
    room.received = 0;
    if (room.remote(0)) return 6;
    if (room.meeting_point()) return 13;
    room.received = 1;
    std::array<Pose, 4> points{room.poses[0]};
    for (unsigned i = 1; i < 4; ++i) {
        room.self = i;
        const auto point = room.meeting_point();
        if (!point || point->z != points[0].z + .25f) return 14;
        for (unsigned j = 0; j < i; ++j)
            if (point->distance2(points[j]) < 2.25f) return 15;
        points[i] = *point;
    }
    room.self = 0;
    if (room.meeting_point()) return 16;
    room.self = 1;
    room.mask = 14;
    if (room.meeting_point()) return 17;
    room.mask = 15;
    room.poses[0].x = 16000;
    if (room.meeting_point()) return 18;

    const auto name = L"Local\\4PlayersCoop.restart." + std::to_wstring(GetCurrentProcessId());
    const auto lock = CreateMutexW(nullptr, FALSE, (name + L".lock").c_str());
    if (!lock) return 7;
    {
        Bridge bridge(name);
        for (int attempt = 0; attempt < 2; ++attempt) {
            const auto page = CreateFileMappingW(INVALID_HANDLE_VALUE, nullptr, PAGE_READWRITE, 0, 112, name.c_str());
            if (!page) return 8;
            auto stamp = static_cast<std::uint64_t*>(MapViewOfFile(page, FILE_MAP_WRITE, 0, 0, 112));
            if (!stamp) return 9;
            *stamp = 0;
            bridge.exchange(nullptr, 0);
            if (!*stamp) return 10 + attempt;
            UnmapViewOfFile(stamp);
            CloseHandle(page);
        }
    }
    CloseHandle(lock);
    if (OpenFileMappingW(FILE_MAP_WRITE, FALSE, name.c_str())) return 12;
}
