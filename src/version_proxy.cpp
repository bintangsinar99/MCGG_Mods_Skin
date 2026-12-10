// MCGG PC Custom Skin Mod Loader (version.dll proxy + IAT AssetBundle redirector)
// Keeps vanilla game files 100% untouched so updater.exe and tgrpdownloader.dll never overwrite mods.
// Resolves the external mod folder dynamically via mcgg_mod_root.txt (next to version.dll) or relative paths.

#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <wchar.h>
#include <atomic>
#include <string>
#include <unordered_map>
#include <algorithm>
#include <cwctype>

// --- Real System32\version.dll dynamic proxy ---
static HMODULE g_realVersion = nullptr;
static INIT_ONCE g_realVersionOnce = INIT_ONCE_STATIC_INIT;

static BOOL CALLBACK InitRealVersion(PINIT_ONCE, PVOID, PVOID*) {
    wchar_t sysDir[MAX_PATH] = {};
    UINT len = GetSystemDirectoryW(sysDir, MAX_PATH);
    if (len > 0 && len < MAX_PATH - 16) {
        wcscat_s(sysDir, L"\\version.dll");
        g_realVersion = LoadLibraryW(sysDir);
    }
    return TRUE;
}

static FARPROC GetRealProc(const char* name) {
    InitOnceExecuteOnce(&g_realVersionOnce, InitRealVersion, nullptr, nullptr);
    return g_realVersion ? GetProcAddress(g_realVersion, name) : nullptr;
}

