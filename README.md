# Vietnamese Path: the app

The branch `app` holds the programs for Windows, Mac, Linux and Android. The branch `main` holds the download files for learning without internet.

All of them show https://vietnamese.pureeye.art in their own window, so new lessons need no new version of the app. Inside are the page itself (Android) and the voices of the first level (all).

- `android/`: one Java file, no Gradle. `build.sh` makes the APK. The signing key is not here.
- `windows/`: the program for Windows, Mac and Linux, in Rust with wry (it uses the web view of the system). `setup.iss` makes the installer for Windows.
- `mac/`, `linux/`: `pack.sh` makes the `.dmg` and the `.deb`.
- `test/app_test.py`: uses every app like a person, also with the internet switched off. Results: branch `app-test`.
- `.github/workflows/app.yml`: builds, tests, and makes the release when every test is good.
- `site.tar.gz`, `packs/`: the page and the voices of the first level, copied from the website.

**Free for everyone, not for sale.** You may share the apps with your friends. Please do not sell them.

Made by Phùng Quang Hưng, https://pureeye.art
