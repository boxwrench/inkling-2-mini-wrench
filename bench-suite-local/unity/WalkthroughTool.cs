using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;

// WalkthroughTool: edit-mode camera walkthrough renderer for the
// unity_pagoda arm (U3 walkthrough). Lives in Assets/Editor.
// The harness copies this file into project/Assets/Editor and calls
// Render through the live bridge (unity command script eval or the
// recompile path used by the existing tools). UNVERIFIED on this
// install: the exact eval command spelling; see ref/WALKTHROUGH.md.
// It opens nothing itself; the scene must already be open (call
// EnsureScene first when no scene is open). It builds a camera path
// from the scene itself and renders width by height PNG frames with
// a temporary camera into a RenderTexture. No Game view is used and
// no play mode is needed. All scene post-processing volumes are
// honoured because the temporary camera enables renderPostProcessing
// and copies the main camera settings where the scene has one.
//
// API:
//   Render(string outDir, int fps, int seconds, int width, int height)
//   EnsureScene(string scenePath) -- open only when no scene is open.
//   RunFromBatch() -- batch-mode entry reading -walkDir etc.
//   RunFromMenu() -- Tools/Walkthrough/Render with defaults.
//
// The method prints "frame N/M" after each frame and finishes with
// "WALKTHROUGH-DONE <dir>". It destroys the temporary camera and the
// RenderTexture and leaves the scene unmodified and not dirty.
// UNVERIFIED: no Unity compile was run in this task, so URP 17 API
// names beyond renderPostProcessing are best-effort (see run notes).
public static class WalkthroughTool
{
    public static void Render(string outDir, int fps, int seconds, int width, int height)
    {
        if (string.IsNullOrEmpty(outDir))
            throw new System.Exception("WalkthroughTool: outDir is empty");
        if (fps < 1 || fps > 60)
            throw new System.Exception("WalkthroughTool: fps must be 1..60, got " + fps);
        if (seconds < 1 || seconds > 120)
            throw new System.Exception("WalkthroughTool: seconds must be 1..120, got " + seconds);
        if (width < 320 || width > 3840)
            throw new System.Exception("WalkthroughTool: width must be 320..3840, got " + width);
        if (height < 180 || height > 2160)
            throw new System.Exception("WalkthroughTool: height must be 180..2160, got " + height);
        if (width % 2 != 0 || height % 2 != 0)
            throw new System.Exception("WalkthroughTool: width and height must be even for yuv420p, got " + width + "x" + height);

        string dir = outDir;
        if (!Path.IsPathRooted(dir))
            dir = Path.Combine(Path.GetDirectoryName(Application.dataPath), dir);
        dir = Path.GetFullPath(dir);
        Directory.CreateDirectory(dir);

        Bounds bounds;
        Vector3 highestPoint;
        float groundY;
        ComputeBounds(out bounds, out highestPoint, out groundY);

        Vector3 centre = bounds.center;
        Vector3 size = bounds.size;
        float radius = Mathf.Max(size.x, size.z) * 0.5f;
        if (radius < 2f)
            radius = 2f;
        float orbitHeight = centre.y + radius * 0.25f;
        float orbitRadius = radius * 1.25f + 4f;
        float eyeY = groundY + 1.7f;
        float total = fps * seconds;
        int totalFrames = Mathf.Max(1, Mathf.RoundToInt(total));
        if (totalFrames < 5)
            totalFrames = 5;

        Vector3 hero = HeroPoint(bounds);
        hero.y = Mathf.Clamp(hero.y, bounds.min.y + 0.3f, bounds.max.y);

        Camera main = FindMainCamera();
        float a0 = 0f;
        if (main != null)
        {
            Vector3 toMain = main.transform.position - hero;
            if (toMain.sqrMagnitude > 0.1f)
                a0 = Mathf.Atan2(toMain.x, toMain.z);
        }
        float a1 = a0 + 2.094f;

        Vector3 centreMid = centre + Vector3.up * (size.y * 0.2f);

        Vector3 opening = centre + new Vector3(Mathf.Sin(a0) * orbitRadius, 0f, Mathf.Cos(a0) * orbitRadius);
        opening.y = orbitHeight;
        opening = SafePosition(opening, centreMid, bounds);

        Vector3 orbitEnd = centre + new Vector3(Mathf.Sin(a1) * orbitRadius, 0f, Mathf.Cos(a1) * orbitRadius);
        orbitEnd.y = orbitHeight;
        orbitEnd = SafePosition(orbitEnd, centreMid, bounds);

        Vector3 away = hero - centre;
        away.y = 0f;
        if (away.sqrMagnitude < 0.01f)
            away = Vector3.forward;
        away.Normalize();
        Vector3 pushEnd = hero + away * (radius * 0.35f + 3f);
        pushEnd.y = centreMid.y;
        pushEnd = SafePosition(pushEnd, hero, bounds);

        bool xLongest = size.x >= size.z;
        Vector3 axis = xLongest ? Vector3.right : Vector3.forward;
        float longLen = xLongest ? size.x : size.z;
        if (longLen < 1f)
            longLen = 1f;
        Vector3 sweepEnd = centre + axis * (longLen * 0.35f);
        sweepEnd.y = eyeY;
        sweepEnd = SafePosition(sweepEnd, hero, bounds);

        float dollyR = Mathf.Max(3f, size.y * 0.25f);
        float da0 = a1 + 0.6f;
        float da1 = da0 + 1.2f;
        Vector3 dollyEnd = highestPoint + new Vector3(Mathf.Sin(da1) * dollyR, dollyR * 0.1f, Mathf.Cos(da1) * dollyR);
        dollyEnd = SafePosition(dollyEnd, highestPoint, bounds);

        Vector3[] posKeys = new Vector3[] { opening, orbitEnd, pushEnd, sweepEnd, dollyEnd, opening };
        Vector3[] tgtKeys = new Vector3[] { centreMid, centreMid, hero, hero, highestPoint, centreMid };

        GameObject tempGo = new GameObject("WalkthroughCamera");
        tempGo.hideFlags = HideFlags.HideAndDontSave;
        Camera cam = tempGo.AddComponent<Camera>();
        cam.enabled = true;
        cam.clearFlags = CameraClearFlags.Skybox;
        cam.nearClipPlane = 0.3f;
        cam.farClipPlane = 1000f;
        if (main != null)
        {
            cam.fieldOfView = main.fieldOfView;
            cam.backgroundColor = main.backgroundColor;
            cam.cullingMask = main.cullingMask;
            cam.allowHDR = main.allowHDR;
            cam.allowMSAA = main.allowMSAA;
            cam.orthographic = false;
        }
        else
        {
            cam.fieldOfView = 55f;
            cam.backgroundColor = new Color(0.05f, 0.08f, 0.15f, 1f);
            cam.cullingMask = -1;
            cam.allowHDR = true;
        }
        UniversalAdditionalCameraData data = cam.GetUniversalAdditionalCameraData();
        data.renderPostProcessing = true;
        if (main != null)
        {
            UniversalAdditionalCameraData src = null;
            try { src = main.GetUniversalAdditionalCameraData(); } catch { src = null; }
            if (src != null)
            {
                data.renderShadows = src.renderShadows;
                data.antialiasing = src.antialiasing;
                data.volumeLayerMask = src.volumeLayerMask;
            }
        }

        RenderTextureDescriptor desc = new RenderTextureDescriptor(width, height, RenderTextureFormat.ARGB32, 24);
        desc.sRGB = true;
        RenderTexture rt = new RenderTexture(desc);
        rt.name = "WalkthroughRT";
        Texture2D tex = new Texture2D(width, height, TextureFormat.RGB24, false);
        RenderTexture prevActive = RenderTexture.active;
        RenderTexture prevTarget = cam.targetTexture;
        try
        {
            cam.targetTexture = rt;
            cam.transform.position = posKeys[0];
            cam.transform.LookAt(tgtKeys[0], Vector3.up);
            cam.Render();
            cam.Render();
            for (int i = 0; i < totalFrames; i++)
            {
                float t = totalFrames <= 1 ? 0f : (float)i / (float)(totalFrames - 1);
                float scaled = t * 5f;
                int beat = Mathf.Min(4, Mathf.FloorToInt(scaled));
                if (beat < 0)
                    beat = 0;
                float beatT = scaled - (float)beat;
                if (beatT < 0f)
                    beatT = 0f;
                if (beatT > 1f)
                    beatT = 1f;
                float e = SmootherStep(beatT);
                Vector3 desiredPos;
                Vector3 desiredTgt;
                if (beat == 0)
                {
                    float ang = Mathf.Lerp(a0, a1, e);
                    desiredPos = centre + new Vector3(Mathf.Sin(ang) * orbitRadius, 0f, Mathf.Cos(ang) * orbitRadius);
                    desiredPos.y = orbitHeight;
                    desiredTgt = centreMid;
                }
                else if (beat == 1)
                {
                    desiredPos = Vector3.Lerp(posKeys[1], posKeys[2], e);
                    desiredTgt = Vector3.Lerp(tgtKeys[1], tgtKeys[2], e);
                }
                else if (beat == 2)
                {
                    desiredPos = Vector3.Lerp(posKeys[2], posKeys[3], e);
                    float dy = SmootherStep(Mathf.Min(1f, beatT * 2f));
                    desiredPos.y = Mathf.Lerp(posKeys[2].y, eyeY, dy);
                    desiredPos = SafeBelow(desiredPos, eyeY, bounds);
                    desiredTgt = tgtKeys[3];
                }
                else if (beat == 3)
                {
                    desiredPos = Vector3.Lerp(posKeys[3], posKeys[4], e);
                    desiredTgt = Vector3.Lerp(tgtKeys[3], tgtKeys[4], e);
                }
                else
                {
                    desiredPos = Vector3.Lerp(posKeys[4], posKeys[5], e);
                    desiredTgt = Vector3.Lerp(tgtKeys[4], tgtKeys[5], e);
                }
                desiredPos = SafePosition(desiredPos, desiredTgt, bounds);
                cam.transform.position = desiredPos;
                cam.transform.LookAt(desiredTgt, Vector3.up);
                cam.Render();
                RenderTexture.active = rt;
                tex.ReadPixels(new Rect(0, 0, width, height), 0, 0, false);
                tex.Apply(false, false);
                string frameName = string.Format("frame_{0:D4}.png", i + 1);
                File.WriteAllBytes(Path.Combine(dir, frameName), tex.EncodeToPNG());
                Debug.Log("frame " + (i + 1) + "/" + totalFrames);
            }
        }
        finally
        {
            cam.targetTexture = prevTarget;
            RenderTexture.active = prevActive;
            if (tex != null)
                UnityEngine.Object.DestroyImmediate(tex);
            UnityEngine.Object.DestroyImmediate(rt);
            UnityEngine.Object.DestroyImmediate(tempGo);
        }
        Debug.Log("WALKTHROUGH-DONE " + dir);
    }

