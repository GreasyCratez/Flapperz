// Flapperz.cpp - GreasyCratez Flapperz: Arcade Tap-to-Flap Game Instrument for Akai MPC
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 GreasyCratez
//
// Input & UI flow:
//   ANY MPC Pad / ANY Keyboard Key (MIDI Note On) OR Touchscreen Tap (flap_tap toggle)
//     -> Flapperz Flight Engine ->
//        1. Stereo Arcade SFX Synth (wing flap, score coin ding, level-up, crash smack)
//        2. Audio-thread parameter reports (60 a second, <= 18 per block, quiet 2 s after load)
//           driving the bird, the gliding pipes, and red 7-segment LEDs.
//
// How the picture stays fast: the MPC redraws the whole box of every control whose value changed. One pipe slider
// across the screen would redraw the full playfield for each frame, so the field is cut into 12 lanes of 120 px. A lane
// has a gap number (0 = no pipe here) and a fine position; only lanes with a pipe in them move, so a frame redraws about
// 180 px per pipe plus the bird. A pipe that leaves a lane is shown in the next one first and then hidden in the old
// one, at the same pixel, so the change of lane cannot be seen.

#include "mpc_plugin.h"
#include "gc_preset_report.h"
#include "FlapperzEngine.h"

#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdio>

class Flapperz : public mpc::Plugin {
public:
    enum ParamIndex : int {
        kVolume = 0,       // Param 0: Master Volume (harmless when nudged on load)
        kScreen,           // 0=Menu, 1=Play, 2=Scores, 3=Options, 4=GameOver
        kDifficulty,       // 0=Easy, 1=Normal, 2=Turbo
        kAudioMode,        // 0=Full, 1=SFX Only, 2=Mute
        kResetScores,      // Bool: tap to clear Top 5 leaderboard
        kFlapTap,          // Bool: full-screen invisible tap button (every flip flaps!)
        kBirdY,            // Float 0..1: Bird vertical height (drives TrackAndThumb slider)
        kReady,            // Bool: 1 while hovering in "TAP / HIT ANY PAD!" state

        kCol0,             // 8..19: the pipe in each of the 12 lanes (0=sky, 1..5=pipe gap heights)
        kColLast = kCol0 + 19, // 20..27: columns of 0.1.0, no longer used (the parameter order is permanent)

        kScoreD2,          // 28: Score 100s LED (0..9, 10=blank)
        kScoreD1,          // 29: Score 10s LED
        kScoreD0,          // 30: Score 1s LED
        kBestD2,           // 31: Best 100s LED
        kBestD1,           // 32: Best 10s LED
        kBestD0,           // 33: Best 1s LED
        kLevel,            // 34: Speed Level 1..9
        kNewBest,          // 35: Bool: New High Score badge
        kMedal,            // 36: Int 0..4 (None, Bronze, Silver, Gold, Platinum)

        kHi1,              // 37..41: Top 5 High Scores (saved in state)
        kHi2,
        kHi3,
        kHi4,
        kHi5,

        kHi1D2,            // 42..56: 3 LED digits x 5 high-score rows
        kHi1D1,
        kHi1D0,
        kHi2D2,
        kHi2D1,
        kHi2D0,
        kHi3D2,
        kHi3D1,
        kHi3D0,
        kHi4D2,
        kHi4D1,
        kHi4D0,
        kHi5D2,
        kHi5D1,
        kHi5D0,

        kLaneX0,           // 57..68: where the pipe is inside its lane (0 = left end, 1 = right end)
        kLaneXLast = kLaneX0 + 11,

        kNumParams
    };

    static constexpr int   kLanes   = 12;
    static constexpr float kLanePx  = 120.0f;   // a pipe's travel inside a lane; lane 0 starts at x = -60
    static constexpr double kUiRate = 60.0;     // screen updates a second
    static constexpr int   kPerBlock = 18;      // most reports in one audio block (Turbo: five pipes can change lanes at once)