extern "C" {

BOOL WINAPI Proxy_GetFileVersionInfoA(LPCSTR a, DWORD b, DWORD c, LPVOID d) {
    using Fn = BOOL(WINAPI*)(LPCSTR, DWORD, DWORD, LPVOID);
    auto fn = reinterpret_cast<Fn>(GetRealProc("GetFileVersionInfoA"));
    return fn ? fn(a, b, c, d) : FALSE;
}
int WINAPI Proxy_GetFileVersionInfoByHandle(int a, LPCWSTR b, int c, int d) {
    using Fn = int(WINAPI*)(int, LPCWSTR, int, int);
    auto fn = reinterpret_cast<Fn>(GetRealProc("GetFileVersionInfoByHandle"));
    return fn ? fn(a, b, c, d) : 0;
}
BOOL WINAPI Proxy_GetFileVersionInfoExA(DWORD a, LPCSTR b, DWORD c, DWORD d, LPVOID e) {
    using Fn = BOOL(WINAPI*)(DWORD, LPCSTR, DWORD, DWORD, LPVOID);
    auto fn = reinterpret_cast<Fn>(GetRealProc("GetFileVersionInfoExA"));
    return fn ? fn(a, b, c, d, e) : FALSE;
}
BOOL WINAPI Proxy_GetFileVersionInfoExW(DWORD a, LPCWSTR b, DWORD c, DWORD d, LPVOID e) {
    using Fn = BOOL(WINAPI*)(DWORD, LPCWSTR, DWORD, DWORD, LPVOID);
    auto fn = reinterpret_cast<Fn>(GetRealProc("GetFileVersionInfoExW"));
    return fn ? fn(a, b, c, d, e) : FALSE;
}
DWORD WINAPI Proxy_GetFileVersionInfoSizeA(LPCSTR a, LPDWORD b) {
    using Fn = DWORD(WINAPI*)(LPCSTR, LPDWORD);
    auto fn = reinterpret_cast<Fn>(GetRealProc("GetFileVersionInfoSizeA"));
    return fn ? fn(a, b) : 0;
}
DWORD WINAPI Proxy_GetFileVersionInfoSizeExA(DWORD a, LPCSTR b, LPDWORD c) {
    using Fn = DWORD(WINAPI*)(DWORD, LPCSTR, LPDWORD);
    auto fn = reinterpret_cast<Fn>(GetRealProc("GetFileVersionInfoSizeExA"));
    return fn ? fn(a, b, c) : 0;
}
DWORD WINAPI Proxy_GetFileVersionInfoSizeExW(DWORD a, LPCWSTR b, LPDWORD c) {
    using Fn = DWORD(WINAPI*)(DWORD, LPCWSTR, LPDWORD);
    auto fn = reinterpret_cast<Fn>(GetRealProc("GetFileVersionInfoSizeExW"));
    return fn ? fn(a, b, c) : 0;
}
DWORD WINAPI Proxy_GetFileVersionInfoSizeW(LPCWSTR a, LPDWORD b) {
    using Fn = DWORD(WINAPI*)(LPCWSTR, LPDWORD);
    auto fn = reinterpret_cast<Fn>(GetRealProc("GetFileVersionInfoSizeW"));
    return fn ? fn(a, b) : 0;
}
BOOL WINAPI Proxy_GetFileVersionInfoW(LPCWSTR a, DWORD b, DWORD c, LPVOID d) {
    using Fn = BOOL(WINAPI*)(LPCWSTR, DWORD, DWORD, LPVOID);
    auto fn = reinterpret_cast<Fn>(GetRealProc("GetFileVersionInfoW"));
    return fn ? fn(a, b, c, d) : FALSE;
}
DWORD WINAPI Proxy_VerFindFileA(DWORD a, LPCSTR b, LPCSTR c, LPCSTR d, LPSTR e, PUINT f, LPSTR g, PUINT h) {
    using Fn = DWORD(WINAPI*)(DWORD, LPCSTR, LPCSTR, LPCSTR, LPSTR, PUINT, LPSTR, PUINT);
    auto fn = reinterpret_cast<Fn>(GetRealProc("VerFindFileA"));
    return fn ? fn(a, b, c, d, e, f, g, h) : 0;
}
DWORD WINAPI Proxy_VerFindFileW(DWORD a, LPCWSTR b, LPCWSTR c, LPCWSTR d, LPWSTR e, PUINT f, LPWSTR g, PUINT h) {
    using Fn = DWORD(WINAPI*)(DWORD, LPCWSTR, LPCWSTR, LPCWSTR, LPWSTR, PUINT, LPWSTR, PUINT);
    auto fn = reinterpret_cast<Fn>(GetRealProc("VerFindFileW"));
    return fn ? fn(a, b, c, d, e, f, g, h) : 0;
}
DWORD WINAPI Proxy_VerInstallFileA(DWORD a, LPCSTR b, LPCSTR c, LPCSTR d, LPCSTR e, LPCSTR f, LPSTR g, PUINT h) {
    using Fn = DWORD(WINAPI*)(DWORD, LPCSTR, LPCSTR, LPCSTR, LPCSTR, LPCSTR, LPSTR, PUINT);
    auto fn = reinterpret_cast<Fn>(GetRealProc("VerInstallFileA"));
    return fn ? fn(a, b, c, d, e, f, g, h) : 0;
}
DWORD WINAPI Proxy_VerInstallFileW(DWORD a, LPCWSTR b, LPCWSTR c, LPCWSTR d, LPCWSTR e, LPCWSTR f, LPWSTR g, PUINT h) {
    using Fn = DWORD(WINAPI*)(DWORD, LPCWSTR, LPCWSTR, LPCWSTR, LPCWSTR, LPCWSTR, LPWSTR, PUINT);
    auto fn = reinterpret_cast<Fn>(GetRealProc("VerInstallFileW"));
    return fn ? fn(a, b, c, d, e, f, g, h) : 0;
}
DWORD WINAPI Proxy_VerLanguageNameA(DWORD a, LPSTR b, DWORD c) {
    using Fn = DWORD(WINAPI*)(DWORD, LPSTR, DWORD);
    auto fn = reinterpret_cast<Fn>(GetRealProc("VerLanguageNameA"));
    return fn ? fn(a, b, c) : 0;
}
DWORD WINAPI Proxy_VerLanguageNameW(DWORD a, LPWSTR b, DWORD c) {
    using Fn = DWORD(WINAPI*)(DWORD, LPWSTR, DWORD);
    auto fn = reinterpret_cast<Fn>(GetRealProc("VerLanguageNameW"));
    return fn ? fn(a, b, c) : 0;
}
BOOL WINAPI Proxy_VerQueryValueA(LPCVOID a, LPCSTR b, LPVOID* c, PUINT d) {
    using Fn = BOOL(WINAPI*)(LPCVOID, LPCSTR, LPVOID*, PUINT);
    auto fn = reinterpret_cast<Fn>(GetRealProc("VerQueryValueA"));
    return fn ? fn(a, b, c, d) : FALSE;
}
BOOL WINAPI Proxy_VerQueryValueW(LPCVOID a, LPCWSTR b, LPVOID* c, PUINT d) {
    using Fn = BOOL(WINAPI*)(LPCVOID, LPCWSTR, LPVOID*, PUINT);
    auto fn = reinterpret_cast<Fn>(GetRealProc("VerQueryValueW"));
    return fn ? fn(a, b, c, d) : FALSE;
}

} // extern "C"

