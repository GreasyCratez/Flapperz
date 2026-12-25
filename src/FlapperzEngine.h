// FlapperzEngine.h - Real-time arcade flap physics engine & retro SFX synth
// for Akai MPC standalone hardware.
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 GreasyCratez
//
// Design:
//   - Zero heap allocations, locks, or I/O in process() / processBlock().
//   - ANY MIDI Note On (any pad, any key, any octave) OR touchscreen tap triggers flap().
//   - Bird vertical position birdY in [0.0 (ground) .. 1.0 (ceiling)], rendered smoothly
//     via a vertical TrackAndThumb Slider with bird.png.
//   - Pipes have a continuous position in screen pixels, so they can glide instead of stepping. The bird stands still
//     at the left; collisions use the same pixels the skin draws (pipe_1..5.png and bird.png).

#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>

namespace flapperz {

constexpr float kColPx      = 60.0f;    // the speed and spacing tables count in columns of this many pixels
constexpr float kFieldW     = 1280.0f;  // playfield: x 0..1280, y 96..566
constexpr float kFieldH     = 470.0f;
constexpr float kPipeW      = 60.0f;
constexpr float kBirdH      = 54.0f;    // bird.png
constexpr float kBirdHitL   = 304.0f;   // the part of the bird (272..348) that can hit a pipe: fair, not strict
constexpr float kBirdHitR   = 320.0f;
constexpr int   kMaxPipes   = 6;        // at most 5 are on screen (Turbo: one every 360 px)

constexpr int kNumHighScores = 5;
constexpr int kMaxSfxVoices  = 10;

enum ScreenMode : int {
    kScreenMenu     = 0,
    kScreenPlay     = 1,
    kScreenScores   = 2,
    kScreenOptions  = 3,
    kScreenGameOver = 4
};

enum Difficulty : int {
    kDiffEasy   = 0,
    kDiffNormal = 1,
    kDiffTurbo  = 2
};

enum AudioMode : int {
    kAudioFull    = 0,
    kAudioSfxOnly = 1,
    kAudioMute    = 2
};

// Where the middle of each gap is drawn, as a fraction of the field's height from the ground.
// Matches pipe_1..5.png: 1 = high gap (near top), 5 = low gap (near ground).
inline float gapDrawnAt(int frame) {
    static constexpr float kCenters[6] = {0.5f, 0.74f, 0.62f, 0.50f, 0.38f, 0.26f};
    return (frame < 1 || frame > 5) ? 0.5f : kCenters[frame];
}

// The birdY that puts the middle of the bird in the middle of that gap (the bird's travel is the field minus its height).
inline float gapCenterForFrame(int frame) {
    return (gapDrawnAt(frame) * kFieldH - kBirdH * 0.5f) / (kFieldH - kBirdH);
}

struct Pipe {
    bool  on = false;
    float x = 0.0f;       // left edge in screen pixels
    int   gap = 3;        // 1..5
    bool  scored = false;
};

// Lightweight polyphonic retro arcade SFX synth
class FlapSynth {
public:
    enum Wave : int { kSine = 0, kTri, kSquare, kNoise };

    struct Voice {
        bool active = false;
        Wave wave = kSine;
        float phase = 0.0f;
        float freq = 440.0f;
        float endFreq = 440.0f;
        float age = 0.0f;
        float duration = 0.1f;
        float delay = 0.0f;
        float gain = 0.25f;
        float pan = 0.0f;
    };

    void prepare(double sr) {
        sr_ = sr > 1000.0 ? static_cast<float>(sr) : 44100.0f;
        invSr_ = 1.0f / sr_;
        reset();
    }

    void reset() {
        for (int i = 0; i < kMaxSfxVoices; ++i) voices_[i].active = false;
        rng_ = 0xF1A99E25u;
    }

    void spawn(Wave w, float f0, float f1, float dur, float gain, float delay = 0.0f, float pan = 0.0f) {
        int slot = -1;
        float oldest = -1.0f;
        for (int i = 0; i < kMaxSfxVoices; ++i) {
            if (!voices_[i].active) { slot = i; break; }
            if (voices_[i].age > oldest) { oldest = voices_[i].age; slot = i; }
        }
        if (slot < 0) return;
        Voice& v = voices_[slot];
        v.active = true;
        v.wave = w;
        v.phase = 0.0f;
        v.freq = f0;
        v.endFreq = f1;
        v.age = 0.0f;
        v.duration = dur > 0.005f ? dur : 0.005f;
        v.delay = delay > 0.0f ? delay : 0.0f;
        v.gain = gain;
        v.pan = pan;
    }