    public static void EnsureScene(string scenePath)
    {
        if (string.IsNullOrEmpty(scenePath))
            return;
        Scene active = EditorSceneManager.GetActiveScene();
        if (active.IsValid() && !string.IsNullOrEmpty(active.path))
            return;
        Scene opened = EditorSceneManager.OpenScene(scenePath, OpenSceneMode.Single);
        if (!opened.IsValid())
            throw new System.Exception("WalkthroughTool: could not open scene: " + scenePath);
        Debug.Log("WALKTHROUGH-SCENE " + scenePath);
    }

    [MenuItem("Tools/Walkthrough/Render")]
    public static void RunFromMenu()
    {
        string outDir = Arg("-walkDir");
        if (string.IsNullOrEmpty(outDir))
            outDir = "Captures/walkthrough-frames";
        int fps = 24;
        int seconds = 24;
        int w = 1280;
        int h = 720;
        int v;
        if (int.TryParse(Arg("-walkFps"), out v) && v >= 1 && v <= 60)
            fps = v;
        if (int.TryParse(Arg("-walkSeconds"), out v) && v >= 1 && v <= 120)
            seconds = v;
        if (int.TryParse(Arg("-walkW"), out v) && v >= 320 && v <= 3840)
            w = v;
        if (int.TryParse(Arg("-walkH"), out v) && v >= 180 && v <= 2160)
            h = v;
        Render(outDir, fps, seconds, w, h);
    }

