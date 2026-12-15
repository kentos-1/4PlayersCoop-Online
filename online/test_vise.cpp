// Run the actual plugin entry points and tick against a synchronous VISE double.
#include "coop_online.h"
#include <vise_game.hpp>
#include <cstdio>
#define NOMINMAX
#include <windows.h>

VISE_PLUGIN_ENTRY(const vise_host_api_v1*, vise_plugin_info_v1*);
VISE_PLUGIN_SHUTDOWN(const vise_host_api_v1*);

namespace {
namespace n = vise::natives;
using coop_online::Pose;
struct Page {
    uint64_t game, network;
    unsigned ready, self, mask, rendered;
    Pose local, poses[4];
};
static_assert(sizeof(Page) == 112);
vise_tick_fn tick{};
bool driving{}, badWrite{}, guardTest{}, taken{}, smoke{};
unsigned created{}, deleted{};
uint64_t origins[4]{};
float x[4]{}, heading[4]{};
constexpr uint64_t create = 123;
float unpack(uint64_t a) { return std::bit_cast<float>(uint32_t(a)); }

vise_status_t VISE_CALL invoke(void*, uint64_t hash, vise_native_ctx_v1* c) {
    const auto a = c->args;
    auto& out = c->returns[0];
    c->return_count = 2;
    switch (hash) {
    case n::PLAYER::PLAYER_PED_ID: out = 42; break;
    case n::PLAYER::IS_PLAYER_PLAYING:
    case n::CAMERA::IS_SCREEN_FADED_IN:
    case n::CAMERA::IS_GAMEPLAY_CAM_RENDERING:
    case n::ENTITY::DOES_ENTITY_EXIST: out = 1; break;
    case n::PED::IS_PED_IN_ANY_VEHICLE: out = driving; break;
    case n::ENTITY::IS_ENTITY_A_MISSION_ENTITY:
        if (guardTest && a[0] == 2) return VISE_ERR_UNAVAILABLE;
        out = guardTest && (a[0] == 1 || taken);
        break;
    case n::PED::SET_BLOCKING_OF_NON_TEMPORARY_EVENTS:
        if (guardTest && (a[0] != 3 || taken)) badWrite = true;
        break;
    case n::ENTITY::SET_ENTITY_AS_NO_LONGER_NEEDED:
        if (guardTest) badWrite = true;
        break;
    case n::ENTITY::GET_ENTITY_MODEL: out = 456; break;
    case n::ENTITY::GET_ENTITY_COORDS: out = std::bit_cast<uint32_t>(10.f); break;
    case create: {
        if (++created >= 4 || a[0] != 456) return VISE_ERR_INVALID_ARG;
        // Network arrival order is arbitrary. Identify the slot by its staging quadrant.
        const unsigned id = smoke ? (unpack(a[1]) > 10 ? 1u : 0u) |
                                    (unpack(a[1] >> 32) > 0 ? 2u : 0u) : created;
        if (!id || origins[id]) return VISE_ERR_INVALID_ARG;
        origins[id] = a[1];
        out = 1;
        break;
    }
    case n::PED::GET_CLOSEST_PED:
        for (unsigned i = 1; i < 4; ++i) {
            if (origins[i] != a[0]) continue;
            *reinterpret_cast<vise::NativeHandle*>(a[5]) = {i, 1};
            out = 1;
        }
        break;
    case n::ENTITY::SET_ENTITY_COORDS_NO_OFFSET:
    case n::ENTITY::SET_ENTITY_HEADING:
        if (a[0] < 1 || a[0] > 3 || a[1] != 1) badWrite = true;
        else (hash == n::ENTITY::SET_ENTITY_HEADING ? heading : x)[a[0]] = unpack(a[2]);
        break;
    case n::PED::DELETE_PED: {
        auto& h = *reinterpret_cast<vise::NativeHandle*>(a[0]);
        if (h.lo < 1 || h.lo > 3 || h.hi != 1 || (deleted & (1u << h.lo))) badWrite = true;
        else deleted |= 1u << h.lo;
        h = {};
        break;
    }
    }
    return VISE_OK;
}
}