    // Crisp upward wing-flap whoosh
    void playFlap() {
        spawn(kTri,   260.0f, 620.0f, 0.085f, 0.28f, 0.0f, -0.1f);
        spawn(kNoise, 800.0f, 400.0f, 0.040f, 0.14f, 0.0f,  0.1f);
    }

    // Classic two-tone score coin ding (B5 -> E6)
    void playScore() {
        spawn(kSquare, 987.77f,  987.77f,  0.075f, 0.20f, 0.00f, -0.15f);
        spawn(kSquare, 1318.51f, 1318.51f, 0.180f, 0.22f, 0.07f,  0.15f);
    }

    // Level-up sparkle every 10 pipes
    void playLevelUp() {
        spawn(kTri, 659.25f, 659.25f, 0.08f, 0.20f, 0.00f, -0.2f);
        spawn(kTri, 783.99f, 783.99f, 0.08f, 0.20f, 0.08f,  0.2f);
        spawn(kTri, 1046.5f, 1046.5f, 0.18f, 0.24f, 0.16f,  0.0f);
    }

    // Pipe / ground crash SMACK + comic fall
    void playCrash(bool newBest) {
        spawn(kNoise,  600.0f, 120.0f, 0.09f, 0.42f, 0.00f, 0.0f);
        spawn(kSine,   220.0f,  58.0f, 0.16f, 0.45f, 0.00f, 0.0f);
        if (newBest) {
            spawn(kSquare, 523.25f, 523.25f, 0.09f, 0.20f, 0.18f, -0.2f);
            spawn(kSquare, 659.25f, 659.25f, 0.09f, 0.20f, 0.27f,  0.2f);
            spawn(kSquare, 783.99f, 783.99f, 0.09f, 0.20f, 0.36f, -0.2f);
            spawn(kTri,    1046.5f, 1046.5f, 0.26f, 0.24f, 0.45f,  0.0f);
        } else {
            spawn(kTri, 420.0f, 140.0f, 0.28f, 0.24f, 0.10f, 0.0f);
        }
    }

    // Playful pitched chirp when pressing keys/pads on Menu/Options
    void playChirp(int midiNote) {
        float freq = 261.63f * std::pow(1.059463f, static_cast<float>((midiNote % 24)));
        spawn(kTri, freq, freq * 1.35f, 0.10f, 0.28f, 0.0f, 0.0f);
    }

    void render(float* outL, float* outR, int numFrames, float masterGain) {
        if (masterGain <= 0.0001f) return;
        for (int n = 0; n < numFrames; ++n) {
            float sumL = 0.0f, sumR = 0.0f;
            for (int i = 0; i < kMaxSfxVoices; ++i) {
                Voice& v = voices_[i];
                if (!v.active) continue;
                if (v.delay > 0.0f) { v.delay -= invSr_; continue; }
                float t = v.age / v.duration;
                if (t >= 1.0f) { v.active = false; continue; }
                float f = v.freq + (v.endFreq - v.freq) * t;
                v.phase += f * invSr_;
                if (v.phase >= 1.0f) v.phase -= 1.0f;

                float s = 0.0f;
                switch (v.wave) {
                    case kSine:   s = std::sin(v.phase * 6.2831853f); break;
                    case kTri:    s = 4.0f * std::fabs(v.phase - 0.5f) - 1.0f; break;
                    case kSquare: s = (v.phase < 0.5f ? 0.7f : -0.7f); break;
                    case kNoise:
                        rng_ ^= rng_ << 13; rng_ ^= rng_ >> 17; rng_ ^= rng_ << 5;
                        s = (static_cast<float>(rng_ & 0xFFFFu) / 32768.0f) - 1.0f;
                        break;
                }
                float env = (t < 0.04f) ? (t / 0.04f) : ((1.0f - t) * (1.0f - t));
                float out = s * env * v.gain;
                sumL += out * 0.707f * (1.0f - v.pan * 0.5f);
                sumR += out * 0.707f * (1.0f + v.pan * 0.5f);
                v.age += invSr_;
            }
            outL[n] += std::tanh(sumL * masterGain);
            outR[n] += std::tanh(sumR * masterGain);
        }
    }

private:
    Voice voices_[kMaxSfxVoices];
    float sr_ = 44100.0f;
    float invSr_ = 1.0f / 44100.0f;
    uint32_t rng_ = 0xF1A99E25u;
};

class GameEngine {
public:
    GameEngine() { resetAll(); }

    void prepare(double sr) {
        sr_ = sr > 1000.0 ? sr : 44100.0;
        synth_.prepare(sr_);
    }