namespace {

// Configuration
static std::wstring g_modRoot = L"D:\\Gim\\MCGG\\MCGG_Mods_Skin";
static std::wstring g_bundlesDir;
static std::wstring g_swapsIni;
static std::wstring g_logPath;
static bool g_enabled = true;
static bool g_hookUnityPlayer = true;
static bool g_hookGameAssembly = true;
static bool g_debugLog = false;
static bool g_hasAnyOverrides = false;
static std::atomic<bool> g_cacheReady{ false };

static CRITICAL_SECTION g_logLock;
static bool g_logLockInit = false;
static std::unordered_map<std::wstring, std::wstring> g_customBundles; // immutable after init
static std::unordered_map<std::wstring, std::wstring> g_swaps;         // immutable after init

using FnCreateFileW = HANDLE(WINAPI*)(LPCWSTR, DWORD, DWORD, LPSECURITY_ATTRIBUTES, DWORD, DWORD, HANDLE);
using FnGetFileAttributesW = DWORD(WINAPI*)(LPCWSTR);
using FnGetFileAttributesExW = BOOL(WINAPI*)(LPCWSTR, GET_FILEEX_INFO_LEVELS, LPVOID);

static FnCreateFileW g_origCreateFileW = nullptr;
static FnGetFileAttributesW g_origGetFileAttributesW = nullptr;
static FnGetFileAttributesExW g_origGetFileAttributesExW = nullptr;

static std::wstring ToLower(const std::wstring& s) {
    std::wstring out = s;
    std::transform(out.begin(), out.end(), out.begin(), [](wchar_t c) { return (wchar_t)towlower(c); });
    return out;
}

static std::wstring Trim(const std::wstring& s) {
    size_t a = 0;
    while (a < s.size() && iswspace(s[a])) a++;
    size_t b = s.size();
    while (b > a && iswspace(s[b - 1])) b--;
    return s.substr(a, b - a);
}

static inline wchar_t FastLower(wchar_t c) {
    return (c >= L'A' && c <= L'Z') ? static_cast<wchar_t>(c + 32) : c;
}

static void LogLine(const wchar_t* tag, const std::wstring& msg) {
    if (!g_debugLog || !g_logLockInit || !g_origCreateFileW) return;
    EnterCriticalSection(&g_logLock);
    HANDLE h = g_origCreateFileW(g_logPath.c_str(), FILE_APPEND_DATA, FILE_SHARE_READ | FILE_SHARE_WRITE,
                                 nullptr, OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr);
    if (h != INVALID_HANDLE_VALUE) {
        SYSTEMTIME st;
        GetLocalTime(&st);
        wchar_t prefix[96];
        swprintf_s(prefix, L"[%02u:%02u:%02u.%03u] [%s] ", st.wHour, st.wMinute, st.wSecond, st.wMilliseconds, tag);
        std::wstring full = prefix + msg + L"\r\n";
        int utf8Len = WideCharToMultiByte(CP_UTF8, 0, full.c_str(), (int)full.size(), nullptr, 0, nullptr, nullptr);
        if (utf8Len > 0) {
            std::string utf8(utf8Len, '\0');
            WideCharToMultiByte(CP_UTF8, 0, full.c_str(), (int)full.size(), &utf8[0], utf8Len, nullptr, nullptr);
            DWORD written = 0;
            WriteFile(h, utf8.data(), (DWORD)utf8.size(), &written, nullptr);
        }
        CloseHandle(h);
    }
    LeaveCriticalSection(&g_logLock);
}

static bool FileExistsRaw(const std::wstring& path) {
    if (!g_origGetFileAttributesW) return false;
    DWORD attr = g_origGetFileAttributesW(path.c_str());
    return (attr != INVALID_FILE_ATTRIBUTES) && !(attr & FILE_ATTRIBUTE_DIRECTORY);
}

static bool DirExistsRaw(const std::wstring& path) {
    if (!g_origGetFileAttributesW) return false;
    DWORD attr = g_origGetFileAttributesW(path.c_str());
    return (attr != INVALID_FILE_ATTRIBUTES) && (attr & FILE_ATTRIBUTE_DIRECTORY);
}

static void ResolveModRoot(HINSTANCE hinstDLL) {
    wchar_t dllPath[MAX_PATH] = {};
    if (GetModuleFileNameW(hinstDLL, dllPath, MAX_PATH) > 0) {
        std::wstring dllDir(dllPath);
        size_t slash = dllDir.find_last_of(L"\\/");
        if (slash != std::wstring::npos) {
            dllDir.resize(slash);

            // 1. Check mcgg_mod_root.txt written next to version.dll by the overlay / launcher
            std::wstring markerPath = dllDir + L"\\mcgg_mod_root.txt";
            if (g_origCreateFileW) {
                HANDLE h = g_origCreateFileW(markerPath.c_str(), GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE,
                                             nullptr, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, nullptr);
                if (h != INVALID_HANDLE_VALUE) {
                    DWORD sz = GetFileSize(h, nullptr);
                    if (sz > 0 && sz < 4096) {
                        std::string raw(sz, '\0');
                        DWORD rd = 0;
                        ReadFile(h, &raw[0], sz, &rd, nullptr);
                        raw.resize(rd);
                        if (raw.size() >= 3 && (unsigned char)raw[0] == 0xEF && (unsigned char)raw[1] == 0xBB && (unsigned char)raw[2] == 0xBF) {
                            raw.erase(0, 3);
                        }
                        int wlen = MultiByteToWideChar(CP_UTF8, 0, raw.c_str(), (int)raw.size(), nullptr, 0);
                        if (wlen > 0) {
                            std::wstring wroot(wlen, L'\0');
                            MultiByteToWideChar(CP_UTF8, 0, raw.c_str(), (int)raw.size(), &wroot[0], wlen);
                            wroot = Trim(wroot);
                            if (wroot.size() >= 2 && wroot.front() == L'"' && wroot.back() == L'"') {
                                wroot = wroot.substr(1, wroot.size() - 2);
                            }
                            while (!wroot.empty() && (wroot.back() == L'\\' || wroot.back() == L'/')) {
                                wroot.pop_back();
                            }
                            if (!wroot.empty() && DirExistsRaw(wroot)) {
                                CloseHandle(h);
                                g_modRoot = wroot;
                                return;
                            }
                        }
                    }
                    CloseHandle(h);
                }
            }

            // 2. Probe sibling/parent MCGG_Mods_Skin folders relative to game folder
            const wchar_t* relCandidates[] = {
                L"\\MCGG_Mods_Skin",
                L"\\..\\MCGG_Mods_Skin",
                L"\\..\\..\\MCGG_Mods_Skin",
                L"\\..\\..\\..\\MCGG_Mods_Skin",
            };
            for (const wchar_t* rel : relCandidates) {
                wchar_t resolved[MAX_PATH] = {};
                std::wstring joined = dllDir + rel;
                if (GetFullPathNameW(joined.c_str(), MAX_PATH, resolved, nullptr) > 0) {
                    std::wstring cand(resolved);
                    if (DirExistsRaw(cand) && (FileExistsRaw(cand + L"\\config.ini") || DirExistsRaw(cand + L"\\bundles"))) {
                        g_modRoot = cand;
                        return;
                    }
                }
            }
        }
    }
}

// Build immutable startup caches (called once in InitThread before patching IATs)
static void BuildStartupCaches() {
    g_customBundles.clear();
    const wchar_t* patterns[] = { L"\\*.unity3d", L"\\*.bytes" };
    for (const wchar_t* pat : patterns) {
        std::wstring pattern = g_bundlesDir + pat;
        WIN32_FIND_DATAW fd = {};
        HANDLE hFind = FindFirstFileW(pattern.c_str(), &fd);
        if (hFind != INVALID_HANDLE_VALUE) {
            do {
                if (!(fd.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY)) {
                    std::wstring fname(fd.cFileName);
                    g_customBundles[ToLower(fname)] = g_bundlesDir + L"\\" + fname;
                }
            } while (FindNextFileW(hFind, &fd));
            FindClose(hFind);
        }
    }

    g_swaps.clear();
    if (g_origCreateFileW) {
        HANDLE h = g_origCreateFileW(g_swapsIni.c_str(), GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE,
                                     nullptr, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, nullptr);
        if (h != INVALID_HANDLE_VALUE) {
            DWORD size = GetFileSize(h, nullptr);
            std::string raw;
            if (size > 0 && size < 16 * 1024 * 1024) {
                raw.resize(size);
                DWORD read = 0;
                ReadFile(h, &raw[0], size, &read, nullptr);
                raw.resize(read);
            }
            CloseHandle(h);

            if (raw.size() >= 3 && (unsigned char)raw[0] == 0xEF && (unsigned char)raw[1] == 0xBB && (unsigned char)raw[2] == 0xBF) {
                raw.erase(0, 3);
            }

            int wlen = MultiByteToWideChar(CP_UTF8, 0, raw.c_str(), (int)raw.size(), nullptr, 0);
            std::wstring wcontent(wlen, L'\0');
            if (wlen > 0) {
                MultiByteToWideChar(CP_UTF8, 0, raw.c_str(), (int)raw.size(), &wcontent[0], wlen);
            }

            size_t pos = 0;
            while (pos < wcontent.size()) {
                size_t end = wcontent.find(L'\n', pos);
                if (end == std::wstring::npos) end = wcontent.size();
                std::wstring line = Trim(wcontent.substr(pos, end - pos));
                pos = end + 1;

                if (line.empty() || line[0] == L'#' || line[0] == L';' || line[0] == L'[') continue;
                size_t eq = line.find(L'=');
                if (eq == std::wstring::npos) continue;

                std::wstring src = ToLower(Trim(line.substr(0, eq)));
                std::wstring dst = Trim(line.substr(eq + 1));
                if (!src.empty() && !dst.empty()) {
                    if (dst.find(L':') == std::wstring::npos && dst.find(L'\\') == std::wstring::npos && dst.find(L'/') == std::wstring::npos) {
                        std::wstring inBundles = g_bundlesDir + L"\\" + dst;
                        if (FileExistsRaw(inBundles)) {
                            dst = inBundles;
                        }
                    }
                    g_swaps[src] = dst;
                }
            }
        }
    }

    g_hasAnyOverrides = !g_customBundles.empty() || !g_swaps.empty();
    g_cacheReady.store(true, std::memory_order_release);
}

// 100% lock-free, syscall-free, and zero-heap-allocation for all non-.unity3d/.bytes paths!
static bool EndsWithLower(const wchar_t* s, size_t len, const wchar_t* ext, size_t extLen) {
    if (len <= extLen) return false;
    for (size_t i = 0; i < extLen; ++i) {
        if (FastLower(s[len - extLen + i]) != ext[i]) return false;
    }
    return true;
}

static bool ResolveRedirect(const wchar_t* origPath, std::wstring& outNewPath, const wchar_t* sourceTag, bool logRedirect) {
    if (!g_enabled || !g_hasAnyOverrides || !origPath || !g_cacheReady.load(std::memory_order_acquire)) {
        return false;
    }

    size_t len = 0;
    size_t lastSep = static_cast<size_t>(-1);
    for (const wchar_t* p = origPath; *p; ++p, ++len) {
        if (*p == L'\\' || *p == L'/') {
            lastSep = len;
        }
    }

    static constexpr wchar_t kExtUnity3d[8] = { L'.', L'u', L'n', L'i', L't', L'y', L'3', L'd' };
    static constexpr wchar_t kExtBytes[6]   = { L'.', L'b', L'y', L't', L'e', L's' };
    if (!EndsWithLower(origPath, len, kExtUnity3d, 8) && !EndsWithLower(origPath, len, kExtBytes, 6)) {
        return false;
    }

    if (len >= g_modRoot.size() && _wcsnicmp(origPath, g_modRoot.c_str(), g_modRoot.size()) == 0) {
        return false;
    }

    size_t fnameStart = (lastSep == static_cast<size_t>(-1)) ? 0 : (lastSep + 1);
    size_t fnameLen = len - fnameStart;
    if (fnameLen == 0 || fnameLen >= 260) return false;

    wchar_t fnameBuf[260];
    for (size_t i = 0; i < fnameLen; ++i) {
        fnameBuf[i] = FastLower(origPath[fnameStart + i]);
    }
    fnameBuf[fnameLen] = L'\0';

    std::wstring fnameKey(fnameBuf, fnameLen);

    auto itB = g_customBundles.find(fnameKey);
    if (itB != g_customBundles.end()) {
        outNewPath = itB->second;
        if (g_debugLog && logRedirect) {
            LogLine(sourceTag, L"REDIRECT [custom] " + fnameKey + L" -> " + outNewPath);
        }
        return true;
    }

    if (!g_swaps.empty()) {
        auto itS = g_swaps.find(fnameKey);
        if (itS != g_swaps.end()) {
            const std::wstring& dst = itS->second;
            if (dst.find(L':') != std::wstring::npos || dst.find(L'\\') != std::wstring::npos || dst.find(L'/') != std::wstring::npos) {
                outNewPath = dst;
            } else {
                outNewPath.assign(origPath, fnameStart);
                outNewPath.append(dst);
            }
            if (g_debugLog && logRedirect) {
                LogLine(sourceTag, L"REDIRECT [swap] " + fnameKey + L" -> " + outNewPath);
            }
            return true;
        }
    }

    return false;
}

static HANDLE WINAPI Hook_Unity_CreateFileW(
    LPCWSTR lpFileName, DWORD dwDesiredAccess, DWORD dwShareMode,
    LPSECURITY_ATTRIBUTES lpSecurityAttributes, DWORD dwCreationDisposition,
    DWORD dwFlagsAndAttributes, HANDLE hTemplateFile)
{
    bool isWrite = (dwDesiredAccess & (GENERIC_WRITE | FILE_WRITE_DATA | FILE_APPEND_DATA | DELETE)) != 0;
    if (!isWrite && lpFileName) {
        std::wstring redirected;
        if (ResolveRedirect(lpFileName, redirected, L"UnityPlayer", true)) {
            return g_origCreateFileW(redirected.c_str(), dwDesiredAccess, dwShareMode,
                                     lpSecurityAttributes, dwCreationDisposition,
                                     dwFlagsAndAttributes, hTemplateFile);
        }
    }
    return g_origCreateFileW(lpFileName, dwDesiredAccess, dwShareMode,
                             lpSecurityAttributes, dwCreationDisposition,
                             dwFlagsAndAttributes, hTemplateFile);
}

static DWORD WINAPI Hook_Unity_GetFileAttributesW(LPCWSTR lpFileName) {
    if (lpFileName) {
        std::wstring redirected;
        if (ResolveRedirect(lpFileName, redirected, L"UnityAttr", false)) {
            return g_origGetFileAttributesW(redirected.c_str());
        }
    }
    return g_origGetFileAttributesW(lpFileName);
}

static BOOL WINAPI Hook_Unity_GetFileAttributesExW(LPCWSTR lpFileName, GET_FILEEX_INFO_LEVELS fInfoLevelId, LPVOID lpFileInformation) {
    if (lpFileName) {
        std::wstring redirected;
        if (ResolveRedirect(lpFileName, redirected, L"UnityAttrEx", false)) {
            return g_origGetFileAttributesExW(redirected.c_str(), fInfoLevelId, lpFileInformation);
        }
    }
    return g_origGetFileAttributesExW(lpFileName, fInfoLevelId, lpFileInformation);
}

static HANDLE WINAPI Hook_GA_CreateFileW(
    LPCWSTR lpFileName, DWORD dwDesiredAccess, DWORD dwShareMode,
    LPSECURITY_ATTRIBUTES lpSecurityAttributes, DWORD dwCreationDisposition,
    DWORD dwFlagsAndAttributes, HANDLE hTemplateFile)
{
    bool isWrite = (dwDesiredAccess & (GENERIC_WRITE | FILE_WRITE_DATA | FILE_APPEND_DATA | DELETE)) != 0;
    if (!isWrite && lpFileName) {
        std::wstring redirected;
        if (ResolveRedirect(lpFileName, redirected, L"GameAssembly", true)) {
            return g_origCreateFileW(redirected.c_str(), dwDesiredAccess, dwShareMode,
                                     lpSecurityAttributes, dwCreationDisposition,
                                     dwFlagsAndAttributes, hTemplateFile);
        }
    }
    return g_origCreateFileW(lpFileName, dwDesiredAccess, dwShareMode,
                             lpSecurityAttributes, dwCreationDisposition,
                             dwFlagsAndAttributes, hTemplateFile);
}

static BOOL WINAPI Hook_GA_GetFileAttributesExW(LPCWSTR lpFileName, GET_FILEEX_INFO_LEVELS fInfoLevelId, LPVOID lpFileInformation) {
    if (lpFileName) {
        std::wstring redirected;
        if (ResolveRedirect(lpFileName, redirected, L"GAAttrEx", false)) {
            return g_origGetFileAttributesExW(redirected.c_str(), fInfoLevelId, lpFileInformation);
        }
    }
    return g_origGetFileAttributesExW(lpFileName, fInfoLevelId, lpFileInformation);
}

static bool PatchModuleIAT(HMODULE mod, const char* targetDll, const char* funcName, void* newFunc) {
    if (!mod) return false;
    BYTE* base = reinterpret_cast<BYTE*>(mod);
    auto* dos = reinterpret_cast<IMAGE_DOS_HEADER*>(base);
    if (dos->e_magic != IMAGE_DOS_SIGNATURE) return false;
    auto* nt = reinterpret_cast<IMAGE_NT_HEADERS*>(base + dos->e_lfanew);
    if (nt->Signature != IMAGE_NT_SIGNATURE) return false;

    auto& dir = nt->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_IMPORT];
    if (!dir.VirtualAddress) return false;