    static mpc::PluginInfo makeInfo() {
        mpc::PluginInfo info;
        info.name         = "Flapperz";
        info.vendor       = "GreasyCratez";
        info.uniqueId     = MPC_FOURCC('F','l','p','r');
        info.version      = 2000; // 0.2.0
        info.isInstrument = true;
        info.numInputs    = 0;
        info.numOutputs   = 2;
        info.wantsMidi    = true;
        info.sendsMidi    = false;
        info.tailSamples  = 22050;
        return info;
    }

    Flapperz() : mpc::Plugin(makeInfo()) {
        addParam(mpc::floatParam("volume", "Volume", 0.0f, 100.0f, 80.0f, "%", 0));
        addParam(mpc::choiceParam("screen", "Screen", {"Menu", "Play", "Scores", "Options", "GameOver"}, 0));
        addParam(mpc::choiceParam("difficulty", "Difficulty", {"Easy", "Normal", "Turbo"}, 1));
        addParam(mpc::choiceParam("sfx_mode", "Audio Mode", {"Full", "SFX Only", "Mute"}, 0));
        addParam(mpc::boolParam("reset_scores", "Reset Scores", false));
        addParam(mpc::boolParam("flap_tap", "Flap Tap", false));
        addParam(mpc::floatParam("bird_y", "Bird Y", 0.0f, 1.0f, 0.55f, "", 3));
        addParam(mpc::boolParam("ready_flag", "Ready", true));

        for (int c = 0; c < 20; ++c) {
            char id[16], name[16];
            std::snprintf(id, sizeof(id), "col_%d", c);
            std::snprintf(name, sizeof(name), "Col %d", c + 1);
            addParam(mpc::intParam(id, name, 0, 5, 0));
        }

        addParam(mpc::intParam("score_d2", "Score 100s", 0, 10, 10));
        addParam(mpc::intParam("score_d1", "Score 10s",  0, 10, 10));
        addParam(mpc::intParam("score_d0", "Score 1s",   0, 10, 0));
        addParam(mpc::intParam("best_d2",  "Best 100s",  0, 10, 10));
        addParam(mpc::intParam("best_d1",  "Best 10s",   0, 10, 10));
        addParam(mpc::intParam("best_d0",  "Best 1s",    0, 10, 0));
        addParam(mpc::intParam("level",    "Level",      1, 9,  1));
        addParam(mpc::boolParam("new_best", "New Best",  false));
        addParam(mpc::intParam("medal",    "Medal",      0, 4,  0));

        for (int r = 0; r < flapperz::kNumHighScores; ++r) {
            char id[16], name[16];
            std::snprintf(id, sizeof(id), "hi_%d", r + 1);
            std::snprintf(name, sizeof(name), "Rank %d", r + 1);
            addParam(mpc::intParam(id, name, 0, 999, 0));
        }
        for (int r = 0; r < flapperz::kNumHighScores; ++r) {
            char id2[16], id1[16], id0[16];
            char n2[16],  n1[16],  n0[16];
            std::snprintf(id2, sizeof(id2), "hi%d_d2", r + 1);
            std::snprintf(id1, sizeof(id1), "hi%d_d1", r + 1);
            std::snprintf(id0, sizeof(id0), "hi%d_d0", r + 1);
            std::snprintf(n2,  sizeof(n2),  "R%d 100s", r + 1);
            std::snprintf(n1,  sizeof(n1),  "R%d 10s",  r + 1);
            std::snprintf(n0,  sizeof(n0),  "R%d 1s",   r + 1);
            addParam(mpc::intParam(id2, n2, 0, 10, 10));
            addParam(mpc::intParam(id1, n1, 0, 10, 10));
            addParam(mpc::intParam(id0, n0, 0, 10, 0));
        }
        for (int c = 0; c < kLanes; ++c) {      // new in 0.2.0, at the end
            char id[16], name[16];
            std::snprintf(id, sizeof(id), "lane_x_%d", c);
            std::snprintf(name, sizeof(name), "Lane %d X", c + 1);
            addParam(mpc::floatParam(id, name, 0.0f, 1.0f, 0.0f, "", 3));
        }

        auto makeProg = [this](float vol, int diff, int audio) {
            std::vector<float> v((size_t)numParams(), 0.0f);
            for (int i = 0; i < numParams(); ++i) v[(size_t)i] = param(i).def;
            v[kVolume] = vol;
            v[kDifficulty] = (float)diff;
            v[kAudioMode] = (float)audio;
            return v;
        };
        addProgram("Arcade Normal", makeProg(80.0f, 1, 0));
        addProgram("Easy Glide",    makeProg(80.0f, 0, 0));
        addProgram("Turbo Pipes",   makeProg(85.0f, 2, 0));
        addProgram("SFX Only",      makeProg(80.0f, 1, 1));

        for (int i = 0; i < kNumParams; ++i) {
            lastSentInt_[i] = -999;
            dirty_[i] = false;
        }
        lastSentBirdY_ = -1.0f;
        for (float& x : lastSentLaneX_) x = -1.0f;
        engine_.prepare(44100.0);
    }