    public static void RunFromBatch()
    {
        try
        {
            AssetDatabase.Refresh();
            string outDir = Arg("-walkDir");
            if (string.IsNullOrEmpty(outDir))
                outDir = "Captures/walkthrough-frames";
            string scenePath = Arg("-walkScene");
            int fps = 24;
            int seconds = 24;
            int w = 1280;
            int h = 720;
            int v;
            if (int.TryParse(Arg("-walkFps"), out v) && v >= 1 && v <= 60)
                fps = v;
            if (int.TryParse(Arg("-walkSeconds"), out v) && v >= 1 && v <= 120)
                seconds = v;
            if (int.TryParse(Arg("-walkW"), out v) && v >= 320 && v <= 3840)
                w = v;
            if (int.TryParse(Arg("-walkH"), out v) && v >= 180 && v <= 2160)
                h = v;
            if (!string.IsNullOrEmpty(scenePath))
            {
                if (scenePath.StartsWith("./"))
                    scenePath = scenePath.Substring(2);
                EnsureScene(scenePath);
            }
            Render(outDir, fps, seconds, w, h);
            EditorApplication.Exit(0);
        }
        catch (System.Exception ex)
        {
            Debug.LogError("WALKTHROUGH FAILED: " + ex.GetType().Name + " " + ex.Message);
            EditorApplication.Exit(1);
        }
    }

