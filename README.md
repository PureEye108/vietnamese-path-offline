# Vietnamese Path: the app

The branch `app` holds the programs for Android and Windows. The branch `main` holds the download files for learning without internet.

Both apps show https://vietnamese.pureeye.art in their own window, so new lessons need no new version of the app. Inside are the page itself (Android) and the voices of the first level (both).

- `android/`: one Java file, no Gradle. `build.sh` makes the APK. The signing key is not here.
- `windows/`: Rust with wry (the WebView2 of Windows). `setup.iss` makes the installer.
- `test/app_test.py`: uses both apps like a person, also with the internet switched off. Results: branch `app-test`.
- `.github/workflows/app.yml`: builds, tests, and makes the release when every test is good.
- `site.tar.gz`, `packs/`: the page and the voices of the first level, copied from the website.

**Free for everyone, not for sale.** You may share the apps with your friends. Please do not sell them.

Made by Phùng Quang Hưng, https://pureeye.art
