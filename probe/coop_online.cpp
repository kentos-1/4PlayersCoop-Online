#include "coop_online.h"
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstddef>

namespace coop_online {
// Must match online/client.py. Both timestamps use the Windows boot clock.
struct Page {
    std::uint64_t game, network;
    std::uint32_t ready, self, mask, rendered;
    Pose local;
    std::array<Pose, 4> poses;
};
static_assert(sizeof(Page) == 112 && offsetof(Page, poses) == 48);

Bridge::~Bridge() {
    if (view_) UnmapViewOfFile(view_);
    if (mapping_) CloseHandle(mapping_);
    if (mutex_) CloseHandle(mutex_);
}

Room Bridge::exchange(const Pose* local, unsigned rendered) {
    const auto now = GetTickCount64();
    if (!view_) {
        if (now < retry_) return {};
        retry_ = now + 500;
        if (!mutex_) mutex_ = OpenMutexW(SYNCHRONIZE | MUTEX_MODIFY_STATE, FALSE, lockName_.c_str());
        if (!mutex_) return {};
        const auto mapping = OpenFileMappingW(FILE_MAP_WRITE, FALSE, name_.c_str());
        if (!mapping) return {};
        view_ = MapViewOfFile(mapping, FILE_MAP_WRITE, 0, 0, sizeof(Page));
        if (!view_) {
            CloseHandle(mapping);
            return {};
        }
        // A view alone doesn't preserve the name when the companion exits.
        mapping_ = mapping;
    }
    const auto lock = WaitForSingleObject(mutex_, 0);
    if (lock == WAIT_OBJECT_0 || lock == WAIT_ABANDONED) {
        auto& page = *static_cast<Page*>(view_);
        page.game = now;
        page.ready = local && local->valid();
        page.local = page.ready ? *local : Pose{};
        page.rendered = rendered;
        room_ = lock == WAIT_OBJECT_0 && page.self < 4 && page.mask < 16 ?
            Room{page.network, page.self, page.mask, page.poses} : Room{};
        ReleaseMutex(mutex_);
    }
    if (room_.received > now + 50 || now > room_.received + 1500) room_ = {};
    return room_;
}

std::uint64_t clock_ms() { return GetTickCount64(); }

bool reunite_pressed() {
    static bool held = false;
    DWORD pid = 0;
    GetWindowThreadProcessId(GetForegroundWindow(), &pid);
    const bool down = pid == GetCurrentProcessId() && (GetAsyncKeyState(VK_F6) & 0x8000);
    const bool pressed = down && !held;
    held = down;
    return pressed;
}
} // namespace coop_online