    void prepare(double sampleRate, int /*maxBlockSize*/) override {
        sr_ = sampleRate > 1000.0 ? sampleRate : 44100.0;
        preparePending_.store(true, std::memory_order_release);
    }

    void reset() override {
        resetPending_.store(true, std::memory_order_release);
    }

    void parameterChanged(int index, float plainValue) override {
        if (suppressParamEcho_) return;
        if (index == kScreen) {
            int sc = static_cast<int>(std::lround(plainValue));
            if (sc != lastSentInt_[kScreen]) {
                pendingScreen_.store(sc, std::memory_order_release);
            }
        } else if (index == kResetScores) {
            if (plainValue >= 0.5f) {
                resetScoresPending_.store(true, std::memory_order_release);
            }
        } else if (index == kFlapTap) {
            // Every toggle flip (0->1 OR 1->0) from tapping the screen flaps the bird!
            int b = (plainValue >= 0.5f) ? 1 : 0;
            if (b != lastFlapTapSeen_) {
                lastFlapTapSeen_ = b;
                touchFlapPending_.store(true, std::memory_order_release);
            }
        }
    }

    void process(mpc::ProcessContext& ctx) override {
        if (preparePending_.exchange(false, std::memory_order_acq_rel)) {
            engine_.prepare(ctx.sampleRate > 1000.0 ? ctx.sampleRate : sr_);
        }
        if (resetPending_.exchange(false, std::memory_order_acq_rel)) {
            int hs[flapperz::kNumHighScores];
            for (int r = 0; r < flapperz::kNumHighScores; ++r) {
                hs[r] = getInt(kHi1 + r);
            }
            engine_.resetAll();
            engine_.setHighScores(hs);
            for (int i = 0; i < kNumParams; ++i) {
                lastSentInt_[i] = getInt(i);
                dirty_[i] = false;
            }
            lastSentBirdY_ = get(kBirdY);
            for (int c = 0; c < kLanes; ++c) lastSentLaneX_[c] = get(kLaneX0 + c);
            lastFlapTapSeen_ = getBool(kFlapTap) ? 1 : 0;

            // Clear any button triggers that arrived during effSetChunk / project load
            resetScoresPending_.store(false, std::memory_order_release);
            pendingScreen_.store(-1, std::memory_order_release);
            touchFlapPending_.store(false, std::memory_order_release);
            uiNeedsSync_ = false;
            quietSamples_ = static_cast<int>(ctx.sampleRate * 2.0);
            uiTickSamples_ = 0;
        }

        if (resetScoresPending_.exchange(false, std::memory_order_acq_rel)) {
            engine_.resetHighScores();
            writeIntParam(kResetScores, 0, true);
            uiNeedsSync_ = true;
            uiTickSamples_ = 0;
        }

        const int difficulty = getInt(kDifficulty);
        const int audioMode  = getInt(kAudioMode);
        const float masterGain = get(kVolume) * 0.01f;

        // Screen switching (Menu / Play / Scores / Options)
        int reqScreen = pendingScreen_.exchange(-1, std::memory_order_acq_rel);
        if (reqScreen >= 0 && reqScreen <= flapperz::kScreenGameOver) {
            if (reqScreen == flapperz::kScreenPlay && !engine_.isPlaying()) {
                engine_.startGame(difficulty, audioMode);
                quietSamples_ = 0;
                uiTickSamples_ = 0;
                uiNeedsSync_ = true;
            } else if (reqScreen != flapperz::kScreenPlay) {
                engine_.stopGame(reqScreen);
                quietSamples_ = 0;
                uiTickSamples_ = 0;
                uiNeedsSync_ = true;
            }
        }

        // Screen tap flap
        if (touchFlapPending_.exchange(false, std::memory_order_acq_rel)) {
            if (engine_.isPlaying()) {
                engine_.triggerFlap(audioMode, 60);
                quietSamples_ = 0;
            }
        }

        // ANY MIDI Note On (any pad, any keyboard key, any octave!) triggers flap!
        for (int i = 0; i < ctx.numMidiEvents; ++i) {
            const mpc::MidiEvent& ev = ctx.midi[i];
            if (ev.isNoteOn()) {
                engine_.triggerFlap(audioMode, ev.note());
            }
        }

        // Advance physics & render stereo arcade SFX
        if (ctx.numOutputs >= 2 && ctx.outputs[0] && ctx.outputs[1]) {
            engine_.processBlock(ctx.outputs[0], ctx.outputs[1], ctx.numFrames, masterGain, audioMode);
        }

        if (quietSamples_ > 0) {
            quietSamples_ -= ctx.numFrames;
            if (quietSamples_ < 0) quietSamples_ = 0;
            return;
        }

        // Move the picture 60 times a second while flying. The remainder is carried over, so the rate is right at any
        // block size.
        if (engine_.isPlaying() || uiNeedsSync_) {
            uiTickSamples_ -= ctx.numFrames;
            if (uiTickSamples_ <= 0) {
                const int period = static_cast<int>(ctx.sampleRate / kUiRate);
                uiTickSamples_ = std::max(0, uiTickSamples_ + period);
                syncStateToParams(true);
                if (!engine_.isPlaying()) uiNeedsSync_ = false;
            }
        }

        flushDirtyNotifications(kPerBlock);
    }

private:
    static void split3Digits(int val, int& d2, int& d1, int& d0) {
        val = std::max(0, std::min(999, val));
        int h = val / 100;
        int t = (val / 10) % 10;
        int o = val % 10;
        d2 = (h > 0) ? h : 10;
        d1 = (h > 0 || t > 0) ? t : 10;
        d0 = o;
    }