    private static string Arg(string name)
    {
        string[] args = Environment.GetCommandLineArgs();
        for (int i = 0; i + 1 < args.Length; i++)
            if (args[i] == name)
                return args[i + 1];
        return null;
    }

    private static float SmootherStep(float t)
    {
        if (t < 0f)
            t = 0f;
        if (t > 1f)
            t = 1f;
        return t * t * t * (t * (t * 6f - 15f) + 10f);
    }

    private static Camera FindMainCamera()
    {
        Camera cam = Camera.main;
        if (cam != null)
            return cam;
        Camera[] cams = UnityEngine.Object.FindObjectsByType<Camera>(FindObjectsInactive.Include, FindObjectsSortMode.None);
        if (cams == null)
            return null;
        for (int i = 0; i < cams.Length; i++)
        {
            if (cams[i] != null && cams[i].gameObject != null && cams[i].gameObject.CompareTag("MainCamera"))
                return cams[i];
        }
        if (cams.Length > 0)
            return cams[0];
        return null;
    }

    private static Vector3 HeroPoint(Bounds bounds)
    {
        Camera main = FindMainCamera();
        if (main != null)
        {
            Vector3 origin = main.transform.position;
            Vector3 fwd = main.transform.forward;
            if (fwd.sqrMagnitude > 0.0001f)
            {
                Vector3 dirF = fwd.normalized;
                float far = bounds.extents.magnitude * 4f + 100f;
                RaycastHit hit;
                if (Physics.Raycast(origin, dirF, out hit, far))
                {
                    if (hit.point != origin)
                        return hit.point;
                }
                Vector3 ahead = origin + dirF * Mathf.Min(20f, bounds.extents.magnitude + 5f);
                return ahead;
            }
        }
        return bounds.center;
    }

