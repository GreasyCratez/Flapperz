// test_flapperz.cpp - Unit tests for Flapperz flight physics, pipe scrolling,
// scoring, collisions, medals, high scores, and arcade SFX output.
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 GreasyCratez

#include "../src/FlapperzEngine.h"

#include <cmath>
#include <cstdio>

static int gFails = 0;

#define CHECK(cond, msg) do { \
    if (!(cond)) { \
        std::fprintf(stderr, "FAIL [%s:%d]: %s\n", __FILE__, __LINE__, (msg)); \
        gFails++; \
    } \
} while (0)

static void renderBlocks(flapperz::GameEngine& eng, float seconds, int audioMode = flapperz::kAudioFull,
                         float* peakOut = nullptr, bool* finiteOut = nullptr) {
    constexpr int kBlock = 128;
    constexpr double kSr = 44100.0;
    int totalFrames = static_cast<int>(seconds * kSr);
    float bufL[kBlock], bufR[kBlock];
    float peak = 0.0f;
    bool allFinite = true;

    for (int done = 0; done < totalFrames; done += kBlock) {
        int n = (totalFrames - done < kBlock) ? (totalFrames - done) : kBlock;
        for (int i = 0; i < n; ++i) { bufL[i] = 0.0f; bufR[i] = 0.0f; }
        eng.processBlock(bufL, bufR, n, 0.8f, audioMode);
        for (int i = 0; i < n; ++i) {
            if (!std::isfinite(bufL[i]) || !std::isfinite(bufR[i])) allFinite = false;
            float a = std::fabs(bufL[i]);
            float b = std::fabs(bufR[i]);
            if (a > peak) peak = a;
            if (b > peak) peak = b;
        }
    }
    if (peakOut) *peakOut = peak;
    if (finiteOut) *finiteOut = allFinite;
}

static void testReadyHoverAndGroundCrash() {
    flapperz::GameEngine eng;
    eng.prepare(44100.0);
    eng.startGame(flapperz::kDiffNormal, flapperz::kAudioFull);
    CHECK(eng.isPlaying(), "Game started");
    CHECK(eng.isReady(), "Starts hovering in Ready state");

    // Hovering for 1.5s without flapping should NOT crash
    renderBlocks(eng, 1.5f);
    CHECK(eng.isPlaying(), "Still alive while hovering");
    CHECK(eng.isReady(), "Still in Ready state");
    CHECK(eng.birdY() > 0.45f && eng.birdY() < 0.65f, "Bird hovers near center");

    // Any key/pad launches flight
    eng.triggerFlap(flapperz::kAudioFull, 36);
    CHECK(!eng.isReady(), "First flap exits Ready state");

    // Stop flapping -> bird falls to ground and crashes into Game Over
    renderBlocks(eng, 2.0f);
    CHECK(!eng.isPlaying(), "Bird crashed into ground");
    CHECK(eng.screen() == flapperz::kScreenGameOver, "Transitioned to Game Over");
}

static void testAutopilotScoringAndMedals() {
    flapperz::GameEngine eng;
    eng.prepare(44100.0);
    eng.startGame(flapperz::kDiffNormal, flapperz::kAudioFull);

    // Launch with a high keyboard note (e.g. C5 = 84)
    eng.triggerFlap(flapperz::kAudioFull, 84);

    // Simple autopilot: look ahead at nearest pipe the bird has not passed and flap to track its gap!
    float peak = 0.0f;
    bool finite = true;
    for (int step = 0; step < 300 && eng.isPlaying(); ++step) {
        float targetY = 0.50f;
        float nearest = 1e9f;
        for (int i = 0; i < flapperz::kMaxPipes; ++i) {
            const flapperz::Pipe& p = eng.pipe(i);
            if (p.on && p.x + flapperz::kPipeW > flapperz::kBirdHitL && p.x < nearest) {
                nearest = p.x;
                targetY = flapperz::gapCenterForFrame(p.gap);
            }
        }
        if (eng.birdY() < targetY - 0.04f) {
            eng.triggerFlap(flapperz::kAudioFull, 48 + (step % 16));
        }
        renderBlocks(eng, 0.06f, flapperz::kAudioFull, &peak, &finite);
        CHECK(finite, "Audio finite during autopilot flight");
    }

    CHECK(eng.isPlaying(), "Autopilot survived 18s of pipes");
    CHECK(eng.score() >= 5, "Scored at least 5 pipes");

    // Now let bird drop to trigger Game Over & record Bronze+ medal & High Score
    renderBlocks(eng, 2.5f);
    CHECK(!eng.isPlaying(), "Crashed after stopping flaps");
    CHECK(eng.screen() == flapperz::kScreenGameOver, "Game Over screen");
    CHECK(eng.medal() >= 1, "Earned at least Bronze medal");
    CHECK(eng.highScore(0) == eng.score(), "High score #1 recorded");
    CHECK(eng.newBest(), "New Best flag raised");

    eng.resetHighScores();
    CHECK(eng.highScore(0) == 0, "High scores reset");
}

static void testMenuAudio() {
    flapperz::GameEngine eng;
    eng.prepare(44100.0);
    eng.triggerFlap(flapperz::kAudioFull, 60);
    float peak = 0.0f;
    bool finite = true;
    renderBlocks(eng, 0.15f, flapperz::kAudioFull, &peak, &finite);
    CHECK(finite, "Menu audio finite");
    CHECK(peak > 0.05f && peak <= 1.0f, "Menu key/pad chirp audible and bounded");
}

int main() {
    testReadyHoverAndGroundCrash();
    testAutopilotScoringAndMedals();
    testMenuAudio();
    if (gFails == 0) {
        std::printf("PASS: all Flapperz engine & DSP tests passed.\n");
        return 0;
    }
    std::fprintf(stderr, "FAILED: %d check(s) failed.\n", gFails);
    return 1;
}