    void writeIntParam(int idx, int val, bool markDirty) {
        if (idx < 0 || idx >= kNumParams) return;
        if (lastSentInt_[idx] == val) return;
        lastSentInt_[idx] = val;
        suppressParamEcho_ = true;
        set(idx, static_cast<float>(val));
        suppressParamEcho_ = false;
        if (markDirty) dirty_[idx] = true;
    }

    // Moving parts: a change below about a third of a pixel is not worth a redraw.
    void writeMotion(int idx, float& last, float v, float step, bool markDirty) {
        if (std::fabs(v - last) < step) return;
        last = v;
        suppressParamEcho_ = true;
        set(idx, v);
        suppressParamEcho_ = false;
        if (markDirty) dirty_[idx] = true;
    }

    void syncPipes(bool markDirty) {
        int gap[kLanes] = {};
        for (int i = 0; i < flapperz::kMaxPipes; ++i) {
            const flapperz::Pipe& p = engine_.pipe(i);
            if (!p.on) continue;
            const float at = (p.x + flapperz::kPipeW) / kLanePx;        // in lanes; pipes are 3 lanes apart or more
            const int lane = std::max(0, std::min(kLanes - 1, static_cast<int>(at)));
            gap[lane] = p.gap;
            writeMotion(kLaneX0 + lane, lastSentLaneX_[lane], std::max(0.0f, std::min(1.0f, at - static_cast<float>(lane))),
                        0.0025f, markDirty);
        }
        for (int c = 0; c < 20; ++c) writeIntParam(kCol0 + c, c < kLanes ? gap[c] : 0, markDirty);
    }

