# Harmonic sign-in comparison

Both captures use the shipped Harmonic AI 3.7.2 panel in a loopback iframe, with the same local WorkOS and API fixtures. The provider echoed the OAuth state and checked the PKCE verifier. The account shown is `fixture@example.test`; no live account was used for these images.

- **`before.png`** — Search 1.0.27 (`202612091722`), after the successful code exchange. The panel still reports **Sign-in did not complete. Try again.**
- **`fixed.png`** — Search built from [`26e4250e`](https://github.com/Shreyasdbz/Search/commit/26e4250e), after the same step. The login screen has been replaced by the signed-in toolbar.
- **`fixed-account.png`** — The same signed-in panel with Settings opened to show the fixture account and Logout.

The provider fixture doesn’t implement Network mapping or serve search results. The [automated probe](https://github.com/Shreyasdbz/Search/blob/26e4250e/Tests/extension_harmonic_sign_in.py) checks the embedded panel, verifies the saved key and refresh record, and can repeat the flow with a 36-second authorization delay.
