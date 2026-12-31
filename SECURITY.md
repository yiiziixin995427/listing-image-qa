# Security Policy

## Supported versions

Only the latest release is supported with security fixes.

## Reporting a vulnerability

Please do not open a public issue for security problems. Instead, use
GitHub's private vulnerability reporting for this repository
(Security tab → Report a vulnerability), or contact the maintainer through
their GitHub profile.

Please include a minimal reproduction. Do not attach real client or
marketplace images — synthetic examples only.

## Scope notes

listing-image-qa runs locally and reads image files you point it at. It does
not upload images anywhere. The HTML report embeds thumbnails of the scanned
images as base64, so treat generated reports with the same care as the
original images.