    void syncStateToParams(bool markDirty) {
        writeIntParam(kScreen, engine_.screen(), markDirty);
        writeMotion(kBirdY, lastSentBirdY_, engine_.birdY(), 0.0008f, markDirty);
        writeIntParam(kReady, engine_.isReady() ? 1 : 0, markDirty);

        syncPipes(markDirty);

        int sd2, sd1, sd0;
        split3Digits(engine_.score(), sd2, sd1, sd0);
        writeIntParam(kScoreD2, sd2, markDirty);
        writeIntParam(kScoreD1, sd1, markDirty);
        writeIntParam(kScoreD0, sd0, markDirty);

        int topScore = std::max(engine_.highScore(0), engine_.score());
        int bd2, bd1, bd0;
        split3Digits(topScore, bd2, bd1, bd0);
        writeIntParam(kBestD2, bd2, markDirty);
        writeIntParam(kBestD1, bd1, markDirty);
        writeIntParam(kBestD0, bd0, markDirty);

        writeIntParam(kLevel,   engine_.level(), markDirty);
        writeIntParam(kNewBest, engine_.newBest() ? 1 : 0, markDirty);
        writeIntParam(kMedal,   engine_.medal(), markDirty);

        for (int r = 0; r < flapperz::kNumHighScores; ++r) {
            int hs = engine_.highScore(r);
            writeIntParam(kHi1 + r, hs, markDirty);
            int r2, r1, r0;
            split3Digits(hs, r2, r1, r0);
            int base = kHi1D2 + r * 3;
            writeIntParam(base + 0, r2, markDirty);
            writeIntParam(base + 1, r1, markDirty);
            writeIntParam(base + 2, r0, markDirty);
        }
    }

    void flushDirtyNotifications(int budget) {
        int sent = 0;
        auto send = [&](int p) {
            if (!dirty_[p] || sent >= budget) return;
            dirty_[p] = false;
            notifyHostParameterChanged(p);
            sent++;
        };
        // What moves goes first. Lanes from left to right, position before gap: a pipe always walks to the lane on its
        // left, so it is in place and shown there before it is hidden in the lane it left.
        for (int p : {kScreen, kBirdY, kReady}) send(p);
        for (int c = 0; c < kLanes; ++c) send(kLaneX0 + c);
        for (int c = 0; c < kLanes; ++c) send(kCol0 + c);
        for (int i = 0; i < kNumParams && sent < budget; ++i) {
            int idx = (flushCursor_ + i) % kNumParams;
            if (dirty_[idx]) {
                dirty_[idx] = false;
                notifyHostParameterChanged(idx);
                sent++;
                flushCursor_ = (idx + 1) % kNumParams;
            }
        }
    }

    double sr_ = 44100.0;
    std::atomic<bool> preparePending_{false};
    std::atomic<bool> resetPending_{true};
    std::atomic<bool> resetScoresPending_{false};
    std::atomic<bool> touchFlapPending_{false};
    std::atomic<int>  pendingScreen_{-1};

    int quietSamples_ = 88200;
    int uiTickSamples_ = 0;
    int flushCursor_ = 0;
    int lastFlapTapSeen_ = 0;
    bool suppressParamEcho_ = false;
    bool uiNeedsSync_ = false;

    int   lastSentInt_[kNumParams];
    float lastSentBirdY_ = -1.0f;
    float lastSentLaneX_[kLanes];
    bool  dirty_[kNumParams];

    flapperz::GameEngine engine_;
};

GC_PLUGIN_ENTRY(Flapperz)