    void resetAll() {
        screen_ = kScreenMenu;
        playing_ = false;
        ready_ = true;
        birdY_ = 0.55f;
        birdVel_ = 0.0f;
        hoverPhase_ = 0.0f;
        score_ = 0;
        level_ = 1;
        newBest_ = false;
        medal_ = 0;
        sincePipe_ = 0.0f;
        lastGapFrame_ = 3;
        clearPipes();
        synth_.reset();
    }

    void clearPipes() {
        for (Pipe& p : pipes_) p.on = false;
    }

    void setHighScores(const int scores[kNumHighScores]) {
        for (int i = 0; i < kNumHighScores; ++i) {
            highScores_[i] = std::max(0, std::min(999, scores[i]));
        }
        sortHighScores();
    }

    void resetHighScores() {
        for (int i = 0; i < kNumHighScores; ++i) highScores_[i] = 0;
    }

    void startGame(int difficulty, int audioMode) {
        difficulty_ = std::max(0, std::min(2, difficulty));
        playing_ = true;
        ready_ = true; // hover gently until first flap!
        screen_ = kScreenPlay;
        birdY_ = 0.55f;
        birdVel_ = 0.0f;
        hoverPhase_ = 0.0f;
        score_ = 0;
        level_ = 1;
        newBest_ = false;
        medal_ = 0;
        sincePipe_ = pipeSpacing() - 80.0f; // first pipe enters soon after launch
        lastGapFrame_ = 3;
        clearPipes();
        if (audioMode == kAudioFull) {
            synth_.playFlap();
        }
    }

    void stopGame(int targetScreen) {
        playing_ = false;
        ready_ = false;
        screen_ = targetScreen;
        clearPipes();
    }

    // Flap triggered by ANY pad, ANY keyboard key, OR touchscreen tap!
    void triggerFlap(int audioMode, int midiNote = 60) {
        rng_ ^= static_cast<uint32_t>(midiNote * 2654435761u) + totalSamples_;

        if (!playing_) {
            if (audioMode != kAudioMute) {
                synth_.playChirp(midiNote);
            }
            return;
        }

        if (ready_) {
            ready_ = false;
        }

        // Crisp upward impulse (tuned per difficulty so it feels great on MPC pads & touch!)
        float impulse = (difficulty_ == kDiffEasy) ? 0.56f : (difficulty_ == kDiffTurbo ? 0.68f : 0.62f);
        birdVel_ = impulse;

        if (audioMode != kAudioMute) {
            synth_.playFlap();
        }
    }

    void processBlock(float* outL, float* outR, int numFrames, float masterGain, int audioMode) {
        totalSamples_ += static_cast<uint32_t>(numFrames);
        float dt = static_cast<float>(numFrames) / static_cast<float>(sr_);

        if (playing_) {
            updateFlight(dt, audioMode);
        }

        float gain = (audioMode == kAudioMute) ? 0.0f : masterGain;
        synth_.render(outL, outR, numFrames, gain);
    }

    // Accessors
    int screen() const { return screen_; }
    bool isPlaying() const { return playing_; }
    bool isReady() const { return ready_; }
    float birdY() const { return birdY_; }
    const Pipe& pipe(int i) const { return pipes_[i]; }
    int score() const { return score_; }
    int level() const { return level_; }
    bool newBest() const { return newBest_; }
    int medal() const { return medal_; }
    int highScore(int r) const { return (r >= 0 && r < kNumHighScores) ? highScores_[r] : 0; }

private:
    uint32_t nextRng() {
        rng_ ^= rng_ << 13;
        rng_ ^= rng_ >> 17;
        rng_ ^= rng_ << 5;
        return rng_;
    }

    void sortHighScores() {
        std::sort(highScores_, highScores_ + kNumHighScores, [](int a, int b) { return a > b; });
    }

    void crash(int audioMode) {
        playing_ = false;
        ready_ = false;
        screen_ = kScreenGameOver;

        // Compute medal: 5+ Bronze, 15+ Silver, 30+ Gold, 50+ Platinum
        if (score_ >= 50)      medal_ = 4;
        else if (score_ >= 30) medal_ = 3;
        else if (score_ >= 15) medal_ = 2;
        else if (score_ >= 5)  medal_ = 1;
        else                   medal_ = 0;

        // Record high score
        newBest_ = false;
        if (score_ > 0) {
            int prevTop = highScores_[0];
            if (score_ > highScores_[kNumHighScores - 1]) {
                highScores_[kNumHighScores - 1] = score_;
                sortHighScores();
                newBest_ = (score_ > prevTop);
            }
        }

        if (audioMode == kAudioFull) {
            synth_.playCrash(newBest_);
        } else if (audioMode == kAudioSfxOnly) {
            synth_.playCrash(false);
        }
    }

