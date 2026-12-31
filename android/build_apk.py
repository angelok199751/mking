#!/usr/bin/env python3
"""Сборка Android APK для пасьянса без Gradle (только JDK + Android SDK build-tools).

Использование:
    python android/build_apk.py

Результат: dist/mking.apk (подписанный release-APK, готовый к установке).
Скрипт сам находит JDK и Android SDK в переменных окружения или в типичных местах
(Windows: %USERPROFILE%/DevTools/android, Linux/CI: $ANDROID_HOME / /usr/local/lib/android/sdk).
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

VERSION_CODE = 1
VERSION_NAME = "1.0"
MIN_SDK = 24
TARGET_SDK = 34
PACKAGE = "com.angelok199751.mking"

ANDROID_DIR = Path(__file__).resolve().parent
REPO_ROOT = ANDROID_DIR.parent
APP_DIR = ANDROID_DIR / "app" / "src" / "main"
MANIFEST = APP_DIR / "AndroidManifest.xml"
RES_DIR = APP_DIR / "res"
JAVA_DIR = APP_DIR / "java"
ASSETS_DIR = APP_DIR / "assets"
BUILD_DIR = ANDROID_DIR / "build"
DIST_DIR = REPO_ROOT / "dist"
OUT_APK = DIST_DIR / "mking.apk"
GAME_HTML = REPO_ROOT / "могила королей.html"

KEYSTORE = ANDROID_DIR / "keystore" / "mking-release.jks"
KEY_ALIAS = "mking"
KEY_PASS = os.environ.get("MKEYSTORE_PASS", "mking-release-key-2026")


def fail(msg: str) -> None:
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(1)


def find_java_home() -> Path:
    candidates = []
    if os.environ.get("JAVA_HOME"):
        candidates.append(Path(os.environ["JAVA_HOME"]))
    home = Path.home()
    candidates += [
        home / "DevTools" / "android" / "jdk",
        Path("C:/Program Files/Android/Android Studio/jbr"),
        Path("/usr/lib/jvm/java-17-openjdk-amd64"),
        Path("/usr/lib/jvm/temurin-17-jdk-amd64"),
    ]
    for c in candidates:
        javac = c / "bin" / ("javac.exe" if os.name == "nt" else "javac")
        if c.is_dir() and javac.exists():
            return c.resolve()
    javac = shutil.which("javac")
    if javac:
        return Path(javac).resolve().parent.parent
    fail("Не найден JDK 17 (javac). Установите JDK или задайте JAVA_HOME.")


def find_sdk() -> Path:
    candidates = []
    for var in ("ANDROID_HOME", "ANDROID_SDK_ROOT"):
        if os.environ.get(var):
            candidates.append(Path(os.environ[var]))
    home = Path.home()
    candidates += [
        home / "DevTools" / "android" / "sdk",
        home / "AppData" / "Local" / "Android" / "Sdk",
        Path("/usr/local/lib/android/sdk"),
        Path("C:/Android/Sdk"),
    ]
    for c in candidates:
        if (c / "build-tools").is_dir() and (c / "platforms").is_dir():
            return c.resolve()
    fail("Не найден Android SDK (ANDROID_HOME/build-tools/platforms).")


def version_key(name: str) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", name)[:3])


def pick_build_tools(sdk: Path) -> Path:
    dirs = [d for d in (sdk / "build-tools").iterdir() if d.is_dir()]
    dirs.sort(key=lambda d: version_key(d.name), reverse=True)
    for d in dirs:
        if (d / "aapt2.exe" if os.name == "nt" else d / "aapt2").exists():
            return d
    fail("В Android SDK нет build-tools с aapt2.")


def pick_platform(sdk: Path) -> Path:
    dirs = [d for d in (sdk / "platforms").iterdir() if d.is_dir() and (d / "android.jar").exists()]
    dirs.sort(key=lambda d: version_key(d.name), reverse=True)
    if not dirs:
        fail("В Android SDK нет platform с android.jar.")
    return dirs[0]


def tool(path: Path) -> str:
    if os.name == "nt":
        for ext in (".exe", ".bat", ".cmd"):
            cand = path.with_suffix(ext)
            if cand.exists():
                return str(cand)
        return str(path)
    if path.exists():
        return str(path)
    # fall back to bash wrapper (d8/apksigner)
    for ext in ("", ".sh"):
        cand = path.with_name(path.name + ext)
        if cand.exists():
            return str(cand)
    return str(path)


def run(cmd: list[str], env: dict, cwd: Path | None = None, capture: bool = False) -> str:
    print(">", " ".join(cmd))
    # .bat/.cmd на Windows запускаем через cmd.exe, чтобы корректно работали кавычки
    if os.name == "nt" and cmd[0].lower().endswith((".bat", ".cmd")):
        full = ["cmd.exe", "/c"] + cmd
    else:
        full = cmd
    res = subprocess.run(
        full,
        env=env,
        cwd=str(cwd) if cwd else None,
        text=True,
        encoding="utf-8",
        errors="replace",
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.STDOUT if capture else None,
    )
    if res.returncode != 0:
        if capture and res.stdout:
            print(res.stdout)
        fail(f"Команда завершилась с кодом {res.returncode}: {' '.join(cmd)}")
    return res.stdout or ""


def main() -> None:
    if not GAME_HTML.exists():
        fail(f"Не найден исходник игры: {GAME_HTML}")

    java_home = find_java_home()
    sdk = find_sdk()
    build_tools = pick_build_tools(sdk)
    platform = pick_platform(sdk)
    android_jar = platform / "android.jar"

    env = os.environ.copy()
    env["JAVA_HOME"] = str(java_home)
    env["ANDROID_HOME"] = str(sdk)
    env["ANDROID_SDK_ROOT"] = str(sdk)
    env["PATH"] = os.pathsep.join([
        str(java_home / "bin"),
        str(build_tools),
        env.get("PATH", ""),
    ])

    java_bin = java_home / "bin"
    javac = str(java_bin / ("javac.exe" if os.name == "nt" else "javac"))
    keytool = str(java_bin / ("keytool.exe" if os.name == "nt" else "keytool"))

    aapt2 = tool(build_tools / "aapt2")
    d8 = tool(build_tools / "d8")
    zipalign = tool(build_tools / "zipalign")
    apksigner = tool(build_tools / "apksigner")

    if BUILD_DIR.exists():
        shutil.rmtree(BUILD_DIR)
    BUILD_DIR.mkdir(parents=True)

    # 1. Свежая копия игры в assets
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(GAME_HTML, ASSETS_DIR / "index.html")

    # aapt2/zipalign на Windows не понимают кириллицу в аргументах,
    # поэтому все пути передаём относительными от папки android.
    def rel(p: Path) -> str:
        return os.path.relpath(p, ANDROID_DIR)

    # Копируем android.jar в build, чтобы путь к нему был без кириллицы
    local_android_jar = BUILD_DIR / "android.jar"
    shutil.copyfile(android_jar, local_android_jar)

    # 2. Компиляция ресурсов
    res_zip = BUILD_DIR / "resources.zip"
    run([aapt2, "compile", "--dir", rel(RES_DIR), "-o", rel(res_zip)], env, cwd=ANDROID_DIR)

    # 3. Линковка ресурсов, манифеста и assets
    gen_dir = BUILD_DIR / "gen"
    gen_dir.mkdir()
    unsigned_apk = BUILD_DIR / "app-unsigned.apk"
    run([
        aapt2, "link",
        "-o", rel(unsigned_apk),
        "-I", rel(local_android_jar),
        "--manifest", rel(MANIFEST),
        "--java", rel(gen_dir),
        "--min-sdk-version", str(MIN_SDK),
        "--target-sdk-version", str(TARGET_SDK),
        "--version-code", str(VERSION_CODE),
        "--version-name", VERSION_NAME,
        "-A", rel(ASSETS_DIR),
        rel(res_zip),
    ], env, cwd=ANDROID_DIR)

    # 4. Компиляция Java
    classes_dir = BUILD_DIR / "classes"
    classes_dir.mkdir()
    java_files = [rel(p) for p in gen_dir.rglob("*.java")]
    java_files += [rel(p) for p in JAVA_DIR.rglob("*.java")]
    run([
        javac,
        "-encoding", "UTF-8",
        "-source", "8",
        "-target", "8",
        "-bootclasspath", rel(local_android_jar),
        "-classpath", rel(local_android_jar),
        "-d", rel(classes_dir),
        *java_files,
    ], env, cwd=ANDROID_DIR)

    # 5. DEX
    dex_dir = BUILD_DIR / "dex"
    dex_dir.mkdir()
    class_files = [rel(p) for p in classes_dir.rglob("*.class")]
    run([
        d8,
        "--release",
        "--lib", rel(local_android_jar),
        "--min-api", str(MIN_SDK),
        "--output", rel(dex_dir),
        *class_files,
    ], env, cwd=ANDROID_DIR)
    dex_file = dex_dir / "classes.dex"
    if not dex_file.exists():
        fail("d8 не создал classes.dex")

    # 6. Добавляем classes.dex в APK
    with zipfile.ZipFile(unsigned_apk, "a", zipfile.ZIP_DEFLATED) as zf:
        zf.write(dex_file, "classes.dex")

    # 7. Выравнивание
    aligned_apk = BUILD_DIR / "app-aligned.apk"
    run([zipalign, "-f", "-p", "4", rel(unsigned_apk), rel(aligned_apk)], env, cwd=ANDROID_DIR)

    # 8. Ключ подписи (создаётся один раз; коммитится в репозиторий, чтобы обновления ставились поверх)
    if not KEYSTORE.exists():
        KEYSTORE.parent.mkdir(parents=True, exist_ok=True)
        run([
            keytool, "-genkeypair", "-v",
            "-keystore", rel(KEYSTORE),
            "-alias", KEY_ALIAS,
            "-keyalg", "RSA",
            "-keysize", "2048",
            "-validity", "10000",
            "-storepass", KEY_PASS,
            "-keypass", KEY_PASS,
            "-dname", "CN=MKing, OU=Solitaire, O=MKing, L=Live, C=RU",
        ], env, cwd=ANDROID_DIR)

    # 9. Подпись и выравнивание v2/v3 (apksigner сохраняет alignment)
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    run([
        apksigner, "sign",
        "--ks", rel(KEYSTORE),
        "--ks-key-alias", KEY_ALIAS,
        "--ks-pass", f"pass:{KEY_PASS}",
        "--key-pass", f"pass:{KEY_PASS}",
        "--v4-signing-enabled", "false",
        "--out", rel(OUT_APK),
        rel(aligned_apk),
    ], env, cwd=ANDROID_DIR)

    # 10. Проверка
    out = run([apksigner, "verify", "--verbose", "--print-certs", rel(OUT_APK)], env, cwd=ANDROID_DIR, capture=True)
    for line in out.splitlines():
        if line.startswith(("Verifies", "Verified using", "Signer #1 certificate DN")):
            print("  " + line)

    # Чистим крупные временные файлы сборки
    shutil.rmtree(BUILD_DIR, ignore_errors=True)

    size_kb = OUT_APK.stat().st_size / 1024
    print(f"\nГотово: {OUT_APK} ({size_kb:.1f} КБ)")
    print(f"Пакет: {PACKAGE}, версия {VERSION_NAME} ({VERSION_CODE}), Android {MIN_SDK}+")


if __name__ == "__main__":
    main()
