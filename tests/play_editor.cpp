// play_editor - a robot plays Flapperz through its real screen (the Windows desktop build of the same plugin and skin).
//   python tests/play_editor.py        builds this, plays with mouse taps, saves pictures to build/play/
#define main snap_main
#include "../../../tools/desktop_snap/desktop_snap.cpp"
#undef main
#include <cmath>

static AEffect* E = nullptr; static HWND W = nullptr; static std::string DIR_; static CLSID PNG; static int bad = 0;
static VstIntPtr cb(AEffect* e, VstInt32 op, VstInt32 i, VstIntPtr, void*, float v)
{
    if (op == audioMasterVersion) return 2400;
    if (op == audioMasterSizeWindow) return 1;
    if (op == audioMasterAutomate && e) e->setParameter(e, i, v);
    return 0;
}
static void audio(double secs) { static float l[128], r[128]; float* o[2] = { l, r }; for (int k = (int)(secs * 44100 / 128); k > 0; --k) E->processReplacing(E, nullptr, o, 128); }
static int val(int i, int hi) { return (int)std::lround(E->getParameter(E, i) * hi); }
static void click(int x, int y)
{
    SendMessageW(W, WM_LBUTTONDOWN, MK_LBUTTON, MAKELPARAM(x, y)); SendMessageW(W, WM_LBUTTONUP, 0, MAKELPARAM(x, y));
}
static void shot(const char* n) { pump(120); gp::Bitmap* b = grab(W, 1280, 692); b->Save(widen(DIR_ + "/" + n + ".png").c_str(), &PNG, nullptr); delete b; }
static void check(bool ok, const char* s, double v) { std::printf("  [%s] %s (%g)\n", ok ? "PASS" : "FAIL", s, v); bad += !ok; }

enum { SCREEN = 1, BIRD = 6, READY = 7, GAP = 8, D1 = 29, D0 = 30, LANEX = 57 };

int main(int, char** a)
{
    DIR_ = a[2]; CreateDirectoryW(widen(DIR_).c_str(), nullptr);
    gp::GdiplusStartupInput gin; ULONG_PTR tok = 0; gp::GdiplusStartup(&tok, &gin, nullptr); pngClsid(&PNG);
    HMODULE lib = LoadLibraryW(widen(a[1]).c_str());
    auto fn = (AEffect* (*)(audioMasterCallback))GetProcAddress(lib, "VSTPluginMain");
    E = fn(cb);
    E->dispatcher(E, effOpen, 0, 0, nullptr, 0); E->dispatcher(E, effSetSampleRate, 0, 0, nullptr, 44100.0f);
    E->dispatcher(E, effSetBlockSize, 0, 128, nullptr, 0); E->dispatcher(E, effMainsChanged, 0, 1, nullptr, 0);
    WNDCLASSW wc = {}; wc.lpfnWndProc = DefWindowProcW; wc.hInstance = GetModuleHandleW(nullptr); wc.lpszClassName = L"play"; RegisterClassW(&wc);
    HWND top = CreateWindowExW(WS_EX_TOOLWINDOW, L"play", L"", WS_POPUP, -6000, -6000, 1280, 692, nullptr, nullptr, wc.hInstance, nullptr);
    ShowWindow(top, SW_SHOWNOACTIVATE); E->dispatcher(E, effEditOpen, 0, 0, top, 0); W = GetWindow(top, GW_CHILD);
    pump(300); audio(2.5);

    click(640, 347); audio(0.2);
    check(val(SCREEN, 4) == 1, "PLAY GAME starts a game", val(SCREEN, 4));
    shot("1-ready");
    click(1270, 120); audio(0.05);          // a corner of the playfield, far from the button's tiny picture
    check(val(READY, 1) == 0, "a tap in the corner flaps", val(READY, 1));

    double t = 0, last = -1; int in = 0, out = 0, row = 0;
    static const float mid[6] = { 0.5f, 0.74f, 0.62f, 0.50f, 0.38f, 0.26f };
    while (t < 16 && val(SCREEN, 4) == 1)
    {
        float want = 0.5f, nearest = 1e9f, left = 1e9f, right = -1e9f;
        for (int c = 0; c < 12; ++c) if (const int g = val(GAP + c, 5))
        {
            const float x = -60 + 120 * (c + E->getParameter(E, LANEX + c));
            left = std::min(left, x); right = std::max(right, x);
            if (x + 60 > 304 && x < nearest) { nearest = x; want = (mid[g] * 470 - 27) / 416; }
        }
        if (E->getParameter(E, BIRD) < want - 0.04f && t - last > 0.06) { click(700, 400); last = t; }
        if (!out && left < -20) { shot("2-leaving"); out = 1; }
        if (!in && right > 1240 && right < 1262) { shot("3-entering"); in = 1; }
        if (t > 8 && row < 3) { static const char* n[] = { "4-row-a", "4-row-b", "4-row-c" }; shot(n[row++]); }
        audio(0.0175); t += 6 * 128 / 44100.0;
    }
    check(t >= 16, "plays by tapping the screen (s)", t);
    const int score = (val(D1, 10) % 10) * 10 + val(D0, 10);
    check(score >= 5, "scores", score);
    audio(4); shot("5-over");
    check(val(SCREEN, 4) == 4, "game over when nobody taps", val(SCREEN, 4));
    E->dispatcher(E, effEditClose, 0, 0, nullptr, 0); E->dispatcher(E, effClose, 0, 0, nullptr, 0);
    std::printf(bad ? "FAILED\n" : "PASS: played on the real screen\n");
    return bad ? 1 : 0;
}
