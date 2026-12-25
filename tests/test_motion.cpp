// test_motion.cpp - plays whole games through the plugin's host interface and looks only at what the MPC would see: the
// host's own copy of the parameters, filled by audioMasterAutomate. Checks that the picture moves about 60 times a second,
// in small steps, that no pipe ever blinks out while it changes lanes, and that the report budget is kept.
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 GreasyCratez

#include "../src/Flapperz.cpp"

#include <algorithm>
#include <cstdio>
#include <vector>

using F = Flapperz;

static float seen[F::kNumParams];
static int inBlock = 0, total = 0;
static bool birdMoved = false, pipeMoved = false;

static VstIntPtr host(AEffect* e, VstInt32 op, VstInt32 i, VstIntPtr, void*, float v) {
    if (op == audioMasterVersion) return 2400;
    if (op == audioMasterAutomate) {
        ++inBlock; ++total;
        seen[i] = v;
        if (i == F::kBirdY) birdMoved = true;
        if (i >= F::kLaneX0 && i <= F::kLaneXLast) pipeMoved = true;
        if (e) e->setParameter(e, i, v);        // the MPC writes every report straight back
    }
    return 0;
}

static int whole(int i, int top) { return static_cast<int>(std::lround(seen[i] * static_cast<float>(top))); }

// The pipes on the host's screen: left edges in pixels, from left to right.
static std::vector<std::pair<float, int>> pipes() {
    std::vector<std::pair<float, int>> out;
    for (int c = 0; c < F::kLanes; ++c)
        if (int g = whole(F::kCol0 + c, 5)) out.push_back({-60.0f + 120.0f * (static_cast<float>(c) + seen[F::kLaneX0 + c]), g});
    return out;
}

static int fails = 0;
static void check(bool ok, const char* what, double v) {
    std::printf("  [%s] %s (%.2f)\n", ok ? "PASS" : "FAIL", what, v);
    if (!ok) ++fails;
}

static void play(int block, int difficulty, double seconds) {
    std::printf("block %d, difficulty %d\n", block, difficulty);
    AEffect* e = VSTPluginMain(host);
    e->dispatcher(e, effOpen, 0, 0, nullptr, 0.0f);
    e->dispatcher(e, effSetSampleRate, 0, 0, nullptr, 44100.0f);
    e->dispatcher(e, effSetBlockSize, 0, block, nullptr, 0.0f);
    e->dispatcher(e, effMainsChanged, 0, 1, nullptr, 0.0f);
    for (int i = 0; i < F::kNumParams; ++i) seen[i] = e->getParameter(e, i);
    std::vector<float> l(static_cast<size_t>(block)), r(l);
    float* out[2] = {l.data(), r.data()};
    auto run = [&] { inBlock = 0; e->processReplacing(e, nullptr, out, block); };
    auto put = [&](int i, float v) { seen[i] = v; e->setParameter(e, i, v); };
    float tap = 0.0f;
    auto flap = [&] { tap = 1.0f - tap; put(F::kFlapTap, tap); };

    total = 0;
    for (int n = 0; n < 3 * 44100; n += block) run();
    check(total == 0, "quiet after loading", total);
    put(F::kDifficulty, static_cast<float>(difficulty) * 0.5f);
    put(F::kScreen, 0.25f);
    for (int n = 0; n < 22050; n += block) run();
    flap();
    total = 0;

    int birdFrames = 0, pipeFrames = 0, worst = 0, blinks = 0, doubles = 0, badGap = 0, sinceFlap = 99;
    float jump = 0.0f;
    double t = 0.0, flying = 0.0, withPipes = 0.0;
    std::vector<std::pair<float, int>> before = pipes();
    while (t < seconds && whole(F::kScreen, 4) == 1) {
        // Autopilot, from the host's picture alone: what the player sees must be enough to play.
        float want = 0.5f, nearest = 1e9f;
        for (auto& p : pipes()) if (p.first + 60.0f > flapperz::kBirdHitL && p.first < nearest) { nearest = p.first; want = flapperz::gapCenterForFrame(p.second); }
        if (seen[F::kBirdY] < want - 0.04f && sinceFlap * block > 2600) { flap(); sinceFlap = 0; }
        ++sinceFlap;
        birdMoved = pipeMoved = false;
        run();
        const double dt = block / 44100.0;
        t += dt; flying += dt;
        birdFrames += birdMoved; pipeFrames += pipeMoved;
        worst = std::max(worst, inBlock);

        auto now = pipes();
        if (!now.empty()) withPipes += dt;
        for (size_t i = 1; i < now.size(); ++i) if (now[i].first - now[i - 1].first < 300.0f) { if (++doubles < 6) std::printf("    t %.4f: %.1f and %.1f, %d reports\n", t, now[i-1].first, now[i].first, inBlock); }
        for (auto& b : before) {                // every pipe seen before is still there, close to where it was
            if (b.first < -40.0f) continue;     // on its way out
            float best = 1e9f; int g = 0;
            for (auto& p : now) if (std::fabs(p.first - b.first) < best) { best = std::fabs(p.first - b.first); g = p.second; }
            if (best > 100.0f) { ++blinks; continue; }
            if (g != b.second) ++badGap;
            jump = std::max(jump, best);
        }
        before = now;
    }
    check(t >= seconds, "the autopilot plays to the end (s)", t);
    const double most = std::min(60.0, 44100.0 / block);
    // (at the top of a flap the bird stands still for a moment and needs no redraw)
    check(birdFrames / flying > most * 0.88, "bird pictures a second", birdFrames / flying);
    check(pipeFrames / withPipes > most * 0.93, "pipe pictures a second", pipeFrames / withPipes);
    check(jump < 540.0f / static_cast<float>(most) + 1.0f, "largest pipe step (px)", jump);
    check(blinks == 0, "pipes that blinked out", blinks);
    check(doubles == 0, "pipes seen twice after a block", doubles);
    check(badGap == 0, "pipes that changed height", badGap);
    check(worst <= F::kPerBlock, "most reports in a block", worst);
    check(total / flying < 600.0, "reports a second", total / flying);
    e->dispatcher(e, effClose, 0, 0, nullptr, 0.0f);
}

int main() {
    play(128, 1, 40.0);
    play(32, 2, 25.0);
    play(512, 0, 40.0);
    play(1024, 1, 20.0);
    std::printf(fails ? "FAILED: %d motion check(s)\n" : "PASS: motion\n", fails);
    return fails ? 1 : 0;
}
