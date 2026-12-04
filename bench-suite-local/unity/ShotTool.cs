using System;
using System.IO;
using System.Globalization;
using UnityEditor;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEditor.SceneManagement;

// Batch-mode screenshot helper for the unity_pagoda arm. Lives in Assets/Editor.
// Called by the unity-shot wrapper via:
//   Unity -batchmode -quit -projectPath <project> -executeMethod ShotTool.Shot \
//     -shotScene Assets/Scenes/PagodaGarden.unity -shotOut <png> [-shotW 1280] [-shotH 720] \
//     [-shotPos x,y,z] [-shotLook x,y,z] [-shotFov 60]
// Plain static class, no namespace, so -executeMethod ShotTool.Shot resolves.
public static class ShotTool
{
    public static void Shot()
    {
        try
        {
            AssetDatabase.Refresh();

            string scenePath = Arg("-shotScene");
            string outPath = Arg("-shotOut");
            if (string.IsNullOrEmpty(scenePath))
                throw new System.Exception("missing -shotScene <path>");
            if (string.IsNullOrEmpty(outPath))
                throw new System.Exception("missing -shotOut <png path>");

            if (scenePath.StartsWith("./"))
                scenePath = scenePath.Substring(2);

            // Relative output resolves against the project root so the caller
            // can pass Captures/... regardless of the shell cwd.
            if (!Path.IsPathRooted(outPath))
                outPath = Path.Combine(Path.GetDirectoryName(Application.dataPath), outPath);
            outPath = Path.GetFullPath(outPath);

            int w = 1280, h = 720;
            int tw; if (int.TryParse(Arg("-shotW"), out tw) && tw > 0) w = tw;
            int th; if (int.TryParse(Arg("-shotH"), out th) && th > 0) h = th;
            float fov = 60f;
            float tf; if (float.TryParse(Arg("-shotFov"), NumberStyles.Float, CultureInfo.InvariantCulture, out tf) && tf > 1f) fov = tf;

            string dir = Path.GetDirectoryName(outPath);
            if (!string.IsNullOrEmpty(dir))
                Directory.CreateDirectory(dir);

            Scene scene = EditorSceneManager.OpenScene(scenePath, OpenSceneMode.Single);
            if (!scene.IsValid())
                throw new System.Exception("could not open scene: " + scenePath);

            Camera cam = Camera.main;
            if (cam == null)
            {
                Camera[] cams = UnityEngine.Object.FindObjectsOfType<Camera>(true);
                if (cams != null && cams.Length > 0)
                    cam = cams[0];
            }
            if (cam == null)
            {
                GameObject go = new GameObject("ShotCamera");
                cam = go.AddComponent<Camera>();
                cam.transform.position = new Vector3(0f, 2f, -6f);
                cam.transform.LookAt(new Vector3(0f, 1.5f, 0f));
            }
            if (!cam.isActiveAndEnabled)
                cam.enabled = true;
            if (cam.gameObject.activeInHierarchy == false)
                cam.gameObject.SetActive(true);

            Vector3 pos;
            if (TryParseVec3(Arg("-shotPos"), out pos))
                cam.transform.position = pos;
            Vector3 look;
            if (TryParseVec3(Arg("-shotLook"), out look))
                cam.transform.LookAt(look);
            cam.fieldOfView = fov;

            RenderTextureDescriptor desc = new RenderTextureDescriptor(w, h, RenderTextureFormat.ARGB32, 24);
            desc.sRGB = true;
            RenderTexture rt = new RenderTexture(desc);
            Texture2D tex = null;
            RenderTexture prevActive = RenderTexture.active;
            RenderTexture prevTarget = cam.targetTexture;
            try
            {
                cam.targetTexture = rt;
                cam.Render();
                cam.Render(); // second frame: URP may need one frame to initialise
                RenderTexture.active = rt;
                tex = new Texture2D(w, h, TextureFormat.RGB24, false);
                tex.ReadPixels(new Rect(0, 0, w, h), 0, 0, false);
                tex.Apply(false, false);
                File.WriteAllBytes(outPath, tex.EncodeToPNG());
            }
            finally
            {
                cam.targetTexture = prevTarget;
                RenderTexture.active = prevActive;
                if (tex != null) UnityEngine.Object.DestroyImmediate(tex);
                UnityEngine.Object.DestroyImmediate(rt);
            }

            Debug.Log("SHOT OK " + outPath);
            EditorApplication.Exit(0);
        }
        catch (System.Exception ex)
        {
            Debug.LogError("SHOT FAILED: " + ex.GetType().Name + " " + ex.Message);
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

    private static bool TryParseVec3(string s, out Vector3 v)
    {
        v = Vector3.zero;
        if (string.IsNullOrEmpty(s))
            return false;
        string[] p = s.Split(',');
        if (p.Length != 3)
            return false;
        float x, y, z;
        if (!float.TryParse(p[0].Trim(), NumberStyles.Float, CultureInfo.InvariantCulture, out x)) return false;
        if (!float.TryParse(p[1].Trim(), NumberStyles.Float, CultureInfo.InvariantCulture, out y)) return false;
        if (!float.TryParse(p[2].Trim(), NumberStyles.Float, CultureInfo.InvariantCulture, out z)) return false;
        v = new Vector3(x, y, z);
        return true;
    }
}
