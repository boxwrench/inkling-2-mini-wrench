#!/usr/bin/env bash
# One-time warm template for the unity_pagoda arm. Idempotent. Do not run in the model cap.
# Creates $HOME/models/unity-templates/pagoda-urp (outside the repo) with
# `unity projects create` for the installed editor version and the URP blank
# template, then opens it once in batch mode so Library is imported.
set -u

TEMPLATE_PARENT="$HOME/models/unity-templates"
TEMPLATE_DIR="$HOME/models/unity-templates/pagoda-urp"
# Defaults to the installed editor on this machine (see `unity editors --installed`).
# Override with EDITOR_VERSION=6000.3.30f1 if the installed version changes.
EDITOR_VERSION="${EDITOR_VERSION:-6000.0.85f2}"

# If not overridden, prefer the actually installed editor version when detectable.
if [ -z "${EDITOR_VERSION_FROM_INSTALL:-}" ]; then
  _detected="$(unity editors --installed --no-header 2>/dev/null | awk 'NR==1{print $1}' || true)"
  if [ -n "${_detected}" ]; then
    EDITOR_VERSION="$_detected"
  fi
fi

# Template id: URP blank as used by ERNIE (progress.log: com.unity.template.urp-blank).
# `unity projects create --help` maps `--template 3d` to the version's URP
# template; if the blank id is unavailable for this editor, fall back to 3d.
TEMPLATE_ID="${TEMPLATE_ID:-com.unity.template.urp-blank}"

echo "Template: $TEMPLATE_DIR"
echo "Editor: $EDITOR_VERSION  Template-id: $TEMPLATE_ID"

if [ -d "$TEMPLATE_DIR/Assets" ] && [ -f "$TEMPLATE_DIR/ProjectSettings/ProjectVersion.txt" ]; then
  echo "Template already exists at $TEMPLATE_DIR - skipping create."
else
  mkdir -p "$TEMPLATE_PARENT"
  echo "Creating project: unity projects create pagoda-urp ..."
  UNITY_NO_BANNER=1 UNITY_NON_INTERACTIVE=1 unity projects create pagoda-urp \
    --output-dir "$TEMPLATE_PARENT" \
    --editor-version "$EDITOR_VERSION" \
    --template "$TEMPLATE_ID" \
    --no-cloud
  rc=$?
  if [ $rc -ne 0 ]; then
    echo "Create with template '$TEMPLATE_ID' failed (rc=$rc); falling back to --template 3d."
    UNITY_NO_BANNER=1 UNITY_NON_INTERACTIVE=1 unity projects create pagoda-urp \
      --output-dir "$TEMPLATE_PARENT" \
      --editor-version "$EDITOR_VERSION" \
      --template 3d \
      --no-cloud
    rc=$?
  fi
  if [ $rc -ne 0 ] || [ ! -d "$TEMPLATE_DIR" ]; then
    echo "ERROR: template creation failed. Template not at $TEMPLATE_DIR" >&2
    exit 1
  fi
fi

if [ ! -d "$TEMPLATE_DIR" ]; then
  echo "ERROR: expected template dir $TEMPLATE_DIR is missing." >&2
  exit 1
fi

echo "Opening template once in batch mode for first import ..."
# --batchmode + --until-ready waits for the ready state; `unity close` ends it.
UNITY_NO_BANNER=1 UNITY_NON_INTERACTIVE=1 unity open --batchmode --until-ready --timeout 300 "$TEMPLATE_DIR"
rc=$?
if [ $rc -ne 0 ]; then
  echo "WARN: batch open returned rc=$rc; import may be incomplete." >&2
fi
unity close "$TEMPLATE_DIR" 2>/dev/null || true

echo "Template ready at $TEMPLATE_DIR"