    void updateFlight(float dt, int audioMode) {
        if (ready_) {
            // Gentle bobbing while waiting for first pad/key/screen tap
            hoverPhase_ += dt * 4.5f;
            if (hoverPhase_ > 6.2831853f) hoverPhase_ -= 6.2831853f;
            birdY_ = 0.55f + 0.045f * std::sin(hoverPhase_);
            return;
        }

        // Gravity & vertical velocity
        float gravity = (difficulty_ == kDiffEasy) ? 1.42f : (difficulty_ == kDiffTurbo ? 2.05f : 1.72f);
        birdVel_ -= gravity * dt;
        if (birdVel_ < -1.25f) birdVel_ = -1.25f;
        birdY_ += birdVel_ * dt;

        // Ceiling clamp (don't insta-kill at ceiling, just bonk gently!)
        if (birdY_ > 0.96f) {
            birdY_ = 0.96f;
            if (birdVel_ > 0.0f) birdVel_ = 0.0f;
        }
        // Ground crash!
        if (birdY_ <= 0.02f) {
            birdY_ = 0.02f;
            crash(audioMode);
            return;
        }

        // Scroll pipes left (speed increases gradually with score/level!)
        level_ = std::min(9, 1 + score_ / 5);
        float baseColsPerSec = (difficulty_ == kDiffEasy) ? 3.2f : (difficulty_ == kDiffTurbo ? 4.8f : 4.0f);
        float speedRamp = 1.0f + std::min(0.65f, static_cast<float>(score_) * 0.015f);
        float colsPerSec = baseColsPerSec * speedRamp;

        const float move = dt * colsPerSec * kColPx;
        // Generous, fair arcade hitbox half-height (matches the visual gap opening!)
        const float halfGap = (difficulty_ == kDiffEasy) ? 0.165f : (difficulty_ == kDiffTurbo ? 0.140f : 0.148f);

        for (Pipe& p : pipes_) {
            if (!p.on) continue;
            p.x -= move;
            if (p.x <= -kPipeW) { p.on = false; continue; }

            // The bird is inside this pipe's gap (2 px of soft edge on each side)
            if (p.x + 2.0f < kBirdHitR && p.x + kPipeW - 2.0f > kBirdHitL) {
                if (std::fabs(birdY_ - gapCenterForFrame(p.gap)) > halfGap) {
                    crash(audioMode);
                    return;
                }
            }
            // Score +1 when a pipe has passed safely behind the bird!
            if (!p.scored && p.x + kPipeW - 2.0f <= kBirdHitL) {
                p.scored = true;
                score_ = std::min(999, score_ + 1);
                if (audioMode != kAudioMute) {
                    if (score_ % 10 == 0 && audioMode == kAudioFull) synth_.playLevelUp();
                    else synth_.playScore();
                }
            }
        }

        sincePipe_ += move;
        const float spacing = pipeSpacing();
        if (sincePipe_ >= spacing) {
            sincePipe_ -= spacing;
            for (Pipe& p : pipes_) {
                if (p.on) continue;
                p.on = true;
                p.scored = false;
                p.x = kFieldW - sincePipe_;     // just outside the right edge
                p.gap = nextGap();
                break;
            }
        }
    }

    // Pipe spacing: Easy 8 columns, Normal 7, Turbo 6
    float pipeSpacing() const {
        return kColPx * ((difficulty_ == kDiffEasy) ? 8.0f : (difficulty_ == kDiffTurbo ? 6.0f : 7.0f));
    }

    // Next gap height (1..5), avoiding impossible jumps > 2 steps away
    int nextGap() {
        const int delta = static_cast<int>(nextRng() % 5u) - 2; // -2..+2
        int g = std::max(1, std::min(5, lastGapFrame_ + delta));
        if (g == lastGapFrame_) g = (g >= 3) ? (g - 1) : (g + 1);
        lastGapFrame_ = g;
        return g;
    }

    double sr_ = 44100.0;
    uint32_t totalSamples_ = 0;
    uint32_t rng_ = 0xB12DF1A9u;

    int screen_ = kScreenMenu;
    bool playing_ = false;
    bool ready_ = true;
    int difficulty_ = kDiffNormal;

    float birdY_ = 0.55f;
    float birdVel_ = 0.0f;
    float hoverPhase_ = 0.0f;
    float sincePipe_ = 0.0f;    // pixels scrolled since the last pipe came in
    int lastGapFrame_ = 3;

    int score_ = 0;
    int level_ = 1;
    bool newBest_ = false;
    int medal_ = 0;

    Pipe pipes_[kMaxPipes];
    int highScores_[kNumHighScores] = {0, 0, 0, 0, 0};

    FlapSynth synth_;
};

} // namespace flapperz
