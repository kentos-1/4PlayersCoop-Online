// Separate online entry point for Vodka: no LARP input routing or shared camera.
#include "coop_online.h"
#include <vise_game.hpp>
#include <cstdio>
#include <mutex>
#include <string_view>
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>

namespace {
using namespace coop_online;
using namespace vise::game;
namespace n = vise::natives;
using Handle = vise::NativeHandle;
using vise::Vec3;

vise::Host host{nullptr};
vise_handle_t tickId{}, hudId{};
#ifdef COOP_TEST_HOST
Bridge bridge(L"Local\\4PlayersCoop.test." + std::to_wstring(GetCurrentProcessId()));
#else
Bridge bridge;
#endif
unsigned rendered{};
std::uint64_t spawnHash{};
struct Tag { float x{}, y{}; bool visible{}; };
struct Overlay {
    bool active{}, meet{};
    unsigned slot{};
    Tag tags[4]{};
} overlay;
std::mutex overlayLock;

void VISE_CALL draw(void*, const vise_draw_api_v1* api) {
    if (!api || api->size < sizeof(*api) || !api->draw_text) return;
    Overlay frame;
    {
        std::lock_guard guard(overlayLock);
        frame = overlay;
    }
    if (!frame.active) return;
    char text[64];
    std::snprintf(text, sizeof(text), "4Players  /  P%u%s", frame.slot + 1,
                  frame.meet ? "    F6: meet host" : "");
    api->draw_text(api->ctx, 30, 44, vise::view(text), 1.f, .4f, 1, .84f, 1, VISE_TEXT_ALIGN_LEFT);
    for (unsigned i = 0; i < 4; ++i) {
        const auto& tag = frame.tags[i];
        if (!tag.visible) continue;
        std::snprintf(text, sizeof(text), "P%u", i + 1);
        const auto x = tag.x * api->viewport_width, y = tag.y * api->viewport_height;
        if (api->draw_rect) api->draw_rect(api->ctx, x-19, y-3, 38, 24, .04f, .08f, .12f, .85f, 6);
        api->draw_text(api->ctx, x, y, vise::view(text), 1.f, .4f, 1, .84f, 1, VISE_TEXT_ALIGN_CENTER);
    }
}

// VISE's create call reports acceptance, not a handle. Only accept a new ped
// at a previously empty point, of our own player's model. Never claim ownership.
struct Replica {
    Handle actor{};
    std::uint64_t model{}, requested{}, retry{};
    Vec3 origin{};
    Track track{};
    bool uncertain{};
};
std::array<Replica, 4> replicas;

bool closest(NativeInvoker inv, Vec3 point, Handle& out) {
    alignas(16) Handle candidate{};
    const auto found = inv.try_call<bool>(n::PED::GET_CLOSEST_PED, point, 1.65f,
                                          true, true, &candidate, false, false, false, false);
    if (!found || (*found && !candidate.valid())) return false;
    out = *found ? candidate : Handle{};
    return true;
}

bool safe(NativeInvoker inv, Handle h, std::uint64_t model, Handle local, Handle partner) {
    const Ped ped(inv, h);
    return h.valid() && h != local && h != partner && model && ped.model_hash() == model &&
        !inv.try_call<bool>(n::PED::IS_PED_A_PLAYER, h).value_or(true) &&
        !inv.try_call<bool>(n::ENTITY::IS_ENTITY_A_MISSION_ENTITY, h).value_or(true);
}

void retire(NativeInvoker inv, Replica& r) {
    const Ped ped(inv, r.actor);
    ped.set_entity_collision(true);
    ped.set_frozen(false);
    ped.set_invincible(false);
    inv.invoke_void(n::PED::SET_BLOCKING_OF_NON_TEMPORARY_EVENTS, r.actor, false);
    // safe() excluded mission entities before any writes in this tick.
    alignas(16) Handle copy = r.actor;
    ped.delete_ped(copy);
    if (copy.valid()) inv.invoke_void(n::ENTITY::SET_ENTITY_AS_NO_LONGER_NEEDED, &copy);
    r = {};
}

void update(NativeInvoker inv, const Ped& player, const Pose& local, const Room& room, Overlay& frame) {
    const auto now = GetTickCount64();
    const auto partner = Protagonist(inv).get_partner_ped();
    if (!spawnHash) host.resolve_native_name("VISE::_CREATE_PED", &spawnHash);
    for (unsigned i = 0; i < 4; ++i) {
        auto& r = replicas[i];
        const auto& p = room.poses[i];
        const bool nearby = room.remote(i) && p.distance2(local) <= (r.actor.valid() ? 22500 : 14400);
        if (nearby) {
            auto& tag = frame.tags[i];
            tag.visible = inv.call<bool>(n::GRAPHICS::GET_SCREEN_COORD_FROM_WORLD_COORD,
                Vec3{p.x, p.y, p.z + 1.28f}, &tag.x, &tag.y) && std::isfinite(tag.x) && std::isfinite(tag.y);
        }
        if (r.requested) {
            Handle h{};
            if (closest(inv, r.origin, h) && Ped(inv, h).exists() && safe(inv, h, r.model, player.handle(), partner)) {
                bool taken = false;
                for (const auto& other : replicas) taken |= other.actor == h;
                if (!taken) {
                    r.actor = h;
                    r.requested = 0;
                    const Ped ped(inv, h);
                    inv.invoke_void(n::PED::SET_BLOCKING_OF_NON_TEMPORARY_EVENTS, h, true);
                    ped.set_invincible(true);
                    ped.set_entity_collision(false);
                    ped.set_frozen(true);
                    ped.set_visible(true);
                    ped.reset_alpha();
                }
            }
            if (r.requested && now - r.requested > 15000) {
                r.requested = 0;
                r.uncertain = true;
                host.log(VISE_LOG_WARN, "4Players: unconfirmed ped, tag only until restart");
            }
        }
        if (r.actor.valid()) {
            const auto exists = inv.try_call<bool>(n::ENTITY::DOES_ENTITY_EXIST, r.actor);
            if (exists && !*exists) {
                r = {};
                r.retry = now + 2000;
            } else if (!exists || !safe(inv, r.actor, r.model, player.handle(), partner)) {
                // A script may have taken over the actor. Never release or replace it.
                r = {};
                r.uncertain = true;
                host.log(VISE_LOG_WARN, "4Players: lost replica identity, tag only until restart");
            } else if (!nearby) {
                retire(inv, r);
            } else {
                const auto pos = r.track.update(room, i, now);
                const Ped ped(inv, r.actor);
                if (ped.set_coords({pos.x, pos.y, pos.z}) && ped.set_heading_rad(pos.heading))
                    rendered |= 1u << i;
            }
        } else if (nearby && !r.requested && !r.uncertain && spawnHash && now >= r.retry) {
            r.retry = now + 1000;
            // Separate staging points even when several friends arrive together.
            r.origin = {local.x + (i & 1 ? 3.f : -3.f), local.y + (i & 2 ? 3.f : -3.f), local.z};
            r.model = player.model_hash();
            Handle before{};
            if (r.model && closest(inv, r.origin, before) && !before.valid() &&
                inv.call<int>(spawnHash, r.model, r.origin, p.heading) == 1) r.requested = now;
        }
    }
}

void report_state(std::string_view reason) {
    static std::string_view previous;
    static ULONGLONG next{};
    const auto now = GetTickCount64();
    if (previous == reason || now < next) return;
    previous = reason;
    next = now + 1000;
    host.log(VISE_LOG_INFO, reason);
}

void VISE_CALL tick(void*, double) {
    const NativeInvoker inv(host);
    if (!inv.ready()) return report_state("4Players: waiting for native API");
    const Ped player(inv, inv.call<Handle>(n::PLAYER::PLAYER_PED_ID));
    std::string_view reason;
    if (!player.exists()) reason = "4Players: waiting for player ped";
    else if (!inv.call<bool>(n::PLAYER::IS_PLAYER_PLAYING, Player::local(inv).id()))
        reason = "4Players: player not playing";
    else if (!inv.call<bool>(n::CAMERA::IS_SCREEN_FADED_IN)) reason = "4Players: waiting for fade-in";
    else if (Protagonist(inv).is_swap_active()) reason = "4Players: switching protagonist";
    else if (!inv.call<bool>(n::CAMERA::IS_GAMEPLAY_CAM_RENDERING)) reason = "4Players: waiting for gameplay camera";
    else if (player.is_entity_dead()) reason = "4Players: waiting for respawn";
    const bool playing = reason.empty();
    const auto pos = playing ? player.coords() : Vec3{};
    const Pose local{pos.x, pos.y, pos.z, playing ? player.heading_rad() : 0.f};
    if (playing) {
        if (!local.valid() || !(pos.x || pos.y || pos.z)) reason = "4Players: invalid local pose";
        else {
            const auto vehicle = inv.try_call<bool>(n::PED::IS_PED_IN_ANY_VEHICLE, player.handle(), false, false, false);
            if (!vehicle) reason = "4Players: vehicle check unavailable";
            else if (*vehicle) reason = "4Players: waiting to exit vehicle";
        }
    }
    const bool ready = reason.empty();
    report_state(ready ? "4Players: on foot, pose ready" : reason);
    const auto room = bridge.exchange(ready ? &local : nullptr, rendered);
    rendered = 0;
    const auto meeting = room.meeting_point();
    Overlay frame{ready && room.received != 0, ready && meeting.has_value(), room.self};
    if (reunite_pressed() && frame.meet) {
        player.set_coords({meeting->x, meeting->y, meeting->z});
    }
    if (playing) update(inv, player, local, ready ? room : Room{}, frame);
    std::lock_guard guard(overlayLock);
    overlay = frame;
}
} // namespace

VISE_PLUGIN_ENTRY(const vise_host_api_v1* api, vise_plugin_info_v1* info) {
    const vise::Host h(api);
    if (const auto status = h.check(); status != VISE_OK) return status;
    if (const auto status = vise::fill_info(info, "4PlayersCoop Online", "0.1.0", "4PlayersCoop");
        status != VISE_OK) return status;
    host = h;
    if (const auto status = h.register_tick(tick, nullptr, &tickId); status != VISE_OK) return status;
    if (h.has_overlay_draw()) h.register_hud(draw, nullptr, &hudId);
    h.log(VISE_LOG_INFO, "4Players: waiting for Online companion");
    return VISE_OK;
}

VISE_PLUGIN_SHUTDOWN(const vise_host_api_v1* api) {
    if (host.get() != api) return;
    if (vise_handle_valid(hudId)) host.unregister_hud(hudId);
    if (vise_handle_valid(tickId)) host.unregister_tick(tickId);
}