    auto* desc = reinterpret_cast<IMAGE_IMPORT_DESCRIPTOR*>(base + dir.VirtualAddress);
    for (; desc->Name; ++desc) {
        const char* dllName = reinterpret_cast<const char*>(base + desc->Name);
        if (_stricmp(dllName, targetDll) != 0) continue;

        auto* origThunk = reinterpret_cast<IMAGE_THUNK_DATA*>(base + (desc->OriginalFirstThunk ? desc->OriginalFirstThunk : desc->FirstThunk));
        auto* iatThunk = reinterpret_cast<IMAGE_THUNK_DATA*>(base + desc->FirstThunk);

        for (; origThunk->u1.AddressOfData; ++origThunk, ++iatThunk) {
            if (IMAGE_SNAP_BY_ORDINAL(origThunk->u1.Ordinal)) continue;
            auto* importByName = reinterpret_cast<IMAGE_IMPORT_BY_NAME*>(base + origThunk->u1.AddressOfData);
            if (strcmp(reinterpret_cast<const char*>(importByName->Name), funcName) == 0) {
                DWORD oldProt = 0;
                if (VirtualProtect(&iatThunk->u1.Function, sizeof(void*), PAGE_READWRITE, &oldProt)) {
                    iatThunk->u1.Function = reinterpret_cast<ULONG_PTR>(newFunc);
                    VirtualProtect(&iatThunk->u1.Function, sizeof(void*), oldProt, &oldProt);
                    return true;
                }
            }
        }
    }
    return false;
}