    private static void ComputeBounds(out Bounds bounds, out Vector3 highestPoint, out float groundY)
    {
        Renderer[] renderers = UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsInactive.Exclude, FindObjectsSortMode.None);
        List<Vector3> centres = new List<Vector3>();
        List<Bounds> all = new List<Bounds>();
        if (renderers != null)
        {
            for (int i = 0; i < renderers.Length; i++)
            {
                Renderer r = renderers[i];
                if (r == null || !r.enabled)
                    continue;
                if (!r.gameObject.activeInHierarchy)
                    continue;
                Bounds b = r.bounds;
                if (!IsFinite(b.center) || !IsFinite(b.size))
                    continue;
                if (b.size.sqrMagnitude < 0.000001f)
                    continue;
                all.Add(b);
            }
        }
        if (all.Count == 0)
        {
            bounds = new Bounds(new Vector3(0f, 2f, 0f), new Vector3(24f, 12f, 24f));
            highestPoint = new Vector3(0f, 8f, 0f);
            groundY = 0f;
            return;
        }
        for (int i = 0; i < all.Count; i++)
            centres.Add(all[i].center);
        Vector3 median = MedianCentre(centres);
        List<float> dists = new List<float>();
        for (int i = 0; i < centres.Count; i++)
            dists.Add(Vector3.Distance(centres[i], median));
        dists.Sort();
        float medianDist = dists[dists.Count / 2];
        float cutoff = Mathf.Max(30f, medianDist * 8f + 10f);
        Bounds combined = all[0];
        List<Bounds> filtered = new List<Bounds>();
        for (int i = 0; i < all.Count; i++)
        {
            float d = Vector3.Distance(centres[i], median);
            if (d <= cutoff)
                filtered.Add(all[i]);
        }
        if (filtered.Count == 0)
            filtered = all;
        // Drop huge flat renderers (ground planes, sea quads): they inflate the bounds so the subject looks tiny.
        List<float> spans = new List<float>();
        for (int i = 0; i < filtered.Count; i++)
            spans.Add(Mathf.Max(filtered[i].size.x, filtered[i].size.z));
        spans.Sort();
        float medianSpan = spans[spans.Count / 2];
        List<Bounds> solid = new List<Bounds>();
        float groundTop = float.NaN;
        for (int i = 0; i < filtered.Count; i++)
        {
            float span = Mathf.Max(filtered[i].size.x, filtered[i].size.z);
            bool flat = filtered[i].size.y < 0.1f * span;
            if (flat && span > 4f * Mathf.Max(medianSpan, 1f))
            {
                if (float.IsNaN(groundTop) || filtered[i].max.y > groundTop)
                    groundTop = filtered[i].max.y;
                continue;
            }
            solid.Add(filtered[i]);
        }
        if (solid.Count > 0)
            filtered = solid;
        combined = filtered[0];
        for (int i = 1; i < filtered.Count; i++)
            combined.Encapsulate(filtered[i]);
        bounds = combined;
        groundY = float.IsNaN(groundTop) ? bounds.min.y : Mathf.Min(groundTop, bounds.min.y + 0.01f);
        float maxY = float.MinValue;
        Vector3 topCentre = bounds.center;
        for (int i = 0; i < filtered.Count; i++)
        {
            float y = filtered[i].max.y;
            if (y > maxY)
            {
                maxY = y;
                topCentre = filtered[i].center;
            }
        }
        highestPoint = new Vector3(topCentre.x, maxY, topCentre.z);
    }

    private static Vector3 MedianCentre(List<Vector3> pts)
    {
        List<float> xs = new List<float>();
        List<float> ys = new List<float>();
        List<float> zs = new List<float>();
        for (int i = 0; i < pts.Count; i++)
        {
            xs.Add(pts[i].x);
            ys.Add(pts[i].y);
            zs.Add(pts[i].z);
        }
        xs.Sort();
        ys.Sort();
        zs.Sort();
        return new Vector3(xs[xs.Count / 2], ys[ys.Count / 2], zs[zs.Count / 2]);
    }

    private static bool IsFinite(Vector3 v)
    {
        return !(float.IsNaN(v.x) || float.IsNaN(v.y) || float.IsNaN(v.z) || float.IsInfinity(v.x) || float.IsInfinity(v.y) || float.IsInfinity(v.z));
    }

    private static Vector3 SafeBelow(Vector3 pos, float minY, Bounds bounds)
    {
        float floor = Mathf.Max(minY, bounds.min.y + 0.3f);
        if (pos.y < floor)
            pos.y = floor;
        return pos;
    }

    private static Vector3 SafePosition(Vector3 desired, Vector3 target, Bounds bounds)
    {
        float floor = bounds.min.y + 0.5f;
        if (desired.y < floor)
            desired.y = floor;
        Vector3 toCam = desired - target;
        float dist = toCam.magnitude;
        if (dist < 0.2f)
        {
            desired = target + Vector3.up * 1.2f + Vector3.forward * 1.5f;
            toCam = desired - target;
            dist = toCam.magnitude;
            if (dist < 0.2f)
                return desired;
        }
        Vector3 dir = toCam / dist;
        RaycastHit hit;
        if (Physics.Raycast(target, dir, out hit, dist))
        {
            float safe = Mathf.Max(0.4f, hit.distance - 0.35f);
            desired = target + dir * safe;
            if (desired.y < floor)
                desired.y = floor;
        }
        return desired;
    }
}

