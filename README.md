# Гробница Наполеона (Могила королей)

Одиночный пасьянс в одном HTML-файле `могила королей.html`.

- Играть в браузере: <https://angelok199751.github.io/mking/>
- Скачать APK для Android: <https://angelok199751.github.io/mking/mking.apk>

## Android-приложение

APK собирается из того же HTML: игра упакована внутрь приложения (WebView) и работает офлайн, интернет не нужен.

Установка на телефон:

1. Открыть на Android-устройстве ссылку <https://angelok199751.github.io/mking/mking.apk>.
2. При запросе разрешить установку из неизвестного источника.
3. Открыть приложение «Гробница Наполеона».

Сборка вручную (нужны JDK 17 и Android SDK build-tools):

```bash
python android/build_apk.py
```

Результат: `dist/mking.apk` (подписанный release-APK, Android 7.0+).

Структура:

- `android/app/src/main/AndroidManifest.xml` — манифест приложения;
- `android/app/src/main/java/com/angelok199751/mking/MainActivity.java` — WebView-обёртка, кнопка «Экран», кнопка «Назад»;
- `android/app/src/main/res/` — иконка, название, тема;
- `android/build_apk.py` — сборка APK без Gradle (aapt2 + javac + d8 + zipalign + apksigner);
- `android/keystore/mking-release.jks` — ключ подписи (нужен, чтобы обновления ставились поверх старой версии).

При выпуске нового APK увеличьте `VERSION_CODE` и `VERSION_NAME` в начале `android/build_apk.py`.

GitHub Actions (`.github/workflows/deploy-pages.yml`) при каждом push в `main` пересобирает APK и публикует его вместе с игрой на GitHub Pages.
