# SPDX-FileCopyrightText: 2026 Daryll Swer
# SPDX-License-Identifier: MIT
"""Raster decoders shared by WordPress dimension probes and media audits."""

FORMAT_MIME = {
    "PNG": {"image/png"},
    "JPEG": {"image/jpeg", "image/jpg"},
    "WEBP": {"image/webp"},
    "GIF": {"image/gif"},
    "AVIF": {"image/avif"},
}
ALLOWED_IMAGE_FORMATS = tuple(FORMAT_MIME)