static void LoadConfig() {
    wchar_t iniPath[MAX_PATH];
    swprintf_s(iniPath, L"%s\\config.ini", g_modRoot.c_str());

    g_enabled = GetPrivateProfileIntW(L"ModLoader", L"enabled", 1, iniPath) != 0;
    g_hookUnityPlayer = GetPrivateProfileIntW(L"ModLoader", L"hook_unityplayer", 1, iniPath) != 0;
    g_hookGameAssembly = GetPrivateProfileIntW(L"ModLoader", L"hook_gameassembly", 1, iniPath) != 0;
    g_debugLog = GetPrivateProfileIntW(L"ModLoader", L"debug_log", 0, iniPath) != 0;

    g_bundlesDir = g_modRoot + L"\\bundles";
    g_swapsIni = g_modRoot + L"\\swaps.ini";
    g_logPath = g_modRoot + L"\\mod_loader.log";
}

static DWORD WINAPI InitThread(LPVOID) {
    if (g_origCreateFileW && g_debugLog) {
        HANDLE h = g_origCreateFileW(g_logPath.c_str(), GENERIC_WRITE, FILE_SHARE_READ | FILE_SHARE_WRITE,
                                     nullptr, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr);
        if (h != INVALID_HANDLE_VALUE) CloseHandle(h);
    }

    LogLine(L"INIT", L"MCGG PC Skin Mod Loader started (external root: " + g_modRoot + L")");
    LogLine(L"INIT", std::wstring(L"Options: enabled=") + (g_enabled ? L"1" : L"0") +
                     L" hook_unityplayer=" + (g_hookUnityPlayer ? L"1" : L"0") +
                     L" hook_gameassembly=" + (g_hookGameAssembly ? L"1" : L"0") +
                     L" debug_log=" + (g_debugLog ? L"1" : L"0"));

    if (!g_enabled) {
        LogLine(L"INIT", L"Disabled via config.ini; running 100% vanilla.");
        return 0;
    }

    BuildStartupCaches();
    LogLine(L"CACHE", L"Cached " + std::to_wstring(g_customBundles.size()) + L" custom bundle(s), " +
                      std::to_wstring(g_swaps.size()) + L" swap rule(s). Zero disk I/O in hot path.");

    bool hookedUP = false;
    bool hookedGA = false;

    for (int i = 0; i < 600; ++i) {
        if (g_hookUnityPlayer && !hookedUP) {
            HMODULE hUP = GetModuleHandleW(L"UnityPlayer.dll");
            if (hUP) {
                bool c1 = PatchModuleIAT(hUP, "KERNEL32.dll", "CreateFileW", (void*)&Hook_Unity_CreateFileW);
                bool c2 = PatchModuleIAT(hUP, "KERNEL32.dll", "GetFileAttributesW", (void*)&Hook_Unity_GetFileAttributesW);
                bool c3 = PatchModuleIAT(hUP, "KERNEL32.dll", "GetFileAttributesExW", (void*)&Hook_Unity_GetFileAttributesExW);
                hookedUP = true;
                LogLine(L"HOOK", std::wstring(L"UnityPlayer.dll IAT patched: CreateFileW=") + (c1 ? L"OK" : L"NO") +
                                 L" GetFileAttributesW=" + (c2 ? L"OK" : L"NO") +
                                 L" GetFileAttributesExW=" + (c3 ? L"OK" : L"NO"));
            }
        }
        if (g_hookGameAssembly && !hookedGA) {
            HMODULE hGA = GetModuleHandleW(L"GameAssembly.dll");
            if (hGA) {
                bool c1 = PatchModuleIAT(hGA, "KERNEL32.dll", "CreateFileW", (void*)&Hook_GA_CreateFileW);
                bool c2 = PatchModuleIAT(hGA, "KERNEL32.dll", "GetFileAttributesExW", (void*)&Hook_GA_GetFileAttributesExW);
                hookedGA = true;
                LogLine(L"HOOK", std::wstring(L"GameAssembly.dll IAT patched: CreateFileW=") + (c1 ? L"OK" : L"NO") +
                                 L" GetFileAttributesExW=" + (c2 ? L"OK" : L"NO"));
            }
        }
        if ((!g_hookUnityPlayer || hookedUP) && (!g_hookGameAssembly || hookedGA)) {
            break;
        }
        Sleep(50);
    }

    LogLine(L"INIT", L"Initialization complete. tgrpdownloader.dll & updater.exe remain completely unhooked.");
    return 0;
}

