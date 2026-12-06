# Exercise 10 - API security review

We reviewed four scenarios and verified the safeguards with small, controlled fixtures. The results below distinguish what was observed in the regression suite from what was inferred from the previous code.

| Scenario | Did it work against the original API? | Fix and verification |
|---|---|---|
| Huge files | Resource exhaustion was not established. The original implementation read the upload into memory without an application-level size limit. | The API now caps the complete multipart request at 8 MiB and checks a 4,000,000-pixel limit before decoding. Tests used a lower limit and small fixtures to verify HTTP 413 with and without a declared body length, and to check the pixel limit. |
| Corrupt images | An API failure was not established. Mini-JPEG already validated input with Pillow, while the other routes relied on FFmpeg to reject input it could not process. | All four image routes now decode the upload in the API. Each returned HTTP 400 for a small non-image file. Resize also returned HTTP 400 for a small, incomplete PNG. |
| Unsafe filenames | Code review found that the original upload name was already ignored when forwarding the file and creating the temporary worker paths. Filename traversal was not reproduced. | The API sends a PNG generated from decoded pixels under the fixed name `input.png`. A regression test checked that an ordinary JPEG upload was converted to PNG before being forwarded. |
| 100 requests at once | A 100-request burst was not run. The previous API had no image-specific in-flight request limit. | The API accepts up to four concurrent image requests per worker. A test used two ordinary image requests and one slot. While the first request held the slot, the second got HTTP 503 with `Retry-After` and `/health` returned HTTP 200. A subsequent resize succeeded once the slot was free. |

The safeguards and regression tests are in [`71599f2` – harden image uploads](https://github.com/ritacots/SCAV_SashaRita/commit/71599f2d477d29255983d03211fc5f534542a639).

## Verification

From `P1/`, we ran `docker compose run --build --rm api pytest`. All 57 tests passed, including nine regression cases in `tests/test_upload_limits.py`. Coverage for `app/` and `services/` was 90.77%.

We also ran the nine regression cases on their own with `docker compose run --build --rm api pytest --no-cov -v tests/test_upload_limits.py`. All nine passed. [Regression test screenshot](ex10/regression_tests.png)
