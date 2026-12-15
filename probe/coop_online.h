#pragma once

#include <array>
#include <cmath>
#include <cstdint>
#include <optional>
#include <string>

namespace coop_online {

struct Pose {
    float x{}, y{}, z{}, heading{}; // radians, not degrees
    bool valid() const {
        return std::abs(x) <= 16000 && std::abs(y) <= 16000 && std::abs(z) <= 3000 &&
            std::abs(heading) <= 6.284f;
    }
    float distance2(const Pose& b) const {
        return (x-b.x)*(x-b.x) + (y-b.y)*(y-b.y) + (z-b.z)*(z-b.z);
    }
};

struct Room {
    std::uint64_t received{};
    std::uint32_t self{}, mask{};
    std::array<Pose, 4> poses{};
    bool remote(unsigned i) const {
        return received && i < 4 && i != self && (mask & (1u << i)) && poses[i].valid();
    }
    std::optional<Pose> meeting_point() const {
        if (self > 3 || !remote(0)) return std::nullopt;
        auto p = poses[0];
        if (self == 1) p.x += 1.5f;
        if (self == 2) p.x -= 1.5f;
        if (self == 3) p.y += 1.5f;
        p.z += .25f;
        if (!p.valid()) return std::nullopt;
        return p;
    }
};

// Render one packet behind. Never sweep a clone across the world after a teleport.
struct Track {
    Pose from{}, to{};
    std::uint64_t since{};
    Pose sample(std::uint64_t now) const {
        if (now >= since + 50) return to;
        const float t = now > since ? float(now - since) / 50.f : 0;
        return {from.x + t*(to.x-from.x), from.y + t*(to.y-from.y), from.z + t*(to.z-from.z),
                from.heading + t*std::remainder(to.heading-from.heading, 6.2831853f)};
    }
    Pose update(const Room& room, unsigned peer, std::uint64_t now) {
        if (since != room.received) {
            const auto next = room.poses[peer];
            from = !since || to.distance2(next) > 64 || now > since + 500 ? next : sample(room.received);
            to = next;
            since = room.received;
        }
        return sample(now);
    }
};

// Python owns the room. No socket calls, waiting or callbacks on the game thread.
class Bridge {
public:
    explicit Bridge(const std::wstring& name = L"Local\\4PlayersCoop.v1")
        : name_(name), lockName_(name + L".lock") {}
    Bridge(const Bridge&) = delete;
    Bridge& operator=(const Bridge&) = delete;
    ~Bridge();
    Room exchange(const Pose* local, unsigned rendered);
private:
    const std::wstring name_, lockName_;
    void* mutex_{};
    void* mapping_{};
    void* view_{};
    std::uint64_t retry_{};
    Room room_{};
};

bool reunite_pressed();
std::uint64_t clock_ms();

} // namespace coop_online
