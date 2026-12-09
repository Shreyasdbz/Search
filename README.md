# Extension sign-in from an embedded panel

Both screenshots use the [same synthetic MV3 extension and loopback OAuth provider](https://github.com/Shreyasdbz/Search/blob/47cb17d3c06e2e4d3d9ff1279cb82de4a7da8ae8/Tests/extension_panel_sign_in.py). Both were captured after the provider accepted the authorization code and PKCE verifier.

- `before.png`: Search 1.0.27 (`202612091722`). The extension cannot save its session after authorization.
- `after.png`: Search built from [`47cb17d3`](https://github.com/Shreyasdbz/Search/commit/47cb17d3c06e2e4d3d9ff1279cb82de4a7da8ae8). The background saves its session and the embedded panel loads the fixture account.

The automated test also quits and relaunches Search, checks that the saved key still cannot be exported, and opens the panel again without another authorization.
