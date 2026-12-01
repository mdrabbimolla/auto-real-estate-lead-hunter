# Android app shell

The Android project in `android/` builds a WebView wrapper for the responsive Flask interface. On first launch it asks for a trusted HTTPS backend URL and stores that URL locally. It rejects non-HTTPS URLs and restricts WebView navigation to the configured host and port.

Build a debug APK through GitHub Actions: Actions -> Build Android APK -> Run workflow. Download the `lead-hunter-debug-apk` artifact from the completed run.

This is a debug wrapper, not a self-contained offline client. The backend must already be deployed on a stable HTTPS origin before sign-in, database access, webhooks, or lead synchronization can work. Do not enter a URL until you control and trust the server. Debug APKs are for testing and are not a signed production release.