static bool IsTargetHostProcess() {
    wchar_t exePath[MAX_PATH] = {};
    GetModuleFileNameW(nullptr, exePath, MAX_PATH);
    std::wstring lower = ToLower(exePath);
    return lower.find(L"magicchessgogo.exe") != std::wstring::npos;
}

} // namespace

BOOL WINAPI DllMain(HINSTANCE hinstDLL, DWORD fdwReason, LPVOID) {
    if (fdwReason == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(hinstDLL);
        if (!IsTargetHostProcess()) {
            return TRUE;
        }

        HMODULE hK32 = GetModuleHandleW(L"kernel32.dll");
        if (hK32) {
            g_origCreateFileW = reinterpret_cast<FnCreateFileW>(GetProcAddress(hK32, "CreateFileW"));
            g_origGetFileAttributesW = reinterpret_cast<FnGetFileAttributesW>(GetProcAddress(hK32, "GetFileAttributesW"));
            g_origGetFileAttributesExW = reinterpret_cast<FnGetFileAttributesExW>(GetProcAddress(hK32, "GetFileAttributesExW"));
        }

        InitializeCriticalSection(&g_logLock);
        g_logLockInit = true;
        ResolveModRoot(hinstDLL);
        LoadConfig();

        HANDLE hThread = CreateThread(nullptr, 0, InitThread, nullptr, 0, nullptr);
        if (hThread) CloseHandle(hThread);
    } else if (fdwReason == DLL_PROCESS_DETACH) {
        if (g_logLockInit) {
            DeleteCriticalSection(&g_logLock);
            g_logLockInit = false;
        }
    }
    return TRUE;
}