#define CHECK(expr) do { if (!(expr)) { std::fprintf(stderr, "Failed: %s\n", #expr); return 1; } } while (0)
int main(int argc, char** argv) {
    guardTest = argc > 1 && std::string(argv[1]) == "mission";
    smoke = argc > 1 && std::string(argv[1]) == "smoke";
    const bool guest = argc > 1 && !guardTest;
    const auto name = L"Local\\4PlayersCoop.test." + std::to_wstring(GetCurrentProcessId());
    auto lock = CreateMutexW(nullptr, FALSE, (name + L".lock").c_str());
    auto map = CreateFileMappingW(INVALID_HANDLE_VALUE, nullptr, PAGE_READWRITE, 0, sizeof(Page), name.c_str());
    CHECK(lock && map && (smoke || GetLastError() != ERROR_ALREADY_EXISTS));
    auto p = static_cast<Page*>(MapViewOfFile(map, FILE_MAP_WRITE, 0, 0, sizeof(Page)));
    CHECK(p);
    vise_host_api_v1 api{sizeof(api), VISE_ABI_MAJOR, VISE_ABI_MINOR};
    api.register_tick = [](void*, vise_tick_fn fn, void*, vise_handle_t* id) { tick = fn; id->id = 1; return VISE_OK; };
    api.unregister_tick = [](void*, vise_handle_t) { tick = nullptr; return VISE_OK; };
    api.query_capability = [](void*, vise_str_view_t, int32_t* yes) { *yes = 1; return VISE_OK; };
    api.resolve_native_name = [](void*, vise_str_view_t, uint64_t* hash) { *hash = create; return VISE_OK; };
    api.invoke_native = invoke;
    vise_plugin_info_v1 info{sizeof(info)};
    CHECK(vise_plugin_init(&api, &info) == VISE_OK && tick);
    if (smoke) {
        // The Python companion owns the network half of this isolated page.
        const auto deadline = GetTickCount64() + 20000;
        unsigned previous = 0;
        while (GetTickCount64() < deadline && deleted != 14 && !badWrite) {
            tick(nullptr, .016);
            if (previous != deleted) {
                CHECK((previous == 0 && deleted == 8) || (previous == 8 && deleted == 12) ||
                      (previous == 12 && deleted == 14));
                previous = deleted;
            }
            Sleep(16);
        }
        CHECK(created == 3 && deleted == 14 && !badWrite);
        tick(nullptr, .016); // publish the final empty rendered mask
        vise_plugin_shutdown(&api);
        UnmapViewOfFile(p);
        CloseHandle(map);
        CloseHandle(lock);
        return 0;
    }
    p->network = GetTickCount64();
    p->self = guest ? 1 : 0;
    p->mask = 15;
    for (unsigned i = 1; i <= 3; ++i) p->poses[i] = {10.f+i, 0, 0, .5f*i};
    if (guest) p->poses[0] = p->poses[1];
    p->poses[p->self] = {99, 0, 0, 0}; // Never create a copy of ourselves.
    auto step = [] { tick(nullptr, .016); };
    step();
    CHECK(p->ready && p->local.x == 10 && created == 3 && !p->rendered);
    step(); step();
    if (guardTest) {
        CHECK(p->rendered == 8 && !x[1] && !x[2] && x[3] == 13 && !badWrite);
        taken = true;
        p->mask = 1;
        step(); step();
        CHECK(!p->rendered && !badWrite && !deleted && created == 3);
        vise_plugin_shutdown(&api);
        UnmapViewOfFile(p);
        CloseHandle(map);
        CloseHandle(lock);
        return 0;
    }
    CHECK(p->rendered == (guest ? 13 : 14) && !deleted);
    for (unsigned i = 1; i <= 3; ++i) CHECK(x[i] == 10.f+i && heading[i] == .5f*i);
    p->poses[3].x = 145;
    step();
    CHECK(!deleted);
    p->poses[3].x = 161;
    step(); step();
    CHECK(deleted == 8 && p->rendered == (guest ? 5 : 6));
    p->mask = 3;
    step(); step();
    CHECK(deleted == 12 && p->rendered == (guest ? 1 : 2));
    if (guest) p->network = GetTickCount64() - 1600;
    else driving = true;
    step(); step();
    CHECK(p->ready == static_cast<unsigned>(guest) && !p->rendered && deleted == 14 && !badWrite);
    vise_plugin_shutdown(&api);
    CHECK(!tick);
    UnmapViewOfFile(p);
    CloseHandle(map);
    CloseHandle(lock);
}
